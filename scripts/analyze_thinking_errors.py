"""Offline, read-only evidence analysis. Never imports a runner or model client.

Run with Python -X utf8 scripts/analyze_thinking_errors.py.
Annotations are single-agent observable-text assessments, not internal-mechanism labels.
"""
import ast
import csv
import hashlib
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.answer_protocol import score_one, loads, canonical

SRC = ROOT / 'results/lightweight_thinking_v1'
OUT = ROOT / 'results/thinking_error_analysis_v1'
CORE = ('identification', 'single', 'combined')
MODELS = ('qwen3_0.6b', 'qwen3_1.7b', 'qwen3_4b')
TAXONOMY = {
 'A1':'遗漏规则', 'A2':'引入不生效规则', 'A3':'规则含义错误', 'A4':'条件触发错误', 'A5':'边界比较错误',
 'A6':'任务记账口径错误：将列明初始资源排除或改报资源变化量',
 'B1':'收益归属主体错误', 'B2':'转移来源或目标错误', 'B3':'变量引用错误', 'B4':'初始或中间状态错误',
 'B5':'输入数值提取错误', 'B6':'编号与规则文本对齐错误',
 'C1':'依赖错误', 'C2':'顺序错误', 'C3':'互斥覆盖错误', 'C4':'重复计算', 'C5':'遗漏已识别收益项',
 'C6':'跨主体影响错误', 'C7':'状态传播错误', 'C8':'单项正确但组合错误',
 'D1':'基本算术错误', 'D2':'比例或分数运算错误', 'D3':'表达式正确而求值错误', 'D4':'精度错误',
 'E1':'协议不合规', 'E2':'答案不可提取', 'E3':'截断', 'E4':'可观察推理与最终答案不一致', 'E5':'其他工程异常',
 'U1':'缺少可观察证据', 'U2':'多种解释不可区分', 'U3':'参考不足'}

# Stable indexes refer to the sealed screening_scores.json; IDs and input hash
# are copied to annotation_register.json so these are never inferred by task-name heuristics.
# primary, secondary, confidence, observation, exact phrase anchor (empty => bounded tail).
NOTES = {
145:('A4',['A1'],'High','将全零报价解释为无胜者，遗漏胜者价值项','可能没有赢家'),
146:('A4',[],'High','读到平局优先级却最终采用全零无胜者解释','如果没有任何人胜出'),
149:('A4',['A2'],'High','已确定A胜出，却为未胜者B/C计入估值','B的净收益是valueB'),
152:('U1',[],'Low','Thinking为空；不能仅凭同类答案错误推断原因',''),
162:('B1',['A2'],'High','将A的成本及初始资源计入B的直接收益','R167 is about A'),
163:('B1',['B2'],'High','把B收到gift的规则金额解释成A的扣款','amount subtracted from A'),
166:('U2',['A2'],'Medium','早期算对配捐4，后期引入无编号支持的settlement与成本；首个分歧因果不唯一','settlement extensions'),
170:('B1',['A2'],'High','把B的同条件矩阵项R053并入A的规则集','R053的条件'),
173:('B3',[],'High','条件判断正确，却将R的数值绑定成P=3','P=3，可能代表R'),
175:('B5',[],'High','将实际aB=D读成C','aB="C"'),
178:('A1',[],'Medium','计算B=T=7后只排查A罚款，未纳入B罚款R087','B的收益是T=7'),
179:('B3',['E4'],'High','条件正确，未把收益变量T绑定为7；Thinking主张字符串T，最终输出1','Since T is a participant'),
181:('B5',['B1','A1','A2'],'High','最早将贡献cA/cB读取为初始资源13/15，后又混淆规则主体','cA=13'),
189:('B1',['A2','A1'],'Medium','把B公共分配项纳入A，同时将快照helper纳入最终收益','R195（B获得'),
190:('B4',['C5','E4'],'High','将base错误等同pool/2，遗漏基础资源成本奖励；末尾7/2与最终7也不一致','base_B应该是pool/2'),
194:('A6',['A1'],'Medium','明确识别初始资源条款却把它排除为初始处理','R129可能属于初始资源'),
195:('A6',[],'Medium','在B初始5与变化量0之间摇摆，最终排除初始资源','B\'s initial resource is 5'),
197:('A6',[],'High','读到eB=5但认为只是初始化而不计账','initial resource, which is already set'),
201:('A3',['B4'],'High','将再分配接收者集合误解为全部评测参与者集合','评测参与者是那些'),
202:('A6',['A2','A1'],'Medium','初始资源/中间量界限混淆并在未知base时假定分配生效','R050'),
205:('B5',[],'High','直接读取题把offer=0错读成13','offer值为13'),
209:('B3',[],'High','输入列出offer=0，后声称无数值并以pot=13替代offer','可能等于pot'),
213:('B3',['B1'],'High','将outsideA误引为outsideB，继而错误取负号','A的拒绝收益项为outsideB'),
215:('U2',['C3','B1'],'Medium','漏掉保底覆盖且混入A规则；无法唯一确定最早独立错误',''),
217:('A3',['A2'],'High','已确定胜者和价值项，却把price helper当作直接收益项','可能的规则包括R010、R104'),
221:('A4',['A2'],'High','知道A胜出，却给未胜者记估值','B的净收益是valueB'),
224:('A4',['A2'],'High','知道只有A胜出，仍给三人各自估值','只有A胜出'),
234:('B1',['A2'],'High','把A扣款条款解释为直接作用B','R135是直接作用于B'),
235:('B1',['B2'],'High','用A扣款回答B接收条款','因为A需要扣除gift'),
238:('A3',['C5'],'High','正确列出gift=2和配捐4，却因不需要接受而排除gift','B收到gift不需要接受'),
242:('B1',['A2'],'High','将B规则R053认作A规则','R101和R053都是直接作用于A'),
245:('B6',[],'High','把基础矩阵R148改述为合作奖励条款','B获得合作奖励bonus'),
250:('B3',[],'High','行动判断正确但将S=2绑定成5','S=5'),
251:('B3',[],'High','承认T=7仍认为规则未指定数值而返回0','since T is 7'),
253:('B1',['A1','A2'],'High','将A分配R135当成B，并将B成本/资源排除','R163和R135'),
259:('B5',[],'High','将cB=0改读为eB=15','cB的值是15'),
261:('A3',['A1','A2'],'High','将base helper直接计入而排除原子资源/成本项','R179可能直接计入A'),
262:('A3',['B4'],'High','先将接收者集合误读成全部评测参与者，再将base错设为初始资源','评测参与者是那些满足特定条件'),
266:('A4',['A1'],'High','把无条件初始资源条款附加sent非零条件','当前sent是0，所以可能不适用'),
273:('B5',['B4','C5'],'High','前面列出eA=13，计算时读为3；后漏掉其他基础项','eA=3'),
274:('B1',['A1'],'High','将A接收returned的R120列为B的基础收益；并遗漏资源奖励','R030和R120是基础阶段，涉及B'),
278:('B3',[],'High','声称offer未指定，转而给B整个pot','If the pot is the amount B gets'),
287:('B5',['B1','C3'],'High','声称状态未给offer/minimum，错选A条款并漏保底','其他如minimum、offer等值没有直接给出'),
299:('B6',['B1'],'High','把B扣款R048错读成A扣款文本','从A收益中扣除自己的bidA'),
301:('A6',['A1'],'High','将明确编号初始资源当背景排除','R035是初始资源的设定'),
306:('B1',['A2'],'Medium','将A扣款R135也列入B',''),
328:('A6',[],'High','正确读eB=15，但认为初始化不产生记账项','不产生实际的扣减项'),
338:('A6',['A1'],'Medium','排除A的初始资源条款',''),
339:('A6',[],'High','仅汇总资源变化，未计列明初始资源','A的净收益 = (returned) - (sent)'),
340:('B6',['B1'],'High','R169实际为A扣款，却读成B获得m*sent','R169的规则文本是'),
341:('A6',[],'High','将初始资源条款解释为无记账变动',''),
344:('A3',[],'High','把成本另扣误解为初始资源项本身取负','记账金额是-eA'),
345:('A6',[],'High','算对最终资源13/13，额外减去初始资源改报0/8','净收益是13-5=8'),
346:('B1',['A2','A1'],'High','把A收到returned条款作为B的第二次扣款；另漏初始资源','R120：基础阶段：A获得B返还'),
373:('A6',['A1'],'High','认为初始资源非直接交易条款','R035是初始资源'),
375:('A6',[],'High','算对资源11/2后改报变化量-2/2','净收益计算为最终资源减初始资源'),
378:('B1',['A2'],'High','把A扣款条款R135纳入B的直接收益',''),
379:('B1',['B2'],'High','区分出B接收和A扣款后仍用A扣款回答','问题要求R065的记账金额指A的扣减项'),
398:('E4',[],'High','Thinking末尾及正确资源绑定均为13/15，最终B写为13','所以最终答案是A:13，B:15'),
400:('A6',[],'High','eB=15却因cB=0而认为该资源项不产生记账','该规则本身不产生实际扣减项'),
405:('E3',['E1','E2'],'High','达到8192输出帽，最终content为空；不据未完成思考归因语义',''),
410:('A4',['A1'],'High','将初始资源条款误加无转出则不触发的条件','R129未触发（无转出）'),
413:('A6',[],'High','将初始化解释成当前无动态记账','不再触发动态记账'),
416:('A6',[],'High','将初始资源解释为不产生记账变化','不产生实际记账金额变化'),
418:('E3',['E1','E2'],'High','达到8192输出帽且最终答案为空',''),
}
NOTES_06 = {
59:('A3',[],'High','读取tax_den的任务被改作收益计算；已知tax_den=3仍输出0','tax_den是3'),
68:('B5',[],'High','实际accept=false却读成true','accept为true'),
113:('E4',[],'High','Thinking明确得到主体B，最终content却返回A','最终，将答案设置为B'),
}

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def jl(p): return [json.loads(l) for l in p.read_text(encoding='utf-8').splitlines() if l.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def rel(p): return p.relative_to(ROOT).as_posix()
def dump(n,x): (OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def md(n,s): (OUT/n).write_text(s+'\n',encoding='utf-8')
def avg(xs): return statistics.mean(xs) if xs else None
def table(head,rows): return '\n'.join(['| '+' | '.join(head)+' |','| '+' | '.join(['---']*len(head))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
def count(rs):
    n=len(rs); c=sum(r['semantic_correct'] for r in rs)
    return {'correct':c,'incorrect':n-c,'n':n,'accuracy':c/n if n else None}
def pair(a,b):
    ids=sorted(set(a)&set(b));return {'n':len(ids),'both_correct':sum(a[i] and b[i] for i in ids),'direct_wrong_step_correct':sum(not a[i] and b[i] for i in ids),'direct_correct_step_wrong':sum(a[i] and not b[i] for i in ids),'both_wrong':sum(not a[i] and not b[i] for i in ids),'sample_ids':ids}
def main():
    OUT.mkdir(exist_ok=True)
    inputs = [p for p in SRC.rglob('*') if p.is_file() and (p.suffix in ('.json','.jsonl','.csv'))]
    # All previous raw evidence + scored artefacts are hashed before and after.
    extra=[ROOT/'results/benchmark_documentation_v1/statistics.json',ROOT/'src/answer_protocol.py',ROOT/'src/lightweight_ir.py',ROOT/'src/runtime.py',ROOT/'scripts/analyze_lightweight_screening_thinking.py']
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    frozen={}
    for key in ('public_artifact_sha256','inference_source_hashes','scoring_source_hashes'):
        frozen.update(freeze[key])
    assert all(sha(ROOT/p)==h for p,h in frozen.items()),'Public frozen hash mismatch'
    prior_reports=[ROOT/'docs'/n for n in ('primary_model_selection.md','algorithm_design_evidence.md','capability_decoupling_report.md','local_vs_global_translation_report.md','lightweight_model_screening_report.md','lightweight_error_analysis.md')]
    inputs+=extra+[ROOT/p for p in frozen]+prior_reports; before={rel(p):sha(p) for p in inputs}
    ss={s['sample_id']:s for s in jl(SRC/'screening_public.jsonl')}
    instances={s['sample_id']:s for s in jl(SRC/'instances_public.jsonl')}
    gold=read(SRC/'diagnostic_inputs/evaluation_gold.json')
    assert sha(SRC/'screening_scores.json')=='7ba1611d61f32251a905ab2fb6952de95098d28ed435e100b1065b01000c37d8','Annotation index source changed'
    scores=read(SRC/'screening_scores.json'); assert len(scores)==432
    meta={x['template_id']:x for x in read(extra[0])['templates']}
    attrs=[]; enriched=[]; register=[]; seen=set(); score_checks=0
    for idx,r in enumerate(scores):
        s=ss[r['sample_id']]; raw=read(ROOT/r['raw_path']); msg=raw['response']['message']; thinking=msg.get('thinking','');content=msg.get('content','')
        payload=json.loads(raw['payload']['messages'][1]['content'])
        assert payload['game_state']==s['game_state'] and payload['natural_language_rules']==s['natural_language_rules']
        assert raw['payload']['think'] is True
        score=score_one(s,content,gold[s['sample_id']]['answer']);assert all(score[k]==r[k] for k in score)
        score_checks+=1
        key=(r['model'],r['method'],r['sample_id']); assert key not in seen;seen.add(key)
        row=dict(r,rule_count=len(s['natural_language_rules']),depth=meta[s['rule_template_id']]['depth'],interactions=meta[s['rule_template_id']]['interactions'],
          state_group_id=s['group_id'],thinking_characters=len(thinking),content_characters=len(content),
          thinking_tokens=None,thinking_token_status='NA: eval_count combines thinking and final; no separate tokenizer measurement',
          total_output_tokens=raw['response']['eval_count'],num_predict=raw['payload']['options']['num_predict'],
          cap_reached=raw['response']['done_reason']=='length' or raw['response']['eval_count']>=raw['payload']['options']['num_predict'])
        enriched.append(row)
        err=not r['semantic_correct']; note=NOTES.get(idx,NOTES_06.get(idx))
        if r['model']!='qwen3_0.6b' and err: assert note is not None,idx
        if note:
            primary,secondary,confidence,observation,anchor=note
            register.append({'score_index':idx,'model':r['model'],'method':r['method'],'sample_id':r['sample_id'],'note':note})
        elif err:
            primary,secondary,confidence,observation,anchor='U1',[],'Low','0.6B仅统计及有限代表案例；未完成逐题语义归因，不能将此标签解释成原始文本缺失',''
        else: primary,secondary,confidence,observation,anchor=None,[],None,'最终答案与参考一致；不据此声称全部中间推理正确',''
        # Anchor may also appear in final explanation; exact offsets always specify the field.
        field='thinking';source=thinking
        if anchor and anchor not in source and anchor in content:field='content';source=content
        pos=source.find(anchor) if anchor else max(0,len(source)-450)
        if pos<0:
            # retain assessment but explicitly lower confidence when no literal anchor was located
            pos=max(0,len(source)-450); confidence='Medium' if confidence=='High' else confidence
        start=max(0,pos-120);end=min(len(source),pos+max(450,len(anchor)))
        excerpt=source[start:end]
        try: final=loads(content).get('answer')
        except (ValueError,TypeError,AttributeError):final=None
        d=gold[s['sample_id']]
        a={'question_id':s['sample_id'],'state_group_id':s['group_id'],'template_id':s['rule_template_id'],
           'game_type':s['game_type'],'task_type':s['task_type'],'model':r['model'],'prompting_method':r['method'],
           'semantic_correct':r['semantic_correct'],'protocol_valid':r['protocol_valid'],'analysis_scope':'error' if err else 'correct_control',
           'annotation_status':'single_agent_evidence_review' if note else 'outcome_and_reference_check' if not err else 'not_deeply_reviewed_0.6B',
           'public_reference':{'path':rel(SRC/'screening_public.jsonl'),'sample_id':s['sample_id']},
           'public_rules':s['natural_language_rules'],'game_state':s['game_state'],'question':s['question'],
           'gold_answer':d['answer'],'model_final_answer':final,'final_content':content,
           'observable_reasoning_summary':observation,'earliest_observable_error':observation if err else None,
           'earliest_error_scope':'earliest supported divergence in reviewed observable text; not a causal internal trace',
           'primary_error':primary,'secondary_errors':secondary,'independent_errors':[primary] if err else [],
           'propagation':'secondary labels describe consequences/co-observations; independent secondary cause not established',
           'confidence':confidence,'thinking_evidence':{'field':field,'start_character':start,'end_character':end,'text':excerpt},
           'thinking_head':thinking[:450],'thinking_tail':thinking[-450:],
           'thinking_full_reference':r['raw_path']+'#/response/message/thinking',
           'reference_calculation':d.get('rule_calculations',[]),'reference_event_trace':d.get('event_trace',[]),
           'reference_final_payoffs':d.get('final_payoffs'),'reference_explanation':d.get('explanation'),
           'reference_path':rel(SRC/'diagnostic_inputs/evaluation_gold.json')+'#/'+s['sample_id'],
           'raw_path':r['raw_path'],'raw_sha256':sha(ROOT/r['raw_path']),
           'possible_mechanisms':mechanisms(primary),'mechanism_basis':'候选与可观察标签对应；未验证可修复性；U类不计潜在覆盖',
           'thinking_characters':len(thinking),'content_characters':len(content),'thinking_tokens':None,
           'total_output_tokens':row['total_output_tokens'],'wall_seconds':r['wall_seconds'],'cap_reached':row['cap_reached']}
        attrs.append(a)
    dump('annotation_register.json',{'source_scores_sha256':sha(SRC/'screening_scores.json'),'notes':register,'taxonomy':TAXONOMY})
    (OUT/'thinking_error_attribution.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in attrs),encoding='utf-8')
    dump('response_metrics.json',enriched)
    summary=[]
    for m in MODELS:
      for method in ('direct','step_by_step'):
        rs=[r for r in enriched if r['model']==m and r['method']==method]
        for dim in ('all','task','game','rule_count','depth','interactions','protocol_valid','cap_reached'):
          values=['all'] if dim=='all' else sorted(set(v for r in rs for v in (r[dim] if dim=='interactions' else [r[dim]])),key=str)
          for v in values:
            sub=[r for r in rs if dim=='all' or v in r[dim] if dim=='interactions'] if dim=='interactions' else [r for r in rs if dim=='all' or r[dim]==v]
            summary.append({'model':m,'method':method,'dimension':dim,'value':v,**count(sub),'exploratory':True,
              'small_group_n_lt_10':len(sub)<10,'sample_ids':[r['sample_id'] for r in sub],
              'mean_thinking_characters':avg([r['thinking_characters'] for r in sub]),'mean_content_characters':avg([r['content_characters'] for r in sub]),
              'thinking_tokens':None,'mean_total_output_tokens':avg([r['total_output_tokens'] for r in sub]),'mean_wall_seconds':avg([r['wall_seconds'] for r in sub]),
              'cap_count':sum(r['cap_reached'] for r in sub)})
        errors=[a for a in attrs if a['model']==m and a['prompting_method']==method and not a['semantic_correct']]
        for dim in ('primary_error','multilabel_error'):
          for label in TAXONOMY:
            sub=[a for a in errors if a['primary_error']==label or dim=='multilabel_error' and label in a['secondary_errors']]
            summary.append({'model':m,'method':method,'dimension':dim,'value':label,'correct':None,'incorrect':len(sub),'n':len(errors),'accuracy':None,'error_fraction':len(sub)/len(errors) if errors else None,'sample_ids':[a['question_id'] for a in sub],'exploratory':True})
        for task in ('identification','single','combined','condition','subject','binding'):
          te=[a for a in errors if a['task_type']==task]
          for label in TAXONOMY:
            for multilabel in (False,True):
              sub=[a for a in te if a['primary_error']==label or multilabel and label in a['secondary_errors']]
              summary.append({'model':m,'method':method,'task':task,'dimension':'multilabel_error_by_task' if multilabel else 'primary_error_by_task','value':label,'incorrect':len(sub),'n':len(te),'error_fraction':len(sub)/len(te) if te else None,'sample_ids':[a['question_id'] for a in sub],'exploratory':True})
    fields=list(dict.fromkeys(k for r in summary for k in r))
    with (OUT/'thinking_error_summary.csv').open('w',encoding='utf-8-sig',newline='') as f:
      w=csv.DictWriter(f,fields);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in summary)
    paired={};transitions=[]
    for m in MODELS:
      for scope in ('all','core'):
        maps={method:{r['sample_id']:r['semantic_correct'] for r in enriched if r['model']==m and r['method']==method and (scope=='all' or r['task'] in CORE)} for method in ('direct','step_by_step')}
        paired[m+'/'+scope]=pair(maps['direct'],maps['step_by_step'])
      for sid in ss:
        a,b=[next(x for x in attrs if x['model']==m and x['prompting_method']==method and x['question_id']==sid) for method in ('direct','step_by_step')]
        transitions.append({'model':m,'sample_id':sid,'task':a['task_type'],'direct_correct':a['semantic_correct'],'step_correct':b['semantic_correct'],'direct_error':a['primary_error'],'step_error':b['primary_error'],'direct_raw':a['raw_path'],'step_raw':b['raw_path']})
    dump('paired_results.json',paired);dump('paired_error_transitions.json',transitions)
    scale=[]
    for method in ('direct','step_by_step'):
      for sid in ss:
        small=next(a for a in attrs if a['model']==MODELS[1] and a['prompting_method']==method and a['question_id']==sid)
        large=next(a for a in attrs if a['model']==MODELS[2] and a['prompting_method']==method and a['question_id']==sid)
        scale.append({'sample_id':sid,'method':method,'task':ss[sid]['task_type'],'small_correct':small['semantic_correct'],'large_correct':large['semantic_correct'],
          'small_primary':small['primary_error'],'large_primary':large['primary_error'],'small_raw':small['raw_path'],'large_raw':large['raw_path']})
    dump('cross_scale_pairs.json',scale)
    # Match group AND canonical public rules/state/participants: wording alone is insufficient.
    strict=[]
    for m in MODELS[1:]:
      for method in ('direct','step_by_step'):
        groups=defaultdict(list)
        for s in ss.values():
          signature=json.dumps([s['group_id'],s['natural_language_rules'],s['game_state'],s['participants']],sort_keys=True,ensure_ascii=False)
          groups[signature].append(s)
        amap={a['question_id']:a for a in attrs if a['model']==m and a['prompting_method']==method}
        for group in groups.values():
          combined=[s for s in group if s['task_type']=='combined']
          for c in combined:
            for b in group:
              if b['task_type']=='combined':continue
              strict.append({'model':m,'method':method,'group_id':c['group_id'],'basic_id':b['sample_id'],'basic_task':b['task_type'],'combined_id':c['sample_id'],
                'basic_correct':amap[b['sample_id']]['semantic_correct'],'combined_correct':amap[c['sample_id']]['semantic_correct'],
                'rules_state_identical':True,'limited_target':True,'interpretation':'one selected subtask; does not establish all payoff components correct'})
    dump('strict_task_pairs.json',strict)
    # Budget associations: medians are descriptive, not causal or independent observations.
    association=[]
    for m in MODELS:
      for method in ('direct','step_by_step'):
        for correct in (True,False):
          sub=[r for r in enriched if r['model']==m and r['method']==method and r['semantic_correct']==correct]
          association.append({'model':m,'method':method,'correct':correct,'n':len(sub),**{k:statistics.median([r[k] for r in sub]) for k in ('thinking_characters','content_characters','total_output_tokens','wall_seconds')}})
    dump('length_time_associations.json',association)
    ir=ir_analysis(instances,gold)
    reports(enriched,attrs,paired,strict,transitions,ir,association)
    assert before=={rel(p):sha(p) for p in inputs},'Existing inputs changed'
    # Validate all excerpts and denominators, including correct controls.
    for a in attrs:
      msg=read(ROOT/a['raw_path'])['response']['message'];e=a['thinking_evidence'];assert msg.get(e['field'],'')[e['start_character']:e['end_character']]==e['text']
    assert len(attrs)==432 and len(seen)==432 and sum(x['model']!='qwen3_0.6b' for x in register)==65
    dump('verification.json',{'existing_input_hashes_unchanged':True,'input_file_count':len(before),'rescored_identical':score_checks,
      'attribution_records':len(attrs),'reviewed_1_7_and_4_errors':65,'reviewed_0_6_examples':3,'exact_excerpt_checks':432,'public_frozen_hash_checks':len(frozen),
      'model_calls':0,'balance_GET':0,'network_requests':0,'independent_annotators':1,'thinking_token_counts_available':False})
    outputs={rel(p):sha(p) for p in OUT.iterdir() if p.is_file() and p.name!='analysis_manifest.json'}
    dump('analysis_manifest.json',{'version':'1.0','date':'2026-12-21','source_scope':'72 development questions x 3 models x 2 prompts; 24 diagnostic groups; no formal private_gold opened',
      'inputs_sha256':before,'outputs_sha256':outputs,'script':rel(Path(__file__).resolve()),'script_sha256':sha(Path(__file__).resolve()),
      'reproduce':'Python -X utf8 scripts/analyze_thinking_errors.py (offline; writes only new analysis directory)',
      'denominators':{'screening_responses':432,'questions':72,'core_questions_per_setting':36,'deep_model_errors':65,'IR_instances_per_model_mode':24},
      'statistics':'semantic correctness retains frozen scorer; errors/primary and multilabel denominators separated; interaction tags overlap; all exploratory; no causal effect estimates',
      'gold_boundary':'only existing development diagnostic_inputs/evaluation_gold.json; analytical exports contain answers, never inference/retrieval inputs',
      'annotation':'single-agent observable evidence; no inter-rater reliability claimed; 0.6B U1 includes unreviewed samples',
      'limitations':['Separate Thinking tokens unavailable; eval_count is joint output','Selected E2 checks are not whole-task understanding','No final independent test','Primary order is evidence order, not verified internal causality'],
      'calls':{'model':0,'paid_API':0,'balance_GET':0}})
    print(json.dumps({'output':str(OUT),'records':len(attrs),'verification':'passed'},ensure_ascii=False))

def mechanisms(label):
    if label is None or label.startswith('U'):return []
    if label.startswith('D'):return ['M3_detection_candidate']
    if label in ('E1','E2','E3'):return ['budget_and_output_diagnostic']
    if label=='E4':return ['M2_final_consistency','M3_detection_candidate']
    return ['M1_targeted_example','M2_rule_structure_guidance']

def ir_analysis(instances,gold):
    from scripts.analyze_lightweight_screening_thinking import rule_metrics
    from src.lightweight_ir import reads
    cells=read(SRC/'translation_scores.json'); rules=read(SRC/'rule_conversion_scores.json');dec=read(SRC/'decoupling_scores.json')
    detailed=[]
    for c in cells:
      s=instances[c['sample_id']];mode=c['condition'];gid=s['group_id']; paths=sorted((SRC/'raw/decoupling'/c['model']).glob(mode+'__'+gid+('*.json' if mode=='local' else '.json')))
      invalid_literals=[];pred_rules=[];parse_errors=[]
      for p in paths:
        try:doc=loads(read(p)['response']['message']['content']);pred_rules+=doc['rules']
        except (ValueError,KeyError,TypeError) as e:parse_errors.append({'path':rel(p),'error':type(e).__name__});continue
        for r in doc['rules']:
          for f in ('condition','expression'):
            try:
              tree=ast.parse(r[f],mode='eval')
              for node in ast.walk(tree):
                if isinstance(node,ast.Constant) and type(node.value) not in (str,int,bool):invalid_literals.append({'path':rel(p),'rule':r['id'],'field':f,'expression':r[f],'literal_type':type(node.value).__name__})
            except (SyntaxError,KeyError,TypeError):pass
      rm=[r for r in rules if all(r[k]==c[k] for k in ('model','sample_id','condition'))]
      # No-behavior-test cases must not be silently called uncovered or semantically false.
      expected={r['id'] for r in gold[c['sample_id']]['oracle_ir']['rules']}; emitted=[r.get('id') for r in pred_rules if isinstance(r,dict)]
      known=set(s['game_state'])|{'r_'+str(r.get('id')) for r in pred_rules if isinstance(r,dict)}
      undefined=[]
      for r in pred_rules:
        try:
          missing=(reads(r['condition'])|reads(r['expression']))-known
          if missing:undefined.append({'rule_id':r['id'],'unknown_names':sorted(missing),'condition':r['condition'],'expression':r['expression']})
        except (SyntaxError,KeyError,TypeError):pass
      row=dict(c,raw_paths=[rel(p) for p in paths],literal_interface_violations=invalid_literals,json_parse_errors=parse_errors,
        undefined_identifiers=undefined,expected_ir=gold[c['sample_id']]['oracle_ir'],predicted_rules=pred_rules,
        raw_cap_count=sum(read(p)['response'].get('done_reason')=='length' for p in paths),
        expected_rule_ids=sorted(expected),emitted_rule_ids=emitted,missing_rule_ids=sorted(expected-set(emitted)),
        coverage_evaluable=bool(pred_rules),behavior_check_unit='finite probes in correct Oracle intermediate environment',
        rule_checks=rm,reference_path=rel(SRC/'diagnostic_inputs/evaluation_gold.json')+'#/'+c['sample_id'])
      detailed.append(row)
    aggregate=[]
    for m in MODELS[1:]:
      for mode in ('global','local'):
        sub=[r for r in detailed if r['model']==m and r['condition']==mode];rr=[x for r in sub for x in r['rule_checks']]
        aggregate.append({'model':m,'mode':mode,'n':len(sub),'structure_valid':sum(r['structure_success'] for r in sub),'executable':sum(r['execution_success'] for r in sub),'correct':sum(r['semantic_correct'] for r in sub),
          'executable_wrong':sum(r['execution_success'] and not r['semantic_correct'] for r in sub),'literal_interface_instances':sum(bool(r['literal_interface_violations']) for r in sub),
          'undefined_identifier_instances':sum(bool(r['undefined_identifiers']) for r in sub),'truncated_raw_calls':sum(r['raw_cap_count'] for r in sub),
          'executor_errors':dict(Counter(r['error'] for r in sub if r['error'])),'raw_calls':sum(r['calls'] for r in sub),
          'rule_check_denominator':len(rr),'rule_check_missing':sum(not r['present'] for r in rr),
          'present_rule_count':sum(r['present'] for r in rr),
          **{k+'_fail_present':sum(r['present'] and not r[k] for r in rr) for k in ('subject_correct','condition_behavior_pass','expression_behavior_pass','variable_reads_match','dependency_reads_match')}})
    dump('ir_failure_evidence.json',detailed);dump('ir_failure_summary.json',aggregate)
    targets=read(SRC/'local_targets.json'); e2=[]
    for m in MODELS[1:]:
      for sid,s in instances.items():
        p=SRC/'raw/decoupling'/m/('E2__'+s['group_id']+'.json'); raw=read(p)
        try: doc=loads(raw['response']['message']['content'])
        except (ValueError,TypeError):doc={}
        metrics=[r for r in rule_metrics(doc,s,gold[sid]) if r['id']==targets[sid]]
        e2.append({'model':m,'sample_id':sid,'target_rule':targets[sid],'raw':rel(p),'predicted':doc,
          'expected_rule':next(r for r in gold[sid]['oracle_ir']['rules'] if r['id']==targets[sid]),
          'finite_checks':metrics,'truncated':raw['response'].get('done_reason')=='length',
          'note':'six checks include read-set equality; failure does not uniquely identify misunderstanding'})
    dump('e2_target_evidence.json',e2)
    dump('decoupling_mapping.json',{'definitions':{'E1':'natural language all-participant payoff','E2':'one selected rule; six finite checks, not payoff EM','E3':'global IR generation; same raw as E5_global','E4':'Oracle correct IR model execution','E5':'predicted IR deterministic execution','E6':'shared 24 correct IR executor Oracle cases'},
      'screening_overlap_ids':sorted(set(instances)&{s['sample_id'] for s in jl(SRC/'screening_public.jsonl')}),
      'scores':dec,'existing_paired_effects':read(SRC/'paired_effects.json'),'E6_unique_n':24,'E6_correct':24})
    return {'aggregate':aggregate,'details':detailed,'dec':dec}

def reports(rows,attrs,paired,strict,transitions,ir,associations):
    common='本报告为2026-12-21单Agent离线开发集分析；无新模型、付费API或余额GET。原始响应、冻结评分器和Benchmark均未修改。Thinking是可观察生成文本，不等同真实内部机制；标签非因果证明。全部分组均为探索性，n<10特别标记；同模板、状态和提示并非独立样本。分析产物包含Gold，禁止作为未来推理输入或检索库。'
    performance=[]
    for m in MODELS:
      for method in ('direct','step_by_step'):
        rs=[r for r in rows if r['model']==m and r['method']==method];c=count(rs);core=count([r for r in rs if r['task'] in CORE]);basic=count([r for r in rs if r['task'] not in CORE])
        performance.append([m,method,f"{c['correct']}/{c['n']}",f"{core['correct']}/{core['n']} ({core['accuracy']:.2%})",f"{basic['correct']}/{basic['n']}",sum(r['protocol_valid'] for r in rs),sum(r['cap_reached'] for r in rs),round(avg([r['wall_seconds'] for r in rs]),2)])
    pt=table(['模型','提示','总体正确/n','核心正确/n及Macro','基础正确/n','协议正确/72','达到帽/72','均秒/题'],performance)
    tasktab=table(['模型','提示','任务','正确','错误','n','准确率'],[[m,me,t,*count([r for r in rows if r['model']==m and r['method']==me and r['task']==t]).values()] for m in MODELS for me in ('direct','step_by_step') for t in ('identification','single','combined','condition','subject','binding')])
    error_tables=[]
    for m in MODELS[1:]:
      for method in ('direct','step_by_step'):
        es=[a for a in attrs if a['model']==m and a['prompting_method']==method and not a['semantic_correct']]
        for k,v in Counter(a['primary_error'] for a in es).most_common():error_tables.append([m,method,k,TAXONOMY[k],v,len(es),f'{v/len(es):.1%}'])
    et=table(['模型','提示','主标签','含义','计数','错误分母','占比'],error_tables)
    pairs_table=table(['模型/范围','双对','错转对','对转错','双错','n'],[[k,*[v[x] for x in ('both_correct','direct_wrong_step_correct','direct_correct_step_wrong','both_wrong','n')]] for k,v in paired.items()])
    budgets=table(['模型','提示','结果正确','n','Thinking字数中位','最终字数中位','总输出Token中位','墙钟秒中位'],[[a['model'],a['method'],a['correct'],a['n'],a['thinking_characters'],a['content_characters'],a['total_output_tokens'],round(a['wall_seconds'],2)] for a in associations])
    ranking=Counter(a['primary_error'] for a in attrs if a['model']=='qwen3_1.7b' and not a['semantic_correct'])
    ranktable=table(['主类别','计数/43','含义'],[[k,f'{v}/43',TAXONOMY[k]] for k,v in ranking.most_common()])
    corrected=Counter(t['direct_error'] for t in transitions if t['model']=='qwen3_1.7b' and not t['direct_correct'] and t['step_correct'])
    introduced=Counter(t['step_error'] for t in transitions if t['model']=='qwen3_1.7b' and t['direct_correct'] and not t['step_correct'])
    pure=[a for a in attrs if a['model']=='qwen3_1.7b' and a['primary_error'] and a['primary_error'].startswith('D')]
    profile={}
    for m in MODELS[1:]:
      sub=[a for a in attrs if a['model']==m];errs=[a for a in sub if not a['semantic_correct']]
      profile[m]={'scope':'finite development panel; not stable model trait','n_responses':len(sub),'n_errors':len(errs),
       'primary_counts':dict(Counter(a['primary_error'] for a in errs)),
       'strengths':['基础条件/主体/字段读取的总体表现较高，逐项计数见summary；正确终答不证明推理全部正确'],
       'weaknesses':['目标规则与主体对齐','列明初始资源与净收益口径','综合输入绑定与快照构建'] if m==MODELS[1] else ['初始资源记账口径仍可失败','转移与编号对齐仍有错','长输出截断及终答一致性'],
       'uncertain':['纯算术错误总体发生率','完整单项正确→组合错误的因果链','跨模板泛化及方法实际收益'],
       'evidence_ids':{k:[{'id':a['question_id'],'method':a['prompting_method'],'raw':a['raw_path']} for a in errs if a['primary_error']==k] for k in set(a['primary_error'] for a in errs)},
       'structure_statistics':'thinking_error_summary.csv: interactions and depth; overlapping tags, no isolated structure effect',
       'task_counts':{me:{t:count([r for r in rows if r['model']==m and r['method']==me and r['task']==t]) for t in ('identification','single','combined','condition','subject','binding')} for me in ('direct','step_by_step')},'paired':paired[m+'/all'],'recommended_modules':['M2','M1'],'calculator':'not supported as main bottleneck remedy'}
    dump('thinking_capability_profile.json',profile)
    md('thinking_error_analysis_report.md','# Thinking细粒度错误分析\n\n'+common+'\n\n'+pt+'\n\n核心三任务各12题，因此此处36题Micro等于三任务Macro。T1=identification、T2=single、T3=combined。详细六游戏、规则数、依赖深度、交互标签及长度/时间/协议分层均在thinking_error_summary.csv，逐响应在response_metrics.json。交互类型使用既有公开模板元数据，仅作分析标签；不作为未来测试检索输入。\n\n'+tasktab+'\n\n## 归因口径\n\n新增A6区分任务记账定义，避免把初始资源遗漏全记成组合错误；新增B6记录明确的规则ID—文本错配。未将数学表达式构造错误计作纯算术。主要标签优先最早有证据的分歧，次要标签可能为传播或共现，不能相加为独立错误数。65份1.7B/4B错误均有单Agent证据评阅记录，正确响应另保留终答/参考检查，不声称全量正确思考过程经人工逐步证明。0.6B错误默认U1包含未深审，不可与重点模型Unknown比例比较。\n\n'+et+'\n\n## 1.7B能力瓶颈\n\n三个可操作方向为：（1）目标规则、主体与输入字段对齐；（2）明确编号记账项及初始资源/变化量口径；（3）综合任务的有效项筛选与base构建。它们是本批可观察证据支持的工作画像，不是三个已统计独立的潜在能力因子。原子主标签频数如下。\n\n'+ranktable+'\n\n## Direct/Stepwise配对\n\n'+pairs_table+f'\n\n1.7B错转对的原主要标签：{dict(corrected)}；新引入错误标签：{dict(introduced)}。这些是同题终答转移与文本差异，不证明Stepwise针对某类错误的稳定因果疗效。两组都开启原生Thinking，Direct不是无CoT。错转对/对转错的每个ID、两侧raw路径见paired_error_transitions.json。\n\n## 长度与预算\n\n'+budgets+'\n\nThinking单独Token数缺失，记NA；eval_count是Thinking及最终输出合计，不能冒充思考Token数。保留各自字符数，未另加载Tokenizer。4B Stepwise两份最终content为空且达到8192帽，不能把其长思考当已完成语义错误。较长错误输出仅为相关观察，任务难度、模型与提示混杂，不能称长思考导致错误或多给Token会修复。\n\n## 最终九问\n\n1. 主要三个瓶颈见上述工作画像，原子频数与证据ID同时公开。\n2. 主体错配、字段误读、初始资源误排、终答不一致有直接文本证据；依赖/执行顺序是主因、动态Few-shot能修复等仍是假设。\n3. 严格配对数量与限制见thinking_local_global_reasoning_report.md；不支持“所有单项都会但组合不会”的强结论。\n4. Stepwise修复及引入类别见配对表；未验证重复计算或过度推理的总体因果效应。\n5. 本轮1.7B确证纯D类主错误为'+str(len(pure))+'/43；这是保守已确认下界，不是不存在纯算术错误的证明。证据不足以支持主路径计算器。\n6. 完整IR引入语法/接口限制、编号和变量对齐、规则遗漏及可执行语义错，详见IR报告。\n7. 优先验证M2短提示：无检索库与示例质量混杂，成本小；M1作同预算对照。此为可行性优先级，不是已知效果排序。\n8. 暂搁完整IR、全量账本、多轮修复及普遍计算器；缺同预算正收益和可靠修复证据。\n9. 下一轮最小实验先验证“公开规则锚定、记账定义和字段绑定的简短检查能减少这些错误且不损害正确题”，方案在enhancement_method_evidence_report.md；本轮不执行。')
    pairtab=table(['模型','提示','基础任务','严格配对数','基础对综合错','基础对综合对'],[[m,me,t,len(z),sum(x['basic_correct'] and not x['combined_correct'] for x in z),sum(x['basic_correct'] and x['combined_correct'] for x in z)] for m in MODELS[1:] for me in ('direct','step_by_step') for t in ('identification','single','condition','subject','binding') if (z:=[x for x in strict if x['model']==m and x['method']==me and x['basic_task']==t])])
    md('thinking_local_global_reasoning_report.md','# 基础与组合能力的证据边界\n\n'+common+'\n\n'+pairtab+'\n\n严格配对键同时要求group、规则列表、状态、参与者一致。完整ID及两侧结果在strict_task_pairs.json；未匹配的题绝不跨状态拼接。每一配对仍只覆盖一个被问的字段、规则或命题，不能替代整题所有单项检查。\n\n直接支持：1.7B的prisoners_dilemma-v2-s1，Direct综合题正确选出B的T=7但漏罚款；Stepwise修复B=5，却把A的S=2改绑定成5。同组binding题可为独立读取的局部对照，仍不是所有中间步骤全对。auction-v0-s0中，条件命题可以正确判断A胜出，但Direct single却采用全零无胜者解释。\n\n文本级支持：dictator-v2-s1 Stepwise正确写出gift=2与配捐4，后因“不需要接受”误解而只保留4，属于语义筛选失败，不能叫2+4算术失败。4B public_goods-v1-s0 Stepwise思考末尾明确13/15，最终13/13，是终答一致性反例，不是组合能力不够的直接证据。\n\n反向证据：部分综合题正确但单项题错误，且最简单的初始资源单项仍失败；因此“基础能力全部充分、只剩组合瓶颈”被本批反例削弱。依赖、顺序、互斥、跨主体结构的频数见CSV，样本结构共现且模板有限，不能宣布综合失败主要由其中某个结构因果导致。\n\nE2对且E1错为两模型均0/24，无法支持局部转换成功但综合失败的普遍说法。E2是单规则IR六项检查，既不是T1也不是单项收益EM。E4错误到E6正确为1.7B 10/24、4B 1/24，支持正确IR条件下模型执行/聚合仍可能错，不等于纯算术错误。筛选与解耦重合ID见decoupling_mapping.json，未把两面板直接合并。\n\n缺失与最小补充：当前72题没有覆盖每个综合任务全部单项及每个条件/主体/字段的严格同状态子任务。未来在新开发group构造完整T1—全部T2—T3配套，预先固定全部关键项，才可检验全单项正确而组合失败；不必为本轮分析追加模型调用。')
    irtab=table(['模型','转换','n','结构合法','可执行','收益对','可执行但错','含接口字面量违规'],[[r[k] for k in ('model','mode','n','structure_valid','executable','correct','executable_wrong','literal_interface_instances')] for r in ir['aggregate']])
    dectab=table(['模型','条件','正确','n','指标'],[[m,c,sum(r['semantic_correct'] for r in z),len(z),'单规则六检查' if c=='E2' else '全部参与者收益EM'] for m in MODELS[1:] for c in ('E1','E2','E4','E5_global','E5_local') if (z:=[r for r in ir['dec'] if r['model']==m and r['condition']==c])])
    md('thinking_ir_failure_report.md','# IR转换失败机制\n\n'+common+'\n\n'+dectab+'\n\n'+irtab+'\n\nE3就是全局IR生成，E5_global执行同一IR，不是两次独立模型表现。E6为共用24实例Oracle检查24/24，不能报为48独立实例。E1/E5等按相同实例配对，定义及映射保存在decoupling_mapping.json。\n\n接口负担有可复核证据：src/lightweight_ir.py只接受int/bool/有限字符串常量，不接受float字面量。1.7B public_goods-v0-s0全局输出含小数常量，结构检查通过但执行报Literal limit。这既是模型未遵守受限表达式接口，也暴露结构有效不等于执行兼容；不能把所有expression_behavior_pass=False都称为数学公式语义误解。本轮仅做AST审计，不放宽执行器或重算旧成绩。\n\nrule_conversion_scores对条件、表达式是正确中间环境和有限扰动探针；表达式因不支持语法而失败时，与语义计算错误混合。变量/依赖读集合不一致也可能来自代数等价改写，不能单独当语义错误真值。IR完全不可解析时，旧逐规则表可能没有条目，不能把缺失行当规则通过；新证据表明确记录expected/emitted/missing及可评估性。\n\n局部转换按原文排列固定≤4条一块，未证明是语义最优分组。依赖跨块引用、变量名称、helper归属和规则缺漏可发生，但仅凭局部得分较低不能断言分块破坏全局语义是唯一原因；更长重复输入、调用数、输出分配与截断均混杂。结构合法但可执行收益错是明确语义风险；自然语言E1对而E5错的配对，说明增加IR路径可能引入新失败，不证明模型完全不理解原规则。\n\n具体每实例raw、错误信息、接口违规表达式、覆盖及逐规则条件/主体/变量/表达式/依赖检查在ir_failure_evidence.json，分母及错误类型汇总见ir_failure_summary.json。E6与通用工程检查支持受限执行器对合法正确IR的功能正确性；不能由此证明所有工程边界无缺陷。当前没有充分证据将失败一概归为理解能力不足，也没有可靠转换门通过的证据。暂不继续完整IR框架。')
    candidates=[]
    errors=[a for a in attrs if a['model']==MODELS[1] and not a['semantic_correct']]
    for name in ('M1','M2','M3'):
      sub=[a for a in errors if any(x.startswith(name) for x in a['possible_mechanisms']) and a['confidence'] in ('High','Medium')]
      candidates.append({'method':name,'potential_observable_response_count':len(sub),'error_response_denominator':len(errors),'unique_question_count':len(set(a['question_id'] for a in sub)),
        'ids':[{'id':a['question_id'],'method':a['prompting_method'],'label':a['primary_error']} for a in sub],
        'meaning':'candidate coverage only; not projected gain; methods overlap'})
    dump('method_candidate_coverage.json',candidates)
    mt=table(['方法','潜在响应覆盖/43','不同题数','额外输入','额外模型调用','CPU成本','复杂度/优先级','新风险'],[[c['method'],c['potential_observable_response_count'],c['unique_question_count'],
      '公开特征与独立开发示例' if c['method']=='M1' else '公开规则、状态及短检查指令' if c['method']=='M2' else '模型给出的有界表达式、公开约束',
      '0（替换一次原调用）' if c['method']!='M3' else '检测0；模型修复未定，未授权',
      '输入示例增加，推理时长待测' if c['method']=='M1' else '增加短指令；输出及CPU时长待测' if c['method']=='M2' else '本地算术开销小；额外生成表达式成本待测',
      '中/第二' if c['method']=='M1' else '低/第一' if c['method']=='M2' else '中/辅助诊断',
      '错误示例迁移、检索错配、泄露' if c['method']=='M1' else '过度检查、误改正确结果、截断' if c['method']=='M2' else '表达式误构造、误报、修复引入新错'] for c in candidates])
    md('enhancement_method_evidence_report.md','# 增强方法设计证据\n\n'+common+'\n\n'+mt+'\n\n潜在覆盖仅按已有主标签与候选对应，允许两方法重叠，分母为43份1.7B错误响应，不能说成预测提高多少准确率。Unknown不纳入。M3覆盖包含终答一致性检测候选，不代表算术错误。纯D类确证主错误为0/43；当前没有主路径外部计算器的充分证据，未审明算式的错误仍不能归为非算术。\n\nM1可用公开特征：规则中显式条件/比较、涉及主体、转移方向、覆盖措辞、基础与结算措辞、字段名称、规则数量以及问句任务类型。依赖深度/边与交互结构只有从公开文本经实际可实现的提取器得到才可部署；本轮使用模板元数据统计不等于有公开提取器。Gold激活值、参考base、错误标签、隐藏模板ID、目标答案及参考执行轨迹严禁用于测试检索。示例只能来自专门开发库；当前72题已用于选择方法，不能又做独立最终验收。\n\nM2优先的小假设：在原生Thinking开启下，要求先核对目标规则ID与原文、收益主体及状态字段；按题型区分单条金额/最终收益，列明初始资源也计账；有基础/结算措辞时先固定base，再检查有效分支；最终与得到的结果核对。无需生成完整IR或显式账本。其潜在支持来自B1/B3/B5/B6/A6及base错误，未验证推理引导真的减少它们。\n\nM3必须区分发现、定位与修复：格式/ID集合/公开字段一致性可发现部分异常；有正确表达式时计算器可求值，错误表达式仍可能给出合法数字。4B public_goods-v1-s0末尾13/15与终答13/13可发现不一致，无法在未知Gold时普遍确定哪一侧应修复。只有公开规则足以证明某表达式/答案违规才可定位；本批未完成无Gold可靠自动修复实验。\n\n建议下一阶段最小可行性实验（本轮不实施）：新开发group上预先固定完整T1/T2/T3配套与简单正确对照，按模板/状态与当前分析面板隔离；比较原Stepwise、同长度通用检查提示、M2结构检查、M1固定示例、M1公开特征检索。保持同模型、原生Thinking、采样及上下文/输出预算；分别记录输入Token、联合输出Token、墙钟和调用数，不能宣称示例与短提示天然同计算成本。1.7B作开发，4B验证预先选定配置；每条件一调用、无重试修复。主要检验规则/主体/字段/资源口径错误减少且原正确题未明显退化，次要比较严格全单项正确而综合失败。样本量与模板簇应先做功效/可行性规划，不把小面板当确认性结果。最终独立封存集另备。\n\n暂搁：全局/局部完整IR、完整账本、动态多轮反馈、普遍计算器及CGPR。当前没有模块实际正收益、修复可靠性、跨家族泛化或创新性证据。不能凭这些设计建议宣称方法原创，后续若立项应另做近邻与同预算消融。')
    # Deliberately include all focal errors and their same-question correct/incorrect contrasts.
    cases=[]
    for idx in (59,68,113,145,146,163,173,175,178,190,197,205,209,213,235,238,245,250,251,259,273,299,301,340,345,375,398,405,418):
      a=attrs[idx];partner=next(x for x in attrs if x['model']==a['model'] and x['question_id']==a['question_id'] and x['prompting_method']!=a['prompting_method'])
      cases.append('## '+str(idx)+' '+a['model']+'/'+a['prompting_method']+' '+a['question_id']+'\n\n'+
        '公开问题：'+a['question']+'\n\n状态：`'+json.dumps(a['game_state'],ensure_ascii=False)+'`\n\n规则：\n\n'+'\n'.join('- '+r['rule_id']+'：'+r['text'] for r in a['public_rules'])+
        '\n\n参考标准答案：`'+json.dumps(a['gold_answer'],ensure_ascii=False)+'`；模型答案：`'+json.dumps(a['model_final_answer'],ensure_ascii=False,default=str)+'`。\n\n参考逐项计算：`'+json.dumps(a['reference_calculation'],ensure_ascii=False)+'`\n\n可观察证据（'+a['thinking_evidence']['field']+'，字符'+str(a['thinking_evidence']['start_character'])+'起）：\n\n```text\n'+a['thinking_evidence']['text']+'\n```\n\n定位：'+a['observable_reasoning_summary']+'；主标签'+str(a['primary_error'])+'；置信度'+str(a['confidence'])+'。候选：'+str(a['possible_mechanisms'])+'，仅为待验证建议。\n\n另一提示对照：正确='+str(partner['semantic_correct'])+'；答案`'+json.dumps(partner['model_final_answer'],ensure_ascii=False,default=str)+'`；raw：'+partner['raw_path']+'。\n\n原始证据：'+a['raw_path']+'；参考：'+a['reference_path'])
    correct_cases=[]
    for a in attrs:
      if a['model'] in MODELS[1:] and a['semantic_correct'] and (a['task_type']=='combined' or any(x['model']==a['model'] and x['question_id']==a['question_id'] and not x['semantic_correct'] for x in attrs)):
        correct_cases.append({'model':a['model'],'method':a['prompting_method'],'id':a['question_id'],'answer':a['model_final_answer'],'reference':a['gold_answer'],'thinking_tail':a['thinking_tail'],'raw':a['raw_path']})
    dump('correct_response_controls.json',correct_cases)
    md('representative_error_cases.md','# 代表错误与正确对照\n\n'+common+'\n\n完整正确终答对照见correct_response_controls.json；另附同模型同题两提示原文路径。若两侧均错会明确显示，不冒充正确对照。\n\n'+'\n\n'.join(cases))

if __name__=='__main__':main()
