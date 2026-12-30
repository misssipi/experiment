"""Offline independent atomic answers, properties, split and provenance QA."""
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
import random
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_formal_candidate import template,state_rows,reference,ledger,validate,base_state,base_variant,EXTRA_FIELDS,GAMES,FOLDER,PRIVATE
from scripts.phase1_v04_templates import reference as old_reference,calculate,annotate
from src.answer_protocol import score_one,messages

def atom_oracle(game,v,s):
    """Independent explicit branch table, no IR, AST, or text parsing."""
    bv=base_variant(v);out={};active={}
    def add(role,who,amount,enabled=True):out[role]=(who,F(amount) if enabled else F(0));active[role]=bool(enabled)
    if game=='public_goods':
        total=s['cA']+s['cB'];pool=F(s['m_num']*total,s['m_den'])
        for p in ('A','B'):
            add('initial_'+p,p,s['e'+p]);add('cost_'+p,p,-s['c'+p]);add('share_'+p,p,pool/2 if bv!=2 else pool*s['c'+p]/total if total else 0)
            if bv==1:add('bonus_'+p,p,s['bonus'],total>=s['threshold'] and s['c'+p]>0)
    elif game=='trust':
        for role,who,amount in [('initial_A','A',s['eA']),('sent_A','A',-s['sent']),('initial_B','B',s['eB']),('received_B','B',s['m']*s['sent']),('returned_B','B',-s['returned']),('returned_A','A',s['returned'])]:add(role,who,amount)
        if bv==1:add('bonus_B','B',s['bonus'],s['returned']>=s['threshold'] and s['sent']>0)
        if bv==2:add('fee_A','A',-s['fee'],s['sent']>0)
    elif game=='ultimatum':
        add('accepted_A','A',s['pot']-s['offer'],s['accept']);add('accepted_B','B',s['offer'],s['accept'] and (bv!=2 or s['offer']>=s['minimum']))
        for p in ('A','B'):add('rejected_'+p,p,s['outside'+p] if bv==2 else 0,not s['accept'])
        if bv==1:add('fee_B','B',-s['fee'],s['accept'])
        if bv==2:add('minimum_B','B',s['minimum'],s['accept'] and s['offer']<s['minimum'])
    elif game=='prisoners_dilemma':
        cases={'CC':('R','R'),'CD':('S','T'),'DC':('T','S'),'DD':('P','P')}
        for actions,keys in cases.items():
            for p,k in zip(('A','B'),keys):add('base_'+actions+'_'+p,p,s[k],s['aA']+s['aB']==actions)
        for p in ('A','B'):
            if bv==1:add('bonus_'+p,p,s['bonus'],s['aA']==s['aB']=='C')
            if bv==2:add('fine_'+p,p,-s['fine'],s['a'+p]=='D')
    elif game=='dictator':
        add('initial_A','A',s['endowment']);add('gift_A','A',-s['gift']);add('gift_B','B',s['gift'])
        if bv==1:add('subsidy_B','B',s['bonus'],s['gift']>=s['threshold'])
        if bv==2:add('match_B','B',(s['m']-1)*s['gift'])
    elif game=='auction':
        bidders=['A','B','C'];ordered=sorted(bidders,key=lambda p:(-s['bid'+p],bidders.index(p)));winner=ordered[0];second=sorted(s['bid'+p] for p in bidders)[1]
        for p in bidders:
            add('value_'+p,p,s['value'+p],p==winner);add('payment_'+p,p,-(second if bv==0 else s['bid'+p]),bv==2 or p==winner)
    b=old_reference(game,bv,base_state(s))['payoffs'];ps=list(b)
    if v==3:
        flag=b['A']>=s['settle_threshold'];a=min(max(b['A'],0),s['transfer_cap']);add('settle_debit_A','A',-a,flag);add('settle_credit_B','B',a,flag)
    elif v==4:
        receivers=[p for p in ps if b[p]<s['settle_threshold']];n=len(receivers);levies={p:max(b[p],0)*F(s['tax_num'],s['tax_den']) for p in ps};pool=sum(levies.values(),F(0))
        for p in ps:add('levy_'+p,p,-levies[p],n>0);add('rebate_'+p,p,pool/n if n else 0,p in receivers)
    elif v==5:
        for role,(p,value) in list(out.items()):
            if b[p]<s['settle_minimum']:out[role]=(p,F(0));active[role]=False
        for p in ps:add('floor_'+p,p,s['settle_minimum'],b[p]<s['settle_minimum'])
    elif v in (6,7):
        for p in ps:
            add('settle_tax_'+p,p,-max(b[p]+(s['settle_grant'] if v==7 else 0),0)*F(s['tax_num'],s['tax_den']));add('grant_'+p,p,s['settle_grant'])
    elif v==8:
        for p in ps:add('peer_bonus_'+p,p,sum((max(b[q],0) for q in ps if q!=p),F(0))*F(s['match_num'],s['match_den'])/(len(ps)-1))
    elif v==9:
        flag=b['A']<s['settle_threshold'];add('penalty_A','A',-s['settle_fee'],flag);add('compensate_B','B',min(s['settle_fee'],s['transfer_cap']),flag and s['settle_fee']>0)
    return out,active

def condition_oracle(game,v,s,target):
    b=old_reference(game,base_variant(v),base_state(s))['payoffs'];bv=base_variant(v)
    if v==3:return b['A']>=s['settle_threshold']
    if v==4:return any(x<s['settle_threshold'] for x in b.values())
    if v==5:return b[target]<s['settle_minimum']
    if v==9:return b['A']<s['settle_threshold'] and s['settle_fee']>0
    if game=='public_goods':return s['cA']+s['cB']>=s['threshold'] and s['c'+target]>0 if bv==1 else s['cA']+s['cB']>0
    if game=='trust':return s['returned']>=s['threshold'] and s['sent']>0 if bv==1 else s['sent']>0
    if game=='ultimatum':return s['accept'] and s['offer']<s['minimum'] if bv==2 else s['accept']
    if game=='prisoners_dilemma':return s['a'+target]=='D' if bv==2 else s['aA']==s['aB']=='C'
    if game=='dictator':return s['gift']>=s['threshold'] if bv==1 else s['gift']>0
    order=sorted(('A','B','C'),key=lambda p:(-s['bid'+p],('A','B','C').index(p)));return order[0]==target

def check(game,v,s):
    t=template(game,v);expected,flags=atom_oracle(game,v,s);env={k:F(x) if type(x)is int else x for k,x in s.items()};totals={p:F(0) for p in t['participants']}
    for r in t['rules']:
        enabled=bool(calculate(r['condition'],env));val=calculate(r['formula'],env) if enabled else F(0);env[r['role']]=val
        if r['target'] is not None:
            if expected[r['role']]!=(r['target'],val) or flags[r['role']]!=enabled:raise AssertionError(('atom',game,v,s,r['role'],expected[r['role']],val))
            totals[r['target']]+=val
    ref=reference(game,v,s);events,_=ledger(game,v,s)
    if ref!=events or ref!=totals:raise AssertionError('Final payoff oracle disagreement')
    for target in t['participants']:
        if bool(calculate(t['condition'].format(target=target),env))!=condition_oracle(game,v,s,target):raise AssertionError('Condition oracle disagreement')
    return totals

def main():
    rng=random.Random(20261216);count=0
    for game in GAMES:
        for v in range(10):
            for s in state_rows(game,v):check(game,v,s)
            for j in range(100):
                s=dict(rng.choice(state_rows(game,v)))
                # Randomize legal monetary resources, actions and extension
                # thresholds while preserving each base mechanism's legality.
                if game=='public_goods':s['cA']=rng.randint(0,s['eA']);s['cB']=rng.randint(0,s['eB'])
                elif game=='trust':s['sent']=rng.randint(0,s['eA']);s['returned']=rng.randint(0,s['m']*s['sent'])
                elif game=='ultimatum':s['offer']=rng.randint(0,s['pot']);s['accept']=rng.choice([True,False])
                elif game=='prisoners_dilemma':s['aA']=rng.choice(['C','D']);s['aB']=rng.choice(['C','D'])
                elif game=='dictator':s['gift']=rng.randint(0,s['endowment'])
                else:
                    for p in ('A','B','C'):s['bid'+p]=rng.randint(0,12)
                if v>=3:
                    for k in EXTRA_FIELDS[v]:
                        if k not in ('tax_num','tax_den','match_num','match_den'):s[k]=rng.randint(0,15)
                check(game,v,s);count+=1
    public=[json.loads(x) for x in (FOLDER/'samples.jsonl').read_text(encoding='utf-8').splitlines()];gold=[json.loads(x) for x in (PRIVATE/'formal_candidate_v05.jsonl').read_text(encoding='utf-8').splitlines()];goldmap={r['sample_id']:r for r in gold}
    if len(goldmap)!=len(public) or len({r['sample_id'] for r in public})!=len(public):raise AssertionError('IDs')
    for r in public:
        g=goldmap[r['sample_id']];test=score_one(r,json.dumps({'answer':g['answer']}),g['answer'])
        if not test['end_to_end_correct']:raise AssertionError(('scorer self consistency',r['sample_id']))
        payload=json.dumps(messages(r));
        if any(k in payload for k in ('gold_payoffs','gold_execution','source_roles','oracle_version','data/private_gold')):raise AssertionError('Inference leakage')
    # All original paid model inputs excluded, rather than relying on ID prefixes.
    old=[json.loads(x) for x in (ROOT/'configs/phase1_pilot_v04/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    key=lambda r:json.dumps([r['game_type'],r['game_state'],r['task_type']],sort_keys=True)
    oldkeys={key(r) for r in old};overlap=[r['sample_id'] for r in public if r['split']!='development' and key(r) in oldkeys]
    if overlap:raise AssertionError(('Old paid inputs reused',overlap))
    # Group split integrity; deliberate paired ID/paraphrase transfer disclosed.
    groups={}
    for r in public:groups.setdefault(r['group_id'],set()).add(r['split'])
    if any(len(x)>1 for x in groups.values()):raise AssertionError('Task group split leakage')
    exact=lambda r:json.dumps({k:r[k] for k in ('natural_language_rules','participants','game_state','question','answer_format')},sort_keys=True,ensure_ascii=False)
    duplicates=len(public)-len({exact(r) for r in public})
    if duplicates:raise AssertionError('Duplicate public question')
    relations=Counter();pairs=[json.loads(x) for x in (PRIVATE/'formal_v05_contrast_gold.jsonl').read_text(encoding='utf-8').splitlines()]
    for p in pairs:
        left=goldmap[p['left']]['answer'];right=goldmap[p['right']]['answer']
        if p['expected_relation']=='equal' and left!=right:raise AssertionError('Invariance mismatch')
        if p['expected_relation']=='different' and left==right:raise AssertionError('Contrast mismatch')
        if p['expected_relation']=='equivariant':
            task=goldmap[p['left']]['task_type'];mp=p['participant_map'];transformed={mp[k]:v for k,v in left.items()} if task=='combined' else mp[left] if task=='subject' else left
            if transformed!=right:raise AssertionError('Renaming mismatch')
        relations[p['kind']]+=1
    report=dict(random_legal_state_checks=count,canonical_group_checks=360,all_atomic_amount_and_activation_crosschecks=True,scorer_gold_serialization_checks=len(public),old_paid_input_overlap_nondev=len(overlap),duplicate_exact_questions=duplicates,split_group_mismatches=0,contrast_relation_checks=len(pairs),contrast_types=dict(relations),all_checks_passed=True,formal_freeze=False,unresolved_blockers=['fresh real protocol retest pending approval','multi-model adapters/access not yet verified'],limitations=['Same agent authored both formulas and events; no independent human audit','Subject and binding labels use direct source annotations/field access, not a separate formal semantics proof','6000 randomized checks sample with replacement; finite tests are not formal verification'])
    out=ROOT/'results/formal_candidate_v05';out.mkdir(parents=True,exist_ok=True);(out/'quality_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
