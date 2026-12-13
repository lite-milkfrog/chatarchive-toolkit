from pathlib import Path
import json,csv,collections,datetime,html
import argparse
parser=argparse.ArgumentParser(description="Build local HTML from explicitly selected existing archive only")
parser.add_argument("archive_dir",type=Path)
args=parser.parse_args()
base=args.archive_dir.resolve()
if not base.is_dir():raise SystemExit("Archive directory does not exist")

src=base/"export_index.json"
entries=json.loads(src.read_text(encoding="utf-8"))
rows=[]
bycat=collections.Counter()
errors=collections.Counter()
total_msgs=0
for x in entries:
    kind=x.get("category","other")
    display=x.get("display_name") or "(未命名会话)"
    directory=base/x["relative_dir"]
    fs=list(directory.glob("*.json")) if directory.is_dir() else []
    hs=list(directory.glob("*.html")) if directory.is_dir() else []
    count=None
    if x.get("ok") and fs:
        try:
            data=json.loads(fs[0].read_text(encoding="utf-8"))
            messages=data.get("messages",[]) if isinstance(data,dict) else data
            count=len(messages)
            total_msgs+=count
            bycat[kind]+=1
        except Exception as e:
            errors[type(e).__name__]+=1
    rows.append({
        "category":kind, "display_name":display, "count":count,
        "status":"导出成功" if (count is not None and hs) else "无可用消息或导出失败",
        "json":fs[0].relative_to(base).as_posix() if fs else "",
        "html":hs[0].relative_to(base).as_posix() if hs else "",
        "session_id":x.get("session_id","")
    })
rows.sort(key=lambda x:(x["category"],-(x["count"] or 0),x["display_name"]))
fields=["category","display_name","count","status","json","html","session_id"]
for kind in ["all","contacts","groups","official","other"]:
    sub=rows if kind=="all" else [x for x in rows if x["category"]==kind]
    with (base/("index-"+kind+".csv")).open("w",encoding="utf-8-sig",newline="") as fp:
        w=csv.DictWriter(fp,fieldnames=fields);w.writeheader();w.writerows(sub)
serial=json.dumps(rows,ensure_ascii=True,separators=(",",":")).replace("<",r"\u003c").replace(">",r"\u003e").replace("&",r"\u0026")
markup="""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>微信聊天归档 · 本地离线索引</title>
<style>
:root{color-scheme:light dark;font-family:system-ui,-apple-system,"Microsoft YaHei",sans-serif}
*{box-sizing:border-box}body{margin:0;background:#f6f7f9;color:#182230}
header{background:#17242c;color:#fff;padding:25px max(22px,calc((100vw - 1120px)/2))}
h1{font-size:24px;margin:0 0 8px}header p{color:#b9d1dd;margin:0}
main{max-width:1120px;margin:0 auto;padding:24px 20px}
.stats{display:flex;flex-wrap:wrap;gap:12px;margin-bottom:18px}.stat{background:#fff;border:1px solid #e0e4e9;border-radius:10px;padding:12px 16px;flex:1;min-width:140px}
.num{font-size:25px;font-weight:750}.lbl{font-size:13px;color:#536171}
.controls{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
input,select{padding:10px 12px;border:1px solid #ced5dd;border-radius:8px;background:#fff;color:#182230;font:inherit}
input{flex:1;min-width:220px}
section{background:#fff;border:1px solid #e0e4e9;border-radius:10px;overflow:hidden}
.item{padding:13px 16px;border-top:1px solid #e8ebef;display:flex;align-items:center;gap:14px}
.item:first-child{border-top:none}.title{font-size:15px;font-weight:600;word-break:break-word}
.desc{color:#6a7481;font-size:12px;margin-top:4px}
.actions{margin-left:auto;display:flex;gap:8px;white-space:nowrap}
a{color:#1859a8;text-decoration:none}a:hover{text-decoration:underline}
.tag{font-size:12px;background:#edf3f7;color:#44566a;border-radius:99px;padding:4px 8px}
.meta{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-top:6px}
.note{font-size:13px;color:#5c6673;margin:14px 0;line-height:1.7}
#paging{padding:16px;display:flex;gap:10px;align-items:center;justify-content:center}
button{padding:8px 12px;border:1px solid #ccd5dd;border-radius:7px;background:white;color:#182230;cursor:pointer}
button:disabled{opacity:.35;cursor:not-allowed}
@media(prefers-color-scheme:dark){body{background:#111820;color:#e6edf3}header{background:#080f15}header p{color:#a9c1cd}.stat,section,input,select,button{background:#1c2732;color:#e6edf3;border-color:#344250}.lbl,.desc,.note{color:#a5b1bd}.item{border-color:#303c47}.tag{background:#263d4f;color:#bbd8ec}a{color:#87b9fa}}
</style></head><body>
<header><h1>微信聊天记录 · 本地归档</h1><p>按好友、群聊分类检索 · 直接打开导出的 HTML / JSON · 完全离线，无外部上传</p></header>
<main>
<div class="stats"><div class="stat"><div class="num" id="total">—</div><div class="lbl">会话目录</div></div>
<div class="stat"><div class="num" id="success">—</div><div class="lbl">已有消息归档</div></div>
<div class="stat"><div class="num" id="msgs">—</div><div class="lbl">已导出消息记录</div></div></div>
<div class="controls"><input id="search" placeholder="搜索好友备注、群名或会话 ID" autocomplete="off">
<select id="category"><option value="all">全部分类</option><option value="contacts">好友</option><option value="groups">群聊</option><option value="official">公众号</option><option value="other">其他</option></select>
<select id="status"><option value="all">全部状态</option><option value="yes">已导出正文</option><option value="no">未导出正文</option></select></div>
<div id="info" class="note"></div><section id="list"></section>
<div id="paging"><button id="prev">上一页</button><span id="pageinfo"></span><button id="next">下一页</button></div>
<p class="note">所有文件保留在这台电脑的 D 盘。导出成功只代表当前数据库有可解析的聊天正文，不保证漫游历史、旧设备记录或未下载媒体完整。若浏览器限制本地文件访问，可直接使用“复制路径”后的 CSV 索引查找对应文件。</p>
</main>
<script>
const DATA=__DATA__;
const labels={contacts:"好友",groups:"群聊",official:"公众号",other:"其他"};
let current=[],page=0;const size=40;
const $=id=>document.getElementById(id);
const number=n=>Number(n).toLocaleString("zh-CN");
function render(){
const term=$("search").value.trim().toLocaleLowerCase(),cat=$("category").value,st=$("status").value;
current=DATA.filter(x=>(cat==="all"||x.category===cat)&&(st==="all"||(st==="yes" ? x.count!==null:x.count===null))&&(!term||(x.display_name+" "+x.session_id).toLocaleLowerCase().includes(term)));
$("info").textContent="找到 "+number(current.length)+" 个会话；选择“已导出正文”可直接打开本地 HTML 或 JSON。";
const root=$("list");root.replaceChildren();
const chunk=current.slice(page*size,(page+1)*size);
for(const item of chunk){
const el=document.createElement("div");el.className="item";
const body=document.createElement("div");body.style.flex="1";
const title=document.createElement("div");title.className="title";title.textContent=item.display_name;
const meta=document.createElement("div");meta.className="meta";
const tag=document.createElement("span");tag.className="tag";tag.textContent=labels[item.category]||"其他";
const subtitle=document.createElement("span");subtitle.className="desc";subtitle.textContent=item.count!==null?number(item.count)+" 条消息":"当前无消息归档";
meta.append(tag,subtitle);body.append(title,meta);
const actions=document.createElement("div");actions.className="actions";
for(const [label,path] of [["浏览",item.html],["JSON",item.json]]){if(!path)continue;const a=document.createElement("a");a.textContent=label;a.href=path;a.target="_blank";a.rel="noopener";actions.append(a)}
el.append(body,actions);root.append(el)
}
$("pageinfo").textContent=current.length?(page+1)+" / "+Math.ceil(current.length/size):"0 / 0";
$("prev").disabled=page===0;$("next").disabled=(page+1)*size>=current.length;
}
$("total").textContent=number(DATA.length);
$("success").textContent=number(DATA.filter(x=>x.count!==null).length);
$("msgs").textContent=number(DATA.reduce((a,x)=>a+(x.count||0),0));
for(const id of ["search","category","status"])$(id).addEventListener("input",()=>{page=0;render()});
$("prev").onclick=()=>{page=Math.max(0,page-1);render();scrollTo(0,0)};
$("next").onclick=()=>{page++;render();scrollTo(0,0)};
render();
</script></body></html>"""
markup=markup.replace("__DATA__",serial)
out=base/"START-HERE.html";out.write_text(markup,encoding="utf-8")
summary={"sessions":len(rows),"archived":sum(x["count"] is not None for x in rows),"unarchived":sum(x["count"] is None for x in rows),"message_total":total_msgs,"archived_by_category":dict(bycat),"parse_errors":dict(errors),"page_bytes":out.stat().st_size,"csv_files":5}
(base/"audit-summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding="utf-8")
print("ARCHIVE_INDEX_READY",json.dumps(summary,ensure_ascii=True),flush=True)
