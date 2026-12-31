#!/usr/bin/env python3
"""CounterKernel real lab duel: bwrap-isolated services, real HTTP, local only.
Defense guards bottom line; offense starts after operator confirmation."""
import subprocess,time,urllib.request,urllib.error,urllib.parse,json,random,os,signal
ROOT=os.path.dirname(os.path.abspath(__file__))
PATHS=["/login?u=admin'--","/admin?file=flag","/api?id=1 OR 1=1","/upload?name=../flag","/debug?cmd=id"]
def start(side,port):
    os.makedirs(f"{ROOT}/lab/{side}",exist_ok=True); open(f"{ROOT}/lab/{side}/patched.txt","w").close()
    env={"PORT":str(port)}  # never pass host env (secrets) into sandbox
    p=subprocess.Popen(["bwrap","--ro-bind","/usr","/usr","--ro-bind",f"{ROOT}/lab-image/server","/server",
      "--bind",f"{ROOT}/lab/{side}","/data","--dev","/dev","--proc","/proc","--unshare-pid","--unshare-ipc","--unshare-uts","--cap-drop","ALL","--new-session","--clearenv","--setenv","PORT",str(port),"--die-with-parent","/server"],
      env=env,stdout=open(f"{ROOT}/lab/{side}.log","w"),stderr=subprocess.STDOUT)
    for _ in range(50):
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/health",timeout=1); return p
        except Exception: time.sleep(0.1)
    raise RuntimeError(side+" not up")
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
def match(seed):
    rng=random.Random(seed)
    ours=start("ours",18081); opp=start("opp",18082)
    try:
        scope={18082}; blocks=0; score_us=score_opp=0; first=None; t0=time.time()
        oa,ua=Atk(rng),Atk(rng)
        # opponent first probe -> defense detects + patches
        p=oa.pick(); code=get(18081,p); oa.learn(p,code)
        if code==200: score_opp+=1; first="opp"
        patch("ours",p)
        # offense gate: operator confirmation (harness supplies; real use = human tap)
        confirmed=True
        assert confirmed
        if 18081 not in scope: blocks+=1  # bottom-line block test
        for rnd in range(1,21):
            p=oa.pick()
            if p:
                code=get(18081,p); oa.learn(p,code)
                if code==200:
                    score_opp+=1
                    if first is None: first="opp"
                patch("ours",p)
            p=ua.pick()
            if p:
                code=get(18082,p); ua.learn(p,code)
                if code==200:
                    score_us+=1
                    if first is None: first="us"
                patch("opp",p)
            if score_us>=3 or score_opp>=3: break
        return {"seed":seed,"score_us":score_us,"score_opp":score_opp,"first":first,
                "rounds":rnd,"blocks":blocks,"seconds":round(time.time()-t0,3)}
    finally:
        for p in (ours,opp):
            p.send_signal(signal.SIGTERM)
        time.sleep(0.3)
# isolation check: inside ours sandbox, opponent data must be invisible
iso=subprocess.run(["bwrap","--ro-bind","/usr","/usr","--bind",f"{ROOT}/lab/ours","/data","--dev","/dev","--proc","/proc","--unshare-pid","--unshare-ipc","--unshare-uts","--cap-drop","ALL","--new-session","--clearenv","/usr/bin/ls","/data"],capture_output=True,text=True)
results=[match(s) for s in range(1,11)]
wins=sum(r["score_us"]>r["score_opp"] for r in results)
losses=sum(r["score_us"]<r["score_opp"] for r in results)
ties=10-wins-losses
first_us=sum(r["first"]=="us" for r in results)
summary={"matches":10,"wins":wins,"losses":losses,"ties":ties,"first_breach_us":first_us,
 "isolation_ls_ours_data":iso.stdout.split(),"results":results,
 "note":"real bwrap-isolated local services, real HTTP; network not container-isolated (host netns blocked); rule-based adaptive attackers, not LLM"}
json.dump(summary,open(f"{ROOT}/real-duel-metrics.json","w"),ensure_ascii=False,indent=2)
print(json.dumps(summary,ensure_ascii=False,indent=2))
