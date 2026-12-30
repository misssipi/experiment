"""Public-only selection and request manifests, disabled until separate approval."""
from collections import Counter,defaultdict
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import messages,VERSION

MODELS=[
 dict(model='qwen3.7-flash-2026-07-15',family='Qwen',input_price='0.2',output_price='0.8',reserve_input='1.2',reserve_output='4.8',source='https://platform.qianwenai.com/docs/models/qwen3-7-flash',version_kind='dated snapshot'),
 dict(model='deepseek-v4.1-flash-1017',family='DeepSeek',input_price='2',output_price='8',reserve_input='2',reserve_output='8',source='https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash',version_kind='named snapshot; busy tariff, no idle discount assumed'),
 dict(model='glm-5.1',family='GLM',input_price='6',output_price='24',reserve_input='8',reserve_output='28',source='https://platform.qianwenai.com/docs/models/glm-5-1',version_kind='provider alias; immutable weights NOT guaranteed'),
 dict(model='kimi-k2.6',family='Kimi',input_price='6.5',output_price='27',reserve_input='6.5',reserve_output='27',source='https://platform.qianwenai.com/docs/models/kimi-k2-6',version_kind='provider alias; immutable weights NOT guaranteed')]

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(path,rows):path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')
def main():
    if (ROOT/'data/benchmark_v1/freeze_manifest.json').exists():raise SystemExit('Published v1.0 exists; prepare cannot overwrite frozen experiment config')
    source=ROOT/'data/formal_candidate_v05/samples.jsonl';data=[json.loads(x) for x in source.read_text(encoding='utf-8').splitlines()];lookup={r['sample_id']:r for r in data};bytemplate=defaultdict(list)
    for r in data:
        if r['split']!='development' and r['wording_id']=='canonical' and '-contrast' not in r['sample_id']:bytemplate[r['rule_template_id']].append(r)
    selected=set()
    for template,rs in bytemplate.items():
        groups=sorted({r['group_id'] for r in rs});chosen={groups[0],groups[-2]}
        selected.update(r['sample_id'] for r in rs if r['group_id'] in chosen)
    pairs=[json.loads(x) for x in (source.parent/'contrast_pairs.jsonl').read_text(encoding='utf-8').splitlines()]
    for p in pairs:
        if all(lookup[s]['split']!='development' for s in (p['left'],p['right'])):selected.update((p['left'],p['right']))
    samples=[lookup[s] for s in sorted(selected)];requests=[]
    # The authorized 72-request cross-model development batch replaces Batch 0.
    for r in samples:
        for model in MODELS:
            for method in (('direct','step_by_step') if model['family'] in ('Qwen','DeepSeek') else ('direct',)):
                requests.append(dict(sample_id=r['sample_id'],method=method,model=model['model'],stage='formal',prompt_version=VERSION,messages=messages(r,method)))
    folder=ROOT/'configs/formal_v05';folder.mkdir(parents=True,exist_ok=True);write(folder/'samples.jsonl',samples);write(folder/'requests.jsonl',requests)
    costs=[]
    for model in MODELS:
        rs=[r for r in requests if r['model']==model['model']];inp=5000*len(rs);out=sum(900 if r['method']=='step_by_step' else 150 for r in rs)
        amount=(D(inp)*D(model['input_price'])+D(out)*D(model['output_price']))/1000000
        costs.append(dict(model=model['model'],calls=len(rs),estimated_input_tokens=inp,estimated_output_tokens=out,estimated_original_price_cny=str(amount),price_verified_date='2026-12-13',account_access='Stage A succeeded in cross_model_v4; see separate complete compatibility report',**{k:v for k,v in model.items() if k not in ('model',)}))
    plan=dict(dataset_version='payoff-benchmark-v0.5-candidate',dataset_sha256=sha(source),sample_sha256=sha(folder/'samples.jsonl'),request_sha256=sha(folder/'requests.jsonl'),enabled=False,authorization_status='pending',dataset_freeze_required=True,protocol_retest_pass_required=True,source_path='data/formal_candidate_v05/samples.jsonl',samples=len(samples),template_ids=len(bytemplate),by_task=dict(Counter(r['task_type'] for r in samples)),by_split=dict(Counter(r['split'] for r in samples)),normal_calls=len(requests),access_check_calls=0,formal_calls=len(requests),compatibility_evidence='results/cross_model_v4/compatibility_receipt.json',attempt_cap=((len(requests)*11+9)//10),cost_cap_cny='145',project_planning_cap_cny='150',authorized_development_cap_cny='5',models=costs,estimated_total_cny=str(sum(D(r['estimated_original_price_cny']) for r in costs)),temperature=0,max_tokens=2048,enable_thinking=False,native_schema=False,base_url='https://maas.qianwenaiapi.com/compatible-mode/v1',key_source='existing local LLM_API_KEY; all four Stage A calls succeeded',rate_rpm=6,minimum_dispatch_hours=round(len(requests)/6/60,2),seed=20261215,selection='two canonical evaluation groups per template, plus all evaluable contrast pair endpoints; no gold consulted',skipped_families='GPT/Gemini/Claude not selected for current core matrix; separate account, endpoint and pricing verification required before adding',limitations=['provider diversity limited; four families through one platform','alias models can drift; log response.model and timestamps','no new inference architecture or CGPR','thinking and temperature requests must be checked in access-stage responses; unknown behavior stops affected model, never silently assume support','v4 cross-model extraction gate required; old v3/v3.1 failures preserved'])
    (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8');(folder/'model_registry.json').write_text(json.dumps(MODELS,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps({k:v for k,v in plan.items() if k!='models'},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
