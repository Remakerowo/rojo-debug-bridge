import http.client
import json
import threading
import unittest

from bridge import Sourcemap
from live import Receiver

class LiveTests(unittest.TestCase):
    def setUp(self):
        self.records = []
        self.server = Receiver(0, Sourcemap({"name":"Demo","children":[{"name":"A","filePaths":["src/a.luau"]}]}), "test-token", self.records.append)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
    def send(self, batch, *, auth="Bearer test-token", extra=None, path="/logs"):
        conn = http.client.HTTPConnection("127.0.0.1",self.server.server_port,timeout=2)
        headers = {"Content-Type":"application/json", "Authorization":auth}
        headers.update(extra or {})
        try:
            conn.request("POST",path,json.dumps(batch),headers)
            response = conn.getresponse()
            return response.status,json.loads(response.read())
        finally:
            conn.close()
    def test_loopback_batch(self):
        status, body = self.send([{"message":"A:3: bad","level":"error"},{"message":"plain","level":"info"}])
        self.assertEqual((status,body["accepted"]), (200,2))
        self.assertEqual(self.records[0]["file"],"src/a.luau")
    def test_no_token(self):
        self.assertEqual(self.send([{"message":"A:3: bad","level":"error"}],auth="no")[0],401)
        self.assertEqual(self.records,[])
    def test_bad_host(self):
        self.assertEqual(self.send([{"message":"A:3: bad","level":"error"}],extra={"Host":"evil.example"})[0],403)
    def test_browser_origin(self):
        self.assertEqual(self.send([{"message":"A:3: bad","level":"error"}],extra={"Origin":"https://example.invalid"})[0],403)
    def test_invalid_batch_atomic(self):
        self.assertEqual(self.send([{"message":"A:3: bad","level":"error"},{"message":42,"level":"error"}])[0],400)
        self.assertEqual(self.records,[])
    def test_unknown_endpoint(self):
        self.assertEqual(self.send([],path="/other")[0],404)
    def test_long_message(self):
        self.assertEqual(self.send([{"message":"x"*8193,"level":"error"}])[0],400)
    def test_empty_batch(self):
        self.assertEqual(self.send([])[0],400)
