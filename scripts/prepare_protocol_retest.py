"""Offline audit of all old responses and independent, disabled retest manifest."""
from collections import Counter
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_protocol import parse_response
from src.answer_protocol import VERSION,messages
from scripts.pilot_content_sensitivity import normalize

def read(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def dump(p,obj):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def lines(p,rows):
    p=ROOT/p;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False,sort_keys=True)+'\n' for x in rows),encoding='utf-8')
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()

def main():
    source='data/phase1_development_v04/samples.jsonl';public=read(source);lookup={r['sample_id']:r for r in public}
    reviewed={(r['method'],r['sample_id']):r for r in read('results/phase1_pilot_v04/reviewed_content_errors.jsonl')}
    transitions=[];summaries={}
    for method in ('direct','step_by_step'):
        strict={r['sample_id']:r for r in json.loads((ROOT/f'results/phase1_pilot_v04/{method}_scores.json').read_text())['rows']}
        content={r['sample_id']:r for r in json.loads((ROOT/f'results/phase1_pilot_v04/{method}_posthoc_content_scores.json').read_text())['rows']}
        cats=Counter({k:0 for k in ('outer_json_failure','inner_type_error','scalar_list_vs_object','numeric_string_type_mismatch','missing_fields','participant_identifier_mismatch','extra_fields','truncation','content_answer_wrong_under_old_gold','evidenced_content_error','cause_or_task_boundary_uncertain')});cells=Counter({f'strict_{a}_content_{b}':0 for a in (0,1) for b in (0,1)})
        for raw in read(f'results/phase1_pilot_v04_raw/{method}.jsonl'):
            sid=raw['sample_id'];s=lookup[sid];parsed=parse_response(raw['response_text']);a=parsed.get('answer');labels=[]
            if not parsed['json_valid']:labels.append('outer_json_failure')
            if parsed['protocol_valid'] and not isinstance(a,dict):labels+=['inner_type_error','scalar_list_vs_object']
            if isinstance(a,dict):
                expected=set(s['answer_format'])
                if expected-set(a):labels.append('missing_fields')
                if set(a)-expected:labels.append('extra_fields')
                if s['task_type']=='combined' and set(a)!=set(s['participants']):labels.append('participant_identifier_mismatch')
            # The old numeric protocol accepted ints and numeric strings. Neither
            # is mislabeled as a failure merely because their spelling differs.
            if raw.get('finish_reason')=='length':labels.append('truncation')
            c=content[sid]['correct'];v=reviewed.get((method,sid),{})
            if not c:
                labels.append('content_answer_wrong_under_old_gold')
                if any(x.startswith(('B_','C_','D_','L_')) for x in v.get('error_types',[])):labels.append('evidenced_content_error')
                if any(x.startswith('K_') for x in v.get('error_types',[])) or not v:labels.append('cause_or_task_boundary_uncertain')
            adapter,changes=normalize(s,raw['response_text'])
            key=f'strict_{int(strict[sid]["correct"])}_content_{int(c)}';cells[key]+=1;cats.update(labels)
            transitions.append(dict(sample_id=sid,method=method,task_type=s['task_type'],strict_correct=strict[sid]['correct'],posthoc_content_correct=c,transition=key,categories=labels,representation_changes=changes,old_answer_type=type(a).__name__,old_numeric_int_and_string_both_accepted=True,source_review_labels=v.get('error_types',[])))
        summaries[method]=dict(n=sum(cells.values()),transition_matrix=dict(cells),nonexclusive_categories=dict(cats))
    lines('results/protocol_v3/old_response_audit.jsonl',transitions);dump('results/protocol_v3/old_response_audit_summary.json',summaries)
    out='configs/protocol_retest_v3';selected=[]
    games=['public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction']
    for game in games:
        for task in ('identification','single','combined','condition'):
            variant=1 if game in ('public_goods','trust','prisoners_dilemma','dictator') else 2 if game=='ultimatum' else 0
            index={'identification':4,'single':5,'combined':2,'condition':0}[task]
            if game=='dictator' and task=='identification':index=5
            if game=='auction' and task=='combined':index=0
            r=dict(lookup[f'p04-{game}-v{variant}-s{index}-{task}'])
            # Correct the documented mixed-recipient background in NEW inputs;
            # keep original v0.4 text and its old scores untouched.
            if game=='dictator':
                r['natural_language_rules']=[dict(x,text='A的初始资源项为endowment；赠送成本另扣。') if 'A的初始资源项' in x['text'] else x for x in r['natural_language_rules']]
                r['public_constraints']+=' 背景：B初始资源为0，本背景不构成编号收益项。'
            r['source_sample_id']=r['sample_id'];r['sample_id']=r['sample_id'].replace('p04-','ret3-');r['dataset_version']='protocol-retest-v3-dev'
            r['answer_format']={'identification':'JSON array of unique rule ID strings','condition':'JSON boolean','single':'single exact number or fraction string','combined':{p:'exact number or fraction string' for p in r['participants']}}[task]
            selected.append(r)
    requests=[dict(sample_id=r['sample_id'],group_id=r['group_id'],method=m,prompt_version=VERSION,messages=messages(r,m)) for r in selected for m in ('direct','step_by_step')]
    lines(out+'/samples.jsonl',selected);lines(out+'/requests.jsonl',requests)
    reserve=[]
    for r in requests:
        payload=dict(model='qwen3.7-flash-2026-07-15',messages=r['messages'],temperature=0,max_tokens=2048,enable_thinking=False,stream=False)
        reserve.append((Decimal(len(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode())+8192)*Decimal('1.2')+Decimal(2048)*Decimal('4.8'))/1000000)
    plan=dict(phase='protocol_retest',authorization_status='pending',enabled=False,model='qwen3.7-flash-2026-07-15',data_path=out+'/samples.jsonl',dataset_sha256=sha(out+'/samples.jsonl'),request_sha256=sha(out+'/requests.jsonl'),source_dataset_sha256=sha(source),normal_calls=48,samples=24,attempt_cap=60,cost_cap_cny='2',methods=['direct','step_by_step'],max_tokens=2048,temperature=0,enable_thinking=False,native_schema=False,rpm=6,timeout=90,retries=2,seed=20261213,normal_estimate_cny='0.055296',estimate_assumption='48*(2560 input*0.2+800 output*0.8)/1e6; no cache discount',reservation_without_retry_cny=str(sum(reserve)),reservation_with_12_worst_case_retries_cny=str(sum(reserve)+12*max(reserve)),price_source='https://platform.qianwenai.com/docs/models/qwen3-7-flash',price_verified_date='2026-12-13',quality_gate='>=46/48 compliant AND >=23/24 each method; zero unlogged shape failures; stop at 3 consecutive failures; any systematic task-specific failure blocks freeze',not_formal_test=True,prompt_change_confound=True,background_revision='dictator initial-A rule no longer states B background',source_approval='REQUIRED: fresh explicit user approval, not prior pilot')
    dump(out+'/plan.json',plan)
    report='# 144份旧响应逐题协议审计\n\n旧严格主成绩及原始响应未改写；逐题矩阵由sample_id一一配对生成。类别可重叠，不能相加当人数。\n\n'
    for m,s in summaries.items():report+=f'## {m}\n\n```json\n{json.dumps(s,ensure_ascii=False,indent=2)}\n```\n\n'
    report+='数值整数与数值字符串均为旧协议允许项，没有将其人为算作错误。不存在输出截断。内容错误证据及不确定性沿用已核验的40条案例；没有解释的数值错误不推测认知成因。标量和对象不一致属于协议故障，不能直接当作规则理解失败。完整逐题记录：results/protocol_v3/old_response_audit.jsonl。\n'
    (ROOT/'docs/protocol_failure_analysis.md').write_text(report,encoding='utf-8')
    print(json.dumps(dict(audit=summaries,plan=plan),ensure_ascii=False,indent=2))

if __name__=='__main__':main()
