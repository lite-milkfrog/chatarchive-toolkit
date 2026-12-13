"""Synthetic-only read, empty installation and media tests. No live services."""
import os, sys, tempfile, json, hashlib, unittest, importlib
from pathlib import Path
from unittest.mock import patch
from PIL import Image
class PortableTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
        self.env=patch.dict(os.environ,{"CHATARCHIVE_HOME":str(self.root),"CHATARCHIVE_QCE_AUTH_FILE":"","CHATARCHIVE_QQ_ARCHIVE":""})
        self.env.start()
        sys.modules.pop("server",None)
        self.s=importlib.import_module("server")
    def tearDown(self):
        sys.modules.pop("server",None)
        self.env.stop();self.tmp.cleanup()
    def fixture(self,rel,value):
        f=self.root/rel;f.parent.mkdir(parents=True,exist_ok=True)
        f.write_text(json.dumps(value,ensure_ascii=False),encoding="utf-8")
        return f
    def test_empty(self):
        r=self.s.archive_status()
        self.assertEqual(r["qq"]["known_sessions"],0)
        self.assertFalse(r["index_available"]["wechat"])
        self.assertEqual(self.s._qce_auth_health()["state"],"metadata_unavailable")
    def test_legacy_qq_archive(self):
        self.fixture("exports/QQ/current/friends.json",[{"uid":"test-qq","nick":"Synthetic contact"}])
        self.fixture("exports/QQ/current/groups.json",[])
        name=hashlib.sha256(b"1:test-qq").hexdigest()[:20]
        f=self.root/"exports/QQ/current/chats/friends"/(name+".jsonl")
        f.parent.mkdir(parents=True);f.write_text(json.dumps({"msgId":"synthetic","elements":[{"elementType":1,"textElement":{"content":"synthetic QQ message"}}]})+"\n",encoding="utf-8")
        r=self.s.read_messages("qq","test-qq")
        self.assertEqual(r["messages"][0]["text"],"synthetic QQ message")
        self.assertEqual(r["source"],"local_archive")
        self.assertEqual(len(self.s.search_messages("qq","synthetic")["matches"]),1)
    def test_wechat_archive_and_media(self):
        self.fixture("exports/WeChat/export_index.json",[{"session_id":"test-wx","display_name":"Synthetic WX","category":"contacts","ok":True,"relative_dir":"test"}])
        self.fixture("exports/WeChat/test/chat.json",{"messages":[{"localId":"fake","content":"synthetic WeChat message"}]})
        r=self.s.read_messages("wechat","test-wx")
        self.assertEqual(r["messages"][0]["text"],"synthetic WeChat message")
        img=self.root/"exports/WeChat/media-samples/synthetic.png"
        img.parent.mkdir(parents=True);Image.new("RGB",(2,2)).save(img)
        a=self.s.list_attachments("wechat")
        self.assertEqual(a["total"],1)
        self.assertTrue(self.s.attachment_info(a["items"][0]["media_id"])["can_preview_image"])
    def test_native_qq_catalog_preference(self):
        self.fixture("exports/QQ/QCE-2026-10-25/friends.json",[{"uid":"native","nick":"Synthetic Native"}])
        self.fixture("exports/QQ/current/friends.json",[{"uid":"legacy"}])
        self.s=importlib.reload(self.s)
        self.assertEqual(self.s.list_conversations("qq")["items"][0]["id"],"native")
if __name__=="__main__":unittest.main()
