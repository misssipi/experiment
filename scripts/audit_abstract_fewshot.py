"""Own-example and source-only counterfactual verification; no target inputs."""
import ast,collections,itertools,json,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,jl,save,lines,source_only_guard

def evaluate(expression,env):
    def go(n):
        if isinstance(n,ast.Constant):return F(n.value) if type(n.value) is int else n.value
        if isinstance(n,ast.Name):return env[n.id]
        if isinstance(n,ast.UnaryOp):return not go(n.operand) if isinstance(n.op,ast.Not) else -go(n.operand)
        if isinstance(n,ast.BinOp):
            a,b=go(n.left),go(n.right)
            if isinstance(n.op,ast.Add):return a+b
            if isinstance(n.op,ast.Sub):return a-b
            if isinstance(n.op,ast.Mult):return a*b
            if isinstance(n.op,ast.Div):return a/b
        if isinstance(n,ast.IfExp):return go(n.body) if go(n.test) else go(n.orelse)
        if isinstance(n,ast.BoolOp):return all(go(v) for v in n.values) if isinstance(n.op,ast.And) else any(go(v) for v in n.values)
        if isinstance(n,ast.Compare):
            a=go(n.left)
            for op,bnode in zip(n.ops,n.comparators):
                b=go(bnode)
                ok={ast.Eq:lambda:a==b,ast.NotEq:lambda:a!=b,ast.Lt:lambda:a<b,ast.LtE:lambda:a<=b,ast.Gt:lambda:a>b,ast.GtE:lambda:a>=b}[type(op)]()
                if not ok:return False
                a=b
            return True
        if isinstance(n,ast.Call):
            args=[go(v) for v in n.args]
            if n.func.id=='min':return min(args)
            if n.func.id=='max':return max(args)
            if n.func.id=='winner_id':
                assert len(args)==3
                return 'ABC'[max(range(3),key=lambda i:(args[i],-i))]
        raise ValueError('Unsupported audit expression')
    return go(ast.parse(expression,mode='eval').body)

def state_env(state):return {k:F(v) if type(v) is int else v for k,v in state.items()}
def run(ir,state):
    env=state_env(state);active={};totals={p:F(0) for p in ir['participants']}
    for n in ir['nodes']:
        on=bool(evaluate(n['guard'],env));value=evaluate(n['expression'],env) if on else F(0)
        active[n['role']]=on;env[n['role']]=value
        if n['subject'] is not None:totals[n['subject']]+=value
        if n['snapshot_scope']:assert value==sum((env[r] for r in n['snapshot_scope']),F(0))
    return env,active,totals

def closed_reference(ir,s):
    """Independent closed forms, selected by visible source roles, not templates."""
    s=state_env(s);g=ir['game'];ns={n['role']:n for n in ir['nodes']};roles=set(ns)
    if g=='public_goods':
        contrib=s['cA']+s['cB'];pool=s['m_num']*contrib/s['m_den']
        if 'if' in ns['share_A']['expression']:
            a=pool*s['cA']/contrib if contrib else F(0);b=pool*s['cB']/contrib if contrib else F(0)
        else:a=b=pool/2
        totals=dict(A=s['eA']-s['cA']+a,B=s['eB']-s['cB']+b)
    elif g=='trust':
        totals=dict(A=s['eA']-s['sent']+s['returned'],B=s['eB']+s['m']*s['sent']-s['returned'])
        if 'fee_A' in roles and s['sent']>0:totals['A']-=s['fee']
    elif g=='ultimatum':
        if s['accept']:totals=dict(A=s['pot']-s['offer'],B=max(s['offer'],s['minimum']) if 'minimum_B' in roles else s['offer'])
        else:totals=dict(A=s['outsideA'] if ns['rejected_A']['expression']=='outsideA' else F(0),B=s['outsideB'] if ns['rejected_B']['expression']=='outsideB' else F(0))
    elif g=='prisoners_dilemma':
        amounts={('C','C'):('R','R'),('C','D'):('S','T'),('D','C'):('T','S'),('D','D'):('P','P')}
        aa,bb=amounts[s['aA'],s['aB']];totals=dict(A=s[aa],B=s[bb])
        if 'fine_A' in roles and s['aA']=='D':totals['A']-=s['fine']
        if 'fine_B' in roles and s['aB']=='D':totals['B']-=s['fine']
    elif g=='dictator':
        totals=dict(A=s['endowment']-s['gift'],B=s['gift'])
        if 'match_B' in roles:totals['B']+=(s['m']-1)*s['gift']
    elif g=='auction':
        bids=[s['bid'+p] for p in 'ABC'];winner='ABC'[max(range(3),key=lambda i:(bids[i],-i))]
        totals={p:s['value'+p] if p==winner else F(0) for p in 'ABC'}
        if 'price' in roles:totals[winner]-=sorted(bids,reverse=True)[1]
        else:
            for p in 'ABC':totals[p]-=s['bid'+p]
    else:raise ValueError('Unsupported source game')
    if 'transfer_amount' in roles:
        base=totals['A'];amount=min(s['transfer_cap'],max(base,F(0))) if base>=s['settle_threshold'] else F(0)
        totals['A']-=amount;totals['B']+=amount
    return totals

def fixtures(ir):
    g=ir['game'];roles={n['role'] for n in ir['nodes']};states=[]
    if g=='public_goods':
        for ca,cb in ((0,0),(0,3),(2,0),(2,3)):
            for ea,eb in ((0,0),(7,9),(1,1)):states.append(dict(cA=ca,cB=cb,eA=ea,eB=eb,m_num=3,m_den=2))
    elif g=='trust':
        for sent,returned in ((0,0),(1,0),(2,1),(3,4)):
            for ea,eb in ((0,0),(5,7)):states.append(dict(sent=sent,returned=returned,eA=ea,eB=eb,m=3,fee=2))
    elif g=='ultimatum':
        for accept,offer in itertools.product((False,True),(0,1,2,3)):states.append(dict(accept=accept,offer=offer,pot=17,minimum=2,outsideA=1,outsideB=3))
    elif g=='prisoners_dilemma':
        for aa,bb,fine in itertools.product(('C','D'),('C','D'),(0,2)):states.append(dict(aA=aa,aB=bb,T=7,R=5,P=3,S=1,fine=fine))
    elif g=='dictator':
        for gift,m in itertools.product((0,3),(1,3)):states.append(dict(endowment=19,gift=gift,m=m))
    elif g=='auction':
        for a,b,c in ((0,0,0),(4,4,1),(4,1,4),(1,4,4),(5,2,1),(1,5,2),(2,1,5),(3,3,3)):
            states.append(dict(bidA=a,bidB=b,bidC=c,valueA=19,valueB=17,valueC=13))
    if 'transfer_amount' not in roles:return states
    extended=[]
    for state in states:
        dummy=dict(state,settle_threshold=0,transfer_cap=0);env,_,_=run(ir,dummy);base=env['base_A']
        thresholds={0,1,100}
        if base>=0 and base.denominator==1:thresholds.add(int(base))
        for t,cap in itertools.product(sorted(thresholds),(0,2)):extended.append(dict(state,settle_threshold=t,transfer_cap=cap))
    return extended

def main():
    access=[];source_only_guard(access)
    bank=jl(BANK);rendered={r['example_id']:r for r in jl(OUT/'abstract_renderings108.jsonl')};own=[]
    for e in bank:
        ir=rendered[e['example_id']]['contract'];env,active,totals=run(ir,e['question']['game_state'])
        for c in e['verification']['claims']:
            expected=c['value'] if c['value'] in ('A','B','C') else F(c['value'])
            assert active[c['role']]==c['active'] and env[c['role']]==expected,(e['example_id'],c['role'])
        events={p:sum((F(t['amount']) for t in e['verification']['event_trace'] if t['participant']==p),F(0)) for p in ir['participants']}
        assert totals==events==closed_reference(ir,e['question']['game_state'])
        task=e['task_type']
        if task=='combined':assert totals=={p:F(v) for p,v in e['answer'].items()}
        elif task=='single':assert env[ir['query']['target']]==F(e['answer'])
        else:
            who=ir['query']['target'];expected={c['rule_id'] for c in e['verification']['claims'] if c['subject']==who and active[c['role']]}
            assert expected==set(e['answer'])
        own.append(dict(example_id=e['example_id'],claims_checked=len(ir['nodes']),claim_guard_value_match=True,event_trace_and_closed_form_match=True,original_example_answer_match=True))
    lines('own_example_verification108.jsonl',own)
    representatives={}
    for row in rendered.values():
        if row['task_type']=='combined':representatives.setdefault(row['rendered_sha256'],row)
    cases=[];coverage=[]
    for signature,row in sorted(representatives.items()):
        ir=row['contract'];seen=collections.defaultdict(set);nested=collections.defaultdict(set)
        for i,state in enumerate(fixtures(ir)):
            env,active,totals=run(ir,state);expected=closed_reference(ir,state);assert totals==expected,(ir['game'],state,totals,expected)
            for n in ir['nodes']:
                if n['guard']!='True':seen[n['role']].add(active[n['role']])
                tests=[a.test for a in ast.walk(ast.parse(n['expression'],mode='eval')) if isinstance(a,ast.IfExp)]
                for j,test in enumerate(tests):nested[n['role']+':'+str(j)].add(bool(evaluate(ast.unparse(test),env)))
            cases.append(dict(contract=signature,game=ir['game'],case=i,state=state,expected={p:str(v) for p,v in expected.items()},passed=True))
        assert all(v=={True,False} for v in seen.values()),('Guard not both branches',ir['game'],seen)
        assert all(v=={True,False} for v in nested.values()),('Nested condition not both branches',ir['game'],nested)
        coverage.append(dict(contract=signature,source_example=row['example_id'],game=ir['game'],n_cases=len(fixtures(ir)),
                             guards={k:sorted(v) for k,v in seen.items()},nested_conditions={k:sorted(v) for k,v in nested.items()},all_nonconstant_conditions_both_branches=True))
    lines('synthetic_source_contract_checks.jsonl',cases);save('branch_coverage14.json',coverage)
    save('deterministic_verification_receipt.json',dict(original_examples=108,all_original_answers_claims_events_pass=True,unique_source_T3_contracts=len(representatives),synthetic_cases=len(cases),
                                                       independent_closed_reference=True,all_conditional_branches_checked=True,target_panel_read=False,target_answers_read=False,hidden_template_module_read=False,
                                                       counterfactuals_from_source_rule_families_only=True,blocked_accesses=access,natural_language_review='LLM-assisted source-clause audit still required; numerical checks are not independent human validation',
                                                       model_calls=0,network_calls=0,services_started=0))
    print(json.dumps(dict(original=108,contracts=len(representatives),synthetic_cases=len(cases),model_calls=0)))
if __name__=='__main__':main()
