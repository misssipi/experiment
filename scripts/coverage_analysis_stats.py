"""Frozen offline statistics and noncausal error fingerprints for G0-G3."""
import itertools,random,statistics
from collections import defaultdict
from fractions import Fraction
SEED=2026122203
def paired(rows,left,right):
    ix={(r['sample_id'],r['method']):r for r in rows};pairs=[]
    for sid in sorted({r['sample_id'] for r in rows}):
        a,b=ix[sid,left],ix[sid,right];pairs.append(dict(sample_id=sid,game_type=a['game_type'],group_id=a['group_id'],rule_template_id=a['rule_template_id'],left_correct=a['correct'],right_correct=b['correct'],delta=int(b['correct'])-int(a['correct'])))
    grouped=defaultdict(list)
    for p in pairs:grouped[p['game_type']].append(p['delta'])
    assert len(grouped)==6 and all(len(v)==4 for v in grouped.values())
    rng=random.Random(SEED);boot=[]
    for _ in range(10000):boot.append(statistics.mean(rng.choice(v) for _,v in sorted(grouped.items()) for _ in v))
    boot.sort();means=[statistics.mean(v) for _,v in sorted(grouped.items())];delta=statistics.mean(p['delta'] for p in pairs)
    signs=[abs(statistics.mean(s*x for s,x in zip(sign,means))) for sign in itertools.product((-1,1),repeat=6)]
    return dict(comparison=right+'-'+left,n=24,repaired=sum(p['delta']==1 for p in pairs),regressed=sum(p['delta']==-1 for p in pairs),both_correct=sum(p['left_correct'] and p['right_correct'] for p in pairs),both_wrong=sum(not p['left_correct'] and not p['right_correct'] for p in pairs),accuracy_delta=delta,CI95=[boot[int(.025*(len(boot)-1))],boot[int(.975*(len(boot)-1))]],bootstrap=dict(reps=10000,seed=SEED,stratified_by='game_type',resampling_unit='state_group; one question per template/state'),game_sign_flip_p=sum(v>=abs(delta)-1e-12 for v in signs)/64,pairs=pairs)
def holm_two(comparisons):
    prior=0
    for rank,(_,c) in enumerate(sorted(enumerate(comparisons),key=lambda x:x[1]['game_sign_flip_p'])):
        prior=max(prior,min(1,(2-rank)*c['game_sign_flip_p']));c['Holm2_game_sign_flip_p']=prior
    return comparisons
def four_cells(rows,left,right):
    ix={(r['sample_id'],r['method']):r for r in rows};out=dict(n=0,repaired=0,regressed=0,both_correct=0,both_wrong=0)
    for sid in sorted({r['sample_id'] for r in rows}):
        if (sid,left) not in ix or (sid,right) not in ix:continue
        a,b=ix[sid,left]['correct'],ix[sid,right]['correct'];out['n']+=1;out['repaired']+=not a and b;out['regressed']+=a and not b;out['both_correct']+=a and b;out['both_wrong']+=not a and not b
    out['accuracy_delta']=(out['repaired']-out['regressed'])/out['n'] if out['n'] else None;return out

def fingerprints(actual,expected,claims,state):
    """Amount equalities nominate hypotheses only, never assign semantic cause."""
    out=[]
    if not isinstance(actual,dict):return out
    for p,value in actual.items():
        target=Fraction(expected[p]);got=Fraction(value)
        if got==target:continue
        active=[c for c in claims if c['subject']==p and c['active']]
        initial=sum((Fraction(c['value']) for c in active if c['role'].startswith('initial_')),Fraction(0))
        debit=sum((Fraction(c['value']) for c in active if Fraction(c['value'])<0),Fraction(0))
        reward=sum((Fraction(c['value']) for c in active if c['role'].startswith(('bonus_','subsidy_'))),Fraction(0))
        candidates=[]
        for name,delta in [('missing_initial_resource_candidate',-initial),('double_initial_resource_candidate',initial),('omitted_debits_candidate',-debit),('double_debits_candidate',debit),('omitted_conditional_reward_candidate',-reward)]:
            if delta and got==target+delta:candidates.append(name)
        snapshots=[c for c in claims if c['role']=='base_'+p and c['subject'] is None]
        if snapshots:
            base=Fraction(snapshots[0]['value'])
            if base!=target and got==base:candidates.append('omitted_settlement_candidate')
            if base and got==target+base:candidates.append('double_snapshot_or_replacement_as_addition_candidate')
        inactive_reward=[c for c in claims if c['subject']==p and not c['active'] and c['role'].startswith(('bonus_','subsidy_'))]
        if inactive_reward and state.get('bonus') and got==target+Fraction(state['bonus']):candidates.append('inactive_reward_added_candidate')
        if candidates:out.append(dict(participant=p,hypotheses=candidates,actual=str(got),expected=str(target),status='AMOUNT_FINGERPRINT_NOT_CAUSAL_ATTRIBUTION'))
    return out
