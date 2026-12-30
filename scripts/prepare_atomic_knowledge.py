"""Two distinct processes: source-only build/freeze, then public-panel prepare.
Never loads target Gold. No inference or service implementation.
"""
import ast, copy, hashlib, itertools, json, random, statistics, sys
from collections import Counter
from datetime import datetime, timezone
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/atomic_rule_knowledge_v1'
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
EXTRA=ROOT/'results/coverage_fewshot_v1/new_t3_examples.jsonl'
GAMES=('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction')
SEED=20261216
def jl(p):return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def dump(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rs):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in rs),encoding='utf8')
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def unit(i,name,app,inputs,steps,relations,pitfalls):
    return dict(unit_id=i,operation=name,applicability=app,inputs=inputs,steps=steps,relations=relations,pitfalls=pitfalls)

def definitions():
    return [
      unit('gate','条件触发与有符号归属','目标直接记账条款有明确条件和主体。','条件所需状态、指定主体、带符号金额表达式。',['先绑定该条款变量；按原AND/OR与比较符判条件。','成立才计算金额并记入指定主体；不成立贡献为0。'],'entry(p)=I(condition)*signed_amount；中间量不记入主体。','条件未成立与成立但金额0不同；勿用另一主体或源分支替代。'),
      unit('signed','直接项有符号合计','题面以直接项定义收益；整体覆盖时先按覆盖单元处理。','生效直接项、主体、符号、中间量标志。',['按主体分账；初始资源正计，成本与支付负计。','仅合计最终生效的直接项；池、价格、快照不另加一次。'],'subtotal_p=Σ active_direct_entry_p','不要把中间总额和其分配项重复入账；外部机构不自动增加到参与者账中。'),
      unit('exclusive','互斥分支选择','明确互斥的行动组合、接受/拒绝或局部最低额替代。','目标行动/接受状态、全部分支条件及金额。',['逐条核对完整条件，选择同一作用域内成立的分支。','替代分支代替该局部项；独立费用和奖金另按其条件处理。'],'entry=Σ I(branch_j)*amount_j；互斥组至多一个分支。','接受且offer低于minimum时B用minimum替代offer；不据此修改A或整份收益。'),
      unit('snapshot','固定基础收益快照','明确基础阶段和后续结算；base不反馈更新。','基础直接项、主体、基础条件与中间量。',['仅按基础阶段原始分支求和，先不应用结算与整体保底。','冻结各主体base；后续税、转移和补偿均读取题面指定版本。'],'base_p=Σ original_active_base_entry_p；freeze(base)','base不再作为额外收入项；整体覆盖前仍须计算原基础快照，不形成循环。'),
      unit('transfer','有上限的参与者直接转移','明确base_A>=settle_threshold且从A转给B。','base_A、settle_threshold、transfer_cap。',['先按固定快照检查阈值。','成立时取cap与非负base_A的较小值；同额扣A加B。'],'a=I(base_A>=settle_threshold)*min(transfer_cap,max(base_A,0)); ΔA=-a, ΔB=+a','金额辅助项不另记账；不把外部补偿当作直接转移。'),
      unit('redistribution','税收池及再分配依赖组','以结算前base严格低于阈值者为接收者；空集合不征税。','各base、settle_threshold、tax_num、tax_den。',['用固定快照一次确定接收集合R与人数n。','n=0时所有税与返还为0；n>0时按每人正base征税汇池。','向R均分税池；各主体只计其扣税与返还。'],'R={p:base_p<threshold}; n=|R|; n>0: tax_p=max(base_p,0)*tax_num/tax_den, pool=Σtax_p, Δp=-tax_p+I(p∈R)*pool/n','不能按税后收益重选R；避免除0；池本身不扣第二次；纳税人与接收者可重合。'),
      unit('replacement','整体基础收益保底替换','题面明确全部基础净收益由settle_minimum整体替代。','原始固定base_p、settle_minimum、基础项作用域。',['先算原始base_p以判严格小于。','触发则将该主体基础合计整体设为minimum，原基础项不再累加；未触发保留原基础项。'],'replaced_base_p = settle_minimum if base_p<settle_minimum else base_p','这是整体替换，不是base+minimum；若用差额账本仅加minimum-base一次，不能再加完整minimum。'),
      unit('tax_grant','先税后免税补助','税基明确为固定base正值，补助不入税基。','base_p、tax_num、tax_den、settle_grant。',['固定税基max(base_p,0)，算税额。','对主体记负税额，再单独记正补助。'],'tax_p=max(base_p,0)*tax_num/tax_den; Δp=-tax_p+settle_grant','勿将补助并入税基；勿再次加base；这是局部调整，仍需模型合并基础项。'),
      unit('grant_tax','先补助后征税','税基明确为base与补助之和的正值。','base_p、settle_grant、tax_num、tax_den。',['先形成仅用于计税的base_p+grant。','按其正值计算税；分别记一次补助与一次负税。'],'tax_p=max(base_p+settle_grant,0)*tax_num/tax_den; Δp=settle_grant-tax_p','勿误用免税补助；中间税基不额外入账；base仍固定。'),
      unit('peer','外部跨主体快照匹配','外部机构按其他参与者正base平均值提供奖励。','固定base向量、参与者集合P、match_num、match_den。',['对接收者排除自身。','先分别截取其他人正base，再求和乘比例并除其他人数。','奖励只记接收者；不扣其他人，不用结算后收益。'],'Δp=(Σ_{q≠p} max(base_q,0))*match_num/match_den/(|P|-1)','先分别取正值，不是对合计取正；不循环传播新奖励；至少两个参与者。'),
      unit('penalty','条件罚款与外部补偿依赖组','base_A严格低于阈值时罚款；实际罚款正值才触发外部补偿。','base_A、settle_threshold、settle_fee、transfer_cap。',['按base_A判罚款，生成实际penalty_amount。','从A扣实际罚款；仅在penalty_amount>0时由外部机构给B较小补偿。'],'a=settle_fee if base_A<threshold else 0; ΔA=-a; ΔB=min(a,transfer_cap) if a>0 else 0','B收到的不是A直接转账；不从A再扣补偿；允许A净收益为负；阈值成立但fee为0时补偿不触发。'),
      unit('rank','排序决胜与并列优先','题面明确最高报价获胜，同价按A、B、C优先。','全部报价及题面并列优先序。',['保留报价与主体绑定；先找最高报价集合。','集合多于一个时按题面优先序选一个winner；winner本身只是中间量。'],'winner=first_in_priority(argmax_p bid_p)','不按估值决胜；不靠规则排列决胜；并列不改成多人获胜。'),
      unit('first','第一价格支付','明确仅赢家支付自己的报价。','winner、各bid与value。',['只给赢家计其估值正项。','只从赢家扣自己的bid；输家不支付。'],'local_value_p=I(p=winner)*value_p; local_payment_p=-I(p=winner)*bid_p','估值不等于支付；不可套第二价格或全支付；后续结算另计。'),
      unit('second','第二价格支付','三人第二价格拍卖，只有赢家支付排序第二高报价。','winner、三人报价与估值。',['将全部报价按数值排序，保留重复报价。','第二高价作price；赢家计估值与负price，输家无支付。'],'price=Σbid-max(bid)-min(bid); payment_p=-I(p=winner)*price','并列最高时第二高可等于最高；不是第二个不同值；price是辅助量，不单独记收入。'),
      unit('allpay','全支付拍卖','题面明确所有参与者无论输赢都支付自己报价。','winner、所有bid与value。',['仅赢家计估值。','每个参与者均扣自己的bid，输家也支付。'],'value_entry_p=I(p=winner)*value_p; payment_p=-bid_p','不能用仅赢家付款的第一价格知识替代；估值项与支付条件不同。'),
      unit('zero_share','比例分配的零分母分支','公共池按个人贡献占总贡献分配，总贡献为0则分配0。','各贡献、池与题面分配式。',['先计算总贡献s。','s>0时按pool*c_p/s；s=0时直接取0，不执行除法。'],'share_p=pool*c_p/s if s>0 else 0','分配规则不等同均分；池只为中间量；不要因share为0免除贡献成本。')]

def unit_ids(t):
    v=t['variant'];g=t['template_id'].rsplit('-v',1)[0]
    special={3:'transfer',4:'redistribution',5:'replacement',6:'tax_grant',7:'grant_tax',8:'peer',9:'penalty'}
    if v>=3:return [special[v],'snapshot','signed']
    if g=='auction':return [{0:'second',1:'first',2:'allpay'}[v],'rank','signed']
    if g in ('prisoners_dilemma','ultimatum'):return ['exclusive','gate','signed']
    if g=='public_goods' and v==2:return ['zero_share','gate','signed']
    return ['gate','signed']

def relevant(uid,r,t):
    role=r['role'];v=t['variant']
    if uid=='snapshot':return r['kind']=='snapshot'
    if uid=='transfer':return role.startswith(('transfer_amount','settle_debit','settle_credit'))
    if uid=='redistribution':return role.startswith(('recipient_count','levy_pool','levy_','rebate_'))
    if uid=='replacement':return role.startswith('floor_') or r['target'] is not None
    if uid in ('tax_grant','grant_tax'):return role.startswith(('settle_tax_','grant_'))
    if uid=='peer':return role.startswith('peer_bonus_')
    if uid=='penalty':return role.startswith(('penalty_','compensate_'))
    if uid=='rank':return role=='winner'
    if uid in ('first','second','allpay'):return role=='price' or role.startswith(('value_','payment_'))
    if uid=='exclusive':return role.startswith(('base_','accepted_','rejected_','minimum_'))
    if uid=='zero_share':return role.startswith('share_') or role=='pool'
    if uid=='gate':return r['condition']!='True'
    return r['target'] is not None

def protected_snapshot():
    paths=[]
    for folder in ('results','data'):
        paths += [p for p in (ROOT/folder).rglob('*') if p.is_file() and OUT not in p.parents and '__pycache__' not in p.parts]
    return {p.relative_to(ROOT).as_posix():sha(p) for p in paths}

def guard(stage):
    reads=set()
    def hook(event,args):
        if event.startswith(('socket.','subprocess.','os.system')):raise PermissionError('Offline preparation forbids network/process launch')
        if event!='open' or not isinstance(args[0],(str,bytes)):return
        p=str(args[0]).replace('\\','/');low=p.lower()
        mode=args[1] if len(args)>1 else 'r'
        if isinstance(mode,str) and any(c in mode for c in 'wax+'):return
        if '/data/private_gold/' in low or '/offline_reference/' in low or low.endswith('/gold.jsonl'):
            raise PermissionError('No evaluation reference reads')
        if stage=='build' and '/results/' in low and not any(x in low for x in ('/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl','/coverage_fewshot_v1/new_t3_examples.jsonl','/atomic_rule_knowledge_v1/')):
            raise PermissionError('Source builder cannot read target/history panels')
        reads.add(p)
    sys.addaudithook(hook);return reads

def build():
    if (OUT/'knowledge_freeze_manifest.json').exists():raise SystemExit('Knowledge sealed; refusing overwrite')
    OUT.mkdir(parents=True,exist_ok=True)
    # Byte-only historical integrity snapshot before the source-only read guard.
    dump('historical_hashes_before.json',protected_snapshot())
    reads=guard('build')
    from scripts.build_formal_candidate import template,state_rows,reference,ledger
    from scripts.phase1_v04_templates import calculate,annotate
    from src.fewshot_retrieval import public_question
    examples=jl(BANK)+jl(EXTRA);assert len(examples)==144
    units=definitions();contracts=[];proof=[];verification=[]
    allowed_constraints=sorted({e['question']['public_constraints'] for e in examples})
    task='计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。'
    for game in GAMES:
      for v in range(10):
        t=template(game,v);ids=unit_ids(t)
        contracts.append(dict(public_rule_texts=[r['text'] for r in t['rules']],participants=t['participants'],allowed_constraints=allowed_constraints,allowed_tasks=[task],unit_ids=ids,unit_evidence={i:[r['text'] for r in t['rules'] if relevant(i,r,t)] for i in ids}))
        # All 16 units get source mappings, even if capped retrieval prioritizes a settlement unit.
        for u in units:
            roles=[r for r in t['rules'] if relevant(u['unit_id'],r,t)]
            if u['unit_id'] not in ids:continue
            proof.append(dict(unit_id=u['unit_id'],source_template=t['template_id'],rules=roles,source_example_ids=[e['example_id'] for e in examples if e['source_template_id']==t['template_id']]))
        for si,state in enumerate(state_rows(game,v)):
            env={k:F(x) if type(x)is int else x for k,x in state.items()};totals={p:F(0) for p in t['participants']};local=[]
            for r in t['rules']:
                active=bool(calculate(r['condition'],env));val=calculate(r['formula'],env) if active else F(0);env[r['role']]=val
                if r['target']:totals[r['target']]+=val
                local.append(dict(role=r['role'],active=active,value=str(val)))
            ref=reference(game,v,state);led,_=ledger(game,v,state);_,_,ann=annotate(t,state,'A');assert totals==ref==led==ann
            verification.append(dict(source_template=t['template_id'],own_state_index=si,unit_ids=ids,three_way_equal=True,local_trace=local))
    # Project each existing source claim to its executable rule definition; source answers only.
    sourcechecks=[]
    for e in examples:
        game,v=e['source_template_id'].rsplit('-v',1);t=template(game,int(v));env={k:F(x) if type(x)is int else x for k,x in e['question']['game_state'].items()}
        claims={c['role']:c for c in e['verification']['claims']};actual={p:F(0) for p in t['participants']}
        for r in t['rules']:
            active=bool(calculate(r['condition'],env));val=calculate(r['formula'],env) if active else F(0);env[r['role']]=val
            assert claims[r['role']]['active']==active and str(claims[r['role']]['value'])==str(val)
            if r['target']:actual[r['target']]+=val
        assert actual==reference(game,int(v),e['question']['game_state'])
        if e['task_type']=='combined':assert {p:str(x) for p,x in actual.items()}==e['answer']
        sourcechecks.append(dict(example_id=e['example_id'],claims_checked=len(claims),pass_check=True))
    for u in units:u['sources']=[dict(template=p['source_template'],roles=[r['role'] for r in p['rules']],example_ids=p['source_example_ids']) for p in proof if p['unit_id']==u['unit_id']]
    lines('knowledge_bank16.jsonl',units);lines('public_contracts60.jsonl',contracts);lines('source_rule_evidence.jsonl',proof);lines('own_source_verification360.jsonl',verification);lines('existing_source_checks144.jsonl',sourcechecks)
    md('knowledge_definitions_and_sources.md','# 局部规则推理知识库\n\n16单元；符号操作由原规则IR追溯，中文步骤为LLM辅助编写，非独立人工语义验收。完整依赖组保留；不是新增规则族。\n\n'+'\n\n'.join('## '+u['operation']+'\n\n'+json.dumps(u,ensure_ascii=False,indent=2) for u in units))
    dump('source_builder_receipt.json',dict(reads=sorted(reads),target_panel_reads=0,target_gold_reads=0,model_calls=0,network_calls=0,services_started=0,source_examples=144,own_states=360,scope='Source-only three-way checks validate source mechanisms, not natural-language equivalence proof.'))
    files=['knowledge_bank16.jsonl','public_contracts60.jsonl','source_rule_evidence.jsonl','knowledge_definitions_and_sources.md','own_source_verification360.jsonl','existing_source_checks144.jsonl','source_builder_receipt.json']
    dump('knowledge_freeze_manifest.json',dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),phase='BEFORE_TARGET_PANEL_ACCESS',max_units=3,selection='settlement operation, snapshot, signed; base operation then gating/accounting; fixed source-only priority',files={n:sha(OUT/n) for n in files},source_hashes={str(p.relative_to(ROOT)):sha(p) for p in (BANK,EXTRA,ROOT/'scripts/build_formal_candidate.py',ROOT/'scripts/phase1_v04_templates.py',ROOT/'src/atomic_rule_knowledge.py',Path(__file__))}))
    print('Frozen source-only knowledge: 16 units, 60 public contracts, 360 own states, 144 source checks')

def prepare():
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Pilot sealed; refusing overwrite')
    reads=guard('prepare')
    from src.atomic_rule_knowledge import retrieve,render_units
    from src.fewshot_retrieval import public_question,present
    from src.structure_retrieval_v11 import StructureRetriever
    from src.envelope_prompt import messages,schema
    from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
    freeze=read(OUT/'knowledge_freeze_manifest.json')
    assert all(sha(OUT/n)==h for n,h in freeze['files'].items())
    bank=jl(OUT/'knowledge_bank16.jsonl');contracts=jl(OUT/'public_contracts60.jsonl')
    rows=jl(ROOT/'results/structure_retrieval_v1/development_public.jsonl')
    prior=jl(ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl');excluded={s['sample_id'] for s in prior}
    panel=[s for s in rows if s['task_type']=='combined' and s['sample_id'] not in excluded]
    assert len(panel)==24 and Counter(s['game_type'] for s in panel)==Counter({g:4 for g in GAMES})
    lines('pilot_public24.jsonl',panel)
    old=jl(BANK);retriever=StructureRetriever([{k:e[k] for k in ('example_id','task_type','question')} for e in old]);byid={e['example_id']:e for e in old}
    basejob=jl(ROOT/'results/structure_retrieval_v1/jobs_frozen_disabled.jsonl')[0]
    choices=[];jobs=[]
    for s in panel:
        q=public_question(s);hit=retrieve(q,bank,contracts);fs=retriever.retrieve(q,'combined','F2');ids=[r['example_id'] for r in fs]
        choices.append(dict(sample_id=s['sample_id'],knowledge=hit,f2=fs))
        for method in ('B0','B1','M'):
            ms=messages(s,'direct')
            if method=='B1':ms=[ms[0],dict(role='user',content='以下为两个已解示例：\n'+'\n'.join(present(byid[i],True) for i in ids)),ms[1]]
            if method=='M' and hit['selected']:ms=[ms[0],dict(role='user',content=render_units(hit['selected'],bank)),ms[1]]
            payload=copy.deepcopy(basejob['payload']);payload.update(messages=ms,format=schema(s));assert payload['options']['seed']==SEED
            jobs.append(dict(job_id=s['sample_id']+'__'+method,sample_id=s['sample_id'],game_type=s['game_type'],task_type='combined',method=method,example_ids=ids if method=='B1' else [],knowledge_ids=hit['selected'] if method=='M' else [],payload=payload,payload_sha256=digest(payload)))
    # Each game's four blocks use cyclic three orders plus one balanced extra.
    # Six extras cover all permutations; every position 8 per method, pair precedence 12/12.
    permutations=list(itertools.permutations(('B0','B1','M')));blocks=[];rng=random.Random(SEED)
    for gi,g in enumerate(GAMES):
        qs=sorted([s for s in panel if s['game_type']==g],key=lambda s:s['sample_id']);rng.shuffle(qs)
        orders=[('B0','B1','M'),('B1','M','B0'),('M','B0','B1'),permutations[gi]]
        blocks.extend(zip(qs,orders))
    rng.shuffle(blocks);lookup={(j['sample_id'],j['method']):j for j in jobs};jobs=[dict(lookup[s['sample_id'],m],sequence=i*3+k+1) for i,(s,order) in enumerate(blocks) for k,m in enumerate(order)]
    # Cyclic triplets alone bias precedence; use four permutations per game via complement pairs.
    # Replace above order assignment with first 4 of rotating complement-paired permutations.
    pairs=[(p,tuple(reversed(p))) for p in permutations if p<tuple(reversed(p))]
    blocks=[]
    for gi,g in enumerate(GAMES):
        qs=sorted([s for s in panel if s['game_type']==g],key=lambda s:s['sample_id'])
        orders=list(pairs[gi%3])+list(pairs[(gi+1)%3]);blocks.extend(zip(qs,orders))
    rng.shuffle(blocks);jobs=[dict(lookup[s['sample_id'],m],sequence=i*3+k+1) for i,(s,order) in enumerate(blocks) for k,m in enumerate(order)]
    position={m:[sum(order[k]==m for _,order in blocks) for k in range(3)] for m in ('B0','B1','M')}
    precedence={a+'<'+b:sum(order.index(a)<order.index(b) for _,order in blocks) for a,b in itertools.combinations(('B0','B1','M'),2)}
    assert all(v==[8,8,8] for v in position.values()) and all(v==12 for v in precedence.values())
    lines('retrieval_choices24.jsonl',choices);lines('pilot_jobs_frozen_disabled.jsonl',jobs)
    dump('execution_order_balance.json',dict(seed=SEED,position=position,pair_precedence=precedence,within_game_pair_precedence='2/2 for each pair; positions necessarily imperfect with four blocks',blocks=[dict(sample_id=s['sample_id'],game_type=s['game_type'],order=order) for s,order in blocks]))
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    historical={j['job_id']:j for j in jl(ROOT/'results/fewshot_pilot_v21/jobs_frozen.jsonl')};cal=read(ROOT/'results/structure_retrieval_v1/offline_vocabulary_tokenizer_calibration.json');checks=[]
    for c in cal['checks']:
        txt=present(byid[c['id']],True) if c['id'] in byid else rendered(historical[c['id']]['payload']);n=len(tok.encode(txt));checks.append(dict(id=c['id'],expected=c['expected'],actual=n,match=n==c['expected']))
    assert len(checks)==216 and all(c['match'] for c in checks)
    dump('tokenizer_calibration216.json',dict(checks=checks,metadata_only=True,tensor_reads=0))
    lengths=[dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=len(tok.encode(rendered(j['payload'])))) for j in jobs]
    assert all(x['input_tokens']+8192+256<=16384 for x in lengths);lines('input_token_measurements72.jsonl',lengths)
    stats={m:dict(total=sum(x['input_tokens'] for x in lengths if x['method']==m),min=min(x['input_tokens'] for x in lengths if x['method']==m),max=max(x['input_tokens'] for x in lengths if x['method']==m),median=statistics.median(x['input_tokens'] for x in lengths if x['method']==m)) for m in ('B0','B1','M')};dump('token_summary.json',stats)
    md('six_game_actual_prompts.md','# 六博弈实际完整提示\n\n每博弈按sample_id选第一题，非按检索量/预期效果选。三组完整payload均列出。\n\n'+'\n\n'.join('## '+g+'\n\n'+'\n\n'.join('### '+m+'\n\n```json\n'+json.dumps(lookup[s['sample_id'],m]['payload'],ensure_ascii=False,indent=2)+'\n```' for m in ('B0','B1','M')) for g in GAMES for s in [min((s for s in panel if s['game_type']==g),key=lambda s:s['sample_id'])]))
    # Historical call audit parses envelopes/job records only, never response or score contents.
    sources=[];exposure=[]
    for p in (ROOT/'results').rglob('*.jsonl'):
        if OUT in p.parents or not any(x in p.name for x in ('jobs_frozen','pilot_jobs','public_targets','pilot_public')):continue
        if any(x in p.as_posix() for x in ('offline_reference','private_gold')):continue
        try:rr=jl(p)
        except (ValueError,UnicodeError):continue
        relevant_rows=[r for r in rr if r.get('sample_id') in {s['sample_id'] for s in panel}]
        if relevant_rows:sources.append(dict(path=p.relative_to(ROOT).as_posix(),sha256=sha(p),matching_ids=sorted({r['sample_id'] for r in relevant_rows}),kind='manifest presence, not proof of completed call'))
    for s in panel:
        rawpaths=[p.relative_to(ROOT).as_posix() for p in (ROOT/'results').rglob('*'+s['sample_id']+'*.json') if OUT not in p.parents and 'raw' in p.parts]
        q=public_question(s);texts={r['text'] for r in q['natural_language_rules']}
        nearest=max(len(texts & {r['text'] for r in e['question']['natural_language_rules']})/len(texts | {r['text'] for r in e['question']['natural_language_rules']}) for e in old+jl(EXTRA))
        exposure.append(dict(sample_id=s['sample_id'],template=s['rule_template_id'],template_used_by_prior24=s['rule_template_id'] in {p['rule_template_id'] for p in prior},raw_filename_evidence=rawpaths,historical_raw_contents_read=False,example_rule_text_max_jaccard=nearest,example_exact_state_and_rules=[e['example_id'] for e in old+jl(EXTRA) if e['question']['game_state']==q['game_state'] and Counter(r['text'] for r in e['question']['natural_language_rules'])==Counter(r['text'] for r in q['natural_language_rules'])]))
    dump('panel_isolation_and_exposure_audit.json',dict(panel=exposure,history_manifests=sources,previous24_id_overlap=0,all_target_gold_reads=0,prior_full_public96_exposure=True,historical_2419_gold_exposure=True,independent_final_test=False,limitation='Raw filename audit is lower-bound call evidence; no claim about unregistered/renamed runs. Shared rule families and prior offline public review remain.'))
    config=read(ROOT/'results/structure_retrieval_v11/experiment_config.json');config.update(version='atomic-rule-knowledge-v1',enabled=False,readiness=False,execution_authorized=False,offline_ready=True,calls=72,groups=['B0','B1','M'],fixed_examples=2,max_knowledge_units=3,approval='WAIT_USER_CONFIRMATION',seed=SEED,blockers=['explicit execution confirmation pending'],fresh_responses_required=True,repeat=1)
    dump('experiment_config.json',config)
    dump('evaluation_plan_frozen.json',dict(primary='24 paired T3 question clusters; M accuracy and paired repairs/regressions vs both B0 and B1',games='4 per game; descriptive only',engineering_gate='M correct >= max(B0 correct,B1 correct)+2, with protocol/cost/error guardrails; not statistical significance',protocol='inherit score_one, invalid protocol counts incorrect; no retry/repair/replay',mechanism_review='After all72 received, worker exited and service closed: symmetric full-text review of all72 including correct controls. Quote target, retrieved knowledge/example and response spans; multi-label, severity, Unknown retained. LLM-assisted is not independent human.',labels=['rule_semantics','condition_state_binding','inapplicable_rule_or_branch_transfer','composition','signed_accounting','knowledge_matched_but_execution_omission','knowledge_representation_missing','Unknown'],knowledge_combination='Separate applicability match, represented prerequisites, actual model use, and failure to combine; no attribution from answer equality alone',copy_metrics='Unexposed source numeric/final-answer/random-ID copying in M is NA_NOT_EXPOSED_NOT_ZERO; semantic operation migration remains reviewable',cost='actual input/output/cache/total duration and wall time, protocol validity, truncation; independent Thinking tokens NA if unavailable',statistics='24 question paired cluster bootstrap 95% interval, 10000 resamples seed20261216; report discordants and exact McNemar diagnostic without efficacy claim; shared templates limit interpretation',guardrails='Any new protocol/truncation failure or inapplicable rule-transfer increase blocks automatic expansion. Report M/B0 and M/B1 input/output/time ratios; >2x cost requires explicit review; uncertain mechanism labels preclude improvement claims.',stop='No automatic expansion; positive screening only proposes general guidance/length-matched controls; negative or unknown signal pauses route.'))
    dump('preparation_access_receipt.json',dict(reads=sorted(reads),target_gold_reads=0,model_calls=0,services_started=0,network_calls=0,knowledge_frozen_before_panel_read=True))
    print(json.dumps(dict(panel=24,jobs=72,retrieval_counts=dict(Counter(len(c['knowledge']['selected']) for c in choices)),token_summary=stats),ensure_ascii=False))

if __name__=='__main__':
    {'build':build,'prepare':prepare}[sys.argv[1]]()
