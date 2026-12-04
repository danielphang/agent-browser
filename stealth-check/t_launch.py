import subprocess, time, re, sys, json
S=sys.argv[1]; CH='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
def front_pid():
    asn=subprocess.run(['lsappinfo','front'],capture_output=True,text=True).stdout.strip()
    m=re.search(r'pid\s*=\s*(\d+)',subprocess.run(['lsappinfo','info','-only','pid',asn],capture_output=True,text=True).stdout); return int(m.group(1)) if m else None
def flags(d,port,tag): return [f'--user-data-dir={S}/{d}',f'--remote-debugging-port={port}','--remote-debugging-address=127.0.0.1','--no-first-run','--no-default-browser-check',f'http://127.0.0.1:8765/?tag={tag}']
variants={
 'A open -gna': lambda: subprocess.run(['open','-gna','Google Chrome','--args',*flags('prof-lA',9341,'lA')]),
 'B open -gjna (hidden)': lambda: subprocess.run(['open','-gjna','Google Chrome','--args',*flags('prof-lB',9342,'lB')]),
 'C exec binary (nohup, detached)': lambda: subprocess.Popen([CH,*flags('prof-lC',9343,'lC')],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,start_new_session=True),
}
for name,fn in variants.items():
    subprocess.run(['open','-a','Ghostty']); time.sleep(1.5)
    d={'A':'prof-lA','B':'prof-lB','C':'prof-lC'}[name[0]]
    fn(); stole=False; t=time.time()+6
    while time.time()<t:
        out=subprocess.run(['pgrep','-f',f'MacOS/Google Chrome --user-data-dir={S}/{d}'],capture_output=True,text=True).stdout.split()
        if out and front_pid()==int(out[0]): stole=True
        time.sleep(0.1)
    print(f'{name:34s} STOLE FOCUS: {stole}')
subprocess.run(['open','-a','Ghostty'])
