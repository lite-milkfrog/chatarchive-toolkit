from pathlib import Path
from datetime import datetime
from html import escape
import json,hashlib,csv,collections
import argparse
parser=argparse.ArgumentParser(description="Build local HTML from explicitly selected existing archive only")
parser.add_argument("archive_dir",type=Path)
args=parser.parse_args()
root=args.archive_dir.resolve()
if not root.is_dir():raise SystemExit("Archive directory does not exist")

out=root/"offline-viewer"
out.mkdir(parents=True,exist_ok=True)
friends=json.loads((root/"friends.json").read_text(encoding="utf-8"))
groups=json.loads((root/"groups.json").read_text(encoding="utf-8"))
rows=[]
styles="""<style>:root{color-scheme:light dark;font-family:system-ui,'Microsoft Yahei',sans-serif}
body{max-width:1020px;margin:0 auto;padding:22px 16px;background:#f4f6f8;color:#1a2734}
h1{font-size:23px}a{color:#1567b8;text-decoration:none}a:hover{text-decoration:underline}
header,.message,.panel{background:#fff;border:1px solid #e3e7ed;border-radius:10px;padding:14px;margin:10px 0}
.meta{color:#677584;font-size:12px}.msg{font-size:14px;white-space:pre-wrap;word-break:break-word}
nav{margin:12px 0;display:flex;gap:10px;flex-wrap:wrap}
label{margin-right:12px}select,input{border:1px solid #bfcbd6;padding:8px;border-radius:6px;background:#fff;color:#213547}
button{border:1px solid #ccd6e1;border-radius:7px;padding:8px 12px;background:#fff;cursor:pointer}
.badge{font-size:12px;background:#e9eff6;border-radius:6px;padding:3px 7px;display:inline-block}
@media(prefers-color-scheme:dark){body{background:#111922;color:#ecf2f7}header,.message,.panel{background:#202c39;border-color:#37485a}
.meta{color:#a8b9c9}select,input,button{background:#1c2732;color:#e6edf3;border-color:#3b5366}a{color:#8bbffe}.badge{background:#304253}}
</style>"""
def header(title):
 return "<!doctype html><html lang='zh-CN'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"+styles+"<title>"+escape(title)+"</title></head><body>"
def render_msg(m):
 ts=m.get("msgTime") or m.get("timeStamp") or 0
 try:
  val=float(ts)
  if val>1e11:val/=1000
  date=datetime.fromtimestamp(val).strftime("%Y-%m-%d %H:%M:%S") if val else "未标注时间"
 except Exception:date="未标注时间"
 who=m.get("sendRemarkName") or m.get("sendMemberName") or m.get("sendNickName") or "(未命名)"
 parts=[]
 for el in m.get("elements",[]):
  if not isinstance(el,dict):continue
  if el.get("textElement"):
   parts.append(el["textElement"].get("content",""))
  else:
   typ=el.get("elementType")
   kinds={"2":"图片","3":"语音","4":"视频","5":"文件","7":"表情包","6":"引用","8":"转发"}
   parts.append("["+kinds.get(str(typ),"非文字消息")+"，详见原始 JSONL]")
 text="".join(parts) or "[空消息]"
 return "<article class='message'><div class='meta'>"+escape(str(who))+" · "+escape(date)+"</div><div class='msg'>"+escape(text)+"</div></article>"
for kind,records,field in [("friends",friends,"uid"),("groups",groups,"groupCode")]:
 for x in records:
  uid=str(x.get(field) or "")
  if not uid:continue
  name=(x.get("remark") or x.get("nick") or uid) if kind=="friends" else (x.get("groupName") or x.get("remark") or uid)
  h=hashlib.sha256((("1" if kind=="friends" else "2")+":"+uid).encode()).hexdigest()[:20]
  p=root/"chats"/kind/(h+".jsonl")
  part=root/"chats"/kind/(h+".partial.jsonl")
  actual=p if p.is_file() else part if part.is_file() else None
  count=0; pages=0; first=None; last=None
  if actual:
   folder=out/kind/h;folder.mkdir(parents=True,exist_ok=True)
   chunk=[]; links=[]
   with actual.open(encoding="utf-8") as f:
    for line in f:
     try:m=json.loads(line)
     except Exception:continue
     count+=1
     if first is None:first=m.get("msgTime")
     last=m.get("msgTime")
     chunk.append(render_msg(m))
     if len(chunk)>=300:
      pages+=1
      fn="page-"+str(pages)+".html"
      (folder/fn).write_text(header(name)+"<header><a href='index.html'>返回会话分页</a><h1>"+escape(str(name))+"</h1><div class='meta'>第 "+str(pages)+" 页（每页最多 300 条）</div></header>"+"".join(chunk)+"</body></html>",encoding="utf-8")
      links.append(fn);chunk=[]
   if chunk:
    pages+=1;fn="page-"+str(pages)+".html"
    (folder/fn).write_text(header(name)+"<header><a href='index.html'>返回会话分页</a><h1>"+escape(str(name))+"</h1></header>"+"".join(chunk)+"</body></html>",encoding="utf-8")
    links.append(fn)
   status="完整分页文件（未核对 QQ 云端所有历史）" if actual==p else "中断前的部分采集（不完整）"
   links_html="".join(f"<a href='{escape(fn)}'>第 {i+1} 页</a>　" for i,fn in enumerate(links))
   (folder/"index.html").write_text(header(name)+"<header><a href='../../index.html'>返回 QQ 总索引</a><h1>"+escape(str(name))+"</h1><p class='meta'>"+escape(status)+" · 已取得 "+str(count)+" 条 · "+str(pages)+" 页</p></header><nav>"+links_html+"</nav><p class='meta'>非文字消息仅提示类型，附件需要在完整原生导出文件中查看。</p></body></html>",encoding="utf-8")
  rows.append({"category":kind,"name":str(name),"id":uid,"has_export":bool(actual),"full_file":bool(actual==p),"messages":count,"pages":pages,"raw_rel":str(actual.relative_to(root)).replace("\\","/") if actual else "","html_rel":f"{kind}/{h}/index.html" if actual else ""})
rows.sort(key=lambda x:(x["category"],-(x["messages"]),x["name"]))
safedata=json.dumps(rows,ensure_ascii=False).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
page=header("QQ 聊天记录 · 离线浏览")+"<header><h1>QQ 聊天归档</h1><div class='meta'>好友、群聊分类索引，所有数据仅在本机 D 盘。未导出的会话也会列出。</div></header><div class='panel'><p id='status'></p><label>搜索 <input id='q' placeholder='昵称、群名或账号'></label><label>分类 <select id='kind'><option value='all'>全部</option><option value='friends'>好友</option><option value='groups'>群聊</option></select></label><label>状态 <select id='archive'><option value='all'>全部</option><option value='yes'>有消息文件</option><option value='no'>未导出</option></select></label></div><div id='list'></div><script>const DATA="+safedata+""";const q=document.getElementById('q'),k=document.getElementById('kind'),a=document.getElementById('archive'),ls=document.getElementById('list'),st=document.getElementById('status');
function show(){let term=q.value.trim().toLowerCase();let all=DATA.filter(x=>(k.value==='all'||x.category===k.value)&&(a.value==='all'||(a.value==='yes'?x.has_export:!x.has_export))&&(!term||(x.name+' '+x.id).toLowerCase().includes(term)));ls.replaceChildren();for(const e of all){let box=document.createElement('div');box.className='panel';let name=document.createElement('strong');name.textContent=e.name;box.append(name);let m=document.createElement('p');m.className='meta';m.textContent=(e.category==='friends'?'好友':'群聊')+' | '+(e.has_export?e.messages+' 条已采集消息'+(e.full_file?'':'（部分）'):'尚未导出消息');box.append(m);if(e.html_rel){let h=document.createElement('a');h.href=e.html_rel;h.textContent='浏览聊天';box.append(h)}ls.append(box)}st.textContent=DATA.length+' 个联系对象／群聊，其中 '+DATA.filter(x=>x.has_export).length+' 个已有消息文件；当前筛选 '+all.length+' 项。'}for(const x of [q,k,a])x.addEventListener('input',show);show();</script></body></html>"""
(out/"index.html").write_text(page,encoding="utf-8")
with (out/"index.csv").open("w",encoding="utf-8-sig",newline="") as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0].keys()));w.writeheader();w.writerows(rows)
summary={"total":len(rows),"friends":sum(x["category"]=="friends" for x in rows),"groups":sum(x["category"]=="groups" for x in rows),"with_message_archive":sum(x["has_export"] for x in rows),"partial_sessions":sum(x["has_export"] and not x["full_file"] for x in rows),"messages_in_available_files":sum(x["messages"] for x in rows),"html_pages":sum(x["pages"] for x in rows)}
(out/"summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
print("QQ_LOCAL_VIEWER_COMPLETE",json.dumps(summary,ensure_ascii=True),flush=True)
