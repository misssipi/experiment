"""Resume all authorized free local development cells; no downloads/cloud fallback."""
import json,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v1'
def main():
    start=time.monotonic()
    while True:
        raw=list((OUT/'raw/screening/qwen3_0.6b').glob('*.json'))
        if len(raw)==144 and all(json.loads(p.read_text(encoding='utf-8'))['status']=='received' for p in raw):break
        if time.monotonic()-start>3600:raise RuntimeError('0.6B screening incomplete; inspect worker')
        time.sleep(10)
    for model in ('qwen3:1.7b','qwen3:4b'):
        while True:
            opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
            tags=json.load(opener.open('http://127.0.0.1:11434/api/tags',timeout=10))
            if model in [t['name'] for t in tags['models']]:break
            if time.monotonic()-start>3600:raise RuntimeError('Download wait exceeded; preserve completed cells')
            time.sleep(10)
        previous='qwen3:0.6b' if model=='qwen3:1.7b' else 'qwen3:1.7b'
        req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps({'model':previous,'keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
        result=json.load(opener.open(req,timeout=30))
        with (OUT/'model_unloads.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps({'model':previous,'response':result,'purpose':'release previous experimental model only; no generation'})+'\n')
        for stage in ('screening','decoupling','oracle'):
            print(model,stage,flush=True)
            subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/run_lightweight_screening.py'),'--model',model,'--stage',stage],cwd=ROOT,check=True)
    (OUT/'pipeline_complete.json').write_text(json.dumps({'completed':True,'elapsed_seconds':time.monotonic()-start,'paid_api_calls':0}),encoding='utf-8')
if __name__=='__main__':main()
