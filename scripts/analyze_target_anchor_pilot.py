"""Offline192 scoring and symmetric text-evidence screening, after shutdown.

No model clients. Text signals are NOT semantic root-cause verdicts; full-response
human/LLM semantic review cannot be automated by final-answer equality.
"""
import collections,csv,json,random,re,statistics,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import OUT,METHODS,SEEDS,read,jl,sha,save,stamp,analysis_gate,update_progress
from scripts.coverage_analysis_stats import fingerprints
from src.answer_protocol import score_one,inspect_response,canonical

def lines(name,rows):(OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in rows),encoding='utf-8')
def md(name,text):(OUT/name).write_text(text+'\n',encoding='utf-8')
def fraction_map(x):return {k:str(v) for k,v in x.items()}
def paired_statistics(rows):
    ix={(r['sample_id'],r['seed'],r['repetition'],r['method']):r for r in rows};pairs=[];questions=[]
    for sid in sorted({r['sample_id'] for r in rows}):
        local=[]
        for seed in SEEDS:
            for rep in (1,2):
                a,b=[ix[sid,seed,rep,m] for m in METHODS]
                p=dict(sample_id=sid,game_type=a['game_type'],seed=seed,repetition=rep,original_correct=a['correct'],anchored_correct=b['correct'],
                       delta=int(b['correct'])-int(a['correct']),original_job=a['job_id'],anchored_job=b['job_id'])
                local.append(p);pairs.append(p)
        questions.append(dict(sample_id=sid,game_type=local[0]['game_type'],original_accuracy=statistics.mean(p['original_correct'] for p in local),
                              anchored_accuracy=statistics.mean(p['anchored_correct'] for p in local),delta=statistics.mean(p['delta'] for p in local),
                              repair_cells=sum(p['delta']==1 for p in local),regression_cells=sum(p['delta']==-1 for p in local)))
    groups=collections.defaultdict(list)
    for q in questions:groups[q['game_type']].append(q['delta'])
    assert len(groups)==6 and all(len(v)==4 for v in groups.values())
    rng=random.Random(2026122302);boot=sorted(statistics.mean(rng.choice(v) for _,v in sorted(groups.items()) for _ in v) for _ in range(10000))
    cell_summary=lambda ps:dict(n_cells=len(ps),repaired=sum(p['delta']==1 for p in ps),regressed=sum(p['delta']==-1 for p in ps),
                                both_correct=sum(p['original_correct'] and p['anchored_correct'] for p in ps),both_wrong=sum(not p['original_correct'] and not p['anchored_correct'] for p in ps),
                                accuracy_delta=statistics.mean(p['delta'] for p in ps))
    return dict(n_questions=24,n_paired_cells=96,primary_question_mean_delta=statistics.mean(q['delta'] for q in questions),
                question_cluster_CI95=[boot[int(.025*9999)],boot[int(.975*9999)]],bootstrap_seed=2026122302,bootstrap_reps=10000,
                resampling_unit='question within game; all four paired observations retained together',
                all_cells=cell_summary(pairs),per_seed={str(seed):cell_summary([p for p in pairs if p['seed']==seed]) for seed in SEEDS},
                per_seed_repetition={f'{seed}/{rep}':cell_summary([p for p in pairs if p['seed']==seed and p['repetition']==rep]) for seed in SEEDS for rep in (1,2)},
                question_mean_repairs=sum(q['delta']>0 for q in questions),question_mean_regressions=sum(q['delta']<0 for q in questions),question_mean_ties=sum(q['delta']==0 for q in questions),
                questions=questions,paired_cells=pairs)

def mechanism_evidence(target,examples,thinking,actual,expected,correct):
    """Symmetric prespecified text signals, with exact spans; no causal labels."""
    def spans(pattern):return [dict(start=m.start(),end=m.end(),text=m.group()) for m in re.finditer(pattern,thinking)]
    equal=[]
    if actual is not None:
        for e in examples:
            try:
                if actual==canonical(target,e['answer']):equal.append(e['example_id'])
            except (ValueError,TypeError,KeyError):pass
    wrong_equal=bool(equal) and not correct
    direct=spans(r'[^\n]{0,160}(?:按照示例中的答案|根据示例中的答案|根据示例中的答案来调整|根据用户提供的示例[^\n]{0,60}(?:最终|答案|构造JSON))[^\n]{0,160}')
    target_ids={r['rule_id'] for r in target['natural_language_rules']};source_ids={r['rule_id'] for e in examples for r in e['question']['natural_language_rules']}
    foreign_ids=spans(r'\b(?:'+('|'.join(sorted(source_ids-target_ids)) or r'NEVER_MATCH')+r')\b')
    fields={k for e in examples for k in e['question']['game_state']}-set(target['game_state'])
    foreign_fields=[]
    for field in sorted(fields):foreign_fields += spans(r'(?<![A-Za-z_0-9])'+re.escape(field)+r'(?![A-Za-z_0-9])')
    bindings=[]
    # An explicit source value different from the target, plus the actual quote.
    # Example discussion can legitimately mention it: flag only, not a verdict.
    for e in examples:
        for k,v in e['question']['game_state'].items():
            if k not in target['game_state'] or target['game_state'][k]==v:continue
            value=str(v).lower() if isinstance(v,bool) else str(v)
            pat=r'(?<![A-Za-z_0-9])'+re.escape(k)+r'\s*(?:=|是|为|：|:)\s*'+re.escape(value)+r'(?![A-Za-z_0-9.])'
            for q in spans(pat):bindings.append(dict(**q,example_id=e['example_id'],target_value=target['game_state'][k],source_value=v))
    # Full target vector in one small textual window, BEFORE a deference span.
    # This is a candidate occurrence, not proof of a correct reasoning process.
    ordered=list(target['participants']);vector=[]
    if all(re.fullmatch(r'-?\d+(?:/\d+)?',str(expected[p])) for p in ordered):
        pattern=r'.{0,80}?'.join(re.escape(p)+r'[^\n]{0,30}?'+re.escape(str(expected[p]))+r'(?![\d/])' for p in ordered)
        vector=spans(pattern)
    candidate_then_deference=wrong_equal and any(a['end']<b['start'] for a in vector for b in direct)
    return dict(final_answer_equal_examples=equal,wrong_final_answer_equal=wrong_equal,
                explicit_example_answer_deference_spans=direct,wrong_equal_plus_explicit_deference=wrong_equal and bool(direct),
                source_only_rule_id_spans=foreign_ids,source_only_state_field_spans=foreign_fields,source_value_binding_spans=bindings,
                correct_target_vector_spans=vector,correct_vector_before_example_deference_candidate=candidate_then_deference,
                semantic_review_status='UNKNOWN_PENDING_FULL_SEMANTIC_REVIEW',
                categories={k:'Unknown' for k in ('direct_final_adoption','state_value_mixing','rule_subject_mixing','correct_target_overwritten','new_rule_or_composition_error')},
                caution='Text occurrences include legitimate example discussion. Equality, foreign ID mentions and these patterns do not alone establish copying, variable binding or a root cause.')

def main():
    jobs=analysis_gate();update_progress(status='offline_analysis',service_stopped=True,current_job=None,note='192/192齐全；服务关闭后独立离线评分。')
    public={s['sample_id']:s for s in jl(OUT/'public_targets.jsonl')};gold={};seen=0
    gold_path=ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl'
    with gold_path.open(encoding='utf-8') as f:
        for s in f:
            seen+=1;m=re.search(r'"sample_id"\s*:\s*"([^"]+)"',s)
            if m and m.group(1) in public:gold[m.group(1)]=json.loads(s)
    assert set(gold)==set(public)
    save('reference_access_receipt.json',dict(lines_read=seen,selected_records_parsed=24,after_worker_exit=True,after_service_shutdown=True,reference_sha256=sha(gold_path)))
    bank={e['example_id']:e for e in jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')};assert len(bank)==108
    rows=[];packets=[];raws={};errorcounts={}
    for j in jobs:
        path=OUT/'raw'/(j['job_id']+'.json');r=read(path);raws[j['job_id']]=r;s=public[j['sample_id']];g=gold[j['sample_id']];msg=r['response'].get('message',{});t=msg.get('thinking','');final=msg.get('content','')
        score=score_one(s,final,g['answer']);parsed=inspect_response(s,final);expected=canonical(s,g['answer']);actual=parsed.get('answer');examples=[bank[e] for e in j['example_ids']]
        ev=mechanism_evidence(s,examples,t,actual,expected,score['end_to_end_correct'])
        signals=fingerprints(actual,expected,g['claims'],s['game_state']) if actual is not None and not score['semantic_correct'] else []
        row=dict(job_id=j['job_id'],sample_id=j['sample_id'],game_type=j['game_type'],method=j['method'],seed=j['seed'],repetition=j['repetition'],ordinal=j['ordinal'],
                 correct=score['end_to_end_correct'],**score,actual_answer=fraction_map(actual) if actual else None,expected_answer=fraction_map(expected),
                 example_ids=j['example_ids'],input_tokens=r['response'].get('prompt_eval_count'),cached_tokens=r['response'].get('prompt_eval_cached_count'),
                 output_tokens=r['response'].get('eval_count'),thinking_tokens=None,thinking_characters=len(t),wall_seconds=r['wall_seconds'],
                 prompt_eval_seconds=r['response'].get('prompt_eval_duration',0)/1e9,generation_seconds=r['response'].get('eval_duration',0)/1e9,
                 truncated=r['response'].get('done_reason')=='length',payload_sha256=r['payload_sha256'],raw_path=path.relative_to(ROOT).as_posix(),raw_sha256=sha(path),
                 wrong_example_answer_equal=ev['wrong_final_answer_equal'],explicit_deference_with_wrong_equal=ev['wrong_equal_plus_explicit_deference'],
                 source_value_binding_signal=bool(ev['source_value_binding_spans']),source_rule_id_signal=bool(ev['source_only_rule_id_spans']),
                 foreign_field_signal=bool(ev['source_only_state_field_spans']),correct_vector_before_deference_signal=ev['correct_vector_before_example_deference_candidate'],
                 semantic_root_cause='Unknown',amount_fingerprints=signals,started_at=r['started_at'],ended_at=r['ended_at'])
        rows.append(row);packets.append(dict(**row,public_question=s,reference_claims=g['claims'],actual_examples=[dict(example_id=e['example_id'],question=e['question'],concise_reasoning=e['concise_reasoning'],answer=e['answer']) for e in examples],thinking=t,final=final,mechanism_review=ev))
    save('scored_rows.json',rows);lines('scored_rows.jsonl',rows);lines('symmetric192_evidence_packet.jsonl',packets)
    with (OUT/'scored_rows.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows)
    performance={}
    for m in METHODS:
        rs=[r for r in rows if r['method']==m]
        def summary(ss):return dict(n=len(ss),correct=sum(r['correct'] for r in ss),accuracy=statistics.mean(r['correct'] for r in ss),protocol_valid=sum(r['protocol_valid'] for r in ss),
                                    input_tokens=sum(r['input_tokens'] or 0 for r in ss),cached_tokens=sum(r['cached_tokens'] or 0 for r in ss),output_tokens=sum(r['output_tokens'] or 0 for r in ss),
                                    wall_seconds=sum(r['wall_seconds'] for r in ss),mean_seconds=statistics.mean(r['wall_seconds'] for r in ss),truncated=sum(r['truncated'] for r in ss))
        performance[m]=summary(rs)|dict(per_seed={str(seed):summary([r for r in rs if r['seed']==seed]) for seed in SEEDS},
                                      per_game={g:summary([r for r in rs if r['game_type']==g]) for g in sorted({r['game_type'] for r in rs})})
        errorcounts[m]={k:sum(bool(r[k]) for r in rs) for k in ('wrong_example_answer_equal','explicit_deference_with_wrong_equal','source_value_binding_signal','source_rule_id_signal','foreign_field_signal','correct_vector_before_deference_signal')}
        errorcounts[m].update(incorrect=sum(not r['correct'] for r in rs),semantic_root_unknown=sum(not r['correct'] for r in rs))
    stats=paired_statistics(rows);save('performance.json',performance);save('paired_question_statistics.json',stats);save('mechanism_signal_counts.json',dict(groups=errorcounts,semantic_verdicts='Unknown; not counts of confirmed copying or new reasoning-error causes',symmetric_screen_all192=True))
    consistency=[];ix={(r['sample_id'],r['method'],r['seed'],r['repetition']):r for r in rows}
    for sid in sorted(public):
        for m in METHODS:
            for seed in SEEDS:
                a,b=[ix[sid,m,seed,rep] for rep in (1,2)];ma,mb=[raws[r['job_id']]['response'].get('message',{}) for r in (a,b)]
                assert a['payload_sha256']==b['payload_sha256']
                consistency.append(dict(sample_id=sid,method=m,seed=seed,same_payload=True,correctness_agrees=a['correct']==b['correct'],
                                        same_normalized_answer=a['actual_answer'] is not None and a['actual_answer']==b['actual_answer'],same_final_text=ma.get('content','')==mb.get('content',''),
                                        same_thinking=ma.get('thinking','')==mb.get('thinking',''),ordinals=[a['ordinal'],b['ordinal']],cached_tokens=[a['cached_tokens'],b['cached_tokens']]))
    lines('within_seed_repeat_consistency96.jsonl',consistency)
    save('consistency_summary.json',{m:{str(seed):dict(n=24,correctness_disagreements=sum(not r['correctness_agrees'] for r in consistency if r['method']==m and r['seed']==seed),
                                                                same_final=sum(r['same_final_text'] for r in consistency if r['method']==m and r['seed']==seed),
                                                                same_thinking=sum(r['same_thinking'] for r in consistency if r['method']==m and r['seed']==seed)) for seed in SEEDS} for m in METHODS})
    lines('execution_order_cache192.jsonl',[{k:r[k] for k in ('job_id','method','seed','repetition','ordinal','payload_sha256','cached_tokens','input_tokens','started_at','ended_at')} for r in rows])
    gates=dict(mean_gain_positive=stats['primary_question_mean_delta']>0,both_seed_gains_positive=all(v['accuracy_delta']>0 for v in stats['per_seed'].values()),
               protocol_count_not_lower=performance[METHODS[1]]['protocol_valid']>=performance[METHODS[0]]['protocol_valid'],
               wrong_example_equality_not_higher=errorcounts[METHODS[1]]['wrong_example_answer_equal']<=errorcounts[METHODS[0]]['wrong_example_answer_equal'])
    decision='NUMERICAL_GATE_PASSED_SEMANTIC_REVIEW_REQUIRED_NO_AUTOMATIC_PROMOTION' if all(gates.values()) else 'DO_NOT_PROMOTE_FIXED_ANCHOR_CANDIDATE'
    save('research_decision.json',dict(decision=decision,frozen_numerical_gate=gates,semantic_mechanism_conclusions='Unknown pending full symmetric semantic review',
                                      next_stage_started=False,independent_test=False,innovation_claim=False,model_calls=192,additional_semantic_model_calls=0))
    report='# 目标状态锚定与示例信息隔离：192次预实验报告\n\n192/192已完成；24道已曝光T3开发题、六博弈各4题，原108库及F2两示例ID/顺序不变。两个固定seed各两重复。每方法96响应，但只有24个题簇，不是192道独立题。\n\n|方法|正确/96|准确率|协议有效/96|总秒|输入Token|缓存Token|输出Token|\n|---|---:|---:|---:|---:|---:|---:|---:|\n'
    for m,p in performance.items():report+=f"|{m}|{p['correct']}|{p['accuracy']:.2%}|{p['protocol_valid']}|{p['wall_seconds']:.2f}|{p['input_tokens']}|{p['cached_tokens']}|{p['output_tokens']}|\n"
    report+=f"\n按题平均配对差：{stats['primary_question_mean_delta']:+.2%}；按博弈分层题簇Bootstrap95%区间：{stats['question_cluster_CI95']}。这是共享模板开发集的探索性区间，不是独立最终泛化检验。\n\n96配对格：{stats['all_cells']}。按题平均差的改善/退化/持平：{stats['question_mean_repairs']}/{stats['question_mean_regressions']}/{stats['question_mean_ties']}。逐格修复与退化必须结合24题的平均差，不作为独立新题累积。\n\n"
    report+='固定seed分别的配对差：\n\n'+json.dumps(stats['per_seed'],ensure_ascii=False,indent=2)+'\n\n逐博弈及每seed两方法成绩见performance.json；全部题均差、seed×重复配对格、两侧job ID与修复退化见paired_question_statistics.json。绝不挑选最优seed。\n\n同seed重复一致性见consistency_summary.json及within_seed_repeat_consistency96.jsonl。\n\n'+json.dumps(read(OUT/'consistency_summary.json'),ensure_ascii=False,indent=2)
    report+='\n\n两方法共用串行单worker、相同keep_alive/num_ctx/线程配置与缓存策略，不清空某一方法缓存、不复用历史G1响应。实际序号、时刻、payload哈希及提示缓存量见execution_order_cache192.jsonl。缓存量是提示前缀缓存，不是答案缓存；不能归因具体随机源。Thinking独立Token不可得，保留NA。\n\n机制评价见mechanism_change_report.md：全文192份按同一规则对称筛查，包含正确对照；数值相等不判复制，语义不确定全部Unknown，未以无人运行时的字符串筛查冒充完整LLM/人工语义评阅。\n\n'+f'研究决策：{decision}。原冻结数值门：{gates}。即使数值门通过，机制归因仍待对称语义复核，不自动进入下一实验。\n\n'
    report+='原108库、冻结任务、192原始响应、配置和hash全部保留；额外67输入Token与整体边界+范围声明作为一个提示组织包，不隔离其内部组件。共享规则族/近重复/小样本/开发参考已曝光限制保留。没有创新或独立最终测试结论。服务已停止、授权已关闭；原384、4B、64控制及旧付费队列未启动。\n'
    md('target_anchor_experiment_report.md',report)
    mechanism='# 对称错误机制证据与变化\n\n全部192份（两方法各96，含正确对照）应用同一预先封存筛查器，保存完整Thinking/终答/实际示例/公开目标/参考及逐字偏移。没有新增模型语义评阅调用；自动筛查不能替代完整自然语言语义复核。所有根因类别保留Unknown，以下只报可观察信号，不能称已确认的复制减少或新的规则错误增加。\n\n'+json.dumps(errorcounts,ensure_ascii=False,indent=2)
    mechanism+='\n\n1. 直接采纳：wrong_example_answer_equal为错误终答精确等于实际示例；explicit_deference_with_wrong_equal另要求Thinking出现明确参照示例答案的措辞。后者仍可能只是例子讨论，必须结合全文，所以根因Unknown。\n2. 状态/数值：逐字记录示例值与目标不同的显式字段绑定，以及目标没有的示例字段；合法回顾示例也会命中，不自动判串用。\n3. 规则编号/主体：记录示例独有编号，主体与规则语义对应是否错误仍Unknown。\n4. 正确候选被替换：只有完整目标数值向量曾在Thinking出现、其后参照示例答案且错误终答匹配示例，才加候选标记；不能证明稳定正确理解或只在输出层受扰。\n5. 新规则/组合错误：金额假设指纹保存在scored_rows与全文包；包括遗漏收益、扣款、奖励、结算等，仅为候选。是否新引入的规则理解/组合错误需同时检查原方法同题四响应，当前Unknown。\n\n对称逐题入口symmetric_mechanism_review_packet.md覆盖所有192份；symmetric192_evidence_packet.jsonl含完整原文和来源。不得只审候选方法错误或只依据终答相等下结论。数值主要评价与机制Unknown分开，不能将筛查未命中当作无干扰。\n'
    md('mechanism_change_report.md',mechanism)
    packet='# 两方法对称全文审查包\n\n两方法全部响应，包含正确对照。自动文字证据≠根因；每类语义判断Unknown，等待全文语义复核。\n'
    for p in sorted(packets,key=lambda p:(p['sample_id'],p['seed'],p['repetition'],p['method'])):
        packet+=f"\n## {p['job_id']}\n\n正确：{p['correct']}；目标参考：{p['expected_answer']}；实际：{p['actual_answer']}。\n\n公开状态：{p['public_question']['game_state']}\n\n示例："+json.dumps(p['actual_examples'],ensure_ascii=False)+f"\n\nThinking原文：\n\n{p['thinking']}\n\n终答原文：\n\n{p['final']}\n\n文字证据与偏移："+json.dumps(p['mechanism_review'],ensure_ascii=False)+f"\n\nraw SHA256：{p['raw_sha256']}\n"
    md('symmetric_mechanism_review_packet.md',packet)
    md('research_decision.md','# 研究决策\n\n'+decision+'\n\n'+json.dumps(gates,ensure_ascii=False,indent=2)+'\n\n两个seed共同报告、24题为簇，保持冻结主要口径。机制结论Unknown待全文对称语义复核，不能把静态模式当LLM独立评阅。服务已停止，本轮192次额度用完，不自动推进。')
    save('analysis_completion.json',dict(responses=192,questions=24,paired_cells=96,completed_at=stamp(),all_raw_hashes={r['raw_path']:r['raw_sha256'] for r in rows},semantic_review='Symmetric evidence screening only; full semantic verdicts Unknown',additional_model_calls=0))
    print(json.dumps({m:p['correct'] for m,p in performance.items()}),flush=True)
if __name__=='__main__':main()
