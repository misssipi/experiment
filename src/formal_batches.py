"""Public-only staged execution gates. No semantic answers or accuracy inputs."""
from collections import Counter
from decimal import Decimal as D
import hashlib
import json

def request_key(row):
    return (row['stage'],row['sample_id'],row['model'],row['method'])

def make_plan(requests, request_sha256):
    formal=[i for i,r in enumerate(requests) if r['stage']=='formal']
    assert len(formal)==6294 and len(requests)==6294
    batches=[dict(batch=1,indices=formal[:120],attempt_cap=132,cost_cap_cny='5',role='first fixed 120 formal requests'),
             dict(batch=2,indices=formal[120:],attempt_cap=6792,cost_cap_cny='140',role='remaining fixed formal requests')]
    return dict(version='formal-batches-v2-after-cross-model',request_sha256=request_sha256,enabled=False,
                authorization_status='pending',normal_calls=6294,attempt_cap=6924,cost_cap_cny='145',project_planning_cap_cny='150',development_reserved_cap_cny='5',batches=batches,
                stop_rules=dict(unexpected_thinking=True,model_identity_change=True,missing_usage=True,any_truncation=True,
                    per_model_method_recent_window=20,max_unparseable_before_stop=2,strict_pc_not_a_stop_gate=True),
                acceptance='Engineering only; NEVER read formal semantic accuracy to decide continuation',
                protocol_status='v4 cross-model development receipt + v1 freeze required; old standalone access checks removed')

def authorize_batch(plan, batch, approval, previous):
    if batch not in (1,2):raise ValueError('Explicit --batch 1 or 2 required; no repeated Batch0')
    if (not approval.get('enabled') or approval.get('authorization_status')!='user_approved'
            or not approval.get('approval_record') or batch not in approval.get('authorized_batches',[])):
        raise ValueError('Independent formal/batch approval absent')
    if approval.get('batch_plan_sha256')!=hashlib.sha256(json.dumps(plan,sort_keys=True).encode()).hexdigest():
        raise ValueError('Batch plan approval does not match')
    if batch==2:
        if not previous or previous.get('batch')!=1 or not previous.get('complete') or not previous.get('engineering_gate_passed'):
            raise ValueError('Previous formal batch not complete/passed')
        if previous.get('request_sha256')!=plan['request_sha256']:raise ValueError('Receipt from other manifest')
    item=next(b for b in plan['batches'] if b['batch']==batch)
    before_attempts=previous['cumulative_network_attempts'] if previous else 0
    before_cost=D(previous['cumulative_ledger_cny']) if previous else D(0)
    return item,min(plan['attempt_cap'],int(approval['attempt_cap']),before_attempts+item['attempt_cap']),min(D(plan['cost_cap_cny']),D(approval['cost_cap_cny']),before_cost+D(item['cost_cap_cny']))

def stop_reason(batch, row, history):
    if row.get('unexpected_thinking'):return 'unexpected_thinking'
    if row.get('response_model')!=row['model']:return 'model_identity_change'
    usage=row.get('usage') or {}
    if any(type(usage.get(k)) is not int or usage[k]<0 for k in ('prompt_tokens','completion_tokens')):return 'missing_usage'
    if row.get('finish_reason')!='stop':return 'truncation_or_unexpected_finish'
    recent=[x for x in history if (x['model'],x['method'])==(row['model'],row['method'])][-20:]
    if sum(not x['monitor'].get('interpretable',x['monitor']['protocol_valid']) for x in recent)>=2:return 'repeated_unparseable'
    return None

def forecast_remaining(requests, completed, registry):
    """Heuristic cost checkpoint, never a billing guarantee or semantic gate."""
    lookup={request_key(r):r for r in requests};done={request_key(r):r for r in completed}
    ratios={};outputs={};prices={r['model']:r for r in registry}
    for key,row in done.items():
        usage=row.get('usage') or {};request=lookup[key]
        if any(type(usage.get(k)) is not int for k in ('prompt_tokens','completion_tokens')):continue
        size=sum(len(m['content'].encode('utf-8')) for m in request['messages'])
        ratios.setdefault(row['model'],[]).append(D(usage['prompt_tokens'])/max(1,size))
        outputs.setdefault((row['model'],row['method']),[]).append(usage['completion_tokens'])
    if any(r['model'] not in ratios for r in requests):return None
    estimate=D(0)
    for key,r in lookup.items():
        if key in done:continue
        size=sum(len(m['content'].encode('utf-8')) for m in r['messages'])
        inp=D(size)*max(ratios[r['model']])*D('1.25')+32
        observed=outputs.get((r['model'],r['method']),[])
        out=max(D(900 if r['method']=='step_by_step' else 150),
                D(sum(observed))/len(observed)*D('1.25') if observed else D(0))
        out=min(D(2048),out);price=prices[r['model']]
        estimate+=(inp*D(price['reserve_input'])+out*D(price['reserve_output']))/1000000
    return estimate
