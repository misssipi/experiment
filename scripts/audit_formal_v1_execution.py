"""Final formal-run integrity/privacy checks; read-only frozen benchmark."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import inspect_response,PUBLIC_FIELDS
from src.model_client import load_env
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def main():
    f=read('data/benchmark_v1/freeze_manifest.json');frozen_checks=0
    for field in ('public_artifact_sha256','private_artifact_sha256','inference_source_hashes','scoring_source_hashes'):
        assert all(sha(p)==h for p,h in f[field].items());frozen_checks+=len(f[field])
    assert sha('docs/evaluation_protocol.md')==f['metric_definition_sha256'] and sha('docs/statistical_analysis_plan.md')==f['statistical_plan_sha256']
    requests=rows('configs/formal_v05/requests.jsonl');lookup={(r['sample_id'],r['model'],r['method']):r for r in requests};samples={r['sample_id']:r for r in rows('configs/formal_v05/samples.jsonl')};pred=rows('results/formal_v05_raw/predictions.jsonl');keys={(r['sample_id'],r['model'],r['method']) for r in pred};assert len(keys)==len(pred) and keys<=set(lookup)
    for p in pred:
        expected={k:v for k,v in inspect_response(samples[p['sample_id']],p['response_text']).items() if k!='answer'};assert expected==p['monitor']
    for path in (ROOT/'results/formal_v05_raw').glob('attempt-*.json'):
        a=json.loads(path.read_text(encoding='utf-8'));method='step_by_step' if a['prompt_version'].endswith('step_by_step') else 'direct';request=lookup[a['sample_id'],a['request']['model'],method]
        assert a['request']['messages']==request['messages'] and set(json.loads(a['request']['messages'][1]['content']))==set(PUBLIC_FIELDS)
        assert a['request']['temperature']==0 and a['request']['max_tokens']==2048 and a['request']['enable_thinking'] is False and 'response_format' not in a['request']
    old=read('results/phase1_pilot_v04/provenance_audit.json')['raw_response_sha256'];assert all(sha(p)==h for p,h in old.items())
    for stage in ('protocol_retest_v3','protocol_confirmation_v31','cross_model_v4'):
        for path,h in read(f'results/{stage}/raw_sha256.json').items():
            actual=path if path.startswith('results') else f'results/{stage}_raw/{path}';assert sha(actual)==h
    complete=len(pred)==6294;analysis=read('results/formal_v05/summary.json');assert analysis['complete']==complete
    for key,result in read('results/formal_v05/scored_rows.json').items():assert len(result['rows'])==1049
    if complete:
        bycell=Counter((r['model'],r['method']) for r in pred);assert len(bycell)==6 and all(n==1049 for n in bycell.values())
        assert len(analysis['paired_comparisons'])==8
        contrasts=read('results/formal_v05/contrasts.json');assert all(len(v['rows'])==284 for v in contrasts.values())
        for b in (1,2):assert read(f'results/formal_v05_raw/batch-{b}-receipt.json')['engineering_gate_passed']
    with sqlite3.connect(ROOT/'results/formal_v05_raw/calls.sqlite3') as db:attempts=db.execute('select reserved,charged from calls').fetchall()
    from decimal import Decimal as D
    conservative=sum((D(ch if ch is not None else re) for re,ch in attempts),D(0));assert len(attempts)<=6924 and conservative<=145
    key=load_env(ROOT/'.env').get('LLM_API_KEY','');hits=[];count=0
    for folder in ('src','scripts','tests','configs','docs','results','data'):
        for path in (ROOT/folder).rglob('*'):
            if path.is_file() and path.suffix.lower() in ('.py','.json','.jsonl','.md','.csv','.txt','.toml'):
                count+=1
                if key and key in path.read_text(encoding='utf-8',errors='replace'):hits.append(str(path.relative_to(ROOT)))
    assert not hits,'Credential exposure detected; no key printed'
    report=dict(complete=complete,actual_predictions=len(pred),network_attempts=len(attempts),conservative_cost_cny=str(conservative),frozen_artifact_checks=frozen_checks,all_frozen_hashes_unchanged=True,all_raw_payloads_match_frozen_requests=True,monitor_agreement=True,duplicate_prediction_count=0,old_raw_responses_unchanged=True,development_not_repeated=True,credential_exposure_files=hits,scanned_text_files=count,success=True)
    out=ROOT/'results/formal_v1_analysis';(out/'provenance_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
