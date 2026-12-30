"""Offline after 96/96 responses, worker exit and owned-service shutdown."""
import csv,json,re,sys,statistics
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.coverage_execution_common import ROOT,PLAN,OUT,read,jl,sha,save,stamp,require_analysis_complete_gate
from scripts.coverage_analysis_stats import paired,holm_two,four_cells,fingerprints
from src.answer_protocol import score_one,inspect_response,canonical
METHODS=('G0','G1','G2','G3')
def md(n,text):(OUT/n).write_text(text+'\n',encoding='utf8')
def lines(n,rows):(OUT/n).write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in rows),encoding='utf8')
def selected_gold(ids):
    gold={};seen=0
    with (ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl').open(encoding='utf8') as f:
        for line in f:
            seen+=1;m=re.search(r'"sample_id"\s*:\s*"([^"]+)"',line)
            if m and m.group(1) in ids:gold[m.group(1)]=json.loads(line)
    assert set(gold)==set(ids)
    save('reference_access_receipt.json',dict(file_lines_read=seen,selected_records_parsed=len(gold),Gold_read_after_worker_exit=True,service_shutdown_before_Gold=True,independent_final_test_opened=False))
    return gold
def main():
    jobs=require_analysis_complete_gate();public={s['sample_id']:s for s in jl(OUT/'public_targets.jsonl')};gold=selected_gold(set(public))
    bank={e['example_id']:e for e in jl(PLAN/'expanded_example_bank144.jsonl')};newids={e['example_id'] for e in jl(PLAN/'new_t3_examples.jsonl')}
    support={r['sample_id']:r for r in jl(PLAN/'panel_structural_support_before_after.jsonl')}
    strata={r['sample_id']:('same_payload17' if r['payload_identical'] else 'set_change6' if r['set_changed'] else 'order_only1') for r in read(PLAN/'retrieval_contrast_addendum.json')['details']}
    assert Counter(strata.values())==dict(same_payload17=17,set_change6=6,order_only1=1)
    rows=[];packets=[];raws={}
    for j in jobs:
        path=OUT/'raw'/(j['job_id']+'.json');raw=read(path);raws[j['job_id']]=raw;s=public[j['sample_id']];response=raw['response'];msg=response.get('message',{});content=msg.get('content','');thinking=msg.get('thinking','')
        scores=score_one(s,content,gold[j['sample_id']]['answer']);parsed=inspect_response(s,content);expected=canonical(s,gold[j['sample_id']]['answer']);detail={};signals=[]
        if parsed['interpretable'] and not scores['semantic_correct']:
            actual=parsed['answer'];detail=dict(actual={p:str(v) for p,v in actual.items()},expected={p:str(v) for p,v in expected.items()},wrong_participants=[p for p in expected if actual[p]!=expected[p]])
            signals=fingerprints(actual,expected,gold[j['sample_id']]['claims'],s['game_state'])
            for eid in j['example_ids']:
                try:equal=actual==canonical(s,bank[eid]['answer'])
                except (ValueError,KeyError,TypeError):equal=False
                if equal:signals.append(dict(hypotheses=['example_final_answer_match_candidate'],example_id=eid,status='VALUE_EQUALITY_NOT_PROOF_OF_COPYING'))
        exact=(support[j['sample_id']]['old']['selected_exact'].get('G1',[]) if j['method']=='G1' else support[j['sample_id']]['expanded']['selected_exact'].get(j['method'],[]))
        row=dict(job_id=j['job_id'],sample_id=j['sample_id'],group_id=s['group_id'],rule_template_id=s['rule_template_id'],game_type=s['game_type'],task_type='combined',method=j['method'],correct=scores['end_to_end_correct'],**scores,observable_detail=detail,error_observable_type='correct' if scores['end_to_end_correct'] else 'protocol_failure' if not scores['protocol_valid'] else 'participant_payoff_mismatch',semantic_root_cause='NOT_REVIEWED' if not scores['end_to_end_correct'] else None,error_fingerprints=signals,contrast_stratum=strata[j['sample_id']],example_ids=j['example_ids'],new_example_count=sum(i in newids for i in j['example_ids']),selected_exact_contract_count=len(exact),input_tokens=response.get('prompt_eval_count',0),input_cached_tokens=response.get('prompt_eval_cached_count',0),output_tokens=response.get('eval_count',0),thinking_tokens=None,thinking_characters=len(thinking),wall_seconds=raw['wall_seconds'],prompt_eval_seconds=response.get('prompt_eval_duration',0)/1e9,generation_eval_seconds=response.get('eval_duration',0)/1e9,truncated=response.get('done_reason')=='length',raw_path=path.relative_to(ROOT).as_posix(),raw_sha256=sha(path))
        rows.append(row);packets.append(dict(sample_id=j['sample_id'],method=j['method'],correct=row['correct'],public_question=s,reference_answer=gold[j['sample_id']]['answer'],reference_claims=gold[j['sample_id']]['claims'],actual_examples=[dict(example_id=i,question=bank[i]['question'],concise_reasoning=bank[i]['concise_reasoning'],answer=bank[i]['answer']) for i in j['example_ids']],final=content,thinking=thinking,observable_detail=detail,candidate_fingerprints=signals,semantic_review_status='NOT_REVIEWED',raw_path=row['raw_path'],raw_sha256=row['raw_sha256']))
    save('scored_rows.json',rows);lines('scored_rows.jsonl',rows);lines('full96_error_evidence_packet.jsonl',packets)
    fields=list(dict.fromkeys(k for row in rows for k in row))
    with (OUT/'scored_rows.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
        for row in rows:w.writerow({k:json.dumps(v,ensure_ascii=False,default=str) if isinstance(v,(dict,list)) else v for k,v in row.items()})
    performance={}
    for m in METHODS:
        rs=[r for r in rows if r['method']==m];performance[m]=dict(n=24,correct=sum(r['correct'] for r in rs),accuracy=sum(r['correct'] for r in rs)/24,game={g:dict(n=len(group:=[r for r in rs if r['game_type']==g]),correct=sum(r['correct'] for r in group),accuracy=sum(r['correct'] for r in group)/len(group)) for g in sorted({r['game_type'] for r in rs})},protocol_valid=sum(r['protocol_valid'] for r in rs),truncated=sum(r['truncated'] for r in rs),input_tokens=sum(r['input_tokens'] for r in rs),input_cached_tokens=sum(r['input_cached_tokens'] for r in rs),output_tokens=sum(r['output_tokens'] for r in rs),thinking_characters=sum(r['thinking_characters'] for r in rs),wall_seconds=sum(r['wall_seconds'] for r in rs),wall_seconds_mean=statistics.mean(r['wall_seconds'] for r in rs),wall_seconds_median=statistics.median(r['wall_seconds'] for r in rs),new_example_slots=sum(r['new_example_count'] for r in rs),targets_with_new_examples=sum(r['new_example_count']>0 for r in rs))
    comparisons=holm_two([paired(rows,'G1','G2'),paired(rows,'G2','G3')]);aux=[paired(rows,'G0','G1'),paired(rows,'G0','G2')]
    save('performance.json',performance);save('paired_comparisons.json',dict(primary=comparisons,auxiliary=aux))
    diagnostic={}
    for key in ('same_payload17','set_change6','order_only1'):
        subset=[r for r in rows if r['contrast_stratum']==key];diag=four_cells(subset,'G2','G3')
        diag['method_scores']={m:dict(n=len(a:=[r for r in subset if r['method']==m]),correct=sum(r['correct'] for r in a)) for m in METHODS}
        if key=='same_payload17':
            ids={r['sample_id'] for r in subset};diag['identical_final_text']=sum(raws[sid+'__G2']['response']['message'].get('content','')==raws[sid+'__G3']['response']['message'].get('content','') for sid in ids);diag['identical_thinking']=sum(raws[sid+'__G2']['response']['message'].get('thinking','')==raws[sid+'__G3']['response']['message'].get('thinking','') for sid in ids)
        diagnostic[key]=diag
    save('frozen_17_6_1_diagnostics.json',diagnostic)
    association={}
    for m in METHODS:
        rs=[r for r in rows if r['method']==m];association[m]={}
        for label,predicate in [('selected_exact_contract',lambda r:r['selected_exact_contract_count']>0),('no_exact_selected_contract',lambda r:r['selected_exact_contract_count']==0),('new_example_selected',lambda r:r['new_example_count']>0),('no_new_example_selected',lambda r:r['new_example_count']==0)]:
            group=[r for r in rs if predicate(r)];association[m][label]=dict(n=len(group),correct=sum(r['correct'] for r in group),accuracy=sum(r['correct'] for r in group)/len(group) if group else None)
    save('coverage_correctness_association.json',dict(descriptive_only=True,not_causal='Coverage, rule complexity, length, library size, IDF and example states vary together',groups=association))
    common='96/96真实本地调用，24道T3、六博弈各4题；原主要口径不变。共享规则模板、开发集、样本少、长度/库容量/数字分布与IDF差异保留；无独立最终测试或创新结论。Thinking独立Token为NA。'
    report='# Coverage Few-shot G0—G3实验报告\n\n'+common+'\n\n|组|正确/24|T3准确率|协议有效|输入Token|联合输出Token|总秒|平均秒|\n|---|---:|---:|---:|---:|---:|---:|---:|\n'
    for m,d in performance.items():report+=f"|{m}|{d['correct']}|{d['accuracy']:.2%}|{d['protocol_valid']}/24|{d['input_tokens']}|{d['output_tokens']}|{d['wall_seconds']:.2f}|{d['wall_seconds_mean']:.2f}|\n"
    report+='\n|博弈|G0|G1|G2|G3|\n|---|---:|---:|---:|---:|\n'
    for g in performance['G0']['game']:report+='|'+g+'|'+'|'.join(str(performance[m]['game'][g]['correct'])+'/4' for m in METHODS)+'|\n'
    report+='\n|主要比较|修复|退化|双对|双错|净差pp|游戏内状态组95%区间pp|6游戏翻转p|Holm2 p|\n|---|---:|---:|---:|---:|---:|---|---:|---:|\n'
    for c in comparisons:report+=f"|{c['comparison']}|{c['repaired']}|{c['regressed']}|{c['both_correct']}|{c['both_wrong']}|{100*c['accuracy_delta']:+.2f}|{[round(100*v,2) for v in c['CI95']]}|{c['game_sign_flip_p']:.5f}|{c['Holm2_game_sign_flip_p']:.5f}|\n"
    report+='\n按冻结方案10000次游戏内状态组重采样及6游戏64种符号翻转；每题一模板/状态组，不能当两套独立区间。24题只评T3，不冒充T1/T2/Core Macro。完整逐题评分、修复/退化ID、原始响应hash已保存。\n\n'
    report+='G2/G3新例利用与正确率关系见coverage_correctness_association.json及逐题scored_rows：描述关联不能证明覆盖因果。源库36新例已检索数量按实际payload计算，不按“库内存在”替代。\n\n'
    report+='预定17/6/1分层见frozen_17_6_1_diagnostics.json：17同payload比较用于重复响应诊断，输出差异不得直接归为F3；6集合变化与1顺序变化样本很小，不改24题主要终点，也不观察结果后挑子集做主结论。\n\n'
    report+='错误观察与假设指纹见error_change_report.md；完整96份公开题面、实际示例、Thinking、终答和参考差异见full96_error_evidence_packet.jsonl。原始内容不修复、不重发；不能据数值相等就确定复制或根因。\n'
    md('coverage_pilot_experiment_report.md',report)
    error='# 错误与变化证据\n\n'+common+'\n\n主分类只统计协议失败与主体终值不符，不把空语义标签当无错误。全部96份证据（含正确对照）已保存，内部根因未逐题独立人工验证。\n\n'
    for m in METHODS:
        rs=[r for r in rows if r['method']==m];error+='- '+m+'输出差异：'+str(dict(Counter(r['error_observable_type'] for r in rs)))+'；金额假设指纹：'+str(dict(Counter(h for r in rs for sig in r['error_fingerprints'] for h in sig['hypotheses'])))+'。\n'
    error+='\n指纹包括可能遗漏初始资源/扣减/奖励、错误触发奖励、忽略结算/重复快照和示例终答相等。它们只是与终值一致的候选解释，可能重叠或巧合，不能称真实错误根因频率。条件语义、编号/主体混用与组合错误的进一步文本归因须引用Thinking原句，并保留Unknown。\n\n'
    for c in comparisons:
        error+='## '+c['comparison']+'逐题变化\n\n'
        for p in c['pairs']:
            if not p['delta']:continue
            error+='- '+p['sample_id']+'：'+('修复' if p['delta']==1 else '退化')+'。完整双侧Thinking、实际示例和参考条目可在证据JSONL按ID定位。\n'
    md('error_change_report.md',error)
    decisions={}
    for label,left,right,c in [('coverage','G1','G2',comparisons[0]),('structure_extra','G2','G3',comparisons[1])]:
        net=c['repaired']-c['regressed'];protocol=performance[right]['protocol_valid']>=performance[left]['protocol_valid'];time_ok=performance[right]['wall_seconds_mean']<=2*performance[left]['wall_seconds_mean']
        decisions[label]=dict(net_correct=net,protocol_noninferior=protocol,time_ratio=performance[right]['wall_seconds_mean']/performance[left]['wall_seconds_mean'],frozen_engineering_signal=net>=2 and protocol and time_ok,recommendation='exploratory_continue_candidate' if net>=2 and protocol and time_ok else 'inconclusive_one_net_gain' if net==1 else 'pause_fixed_candidate',CI95=c['CI95'])
    save('research_decision.json',dict(decisions=decisions,not_confirmatory=True,model_effect_on_development_only=True,no_automatic_next_stage=True))
    md('research_decision.md','# 覆盖库预实验研究决策\n\n'+common+'\n\n冻结工程门：净修复至少2/24、协议率不降、平均耗时不超过两倍；净增1题为不确定，<=0不支持继续固定候选。\n\n'+json.dumps(decisions,ensure_ascii=False,indent=2)+'\n\n这些是开发筛选信号而非创新/泛化证明，区间和退化须同时考虑。原384、4B、64记账控制继续关闭，本轮停止并等待用户下一步确认。')
    save('analysis_completion.json',dict(responses=96,targets=24,reference_records_scored=24,completed_at=stamp(),score_function='unchanged src.answer_protocol.score_one end_to_end_correct',all_raw_hashes={r['raw_path']:r['raw_sha256'] for r in rows},semantic_attribution='Observable mismatches and noncausal fingerprints; full evidence retained, root causes NOT_REVIEWED',next_stage_started=False))
    header='# coverage_fewshot_v1 EXECUTION COMPLETE 96/96'
    block=header+'\n\nCompleted UTC: '+stamp()+'\n\n'+common+'\n\n'+'；'.join(m+': '+str(performance[m]['correct'])+'/24 ('+format(performance[m]['accuracy'],'.2%')+')' for m in METHODS)+'。\n\n入口results/coverage_fewshot_v1/execution96/coverage_pilot_experiment_report.md；研究决策、逐题评分、全量错误证据与17/6/1诊断在同目录。本轮96调用、无重放；服务已停止，授权已关闭，原384/4B/64控制未启动。语义原因仅观察差异/金额假设指纹，NOT_REVIEWED不冒充完整根因归因。\n\n'
    for name,prepend in [('docs/PROJECT_STATE.md',True),('AGENTS.md',True),('docs/DECISIONS.md',False),('docs/EXPERIMENT_LOG.md',False)]:
        p=ROOT/name;old=p.read_text(encoding='utf8')
        if header not in old:p.write_text(block+'---\n\n'+old if prepend else old+'\n\n'+block,encoding='utf8')
    save('analysis_result_manifest.json',dict(created_at=stamp(),files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name not in ('analysis_result_manifest.json','supervisor_complete.json') and p.suffix not in ('.tmp','.lock')}))
    print(json.dumps({m:dict(correct=d['correct'],accuracy=d['accuracy']) for m,d in performance.items()},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
