"""Operator integration tests; run from repo root: python3 -m unittest discover -s ops."""
import contextlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
from types import SimpleNamespace
import tempfile
import threading
import unittest
from unittest.mock import patch
import urllib.error

import admin

class FixtureModel(BaseHTTPRequestHandler):
    count=0
    def log_message(self, *args):
        pass
    def do_POST(self):
        FixtureModel.count+=1
        if self.path=="/redirect/chat/completions":
            self.send_response(302)
            self.send_header("Location","/destination/chat/completions")
            self.end_headers()
            return
        if self.path=="/fail/chat/completions":
            self.send_response(503);self.end_headers()
            return
        payload=json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        target=json.loads(payload["messages"][1]["content"])["target_lines"]
        result={"lines":[{"hi":" ".join(["शब्द"]*len(l["tokens"])),
                          "roman":" ".join(["shabd"]*len(l["tokens"])),
                          "glosses":["परीक्षण"]*len(l["tokens"])} for l in target],
                "translation_hi":"सिर्फ़ परीक्षण","interpretation_hi":"सिर्फ़ परीक्षण","themes":[]}
        if self.path=="/bad/chat/completions":
            result["lines"][0]["glosses"][0]=42
        body=json.dumps({"choices":[{"message":{"content":json.dumps(result,ensure_ascii=False)}}]}).encode()
        self.send_response(200);self.end_headers();self.wfile.write(body)

class OperatorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        folder=self.root/"data/poetry/generated"
        folder.mkdir(parents=True)
        rows=[]
        for rid in ("aa","bb"):
            record={"id":rid,"title_ur":"دل جان","source_url":"https://example.com/edition/"+rid,
                    "rights":"CC0-1.0","type":"ghazal",
                    "blocks":[{"type":"ghazal","status":"parsed_unreviewed","stanzas":[["دل جان"]]}]}
            rows.append({"file":rid+".json","id":rid})
            (folder/(rid+".json")).write_text(json.dumps(record),encoding="utf-8")
        (folder/"index.json").write_text(json.dumps(rows),encoding="utf-8")
        self.state=self.root/".var/test.sqlite"
        self.conn=admin.db_open(self.state)
        self.addCleanup(self.conn.close)
    @contextlib.contextmanager
    def provider(self, route="v1"):
        with ThreadingHTTPServer(("127.0.0.1",0),FixtureModel) as server:
            thread=threading.Thread(target=server.serve_forever,daemon=True)
            thread.start()
            try:
                with patch.dict(os.environ,{"AIR_POETRY_MODEL":"fixture",
                                            "AIR_POETRY_ENDPOINT":f"http://127.0.0.1:{server.server_port}/{route}"}):
                    yield
            finally:
                server.shutdown()
                thread.join()
    def enqueue(self,kind="enrichment",record=None):
        return admin.enqueue(self.conn,SimpleNamespace(kind=kind,record=record,limit=0),self.root)["id"]
    def run_job(self, job, max_items=0, allow_network=False):
        return admin.run_job(self.conn,SimpleNamespace(job=job,max_items=max_items,allow_network=allow_network,
                                                       delay=0),self.root)
    def test_job_resumes_from_checkpoint_and_keeps_existing_overlay(self):
        first=self.enqueue()
        overlap=self.enqueue(record=["aa"])
        with self.provider():
            self.assertEqual(self.run_job(first,1)["items"],{"done":1,"pending":1})
            a=self.root/"data/poetry/annotations/auto-aa.json"
            self.assertTrue(a.exists())
            before=a.read_bytes()
            self.assertEqual(admin.inventory(self.root)[2],{"structurally_complete":1,"ready":1})
            self.assertEqual(admin.control(self.conn,first,"pause")["status"],"paused")
            with self.assertRaises(ValueError):
                self.run_job(first)
            admin.control(self.conn,first,"resume")
            self.assertEqual(self.run_job(first)["status"],"completed")
            self.assertEqual(self.run_job(overlap)["items"],{"skipped":1})
            self.assertEqual(a.read_bytes(),before)
            annotation=json.loads(before)[0]
            self.assertEqual(annotation["review_status"],"draft")
            self.assertEqual(annotation["tokens"][0]["meaning_hi"],"परीक्षण")
    def test_failures_can_retry_and_cancel_is_not_a_resume(self):
        first=self.enqueue(record=["aa"])
        with self.provider("fail"):
            self.assertEqual(self.run_job(first)["status"],"completed_with_errors")
            result=self.conn.execute("SELECT attempts,error FROM items WHERE job_id=?",(first,)).fetchone()
            self.assertEqual(tuple(result),(1,"HTTPError status=503"))
        admin.control(self.conn,first,"retry")
        with self.provider():
            self.assertEqual(self.run_job(first)["status"],"completed")
            row=self.conn.execute("SELECT attempts,error FROM items WHERE job_id=?",(first,)).fetchone()
            self.assertEqual(tuple(row),(2,None))
        cancelled=self.enqueue(record=["bb"])
        self.assertEqual(admin.control(self.conn,cancelled,"cancel")["status"],"cancelled")
        with self.assertRaises(ValueError):
            admin.control(self.conn,cancelled,"resume")
    def test_bad_hindi_gloss_never_writes_an_overlay(self):
        job=self.enqueue(record=["aa"])
        with self.provider("bad"):
            self.assertEqual(self.run_job(job)["items"],{"failed":1})
        self.assertFalse((self.root/"data/poetry/annotations/auto-aa.json").exists())
        self.assertEqual(admin.inventory(self.root)[2],{"ready":2})
    def test_recover_unfinished_item_after_process_interruption(self):
        job=self.enqueue(record=["aa"])
        with self.conn:
            self.conn.execute("UPDATE jobs SET status='running' WHERE id=?",(job,))
            self.conn.execute("UPDATE items SET status='running',attempts=1 WHERE job_id=?",(job,))
        with self.provider():
            self.assertEqual(self.run_job(job)["items"],{"done":1})
        self.assertEqual(self.conn.execute("SELECT attempts FROM items WHERE job_id=?",(job,)).fetchone()[0],2)
    def test_model_does_not_follow_redirects(self):
        with self.provider("redirect"):
            before=FixtureModel.count
            with self.assertRaises(urllib.error.HTTPError) as result:
                admin.poetry.request({},*admin.worker_setup(False))
            self.assertEqual(result.exception.code,302)
            self.assertEqual(FixtureModel.count-before,1)
    def test_network_is_opt_in(self):
        import_job=self.enqueue("ghalib-import")
        with self.assertRaisesRegex(ValueError,"explicit"):
            self.run_job(import_job)
        self.assertEqual(admin.job_status(self.conn,import_job)[0]["status"],"queued")
        with patch.dict(os.environ,{"AIR_POETRY_MODEL":"fixture","AIR_POETRY_ENDPOINT":"https://example.com/v1"}):
            with self.assertRaisesRegex(ValueError,"Off-device"):
                admin.worker_setup(False)
    def test_state_catalogue_export_and_non_overwriting_backup_restore(self):
        rows=admin.validate_catalogue(admin.inventory(self.root),self.root)
        admin.sync(self.conn,rows)
        self.assertEqual(len(list(admin.export_rows(self.conn))),2)
        for fmt in ("json","jsonl"):
            file=self.root/f"catalogue.{fmt}"
            admin.atomic_export(file,admin.export_rows(self.conn),fmt)
            with self.assertRaises(ValueError):
                admin.atomic_export(file,[],fmt)
            self.assertIn("https://example.com/edition/aa",file.read_text())
            self.assertNotIn("raw_pollen",file.read_text())
        snap=self.root/"backup.sqlite"
        restored=self.root/"restored.sqlite"
        admin.copy_database(self.state,snap)
        admin.copy_database(snap,restored)
        self.assertEqual(snap.stat().st_mode & 0o777,0o600)
        with self.assertRaises(FileExistsError):
            admin.copy_database(snap,restored)
        with contextlib.closing(admin.db_open(restored)) as other:
            self.assertEqual(len(list(admin.export_rows(other))),2)
    def test_generated_path_cannot_escape(self):
        with self.assertRaisesRegex(ValueError,"escapes"):
            admin.index_file(self.root,{"file":"../../secret.json"})
    def test_worker_locks_the_checkout(self):
        with admin.run_lock(self.root):
            with self.assertRaisesRegex(ValueError,"already running"):
                with admin.run_lock(self.root):
                    self.fail("duplicate worker")

if __name__=="__main__":
    unittest.main()
