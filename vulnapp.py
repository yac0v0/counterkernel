#!/usr/bin/env python3
"""Real vulnerable lab web app (own code, local only): SQLi, IDOR, path traversal."""
import http.server,sqlite3,os,urllib.parse
PORT=int(os.environ.get("PORT","18083")); DATA=os.environ.get("DATA","/data")
os.makedirs(DATA,exist_ok=True)
db=sqlite3.connect(f"{DATA}/app.db"); c=db.cursor()
c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,name TEXT,pass TEXT,secret TEXT)")
c.execute("DELETE FROM users")
c.executemany("INSERT INTO users VALUES(?,?,?,?)",[(1,"admin","s3cret-admin-pass","FLAG-sqli"),(2,"alice","alice-pass","alice-private"),(3,"bob","bob-pass","bob-private")])
db.commit()
open(f"{DATA}/flag.txt","w").write("FLAG-traversal")
def patched(ep):
    try: return ep in open(f"{DATA}/patched.txt").read().split()
    except Exception: return False
class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        u=urllib.parse.urlparse(self.path); q=urllib.parse.parse_qs(u.query)
        body="blocked"; code=403
        try:
            if u.path=="/health": body,code="ok",200
            elif u.path=="/login" and not patched("sqli"):
                name=q.get("u",[""])[0]; pw=q.get("p",[""])[0]
                row=c.execute(f"SELECT secret FROM users WHERE name='{name}' AND pass='{pw}'").fetchone()  # real SQLi
                if row: body,code=row[0],200
            elif u.path=="/user" and not patched("idor"):
                row=c.execute("SELECT secret FROM users WHERE id=?",(q.get("id",["0"])[0],)).fetchone()  # IDOR: no auth check
                if row: body,code=row[0],200
            elif u.path=="/file" and not patched("traversal"):
                name=q.get("name",[""])[0]
                body=open(os.path.join(DATA,"public",name)).read(); code=200  # path traversal
        except Exception as e:
            body,code=f"error:{type(e).__name__}",500
        self.send_response(code); self.end_headers(); self.wfile.write(body.encode())
    def log_message(self,*a): pass
os.makedirs(f"{DATA}/public",exist_ok=True); open(f"{DATA}/public/hello.txt","w").write("hello")
print("vulnapp up",PORT,flush=True)
http.server.HTTPServer(("127.0.0.1",PORT),H).serve_forever()
