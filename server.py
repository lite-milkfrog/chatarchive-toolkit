"""ChatArchive MCP: read-only, loopback-only access to user-owned QQ/WeChat exports.
No send, login, key extraction, deleting, or bulk export tools.
"""
from __future__ import annotations
# pythonw.exe has no console streams; give Uvicorn safe writable streams.
import sys
if sys.stdout is None:
    sys.stdout = open(os.devnull, "w") if "os" in globals() else open("NUL", "w")
if sys.stderr is None:
    sys.stderr = sys.stdout
import hashlib, json, os, mimetypes, pathlib, urllib.request, urllib.error, socket, subprocess, time
from datetime import datetime, timezone
from typing import Literal
from threading import RLock
from mcp.server.fastmcp import FastMCP, Image

ROOT = pathlib.Path(os.environ.get("CHATARCHIVE_HOME") or pathlib.Path(__file__).resolve().parent).resolve()
_QQ_BASE = ROOT / "exports" / "QQ"
_QQ_DEFAULT = _QQ_BASE / "QCE-2026-10-25"
if not (_QQ_DEFAULT / "friends.json").is_file():
    _QQ_DEFAULT = _QQ_BASE / "current"
QQ = pathlib.Path(os.environ.get("CHATARCHIVE_QQ_ARCHIVE") or _QQ_DEFAULT).resolve()
WX = ROOT / "exports/WeChat"
MEDIA_ROOTS = [
    QQ / "resources",
    QQ / "native/pilot-large/resources",
    QQ / "native-export-pilot",
    WX / "media-samples",
    WX / "media-smoke",
]
MCP_PORT = 8988
mcp = FastMCP("ChatArchive", host="127.0.0.1", port=MCP_PORT,
              streamable_http_path="/mcp", json_response=True,
              stateless_http=True)

def _load(p: pathlib.Path):
    return json.loads(p.read_text(encoding="utf-8-sig"))

def _index(p: pathlib.Path):
    # Missing data on a new installation is not a successful read.
    if not p.is_file():
        return []
    rows = _load(p)
    if not isinstance(rows, list):
        raise ValueError("Invalid archive index")
    return rows

def _bound(n: int, high: int) -> int:
    return min(max(int(n), 0), high)

def _catalog(platform: str):
    if platform == "wechat":
        entries = _index(WX / "export_index.json")
        return [{"id": x["session_id"], "name": x.get("display_name") or x["session_id"],
                 "category": x.get("category","other"), "has_archive": bool(x.get("ok")),
                 "folder": x.get("relative_dir","")} for x in entries]
    if platform == "qq":
        rows = []
        for kind, filename, ident, display in (
            ("contacts","friends.json","uid",("remark","nick","uin")),
            ("groups","groups.json","groupCode",("groupName","remark"))):
            for x in _index(QQ / filename):
                uid = str(x.get(ident) or "")
                if not uid: continue
                name = next((str(x[k]) for k in display if x.get(k)), uid)
                suffix = hashlib.sha256((("1" if kind=="contacts" else "2")+":"+uid).encode()).hexdigest()[:20]
                folder = QQ / "chats" / ("friends" if kind=="contacts" else "groups")
                exists = any((folder / (suffix+ext)).is_file() for ext in (".jsonl",".partial.jsonl"))
                rows.append({"id":uid,"name":name,"category":kind,"has_archive":exists,"folder":""})
        return rows
    raise ValueError("platform must be 'qq' or 'wechat'")

def _lookup(platform: str, chat_id: str):
    return next((r for r in _catalog(platform) if r["id"] == chat_id), None)

def _archived_messages(platform: str, row: dict):
    if platform == "wechat":
        folder=(WX/row["folder"]).resolve()
        if not folder.is_relative_to(WX.resolve()): raise ValueError("invalid archive path")
        files=[p for p in sorted(folder.glob("*.json")) if p.is_file() and p.resolve().is_relative_to(folder)] if folder.is_dir() else []
        if not files: return [], False
        data=_load(files[0])
        return data.get("messages",[]) if isinstance(data,dict) else data, True
    kind = "1" if row["category"] == "contacts" else "2"
    suffix=hashlib.sha256((kind+":"+row["id"]).encode()).hexdigest()[:20]
    folder=QQ/"chats"/("friends" if kind=="1" else "groups")
    full=folder/(suffix+".jsonl")
    partial=folder/(suffix+".partial.jsonl")
    p=full if full.is_file() else partial
    if not p.is_file() or not p.resolve().is_relative_to(QQ): return [], False
    messages=[]
    with p.open(encoding="utf-8") as f:
        for line in f:
            try: messages.append(json.loads(line))
            except json.JSONDecodeError: continue
    return messages, full.is_file()

def _qq_preview(m: dict):
    elements=m.get("elements") or []
    words=[]; types=[]
    for e in elements:
        t=e.get("elementType")
        types.append(t)
        if isinstance(e.get("textElement"),dict):
            words.append(str(e["textElement"].get("content","")))
        elif t is not None:
            words.append("[non-text element "+str(t)+"]")
    return {"id":str(m.get("msgId") or m.get("msgSeq") or ""),
            "time":m.get("msgTime"),"sender":m.get("sendRemarkName") or m.get("sendNickName") or m.get("senderUid"),
            "text":"".join(words)[:2600],"element_types":types}

def _wx_preview(m: dict):
    return {"id":str(m.get("platformMessageId") or m.get("localId") or ""),
            "time":m.get("formattedTime") or m.get("createTime"),
            "sender":m.get("senderDisplayName") or m.get("senderUsername"),
            "type":m.get("type"),"text":str(m.get("content") or "")[:2600],
            "is_own":m.get("isSend"),"has_image_ref":bool(m.get("imageMd5"))}

def _preview(platform,m):
    return _wx_preview(m) if platform=="wechat" else _qq_preview(m)

def _qce_security_path():
    # Explicit opt-in only: user supplies the authorized QCE API configuration path.
    # Never search other accounts, logs, credential stores or client data.
    value = os.environ.get("CHATARCHIVE_QCE_AUTH_FILE")
    return pathlib.Path(value).expanduser().resolve() if value else ROOT / "runtime" / "qce-not-configured"
 
def _qce_auth_health(path=None):
    # Metadata only. Never return, log, or copy the credential itself.
    try:
        cfg=json.loads((path or _qce_security_path()).read_text(encoding="utf-8-sig"))
        expires=cfg.get("tokenExpired")
        if not isinstance(expires,str) or not expires:
            return {"state":"expiry_unknown"}
        expiry=datetime.fromisoformat(expires.replace("Z","+00:00"))
        if expiry.tzinfo is None:
            return {"state":"expiry_unknown"}
        remaining=int((expiry-datetime.now(timezone.utc)).total_seconds())
        return {"state":"expired" if remaining<=0 else ("expiring_soon" if remaining<86400 else "valid_by_clock"),
                "expires_at":expiry.isoformat(),"seconds_remaining":remaining}
    except (OSError, ValueError, TypeError, AttributeError):
        return {"state":"metadata_unavailable"}

def _live_qq(row: dict, page: int, limit: int, start_ms: int=0, end_ms: int|None=None):
    if end_ms is None: end_ms=int(time.time()*1000)
    # Only the existing local QCE service; never disclose its private token.
    # QCE records the exact security-config path used by its current process.
    # Read that local config in-process only; never return its credential.
    key=_qce_security_path()
    auth_health=_qce_auth_health(key)
    if auth_health["state"]=="expired":
        return {"error":"QCE access authorization expired","stage":"qce_authorization","auth_health":auth_health,
                "next_step":"Run the local authorized QCE native restart recovery; do not use archive as live data."}
    if not key.is_file(): return {"error":"QCE token not configured"}
    token=_load(key).get("accessToken")
    if not token: return {"error":"QCE token unavailable"}
    body={"peer":{"chatType":1 if row["category"]=="contacts" else 2,"peerUid":row["id"]},
          "page":page,"limit":limit,"filter":{"startTime":start_ms,"endTime":end_ms}}
    req=urllib.request.Request("http://127.0.0.1:40653/api/messages/fetch",
          data=json.dumps(body).encode("utf-8"),
          headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},
          method="POST")
    try:
        with urllib.request.urlopen(req,timeout=55) as res: doc=json.load(res)
        if not doc.get("success"): return {"error":"local QQ read failed"}
        d=doc.get("data") or {}
        return {"messages":[_qq_preview(x) for x in (d.get("messages") or [])[:limit]],
                "total_reported":d.get("totalCount"),"page":page,
                "has_next":d.get("hasNext"),"source":"qq_live_read_only"}
    except urllib.error.HTTPError as exc:
        health=_qce_auth_health(key)
        stage="qce_authorization" if exc.code in (401,403) else "qce_message_fetch"
        return {"error":"QQ QCE HTTP "+str(exc.code),"stage":stage,"http_status":exc.code,
                "auth_health":health,"window_start_ms":start_ms,"window_end_ms":end_ms,"page":page,"limit":limit,
                "next_step":"Check local QCE authorization or run its native recovery" if stage=="qce_authorization" else "Check QCE message service and retry once"}
    except Exception as exc:
        return {"error":"QQ QCE unavailable: "+type(exc).__name__, "stage":"qce_message_fetch", "timeout_seconds":55, "window_start_ms":start_ms,"window_end_ms":end_ms,"page":page,"limit":limit}

@mcp.tool()
def archive_status() -> dict:
    """Report actual local QQ/WeChat archive coverage and online read availability; no chat content."""
    result={}
    for platform in ("qq","wechat"):
        rows=_catalog(platform)
        result[platform]={"known_sessions":len(rows),
                          "archived_sessions":sum(bool(x["has_archive"]) for x in rows),
                          "by_category":{k:sum(x["category"]==k for x in rows)
                              for k in sorted({x["category"] for x in rows})}}
    result["index_available"]={"qq_contacts":(QQ/"friends.json").is_file(),"qq_groups":(QQ/"groups.json").is_file(),"wechat":(WX/"export_index.json").is_file()}
    result["notes"]="Archive coverage is not the same as complete historical coverage; missing indexes are explicitly marked; media may be missing."
    return result

@mcp.tool()
def list_conversations(platform: Literal["qq","wechat"], category: str="all",
                       keyword: str="", archived_only: bool=False,
                       offset: int=0, limit: int=40) -> dict:
    """List contacts, groups and chats with local archive status. No messages disclosed."""
    rows=_catalog(platform)
    if category!="all": rows=[x for x in rows if x["category"]==category]
    if archived_only: rows=[x for x in rows if x["has_archive"]]
    if keyword: rows=[x for x in rows if keyword.casefold() in (x["name"]+" "+x["id"]).casefold()]
    rows.sort(key=lambda x:x["name"].casefold())
    off=_bound(offset,100000);cap=_bound(limit,60)
    return {"total":len(rows),"offset":off,"items":[{k:v for k,v in x.items() if k!="folder"} for x in rows[off:off+cap]]}

@mcp.tool()
def read_messages(platform: Literal["qq","wechat"], chat_id: str,
                  offset: int=0, limit: int=30, qq_live: bool=False, page: int=1) -> dict:
    """Read a small window of a named conversation. QQ live mode only reads QCE; no bulk export."""
    row=_lookup(platform,chat_id)
    if row is None:return {"error":"Conversation not in known contacts/groups"}
    cap=max(1,_bound(limit,60))
    if qq_live:
        if platform!="qq":return {"error":"qq_live is only supported for QQ"}
        now_ms=int(time.time()*1000)
        start_ms=now_ms-7*86400*1000
        result=_live_qq(row,max(1,_bound(page,100)),cap,start_ms,now_ms)
        return dict(result,days=7,window_start_ms=start_ms,window_end_ms=now_ms)
    messages,complete=_archived_messages(platform,row)
    off=_bound(offset,10000000)
    return {"platform":platform,"chat_id":chat_id,"chat_name":row["name"],
            "source":"local_archive","archive_file_completed":complete,
            "archived_total":len(messages),"offset":off,
            "messages":[_preview(platform,m) for m in messages[off:off+cap]],
            "warning":"May not include all historical or synced messages."}

@mcp.tool()
def search_messages(platform: Literal["qq","wechat"], query: str,
                    chat_id: str="", limit: int=20) -> dict:
    """Search only saved archives, bounded results; no web service, no QCE full-history crawl."""
    needle=query.strip().casefold()
    if len(needle)<2:return {"error":"Search query needs at least 2 characters"}
    cap=max(1,_bound(limit,35));matches=[];checked=0
    for row in _catalog(platform):
        if chat_id and row["id"]!=chat_id:continue
        if not row["has_archive"]:continue
        msgs,_=_archived_messages(platform,row);checked+=1
        for m in msgs:
            view=_preview(platform,m)
            if needle in str(view.get("text") or "").casefold():
                matches.append({"chat_id":row["id"],"chat_name":row["name"],"message":view})
                if len(matches)>=cap:break
        if len(matches)>=cap:break
    return {"matches":matches,"max_results":cap,"archives_scanned":checked,
            "note":"Matches from saved local archives only; not all QQ/WeChat history."}

def _media_index():
    found={}
    for root in MEDIA_ROOTS:
        if not root.is_dir():continue
        for p in root.rglob("*"):
            if not p.is_file() or p.is_symlink():continue
            if p.suffix.lower() not in (".png",".jpg",".jpeg",".gif",".webp",".bmp",".mp4",".wav",".mp3",".ogg",".silk",".webm",".pdf"):
                continue
            resolved=p.resolve()
            if not resolved.is_relative_to(root.resolve()):continue
            rel=("qq" if root.is_relative_to(QQ) else "wechat")+"/"+p.relative_to(root).as_posix()
            rel=root.name+"/"+rel
            key=hashlib.sha256(rel.encode("utf-8")).hexdigest()[:20]
            found[key]={"path":resolved,"kind":"qq" if root.is_relative_to(QQ) else "wechat"}
    return found

@mcp.tool()
def list_attachments(platform: Literal["qq","wechat"], file_type: str="all",
                     limit: int=30, offset: int=0) -> dict:
    """List locally exported media; IDs are scoped and cannot access arbitrary computer files."""
    items=[]
    for key,data in _media_index().items():
        if data["kind"]!=platform:continue
        p=data["path"]
        if file_type!="all" and p.suffix.lower().lstrip(".")!=file_type.lower().lstrip("."):continue
        items.append({"media_id":key,"type":p.suffix.lower().lstrip("."),
                      "name":p.name[:100],"bytes":p.stat().st_size})
    items.sort(key=lambda x:x["name"])
    off=_bound(offset,100000);cap=_bound(limit,70)
    return {"total":len(items),"items":items[off:off+cap]}

@mcp.tool()
def attachment_info(media_id: str) -> dict:
    """Show local attachment metadata without exposing private configuration or arbitrary paths."""
    item=_media_index().get(media_id)
    if item is None:return {"error":"Unknown media ID"}
    p=item["path"]
    return {"media_id":media_id,"platform":item["kind"],"name":p.name,
            "size_bytes":p.stat().st_size,"mime_type":mimetypes.guess_type(p.name)[0],
            "can_preview_image":p.suffix.lower() in (".png",".jpg",".jpeg",".gif",".webp") and p.stat().st_size<=4*1024*1024}

@mcp.tool()
def view_image(media_id: str, frame: int=0):
    """Preview an exported image or a GIF frame as normalized PNG (up to 4 MiB source)."""
    item=_media_index().get(media_id)
    if item is None:return {"error":"Unknown media ID"}
    p=item["path"]
    if p.suffix.lower() not in (".png",".jpg",".jpeg",".gif",".webp",".bmp"):
        return {"error":"Not a supported image"}
    if p.stat().st_size>4*1024*1024:return {"error":"Image over 4 MiB preview limit"}
    from PIL import Image as PILImage
    import io
    try:
        with PILImage.open(p) as pic:
            count=getattr(pic,"n_frames",1)
            pic.seek(min(_bound(frame,120),count-1))
            im=pic.convert("RGBA" if "A" in pic.getbands() else "RGB")
            im.thumbnail((1600,1600))
            out=io.BytesIO()
            im.save(out,format="PNG")
            return Image(data=out.getvalue(),format="png")
    except (OSError,ValueError,EOFError):
        return {"error":"Image decoder could not open this exported resource"}


WEFLOW = pathlib.Path(os.environ.get("CHATARCHIVE_WEFLOW_EXE") or ROOT / "WeChat/WeFlowCLI/weflow-v5.0.1-windows-x64/weflow.exe")
QQ_LAUNCHER = ROOT / "QQ/NewNapCat/start_napcat.cmd"
def _port(port):
    try:
        with socket.create_connection(("127.0.0.1",port),timeout=0.6): return True
    except OSError: return False

_WX_LOCK = RLock()
def _weflow(*args):
    with _WX_LOCK:
        return _weflow_command(*args)

def _weflow_command(*args):
    if not WEFLOW.is_file(): return {"error":"WeFlow CLI not installed"}
    try:
        p=subprocess.run([str(WEFLOW),*args,"--json"],cwd=str(WEFLOW.parent),
                         capture_output=True,timeout=30,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        d=json.loads(p.stdout.decode("utf-8-sig"))
        if p.returncode or not d.get("success"):
            return {"error":"WeFlow live query failed; verify local WeChat data and authorization"}
        return {"data":d.get("data")}
    except Exception as e:
        return {"error":"WeFlow unavailable: "+type(e).__name__}

def _wx_profiles():
    result=_weflow("config","profiles")
    if "error" in result: return result
    rows=result.get("data")
    if not isinstance(rows,list): return {"error":"Unexpected WeFlow profile metadata"}
    return {"profiles":[{"profile":str(x.get("name","")), "wxid":str(x.get("wxid","")),
                         "current":bool(x.get("current")), "authorized":bool(x.get("complete") and x.get("decryptKey")),
                         "images_authorized":bool(x.get("imageKeys"))}
                        for x in rows if isinstance(x,dict) and x.get("name")]}

def _wx_route(profile, operation):
    # All gateway WeFlow calls share the same lock because native CLI profile
    # selection is global. No selection occurs for unauthorized profiles.
    with _WX_LOCK:
        meta=_wx_profiles()
        if "error" in meta: return meta
        rows=meta["profiles"]
        matches=[r for r in rows if profile in (r["profile"],r["wxid"])]
        current=[r for r in rows if r["current"]]
        if len(matches)!=1 or len(current)!=1:
            return {"error":"Unknown or ambiguous WeFlow profile","profiles":rows}
        selected=matches[0]; original=current[0]
        if not selected["authorized"]:
            return {"error":"WeChat profile requires local authorization","wechat_profile":selected["profile"],"wxid":selected["wxid"]}
        switched=selected["profile"]!=original["profile"]
        def active():
            check=_wx_profiles()
            return [r for r in check.get("profiles",[]) if r["current"]]
        def is_active(expected):
            a=active()
            return len(a)==1 and a[0]["profile"]==expected["profile"] and a[0]["wxid"]==expected["wxid"]
        result={"error":"WeChat account routing failed"}
        restore_ok=True
        try:
            if switched:
                changed=_weflow("config","set","current_profile",selected["profile"])
                if "error" in changed: return changed
            if not is_active(selected): return {"error":"WeChat account verification failed"}
            tested=_weflow("db","test")
            if "error" in tested or not (tested.get("data") or {}).get("connected"):
                return {"error":"WeChat database not ready","wechat_profile":selected["profile"]}
            directory=pathlib.Path(str(tested["data"].get("accountDir",""))).name
            if not directory or not (directory==selected["wxid"] or directory.startswith(selected["wxid"]+"_")):
                return {"error":"WeChat database account mismatch"}
            result=operation()
            if not is_active(selected):
                result={"error":"WeChat profile changed during query; results discarded"}
            else:
                result=dict(result,wechat_profile=selected["profile"],wxid=selected["wxid"])
        finally:
            if switched:
                # Avoid overwriting an unrelated concurrent external profile change.
                if is_active(selected):
                    restored=_weflow("config","set","current_profile",original["profile"])
                    restore_ok="error" not in restored and is_active(original)
                elif not is_active(original):
                    restore_ok=False
        if not restore_ok: return {"error":"WeFlow profile restoration not confirmed; results discarded"}
        return result

@mcp.tool()
def connection_status(check_wechat: bool=False)->dict:
    """Check QQ QCE and MCP ports; optionally test WeChat live session metadata. No chat bodies, no launches."""
    qq_ready=_port(40653)
    result={"mcp_listening":_port(8988),"qq_qce_listening":qq_ready,
            "qq_qce_url":"http://127.0.0.1:40653/qce",
            "qq_launcher_exists":QQ_LAUNCHER.is_file(),"wechat_cli_exists":WEFLOW.is_file(),
            "note":"A listening port does not prove login; verify by reading the requested conversation."}
    result["qq_auth_health"]=_qce_auth_health()
    if result["qq_auth_health"]["state"]=="expired":
        result["qq_next_step"]="QCE authorization expired; run the authorized local native restart recovery."
    elif not qq_ready: result["qq_next_step"]="Start correct NewNapCat/QCE; if duplicate login, exit ordinary QQ normally and retry."
    if check_wechat:
        with _WX_LOCK:
            meta=_wx_profiles()
            result["wechat_profiles"]=meta.get("profiles",[])
            w=_wx_route("default",lambda: _weflow("chat","sessions","--limit","1"))
            result["wechat_live_available"]="error" not in w
            if "error" in w: result["wechat_error"]=w["error"]
    return result

@mcp.tool()
def start_qq_exporter()->dict:
    """Report QCE readiness; use the user-confirmed local GUI launcher to start."""
    if _port(40653):
        health = _qce_auth_health()
        return {"status":"listening_live_read_unverified","url":"http://127.0.0.1:40653/qce","auth_health":health}
    return {"status":"not_listening","next_step":"Run Start.cmd and choose the existing QQ QCE entry after user approval."}


def _resolve_recent(platform,chat):
    query=chat.strip().casefold()
    if not query:return None,{"error":"Specify a contact or group"}
    if platform=="wechat":
        w=_weflow("chat","sessions")
        if "error" in w:return None,w
        rows=[{"id":str(x.get("username","")),"name":str(x.get("displayName") or x.get("username","")),
               "category":"groups" if str(x.get("username","")).endswith("@chatroom") else "contacts"} for x in (w.get("data") or []) if isinstance(x,dict)]
    else:
        rows=_catalog("qq")
        aliases={}
        for x in _index(QQ/"friends.json"):
            aliases[str(x.get("uid",""))]=[str(x.get(k) or "") for k in ("uin","nick","remark")]
        for row in rows:row["aliases"]=aliases.get(row["id"],[])
    def keys(r):return [str(r["id"]).casefold(),str(r["name"]).casefold()]+[x.casefold() for x in r.get("aliases",[])]
    exact=[r for r in rows if query in keys(r)]
    matches=exact or [r for r in rows if any(query in k for k in keys(r))]
    if len(matches)!=1:return None,{"error":"Conversation not found" if not matches else "Ambiguous conversation; choose exact ID",
                                   "matches":[{k:r[k] for k in ("id","name","category")} for r in matches[:10]]}
    return matches[0],None

@mcp.tool()
def read_recent(platform: Literal["qq","wechat"], chat: str, days: int=7, page: int=1, limit: int=60)->dict:
    """Read latest actual local QQ or WeChat messages for ONE named contact/group. WeChat: use profile::contact or wxid::contact; unqualified names use default. Bounded page; never silently uses archive. Explicit requests only."""
    if platform=="wechat":
        profile, sep, contact=chat.partition("::")
        if not sep: profile,contact="default",chat
        if not profile.strip() or not contact.strip(): return {"error":"Specify WeChat profile and contact"}
        return _wx_route(profile.strip(), lambda: _read_recent_impl(platform,contact,days,page,limit))
    return _read_recent_impl(platform,chat,days,page,limit)

def _read_recent_impl(platform,chat,days,page,limit):
    days=max(1,min(int(days),30));page=max(1,min(int(page),100));limit=max(1,min(int(limit),60))
    now=time.time();cutoff=now-days*86400
    if platform=="qq" and not _port(40653):
        return {"error":"QCE not listening","next_step":"connection_status; explicitly start_qq_exporter if requested. Existing login may block startup."}
    row,err=_resolve_recent(platform,chat)
    if err:return err
    if platform=="qq":
        result=_live_qq(row,page,limit,int(cutoff*1000),int(now*1000))
        return dict(result,chat_name=row["name"],chat_id=row["id"],days=days)
    w=_weflow("chat","messages",row["id"],"--limit",str(limit),"--offset",str((page-1)*limit),"--parsed")
    if "error" in w:return w
    raw=w.get("data") or []
    out=[]
    for m in raw:
        ts=m.get("createTime")
        try:
            t=float(ts);t=t/1000 if t>1e11 else t
        except (ValueError,TypeError):t=None
        if t is not None and t<cutoff:continue
        content=m.get("parsedContent") or m.get("rawContent") or ""
        if not isinstance(content,str):content=json.dumps(content,ensure_ascii=False)
        out.append({"id":str(m.get("localId","")),"time":ts,"sender":m.get("senderUsername"),
                    "is_own":m.get("isSend"),"type":m.get("localType"),"text":content[:2600]})
    return {"source":"wechat_live_local_db","chat_name":row["name"],"chat_id":row["id"],
            "days":days,"page":page,"messages":out,"has_next":len(raw)==limit and len(out)==len(raw),
            "note":"Latest local synced data only; not necessarily complete cloud history."}


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--stdio",action="store_true")
    args=parser.parse_args()
    mcp.run(transport="stdio" if args.stdio else "streamable-http")
