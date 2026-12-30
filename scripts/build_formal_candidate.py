"""OFFLINE candidate construction, never imported by inference runners.

60 compositional templates, not 60 independent strategic games. Explicit
settlement contracts extend six familiar action/outcome mechanisms. Two payoff
implementations (closed formula and event ledger) are checked against a third
restricted-expression annotation implementation. No arbitrary model code runs.
"""
import copy
from collections import Counter
from fractions import Fraction as F
import hashlib
import json
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_games import GAMES
from scripts.phase1_v04_templates import template as old_template, states as old_states, validate as old_validate, reference as old_reference, ledger as old_ledger, annotate, calculate, rule
from scripts.audit_template_diversity import metadata,names

VERSION='payoff-benchmark-v0.5-candidate';SEED=20261215
FOLDER=ROOT/'data/formal_candidate_v05';PRIVATE=ROOT/'data/private_gold'
BASE={3:0,4:1,5:2,6:0,7:0,8:1,9:2}
POLICIES={0:'base',1:'base',2:'base',3:'capped_transfer',4:'tax_redistribution',5:'settlement_floor',6:'levy_then_grant',7:'grant_then_levy',8:'peer_matching',9:'conditional_compensation'}
EXTRA_FIELDS={3:('settle_threshold','transfer_cap'),4:('settle_threshold','tax_num','tax_den'),5:('settle_minimum',),6:('settle_grant','tax_num','tax_den'),7:('settle_grant','tax_num','tax_den'),8:('match_num','match_den'),9:('settle_threshold','settle_fee','transfer_cap')}

def base_variant(v):return v if v<3 else BASE[v]
def template(game,v):
    t=copy.deepcopy(old_template(game,base_variant(v)));t.update(template_id=f'{game}-v{v}',variant=v,base_variant=base_variant(v),policy=POLICIES[v])
    for r in t['rules']:
        if game=='dictator' and r['role']=='initial_A':r['text']='A的初始资源项为endowment；赠送成本另扣。'
    t['background']='仅列明的编号规则计账；B的零初始资源为背景，不构成独立编号项。' if game=='dictator' else '仅列明的编号规则计账。'
    if v<3:return t
    t['mechanism_status']='explicit_custom_settlement_extension; not a canonical game'
    helpers=[r for r in t['rules'] if r['target'] is None];atoms=[r for r in t['rules'] if r['target'] is not None];snapshots=[]
    for who in t['participants']:
        expr='+'.join(f'(({r["formula"]}) if ({r["condition"]}) else 0)' for r in atoms if r['target']==who)
        snapshots.append(rule('base_'+who,f'先只按标有“基础阶段”的条款计算{who}的结算前净收益base_{who}：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。',expr,kind='snapshot'))
    for r in helpers+atoms:r['text']='基础阶段：'+r['text']
    extra=[];ps=t['participants']
    if v==3:
        extra.append(rule('transfer_amount','仅当base_A不少于settle_threshold，转移金额transfer_amount为transfer_cap与max(base_A,0)的较小者；否则为0。本条只算金额。','min(transfer_cap,max(base_A,0)) if base_A>=settle_threshold else 0',kind='intermediate'))
        extra += [rule('settle_debit_A','仅当base_A不少于settle_threshold，从A扣除transfer_amount并转给B。','-transfer_amount','A','base_A>=settle_threshold','transfer'),rule('settle_credit_B','仅当base_A不少于settle_threshold，B收到A转出的transfer_amount。','transfer_amount','B','base_A>=settle_threshold','transfer')]
    elif v==4:
        count='+'.join(f'(1 if base_{p}<settle_threshold else 0)' for p in ps)
        extra.append(rule('recipient_count','接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。',count,kind='intermediate'))
        pool='+'.join(f'max(base_{p},0)*tax_num/tax_den' for p in ps)
        extra.append(rule('levy_pool','只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。',f'({pool}) if recipient_count>0 else 0',kind='intermediate'))
        for p in ps:
            extra += [rule('levy_'+p,f'仅当recipient_count大于0，从{p}扣除max(base_{p},0)*tax_num/tax_den并转入分配池。',f'-max(base_{p},0)*tax_num/tax_den',p,'recipient_count>0','transfer'),rule('rebate_'+p,f'仅当recipient_count大于0且base_{p}严格小于settle_threshold，{p}收到levy_pool/recipient_count；其余人不分配。','levy_pool/recipient_count',p,f'recipient_count>0 and base_{p}<settle_threshold','redistribution')]
    elif v==5:
        for r in atoms:
            p=r['target'];r['condition']=f'({r["condition"]}) and base_{p}>=settle_minimum';r['text']+=f' 但当base_{p}小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。'
        for p in ps:extra.append(rule('floor_'+p,f'仅当base_{p}严格小于settle_minimum，{p}的全部基础净收益由settle_minimum整体替代；原基础收益项不再累加，差额由外部机构补足。','settle_minimum',p,f'base_{p}<settle_minimum','override'))
    elif v in (6,7):
        for p in ps:
            expr=f'max(base_{p}'+('' if v==6 else '+settle_grant')+',0)*tax_num/tax_den'
            order='先按正的base快照征税，再另加免税补助' if v==6 else '先加补助，再按base与补助之和的正值征税'
            extra += [rule('settle_tax_'+p,f'{p}结算顺序：{order}。税额为{expr}，从{p}扣除，支付给外部机构。','-'+expr,p,kind='order_sensitive'),rule('grant_'+p,f'外部机构无条件给{p}补助settle_grant；适用前述明确的计税顺序。','settle_grant',p,kind='additive')]
    elif v==8:
        for p in ps:
            expr='+'.join(f'max(base_{q},0)' for q in ps if q!=p)
            extra.append(rule('peer_bonus_'+p,f'外部机构给{p}追加匹配奖励：其他评测参与者各自正的base快照之和，乘match_num/match_den，再除以其他人数{len(ps)-1}。不扣其他人的钱，不使用结算后的收益。',f'({expr})*match_num/match_den/{len(ps)-1}',p,kind='cross_agent_coupling'))
    elif v==9:
        extra += [rule('penalty_amount','仅当base_A严格小于settle_threshold，实际罚款penalty_amount为settle_fee；否则为0。只计算中间量。','settle_fee if base_A<settle_threshold else 0',kind='intermediate'),rule('penalty_A','仅当base_A严格小于settle_threshold，A向外部机构支付penalty_amount，允许净收益为负。','-penalty_amount','A','base_A<settle_threshold','conditional_activation'),rule('compensate_B','仅当penalty_amount严格大于0，外部机构给B补偿min(penalty_amount,transfer_cap)。来源是外部机构，并非A直接转入B。','min(penalty_amount,transfer_cap)','B','penalty_amount>0','conditional_propagation')]
    t['rules']=helpers+snapshots+atoms+extra
    if v==4:t['condition']='recipient_count>0';t['statement']='接收者集合非空'
    elif v==5:t['condition']='base_{target}<settle_minimum';t['statement']='目标参与者的整体保底结算触发'
    elif v==9:t['condition']='penalty_amount>0';t['statement']='实际罚款严格大于0'
    elif v==3:t['condition']='base_A>=settle_threshold';t['statement']='结算转移条件满足'
    return t

def state_rows(game,v):
    rows=copy.deepcopy(old_states(game,base_variant(v)))
    for i,s in enumerate(rows):
        # Fresh numeric instances, not relabeled old API inputs; actions retained
        # to preserve boundary/case coverage. Domain invariants checked below.
        if game=='public_goods':s['eA']+=3;s['eB']+=3
        elif game=='trust':s['eA']+=3;s['eB']+=3
        elif game=='ultimatum':s['pot']+=3
        elif game=='prisoners_dilemma':
            for k in ('T','R','P','S'):s[k]+=2
        elif game=='dictator':s['endowment']+=3
        elif game=='auction':
            for k in ('valueA','valueB','valueC'):s[k]+=3
        if v>=3:
            parameters=dict(settle_threshold=[0,5,10,5,10,0][i],transfer_cap=3,tax_num=1,tax_den=3,settle_minimum=4,settle_grant=3,match_num=1,match_den=2,settle_fee=2)
            s.update({k:parameters[k] for k in EXTRA_FIELDS[v]})
    return rows

def base_state(s):return {k:v for k,v in s.items() if not k.startswith(('settle_','transfer_cap','tax_','match_'))}
def validate(game,v,s):
    old_validate(game,base_variant(v),base_state(s))
    if v>=3:
        keys=EXTRA_FIELDS[v]
        if any(type(s.get(k))is not int or s[k]<0 for k in keys):raise ValueError('Invalid settlement field')
        if 'tax_num' in keys and not 0<s['tax_num']<s['tax_den']:raise ValueError('Invalid tax ratio')
        if 'match_den' in keys and s['match_den']<=0:raise ValueError('Invalid match denominator')

def reference(game,v,s):
    """Independent closed-form payoff oracle. No Rule IR/expression evaluator."""
    validate(game,v,s);b=old_reference(game,base_variant(v),base_state(s))['payoffs'];p=dict(b)
    if v==3:
        a=min(F(s['transfer_cap']),max(b['A'],0)) if b['A']>=s['settle_threshold'] else F(0);p['A']-=a;p['B']+=a
    elif v==4:
        recipients=[q for q in b if b[q]<s['settle_threshold']]
        if recipients:
            charges={q:max(b[q],0)*F(s['tax_num'],s['tax_den']) for q in b};pool=sum(charges.values(),F(0))
            p={q:b[q]-charges[q]+(pool/len(recipients) if q in recipients else 0) for q in b}
    elif v==5:p={q:max(b[q],F(s['settle_minimum'])) for q in b}
    elif v in (6,7):p={q:x+s['settle_grant']-max(x+(s['settle_grant'] if v==7 else 0),0)*F(s['tax_num'],s['tax_den']) for q,x in b.items()}
    elif v==8:p={q:b[q]+sum((max(x,0) for r,x in b.items() if r!=q),F(0))*F(s['match_num'],s['match_den'])/(len(b)-1) for q in b}
    elif v==9 and b['A']<s['settle_threshold']:
        p['A']-=s['settle_fee']
        if s['settle_fee']>0:p['B']+=min(s['settle_fee'],s['transfer_cap'])
    return p

def ledger(game,v,s):
    """Event implementation: separate loops and transfer/replace operations."""
    validate(game,v,s);accounts,events=old_ledger(game,base_variant(v),base_state(s));before=dict(accounts)
    def post(who,amount,label):
        accounts[who]+=F(amount);events.append(dict(participant=who,amount=str(amount),source=label))
    if v==3 and before['A']>=s['settle_threshold']:
        amount=F(s['transfer_cap'])
        if amount>before['A']:amount=before['A']
        amount=max(F(0),amount);post('A',-amount,'transfer_out');post('B',amount,'transfer_in')
    elif v==4:
        receivers=[];pot=F(0)
        for who,amount in before.items():
            if amount<s['settle_threshold']:receivers.append(who)
        if receivers:
            for who,amount in before.items():
                levy=(amount if amount>0 else F(0))/s['tax_den']*s['tax_num'];pot+=levy;post(who,-levy,'tax')
            for who in receivers:post(who,pot/len(receivers),'redistribution')
    elif v==5:
        for who,amount in before.items():
            if amount<s['settle_minimum']:post(who,F(s['settle_minimum'])-amount,'replace_by_floor')
    elif v in (6,7):
        for who in before:
            if v==7:post(who,s['settle_grant'],'grant_before_tax')
            taxable=accounts[who]
            if taxable>0:post(who,-taxable/s['tax_den']*s['tax_num'],'levy')
            if v==6:post(who,s['settle_grant'],'grant_after_tax')
    elif v==8:
        for receiver in before:
            amounts=[amount for donor,amount in before.items() if donor!=receiver and amount>0]
            post(receiver,sum(amounts,F(0))/s['match_den']*s['match_num']/(len(before)-1),'external_peer_match')
    elif v==9 and not before['A']>=s['settle_threshold']:
        post('A',-s['settle_fee'],'penalty')
        if s['settle_fee']:
            compensation=s['settle_fee'] if s['settle_fee']<s['transfer_cap'] else s['transfer_cap'];post('B',compensation,'external_compensation')
    return accounts,events

def split(game,v,i):
    if v<3:return 'development' if i<2 else 'id_test'
    if v in (3,4):return 'development' if game in ('public_goods','trust') else 'compositional_ood'
    if v==9:return 'counterfactual_rule'
    return 'structural_ood'

def write_lines(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')

def structural_coupling(t):
    """Conservative input ownership propagation, not functional dependence proof."""
    owner={}
    for who in t['participants']:
        for prefix in ('e','c','a','bid','value'):owner[prefix+who]=who
    owner.update(sent='A',returned='B',offer='A',accept='B',gift='A',endowment='A')
    expanded={};coupling=set();guard_edges=[];value_edges=[]
    for r in t['rules']:
        direct=names(r['formula'])|names(r['condition']);inputs=set()
        for n in direct:inputs.update(expanded.get(n,{n}))
        expanded[r['role']]=inputs
        guard_edges += [(n,r['role']) for n in names(r['condition']) if n in expanded and n!=r['role']]
        value_edges += [(n,r['role']) for n in names(r['formula']) if n in expanded and n!=r['role']]
        if r['target']:
            for field in inputs:
                if field in owner and owner[field]!=r['target']:coupling.add((owner[field],r['target']))
    return dict(cross_participant_structural_coupling_edges=sorted(coupling),input_ownership=owner,transitive_input_reads={k:sorted(v) for k,v in expanded.items()},guard_dependency_edges=sorted(guard_edges),value_dependency_edges=sorted(value_edges),coupling_analysis='Conservative syntactic input/ownership propagation through helpers and snapshots; cancellation and infeasible guards may overapproximate functional coupling')
def build():
    rng=random.Random(SEED);public=[];gold=[];annotations=[];group_checks=[];contrasts=[];templates={}
    for game in GAMES:
        for v in range(10):
            t=template(game,v);templates[t['template_id']]=t;ids=rng.sample([f'R{i:03d}' for i in range(1,200)],len(t['rules']));rid={r['role']:k for r,k in zip(t['rules'],ids)}
            if v==7:rid=dict(next(a['role_to_id'] for a in annotations if a['template_id']==f'{game}-v6'))
            natural=[dict(rule_id=rid[r['role']],text=r['text']) for r in t['rules']];rng.shuffle(natural)
            if v==7:
                previous=next(r['natural_language_rules'] for r in public if r['rule_template_id']==f'{game}-v6');order={r['rule_id']:i for i,r in enumerate(previous)};natural.sort(key=lambda r:order[r['rule_id']])
            annotations.append(dict(t,role_to_id=rid));meta=metadata(t)
            for i,s in enumerate(state_rows(game,v)):
                who=t['participants'][i%len(t['participants'])];roles,condition,ann=annotate(t,s,who);ref=reference(game,v,s);pay,trace=ledger(game,v,s)
                if ann!=ref or pay!=ref:raise AssertionError((game,v,i,ann,ref,pay))
                env={k:F(x) if type(x)is int else x for k,x in s.items()};values={}
                for r in t['rules']:
                    active=bool(calculate(r['condition'],env));val=calculate(r['formula'],env) if active else F(0);env[r['role']]=val;values[r['role']]=val
                atoms=[r for r in t['rules'] if r['target'] is not None];component=atoms[(i+v)%len(atoms)];bindfields=[k for k,x in s.items() if type(x)is int];field=bindfields[(i+v)%len(bindfields)]
                gid=f'v05-{game}-v{v}-s{i}';questions=dict(
                    identification=f'目标参与者为{who}。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。',
                    single=f'仅计算编号规则{rid[component["role"]]}本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。',
                    combined='计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。',
                    condition=f'目标参与者为{who}。判断命题“{t["statement"]}”是否为真。',
                    subject=f'编号规则{rid[component["role"]]}指定的记账主体是哪名评测参与者？本题问规则指定主体，不问当前是否触发。',
                    binding=f'只读取输入状态字段{field}的数值，不作收益运算。其他名称相近的字段不能替代。')
                answers=dict(identification=[rid[r] for r in roles],single=str(values[component['role']]),combined={p:str(x) for p,x in pay.items()},condition=condition,subject=component['target'],binding=str(s[field]))
                formats=dict(identification='JSON array of unique rule IDs',single='exact number or fraction string',combined={p:'exact number or fraction string' for p in t['participants']},condition='JSON boolean',subject='single participant ID string',binding='single exact number')
                for task,q in questions.items():
                    sid=gid+'-'+task
                    public.append(dict(sample_id=sid,group_id=gid,contrast_family_id=f'v05-{game}-v{v}',game_type=game,rule_template_id=t['template_id'],task_type=task,dataset_version=VERSION,split=split(game,v,i),generation_seed=SEED,wording_id='canonical',natural_language_rules=natural,participants=list(t['participants']),game_state=s,question=q,answer_format=formats[task],public_constraints=t['background']+' 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。'))
                    gold.append(dict(sample_id=sid,group_id=gid,game_type=game,rule_template_id=t['template_id'],task_type=task,answer=answers[task],gold_payoffs=answers['combined'],trace=trace,source_roles=roles,selected_component=component['role'],binding_field=field,oracle_version='v05-formula-event-annotation-crosscheck'))
                group_checks.append(dict(group_id=gid,formula_equals_event_equals_annotation=True,atom_count=meta['payoff_atom_count'],dependency_depth=meta['dependency_depth']))
    # Controlled minimal state contrasts: only accept one changed field and a
    # gold relation verified offline, including genuine invariance controls.
    goldmap={r['sample_id']:r for r in gold};bygroup={}
    for r in public:bygroup.setdefault(r['group_id'],{})[r['task_type']]=r
    extra_public=[];extra_gold=[]
    for game in GAMES:
        for v in (1,3,4,5,6,7,8,9):
            original=bygroup[f'v05-{game}-v{v}-s{4 if game=="prisoners_dilemma" else 2}'];state=copy.deepcopy(original['combined']['game_state']);field={'public_goods':'cA','trust':'sent','ultimatum':'accept','prisoners_dilemma':'aA','dictator':'gift','auction':'bidA'}[game]
            if type(state[field])is bool:state[field]=not state[field]
            elif type(state[field])is str:state[field]='D' if state[field]=='C' else 'C'
            else:state[field]=state[field]+2
            try:validate(game,v,state)
            except ValueError:continue
            t=templates[f'{game}-v{v}'];pay=reference(game,v,state);event,_=ledger(game,v,state);_,_,ann=annotate(t,state,'A')
            if pay!=event or pay!=ann:raise AssertionError('contrast oracle mismatch')
            target=original['identification']['question'].split('目标参与者为')[1][0];roles,truth,_=annotate(t,state,target);roleids=next(a['role_to_id'] for a in annotations if a['template_id']==t['template_id'])
            newanswers=dict(combined={p:str(x) for p,x in pay.items()},identification=[roleids[x] for x in roles],condition=truth)
            for task in ('combined','identification','condition'):
                r=copy.deepcopy(original[task]);g=copy.deepcopy(goldmap[r['sample_id']]);sid=r['sample_id']+'-contrast';r.update(sample_id=sid,group_id=r['group_id']+'-contrast',game_state=state,split=original[task]['split']);g.update(sample_id=sid,group_id=r['group_id'],answer=newanswers[task],source_roles=roles,gold_payoffs=newanswers['combined'],trace=ledger(game,v,state)[1]);extra_public.append(r);extra_gold.append(g)
                oldanswer=goldmap[original[task]['sample_id']]['answer'];changed=sorted(g['answer'])!=sorted(oldanswer) if task=='identification' else g['answer']!=oldanswer
                contrasts.append(dict(pair_id=sid,left=original[task]['sample_id'],right=sid,kind='state_semantic_change' if changed else 'state_semantic_invariance',changed_field=field,changed_field_count=1,expected_relation='different' if changed else 'equal',gold_relation_verified=True))
    # Query scope controls: same rules/state, change only target participant or
    # queried ledger rule. These are diagnostic contrasts, not altered games.
    for game in GAMES:
        for v in (1,4,5,9):
            originals=bygroup[f'v05-{game}-v{v}-s4'];t=templates[f'{game}-v{v}'];roleids=next(a['role_to_id'] for a in annotations if a['template_id']==t['template_id'])
            for task in ('identification','subject'):
                r=copy.deepcopy(originals[task]);g=copy.deepcopy(goldmap[r['sample_id']]);left=r['sample_id'];r['sample_id']+='-scope-control';g['sample_id']=r['sample_id']
                if task=='identification':
                    oldwho=r['question'].split('目标参与者为')[1][0];newwho=t['participants'][(t['participants'].index(oldwho)+1)%len(t['participants'])];r['question']=r['question'].replace('目标参与者为'+oldwho,'目标参与者为'+newwho);roles,_,_=annotate(t,r['game_state'],newwho);g['answer']=[roleids[x] for x in roles];g['source_roles']=roles
                else:
                    other=next(x for x in t['rules'] if x['target'] is not None and x['target']!=g['answer']);oldrole=g['selected_component'];r['question']=r['question'].replace(roleids[oldrole],roleids[other['role']]);g['answer']=other['target'];g['selected_component']=other['role']
                extra_public.append(r);extra_gold.append(g);changed=sorted(g['answer'])!=sorted(goldmap[left]['answer']) if task=='identification' else g['answer']!=goldmap[left]['answer']
                contrasts.append(dict(pair_id=r['sample_id'],left=left,right=r['sample_id'],kind='query_scope_change',expected_relation='different' if changed else 'equal',gold_relation_verified=True))
    for game in GAMES:
        for i in range(6):
            left=f'v05-{game}-v6-s{i}-combined';right=f'v05-{game}-v7-s{i}-combined'
            if bygroup[f'v05-{game}-v6-s{i}']['combined']['game_state']!=bygroup[f'v05-{game}-v7-s{i}']['combined']['game_state']:raise AssertionError('Order control input mismatch')
            contrasts.append(dict(pair_id=f'order-{game}-{i}',left=left,right=right,kind='rule_order_semantic_change',expected_relation='different' if goldmap[left]['answer']!=goldmap[right]['answer'] else 'equal',gold_relation_verified=True,changed_factor='tax base before vs after grant; rule IDs/order/state held fixed'))
    # Limited lexical paraphrase + reordered rules, and participant renaming;
    # linked ID anchors are intentional paired transfer, never unseen structure.
    for game in GAMES:
        for mode in ('paraphrase','rename'):
            originals=bygroup[f'v05-{game}-v1-s4']
            for task,r0 in originals.items():
                r=copy.deepcopy(r0);g=copy.deepcopy(goldmap[r['sample_id']]);oldid=r['sample_id'];r['sample_id']+=f'-{mode}';r['group_id']+=f'-{mode}';r['split']='paraphrase_test';r['wording_id']=mode
                if mode=='paraphrase':
                    for rr in r['natural_language_rules']:
                        rr['text']=rr['text'].replace('仅当','仅在').replace('外部机构','场外机构').replace('额外奖励','另外支付奖励').replace('始终适用','无条件适用')
                    r['natural_language_rules']=list(reversed(r['natural_language_rules']))
                else:
                    table=str.maketrans(dict(zip(r['participants'],['X','Y','Z'])))
                    for rr in r['natural_language_rules']:rr['text']=rr['text'].translate(table)
                    r['participants']=[x.translate(table) for x in r['participants']];r['game_state']={k.translate(table):x for k,x in r['game_state'].items()};r['question']=r['question'].translate(table);r['public_constraints']=r['public_constraints'].translate(table)
                    if task=='combined':g['answer']={k.translate(table):x for k,x in g['answer'].items()};r['answer_format']={k.translate(table):x for k,x in r['answer_format'].items()}
                    elif task=='subject':g['answer']=g['answer'].translate(table)
                    g['gold_payoffs']={k.translate(table):x for k,x in g['gold_payoffs'].items()}
                    g['trace']=[dict(e,participant=e['participant'].translate(table)) if 'participant' in e else e for e in g['trace']]
                    g['canonical_participant_map']=dict(zip(r0['participants'],r['participants']))
                g.update(sample_id=r['sample_id'],group_id=r['group_id']);extra_public.append(r);extra_gold.append(g)
                contrasts.append(dict(pair_id=r['sample_id'],left=oldid,right=r['sample_id'],kind='rename_equivariance' if mode=='rename' else 'text_invariance',expected_relation='equivariant' if mode=='rename' else 'equal',gold_relation_verified=True,participant_map=dict(zip(r0['participants'],r['participants'])) if mode=='rename' else {}))
    public+=extra_public;gold+=extra_gold
    # A minimal contrast can coincide with an existing canonical question. Reuse
    # that question's ID instead of counting it twice. Splits must already agree.
    goldlookup={r['sample_id']:r for r in gold};seen={};redirect={};kept=[]
    for r in public:
        key=json.dumps({k:r[k] for k in ('natural_language_rules','participants','game_state','question','answer_format')},sort_keys=True,ensure_ascii=False)
        if key in seen:
            first=seen[key]
            if r['split']!=first['split']:raise AssertionError('Contrast duplicate crosses development/test split')
            redirect[r['sample_id']]=first['sample_id']
            if goldlookup[r['sample_id']]['answer']!=goldlookup[first['sample_id']]['answer']:raise AssertionError('Duplicate answer conflict')
        else:seen[key]=r;kept.append(r)
    public=kept;gold=[goldlookup[r['sample_id']] for r in public]
    for p in contrasts:p['left']=redirect.get(p['left'],p['left']);p['right']=redirect.get(p['right'],p['right'])
    write_lines(FOLDER/'samples.jsonl',public);write_lines(PRIVATE/'formal_candidate_v05.jsonl',gold)
    write_lines(PRIVATE/'formal_v05_contrast_gold.jsonl',contrasts)
    write_lines(FOLDER/'contrast_pairs.jsonl',[dict(pair_id=p['pair_id'],left=p['left'],right=p['right'],perturbation_type='state_change' if p['kind'].startswith('state_') else p['kind']) for p in contrasts])
    PRIVATE.mkdir(exist_ok=True);(PRIVATE/'formal_v05_templates.json').write_text(json.dumps(annotations,ensure_ascii=False,indent=2),encoding='utf-8')
    manifest=dict(version=VERSION,frozen=False,seed=SEED,records=len(public),canonical_records=2160,canonical_groups=len(group_checks),total_groups=len({r['group_id'] for r in public}),templates=len(annotations),game_families=len(GAMES),by_task=dict(Counter(r['task_type'] for r in public)),by_split=dict(Counter(r['split'] for r in public)),contrast_pairs=len(contrasts),canonical_payoff_crosschecks=len(group_checks),contrast_payoff_crosschecks=sum(p['kind'].startswith('state_') for p in contrasts)//3,deduplicated_questions=len(redirect),dataset_sha256=hashlib.sha256((FOLDER/'samples.jsonl').read_bytes()).hexdigest(),split_warning='ID deliberately shares old seen templates but uses new numeric inputs; paraphrase pairs deliberately cross ID/paraphrase. Compositional OOD holds out game x settlement combinations. Structural OOD holds out settlement structures; multiple factors change. No universal semantic independence claim.')
    (FOLDER/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8');(FOLDER/'group_crosschecks.json').write_text(json.dumps(group_checks,ensure_ascii=False,indent=2),encoding='utf-8')
    signatures=[]
    for t in annotations:
        m=metadata(t);m.update(mechanism=[t['game'],t['policy']],aggregation='sum effective atoms; override suppresses base atoms',execution_order='grant before positive levy' if t['variant']==7 else 'positive levy before grant' if t['variant']==6 else 'snapshot then settlement' if t['variant']>=3 else 'base dependency order',variant_class='base development lineage' if t['variant']<3 else 'D/E' if t['variant'] in (4,5,8,9) else 'C/D',propagation='fixed base snapshot, no feedback' if t['variant']>=3 else 'base',coupling_caveat='base-game coupling signature does not describe extension; use full snapshot dependency edges')
        m.update(structural_coupling(t))
        signatures.append(m)
    (PRIVATE/'formal_v05_structural_signatures.json').write_text(json.dumps(signatures,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(manifest,ensure_ascii=False,indent=2));return manifest

if __name__=='__main__':build()
