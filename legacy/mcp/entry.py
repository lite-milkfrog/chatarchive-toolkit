"""Packaged ChatArchive read-only MCP, CLI sync and import entry point."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
from urllib import request


ROOT = pathlib.Path(os.environ.get("CHATARCHIVE_HOME") or pathlib.Path(sys.executable).parent.parent).resolve()
QQ = ROOT / "exports" / "QQ" / "current"
WX = ROOT / "exports" / "WeChat"


def _load(path: pathlib.Path, default):
    if not path.is_file():
        return default
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sync_qq():
    """Only fetch group/contact metadata from an already-authorized QCE."""
    key = pathlib.Path.home() / ".qq-chat-exporter" / "security.json"
    if not key.is_file():
        raise RuntimeError("QCE security.json not found; finish local QCE setup first")
    token = _load(key, {}).get("accessToken")
    if not token:
        raise RuntimeError("QCE token unavailable")
    QQ.mkdir(parents=True, exist_ok=True)
    for kind, route, field in (
        ("friends", "/api/friends", "friends"),
        ("groups", "/api/groups", "groups"),
    ):
        rows, page = [], 1
        while page <= 20:
            query = f"?page={page}&limit=500"
            req = request.Request(
                "http://127.0.0.1:40653" + route + query,
                headers={"Authorization": f"Bearer {token}"},
            )
            with request.urlopen(req, timeout=25) as res:
                response = json.load(res)
            if not response.get("success"):
                raise RuntimeError(f"QCE {kind} endpoint returned unsuccessful result")
            data = response.get("data") or {}
            rows.extend(data.get(field) or [])
            if not data.get("hasNext"):
                break
            page += 1
        path = QQ / f"{kind}.json"
        # Preserve chats imported from an older device or an export file.
        key = "uid" if kind == "friends" else "groupCode"
        known = {str(x.get(key)): x for x in _load(path, []) if isinstance(x, dict)}
        for item in rows:
            if isinstance(item, dict) and item.get(key):
                known[str(item[key])] = item
        rows = list(known.values())
        tmp = path.with_suffix(".json.part")
        tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
        print(f"SYNC_OK {kind} {len(rows)}", flush=True)


def import_qq(folder: pathlib.Path):
    """Import QCE native group/private JSON without modifying the QQ client."""
    if not folder.is_dir():
        raise RuntimeError("Select a folder of QCE exported JSON files")
    QQ.mkdir(parents=True, exist_ok=True)
    names = {
        "friends": {str(x.get("uid")): x for x in _load(QQ / "friends.json", [])
                    if isinstance(x, dict) and x.get("uid")},
        "groups": {str(x.get("groupCode")): x for x in _load(QQ / "groups.json", [])
                   if isinstance(x, dict) and x.get("groupCode")},
    }
    imported, skipped = 0, 0
    for file in sorted(folder.rglob("*.json")):
        if file.is_symlink() or file.stat().st_size > 256 * 1024 * 1024:
            continue
        try:
            doc = _load(file, {})
        except (OSError, ValueError):
            continue
        if not isinstance(doc, dict) or not isinstance(doc.get("messages"), list):
            continue
        meta = doc.get("chatInfo") or {}
        if not isinstance(meta, dict):
            continue
        kind = str(meta.get("type") or "").lower()
        if kind not in ("private", "group"):
            continue
        peer = str(meta.get("peerUid") or "").strip()
        if not peer or not all(ch.isalnum() or ch in "_-" for ch in peer):
            continue
        category = "groups" if kind == "group" else "friends"
        prefix = "2:" if kind == "group" else "1:"
        suffix = hashlib.sha256((prefix + peer).encode()).hexdigest()[:20]
        dest = QQ / "chats" / category / (suffix + ".jsonl")
        if dest.is_file() or dest.with_suffix(".partial.jsonl").is_file():
            skipped += 1
            continue
        messages = []
        for msg in doc["messages"]:
            if not isinstance(msg, dict):
                continue
            content = msg.get("content") or {}
            sender = msg.get("sender") or {}
            if not isinstance(content, dict):
                content = {}
            if not isinstance(sender, dict):
                sender = {}
            messages.append({
                "msgId": msg.get("id"),
                "msgTime": msg.get("timestamp") or msg.get("time"),
                "sendNickName": sender.get("name") or sender.get("nickname"),
                "senderUid": sender.get("uid"),
                "elements": [{"textElement": {"content": str(content.get("text") or "")}}],
            })
        if not messages:
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        temp = dest.with_suffix(".jsonl.part")
        with temp.open("w", encoding="utf-8") as writer:
            for msg in messages:
                writer.write(json.dumps(msg, ensure_ascii=False) + "\n")
        os.replace(temp, dest)
        # Save unmodified export as well, preserving rich structured media refs.
        backup = QQ / "native-imports" / (suffix + ".json")
        backup.parent.mkdir(parents=True, exist_ok=True)
        backup.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")
        display = str(meta.get("name") or peer)
        if category == "groups":
            names[category].setdefault(peer, {"groupCode": peer, "groupName": display})
        else:
            names[category].setdefault(peer, {"uid": peer, "remark": display})
        imported += 1
    for category, target in names.items():
        path = QQ / (category + ".json")
        temp = path.with_suffix(".json.part")
        temp.write_text(json.dumps(list(target.values()), ensure_ascii=False, indent=2),
                        encoding="utf-8")
        os.replace(temp, path)
    print(f"IMPORT_QQ_OK conversations={imported} existing_skipped={skipped}", flush=True)
    if imported == 0 and skipped == 0:
        raise RuntimeError("No supported QCE native JSON export found")


def import_wechat(folder: pathlib.Path):
    """Import selected exports; never walk an original WeChat database."""
    if not folder.is_dir():
        raise RuntimeError("Select a directory containing exported JSON files")
    index_path = WX / "export_index.json"
    rows = _load(index_path, [])
    current = {str(x.get("session_id")): x for x in rows
               if isinstance(x, dict) and x.get("session_id")}
    count = 0
    for p in sorted(folder.rglob("*.json")):
        if p.is_symlink() or p.stat().st_size > 64 * 1024 * 1024:
            continue
        if p.name.lower() in ("config.json", "security.json", "settings.json"):
            continue
        try:
            data = _load(p, [])
        except (OSError, ValueError):
            continue
        if isinstance(data, dict):
            items = data.get("messages")
            if not isinstance(items, list) and isinstance(data.get("data"), dict):
                items = data["data"].get("messages")
            ident = str(data.get("session_id") or data.get("sessionId")
                        or data.get("talker") or data.get("chat_id") or p.stem)
            name = str(data.get("display_name") or data.get("chat_name")
                       or data.get("name") or ident)
        elif isinstance(data, list):
            items = data
            ident = p.stem
            name = ident
        else:
            continue
        if not isinstance(items, list) or not items or not all(isinstance(x, dict) for x in items):
            continue
        short = hashlib.sha256(ident.encode("utf-8")).hexdigest()[:20]
        dst = WX / "messages" / short
        dst.mkdir(parents=True, exist_ok=True)
        out = dst / "messages.json"
        if out.is_file():
            # Keep the first import until the user explicitly decides to
            # replace it; never silently overwrite their historical archive.
            print("SKIP_EXISTING", ident, flush=True)
            continue
        out.write_text(json.dumps({"messages": items}, ensure_ascii=False), encoding="utf-8")
        current[ident] = {
            "session_id": ident, "display_name": name,
            "category": "groups" if ident.endswith("@chatroom") else "contacts",
            "ok": True, "relative_dir": "messages/" + short,
        }
        count += 1
    WX.mkdir(parents=True, exist_ok=True)
    tmp = index_path.with_suffix(".json.part")
    tmp.write_text(json.dumps(list(current.values()), ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, index_path)
    print("IMPORT_WECHAT_OK", count, flush=True)
    if count == 0 and not current:
        raise RuntimeError("No supported per-conversation JSON exports found")


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--stdio", action="store_true")
    group.add_argument("--sync-qq", action="store_true")
    group.add_argument("--import-wechat", metavar="FOLDER", type=pathlib.Path)
    group.add_argument("--import-qq", metavar="FOLDER", type=pathlib.Path)
    group.add_argument("--dashboard", action="store_true")
    group.add_argument("--check", action="store_true")
    ap.add_argument("--dashboard-port", type=int, default=43872, help=argparse.SUPPRESS)
    args = ap.parse_args()
    os.environ["CHATARCHIVE_HOME"] = str(ROOT)
    QQ.mkdir(parents=True, exist_ok=True)
    WX.mkdir(parents=True, exist_ok=True)
    for file in (QQ / "friends.json", QQ / "groups.json", WX / "export_index.json"):
        if not file.exists():
            file.write_text("[]", encoding="utf-8")
    if args.sync_qq:
        sync_qq()
        return
    if args.import_wechat:
        import_wechat(args.import_wechat)
        return
    if args.import_qq:
        import_qq(args.import_qq)
        return
    if args.check:
        print(json.dumps({
            "ok": True, "root": str(ROOT),
            "qq_contacts": len(_load(QQ / "friends.json", [])),
            "qq_groups": len(_load(QQ / "groups.json", [])),
            "wechat_archives": len(_load(WX / "export_index.json", []))
        }, ensure_ascii=False))
        return
    if args.dashboard:
        from dashboard_server import run
        if not 1024 <= args.dashboard_port <= 65535:
            ap.error("dashboard port must be between 1024 and 65535")
        run(ROOT, port=args.dashboard_port)
        return
    import server
    server.mcp.run(transport="stdio" if args.stdio else "streamable-http")


if __name__ == "__main__":
    main()
