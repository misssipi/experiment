"""Prepare and seal a development-only prompt experiment; no model generations.

Existing generators are imported only in this OFFLINE process. Final-test files
and private_gold are not opened. Public payloads are sealed before scoring jobs.
"""
import copy
import hashlib
import itertools
import json
from pathlib import Path
import random
import statistics
import sys
import time
from fractions import Fraction

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.envelope_prompt import messages,schema
from src.answer_protocol import score_one,canonical
from scripts.build_formal_candidate import template,state_rows,validate,reference,ledger
from scripts.phase1_v04_templates import annotate,calculate
from scripts.enhancement_phase1_runtime import request

OUT=ROOT/'results/enhancement_phase1_v1'
OLD=ROOT/'results/lightweight_thinking_v1'
SEED=20261216
PANEL_SEED=20261221
GAMES=('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction')
TASKS=('identification','single','combined','condition','subject','binding')
METHODS=('B0','B1','B2','M2')
M2='''补充核查：
A. 规则语义：区分无条件与条件触发；只依据题面列明规则，不引入经典博弈默认条款；区分直接收益项与只算中间变量的规则；按题面确定初始资源、成本及其他收益项的计入范围。
B. 主体与状态绑定：核对规则编号对应的原文，核对参与者与记账归属；将使用的变量逐一对应到状态字段，并核对实际输入数值。
C. 组合与结果：确定有效收益项；仅当规则明确区分基础与结算阶段时，先确定基础收益再处理结算；检查遗漏、重复计入及错误归属；核对最终答案与推理所得结果一致。仅执行当前题型需要的步骤。'''
B2_BASE='''补充核查：
A. 理解检查：完整阅读问题，明确所问内容，确认理解了要求；先形成简洁的解题思路，逐步审视自己的解释是否有充分依据；遇到不确定之处时重新阅读相关内容，避免凭印象作答。
B. 过程检查：逐步核对推理过程，确认每一步均与前一步相容；审视是否忽略了题目要求，是否存在不必要的假设或尚未解释的跳跃；遇到疑点先核查再继续。
C. 答案检查：从头回顾解题过程，检查表述清楚且结论连贯；再次阅读问题，确认回答完整、没有多余内容；检查回复格式与要求一致。仅执行当前题型需要的步骤。'''
CLARIFICATION='''记账定义说明：本题的最终净收益按列明编号规则对各主体产生的有符号金额合计，包含明确列为编号收益项的初始资源，并按规则扣除成本和计入其他生效项；不在合计后再次减去初始资源。只计算中间量的规则不单独计入。若问单条规则金额或规则识别，仅处理题目指定范围。此说明不增加、删除或改变任何原规则及其触发或覆盖关系。'''

def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rh(p):return p.relative_to(ROOT).as_posix()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def write(n,x):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def lines(n,rows):
    p=OUT/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True,default=str)+'\n' for r in rows),encoding='utf8')
def text(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def signature(s):return digest({'state':s['game_state'],'texts':sorted(r['text'] for r in s['natural_language_rules'])})
def token_ids(s):return request(11436,'/tokenize',{'content':s,'add_special':False,'parse_special':True})['tokens']

def preserve():
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json');paths={}
    for key in ('public_artifact_sha256','inference_source_hashes','scoring_source_hashes'):paths.update(freeze[key])
    assert all(sha(ROOT/p)==h for p,h in paths.items())
    for folder in ('lightweight_screening_v1','lightweight_screening_v2','lightweight_screening_v3','lightweight_thinking_v1','thinking_error_analysis_v1'):
      for p in (ROOT/'results'/folder).rglob('*'):
        if p.is_file() and p.suffix in ('.json','.jsonl','.csv','.md'):paths[rh(p)]=sha(p)
    return paths

def history():
    used_groups=set();used_sigs=set();sources=[]
    for folder in ('lightweight_screening_v1','lightweight_screening_v2','lightweight_screening_v3','lightweight_thinking_v1'):
      for name in ('screening_public.jsonl','instances_public.jsonl'):
        p=ROOT/'results'/folder/name
        if p.exists():
          for s in jl(p):used_groups.add(s['group_id']);used_sigs.add(signature(s))
          sources.append({'path':rh(p),'sha256':sha(p)})
    # Inspect request input fields only, never scores/answers for selection.
    scanned=0
    for p in (ROOT/'results').rglob('*.json'):
      if not any(part=='raw' for part in p.parts) or OUT in p.parents:continue
      try:d=read(p)
      except (ValueError,OSError):continue
      if not isinstance(d,dict):continue
      scanned+=1
      containers=[d,d.get('payload',{}),d.get('request',{}),d.get('request_body',{})]
      for c in containers:
        if not isinstance(c,dict):continue
        if isinstance(c.get('sample'),dict):c=c['sample']
        if 'natural_language_rules' in c and 'game_state' in c:
          try:used_sigs.add(signature(c))
          except (TypeError,KeyError):pass
        for msg in c.get('messages',[]) if isinstance(c.get('messages',[]),list) else []:
          try:body=json.loads(msg.get('content',''))
          except (ValueError,TypeError):continue
          if isinstance(body,dict) and 'natural_language_rules' in body and 'game_state' in body:
            try:used_sigs.add(signature(body))
            except (KeyError,TypeError):pass
    return used_groups,used_sigs,{'known_public_manifests':sources,'historical_raw_files_inspected':scanned,'selection_uses_outputs':False}

def changed_state(game,v,index,serial):
    s=copy.deepcopy(state_rows(game,v)[index%6]);delta=11+serial*3
    if game in ('public_goods','trust'):s['eA']+=delta;s['eB']+=delta+2
    elif game=='ultimatum':s['pot']+=delta
    elif game=='dictator':s['endowment']+=delta
    elif game=='prisoners_dilemma':
      for k in ('T','R','P','S'):s[k]+=delta
    else:
      for k in ('valueA','valueB','valueC'):s[k]+=delta
    validate(game,v,s);return s

def make_group(game,v,index,serial,cohort,source=None):
    t=template(game,v);rng=random.Random(PANEL_SEED+serial)
    if source:
      state=copy.deepcopy(source['game_state']);natural=copy.deepcopy(source['natural_language_rules'])
      rid={r['role']:next(p['rule_id'] for p in natural if p['text']==r['text']) for r in t['rules']}
      constraints=source['public_constraints']
    else:
      state=changed_state(game,v,index,serial);ids=rng.sample([f'R{i:03}' for i in range(1,300)],len(t['rules']))
      rid=dict(zip((r['role'] for r in t['rules']),ids));natural=[{'rule_id':rid[r['role']],'text':r['text']} for r in t['rules']];rng.shuffle(natural)
      constraints=t['background']+' 初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0。净收益允许为负，精确分数不舍入。快照依基础条款计算，顺序由规则语义决定，与文本排列无关。拍卖卖方在评测主体之外。'
    gid=f'ep1-{cohort}-{game}-g{serial:03}'
    public={'group_id':gid,'game_type':game,'rule_template_id':t['template_id'],'split':'development','dataset_version':'enhancement-dev-v1',
      'generation_seed':PANEL_SEED,'natural_language_rules':natural,'participants':t['participants'],'game_state':state,'public_constraints':constraints,'wording_id':'canonical'}
    atoms=[r for r in t['rules'] if r['target'] is not None];selected=atoms[(index+v)%len(atoms)];target=t['participants'][index%len(t['participants'])]
    field=[k for k,val in state.items() if type(val)is int][(index+v)%sum(type(x)is int for x in state.values())]
    payoff=reference(game,v,state);pay2,trace=ledger(game,v,state);roles,truth,pay3=annotate(t,state,target)
    assert payoff==pay2==pay3,(game,v,state,payoff,pay2,pay3)
    env={k:Fraction(v) if type(v)is int else v for k,v in state.items()};calcs=[];values={};active={};atom_sums={p:Fraction(0) for p in t['participants']}
    for r in t['rules']:
      enabled=bool(calculate(r['condition'],env));value=calculate(r['formula'],env) if enabled else 0;env[r['role']]=value
      values[r['role']]=str(value);active[r['role']]=enabled
      if r['target'] is not None:atom_sums[r['target']]+=value
      calcs.append({'id':rid[r['role']],'role':r['role'],'subject':r['target'],'condition':r['condition'],'expression':r['formula'],'active':enabled,'value':str(value)})
    assert atom_sums==payoff
    questions={
      'identification':f'目标参与者为{target}。选择当前状态下直接计入该参与者最终净收益、属于最终生效分支的全部编号规则。排除只算中间量、作用于别人、未触发或被覆盖的规则。无条件规则金额为0也要选。',
      'single':f'仅计算编号规则{rid[selected["role"]]}本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。',
      'combined':'计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。',
      'condition':f'目标参与者为{target}。判断命题“{t["statement"]}”是否为真。',
      'subject':f'编号规则{rid[selected["role"]]}指定的记账主体是哪名评测参与者？本题问规则指定主体，不问当前是否触发。',
      'binding':f'只读取输入状态字段{field}的数值，不作收益运算。其他名称相近的字段不能替代。'}
    answers={'identification':[rid[r] for r in roles],'single':values[selected['role']],'combined':{p:str(x) for p,x in payoff.items()},'condition':truth,'subject':selected['target'],'binding':str(state[field])}
    formats={'identification':'JSON array of unique rule IDs','single':'exact number or fraction string','combined':{p:'exact number or fraction string' for p in t['participants']},'condition':'JSON boolean','subject':'single participant ID string','binding':'single exact number'}
    rows=[];golds=[]
    for task in TASKS:
      r=dict(public,sample_id=gid+'-'+task,task_type=task,question=questions[task],answer_format=formats[task],cohort=cohort)
      rows.append(r);golds.append({'sample_id':r['sample_id'],'answer':answers[task],'group_id':gid,'trace':trace,'rule_calculations':calcs,'payoffs':answers['combined']})
    info={'group_id':gid,'game_type':game,'variant':v,'template_id':t['template_id'],'rule_count':len(natural),'source':'existing_unused_development_group' if source else 'original_generator_new_development_state',
      'source_group_id':source['group_id'] if source else None,'source_sample_ids':[], 'semantic_signature':signature(public),'independent_payoff_crosschecks':3,'seen_template':True,'cohort':cohort}
    return rows,golds,info,(t,rid,env,values,active)

def append_complete(rows,golds,context):
    t,rid,env,values,active=context;base=rows[0];gbase=golds[0];extra=[];eg=[]
    for r in t['rules']:
      if r['target'] is None:continue
      for task,q,answer in [
       ('single',f'仅计算编号规则{rid[r["role"]]}本身在当前状态下的记账金额；未触发或被覆盖时回答0，扣减项用负数。不要求该主体最终净收益。',values[r['role']]),
       ('condition',f'判断编号规则{rid[r["role"]]}在当前状态下是否属于最终生效的直接收益项；金额为0不等于未生效，被覆盖时为false。只回答布尔值。',active[r['role']])]:
        if any(x['task_type']==task and x['question']==q for x in rows):continue
        x=dict(base,sample_id=base['group_id']+'-complete-'+task+'-'+rid[r['role']],task_type=task,question=q,answer_format='JSON boolean' if task=='condition' else 'exact number or fraction string',cohort='supplemental')
        extra.append(x);eg.append(dict(gbase,sample_id=x['sample_id'],answer=answer))
    for field,value in base['game_state'].items():
      if type(value)is not int:continue
      q=f'只读取输入状态字段{field}的数值，不作收益运算。其他名称相近的字段不能替代。'
      if any(x['task_type']=='binding' and x['question']==q for x in rows):continue
      x=dict(base,sample_id=base['group_id']+'-complete-binding-'+field,task_type='binding',question=q,answer_format='single exact number',cohort='supplemental')
      extra.append(x);eg.append(dict(gbase,sample_id=x['sample_id'],answer=str(value)))
    return extra,eg

def calibrate():
    target=len(token_ids(M2));base_count=len(token_ids(B2_BASE))
    additions=['',' 请仔细检查。',' 再核查一次。',' 保持回答简洁。',' 确认结论完整。',' 不跳过必要步骤。',' 避免仓促作答。',' 发现疑点时重新阅读。']
    options=[]
    for suffix in additions:
      for second in additions:
        candidate=B2_BASE+suffix+second
        options.append((abs(len(token_ids(candidate))-target),len(suffix+second),candidate))
    _,_,b2=min(options,key=lambda x:(x[0],x[1],x[2]));base=messages({'natural_language_rules':[],'participants':['A'],'game_state':{},'question':'','answer_format':'','public_constraints':'','task_type':'single'},'step_by_step')[0]['content']
    return {'B2':b2,'M2':M2,'base_stepwise':base,'tokenizer':'pinned llama-server /tokenize using exact historical GGUF; no generation',
      'extra_tokens':{'B2':len(token_ids(b2)),'M2':target},'full_system_tokens':{m:len(token_ids(base+'\n'+extra)) for m,extra in [('B2',b2),('M2',M2)]},
      'extra_token_ids':{'B2':token_ids(b2),'M2':token_ids(M2)},'base_B2_tokens_before_match':base_count}

def payload(sample,method,prompts,options):
    methodbase='direct' if method=='B0' else 'step_by_step';msgs=messages(sample,methodbase)
    if method in ('B2','M2'):msgs[0]['content']+='\n'+prompts[method]
    body=json.loads(msgs[1]['content']);assert set(body)=={'natural_language_rules','participants','game_state','question','answer_format','public_constraints'}
    return {'model':'qwen3:1.7b','messages':msgs,'format':schema(sample),'think':True,'stream':False,'options':options,'keep_alive':'30m'}

def schedule(rows,prompts,options,stage,methods=METHODS):
    rng=random.Random(PANEL_SEED+{'main':0,'supplemental':1,'accounting':2}.get(stage,3));ids=list(rows);rng.shuffle(ids);jobs=[]
    latin=[('B0','B1','M2','B2'),('B1','B2','B0','M2'),('B2','M2','B1','B0'),('M2','B0','B2','B1')]
    for idx,s in enumerate(ids):
      order=[m for m in latin[idx%4] if m in methods]
      for m in order:
        p=payload(s,m,prompts,options);jobs.append({'job_id':s['sample_id']+'__'+m,'sample_id':s['sample_id'],'state_group_id':s['group_id'],'method':m,'stage':stage,'payload':p,'payload_sha256':digest(p)})
    return jobs

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'preparation_seal.json').exists():raise SystemExit('Already sealed; inspect existing preparation, never redraw')
    before=preserve();write('preservation_before.json',before)
    used_groups,used_sigs,hist=history();dev=jl(ROOT/'data/benchmark_v1/development.jsonl');oldmap=defaultdict_list(dev)
    eligible={g:[] for g in GAMES}
    for gid,rs in oldmap.items():
      if gid in used_groups or signature(rs[0]) in used_sigs or len({r['task_type'] for r in rs})<6:continue
      eligible[rs[0]['game_type']].append(rs[0])
    for g in eligible:eligible[g].sort(key=lambda r:r['group_id'])
    # Use untouched existing groups where possible; four families have none left.
    mainrows=[];supp=[];control=[];smoke=[];golds=[];infos=[];serial=0;complete_groups=[]
    fresh_variants={'public_goods':[0,1,3,4],'trust':[0,1,3,4],**{g:[0,1,2,2] for g in GAMES[2:]}}
    for game in GAMES:
      pool=list(eligible[game]);sources=[];template_use={}
      while pool and len(sources)<4:
        chosen=min(pool,key=lambda r:(template_use.get(r['rule_template_id'],0),r['group_id']))
        sources.append(chosen);pool.remove(chosen);template_use[chosen['rule_template_id']]=template_use.get(chosen['rule_template_id'],0)+1
      for k in range(4):
        source=sources[k] if k<len(sources) else None
        v=int(source['rule_template_id'].rsplit('-v',1)[1]) if source else fresh_variants[game][k]
        idx=k if source is None else int(source['group_id'].split('-s')[-1].split('-')[0])
        rows,gs,info,ctx=make_group(game,v,idx,serial,'main',source);serial+=1
        if not source:assert signature(rows[0]) not in used_sigs
        assert signature(rows[0]) not in {i['semantic_signature'] for i in infos}
        if source:info['source_sample_ids']=[r['sample_id'] for r in oldmap[source['group_id']]]
        mainrows+=rows;golds+=gs;infos.append(info)
        if (game=='public_goods' and v==4 and not any(i['game_type']==game for i in complete_groups)) or (game=='ultimatum' and k==2):
          xs,xg=append_complete(rows,gs,ctx);supp+=xs;golds+=xg;complete_groups.append(info)
    # Separate accounting panel: 8 new groups, 16 original questions, two methods x two wordings.
    for game in ('public_goods','trust','dictator','ultimatum'):
      for k in range(2):
        rows,gs,info,ctx=make_group(game,k,1+k,serial,'accounting');serial+=1;infos.append(info)
        chosen=[r for r in rows if r['task_type'] in ('combined','identification')];gm={g['sample_id']:g for g in gs}
        for r in chosen:
          original=dict(r,sample_id=r['sample_id']+'-original',wording_id='original');rewrite=dict(r,sample_id=r['sample_id']+'-clarified',wording_id='clarified',public_constraints=r['public_constraints']+' '+CLARIFICATION)
          control += [original,rewrite]
          golds += [dict(gm[r['sample_id']],sample_id=x['sample_id']) for x in (original,rewrite)]
    # Eight independent smoke cells covering six answer shapes and all four methods.
    smoke_choices=[('public_goods',0,'identification','M2'),('trust',0,'single','B0'),('ultimatum',1,'condition','B1'),('prisoners_dilemma',1,'subject','B2'),('dictator',0,'binding','B0'),('auction',0,'combined','B1')]
    smoke_jobs=[];smoke_methods=[]
    for game,v,task,method in smoke_choices:
      rows,gs,info,ctx=make_group(game,v,1,serial,'smoke');serial+=1;infos.append(info)
      chosen=[next(r for r in rows if r['task_type']==task)];methods=[method]
      if game=='public_goods':chosen.append(next(r for r in rows if r['task_type']=='combined'));methods.append('B2')
      if game=='trust':chosen.append(next(r for r in rows if r['task_type']=='combined'));methods.append('M2')
      smoke+=chosen;smoke_methods+=methods;golds.extend(g for g in gs if g['sample_id'] in {r['sample_id'] for r in chosen})
    allrows=mainrows+supp+control+smoke
    assert len(mainrows)==144 and len(control)==32 and len(smoke)==8
    assert len({r['sample_id'] for r in allrows})==len(allrows)
    # Reference answers are separate artefacts, never included in model jobs.
    lines('public/main.jsonl',mainrows);lines('public/supplemental.jsonl',supp);lines('public/accounting.jsonl',control);lines('public/smoke.jsonl',smoke)
    lines('offline_reference/gold.jsonl',golds)
    for r,g in zip(allrows,[next(x for x in golds if x['sample_id']==r['sample_id']) for r in allrows]):
      assert score_one(r,json.dumps({'answer':g['answer']},ensure_ascii=False),g['answer'])['end_to_end_correct']
    options=read(OLD/'selection.json')['options'];assert options=={'temperature':0.6,'seed':20261216,'num_ctx':16384,'num_predict':8192,'num_gpu':0,'num_thread':8,'top_p':0.95,'top_k':20,'min_p':0}
    identity=read(OLD/'models/qwen3_1.7b.json');assert request(11435,'/api/version')['version']=='0.40.22'
    tags=request(11435,'/api/tags')['models'];assert next(t for t in tags if t['name']=='qwen3:1.7b')['digest']==identity['tag']['digest']
    lock=read(OLD/'configuration_lock.json');assert all(sha(ROOT/p)==h for p,h in lock.items())
    model_blob=Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6';assert sha(model_blob)==model_blob.name.removeprefix('sha256-')
    prompts=calibrate();write('enhancement_phase1_prompt_config.json',{'methods':{'B0':'original Direct','B1':'original Stepwise','B2':'original Stepwise plus generic check','M2':'original Stepwise plus fixed A/B/C'},**prompts,'options':options,'think':True,'answer_protocol':'unchanged src.envelope_prompt + src.answer_protocol','model_digest':identity['tag']['digest'],'model_gguf_sha256':sha(model_blob)})
    jobs=schedule(mainrows,prompts,options,'main')+schedule(supp,prompts,options,'supplemental')+schedule(control,prompts,options,'accounting',('B1','M2'))
    for r,m in zip(smoke,smoke_methods):
      p=payload(r,m,prompts,options);smoke_jobs.append({'job_id':r['sample_id']+'__'+m,'sample_id':r['sample_id'],'state_group_id':r['group_id'],'method':m,'stage':'smoke','payload':p,'payload_sha256':digest(p)})
    # Preserve exact baseline prompt strings and check that only system suffix differs.
    for j in jobs+smoke_jobs:
      s=next(r for r in allrows if r['sample_id']==j['sample_id']);base=messages(s,'direct' if j['method']=='B0' else 'step_by_step')
      assert j['payload']['messages'][1]==base[1]
      if j['method'] in ('B0','B1'):assert j['payload']['messages']==base
      else:assert j['payload']['messages'][0]['content']==base[0]['content']+'\n'+prompts[j['method']]
      assert j['payload']['format']==schema(s)
    write('jobs.json',jobs);write('smoke_jobs.json',smoke_jobs)
    # Tokenizer costs are offline and produce no model response. Count complete messages conservatively.
    lengths=[]
    for s in mainrows+supp+control:
      for m in (('B1','M2') if s['cohort']=='accounting' else METHODS):
        p=payload(s,m,prompts,options)
        # The simple two-message chat is rendered exactly as the stored Ollama template.
        rendered='<|im_start|>system\n'+p['messages'][0]['content']+'<|im_end|>\n<|im_start|>user\n'+p['messages'][1]['content']+' /think<|im_end|>\n<|im_start|>assistant\n'
        n=len(token_ids(rendered));assert n+options['num_predict']<=options['num_ctx'],(s['sample_id'],n)
        lengths.append({'sample_id':s['sample_id'],'method':m,'rendered_input_tokens':n,'cohort':s['cohort']})
    write('tokenizer_measurements.json',lengths)
    manifest={'main_n':len(mainrows),'supplemental_n':len(supp),'total_main_panel_n':len(mainrows)+len(supp),'T3_primary_n':24,
      'accounting_original_n':16,'accounting_wordings_n':32,'smoke_cells':8,'planned_main_calls':4*(len(mainrows)+len(supp)),
      'planned_accounting_calls':64,'planned_full_calls':len(jobs),'smoke_calls_authorized':8,'groups':infos,
      'sample_rows':[{'sample_id':r['sample_id'],'template_id':r['rule_template_id'],'state_group_id':r['group_id'],'game_type':r['game_type'],'task_type':r['task_type'],'rule_count':len(r['natural_language_rules']),'cohort':r['cohort'],'wording_id':r['wording_id']} for r in allrows],
      'historical_overlap':{'old_72_question_ids':0,'old_72_state_groups':0,'template_overlap':'development templates deliberately reused; not template OOD','old_benchmark_gold_exposure':'historical whole-Gold exposure reported; reused development states are not Gold-naive','eligible_groups_by_game':{g:len(v) for g,v in eligible.items()},'history_scan':hist},
      'strict_complete_groups':[x['group_id'] for x in complete_groups],'selection_uses_gold_or_outputs':False,'reference_generated_offline':True,
      'final_sealed_test_opened':False,'source_development_sha256':sha(ROOT/'data/benchmark_v1/development.jsonl')}
    for info in infos:
      if info['cohort']!='main' or info['source']=='original_generator_new_development_state':assert info['semantic_signature'] not in used_sigs
    write('enhancement_phase1_dataset_manifest.json',manifest)
    evaluation={'primary_endpoint':'T3 all-participant payoff semantic accuracy on 24 main combined questions',
      'important_secondary':['Core macro on original balanced 144 only','Overall accuracy on original balanced 144','Supplemental task accuracies reported separately','Protocol validity','Truncation','tokens and latency'],
      'supplemental_in_primary':False,'expanded_panel_summary':'separately report weighted overall of 144+supplement; never substitute for balanced core macro',
      'comparisons':['M2-B0','M2-B1','M2-B2'],'paired_cells':['both_correct','wrong_to_correct','correct_to_wrong','both_wrong'],
      'repair_rate':'wrong_to_correct / baseline_errors','degradation_rate':'correct_to_wrong / baseline_correct','net_change':'(wrong_to_correct-correct_to_wrong)/n',
      'bootstrap':{'unit':'state_group','sensitivity_unit':'template','replicates':5000,'seed':SEED,'CI':[0.025,0.975],'paired':True,'all_tasks_of_resampled_group_kept_together':True},
      'mcnemar':'supplementary exact two-sided; exploratory, not independent within state',
      'success_rule':{'advance_to_ablation':'Core macro M2-B1 >=0.05 AND M2>B2 on core macro AND T3 M2>=B1; additionally report T3 vs B2 explicitly',
        'expand_consideration':'0.02<=core gain<0.05; consider CI/errors','no_practical_evidence':'core gain<0.02','targeting_advantage':'not claimed when M2<=B2',
        'A6_dominant':'analyze separate accounting control; no posthoc cutoff','cost_risk':'preflag wall-time ratio>1.5 or truncation increase>=0.02 as engineering warning, not success criterion'},
      'accounting':'separate paired 2-method x 2-wording; same gold; difference-in-differences descriptive; 8 state clusters',
      'errors':'reuse A/B/C/D/E/U taxonomy; evidence review for transitions; Unknown allowed; text not internal mechanisms',
      'single_sample_per_cell':True,'answer_repair_retries':0,'model_answer_errors_never_retried':True,'infra_failure':'stop; preserve attempt; no automatic retry; pending never silently replayed',
      'method_order':'seeded question shuffle + balanced four-row Latin order; fixed and hashed before outcomes',
      'smoke_excluded':True,'sample_size_status':'exploratory 24 T3 groups; broad intervals expected; no power/confirmatory claim'}
    write('evaluation_plan.json',evaluation)
    write('authorization.json',{'smoke_enabled':True,'smoke_max_calls':8,'formal_enabled':False,'formal_approval':'awaiting explicit user confirmation','4b_enabled':False,'paid_enabled':False,'training_enabled':False})
    write('enhancement_phase1_run_manifest.json',{'status':'prepared_not_run','formal_model_calls':0,'smoke_model_calls':0,'planned_calls':len(jobs),'planned_smoke_calls':8,'model_digest':identity['tag']['digest'],'runtime':'0.40.22','options':options,'thinking_tokens':None,'thinking_tokens_reason':'not recorded separately by Ollama','formal_requires_user_confirmation':True})
    write('preflight_checks.json',{'public_freeze_paths_checked':37,'historical_inputs_preserved':len(before),'reference_crosschecked_groups':len(infos),'reference_schema_compatible_rows':len(allrows),'public_only_payloads_checked':len(jobs)+8,'config_identity_passed':True,'context_budget_passed':True,'max_rendered_input_tokens':max(r['rendered_input_tokens'] for r in lengths),'standalone_extra_tokens':prompts['extra_tokens'],'full_system_tokens':prompts['full_system_tokens'],'new_panel_rules_unchanged':True,'smoke_no_effectiveness_gate':True})
    assert all(sha(ROOT/p)==h for p,h in before.items())
    # Only data/config/code are sealed; future results and explicit approval are intentionally separate.
    sealed=[p for p in OUT.rglob('*') if p.is_file() and (p.parent.name in ('public','offline_reference') or p.name in ('jobs.json','smoke_jobs.json','evaluation_plan.json','enhancement_phase1_prompt_config.json','enhancement_phase1_dataset_manifest.json','tokenizer_measurements.json'))]
    sealed += [Path(__file__),ROOT/'scripts/run_enhancement_phase1.py',ROOT/'scripts/analyze_enhancement_phase1.py',ROOT/'src/envelope_prompt.py',ROOT/'src/answer_protocol.py']
    write('preparation_seal.json',{'sha256':{rh(p):sha(p) for p in sealed},'prepared_at_unix':time.time(),'formal_authorized':False,'seed':PANEL_SEED})
    print(json.dumps({k:manifest[k] for k in ('main_n','supplemental_n','planned_full_calls','smoke_cells')},ensure_ascii=False))

def defaultdict_list(rows):
    out={}
    for r in rows:out.setdefault(r['group_id'],[]).append(r)
    return out

if __name__=='__main__':main()
