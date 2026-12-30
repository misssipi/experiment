"""Own local services for preparation; never starts model inference or old queues."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import shutil
import time
import urllib.request

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/enhancement_phase1_v1'
RUNTIME=ROOT/'.local-runtimes/ollama-0.40.22'
MODEL=Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6'
OPENER=urllib.request.build_opener(urllib.request.ProxyHandler({}))

def request(port,path,data=None,timeout=10):
    req=urllib.request.Request(f'http://127.0.0.1:{port}{path}',data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
    return json.load(OPENER.open(req,timeout=timeout))

def start():
    OUT.mkdir(parents=True,exist_ok=True)
    receipt=OUT/'local_services.json'
    if receipt.exists():
        old=json.loads(receipt.read_text())
        if not old.get('stopped_by_preparation'):raise SystemExit('Services may be active; inspect instead of spawning duplicates')
        receipt.rename(OUT/('local_services_archive_'+str(time.time_ns())+'.json'))
    store=ROOT/'.local-models/enhancement_qwen17';source=Path.home()/'.ollama/models'
    saved=json.loads((ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json').read_text(encoding='utf8'))
    manifest=store/'manifests/registry.ollama.ai/library/qwen3/1.7b';manifest.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(source/'manifests/registry.ollama.ai/library/qwen3/1.7b',manifest)
    (store/'blobs').mkdir(exist_ok=True)
    for layer in [saved['manifest']['config']]+saved['manifest']['layers']:
        name=layer['digest'].replace(':','-');dest=store/'blobs'/name
        if not dest.exists():shutil.copy2(source/'blobs'/name,dest)
    # Recent system Ollama wraps the immutable original manifest in another
    # manifest layer. Restore the exact historical tag bytes, never regenerate it.
    immutable=store/'blobs'/('sha256-'+saved['tag']['digest'])
    assert immutable.exists()
    import hashlib
    assert hashlib.sha256(immutable.read_bytes()).hexdigest()==saved['tag']['digest']
    shutil.copy2(immutable,manifest)
    env=os.environ.copy();env.update(OLLAMA_HOST='127.0.0.1:11435',OLLAMA_NO_CLOUD='true',OLLAMA_CONTEXT_LENGTH='16384',OLLAMA_MAX_LOADED_MODELS='1',OLLAMA_NUM_PARALLEL='1',OLLAMA_TMPDIR=str(OUT/'runtime_tmp'),OLLAMA_MODELS=str(store))
    (OUT/'runtime_tmp').mkdir(exist_ok=True)
    started=[]
    for name,args,port in [
      ('tokenizer',[str(RUNTIME/'lib/ollama/llama-server.exe'),'-m',str(MODEL),'--host','127.0.0.1','--port','11436','--no-webui','--no-warmup','-c','512','-t','1','-ngl','0'],11436),
      ('ollama',[str(RUNTIME/'ollama.exe'),'serve'],11435)]:
        try:request(port,'/health' if name=='tokenizer' else '/api/version');raise RuntimeError(f'Port {port} already occupied')
        except urllib.error.URLError:pass
        stdout=(OUT/(name+'_stdout.log')).open('ab');stderr=(OUT/(name+'_stderr.log')).open('ab')
        p=subprocess.Popen(args,cwd=ROOT,env=env,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        started.append({'name':name,'pid':p.pid,'port':port,'args':args})
    receipt.write_text(json.dumps({'owned_services':started,'network':'loopback only; no generation requested','runtime':'0.40.22'},indent=2),encoding='utf8')
    print(receipt)

def status():
    for port,path in [(11435,'/api/version'),(11436,'/health')]:
        try:print(port,request(port,path))
        except Exception as e:print(port,type(e).__name__)

def stop(tokenizer_only=False):
    # Only PIDs created by this script; never terminate the system Ollama instance.
    import ctypes
    info=json.loads((OUT/'local_services.json').read_text())
    for service in info['owned_services']:
        if tokenizer_only and service['name']!='tokenizer':continue
        if service.get('stopped'):continue
        handle=ctypes.windll.kernel32.OpenProcess(1,False,service['pid'])
        if handle:
            ctypes.windll.kernel32.TerminateProcess(handle,0);ctypes.windll.kernel32.CloseHandle(handle)
        service['stopped']=True
    info['stopped_by_preparation']=not tokenizer_only
    (OUT/'local_services.json').write_text(json.dumps(info,indent=2),encoding='utf8')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['start','status','stop','stop-tokenizer']);args=parser.parse_args()
    {'start':start,'status':status,'stop':stop,'stop-tokenizer':lambda:stop(True)}[args.action]()
