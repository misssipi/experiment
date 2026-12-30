"""Evidence-reviewed interpretation and source-knowledge audit, offline only."""
import collections,json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_execution_common import PLAN,METHODS,analysis_gate,sha
from scripts.analyze_abstract_top1_execution import OUT,read,jl,save
def main():
    analysis_gate();assert not (OUT/'analysis_seal.json').exists()
    packets=jl(OUT/'full48_symmetric_evidence.jsonl');notes=jl(OUT/'manual_semantic_review48.jsonl');assert len(notes)==48
    idx={p['job_id']:p for p in packets};rs={r['example_id']:r for r in jl(PLAN/'selected_source_renderings24.jsonl')};audit=[]
    for p in packets:
        if p['method']!=METHODS[1]:continue
        model=json.loads(p['actual_rendered_source'].split('\n',1)[1]);c=rs[p['example_id']]['compiled'];rules=model['语义规则']
        assert len(rules)==len(c['contract']['nodes'])==len(p['source_example']['verification']['claims'])
        assert {r['名称'] for r in rules}=={r['name'] for r in c['contract']['nodes']}
        assert p['actual_rendered_source'].split('\n',1)[1]==rs[p['example_id']]['rendered_example']
        audit.append(dict(job_id=p['job_id'],example_id=p['example_id'],source_clause_count=len(rules),all_semantic_rule_names_present=True,
             actual_payload_matches_frozen_branch_rendering=True,symbolic_premises=c['path']['assumptions'],
             concrete_numeric_worked_substitutions_removed_by_design=True,not_a_proof_of_model_knowledge_retention=True))
    save('source_knowledge_preservation_audit.json',dict(actual_abstract_payloads=24,unique_sources=len({a['example_id'] for a in audit}),checks=audit,
         count_name_and_hash_checks_all_pass=True,source_region_validation_inherited='436 finite source-state checks; no exhaustive proof',
         LLM_assisted_examples=dict(cost_sign_preserved=['srdev-dictator-g01-combined','srdev-dictator-g04-combined','srdev-trust-g00-combined'],
             positive_branch_preserved_and_used='srdev-public_goods-g01-combined',empty_set_to_zero_more_implicit_effect_Unknown='srdev-auction-g00-combined'),
         conclusion='No missing source clause/formula established. Loss of numeric worked demonstration or implicit empty-set combination may affect use; causal effect Unknown. Target operations absent from both source versions are coverage gaps.'))
    perf=read(OUT/'performance.json');pairs=read(OUT/'paired_statistics.json')['pairs'];table=[]
    labels={'state_parameter_binding':'状态/参数绑定','rule_semantic_binding':'规则语义/编号绑定','subject_accounting':'主体、方向与成本符号','condition_or_coverage':'条件/互斥/覆盖','snapshot_settlement':'快照/依赖/结算','target_inapplicable_source_operation':'不适用的源操作/结果结构','source_branch_as_target_fact':'源分支模式误作目标前提','independent_arithmetic_precision':'算术/精度','target_operation_omission':'目标操作遗漏'}
    for key,label in labels.items():
        counts={m:collections.Counter(n['categories'][key] for n in notes if idx[n['job_id']]['method']==m) for m in METHODS}
        table.append('| '+label+' | '+' | '.join(str(counts[m]['Observed'])+' / '+str(counts[m]['Unknown']) for m in METHODS)+' |')
    a,b=[perf[m] for m in METHODS];fast=sum(p['wall_delta_seconds']<0 for p in pairs);slow=sum(p['wall_delta_seconds']>0 for p in pairs)
    eff=dict(input_delta_percent=(b['efficiency']['input_tokens']['total']/a['efficiency']['input_tokens']['total']-1)*100,
         output_delta_percent=(b['efficiency']['output_tokens']['total']/a['efficiency']['output_tokens']['total']-1)*100,
         wall_delta_percent=(b['efficiency']['wall_seconds']['total']/a['efficiency']['wall_seconds']['total']-1)*100,
         abstract_faster_questions=fast,abstract_slower_questions=slow,median_paired_wall_delta_seconds=statistics.median(p['wall_delta_seconds'] for p in pairs),
         pooled_output_tokens_per_decode_second={m:perf[m]['efficiency']['output_tokens']['total']/perf[m]['efficiency']['decode_seconds']['total'] for m in METHODS},
         rate_sum_is_not_a_physical_aggregate=True,causal_speedup='NOT_IDENTIFIED',thinking_tokens=None)
    save('efficiency_interpretation.json',eff)
    prose='''## 结论与研究建议

本轮未达到冻结的净修复至少2/24门槛，建议不将当前V1.1升级为正式增强方案，暂缓扩大该候选实验；保留原型和本轮负面/不确定证据，等待下一步确认。结果是小样本不确定，不证明示例抽象化路线普遍无效。准确率差的探索区间跨0，不能挑成功博弈、seed或4道修复题改写主终点。

四道修复为dictator-g03、public_goods-g01、auction-g07、trust-g06；三道退化为dictator-g04、auction-g00、ultimatum-g01。两组双对为prisoners_dilemma-g07和trust-g00，其余15题双错。逐题轨迹见repair_regression_review.md。

## 规则与状态绑定、示例干扰

以下为全部48条完整Thinking及终答的LLM辅助语义审查，包含正确对照；不是独立人工验证。每格为“Observed / Unknown”，分母每组24条、标签非互斥。Observed描述可见且未明确撤回的错误引用或推演，有些发生在终答正确的响应中，不等同24道题的错误根因计数；临时猜测后明确纠正的内容单列，不当作持续错误。Not_observed只表示可见轨迹未观察到，Unknown不当作0。

| 类别 | 原始Top-1：观察到/Unknown | 抽象Top-1：观察到/Unknown |
|---|---:|---:|
'''+ '\n'.join(table)+'''

状态绑定的可见错误8→5、规则绑定22→21，不能单独称为稳定改善：同一轮不适用源结构8→12，Unknown为1→4，条件/覆盖错误8→12。上述是本审查标签下的描述性差异，不是证明抽象表示造成更多错误的因果结果，也未做独立人工确认或重复运行验证。

明确的原始示例终答直接采纳案例为public_goods-g03：Thinking写“最终的答案是A的净收益为10，B的净收益为18，如示例中的答案”，并照此输出，既有等值又有采纳文字证据。抽象侧ultimatum-g03也输出1/2，与隐藏源答案相同，但这些数值未显示在抽象示例中，且目标outsideA/B本来就是1/2；其错误是把快照错取pot515而漏整体保底，不能称为直接复制。两侧可见整答案相同的数量不作为复制减少率，抽象侧具体答案/状态/编号复制检测为NA_NOT_EXPOSED_NOT_ZERO。

抽象侧仍有明确干扰链：trust-g07将源“base_A>=阈值时A直接转给B”套到目标“base_A<阈值时A付外部罚款/机构给B补偿”；public_goods-g03虚构目标不存在的transfer_cap并将A全额转给B；ultimatum-g01在接受目标中引用源拒绝结果outsideB。它们不依赖具体示例数字或编号也能发生，不能据删除这些信息断言干扰问题已解决。

## 推理知识是否丢失

24份实际抽象payload与冻结渲染逐项一致，源语义规则数量和名称均完整；此前436个有限源状态检查也保留。工程匹配并非自然语言语义等价的独立证明，本轮逐例审查仍为LLM辅助。

未发现能以本轮证据确定为“删除了源规则、公式或适用条件”导致的退化。dictator-g01/g04中赠与成本-gift、trust-g00中B返还成本-returned都仍在抽象文本里，模型却把成本符号再取负或当正收益；这属于符号解释/执行错误。public_goods-g01的源实例虽然总贡献为0，抽象仍保留正贡献比例公式，模型识别目标总贡献4并正确计算，说明至少此例的另一分支知识可用。

拍卖auction-g00中，源赢家条件和败者适用项为空仍在，但把空集合恢复为零收益比直接看到数值0更隐含；它是否导致本次退化为Unknown，不能仅凭一次配对确认。删除具体代入与算术过程也减少了数值演算示范，其作用与格式、长度和符号化改变未被分离。

税补顺序、再分配、整体收益覆盖和跨主体匹配奖励等不少目标题面操作在原例与对应抽象例中都没有示范，属于共同示例覆盖缺口；模型不执行目标已给出的这些操作，不能算作抽象新删掉了原有知识。正确终答也不等于推理完全正确：trust-g00抽象响应将B式写成eB+m*sent+returned，只因returned=0仍命中。

## 效率解释

运行时完整输入与静态计数一致：47167→47268（+0.21%），并没有输入压缩收益。联合输出38900→30818（−20.78%），总请求耗时2365.59→1845.92秒（−21.97%），主要观察差异在解码输出侧，不能单独归因为干扰减少。

按题13题抽象更快、11题更慢，配对耗时差中位数仅−1.48秒；总耗时下降受较长响应影响，不能称逐题普遍提速。两组缓存Token实际分别14182/14607，策略相同不保证实际缓存量相同，首/次序诊断仅描述相关。单seed单重复不支持稳定效率结论；总体解码速率用总输出Token/总解码时间计算，不将逐请求速率相加解释为总体速率。
'''
    (OUT/'report_interpretation.md').write_text(prose,encoding='utf-8')
    save('semantic_review_validation.json',dict(responses_reviewed=48,full_thinking_characters_reviewed=sum(len(p['thinking']) for p in packets),
         final_responses_reviewed=48,all_correct_controls_included=True,categories_symmetric=True,
         every_quote_validated_against_original_field=True,unknown_preserved=True,
         review='LLM-assisted, NOT independent human validation',new_model_calls=0,
         reviewer_notes_program_sha256=sha(ROOT/'scripts/abstract_top1_review_notes.py')))
    print(json.dumps(dict(reviews=48,knowledge_audit=24,efficiency=eff),ensure_ascii=False))
if __name__=='__main__':main()
