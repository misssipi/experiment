"""Freeze amended 72-question pilot under the user's existing 160-call/5-CNY approval."""
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_protocol import messages
from src.phase1_games import GAMES

PROMPT_VERSION='phase1-answer-v2-structured-steps'
def prepare():
    folder=ROOT/'configs/phase1_pilot_v04';folder.mkdir(exist_ok=True)
    source=ROOT/'data/phase1_development_v04/samples.jsonl'
    data=[json.loads(x) for x in source.read_text(encoding='utf-8').splitlines()]
    selected=[]
    for game in GAMES:
        for v in range(3):
            first=(GAMES.index(game)+v)%6;second=(first+1)%6
            if game=='ultimatum' and v==2:first,second=4,2 # compare nonbinding identification with binding numerical minimum
            for task,index in [('identification',first),('condition',first),('single',second),('combined',second)]:
                selected.append(next(r for r in data if r['rule_template_id']==f'{game}-v{v}' and r['group_id'].endswith(f'-s{index}') and r['task_type']==task))
    assert len(selected)==72 and len({r['sample_id'] for r in selected})==72
    requests=[]
    for r in selected:
        for method in ('direct','step_by_step'):
            msg=messages(r,method)
            if method=='step_by_step':
                msg[0]['content']='仅根据公开规则与状态求解。先在explanation字符串中依次说明：(1)目标参与者和有关规则；(2)条件是否满足及互斥/覆盖；(3)收益公式；(4)精确计算。识别或真假题不必编造数值步骤。然后提供answer，其格式与answer_format完全相同。只输出一个JSON对象，包含explanation和answer。数值使用精确整数或分数字符串，布尔使用JSON true/false。不要使用博弈名称的默认规则。'
            requests.append(dict(sample_id=r['sample_id'],group_id=r['group_id'],method=method,prompt_version=PROMPT_VERSION,messages=msg))
    request_path=folder/'requests.jsonl'
    request_path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in requests),encoding='utf-8')
    (folder/'samples.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in selected),encoding='utf-8')
    reserve=Decimal(0)
    for r in requests:
        payload=dict(model='qwen3.7-flash-2026-07-15',messages=r['messages'],temperature=0,max_tokens=2048,enable_thinking=False,stream=False)
        reserve+=(Decimal(len(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode())+8192)*Decimal('1.2')+Decimal(2048)*Decimal('4.8'))/1000000
    plan=dict(phase='phase1_pilot',authorization_status='user_approved',enabled=True,quality_gate_passed=False,
              approval_record='docs/USER_PILOT_DIRECTIVE_20261213.md',budget_scope='this amended 72-question two-prompt development pilot ONLY',
              data_path='data/phase1_development_v04/samples.jsonl',data_version='phase1-dev-v0.4',dataset_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
              request_sha256=hashlib.sha256(request_path.read_bytes()).hexdigest(),model='qwen3.7-flash-2026-07-15',
              provider='qianwen',methods=['direct','step_by_step'],normal_calls=144,samples=72,groups=len({r['group_id'] for r in selected}),
              templates=18,games=6,proposed_attempt_cap=160,proposed_cost_cap_cny='5',max_tokens=2048,temperature=0,
              native_schema=False,enable_thinking=False,serial_rpm=6,timeout_seconds=90,max_retries=2,
              estimated_reservation_without_retry_cny=str(reserve),seed=20261213,api_seed='not requested; version support not verified',
              price_source='https://platform.qianwenai.com/docs/models/qwen3-7-flash',price_verified_date='2026-12-13',
              input_reservation_price_cny_per_million='1.2',output_reservation_price_cny_per_million='4.8',
              previous_request_manifest='configs/archive/phase1_v03_pre_revision/phase1_pilot_requests.jsonl',
              resampling_reason='clarified single-recipient payoff atoms, revised conditional/override mechanisms, and more template-state groups; user explicitly permits resampling',
              confounding='tasks use two different states per template; single/combined and identification/condition are within-state pairs; not a causal complexity experiment',
              stop_on_consecutive_invalid_protocol=3,not_a_formal_test=True)
    (folder/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(plan,ensure_ascii=False,indent=2));return plan
if __name__=='__main__':prepare()
