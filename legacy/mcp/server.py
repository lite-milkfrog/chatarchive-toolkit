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
import hashlib, json, os, mimetypes, pathlib, urllib.request
from typing import Literal
from mcp.server.fastmcp import FastMCP, Image

ROOT = pathlib.Path(os.environ.get("CHATARCHIVE_HOME") or pathlib.Path(__file__).resolve().parent.parent).resolve()
QQ = ROOT / "exports" / "QQ" / "current"
WX = ROOT / "exports" / "WeChat"
MEDIA_ROOTS = [QQ / "resources", WX / "media-samples"]
MCP_PORT = 8988
mcp = FastMCP("ChatArchive", host="127.0.0.1", port=MCP_PORT,
              streamable_http_path="/mcp", json_response=True,
              stateless_http=True)

def _load(p: pathlib.Path):
    return json.loads(p.read_text(encoding="utf-8"))

def _bound(n: int, high: int) -> int:
    return min(max(int(n), 0), high)

def _catalog(platform: str):
    if platform == "wechat":
        entries = _load(WX / "export_index.json")
        return [{"id": x["session_id"], "name": x.get("display_name") or x["session_id"],
                 "category": x.get("category","other"), "has_archive": bool(x.get("ok")),
                 "folder": x.get("relative_dir","")} for x in entries]
    if platform == "qq":
        rows = []
        for kind, filename, ident, display in (
            ("contacts","friends.json","uid",("remark","nick","uin")),
            ("groups","groups.json","groupCode",("groupName","remark"))):
            for x in _load(QQ / filename):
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
        files=list(folder.glob("*.json")) if folder.is_dir() else []
        if not files: return [], False
        data=_load(files[0])
        return data.get("messages",[]) if isinstance(data,dict) else data, True
    kind = "1" if row["category"] == "contacts" else "2"
    suffix=hashlib.sha256((kind+":"+row["id"]).encode()).hexdigest()[:20]
    folder=QQ/"chats"/("friends" if kind=="1" else "groups")
    full=folder/(suffix+".jsonl")
    partial=folder/(suffix+".partial.jsonl")
    p=full if full.is_file() else partial
    if not p.is_file(): return [], False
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

def _live_qq(row: dict, page: int, limit: int):
    # Only the existing local QCE service; never disclose its private token.
    key=pathlib.Path.home()/".qq-chat-exporter/security.json"
    if not key.is_file(): return {"error":"QCE token not configured"}
    token=_load(key).get("accessToken")
    if not token: return {"error":"QCE token unavailable"}
    body={"peer":{"chatType":1 if row["category"]=="contacts" else 2,"peerUid":row["id"]},
          "page":page,"limit":limit,"filter":{"startTime":0,"endTime":4102444800000}}
    req=urllib.request.Request("http://127.0.0.1:40653/api/messages/fetch",
          data=json.dumps(body).encode("utf-8"),
          headers={"Authorization":"Bearer "+token,"Content-Type":"application/json"},
          method="POST")
    try:
        with urllib.request.urlopen(req,timeout=18) as res: doc=json.load(res)
        if not doc.get("success"): return {"error":"local QQ read failed"}
        d=doc.get("data") or {}
        return {"messages":[_qq_preview(x) for x in (d.get("messages") or [])[:limit]],
                "total_reported":d.get("totalCount"),"page":page,
                "has_next":d.get("hasNext"),"source":"qq_live_read_only"}
    except Exception as exc:
        return {"error":"QQ QCE unavailable: "+type(exc).__name__}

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
    result["notes"]="Archive coverage is not the same as complete historical coverage; media may be missing."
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
        return _live_qq(row,max(1,_bound(page,10000)),cap)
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
            rel=p.relative_to(ROOT).as_posix()
            key=hashlib.sha256(rel.encode("utf-8")).hexdigest()[:20]
            found[key]={"path":p,"kind":"qq" if str(p).startswith(str(QQ)) else "wechat"}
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

if __name__=="__main__":
    mcp.run(transport="streamable-http")
