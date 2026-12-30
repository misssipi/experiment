"""Own-example construction process. Cannot open target panels/references.
The design is fixed from existing rule families, before any target-panel load.
"""
import copy,json,hashlib,random,sys,ast
from pathlib import Path
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.build_formal_candidate import template,state_rows,validate,reference,base_variant,base_state
from scripts.audit_fewshot_feasibility import computations
from scripts.phase1_v04_templates import calculate
from src.fewshot_retrieval import public_question
from src.coverage_example_reasoning import render
OUT=ROOT/'results/coverage_fewshot_v1';SEED=2026122203
GAMES=('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction')
PLAN={'public_goods':[(1,0),(1,1),(4,0),(4,1),(6,0),(7,0)],'trust':[(1,0),(1,1),(5,0),(5,1),(9,0),(9,1)],'ultimatum':[(1,0),(1,1),(4,0),(4,1),(5,0),(5,1)],'prisoners_dilemma':[(1,0),(1,1),(6,0),(7,0),(8,0),(8,1)],'dictator':[(1,0),(1,1),(5,0),(5,1),(9,0),(9,1)],'auction':[(1,0),(1,1),(4,0),(4,1),(8,0),(8,1)]}
def dump(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rows):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')

def guarded_inputs():
    reads=set()
    def hook(event,args):
        if event!='open' or not isinstance(args[0],(str,bytes)):return
        name=str(args[0]).replace('\\','/').lower()
        if any(p in name for p in ('data/private_gold','results/structure_retrieval_v1/','results/structure_retrieval_v11/','results/fewshot_pilot_v21/')):
            raise PermissionError('Own-example builder may not open target/history references or panels')
        if str(ROOT).replace('\\','/').lower() in name:reads.add(str(args[0]))
    sys.addaudithook(hook);return reads

def make_state(game,v,branch):
    s=copy.deepcopy(state_rows(game,v)[0]);b=base_variant(v)
    if game=='public_goods':s.update(eA=41,eB=37,cA=3,cB=4,m_num=3,m_den=2)
    elif game=='trust':s.update(eA=43,eB=31,sent=5,returned=7,m=3)
    elif game=='ultimatum':s.update(pot=37,offer=5,accept=True)
    elif game=='prisoners_dilemma':s.update(T=11,R=8,P=4,S=1,aA='C',aB='C')
    elif game=='dictator':s.update(endowment=31,gift=5)
    else:s.update(bidA=5,bidB=3,bidC=7,valueA=19,valueB=21,valueC=23)
    if b==1:
        if game=='public_goods':s.update(threshold=5 if not branch else 11,bonus=3)
        elif game=='trust':s.update(threshold=6 if not branch else 9,bonus=3)
        elif game=='ultimatum':s.update(fee=3,accept=not bool(branch))
        elif game=='prisoners_dilemma':s.update(bonus=3,aA='C' if not branch else 'D',aB='C')
        elif game=='dictator':s.update(threshold=4 if not branch else 8,bonus=3)
        elif v==1 and branch:s.update(bidA=8)
    if b==2:
        if game=='trust':s.update(fee=3)
        elif game=='ultimatum':s.update(outsideA=3,outsideB=2,minimum=6,accept=False)
        elif game=='prisoners_dilemma':s.update(fine=3)
        elif game=='dictator':s.update(m=3)
    if v in (6,7):s.update(settle_grant=4,tax_num=1,tax_den=3)
    if v==8:
        s.update(match_num=2,match_den=3)
        if game=='prisoners_dilemma':s.update(aA='D',aB='C',S=0 if branch else 1)
        if game=='auction':s.update(bidA=5 if branch else 8,bidB=9 if branch else 3,bidC=7)
    if v==9:s.update(settle_fee=4,transfer_cap=3)
    # Thresholds derive only from this newly instantiated example's own base.
    # This selects demonstrative branches, not target outcomes or model errors.
    if v in (4,5,9):
        base=reference(game,b,base_state(s));minimum=min(base.values())
        if v==4:s.update(settle_threshold=int(minimum//1)+1 if not branch else 0,tax_num=1,tax_den=3)
        elif v==5:s['settle_minimum']=int(minimum//1)+1 if not branch else 0
        else:s['settle_threshold']=int(base['A']//1)+1 if not branch else 0
    validate(game,v,s);return s

def base_components(game,v,state,claims):
    t=template(game,base_variant(v));env={k:Fraction(val) if type(val)is int else val for k,val in state.items()};out={p:[] for p in t['participants']}
    for r in t['rules']:
        active=bool(calculate(r['condition'],env));value=calculate(r['formula'],env) if active else Fraction(0);env[r['role']]=value
        if r['target'] is not None and active:out[r['target']].append(dict(role=r['role'],value=str(value),condition=r['condition']))
    return out

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Already sealed; do not overwrite')
    reads=guarded_inputs()
    # Fix and save the family/state plan before any sample construction.
    dump('example_construction_design.json',dict(seed=SEED,plan=PLAN,planned_examples=36,target_panel_access=False,source='existing public benchmark rule families; no new semantic-family claim',branch_rule='Own-example trigger true/false, peer positive/zero, paired tax order. No target state/answer read.'))
    examples=[];public=[];evidence=[]
    for gi,game in enumerate(GAMES):
        for i,(v,branch) in enumerate(PLAN[game]):
            t=template(game,v);s=make_state(game,v,branch);rng=random.Random(SEED+gi*100+i)
            ids=rng.sample([f'R{n:03}' for n in range(1,400)],len(t['rules']))
            rules=[dict(rule_id=rid,text=r['text']) for rid,r in zip(ids,t['rules'])];rng.shuffle(rules)
            gid=f'covex-{game}-g{i:02}'
            sample=dict(sample_id=gid+'-combined',group_id=gid,rule_template_id=t['template_id'],game_type=game,task_type='combined',participants=t['participants'],game_state=s,natural_language_rules=rules,question='计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。',answer_format={p:'exact number or fraction string' for p in t['participants']},public_constraints=t['background']+' 初始资源与参数非负；比例分母严格大于0。按列明的有符号直接项计账，中间量不重复计入。快照与结算按规则语义，不依赖文本排列。',split='development_examples',dataset_version='coverage-bank-v1',generation_seed=SEED)
            _,claims,answer,events=computations(sample)
            ex=dict(example_id='fs-'+sample['sample_id'],game_type=game,task_type='combined',source_template_id=t['template_id'],source_state_group_id=gid,question=public_question(sample),answer=answer,verification=dict(claims=claims,event_trace=events,status='THREE_WAY_DETERMINISTIC_PASS',semantic_review='LLM_ASSISTED_RENDERER_NOT_INDEPENDENT_HUMAN'),provenance=dict(source='original benchmark generator; independently chosen example state',seed=SEED,source_target_id=None,source_target_answer=None,original_rule_family=True))
            components=base_components(game,v,s,claims);reasoning,steps=render(ex,components);ex['concise_reasoning']=reasoning
            assert {x['rule_id'] for step in steps for x in claims if x['rule_id'] in step['rule_ids']}=={x['rule_id'] for x in claims}
            examples.append(ex);public.append(sample);evidence.append(dict(example_id=ex['example_id'],planned_variant=v,planned_branch=branch,steps=steps,base_components=components,three_way_totals=answer,conditional_roles={c['role']:c['active'] for c in claims if c['condition']!='True'}))
    assert len(examples)==36
    lines('new_t3_examples.jsonl',examples);lines('new_examples_public.jsonl',public);lines('new_example_verification.jsonl',evidence)
    dump('builder_input_receipt.json',dict(target_panel_access=False,target_reference_access=False,model_calls=0,reads=sorted(reads),generation_seed=SEED,examples=36))
    print('36 own examples constructed and three-way verified; no target access')

if __name__=='__main__':main()
