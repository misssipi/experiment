"""Offline scoring only after all 108 genuine responses and worker exit."""
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import random
import statistics
import sys
from collections import Counter,defaultdict
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import score_one,inspect_response,canonical
OUT=ROOT/'results/fewshot_pilot_v21';METHODS=('P0','P1','P2');TASKS=('identification','single','combined')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf8')
def rate(rs):return sum(r['correct'] for r in rs)/len(rs) if rs else None
def macro(rs):return statistics.mean(rate([r for r in rs if r['task_type']==t]) for t in TASKS)
def cluster_ci(pairs,key,reps=5000):
    groups=defaultdict(list)
    for r in pairs:groups[r[key]].append(r['delta'])
    means=[statistics.mean(v) for _,v in sorted(groups.items())];rng=random.Random(20261222)
    boot=sorted(statistics.mean(rng.choice(means) for _ in means) for _ in range(reps))
    return {'cluster':key,'clusters':len(means),'repetitions':reps,'seed':20261222,'mean_delta':statistics.mean(means),'CI95':[boot[int(.025*(reps-1))],boot[int(.975*(reps-1))]],'interpretation':'exploratory percentile interval, small clusters and shared game families'}
def paired(rows,left,right):
    index={(r['sample_id'],r['method']):r for r in rows};pairs=[]
    for sid in sorted({r['sample_id'] for r in rows}):
        a=index[sid,left];b=index[sid,right];pairs.append({'sample_id':sid,'game_type':a['game_type'],'task_type':a['task_type'],'group_id':a['group_id'],'rule_template_id':a['rule_template_id'],'left_correct':a['correct'],'right_correct':b['correct'],'delta':int(b['correct'])-int(a['correct'])})
    cc=sum(p['left_correct'] and p['right_correct'] for p in pairs);fixed=sum(p['delta']==1 for p in pairs);broken=sum(p['delta']==-1 for p in pairs);ww=len(pairs)-cc-fixed-broken
    discord=fixed+broken;p=min(1,2*sum(math.comb(discord,k) for k in range(min(fixed,broken)+1))/2**discord) if discord else 1
    return {'comparison':right+'−'+left,'n':len(pairs),'both_correct':cc,'repaired':fixed,'regressed':broken,'both_incorrect':ww,'accuracy_delta':statistics.mean(p['delta'] for p in pairs),'exact_McNemar_p_unclustered_exploratory':p,'state_group_bootstrap':cluster_ci(pairs,'group_id'),'template_bootstrap':cluster_ci(pairs,'rule_template_id'),'task_deltas':{t:statistics.mean(p['delta'] for p in pairs if p['task_type']==t) for t in TASKS},'pairs':pairs}

def main():
    assert read(OUT/'collection_complete.json')['received']==108
    assert read(OUT/'worker_exit.json')['exit_code']==0 and not (OUT/'worker.lock').exists()
    seal=read(OUT/'final_freeze_manifest.json');assert all(sha(ROOT/p)==h for p,h in seal['all_artifact_hashes'].items())
    jobs=jl(OUT/'jobs_frozen.jsonl');public={s['sample_id']:s for s in jl(OUT/'public_targets.jsonl')}
    # First answer-file access in this analysis process; inference never opens it.
    goldpath=ROOT/'results/fewshot_feasibility_v1/new_development_reference.jsonl';gold={g['sample_id']:g for g in jl(goldpath)};assert set(gold)==set(public)
    rows=[];raws={}
    for j in jobs:
        p=OUT/'raw'/(j['job_id']+'.json');r=read(p);assert r['status']=='received' and r['payload_sha256']==j['payload_sha256']
        s=public[j['sample_id']];response=r['response'];content=response.get('message',{}).get('content','');thinking=response.get('message',{}).get('thinking','')
        scores=score_one(s,content,gold[j['sample_id']]['answer']);parsed=inspect_response(s,content);raws[j['job_id']]=r
        correct=scores['end_to_end_correct'];error='correct' if correct else 'content_mismatch_unattributed'
        if not scores['protocol_valid']:error='protocol_or_extractability_failure'
        if response.get('done_reason')=='length':error='output_truncated'
        detail={}
        if parsed['interpretable'] and not scores['semantic_correct']:
            actual=parsed['answer'];expected=canonical(s,gold[j['sample_id']]['answer'])
            if s['task_type']=='identification':detail={'missing_rule_ids':sorted(set(expected)-set(actual)),'extra_rule_ids':sorted(set(actual)-set(expected))}
            elif s['task_type']=='single':detail={'actual':str(actual),'expected':str(expected),'signed_difference':str(actual-expected)}
            else:detail={'wrong_participants':[p for p in s['participants'] if actual[p]!=expected[p]],'actual':{p:str(x) for p,x in actual.items()},'expected':{p:str(x) for p,x in expected.items()}}
        rows.append({'job_id':j['job_id'],'sample_id':s['sample_id'],'group_id':s['group_id'],'rule_template_id':s['rule_template_id'],'game_type':s['game_type'],'task_type':s['task_type'],'method':j['method'],'correct':correct,**scores,'error_observable_type':error,'observable_detail':detail,'semantic_root_cause':'NOT_REVIEWED' if not correct else None,'input_tokens':response.get('prompt_eval_count'),'input_cached_tokens':response.get('prompt_eval_cached_count'),'output_tokens':response.get('eval_count'),'thinking_tokens':None,'thinking_characters':len(thinking),'wall_seconds':r['wall_seconds'],'prompt_eval_seconds':response.get('prompt_eval_duration',0)/1e9,'generation_eval_seconds':response.get('eval_duration',0)/1e9,'truncated':response.get('done_reason')=='length','raw_path':p.relative_to(ROOT).as_posix(),'raw_sha256':sha(p)})
    assert len(rows)==108;dump('scored_rows.json',rows)
    with (OUT/'scored_rows.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
    results={}
    for method in METHODS:
        rs=[r for r in rows if r['method']==method];results[method]={'n':len(rs),'correct':sum(r['correct'] for r in rs),'overall_accuracy':rate(rs),'Core_Macro':macro(rs),'task':{t:{'n':len(a:=[r for r in rs if r['task_type']==t]),'correct':sum(r['correct'] for r in a),'accuracy':rate(a)} for t in TASKS},'game':{g:{'n':len(a:=[r for r in rs if r['game_type']==g]),'correct':sum(r['correct'] for r in a),'accuracy':rate(a)} for g in sorted({r['game_type'] for r in rs})},'protocol_valid':sum(r['protocol_valid'] for r in rs),'truncated':sum(r['truncated'] for r in rs),'input_tokens':sum(r['input_tokens'] for r in rs),'output_tokens':sum(r['output_tokens'] for r in rs),'thinking_tokens':None,'thinking_characters':sum(r['thinking_characters'] for r in rs),'wall_seconds_total':sum(r['wall_seconds'] for r in rs),'wall_seconds_mean':statistics.mean(r['wall_seconds'] for r in rs),'wall_seconds_median':statistics.median(r['wall_seconds'] for r in rs),'errors_observable':dict(Counter(r['error_observable_type'] for r in rs if not r['correct']))}
    comparisons=[paired(rows,a,b) for a,b in [('P0','P1'),('P0','P2'),('P1','P2')]]
    # Holm adjustment is exploratory for the three overall paired comparisons.
    ordered=sorted(enumerate(comparisons),key=lambda x:x[1]['exact_McNemar_p_unclustered_exploratory']);last=0
    for rank,(i,c) in enumerate(ordered):last=max(last,min(1,(3-rank)*c['exact_McNemar_p_unclustered_exploratory']));comparisons[i]['Holm3_p_exploratory']=last
    dump('performance.json',results);dump('paired_comparisons.json',comparisons)
    cases=[]
    for c in comparisons:
        for kind,val in [('improved',1),('regressed',-1),('both_wrong',0)]:
            selected=[p for p in c['pairs'] if (p['delta']==val and (kind!='both_wrong' or not p['left_correct']))]
            selected.sort(key=lambda p:(p['task_type']!='combined',p['game_type'],p['sample_id']))
            for p in selected[:2]:cases.append({'comparison':c['comparison'],'outcome':kind,'sample_id':p['sample_id']})
    dump('representative_case_index.json',cases)
    common='本轮108/108真实本地调用、0答案修复/重试；P0/P1/P2共享36开发题。独立Thinking Token不可取得，记录联合输出Token和Thinking字符数。语义审查为LLM辅助，非独立人工。示例去重36条全部六博弈v0；P1/P2长度不同；开发预实验、非独立最终测试，样本与模板少，近重复和历史曝光保留。M2负结果及64记账控制未执行状态不变。'
    main=['# Few-shot P0/P1/P2完整开发预实验报告','',common,'','| 方法 | 总体正确 | 总体准确率 | Core Macro | T1 | T2 | T3 |','| --- | --- | --- | --- | --- | --- | --- |']
    for m,d in results.items():main.append(f'| {m} | {d["correct"]}/36 | {d["overall_accuracy"]:.2%} | {d["Core_Macro"]:.2%} | '+' | '.join(f'{d["task"][t]["correct"]}/12 ({d["task"][t]["accuracy"]:.2%})' for t in TASKS)+' |')
    main+=['','三任务均各12题，因此本轮总体与Core Macro数值相同；不代表所有未来分母都可混用。主评分为原冻结score_one的end_to_end_correct；格式/不可提取不修复。语义内容敏感分另存逐题，不替换主分。','','| 博弈 | P0 | P1 | P2 |','| --- | --- | --- | --- |']
    for game in sorted(results['P0']['game']):main.append('| '+game+' | '+' | '.join(f'{results[m]["game"][game]["correct"]}/6' for m in METHODS)+' |')
    main+=['','## 成本与协议','','| 方法 | 输入Token | 联合输出Token | Thinking字符 | 累计秒 | 平均秒 | 中位秒 | 格式有效 | 截断 |','| --- | --- | --- | --- | --- | --- | --- | --- | --- |']
    for m,d in results.items():main.append(f'| {m} | {d["input_tokens"]} | {d["output_tokens"]} | {d["thinking_characters"]} | {d["wall_seconds_total"]:.2f} | {d["wall_seconds_mean"]:.2f} | {d["wall_seconds_median"]:.2f} | {d["protocol_valid"]}/36 | {d["truncated"]} |')
    main+=['','完整payload、最终内容、原生Thinking和API耗时保存raw/；逐题Token、prompt_eval、decode耗时与墙钟见scored_rows。付费0，余额GET0，训练0，4B0；累计生成时间与整段运行墙钟不混称。后台进度心跳和异常另存，不将工程异常猜作语义错误。','','配对结果见fewshot_paired_comparison_report.md，错误和实际案例见fewshot_error_analysis_report.md，判断与局限见fewshot_next_stage_decision.md。']
    md('fewshot_pilot_experiment_report.md','\n'.join(main))
    pairtext=['# 三项配对比较','',common,'','| 比较 | 双对 | 错转对 | 对转错 | 双错 | 净差pp | 状态组95%区间pp | 模板95%区间pp |','| --- | --- | --- | --- | --- | --- | --- | --- |']
    for c in comparisons:pairtext.append(f'| {c["comparison"]} | {c["both_correct"]} | {c["repaired"]} | {c["regressed"]} | {c["both_incorrect"]} | {100*c["accuracy_delta"]:.2f} | '+str([round(x*100,2) for x in c['state_group_bootstrap']['CI95']])+' | '+str([round(x*100,2) for x in c['template_bootstrap']['CI95']])+' |')
    pairtext+=['','按任务配对净差：']
    for c in comparisons:pairtext.append('- '+c['comparison']+'：'+', '.join(t+' '+f'{v*100:+.2f}pp' for t,v in c['task_deltas'].items()))
    pairtext+=['','完整配对样本、5000次seed20261222的状态组12簇与模板6簇Bootstrap、探索性McNemar及三比较Holm见paired_comparisons.json。小样本、共享博弈家族及同状态三任务相关，个体题McNemar不视为独立总体推断，区间也不证明总体泛化。所有修复与退化均报告，不只选成功例。']
    md('fewshot_paired_comparison_report.md','\n'.join(pairtext))
    errors=['# 可观察错误与代表性改善/退化','',common,'','只自动标注可观察输出差异：规则集合漏选/多选、指定金额不符、参与者收益不符、协议失败或截断。这些不直接等于内部语义错误原因。全量根因NOT_REVIEWED，不把空标签当无错误；Thinking是可观察文本而非真实内部机制。','']
    for m in METHODS:errors.append('- '+m+'：'+json.dumps(results[m]['errors_observable'],ensure_ascii=False))
    for case in cases:
        sid=case['sample_id'];left,right=case['comparison'].split('−');errors+=['','## '+case['comparison']+' / '+case['outcome']+' / '+sid,'','公开题面：','','```json',json.dumps(public[sid],ensure_ascii=False,indent=2),'```','标准答案：`'+json.dumps(gold[sid]['answer'],ensure_ascii=False)+'`。']
        for m in (right,left):
            r=raws[sid+'__'+m];rr=next(x for x in rows if x['job_id']==r['job_id']);errors+=['','### '+m,'','最终原文：','','```',r['response']['message'].get('content',''),'```','可观察差异：`'+json.dumps(rr['observable_detail'],ensure_ascii=False)+'`。','原生Thinking完整文本：','','```',r['response']['message'].get('thinking',''),'```','根因：尚未逐条人工式文本归因；不从答案一致自动认定推理正确。']
    md('fewshot_error_analysis_report.md','\n'.join(errors))
    best=max(METHODS,key=lambda m:results[m]['Core_Macro']);net1=results['P1']['Core_Macro']-results['P0']['Core_Macro'];net2=results['P2']['Core_Macro']-results['P0']['Core_Macro'];extra=results['P2']['Core_Macro']-results['P1']['Core_Macro']
    decision=['# Few-shot下一阶段证据判断','',common,'',f'观察到P1−P0 Core {100*net1:+.2f}pp，P2−P0 {100*net2:+.2f}pp，P2−P1 {100*extra:+.2f}pp；本开发面板最高为{best}。','']
    if max(net1,net2)>0:decision.append('至少一种示例形式在当前36题取得净收益，支持保留Few-shot作为后续受控开发候选；是否优先推理示例应同时看P2−P1、T3、退化数量、Token与时间。不能据净收益就认定结构检索有效或替代最终独立测试。')
    else:decision.append('两种示例形式均未高于无示例Direct基线，不支持直接扩大Few-shot或启动检索算法比较。先保留负结果、检查示例任务/规则错配和可观察退化证据；不能通过重挑题或补复杂示例重写本轮结论。')
    if extra<=0:decision.append('P2未高于P1，当前没有简洁推理示例胜过仅答案示例的正证据；更长输入的额外成本必须计入判断。')
    decision+=['','三形式共享模型、输出帽、基础Direct提示、题面与采样；P1/P2输入长度不同，收益不能全部归因推理语义。固定F2示例全部v0，复杂v2/v3修复不在实际提示覆盖中。当前仅六模板、十二状态组、六博弈各6题，较低近重复6题全部拍卖，不能作独立最终测试。LLM辅助语义审查不是独立人工审查，单次采样不能证明稳定性。','','本轮到此停止，不自动启动检索对照、4B、训练或M2消融；64记账控制仍待原独立人工门。下一步研究决策需要用户审查本轮实际数据及配对退化，原正式完整多模型矩阵未完成状态不变。']
    md('fewshot_next_stage_decision.md','\n'.join(decision))
    dump('analysis_completion.json',{'responses':108,'targets':36,'model_calls':108,'score_function':'unchanged src.answer_protocol.score_one, end_to_end_correct primary','Gold_read_after_worker_exit':True,'Gold_records_loaded':36,'independent_final_test_opened':False,'case_semantic_root_cause_review':'PENDING_EVIDENCE_REVIEW','all_raw_hashes':{r['raw_path']:r['raw_sha256'] for r in rows},'next_stage_started':False})
    # Add latest project record; do not rewrite previous experimental outcomes.
    block='# 2026-12-22 Few-shot V2.1预实验108调用完成\n\n'+common+'\n\n'+'；'.join(m+': '+str(results[m]['correct'])+'/36, Core '+f'{results[m]["Core_Macro"]:.2%}' for m in METHODS)+'。\n\n入口results/fewshot_pilot_v21/fewshot_pilot_experiment_report.md；配对、错误及决策报告同目录。错误根因尚未完整语义归因，NOT_REVIEWED明确保留；没有自动启动检索增强。完整运行原始响应和评分已保存。\n\n'
    for name in ('AGENTS.md','docs/PROJECT_STATE.md','docs/DECISIONS.md'):
        p=ROOT/name;text=p.read_text(encoding='utf8')
        if block.splitlines()[0] not in text:p.write_text(block+'---\n\n'+text,encoding='utf8')
    p=ROOT/'docs/EXPERIMENT_LOG.md';text=p.read_text(encoding='utf8')
    if block.splitlines()[0] not in text:p.write_text(text.rstrip()+'\n\n'+block,encoding='utf8')
    print(json.dumps({m:{'correct':d['correct'],'Core_Macro':d['Core_Macro']} for m,d in results.items()},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
