"""Authorized full Thinking rerun and automatic offline analysis. Localhost only."""
import hashlib,json,subprocess,sys,time,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_thinking_v1'
def run(name,args=()):
    with (OUT/(name+'.log')).open('a',encoding='utf-8') as f:
        for attempt in range(3):
            result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts'/name),*args],cwd=ROOT,stdout=f,stderr=subprocess.STDOUT)
            if result.returncode==0:return
            if name!='run_lightweight_screening_thinking.py':result.check_returncode()
            failures=[json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'raw').rglob('*.json')]
            failures=[r for r in failures if r['status']!='received']
            if not failures or not all((r.get('error')=='HTTPError' and r.get('http_status') in (None,500,502,503,504)) or r.get('error')=='TimeoutError' for r in failures):result.check_returncode()
            time.sleep(3)
        result.check_returncode()
def main():
    if (OUT/'pause.requested').exists():raise SystemExit('User pause is active; do not resume without instruction')
    start=time.monotonic();opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    for model in ('qwen3:0.6b','qwen3:1.7b','qwen3:4b'):
        # Exact first screening request is an engineering check and reusable cell.
        run('run_lightweight_screening_thinking.py',['--model',model,'--limit','1'])
        files=list((OUT/'raw/screening'/model.replace(':','_')).glob('*.json'))
        first=json.loads(files[0].read_text(encoding='utf-8'))
        assert first['status']=='received' and first.get('thinking_observed'),'Native Thinking not verified'
        for stage in (('screening',) if model=='qwen3:0.6b' else ('screening','decoupling','oracle')):
            run('run_lightweight_screening_thinking.py',['--model',model,'--stage',stage])
        req=urllib.request.Request('http://127.0.0.1:11435/api/generate',data=json.dumps({'model':model,'keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
        json.load(opener.open(req,timeout=30))
    (OUT/'pipeline_complete.json').write_text(json.dumps({'completed':True,'elapsed_seconds':time.monotonic()-start,'paid_api_calls':0,'scope':'full72-question24-instance native Thinking cohort'}),encoding='utf-8')
    (OUT/'monitor.stop').touch()
    for name in ('execute_lightweight_predictions_thinking.py','analyze_lightweight_screening_thinking.py','report_lightweight_screening_thinking.py','plot_lightweight_screening_thinking.py'):run(name)
    before=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in before.items()),'Old results or frozen data changed'
    records=[json.loads(p.read_text(encoding='utf-8')) for p in (OUT/'raw').rglob('*.json')]
    assert len([r for r in records if r['condition'] in ('direct','step_by_step')])==432
    assert all(r['status']=='received' and r['payload']['think'] is True for r in records)
    receipt={'completed':True,'scope':'72 screening questions;24 decoupling instances','raw_records':len(records),
      'all_native_thinking_enabled':True,'all_native_thinking_observed':all(r.get('thinking_observed') for r in records),
      'records_with_thinking_trace':sum(bool(r.get('thinking_observed')) for r in records),
      'paid_api_calls':0,'balance_calls':0,'old_raw_and_frozen_hashes_unchanged':True,
      'reports_replaced':True,'old_reports_archive':str(OUT/'nonthinking_reports_archive'),
      'note':'Sampling and generated-token budget differ from old Non-Thinking cohort; not a pure thinking-toggle causal comparison'}
    (OUT/'all_complete.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
if __name__=='__main__':main()
