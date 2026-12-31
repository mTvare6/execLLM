"""Matched four-thread school-host Gemma requests; no synthetic timings."""
import hashlib
import json
import os
from pathlib import Path
import signal
import socket
import subprocess
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'gemma-measurements'
OUT.mkdir(exist_ok=False)
INPUTS = ROOT / 'gemma-inputs'
BIN = ROOT / 'build-llama/bin'
ENV = dict(os.environ, LD_LIBRARY_PATH=str(BIN), OMP_NUM_THREADS='4')
CPUS = '0,2,4,6'
owners = {}
guard_failed = threading.Event()
finished = threading.Event()
records = []


def identity(pid):
    return Path(f'/proc/{pid}/stat').read_text().rsplit(')', 1)[1].split()[19]


def stop_owned():
    for pid, start in list(owners.items()):
        try:
            if identity(pid) == start and Path(f'/proc/{pid}').stat().st_uid == os.getuid():
                os.kill(pid, signal.SIGTERM)
        except (FileNotFoundError, ProcessLookupError):
            pass


def memory():
    return {key: int(value.split()[0]) for key, value in
            (line.split(':', 1) for line in Path('/proc/meminfo').read_text().splitlines())}


def snapshot():
    return dict(host=os.uname().nodename, cpuinfo=Path('/proc/cpuinfo').read_text(),
        memory_kib=memory(), load=list(os.getloadavg()),
        governors={str(c):Path(f'/sys/devices/system/cpu/cpu{c}/cpufreq/scaling_governor').read_text().strip()
                   for c in [0,2,4,6]})


def processes():
    rows={}
    for path in Path('/proc').iterdir():
        if not path.name.isdigit():continue
        try:
            stat=path.joinpath('stat').read_text().rsplit(')',1)[1].split()
            rows[int(path.name)]=dict(ticks=int(stat[11])+int(stat[12]),start=stat[19],
                uid=path.stat().st_uid,name=path.joinpath('comm').read_text().strip())
        except (OSError,ValueError):pass
    return rows


def monitor():
    previous=processes();last=time.monotonic();bad=0
    with (OUT/'resources.jsonl').open('w') as f:
        while not finished.wait(.5):
            now=time.monotonic();current=processes();foreign=[];engines=[]
            for pid,row in current.items():
                old=previous.get(pid)
                if not old or old['start']!=row['start']:continue
                cpu=100*(row['ticks']-old['ticks'])/os.sysconf('SC_CLK_TCK')/(now-last)
                if owners.get(pid)==row['start']:
                    try:
                        status={key:value.strip() for key,value in
                            (line.split(':',1) for line in Path(f'/proc/{pid}/status').read_text().splitlines())}
                        engines.append(dict(pid=pid,cpu_percent=cpu,status={k:status.get(k) for k in ['VmRSS','VmHWM','Threads']}))
                    except OSError:pass
                elif pid!=os.getpid() and cpu>25:
                    foreign.append(dict(pid=pid,cpu_percent=cpu,uid=row['uid'],name=row['name']))
            mem=memory();bad=bad+1 if foreign else 0
            sample=dict(monotonic_ns=time.monotonic_ns(),engines=engines,foreign_busy=foreign,
                memory_kib=mem,mhz={str(c):int(Path(f'/sys/devices/system/cpu/cpu{c}/cpufreq/scaling_cur_freq').read_text())/1000 for c in [0,2,4,6]})
            f.write(json.dumps(sample)+'\n');f.flush()
            if bad>=3 or mem['MemAvailable']<8*1048576:
                (OUT/'INVALID').write_text(json.dumps(sample,indent=2)+'\n')
                guard_failed.set();stop_owned();return
            previous=current;last=now


def request(port, route, body):
    query=urllib.request.Request(f'http://127.0.0.1:{port}'+route,
        data=json.dumps(body).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(query,timeout=180) as response:return json.load(response)


def launch(command,label):
    logfile=(OUT/(label+'.log')).open('w')
    p=subprocess.Popen(['taskset','-c',CPUS,*command],stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,stderr=logfile,text=True,bufsize=1,env=ENV)
    owners[p.pid]=identity(p.pid)
    with (OUT/'launches.jsonl').open('a') as f:f.write(json.dumps(dict(pid=p.pid,start=owners[p.pid],
        command=['taskset','-c',CPUS,*command],environment={'LD_LIBRARY_PATH':str(BIN),'OMP_NUM_THREADS':'4'}))+'\n')
    return p,logfile


def terminate(p,logfile):
    if p.poll() is None:
        p.terminate()
        try:p.wait(timeout=15)
        except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
    owners.pop(p.pid,None);logfile.close()


def exec_request(process,fixture):
    process.stdin.write(json.dumps(dict(messages=fixture['messages'],max_tokens=64,return_tokens=True))+'\n')
    process.stdin.flush();chunks=[]
    while True:
        line=process.stdout.readline()
        if not line:raise RuntimeError('execLLM exited before reply')
        if line.strip()=='ready':
            chunks.append({'protocol_event':'ready'})
            continue
        value=json.loads(line);chunks.append(value)
        if value.get('error'):raise RuntimeError(value)
        if value.get('done'):return value,chunks


assert not any(name.startswith('INFERNEON_') for name in os.environ), 'Unscrubbed inherited experiment flags'
before=snapshot();(OUT/'before.json').write_text(json.dumps(before,indent=2)+'\n')
a=processes();time.sleep(1);b=processes()
assert not [pid for pid in a.keys()&b.keys() if pid!=os.getpid() and
            b[pid]['ticks']-a[pid]['ticks']>os.sysconf('SC_CLK_TCK')*.25], 'Host became busy'
thread=threading.Thread(target=monitor,daemon=True);thread.start()
fixtures=json.loads((ROOT/'gemma-prompts.json').read_text())
try:
    # One process at a time: idle workers from another engine cannot perturb it.
    for precision,engine in [('q8','llama.cpp'),('q4','execLLM'),('q8','execLLM'),('q4','llama.cpp')]:
        label=f'{precision}-{engine.replace(".","-")}'
        if engine=='execLLM':
            command=[str(ROOT/'lm_serve'),str(INPUTS/f'gemma-{precision}.ifnc'),
                     '--cores','4','--context','1024','--no-reuse','--numeric','fast']
            port=None
        else:
            with socket.socket() as sock:sock.bind(('127.0.0.1',0));port=sock.getsockname()[1]
            qname='Q8_0' if precision=='q8' else 'Q4_0'
            command=[str(BIN/'llama-server'),'-m',str(INPUTS/'gguf'/f'google_gemma-3-1b-it-{qname}.gguf'),
                '-ngl','0','-t','4','-tb','4','-c','1024','-b','512','-ub','512',
                '-np','1','--host','127.0.0.1','--port',str(port),'--no-warmup']
        p,logfile=launch(command,label)
        try:
            if port:
                deadline=time.monotonic()+180
                while time.monotonic()<deadline:
                    assert p.poll() is None,'llama server startup failed'
                    try:
                        with urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=1) as response:
                            if response.status==200:break
                    except (OSError,TimeoutError):time.sleep(.2)
                else:raise TimeoutError('llama readiness')
            for fixture in fixtures:
                expected=None
                for repeat in range(4):
                    assert not guard_failed.is_set()
                    start=time.monotonic()
                    if engine=='execLLM':
                        result,chunks=exec_request(p,fixture)
                        assert result['reused_tokens']==0
                        assert result['prompt_token_ids']==fixture['token_ids'], 'Prompt tokenizer mismatch'
                        tokens=result['token_ids'];prefill_s=result['prefill_s'];decode_s=result['decode_s']
                        count=result['tokens'];prompt_count=result['prompt_tokens']
                        decode_rate=result['tok_per_s']
                    else:
                        body=dict(prompt=fixture['token_ids'],n_predict=64,temperature=0,seed=1,
                            cache_prompt=False,stream=False,return_tokens=True,samplers=['temperature'])
                        result=request(port,'/completion',body);chunks=[result]
                        tokens=result['tokens'];count=result['tokens_predicted'];prompt_count=result['tokens_evaluated']
                        prefill_s=result['timings']['prompt_ms']/1000;decode_s=result['timings']['predicted_ms']/1000
                        decode_rate=result['timings']['predicted_per_second']
                        assert not result.get('truncated')
                    assert prompt_count==fixture['prompt_tokens']
                    assert count==64 and len(tokens)==64,(engine,precision,fixture['name'],count)
                    if expected is None:expected=tokens
                    assert tokens==expected,'Repeated greedy outputs changed'
                    row=dict(engine=engine,precision=precision,prompt=fixture['name'],repeat=repeat,warmup=repeat==0,
                        prompt_tokens=prompt_count,generated_tokens=count,token_ids=tokens,prefill_s=prefill_s,decode_s=decode_s,
                        prefill_tok_s=prompt_count/prefill_s,decode_tok_s=decode_rate,request_wall_s=time.monotonic()-start,
                        raw=chunks)
                    records.append(row)
                    (OUT/f'{label}-{fixture["name"]}-r{repeat}.json').write_text(json.dumps(row,indent=2)+'\n')
                    print(json.dumps({k:v for k,v in row.items() if k not in ['raw','token_ids']}),flush=True)
        finally:terminate(p,logfile)
        assert 'unable to match sampler' not in (OUT/(label+'.log')).read_text()
    assert not guard_failed.is_set()
    (OUT/'results.json').write_text(json.dumps(records,indent=2)+'\n')
    (OUT/'COMPLETE').write_text('24 timed replies and 8 warmups validated; no claim of cross-precision token equality.\n')
finally:
    stop_owned();finished.set();thread.join(timeout=3)
    (OUT/'after.json').write_text(json.dumps(snapshot(),indent=2)+'\n')
