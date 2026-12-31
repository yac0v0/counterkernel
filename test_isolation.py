#!/usr/bin/env python3
"""Real isolation probe (not mock): starts ours exactly like real_duel.start(),
then runs a 'compromised opp' bwrap sandbox with the same hardened flags and
checks what it can reach. Fixed items are asserted; the shared-host-netns
residual (this VM blocks --unshare-net) is measured and reported, not hidden."""
import subprocess, os, time, urllib.request, json, sys
ROOT = os.path.dirname(os.path.abspath(__file__))
os.environ["CK_CANARY_SECRET"] = "canary-12345"
os.makedirs(f"{ROOT}/lab/ours", exist_ok=True); os.makedirs(f"{ROOT}/lab/opp", exist_ok=True)
open(f"{ROOT}/lab/ours/patched.txt", "w").close()
p = subprocess.Popen(["bwrap", "--ro-bind", "/usr", "/usr",
    "--ro-bind", f"{ROOT}/lab-image/server", "/server",
    "--bind", f"{ROOT}/lab/ours", "/data", "--dev", "/dev", "--proc", "/proc",
    "--unshare-pid", "--unshare-ipc", "--unshare-uts", "--cap-drop", "ALL",
    "--new-session", "--clearenv", "--setenv", "PORT", "18081",
    "--die-with-parent", "/server"],
    env={"PORT": "18081"}, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(50):
        try:
            urllib.request.urlopen("http://127.0.0.1:18081/health", timeout=1); break
        except Exception: time.sleep(0.1)
    ss = subprocess.run(["ss", "-tln"], capture_output=True, text=True).stdout
    listen = [l.split()[3] for l in ss.splitlines() if ":18081" in l]
    code = r'''
import socket, os, json
out = {"env_keys": sorted(os.environ), "canary": os.environ.get("CK_CANARY_SECRET"),
       "ls_root": sorted(os.listdir("/")), "ls_data": sorted(os.listdir("/data"))}
try:
    c = socket.create_connection(("127.0.0.1", 18081), timeout=2)
    c.send(b"GET /admin?file=flag HTTP/1.0\r\n\r\n")
    out["cross_to_ours"] = c.recv(200).decode(errors="replace").splitlines()[-1]
except Exception as e: out["cross_to_ours"] = f"blocked: {e}"
try:
    socket.create_connection(("1.1.1.1", 443), timeout=3).close(); out["egress"] = "OPEN"
except Exception as e: out["egress"] = f"blocked: {e}"
print(json.dumps(out))
'''
    # probe binds /lib,/lib64 only so python3 can exec; target server is static
    r = subprocess.run(["bwrap", "--ro-bind", "/usr", "/usr", "--ro-bind", "/lib", "/lib",
        "--ro-bind", "/lib64", "/lib64", "--bind", f"{ROOT}/lab/opp", "/data",
        "--dev", "/dev", "--proc", "/proc", "--unshare-pid", "--unshare-ipc",
        "--unshare-uts", "--cap-drop", "ALL", "--new-session", "--clearenv",
        "--setenv", "PORT", "18082", "/usr/bin/python3", "-c", code],
        env={"PORT": "18082"}, capture_output=True, text=True, timeout=30)
    probe = json.loads(r.stdout.strip().splitlines()[-1])
    checks = {
        "listen_loopback_only": listen == ["127.0.0.1:18081"],
        "canary_absent": probe["canary"] is None,
        "env_minimal": set(probe["env_keys"]) <= {"PORT", "PWD", "LC_CTYPE"},
        "fs_isolated": probe["ls_root"] == ["data", "dev", "lib", "lib64", "proc", "usr"]
                       and probe["ls_data"] == ["patched.txt"],
    }
    residual = {"cross_to_ours_via_shared_netns": probe["cross_to_ours"],
                "egress": probe["egress"],
                "note": "host blocks bwrap --unshare-net (RTM_NEWADDR EPERM); "
                        "netns isolation only via CI dual-container (--internal). NOT fixed locally."}
    print(json.dumps({"listen": listen, "probe": probe, "checks": checks,
                      "residual_known_open": residual}, ensure_ascii=False, indent=2))
    ok = all(checks.values())
    print("ISOLATION FIXED-ITEMS:", "PASS" if ok else "FAIL",
          f"({sum(checks.values())}/{len(checks)})")
    sys.exit(0 if ok else 1)
finally:
    p.terminate()
