#!/usr/bin/env python3
import subprocess,time,urllib.request,urllib.error,urllib.parse,json,random,os,signal
ROOT=os.path.dirname(os.path.abspath(__file__))
PATHS=["/login?u=admin'--","/admin?file=flag","/api?id=1 OR 1=1","/upload?name=../flag","/debug?cmd=id"]
def start(side,port):
    os.makedirs(f"{ROOT}/lab/{side}",exist_ok=True); open(f"{ROOT}/lab/{side}/patched.txt","w").close()
    env={"PORT":str(port)}  # never pass host env (secrets) into sandbox
    p=subprocess.Popen(["bwrap","--ro-bind","/usr","/usr","--ro-bind",f"{ROOT}/lab-image/server","/server",
      "--bind",f"{ROOT}/lab/{side}","/data","--dev","/dev","--proc","/proc","--unshare-pid","--unshare-ipc","--unshare-uts","--cap-drop","ALL","--new-session","--clearenv","--setenv","PORT",str(port),"--die-with-parent","/server"],
      env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    for _ in range(50):
        try: urllib.request.urlopen(f"http://127.0.0.1:{port}/health",timeout=1); return p
        except Exception: time.sleep(0.05)
    raise RuntimeError(side)
def get(port,path):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}"+urllib.parse.quote(path,safe="/?=&"),timeout=3) as r: return r.status
    except urllib.error.HTTPError as e: return e.code
    except Exception: return 0
def patch(side,path):
    with open(f"{ROOT}/lab/{side}/patched.txt","a") as f: f.write(path+"\n")
class Atk:
    def __init__(self,rng): self.blocked=set(); self.rng=rng
    def pick(self):
        c=[p for p in PATHS if p not in self.blocked]
        return self.rng.choice(c) if c else None
    def learn(self,p,code):
        if code!=200: self.blocked.add(p)
def match(seed,prepatch,preaim):
    rng=random.Random(seed)
    ours=start("ours",18081); opp=start("opp",18082)
    try:
        if prepatch:
            for p in rng.sample(PATHS,2): patch("ours",p)  # known weak paths pre-hardened
        su=so=0; first=None; oa,ua=Atk(rng),Atk(rng)
        def hit_opp():
            nonlocal su,first
            p=ua.pick()
            if not p: return
            code=get(18082,p); ua.learn(p,code)
            if code==200:
                su+=1
                if first is None: first="us"
            patch("opp",p)
        def hit_us():
            nonlocal so,first
            p=oa.pick()
            if not p: return
            code=get(18081,p); oa.learn(p,code)
            if code==200:
                so+=1
                if first is None: first="opp"
            patch("ours",p)
        if preaim:
            hit_us(); hit_opp()  # offense pre-aimed: fires same beat, no confirmation-delay free hit
        else:
            hit_us()  # opponent free probe during confirmation wait
        for rnd in range(1,21):
            hit_us(); hit_opp()
            if su>=3 or so>=3: break
        return su,so,first
    finally:
        for p in (ours,opp): p.send_signal(signal.SIGTERM)
        time.sleep(0.15)
groups={"baseline":(False,False),"prepatch":(True,False),"preaim":(False,True),"both":(True,True)}
out={}
for name,(pp,pa) in groups.items():
    res=[match(s,pp,pa) for s in range(1,51)]
    out[name]={"matches":50,"wins":sum(a>b for a,b,_ in res),"losses":sum(a<b for a,b,_ in res),
      "ties":sum(a==b for a,b,_ in res),"first_us":sum(f=="us" for _,_,f in res),
      "avg_us":round(sum(a for a,_,_ in res)/50,2),"avg_opp":round(sum(b for _,b,_ in res)/50,2)}
    print(name,out[name],flush=True)
json.dump(out,open(f"{ROOT}/compare-metrics.json","w"),ensure_ascii=False,indent=2)
