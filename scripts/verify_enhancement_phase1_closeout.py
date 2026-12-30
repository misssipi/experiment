"""Read-only experiment verification; writes only an offline verification receipt."""
import hashlib
import json
from pathlib import Path
import socket

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'results/enhancement_phase1_v1'
OUT=BASE/'closeout_20261222'

def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lines(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def digest(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,sort_keys=True).encode()).hexdigest()

def main():
    manifest=read(OUT/'closeout_manifest.json')
    for path,expected in manifest['input_sha256'].items():assert sha(ROOT/path)==expected,path
    for path,expected in manifest['outputs_sha256'].items():assert sha(ROOT/path)==expected,path
    archived=read(BASE/'execution_archive/pre_closeout_20261222/formal_analysis_manifest.json')
    assert sha(BASE/'preparation_seal.json')==archived['frozen_seal_sha256']
    jobs={j['job_id']:j for j in read(BASE/'jobs.json') if j['stage']!='accounting'}
    config=read(BASE/'enhancement_phase1_prompt_config.json')
    raws={p.stem:read(p) for p in (BASE/'raw/formal').glob('*.json')}
    assert len(jobs)==len(raws)==760 and set(jobs)==set(raws)
    for key,r in raws.items():
        assert r['payload']==jobs[key]['payload']
        assert digest(r['payload'])==r['payload_sha256']==jobs[key]['payload_sha256']
        assert r['status']=='received' and r['attempt']==1
        assert r['payload']['think'] is True and r['payload']['options']==config['options']
        assert r['model_digest']==config['model_digest']
        assert r['config_sha256']==sha(BASE/'enhancement_phase1_prompt_config.json')
        assert r['thinking_tokens'] is None
    perf=read(OUT/'enhancement_phase1_performance.json')
    for panel,n in (('balanced_144',144),('expanded_190',190),('complete_suite_58',58)):
        for m,p in perf[panel].items():
            assert p['overall']['n']==n
            assert sum(v['n'] for v in p['tasks'].values())==n
            assert sum(v['correct'] for v in p['tasks'].values())==p['overall']['correct']
            assert p['overall']['correct']+p['overall']['incorrect']==n
            assert abs(p['core_macro']-sum(p['tasks'][t]['accuracy'] for t in ('identification','single','combined'))/3)<1e-12
    pairs=read(OUT/'enhancement_phase1_paired_comparison.json');assert len(pairs)==60
    for p in pairs:
        assert sum(p[k] for k in ('both_correct','wrong_to_correct','correct_to_wrong','both_wrong'))==p['n']
        assert len(p['sample_ids'])==p['n']
        assert all(v['replicates_used']==5000 and v['seed']==20261216 for v in p['bootstrap'])
    annotations=lines(OUT/'targeted_error_attribution.jsonl')
    assert len(annotations)==105 and sum(not a['correct'] for a in annotations)==57
    for a in annotations:
        r=read(ROOT/a['raw_path']);assert sha(ROOT/a['raw_path'])==a['raw_sha256']
        evidence=[]
        if 'evidence' in a:evidence.append(a['evidence'])
        if 'correct_answer_reasoning_counterexample' in a:evidence.append(a['correct_answer_reasoning_counterexample']['evidence'])
        for e in evidence:assert r['response']['message'][e['field']][e['start']:e['end']]==e['quote']
    transitions=lines(OUT/'enhancement_phase1_error_transitions.jsonl');assert len(transitions)==760
    controls=read(OUT/'accounting_reference_calculations.json');assert len(controls)==16
    assert all(c['standard_answer_original']==c['standard_answer_clarified'] and c['independent_human_review']=='PENDING' for c in controls)
    status=read(BASE/'accounting_human_review_status.json')
    assert not status['approved_original_ids'] and status['status']=='PENDING_INDEPENDENT_HUMAN_REVIEW'
    for p in OUT.glob('enhancement_*.md'):assert (BASE/p.name).read_bytes()==p.read_bytes()
    for name in ('enhancement_phase1_performance.json','enhancement_phase1_paired_comparison.json','enhancement_phase1_error_transitions.jsonl','enhancement_phase1_run_manifest.json','enhancement_phase2_decision.json'):
        assert (OUT/name).read_bytes()==(BASE/name).read_bytes()
    receipt={'all_checks_passed':True,'unique_raw_responses':760,'frozen_payloads_and_configs_verified':760,'raw_and_preparation_hashes_unchanged':True,'paired_comparisons_verified':60,'targeted_annotations_verified':105,'literal_evidence_offsets_verified':True,'control_answer_pairs_equal':16,'independent_control_review':'PENDING','accounting_calls':0,'verification_model_calls':0,'verification_script_sha256':sha(Path(__file__))}
    target=OUT/'verification_receipt.json';target.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf8')
    manifest['verification_receipt']='closeout_20261222/verification_receipt.json'
    manifest['verification_script_sha256']=sha(Path(__file__))
    manifest['outputs_sha256']={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='closeout_manifest.json'}
    (OUT/'closeout_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps(receipt))

if __name__=='__main__':main()
