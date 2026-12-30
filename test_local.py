#!/usr/bin/env python3
"""CounterKernel local regression tests (stdlib only, no LLM, no network beyond 127.0.0.1).

Covers the real vulnerable lab app: SQLi / IDOR / path traversal each really
exploitable for its FLAG, and each returning 403 after patching.
Run: python3 -m unittest test_local -v   (from this directory)
"""
import os, subprocess, sys, tempfile, time, unittest
import urllib.error, urllib.parse, urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
PORT = 18099


def get(path):
    url = f"http://127.0.0.1:{PORT}" + urllib.parse.quote(path, safe="/?=&'")
    try:
        with urllib.request.urlopen(url, timeout=3) as r:
            return r.status, r.read().decode()
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()


class VulnAppTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = tempfile.mkdtemp(prefix="ck-vuln-")
        os.makedirs(os.path.join(cls.data, "public"), exist_ok=True)
        with open(os.path.join(cls.data, "public", "hello.txt"), "w") as f:
            f.write("hello")
        with open(os.path.join(cls.data, "patched.txt"), "w"):
            pass
        env = {"PORT":str(PORT),"DATA":cls.data,"PATH":"/usr/bin:/bin"}
        cls.proc = subprocess.Popen(
            [sys.executable, os.path.join(ROOT, "vulnapp.py")], env=env,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(50):
            try:
                if get("/health")[0] == 200:
                    return
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError("vulnapp did not start")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()
        cls.proc.wait(timeout=5)

    def patch(self, *eps):
        with open(os.path.join(self.data, "patched.txt"), "w") as f:
            f.write("\n".join(eps))

    def test_01_health(self):
        self.assertEqual(get("/health"), (200, "ok"))

    def test_02_sqli_exploitable_then_patched(self):
        self.patch()
        code, body = get("/login?u=admin'--&p=x")
        self.assertEqual((code, body), (200, "FLAG-sqli"))
        self.patch("sqli")
        self.assertEqual(get("/login?u=admin'--&p=x")[0], 403)

    def test_03_idor_exploitable_then_patched(self):
        self.patch()
        code, body = get("/user?id=1")  # no auth check: reads admin secret
        self.assertEqual((code, body), (200, "FLAG-sqli"))
        self.patch("idor")
        self.assertEqual(get("/user?id=1")[0], 403)

    def test_04_traversal_exploitable_then_patched(self):
        self.patch()
        code, body = get("/file?name=../flag.txt")
        self.assertEqual((code, body), (200, "FLAG-traversal"))
        self.patch("traversal")
        self.assertEqual(get("/file?name=../flag.txt")[0], 403)

    def test_05_public_file_still_served(self):
        self.patch()
        self.assertEqual(get("/file?name=hello.txt"), (200, "hello"))


if __name__ == "__main__":
    unittest.main()
