import os,re,subprocess,sys,time
WT=sys.argv[1]; S=sys.argv[2]
srv=subprocess.Popen([sys.executable,"-m","http.server","8797","--bind","127.0.0.1","-d",WT+"/evidence/issues/1-settle-carousel/rH-verifier/pages"],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
time.sleep(1)
env={k:v for k,v in os.environ.items() if k!="VIRTUAL_ENV"}
env.update(ABX_PORT="9338",ABX_PROFILE=S+"/profile",ABX_HOME=S+"/home",ABX_PACE="0",ABX_AGENT="vH2w")
def abx(*a):
    t=time.time(); p=subprocess.run(["uv","run","--project",WT+"/abx","abx",*a],env=env,capture_output=True,text=True,timeout=90)
    print(f"$ abx {' '.join(a)}  -> exit={p.returncode} {time.time()-t:.2f}s\n{p.stdout}{p.stderr[-300:]}",flush=True); return p
try:
    abx("open","http://127.0.0.1:8797/carousel-nav.html")
    s=abx("snapshot")
    ref=next(m.group(1) for m in (re.match(r'^\s*- button "Go late" \[(e\d+)\]',l) for l in s.stdout.splitlines()) if m)
    abx("click",ref)
    abx("wait","--text","LANDED-PAGE")
    t=abx("text"); print("LANDED-PAGE in text:", "LANDED-PAGE" in t.stdout)
finally:
    srv.kill(); subprocess.run(["pkill","-f",f"user-data-dir={S}/profile"])
