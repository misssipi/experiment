"""Separate UNAUTHORIZED 12-call prompt clarification confirmation manifest."""
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.envelope_prompt import messages,VERSION

def main():
    folder=ROOT/'configs/protocol_confirmation_v31';folder.mkdir(exist_ok=True)
    if (folder/'plan.json').exists() and json.loads((folder/'plan.json').read_text(encoding='utf-8'))['authorization_status']!='pending':raise SystemExit('Approved/executed confirmation must not be rebuilt')
    data=[json.loads(x) for x in (ROOT/'configs/protocol_retest_v3/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    tasks=dict(public_goods='identification',trust='single',ultimatum='combined',prisoners_dilemma='single',dictator='identification',auction='condition')
    samples=[r for r in data if tasks[r['game_type']]==r['task_type']];assert len(samples)==6
    requests=[dict(sample_id=r['sample_id'],method=m,prompt_version=VERSION,messages=messages(r,m)) for r in samples for m in ('direct','step_by_step')]
    for name,rows in [('samples',samples),('requests',requests)]:
        (folder/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')
    reservations=[]
    for r in requests:
        payload=dict(model='qwen3.7-flash-2026-07-15',messages=r['messages'],temperature=0,max_tokens=2048,enable_thinking=False,stream=False)
        reservations.append((D(len(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode())+8192)*D('1.2')+D(2048)*D('4.8'))/1000000)
    plan=dict(phase='protocol_confirmation',authorization_status='pending',enabled=False,samples=6,normal_calls=12,attempt_cap=16,cost_cap_cny='1',model='qwen3.7-flash-2026-07-15',prompt_version=VERSION,scorer_version='payoff-answer-v3 UNCHANGED',sample_sha256=hashlib.sha256((folder/'samples.jsonl').read_bytes()).hexdigest(),request_sha256=hashlib.sha256((folder/'requests.jsonl').read_bytes()).hexdigest(),estimated_original_price_cny='0.013824',estimate_basis='12*(2560 input*.2+800 output*.8)/1e6; conservative planning, no cache discount',reservation_with_4_worst_case_retries_cny=str(sum(reservations)+4*max(reservations)),max_tokens=2048,temperature=0,enable_thinking=False,native_schema=False,rpm=6,retries=2,timeout=90,quality_gate=dict(min_compliant=11,total=12,min_compliant_each_setting=5,zero_missing_answer_envelopes=True,no_repeated_format_failure_category=True,all_online_offline_checks_agree=True,no_truncation=True),quality_gate_explanation='Prospective targeted regression, one isolated logged JSON error allowed; no population reliability claim. Original 48-call v3 gate remains FAILED.',budget_scope='NEW approval required; never use the completed 48-call batch remaining retry allowance',previous_evidence='results/protocol_retest_v3/detailed_audit.json')
    (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(plan,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
