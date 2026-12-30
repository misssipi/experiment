"""Complete authorized uniform-engine free experiments and offline delivery."""
import json,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v2'
def run(name,args=()):
    with (OUT/(name+'.log')).open('a',encoding='utf-8') as f:
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts'/name),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
    start=time.monotonic();opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for model in ('qwen3:0.6b','qwen3:1.7b','qwen3:4b'):
        while model not in [x['name'] for x in json.load(opener.open('http://127.0.0.1:11434/api/tags',timeout=10))['models']]:
            if time.monotonic()-start>7200:raise RuntimeError('Download unavailable')
            time.sleep(10)
        for stage in (('screening',) if model=='qwen3:0.6b' else ('screening','decoupling','oracle')):
            print(model,stage,flush=True);run('run_lightweight_screening_v2.py',['--model',model,'--stage',stage])
        req=urllib.request.Request('http://127.0.0.1:11434/api/generate',data=json.dumps({'model':model,'keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
        json.load(opener.open(req,timeout=30))
    (OUT/'pipeline_complete.json').write_text(json.dumps({'completed':True,'elapsed_seconds':time.monotonic()-start,'paid_api_calls':0}),encoding='utf-8')
    (OUT/'monitor.stop').touch()
    for name in ('execute_lightweight_predictions_v2.py','analyze_lightweight_screening_v2.py','report_lightweight_screening_v2.py','plot_lightweight_screening_v2.py','finalize_lightweight_screening_v2.py'):run(name)
    (OUT/'all_complete.json').write_text(json.dumps({'completed':True}),encoding='utf-8')
if __name__=='__main__':main()
