"""Prepare a new full native-Thinking cohort; preserve earlier raw data."""
from pathlib import Path
import json,shutil,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_thinking_v1'
def main():
    OUT.mkdir(exist_ok=True)
    if (OUT/'selection.json').exists():raise SystemExit('Already prepared')
    base=ROOT/'results/lightweight_screening_v1';archive=OUT/'nonthinking_reports_archive';archive.mkdir(exist_ok=True)
    for name in ['lightweight_model_screening_report','capability_decoupling_report','local_vs_global_translation_report','lightweight_error_analysis','primary_model_selection','algorithm_design_evidence']:
        shutil.copy2(ROOT/'docs'/f'{name}.md',archive/f'{name}.md')
    for name in ['selection.json','screening_public.jsonl','instances_public.jsonl','decoupling_jobs.json','local_targets.json','E6_oracle_execution.json','model_selection_criteria.json','operations_before.json','engineering_checks.json','inference_boundary_checks.json']:
        shutil.copy2(base/name,OUT/name)
    shutil.copytree(base/'diagnostic_inputs',OUT/'diagnostic_inputs',dirs_exist_ok=True)
    s=json.loads((OUT/'selection.json').read_text(encoding='utf-8'))
    s['options'].update(temperature=.6,top_p=.95,top_k=20,min_p=0,num_ctx=16384,num_predict=8192)
    s.update(think=True,scope='Full original72 screening questions and24 decoupling instances; native Thinking enabled',thinking_budget_note='8192 total generation tokens including thinking/final; global8192 and sum local8192; E2 4096; settings differ from prior Non-Thinking',model_sampling_source='https://huggingface.co/Qwen/Qwen3-4B#best-practices')
    s['ir_budget'].update(global_output_max=8192,local_total_output_max=8192,wall_timeout_seconds=1800)
    (OUT/'selection.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf-8')
    jobs=json.loads((OUT/'decoupling_jobs.json').read_text(encoding='utf-8'))
    for j in jobs:j['max_tokens']=j['max_tokens']*4 if j['condition']=='local' else (4096 if j['condition']=='E2' else 8192)
    (OUT/'decoupling_jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2),encoding='utf-8')
    jobs=json.loads((OUT/'diagnostic_inputs/oracle_jobs.json').read_text(encoding='utf-8'))
    for j in jobs:j['max_tokens']=8192
    (OUT/'diagnostic_inputs/oracle_jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2),encoding='utf-8')
    names=['run_lightweight_screening','monitor_lightweight_resources','execute_lightweight_predictions','analyze_lightweight_screening','report_lightweight_screening','plot_lightweight_screening']
    for name in names:
        src=(ROOT/'scripts'/f'{name}.py').read_text(encoding='utf-8').replace('lightweight_screening_v1','lightweight_thinking_v1')
        for other in names:src=src.replace(other+'.py',other+'_thinking.py')
        if name=='execute_lightweight_predictions':src=src.replace('from run_lightweight_screening import','from run_lightweight_screening_thinking import')
        if name=='run_lightweight_screening':
            src=src.replace('timeout=240','timeout=1800').replace("'think':False","'think':True")
            src=src.replace("if record['response'].get('message',{}).get('thinking'):raise RuntimeError('Unexpected native thinking output')","if not record['response'].get('message',{}).get('thinking'):raise RuntimeError('Thinking trace absent; compatibility check required')")
            src=src.replace("record['resident_after']=call('/api/ps')","record['thinking_observed']=bool(record.get('response',{}).get('message',{}).get('thinking'))\n        record['thinking_characters']=len(record.get('response',{}).get('message',{}).get('thinking',''))\n        record['resident_after']=call('/api/ps')")
        if name=='analyze_lightweight_screening':
            src=src.replace("'all_non_thinking':all(r['payload']['think'] is False and not r['response'].get('message',{}).get('thinking') for r in unique.values())","'all_native_thinking_observed':all(r['payload']['think'] is True and bool(r['response'].get('message',{}).get('thinking')) for r in unique.values())")
            src=src.replace("unique={r['cache_key']:r for r in raws if not r.get('reused_from')}","unique={r['cache_key']:r for r in raws}")
        if name=='plot_lightweight_screening':src=src.replace('Native thinking disabled','Native thinking enabled')
        if name=='report_lightweight_screening':
            src=src.replace('Non-Thinking','Thinking').replace('temperature0','temperature0.6; top_p0.95; top_k20; min_p0').replace('context8192','context16384').replace('1024','8192').replace('2048','8192').replace('scripts/run_lightweight_pipeline.py','scripts/run_all_lightweight_thinking.py')
            src=src.replace('原生Thinking关闭','原生Thinking开启').replace('Thinking关闭','Thinking开启')
        (ROOT/'scripts'/f'{name}_thinking.py').write_text(src,encoding='utf-8')
    freeze=json.loads((ROOT/'data/benchmark_v1/freeze_manifest.json').read_text(encoding='utf-8'));paths={}
    for key in ['public_artifact_sha256','inference_source_hashes','scoring_source_hashes']:paths.update(freeze[key])
    assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==v for p,v in paths.items())
    for cohort in ['lightweight_screening_v1','lightweight_screening_v2','lightweight_screening_v3']:
        for p in (ROOT/'results'/cohort).rglob('*.json'):
            if 'raw' in p.parts:paths[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    (OUT/'preservation_before.json').write_text(json.dumps(paths,indent=2),encoding='utf-8')
    print('Full Thinking cohort prepared; prior raw/results archived.')
if __name__=='__main__':main()
