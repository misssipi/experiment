"""Offline V2 renderer and immutable pilot preparation, never model inference."""
import copy
import csv
import hashlib
import json
import random
import re
import socket
import statistics
import subprocess
import sys
import time
import urllib.request
from collections import Counter
from fractions import Fraction
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_reasoning_v2 import render, simplified_expression, VERSION
from src.fewshot_retrieval import present, Retriever, public_question
from src.envelope_prompt import messages, schema
from scripts.audit_fewshot_feasibility import computations, expected, equivalent
from scripts.phase1_v04_templates import calculate

OLD=ROOT/'results/fewshot_feasibility_v1';OUT=ROOT/'results/fewshot_feasibility_v2'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(4*1024*1024),b''):h.update(block)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def lines(n,rows):(OUT/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rows),encoding='utf8')
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf8')
def question(q):
    return '\n'.join(['参与者：'+ '、'.join(q['participants']), '', '状态：`'+json.dumps(q['game_state'],ensure_ascii=False,sort_keys=True)+'`', '', '规则：']+['- '+r['rule_id']+'：'+r['text'] for r in q['natural_language_rules']]+['', '公共约束：'+q['public_constraints'], '', '**问题：'+q['question']+'**', '', '答案格式：`'+json.dumps(q['answer_format'],ensure_ascii=False)+'`'])

def render_template(payload):
    """Specialization of the pinned Go template: system + user-only, think=true.
    Actual tokenize counts of this specialization are checked against historical
    saved P0 prompt_eval_count. No tools or assistant history is supported.
    """
    ms=payload['messages'];assert ms[0]['role']=='system' and all(m['role']=='user' for m in ms[1:]) and payload['think'] is True
    out='<|im_start|>system\n\n'+ms[0]['content']+'<|im_end|>\n'
    for i,m in enumerate(ms[1:]):
        out+='<|im_start|>user\n'+m['content']+(' /think' if i==len(ms)-2 else '')+'<|im_end|>\n'
    return out+'<|im_start|>assistant\n'

def validate_pair(old,new,source):
    assert {k:v for k,v in new.items() if k not in ('concise_reasoning','render_version')} == {k:v for k,v in old.items() if k!='concise_reasoning'}
    _,cs,totals,events=computations(source)
    assert cs==old['verification']['claims'] and events==old['verification']['event_trace']
    assert equivalent(expected(source,cs,totals),old['answer'])
    text,steps=render(old);assert text==new['concise_reasoning']
    assert not re.search(r'：\s*=|winner_id|\bif\b|\belse\b',text)
    mapping={c['role']:c for c in cs}
    for step in steps:
        assert all(mapping[role]['rule_id']==rid for role,rid in zip(step['reference_roles'],step['rule_ids']))
        assert all(mapping[role]['source_text'] in [r['text'] for r in source['natural_language_rules']] for role in step['reference_roles'])
    env={k:Fraction(v) if type(v)is int else v for k,v in source['game_state'].items()}
    simplified=0
    for c in cs:
        enabled=bool(calculate(c['condition'],env));assert enabled==c['active']
        if enabled:
            a=calculate(c['expression'],env); expr=simplified_expression(c['expression']);b=calculate(expr,env);assert a==b and str(a)==c['value']
            simplified+=expr!=c['expression']
        else:a=Fraction(0);assert Fraction(c['value'])==0
        env[c['role']]=a
    for p in source['participants']:
        total=sum((Fraction(c['value']) for c in cs if c['subject']==p),Fraction(0))
        event_total=sum((Fraction(x['amount']) for x in events if x['participant']==p),Fraction(0))
        assert total==event_total==Fraction(totals[p])
    return {'example_id':old['example_id'],'deterministic_checks':'PASS','independent_NL_semantic_review':'PENDING','steps':steps,'simplified_evaluated_expressions':simplified}

def tokenize(bank, newbank, jobs, config):
    port=11439
    with socket.socket() as s:s.bind(('127.0.0.1',port))
    model=Path.home()/'.ollama/models/blobs'/('sha256-'+config['model_gguf_sha256'])
    assert sha(model)==config['model_gguf_sha256']
    exe=ROOT/'.local-runtimes/ollama-0.40.22/lib/ollama/llama-server.exe'
    args=[str(exe),'-m',str(model),'--host','127.0.0.1','--port',str(port),'--no-webui','--no-warmup','-n','0','-c','512','-t','1','-ngl','0']
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}));requests=[];cache={}
    def request(path,data=None):
        assert path in ('/tokenize','/health')
        requests.append(path);req=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
        return json.load(opener.open(req,timeout=30))
    def count(s):
        if s not in cache:cache[s]=len(request('/tokenize',{'content':s,'add_special':False,'parse_special':True})['tokens'])
        return cache[s]
    with (OUT/'tokenizer_stdout.log').open('wb') as stdout,(OUT/'tokenizer_stderr.log').open('wb') as stderr:
        proc=subprocess.Popen(args,cwd=ROOT,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
        try:
            for _ in range(100):
                assert proc.poll() is None
                try:request('/health');break
                except Exception:time.sleep(.3)
            else:raise RuntimeError('Tokenizer failed to become ready')
            assert count(config['M2'])==158
            lengths=[{'example_id':a['example_id'],'V1_reasoning_chars':len(a['concise_reasoning']),'V2_reasoning_chars':len(b['concise_reasoning']),'V1_reasoning_tokens':count(a['concise_reasoning']),'V2_reasoning_tokens':count(b['concise_reasoning']),'V1_present_tokens':count(present(a,True)),'V2_present_tokens':count(present(b,True))} for a,b in zip(bank,newbank)]
            rows=read(ROOT/'results/enhancement_phase1_v1/formal_scored_rows.json');calibration=[]
            for game in ('public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction'):
                r=next(r for r in rows if r['method']=='B0' and r['game']==game and r['task']=='combined');raw=read(ROOT/r['raw_path']);pred=count(render_template(raw['payload']))
                calibration.append({'raw_path':r['raw_path'],'saved_prompt_eval_count':raw['response']['prompt_eval_count'],'rendered_token_count':pred,'difference':pred-raw['response']['prompt_eval_count']})
            measured=[];v1map={e['example_id']:e for e in bank}
            for job in jobs:
                p=job['payload'];n=count(render_template(p));oldp=copy.deepcopy(p)
                if job['method']=='P2':oldp['messages'][1]['content']='以下为两个已解示例：\n'+'\n'.join(present(v1map[eid],True) for eid in job['example_ids'])
                oldn=count(render_template(oldp));measured.append({'job_id':job['job_id'],'sample_id':job['sample_id'],'method':job['method'],'input_tokens':n,'V1_input_tokens':oldn,'delta_V2_minus_V1':n-oldn,'output_cap':8192,'context_cap':16384,'remaining_after_output_cap':16384-8192-n,'fits':n+8192<=16384})
                job['rendered_input_tokens']=n;job['rendered_prompt_sha256']=hashlib.sha256(render_template(p).encode()).hexdigest()
            result={'examples':lengths,'jobs':measured,'calibration':calibration,'calibration_all_exact':all(r['difference']==0 for r in calibration),'model_generations':0,'max_input_tokens':max(r['input_tokens'] for r in measured),'all_fit':all(r['fits'] for r in measured),'template_count_limitation':'Known user-only specialization; static historical prompt counts crosschecked, actual future server prompt usage still logged at execution.'}
            dump('tokenizer_measurements.json',result)
        finally:
            proc.terminate()
            try:proc.wait(timeout=10)
            except subprocess.TimeoutExpired:proc.kill();proc.wait(timeout=10)
            dump('tokenizer_receipt.json',{'args':args,'pid':proc.pid,'stopped':proc.poll() is not None,'endpoint_counts':dict(Counter(requests)),'model_generations':0,'warmup':False,'GGUF_sha256_verified':True,'tokenizer_executable_sha256':sha(exe)})
    return result

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    if (OUT/'completion.json').exists():raise SystemExit('V2 already completed; preserve sealed artifacts, create another version for revisions')
    before={p.relative_to(ROOT).as_posix():sha(p) for p in OLD.rglob('*') if p.is_file()}
    for p,h in read(OLD/'preservation_before.json').items():assert sha(ROOT/p)==h;before[p]=h
    dump('preservation_before.json',before)
    bank=jl(OLD/'fewshot_example_bank.jsonl');plan=read(OLD/'pilot_plan.json');dev=jl(OLD/'new_development_public.jsonl')
    source={s['sample_id']:s for s in jl(ROOT/'data/benchmark_v1/development.jsonl')};v1sha=sha(OLD/'fewshot_example_bank.jsonl')
    newbank=[];evidence=[];fallbacks=[]
    for e in bank:
        x=copy.deepcopy(e)
        try:
            text,_=render(e);x['concise_reasoning']=text
            x['render_version']={'version':VERSION,'V1_file_sha256':v1sha,'V1_reasoning_sha256':hashlib.sha256(e['concise_reasoning'].encode()).hexdigest(),'changes':'reasoning rendering only','independent_NL_semantic_review':'PENDING'}
            proof=validate_pair(e,x,source[e['provenance']['sample_id']]);evidence.append(proof)
        except (ValueError,AssertionError,KeyError) as exc:
            x=copy.deepcopy(e);x['render_version']={'version':VERSION,'fallback_to_V1':True,'reason':str(exc),'independent_NL_semantic_review':'REQUIRED'};fallbacks.append(e['example_id'])
        newbank.append(x)
    assert len(newbank)==108 and len({e['example_id'] for e in newbank})==108
    lines('fewshot_example_bank_v2.jsonl',newbank);lines('reasoning_step_evidence.jsonl',evidence);dump('fallbacks.json',fallbacks)
    oldmap={e['example_id']:e for e in bank};newmap={e['example_id']:e for e in newbank};retriever=Retriever(bank)
    config=read(ROOT/'results/enhancement_phase1_v1/enhancement_phase1_prompt_config.json')
    model_info=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    assert config['model_digest']==model_info['tag']['digest'] and model_info['tag']['details']['quantization_level']=='Q4_K_M'
    assert model_info['framework']['version']=='0.40.22'
    template=model_info['show']['template'];(OUT/'locked_ollama_template.txt').write_text(template,encoding='utf8')
    assert hashlib.sha256(template.encode()).hexdigest()=='ae370d884f108d16e7cc8fd5259ebc5773a0afa6e078b11f4ed7e39a27e0dfc4'
    jobs=[];selection=[];rng=random.Random(20261222);ordered=list(range(36));rng.shuffle(ordered)
    for seq,i in enumerate(ordered):
        s=dev[i];item=plan['items'][i];assert s['sample_id']==item['sample_id']
        ids=[r['example_id'] for r in retriever.retrieve(public_question(s),s['task_type'],'F2')]
        assert ids==item['P1']==item['P2']==item['example_ids_in_order']
        selection.append({'sample_id':s['sample_id'],'game_type':s['game_type'],'task_type':s['task_type'],'example_ids_in_order':ids})
        for method in (('P0','P1','P2'),('P1','P2','P0'),('P2','P0','P1'))[seq%3]:
            ms=messages(s,'direct');selected=[] if method=='P0' else ids
            if selected:ms.insert(1,{'role':'user','content':'以下为两个已解示例：\n'+'\n'.join(present(newmap[eid],method=='P2') for eid in selected)})
            payload={'model':'qwen3:1.7b','messages':ms,'format':schema(s),'think':True,'stream':False,'options':config['options'],'keep_alive':'30m'}
            jobs.append({'job_id':s['sample_id']+'__'+method,'sample_id':s['sample_id'],'method':method,'example_ids':selected,'payload':payload,'payload_sha256':digest(payload)})
    assert len(jobs)==108
    tokens=tokenize(bank,newbank,jobs,config);lines('pilot_jobs_frozen.jsonl',jobs);lines('pilot_selected_ids.jsonl',selection)
    used=sorted({eid for s in selection for eid in s['example_ids_in_order']});dump('pilot_selected_unique_ids.json',used)
    reports(bank,newbank,evidence,dev,selection,tokens,used,fallbacks,v1sha)
    assert all(sha(ROOT/p)==h for p,h in before.items())
    dump('preservation_after.json',{'checked':len(before),'all_equal':True,'V1_bank_sha256':v1sha,'old_plan_sha256':sha(OLD/'pilot_plan.json'),'historical_responses_untouched':True})
    frozen={'enabled':False,'human_semantic_review':'PENDING','formal_execution_confirmation':'PENDING','calls_planned':108,'calls_executed':0,'automatic_retries':0,'model':{'digest':config['model_digest'],'quantization':'Q4_K_M','ollama':'0.40.22','ollama_executable_sha256':sha(ROOT/'.local-runtimes/ollama-0.40.22/ollama.exe'),'options':config['options'],'thinking':True,'GGUF_sha256':config['model_gguf_sha256']},'retriever':'original F2; same IDs/order as V1 pilot_plan.json','P1':'same questions/answers; bytes identical to V1 P1','P2':'V2 reasoning with same questions/answers','order':'seed20261222, 36 targets shuffled, three-row Latin method order','review_required_ids':used,'files':{p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file() and p.suffix!='.log' and p.name!='fewshot_pilot_frozen_manifest.json'},'source_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in [Path(__file__),ROOT/'src/fewshot_reasoning_v2.py',ROOT/'src/fewshot_retrieval.py',ROOT/'src/envelope_prompt.py',ROOT/'src/answer_protocol.py']}}
    dump('fewshot_pilot_frozen_manifest.json',frozen);dump('completion.json',{'verified':len(evidence),'fallbacks':fallbacks,'model_calls':0,'selected_unique_examples':len(used),'human_semantic_review':'PENDING','execution_enabled':False})
    print(json.dumps({'verified':len(evidence),'fallbacks':fallbacks,'selected_unique_examples':len(used),'max_input_tokens':tokens['max_input_tokens'],'historical_template_token_calibration':tokens['calibration'],'all_fit':tokens['all_fit']},ensure_ascii=False,indent=2))

def reports(bank,newbank,evidence,dev,selection,tokens,used,fallbacks,v1sha):
    byold={e['example_id']:e for e in bank};bynew={e['example_id']:e for e in newbank};proof={e['example_id']:e for e in evidence}
    focus=['fs-v05-public_goods-v0-s0-identification','fs-v05-public_goods-v2-s0-combined','fs-v05-public_goods-v3-s1-combined','fs-v05-trust-v3-s1-combined','fs-v05-ultimatum-v2-s1-combined','fs-v05-prisoners_dilemma-v2-s1-combined','fs-v05-dictator-v2-s1-combined','fs-v05-auction-v0-s1-combined','fs-v05-auction-v2-s1-combined']
    diff=['# V1→V2推理表达差异','','仅concise_reasoning与新增render_version不同；V1保持原文件。以下九例完整展示前后推理，其余逐条变更及长度见reasoning_step_evidence.jsonl与tokenizer_measurements.json。']
    for eid in focus:
        a,b=byold[eid],bynew[eid];diff+=['','## '+eid,'','### V1','',a['concise_reasoning'],'','### V2','',b['concise_reasoning']]
    md('fewshot_reasoning_render_diff.md','\n'.join(diff))
    review=['# 实际进入P1/P2的去重示例语义审查包','','F2原始Top-2全部固定；36道目标共使用36条不同示例，均来自六博弈v0。以下每条包含完整题面、V2推理、标准答案、逐句依据及完整事件账本。所有人工语义结论PENDING；不能由最终答案一致自动认定解释正确。用户报告的外部108条检查仅覆盖规则/答案等范围，未提供独立审查原件，本轮不将其扩展为V2语义已通过。']
    for eid in used:
        e=bynew[eid];refer=proof[eid];review+=['','## '+eid,'','来源：`'+json.dumps(e['provenance'],ensure_ascii=False)+'`','',question(e['question']),'','### V2推理','',e['concise_reasoning'],'','标准答案：`'+json.dumps(e['answer'],ensure_ascii=False)+'`','','### 逐步对应依据','']
        for i,s in enumerate(refer['steps'],1):
            review+=['- 步骤'+str(i)+'：'+s['text'],'  - 对应参考规则：'+('、'.join(s['rule_ids']) or '任务问句/公开计账范围')+'；角色：'+(', '.join(s['reference_roles']) or '无额外计算')+'。']
        review+=['','参考逐项计算（未改写）：','', '```json',json.dumps(e['verification']['claims'],ensure_ascii=False,indent=2),'```','','参考事件账本（未改写）：','','```json',json.dumps(e['verification']['event_trace'],ensure_ascii=False,indent=2),'```','','风险提示：规则编号不是执行顺序；无条件零额与未触发零额不同；helper不直接记账；主体归属与最终答案须逐句核对。分数均使用精确值；不得仅看末尾合计判断语义。','','人工审查人：________；日期：________；逐步语义/原文一致：□通过 □不通过 □需修改；问题及步骤编号：________；最终结论：PENDING。']
    md('fewshot_pilot_selected_examples_review.md','\n'.join(review))
    with (OUT/'human_review_form.csv').open('w',encoding='utf-8-sig',newline='') as f:
        fields=['example_id','V2_reasoning_sha256','reviewer','date','source_semantics','step_alignment','subject_scope','exact_arithmetic','status','notes'];w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for eid in used:w.writerow({'example_id':eid,'V2_reasoning_sha256':hashlib.sha256(bynew[eid]['concise_reasoning'].encode()).hexdigest(),'status':'PENDING'})
    # Also supply the nine requested focus examples with full input and references.
    focus_packet=['# 九个重点示例的完整题面与步骤依据','','这些条目未必进入本轮P2实际选择，独立供渲染审查。']
    for eid in focus:
        e=bynew[eid];focus_packet+=['','## '+eid,'',question(e['question']),'',e['concise_reasoning'],'','答案：`'+json.dumps(e['answer'],ensure_ascii=False)+'`','','```json',json.dumps(proof[eid],ensure_ascii=False,indent=2),'```','人工语义审查：PENDING。']
    md('representative_semantic_review.md','\n'.join(focus_packet))
    lengths=tokens['examples'];summary={}
    for key in ['V1_reasoning_chars','V2_reasoning_chars','V1_reasoning_tokens','V2_reasoning_tokens']:
        a=[r[key] for r in lengths];summary[key]={'min':min(a),'median':statistics.median(a),'max':max(a),'sum':sum(a)}
    dump('length_summary.json',summary)
    md('fewshot_example_bank_v2_verification.md',f'''# V2确定性验证报告

108条示例逐条重算；通过{len(evidence)}，保留V1待人工复核{len(fallbacks)}。V1文件SHA256：`{v1sha}`。V2只改推理渲染并新增render_version；example_id、完整题面/规则/状态、答案、来源、全部标签、verification（包括claims与event_trace）按整对象严格相等检查。

验证不只看末尾答案：重新匹配原文和注释；每条condition、expression、active及value重算；表达式简化仅消去常量True/False分支和加负数，逐项核对原式/简式精确求值；每个主体逐项和、事件账本和、闭式/注释三路终值对照。逐句来源编号与角色映射见reasoning_step_evidence.jsonl，不将程序自洽等同自然语言语义证明。全部原数据的value、方向与主体没有回写。

空合计改成无生效直接项→0；winner_id改为报价/最高价/平局优先级解释，第二价保留并列值；没有将自身估值当支付额。T1只算必要生效条件的依赖，显式排除其他主体及helper，保留有效零项；T2限指定项依赖；T3解释内部金额分支与规则生效、固定快照、转移、保底整体替代、外部配捐及精确合计。非生效矩阵分支合并但保留完整编号。

检查V2推理中空表达式`： =`、winner_id及if/else程序分支残留均为0。原始question/claims中的内部表达式按要求保留，不能误当渲染缺陷。读者可在原文中查证各额外解释；没有加入经典博弈默认条款。

全库长度统计（实际同GGUF Tokenizer，不以字符代Token）：

```json
{json.dumps(summary,ensure_ascii=False,indent=2)}
```

V2并非保证更短，必要语义说明可增加长度。所有108条仍是确定性一致检查通过、独立自然语言语义审查PENDING。本轮没有把答案一致或用户报告的既有外部数值检查改记为V2语义通过。若人工发现语义歧义，应另建修订版本，保持V1/V2哈希及审查历史。
''')
    md('fewshot_label_limitation_report.md','''# 标签局限及后续设计（本轮不改标签）

accounting覆盖108/108，semantic_understanding、subject_rule_alignment、state_binding也各覆盖108/108，描述通用任务需求但没有库内区分力，不能直接支撑这些能力的差异化检索。override同时包括互斥条件分支与特殊规则覆盖，两者在合成语义上不同。addition公开词法命中“相加/覆盖限制”等通用快照说明会误报，且现有离线标签可能漏掉其他追加项，不能将结构关键词当激活Gold。

F3准备阶段可将通用accounting改为收益基数/列明资源计入/成本单扣/helper不重复/净收益与资源变化量等属性；将override分为行动分支互斥、单项替代、整体结算替代，区别局部条款与背景否定提及；将addition分为外部奖励、补助、配捐、跨主体转入（与外部来源分开），分别保存存在性、作用范围及原文span，未知则弃权。不得直接把离线精细标签提供给目标检索侧；先在新的公开开发文本上标注、验证抽取精度和召回，另封存新F3版本。

F4设计阶段可将能力标签细化为实际示范的对照关系：同名字段绑定、规则ID与主体错配防范、零额仍生效、条件零额与未触发区分、边界等号、覆盖不叠加、快照不回写、跨主体扣收配对、外部配捐来源、平局排序、报价/估值/支付区分、分数精确求和。每个细标签须有步骤及来源支持，并同时保留无该结构/未知标签，避免所有记录机械贴满。标签是正确能力示范，历史错误频数不是目标失败概率；诊断权重仍需独立模型配置和开发证据。

本轮所有rule_features、skill_tags、public_rule_features字节语义保持不变，F2结果、F3算法及混合权重不变，不实现F4、不读取目标题目Gold优化检索器。上述仅后续建议，没有用细标签重新选择示例。
''')
    inputs={p:[r['input_tokens'] for r in tokens['jobs'] if r['method']==p] for p in ('P0','P1','P2')}
    qid={r['sample_id']:{} for r in tokens['jobs']}
    for r in tokens['jobs']:qid[r['sample_id']][r['method']]=r
    deltas=[x['P2']['input_tokens']-x['P1']['input_tokens'] for x in qid.values()]
    history=read(ROOT/'results/enhancement_phase1_v1/formal_scored_rows.json');proxy=[]
    for s in dev:
        cells=[r['wall_seconds'] for r in history if r['method']=='B0' and r['game']==s['game_type'] and r['task']==s['task_type']]
        proxy.append(statistics.mean(cells))
    base=sum(proxy);timing={'P0_task_matched_seconds':base,'P1_P2_1_5x_to_2x_scenario_seconds':[base*4,base*5],'stress_3x_each_seconds':base*7,'not_prediction':True}
    dump('runtime_scenarios.json',timing)
    md('fewshot_pilot_readiness_report.md',f'''# V2示例形式预实验就绪核查（不执行）

设计保持36题、P0 Direct+Thinking无示例、P1两个问题及正确答案、P2相同示例与顺序加V2推理。仍用原始F2检索：36题实际共36条不同示例，全部v0，重点v2/v3语义修复多数未进入本次预实验；不能将本次结果推广为复杂结算示范效果。原pilot_plan.json及示例ID/顺序不改。P1呈现函数不包含推理，V2版本记录不会进入提示，P1内容与V1相同。P0/P1/P2相同Direct system、目标题面和原Schema/评分器，没有要求目标生成IR或账本。

新pilot_jobs_frozen.jsonl封存108份具体payload、示例顺序、seed20261222目标顺序与三行Latin方法顺序，execution enabled=false。P2改用V2推理是本轮明确版本变更；原V1文件及旧计划全部保留。人工审查36条实际入提示示例见fewshot_pilot_selected_examples_review.md和human_review_form.csv（全部PENDING）；九个重点渲染例另见representative_semantic_review.md。

模型沿用历史Qwen3:1.7b digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7，Q4_K_M，Ollama0.40.22便携库；GGUF完整SHA256核验通过。Thinking ON，temperature0.6/top_p0.95/top_k20/min_p0/seed20261216、CPU num_gpu0/num_thread8、上下文16384/联合输出8192、keep_alive30m，全部组一致。当前未启动Ollama推理服务，运行时版本和digest仍须在未来执行准入时再次核验，不能把磁盘准备当实时推理验证。

历史模板含末用户`/think`且没有预填`<think>`；旧V1分词是简化ChatML估计，本轮另存模板限定渲染的分词结果，未静默覆盖旧统计。六博弈历史P0 token计数与本轮专用模板渲染校准是否完全一致：{tokens['calibration_all_exact']}，逐条差异见tokenizer_measurements.json。若不完全一致，只将本轮计数视静态限定渲染的测量，加256 Token保守余量；不冒充真实Ollama prompt_eval_count。

| 方法 | 输入Token最小 | 中位 | 最大 |
| --- | --- | --- | --- |
'''+ '\n'.join(f'| {p} | {min(v)} | {statistics.median(v)} | {max(v)} |' for p,v in inputs.items())+f'''

P2−P1输入差：{min(deltas)}—{max(deltas)} Token，中位{statistics.median(deltas)}。不是等Token对照。全部108提示加8192输出帽及额外256输入余量仍不超过16384：{all(r['input_tokens']+8192+256<=16384 for r in tokens['jobs'])}。最大输入{tokens['max_input_tokens']}，未因长度静默替换示例。本次形式实验不采用F3共同候选对长度门；原F2只受同任务Top-2及上下文帽约束。

B/C沿用原36题及零模板ID/状态组/公开题面交集，且F2只使用公开文本，不载入C答案/轨迹。历史30/36规则高近重复和C模板已曝光局限保留，低近重复6题不称严格独立测试。本次目标变化0、F2选择变化0、标签变化0。

计划正常调用108；本阶段实际调用0、付费API0、余额GET0、训练0、4B0。未分配自动重试，未来工程失败应在请求边界停止并审计，不用错误答案补发。历史B0按同博弈同任务均值匹配36题，P0代理约{base/3600:.2f}小时；P1/P2各为该代理1.5—2倍时总约{base*4/3600:.2f}—{base*5/3600:.2f}小时，各3倍压力约{base*7/3600:.2f}小时。Few-shot真实解码时间未知，这些是假设情景而非准确预测或置信区间。

本轮只完成确定性表达优化与准备，V2自然语言独立语义审查和正式执行确认仍待完成。当前不启动108或后续384次检索对照。M2负结果及固定M2/消融暂缓保留，64记账控制继续未执行；该控制独立人工复核门不被本轮替代。
''')

if __name__=='__main__':main()
