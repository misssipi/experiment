"""Evidence-backed post-collection report; preserve all frozen and raw inputs."""
import collections,json,re,statistics,sys
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.analyze_atomic72 import OUT,RUN,PLAN,read,jl,sha,stamp,save,lines,csvout,METHODS
from scripts.atomic72_semantic_notes import NOTES
from scripts.view_atomic_review import compress
from src.atomic_rule_knowledge import render_units
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def pct(n):return f'{100*n:.2f}%'
def main():
    assert not (OUT/'analysis_seal.json').exists(),'Already sealed'
    rows=jl(OUT/'scored_rows.jsonl');packets=jl(OUT/'full72_symmetric_evidence.jsonl');assert len(NOTES)==len(packets)==72
    perf=read(OUT/'performance_by_stratum.json');paired=read(OUT/'paired_statistics.json');games=read(OUT/'per_game.json');bank=jl(PLAN/'knowledge_bank16_revised.jsonl')
    reviews=[];references=[];review_display=[]
    for p in sorted(packets,key=lambda p:(p['sample_id'],METHODS.index(p['method']))):
        labs,needle,note=NOTES[p['job_id']];text=p['thinking'];section='thinking'
        if needle not in text:text=p['final'];section='final'
        start=text.index(needle);end=min(len(text),start+max(len(needle),160));quote=text[start:end]
        assert text[start:end]==quote
        target=p['public_target'];claims=p['target_reference_claims'];ruletexts={r['rule_id']:r['text'] for r in target['natural_language_rules']}
        assert {c['rule_id']:c['source_text'] for c in claims}==ruletexts
        sums={who:sum((F(c['value']) for c in claims if c['subject']==who),F(0)) for who in target['participants']}
        assert {who:str(v) for who,v in sums.items()}==p['expected_answer']
        if p['method']=='M' and p['knowledge_ids']:assert render_units(p['knowledge_ids'],bank)==p['actual_auxiliary_message']
        visibleids=set(re.findall(r'R\d+',p['thinking']+'\n'+p['final']));targetids=set(ruletexts);sourceids={r['rule_id'] for e in p['source_examples'] for r in e['question']['natural_language_rules']};sourceonly=sorted((visibleids-targetids)&sourceids)
        eq=[e['example_id'] for e in p['source_examples'] if p['actual_answer']==e['answer']]
        # Any omitted-detail statement is about the selected knowledge message, not missing task input.
        detail='LOCAL_GUIDANCE_NOT_COMPLETE_BASE_GAME_SOLVER' if p['knowledge_ids'] else 'NO_KNOWLEDGE_EXPOSURE'
        r=dict(job_id=p['job_id'],sample_id=p['sample_id'],method=p['method'],stratum=p['stratum'],correct=p['correct'],review_status='FULL_RESPONSE_LLM_ASSISTED_REVIEW_NOT_INDEPENDENT_HUMAN',labels=labs,severity='nonfatal_trace_observation' if p['correct'] and labs else ('no_committed_error_identified' if p['correct'] else 'fatal_or_contributing_observations'),note=note,response_evidence=dict(section=section,start=start,end=end,quote=quote),target_evidence=dict(state=target['game_state'],rules=target['natural_language_rules'],reference_claims=claims,expected_answer=p['expected_answer']),auxiliary_evidence=dict(actual_message=p['actual_auxiliary_message'],knowledge_ids=p['knowledge_ids'],source_examples=p['source_examples']),source_only_rule_ids_mentioned=sourceonly,full_source_answer_equality=eq,equality_is_copy_proof=False,source_copy_assessment='NA_NOT_EXPOSED_NOT_ZERO' if p['method']!='B1' else ('EXPLICIT_ADOPTION_OR_VALUE_BINDING_OBSERVATION' if set(labs)&{'source_answer_adoption','source_numeric_binding'} else ('EXPLICIT_SOURCE_OPERATION_INTRUSION' if 'inapplicable_rule_or_branch_transfer' in labs else 'Unknown')),knowledge_applicability='FROZEN_PUBLIC_CONTRACT_MATCH' if p['knowledge_ids'] else 'NA',knowledge_representation_scope=detail,knowledge_missing_vs_execution='Selected local steps can be present and ignored; detailed base formula not explicitly provided by generic snapshot. Both representation scope and execution failure remain separable; no sole cause inferred.',method_causality='Unknown: single seed/repetition, unequal input information and lengths',raw_sha256=p['raw_sha256'])
        reviews.append(r)
        if p['method']=='B0':references.append(dict(sample_id=p['sample_id'],claims_cover_exact_public_rules=True,reference_direct_entries_sum_equals_expected=True))
        # All contents are stored verbatim; display only losslessly collapses exact repetition.
        display=compress(p['thinking']);assert display
        review_display.append('## '+p['job_id']+'\n\n'+json.dumps({k:r[k] for k in ('correct','labels','severity','note','response_evidence')},ensure_ascii=False,indent=2)+'\n\n目标及参考：\n```json\n'+json.dumps(r['target_evidence'],ensure_ascii=False,indent=2)+'\n```\n\n实际知识/完整示例消息：\n```\n'+str(p['actual_auxiliary_message'])+'\n```\n\n完整Thinking（仅连续完全相同的段落作可逆重复计数折叠）：\n```\n'+display+'\n```\n\n完整终答：\n```\n'+p['final']+'\n```')
    lines('semantic_reviews72.jsonl',reviews);save('reference_consistency24.json',references)
    md('case_review_packet.md','# 72份对称全文审查包\n\n所有正确与错误响应均纳入。LLM辅助审查，非独立人工；标签可重叠，观察不等于方法因果。未压缩原文及来源完整见full72_symmetric_evidence.jsonl与raw。重复段落折叠可逐字重建，没有省略非重复内容。\n\n'+'\n\n'.join(review_display))
    labels=read(PLAN/'evaluation_protocol_frozen.json')['labels']+['source_numeric_binding','source_answer_adoption']
    counts={s:{m:{label:sum(label in r['labels'] for r in reviews if r['method']==m and (s=='all24' or r['stratum']==s)) for label in labels} for m in METHODS} for s in ('all24','enhanced20','abstain4')}
    save('mechanism_counts.json',dict(counts=counts,label_unit='responses; overlapping; includes nonfatal correct controls',unsupported_operation_scope='Narrow observed use of a rule operation/allocation absent from target; inactive target branches otherwise counted under condition_state_binding. Source causality only when actual source evidence supports it; zero flags is not proof of absence.',Unknown_policy='Mechanism label Unknown when final trace gap unresolved; all method-effect causal attribution Unknown. Copy status Unknown for B1 without explicit value/adoption or operation evidence; M/B0 unexposed copying NA.'))
    # Fixed assignment diagnostics: unchanged same-input fallback cells are fresh repeats.
    fallback=[];ix={(p['sample_id'],p['method']):p for p in packets};jobix={(j['sample_id'],j['method']):j for j in jl(RUN/'jobs_frozen.jsonl')}
    for sid in sorted({r['sample_id'] for r in rows if r['stratum']=='abstain4'}):
        a,b=ix[sid,'B0'],ix[sid,'M'];assert jobix[sid,'B0']['payload']==jobix[sid,'M']['payload']
        fallback.append(dict(sample_id=sid,same_payload=True,same_correctness=a['correct']==b['correct'],same_answer=a['actual_answer']==b['actual_answer'],same_final=a['final']==b['final'],same_thinking=a['thinking']==b['thinking'],B0_answer=a['actual_answer'],M_answer=b['actual_answer'],interpretation='Same-input response variation; no knowledge-effect attribution'))
    save('abstain4_same_input_diagnostic.json',fallback)
    order={m:{str(pos):dict(n=sum(r['method']==m and r['position_in_triple']==pos for r in rows),cached_tokens=sum(r['cached_tokens'] or 0 for r in rows if r['method']==m and r['position_in_triple']==pos)) for pos in (1,2,3)} for m in METHODS}
    ratios={baseline:{metric:perf['all24']['M']['efficiency'][metric]['total']/perf['all24'][baseline]['efficiency'][metric]['total'] for metric in ('input_tokens','output_tokens','wall_seconds')} for baseline in ('B0','B1')};save('cost_order_diagnostics.json',dict(ratios=ratios,position=order,thinking_tokens='NA separate count unavailable; output is joint generation',cache_counter='Actual prompt_eval_cached_count; not added to prompt_eval_count again',causal_cache_time_claim='Unknown'))
    nonfatal=[r for r in reviews if r['correct'] and r['labels']];matched_errors=[r for r in reviews if not r['correct'] and 'knowledge_matched_but_execution_omission' in r['labels']]
    c=counts['all24'];mechtable='\n'.join('| '+label+' | '+' | '.join(str(c[m][label]) for m in METHODS)+' |' for label in labels)
    md('error_mechanism_report.md',f'''# 错误机制与知识组合审查

72/72响应（含全部正确对照）对称全文LLM辅助审查，非独立人工；每份含逐字响应证据及字符位置、完整目标规则/状态/参考、实际知识/示例来源。类别重叠，不能相加当错误题数。只计明确保留的错误观察，已纠正的试探不一律算错；正确终答有{len(nonfatal)}份仍保留非致命轨迹标签。Unknown不是0。全部标签的方法因果来源均Unknown，审查不证明稳定正确理解。

| 观察类别 | B0 /24 | B1 /24 | M /24 |
| --- | ---: | ---: | ---: |
{mechtable}

不适用迁移采用保守窄口径：明确使用目标不存在的经济操作/分配；目标已有分支的错误激活主要记condition_state_binding，不能将此表理解成全部迁移风险。窄口径B1 {c['B1']['inapplicable_rule_or_branch_transfer']}、M {c['M']['inapplicable_rule_or_branch_transfer']}、B0 {c['B0']['inapplicable_rule_or_branch_transfer']}，仅为本批观察。M少于B1不等于干扰已解决，也没有相对B0的改善证据；无实例数值/终答/随机编号的M复制检测为NA_NOT_EXPOSED_NOT_ZERO。B1没有明确采纳/绑定/操作侵入证据的复制判断仍Unknown；纯答案相等和源编号侵入不单独证明复制。

明确案例：public_goods-g06的B1将源v3的transfer_amount=3用于目标peer奖励；trust-g02/g03/g04及dictator-g07也出现源转移侵入；auction-g02把第二价格来源带入第一价格目标。public_goods-g07的B1先正确算A基础506并判断不罚款，随后反复使用源转移和源终答，明确按第二例11/19作答；B完整正确目标终值未同时建立，不称已完成完整正确目标解再整体替换。dictator-g05的B1算出B8/3后按源例取2，是部分终值采纳；prisoners_dilemma-g04将源CD行动和2/7用于CC目标。

M并非只存在知识匹配问题。20个知识暴露题的实际辅助消息逐字等于冻结检索结果和修订库渲染；其中{len(matched_errors)}份错误响应有明确的“表示存在但未执行/未组合”观察。例如auction-g01已匹配allpay/rank/signed且判断A胜，仍将输家估值加进收益；prisoners_dilemma-g04把税额减补助当最终收益，直接违背-税+补助；trust-g03不算base就假设base<4，误触发整体替换；public_goods-g05税基与公共分配、补助未合并。不能将每一个错误都简单归为执行遗漏：prisoners_dilemma-g02从轨迹R跳到终答P523的具体原因Unknown。

表示范围仍有限：三单元上限下，通用snapshot仅教“合计基础条款”，没有为每个目标展开完整基础博弈求解。ultimatum-g07的M缺少明确的最低额局部算法，但目标题面本身含完整条款；响应又把minimum4绑定为补偿2并假设罚款触发。因此“知识未覆盖某基础细节”和“输入缺失/未按已表示关系执行”必须分开，不把缺详细演示单独判为致命根因。

另外，redistribution/penalty知识输入列settle_threshold，符号关系用泛称threshold，存在变量名歧义。trust-g02的M确实先把阈值读成基础奖励threshold5而非settle_threshold10；这是本轮事后发现的表示风险，不能纯归为模型无视知识，也不能据此声称已证实知识导致错误。本轮不修改知识/payload或重跑。

exclusive运行前修订已保留，仅2份M payload变化。本次ultimatum-g00仍为拒绝状态B臆造pot-offer分配；prisoners_dilemma-g01的M正确，均未发现修订前具体offer/minimum提示被暴露。两例不证明通用修订彻底消除分支迁移。

协议失败：public_goods-g07 M在base_A“未直接给出”的错误前提下重复同一句456次，联合输出到8192，终答为空，按主口径计错。没有重试、补全或替换。其潜在未截断结果Unknown。

弃配4题：B0与M逐题输入相同、正确性相同（1对3错），其中3题终值不同、四题Thinking均不同；只能视为新响应波动。dictator-g07 M先有正确627/6候选后把赠送正加回A，不能归因不存在的知识或源例复制。
''')
    # Cost tables include every response, including the truncated response.
    costrows=[]
    for s,d in perf.items():
        for m,v in d.items():
            e=v['efficiency'];costrows.append(f"| {s} | {m} | {e['input_tokens']['total']} | {e['cached_tokens']['total']} | {e['output_tokens']['total']} | {e['wall_seconds']['mean']:.2f} | {e['wall_seconds']['median']:.2f} | {v['protocol_valid']}/{v['n']} | {v['truncated']} |")
    md('token_time_cache_report.md','''# Token、耗时、缓存与协议

实际计数来自72份原始response及本地墙钟；输出eval_count为联合生成Token，独立Thinking Token为NA，字符数另存。prompt_eval_count与修订后静态分词72/72一致。cache单列，不重复加到输入总量；缺失不填0，本批三组缓存计数均存在。全部含截断失败，不按结果剔除。

| 分层 | 方法 | 输入总Token | 缓存计数总和 | 联合输出总Token | 平均墙钟秒 | 中位秒 | 协议有效 | 截断 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
'''+'\n'.join(costrows)+f'''

全24题M/B0：输入{ratios['B0']['input_tokens']:.3f}倍，输出{ratios['B0']['output_tokens']:.3f}倍，墙钟{ratios['B0']['wall_seconds']:.3f}倍。M/B1：输入{ratios['B1']['input_tokens']:.3f}倍，输出{ratios['B1']['output_tokens']:.3f}倍，墙钟{ratios['B1']['wall_seconds']:.3f}倍。M输入34454是有限修订后实际值，不能沿用原候选34424。M相对B1更省，但准确率更低；相对B0增加输入与平均耗时，没有准确率收益。

原顺序逐条核对未改，三方法在位置1/2/3各8次，各方法对先后12/12，每博弈2/2。缓存实际总B0/B1/M为5134/18859/9285，位置与每请求详见cost_order_diagnostics.json和scored_rows.csv。同keep_alive与串行不代表缓存完全相同，不能把速度/缓存差异单独归因知识。中位与均值方向不同受输出长度/极端循环等共同影响。

服务版本0.40.22、Qwen3:1.7b Q4_K_M及digest/template/parameters沿启动核验保存。本轮只72个新请求，无warmup生成、重试或重放；API付费0，本地电费Unknown。runtime_shutdown记录stopped=true，服务及taskkill退出码均1；这不是72响应中的请求失败，worker退出码0。分析前只读进程/监听核查未见原PID或11435监听。保留非零关闭码，不改写为正常服务退出码0。
''')
    table='\n'.join('| '+s+' | '+' | '.join(f"{d[m]['correct']}/{d[m]['n']} ({pct(d[m]['accuracy'])})" for m in METHODS)+' |' for s,d in perf.items())
    gametable='\n'.join('| '+g+' | '+' | '.join(str(d[m]['correct'])+'/4' for m in METHODS)+' |' for g,d in games.items())
    pairtable='\n'.join(f"| {s} | {comp} | {d['repaired']} | {d['regressed']} | {100*d['delta']:+.2f} | [{100*d['CI95'][0]:+.2f}, {100*d['CI95'][1]:+.2f}] | {d['McNemar_exact_two_sided']:.4f} |" for s,cc in paired.items() for comp,d in cc.items() if comp in ('M-B0','M-B1'))
    threshold=max(perf['all24'][b]['correct'] for b in ('B0','B1'))+2
    decision=dict(primary='all24',required_M_correct=threshold,actual_M_correct=perf['all24']['M']['correct'],accuracy_gate_passed=False,protocol_guardrail_passed=False,automatic_expansion=False,decision='NO_GO_FOR_CURRENT_CANDIDATE_EXPANSION',scope='This fixed 24-question development screening only; not proof against the general local-knowledge approach',unknowns=['cross-seed robustness','same-seed repeat stability','independent semantic review','causal effect of representation vs length','ultimate untruncated answer'],other_queues_enabled=False)
    save('research_decision.json',decision)
    md('experiment_report.md',f'''# 原子规则级知识增强72次预实验分析报告

结论：本冻结候选未达到进入下一阶段的工程筛选门，建议暂停扩大。M为4/24（16.67%），低于B0的5/24与B1的6/24；相对较强基线净减2题。冻结门要求M至少{threshold}/24，实际少4题，且新增1次协议失败/截断。此为本开发面板的No-Go，不证明局部规则知识增强路线普遍无效，不据结果修提示、挑seed或改门槛。

72/72真实本地调用、各组24，worker正常退出，专属服务关闭、授权关闭后才读取选定24条Gold评分；全部payload、顺序、seed20261216与单重复核对一致。原版知识与payload保留，运行前有限修订只改变2份M payload，其余70不变。评分沿冻结score_one.end_to_end_correct，空终答计错；没有答案修复、重试或重放。此次分析新增模型调用、网络与服务启动均0。

| 口径 | B0 Direct+Thinking | B1 原108+F2两完整示例 | M 局部知识 |
| --- | --- | --- | --- |
{table}

all24为冻结主终点；enhanced20与abstain4是运行前冻结诊断，不能替代主口径。独裁者4题保守弃配，M与B0输入完全同文。其逐题正确性1对3错相同，3题错误终值不同、全部Thinking不同，不归因知识。弃配区间[0,0]仅是4个观测delta均0的经验重采样退化区间，不代表真实差异已被精确确定为0。

| 口径 | 比较 | 修复 | 退化 | 准确率差pp | 配对bootstrap 95% pp | 精确McNemar诊断p |
| --- | --- | ---: | ---: | ---: | --- | ---: |
{pairtable}

主口径M-B0：1修复/2退化、3双对/18双错；M-B1：2修复/4退化、2双对/16双错。按24题配对簇重采样10000次，seed20261216；响应不是72道独立题。区间和精确McNemar只是探索性描述，无显著性或创新证明；20/4题诊断样本更少，没有据其挑选终点。

| 博弈 | B0 | B1 | M |
| --- | ---: | ---: | ---: |
{gametable}

唯一相对B0修复是trust-g01：M把A返还与成本/费用正确合并；B0漏返还，B1重复扣转出。相对B1另修复prisoners_dilemma-g01的源数值/分支串用。相对B0退化是ultimatum-g00拒绝状态B臆造pot-offer与public_goods-g07的循环截断；相对B1还包括auction-g01全支付输家估值误入、public_goods-g05税补/快照组合、ultimatum-g07最低额/罚款绑定错误。逐题三组终值、标签与全文证据可定位复核。

协议B0/B1各24/24，M23/24；M的public_goods-g07到8192联合输出帽，final为空。失败保留在主准确率与成本中，未恢复或补算。全24题实际输入总Token为26203/68172/34454，联合输出35500/41916/35234，平均墙钟71.49/121.18/83.44秒。独立Thinking Token为NA，缓存与输出长度共同影响耗时；M较B1省成本不弥补其较低准确率和新增协议失败。

机制审查覆盖全部72份完整Thinking/终答和正确对照，属于LLM辅助、非独立人工。明确存在完整示例的源转移/数字/分支迁移；M在知识匹配正确时仍发生基础快照未计算、条件假设、参数/主体绑定、局部调整与最终收益混淆。局部知识中泛称threshold与settle_threshold并列存在表示歧义，三单元也没有展开全部基础博弈算法。必须区分表示范围不足、模型未按已表示步骤执行与Unknown，不能因去掉源数值/编号就认定迁移问题已解决。

数据限制：这24题是原96公开开发面板48T3中排除前次增强24后的另外24题，每博弈4题。原面板已离线曝光，历史2419Gold曝光、共享模板与近重复不变；与144源例规则集合Jaccard=1有11/24，完整规则+状态碰撞0。不是独立最终测试。历史raw文件名未命中也不证明从未以别名调用。单seed/单重复不能估计稳定性，不能把跨运行历史基线当重复。

交付：scored_rows.csv/paired_statistics.json/per_game.json；semantic_reviews72.jsonl与case_review_packet.md；error_mechanism_report.md；token_time_cache_report.md；research_decision.json。全部旧响应、配置、候选及Gold hash保留；完整保全收据在analysis_seal.json。当前不自动扩大或启动锚定144、结构384、4B、64及付费队列，等待用户下一步指令。
''')
    md('research_decision.md',f'''# 研究决策

本候选扩大实验No-Go。冻结较强基线B1为6/24，M须至少{threshold}/24，实际4/24；M-B1修复2/退化4，M-B0修复1/退化2。M还新增1次截断/空终答，不满足协议守门条件。

实际知识增强20题为B0/B1/M=4/5/3，弃配4题为1/1/1，均不改写24题主要判断。M较B1成本更低，但没有准确率正信号；4道弃配的同输入响应差异不能归因知识。LLM辅助机制审查并非独立人工，因果、跨seed与同seed重复稳定性仍Unknown。

保留16单元及有限修订、检索/执行/响应和分析证据，不按本批结果继续调参或补跑。表示歧义和基础多规则组合是后续可讨论问题，本次不修订候选。没有本批正信号，不自动启动通用结构指导或长度匹配对照；任何另立有限任务待用户指令。所有历史暂停队列仍关闭。
''')
    before=read(OUT/'preservation_before_analysis.json');changed=[n for n,h in before.items() if sha(ROOT/n)!=h];assert not changed,changed
    assert all(not r['correct'] or r['protocol_valid'] for r in rows)
    assert all(p['input_tokens']==p['static_input_tokens'] for p in rows)
    save('analysis_validation_receipt.json',dict(raws=72,reviewed_responses=72,source_examples_deduplicated=22,exact_quote_spans=72,reference_consistency=24,static_actual_token_equal=72,protected_paths=len(before),unchanged=True,model_calls=0,network_calls=0,services_started=0,scope='LLM-assisted full-response review with reversible repeated-text display; no independent human validation',runtime_status_readonly_check='No original worker/service/supervisor PID or listener11435 observed before finalization'))
    save('analysis_seal.json',dict(at=stamp(),execution_seal_sha256=sha(RUN/'execution_seal.json'),files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file()},code={n:sha(ROOT/n) for n in ('scripts/analyze_atomic72.py','scripts/atomic72_semantic_notes.py','scripts/view_atomic_review.py','scripts/report_atomic72.py')},protected_input_paths=len(before),all_input_hashes_unchanged=True,actual_model_calls_total=72,new_model_calls_during_analysis=0,execution_authorized=False,next_stage_enabled=False))
    print(json.dumps(dict(reviewed=72,matched_execution_error_observations=len(matched_errors),nonfatal_correct_controls=len(nonfatal),mechanisms=counts['all24'],decision=decision),ensure_ascii=False))
if __name__=='__main__':main()
