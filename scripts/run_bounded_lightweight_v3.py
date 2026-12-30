"""Finish balanced CPU subset with exact existing response reuse."""
import json,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v3'
def run(name,args=()):
    with (OUT/(name+'.log')).open('a',encoding='utf-8') as f:
        subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts'/name),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT,check=True)
def main():
    start=time.monotonic()
    for stage in ('screening','decoupling','oracle'):run('run_lightweight_screening_v3.py',['--model','qwen3:4b','--stage',stage])
    (OUT/'pipeline_complete.json').write_text(json.dumps({'completed':True,'elapsed_seconds':time.monotonic()-start,'paid_api_calls':0,'scope':'balanced CPU subset36 questions12 instances; original72/24 retained separately'}),encoding='utf-8')
    (OUT/'monitor.stop').touch()
    for name in ('execute_lightweight_predictions_v3.py','analyze_lightweight_screening_v3.py','report_lightweight_screening_v3.py','plot_lightweight_screening_v3.py','finalize_lightweight_screening_v3.py'):run(name)
    (OUT/'all_complete.json').write_text(json.dumps({'completed':True}),encoding='utf-8')
if __name__=='__main__':main()
