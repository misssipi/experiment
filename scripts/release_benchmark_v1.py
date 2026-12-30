"""Guarded v1.0 release. The failed original protocol experiment stays failed."""
import hashlib
import io
import json
from pathlib import Path
import platform
import shutil
import sqlite3
import sys
import zipfile
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def lines(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def write(path,obj):path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def write_lines(path,rows):path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')

def protocol_evidence():
    path=ROOT/'results/cross_model_v4/summary.json'
    if not path.exists():raise SystemExit('Cross-model v4 evidence absent. NOT frozen.')
    confirmation=json.loads(path.read_text(encoding='utf-8'));p=read('configs/cross_model_v4/plan.json')
    if p['authorization_status'] not in ('user_approved','completed') or not p.get('approval_record') or not confirmation['complete'] or not confirmation['gate_passed']:
        raise SystemExit('Prospective cross-model extraction gate not passed. NOT frozen.')
    receipt=read('results/cross_model_v4/compatibility_receipt.json')
    if not receipt['engineering_gate_passed'] or receipt['request_sha256']!=p['request_sha256']:raise SystemExit('Compatibility receipt mismatch. NOT frozen.')
    return dict(original_v3_gate_passed=read('results/protocol_retest_v3/summary.json')['gate_passed'],original_v31_gate_passed=read('results/protocol_confirmation_v31/summary.json')['gate_passed'],active_confirmation='results/cross_model_v4/summary.json',active_prompt_version=p['prompt_version'],scorer_version='payoff-answer-v4.0-terminal',original_experiments_preserved=True)

def main():
    evidence=protocol_evidence();tests=read('results/formal_candidate_v05/test_report.json');qa=read('results/formal_candidate_v05/quality_audit.json');final=read('results/benchmark_final_audit_v05/final_quality_statistics.json');acceptance=read('results/formal_candidate_v05/acceptance.json')
    if not tests['passed'] or not qa['all_checks_passed'] or final['unresolved_pairs']:raise SystemExit('Offline QA gate failed. NOT frozen.')
    if any(sha(p)!=h for p,h in tests['source_sha256'].items()):raise SystemExit('Source changed since tests. NOT frozen.')
    source='data/formal_candidate_v05/samples.jsonl'
    if sha(source)!=acceptance['dataset_sha256'] or sha(source)!=final['dataset_sha256']:raise SystemExit('Candidate hashes disagree. NOT frozen.')
    if any(r['id']!=6 and (r['status'].startswith('FAIL') or 'BLOCKER' in r['status']) for r in acceptance['criteria']):raise SystemExit('Other final acceptance blocker. NOT frozen.')
    release=ROOT/'data/benchmark_v1';private=ROOT/'data/private_gold/benchmark_v1'
    if (release/'freeze_manifest.json').exists():raise SystemExit('Release already frozen; do not overwrite it.')
    candidate=lines(source);selected=lines('configs/formal_v05/samples.jsonl');selected_ids={r['sample_id'] for r in selected};rows=[dict(r,generation_source_version=r['dataset_version'],dataset_version='payoff-benchmark-v1.0') for r in candidate]
    dev=[r for r in rows if r['split']=='development'];test=[r for r in rows if r['split']!='development'];selection=[r for r in rows if r['sample_id'] in selected_ids]
    if len(rows)!=2419 or len(dev)!=376 or len(test)!=2043 or len(selection)!=1049:raise SystemExit('Release cardinality changed. NOT frozen.')
    release.mkdir(parents=True,exist_ok=True);private.mkdir(parents=True,exist_ok=True)
    for name,items in [('samples',rows),('development',dev),('heldout_test',test),('formal_selection',selection),('heldout_core',[r for r in test if r['task_type'] in ('identification','single','combined')]),('heldout_diagnostics',[r for r in test if r['task_type'] not in ('identification','single','combined')])]:write_lines(release/(name+'.jsonl'),items)
    for split in sorted({r['split'] for r in rows}):write_lines(release/(split+'.jsonl'),[r for r in rows if r['split']==split])
    shutil.copyfile(ROOT/'data/formal_candidate_v05/contrast_pairs.jsonl',release/'contrast_pairs.jsonl')
    shutil.copyfile(ROOT/'configs/cross_model_v4/protocol.md',release/'answer_protocol_v4.md')
    for name in ('evaluation_protocol.md','statistical_analysis_plan.md'):shutil.copyfile(ROOT/'docs'/name,release/name)
    for name,src in dict(answers='formal_candidate_v05.jsonl',contrast_gold='formal_v05_contrast_gold.jsonl',templates='formal_v05_templates.json',structural_signatures='formal_v05_structural_signatures.json',semantic_witnesses='formal_v05_semantic_witnesses.json').items():shutil.copyfile(ROOT/'data/private_gold'/src,private/(name+('.jsonl' if src.endswith('jsonl') else '.json')))
    plan=read('configs/formal_v05/plan.json');plan.update(dataset_version='payoff-benchmark-v1.0',source_path='data/benchmark_v1/samples.jsonl',dataset_sha256=sha('data/benchmark_v1/samples.jsonl'),sample_sha256=sha('data/benchmark_v1/formal_selection.jsonl'),active_prompt_version=evidence['active_prompt_version'],protocol_retest_pass_required=True)
    shutil.copyfile(release/'formal_selection.jsonl',ROOT/'configs/formal_v05/samples.jsonl');write(ROOT/'configs/formal_v05/plan.json',plan)
    config_copy=release/'experiment_config';config_copy.mkdir(exist_ok=True)
    for name in ('plan.json','model_registry.json','batch_plan.json','requests.jsonl','samples.jsonl'):shutil.copyfile(ROOT/'configs/formal_v05'/name,config_copy/name)
    shutil.copyfile(ROOT/'results/cross_model_v4/compatibility_receipt.json',release/'compatibility_receipt.json')
    (release/'dataset_card.md').write_text('# Payoff Benchmark v1.0\n\n2419 questions, 60 rule-combination templates, 420 state groups, 300 contrast relations. Development376; heldout2043; fixed formal selection1049 (580 core,469 diagnostics), with284 complete contrast relations and zero one-sided pairs.\n\nTyped exact answers; terminal protocol v4.0; private reference answers and complete formal annotations are separate. Development cross-model engineering validation is not a formal capability ranking. Shared game backbones are not60 independent mechanisms. ID priors, finite paraphrases, no cross-game OOD, no independent human review and unknown pretraining contamination remain limitations. No formal paid authorization. Copyright/license decision remains with the owner.\n',encoding='utf-8')
    snapshot_files={str(p.relative_to(ROOT)).replace('\\','/'):sha(p.relative_to(ROOT)) for folder in ('src','scripts','tests') for p in (ROOT/folder).rglob('*.py') if '__pycache__' not in p.parts};blob=io.BytesIO()
    with zipfile.ZipFile(blob,'w',compression=zipfile.ZIP_DEFLATED) as archive:
        for path in snapshot_files:archive.write(ROOT/path,path)
    (private/'code_snapshot.zip').write_bytes(blob.getvalue())
    environment=dict(python=sys.version,implementation=platform.python_implementation(),platform=platform.platform(),sqlite=sqlite3.sqlite_version,required_dependencies='Python standard library only for construction, scoring, HTTP and statistical analysis',optional_figures_lock_sha256=sha('requirements-figures.lock') if (ROOT/'requirements-figures.lock').exists() else None,git_commit='not available; reproducible code identity uses full source SHA256 map and archived source zip')
    write(release/'environment.json',environment);write(private/'source_sha256.json',snapshot_files)
    locked=['src/task_answer_protocol.py','results/cross_model_v4/compatibility_receipt.json','src/answer_protocol.py','src/envelope_prompt.py','src/formal_batches.py','configs/formal_v05/batch_plan.json','src/model_client.py','src/inference_guard.py','scripts/run_formal_experiment.py','configs/formal_v05/plan.json','configs/formal_v05/model_registry.json','configs/formal_v05/requests.jsonl']
    freeze=dict(release='payoff-benchmark-v1.0',frozen=True,freeze_date='2026-12-13',candidate_sha256=sha(source),dataset_sha256=plan['dataset_sha256'],formal_request_sha256=plan['request_sha256'],protocol_retest_passed=True,protocol_evidence=evidence,template_version='v05-clarified-levy-helper',generator_version=sha('scripts/build_formal_candidate.py'),scorer_version='payoff-answer-v4.0-terminal',metric_definition_sha256=sha('docs/evaluation_protocol.md'),statistical_plan_sha256=sha('docs/statistical_analysis_plan.md'),scoring_source_hashes={p:snapshot_files[p] for p in ('src/answer_protocol.py','src/task_answer_protocol.py','scripts/score_protocol_v4.py','scripts/analyze_formal_experiment.py')},seeds=dict(dataset=20261215,oracle_QA=20261216,semantic_witness=20261217,formal_statistics=20261215),questions=dict(all=2419,development=376,heldout=2043,heldout_core=1041,heldout_diagnostics=1002,formal_selection=1049),contrast_relations=300,formal_complete_contrast_relations=284,formal_one_sided_contrast_relations=0,contrast_member_questions=532,formal_paid_authorization=False,inference_source_hashes={p:sha(p) for p in locked},public_artifact_sha256={str(p.relative_to(ROOT)).replace('\\','/'):sha(p.relative_to(ROOT)) for p in release.rglob('*') if p.is_file()},private_artifact_sha256={str(p.relative_to(ROOT)).replace('\\','/'):sha(p.relative_to(ROOT)) for p in private.iterdir() if p.is_file()},limitations=['Single-Agent rule/oracle authoring, no independent human validation','Policy templates share game backbones; not 60 independent mechanisms','OOD relative to project development, not pretraining knowledge','Limited lexical paraphrases; no cross-game OOD','Alias model weights may drift; only current cross-model development compatibility tested','Original 48-response protocol experiment failed and remains reported'])
    write(release/'freeze_manifest.json',freeze)
    # Existing executor uses this compatibility pointer. Candidate bytes stay
    # unchanged; they are not mislabeled as the released v1.0 records.
    write(ROOT/'data/formal_candidate_v05/freeze_manifest.json',freeze)
    acceptance.update(frozen=True,decision='FREEZE_V1_AFTER_CROSS_MODEL_V4_VALIDATION',blocking_criteria=[],release='data/benchmark_v1/freeze_manifest.json')
    for r in acceptance['criteria']:
        if r['id']==6:r.update(status='PASS_V4_WITH_RECORDED_V3_V31_FAILURES',evidence=evidence['active_confirmation'])
    write(ROOT/'results/formal_candidate_v05/acceptance.json',acceptance)
    print(json.dumps(dict(release=freeze['release'],frozen=True,dataset_sha256=freeze['dataset_sha256'],questions=freeze['questions'],formal_paid_authorization=False),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
