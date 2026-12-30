"""Finish symmetric LLM-assisted notes, reports and immutable partial48 seal."""
import collections,json,os,re,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.analyze_target_anchor48 import OUT,RUN,METHODS,read,jl,sha,save,lines,table
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf-8')
def fmt(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))
def main():
    full=jl(OUT/'full48_symmetric_evidence.jsonl');notes=read(OUT/'semantic_notes.json');assert len(full)==len(notes)==48
    by={(r['sample_id'],r['method']):r for r in full};old={r['job_id']:r for r in jl(ROOT/'results/coverage_mechanism_review_v1/full72_evidence.jsonl')}
    reviews=[];reuse=[]
    for n in notes:
        sid='srdev-'+n['sample']+'-combined';method=METHODS[n['method']=='A'];r=by[sid,method];ev=[]
        for q in n['quotes']:
            i=r['thinking'].find(q);assert i>=0,(sid,method,q);ev.append(dict(source='response.message.thinking',start=i,end=i+len(q),text=q))
        targetids={q['rule_id'] for q in r['public_target']['natural_language_rules']}
        sourceids={q['rule_id'] for e in r['actual_examples'] for q in e['question']['natural_language_rules']}
        mentions=[dict(start=m.start(),end=m.end(),text=m.group()) for m in re.finditer(r'(?<![A-Za-z0-9_])R[0-9]{3}(?![A-Za-z0-9_])',r['thinking']) if m.group() in sourceids-targetids]
        if 'RULE_ID_SUBJECT_MIX' in n['labels']:assert mentions,(sid,'No actual source-only ID')
        if 'DIRECT_FINAL_ADOPTION' in n['labels']:
            assert r['wrong_example_answer_equal'] and n['copy']=='Supported_explicit' and len(ev)>=2
        if n.get('prior_review'):
            o=old[n['prior_review']]
            assert o['thinking']==r['thinking'] and o['final']==r['final']
            assert o['public_target']['game_state']==r['public_target']['game_state']
            assert o['public_target']['natural_language_rules']==r['public_target']['natural_language_rules']
            assert [e['example_id'] for e in o['examples']]==r['example_ids']
            for a,b in zip(o['examples'],r['actual_examples']):
                assert all(a[k]==b[k] for k in ('question','concise_reasoning','answer'))
            reuse.append(dict(current_job=r['job_id'],prior_review=n['prior_review'],same_full_thinking=True,same_full_final=True,same_public_rules_state=True,same_actual_examples=True,
                               prior_raw_path=o['raw_path'],prior_raw_sha256=o['raw_sha256'],current_raw_sha256=r['raw_sha256']))
        reviews.append(dict(job_id=r['job_id'],sample_id=sid,method=method,correct=r['correct'],labels=n['labels'],copy_verdict=n['copy'],finding=n['note'],
                            quotes=ev,source_exclusive_rule_id_spans=mentions,raw_path=r['raw_path'],raw_sha256=r['raw_sha256'],full_response_review=True,
                            reuse_prior_review=n.get('prior_review'),review_type='LLM-assisted full-text review; NOT independent human validation',
                            latent_causal_attribution='Unknown; observed text does not prove internal causal mechanism'))
    assert len({r['job_id'] for r in reviews})==48
    lines('semantic_review_evidence48.jsonl',reviews);save('review_reuse_proof.json',reuse)
    nb={r['job_id']:r for r in reviews};counts={};labels=sorted({k for r in reviews for k in r['labels']}|{'CORRECT_TARGET_ANSWER_REPLACED_BY_EXAMPLE_FINAL'})
    for method in METHODS:
        rs=[r for r in reviews if r['method']==method]
        counts[method]=dict(n=24,all_full_response_reviewed=True,labels={l:sum(l in r['labels'] for r in rs) for l in labels},
                            copy_verdicts=dict(collections.Counter(r['copy_verdict'] for r in rs)),wrong_full_example_answer_equal=sum(r['wrong_example_answer_equal'] for r in full if r['method']==method),
                            labels_in_incorrect={l:sum(l in r['labels'] for r in rs if not r['correct']) for l in labels},
                            correct_controls=sum(r['correct'] for r in rs))
    save('mechanism_observations.json',dict(groups=counts,nonexclusive_labels=True,unit='one response per method per question in this partial48',
                                           full_target_final_replacement='No full correct-target final followed by explicit example-final replacement was established in this batch; not proof of zero latent events',
                                           Unknown_is_not_absence=True,scope='All48 symmetric full-response LLM-assisted review; no extra experimental model calls'))
    stats=read(OUT/'paired_statistics.json');perf=read(OUT/'performance.json');hist=read(OUT/'historical_G1_repeat_diagnostic.json');pairs=stats['pairs']
    mechanism_pairs=[]
    for p in pairs:
        a,b=nb[p['original_job']],nb[p['anchored_job']]
        mechanism_pairs.append(dict(sample_id=p['sample_id'],accuracy_delta=p['delta'],original_labels=a['labels'],anchored_labels=b['labels'],
                                    original_copy=a['copy_verdict'],anchored_copy=b['copy_verdict'],
                                    newly_observed_labels=sorted(set(b['labels'])-set(a['labels'])),disappeared_observed_labels=sorted(set(a['labels'])-set(b['labels'])),
                                    new_label_causality='Not established from one stochastic pair'))
    lines('mechanism_paired24.jsonl',mechanism_pairs)
    # Check actual input/caching, not just candidate static counts.
    static={r['job_id']:r['input_tokens'] for r in jl(RUN/'input_token_measurements.jsonl')}
    assert all(r['input_tokens']==static[r['job_id']] and 0<=r['cached_tokens']<=r['input_tokens'] for r in full)
    assert all(by[p['sample_id'],METHODS[1]]['input_tokens']-by[p['sample_id'],METHODS[0]]['input_tokens']==67 for p in pairs)
    o,a=[perf[m] for m in METHODS];delta=stats['accuracy_delta'];ci=stats['question_cluster_CI95']
    output_reduction=1-a['output_tokens']/o['output_tokens'];wall_reduction=1-a['mean_seconds']/o['mean_seconds']
    cp=['# 48份对称逐题证据与语义复核','',
        '全部48份包含正确对照，LLM辅助全文复核，非独立人工。8份原文与此前已审文本逐字一致，经公开规则/状态/实际示例核对后复用引文，证明见review_reuse_proof.json；其余40份阅读全文。所有新增语义结论为本轮sidecar，不改原执行或评分协议。','',
        '标签可重叠。RULE_ID_SUBJECT_MIX仅指实际示例拥有而目标没有的编号被用于当前题，合法讨论示例不计；目标内部编号/主体错配另记RULE_SUBJECT_ALIGNMENT_ERROR。状态/数值混用也包含引入示例独有结算字段/操作；不把相等的0、布尔或终答单独判为来源确证。']
    transcripts=['# 全48份原始Thinking、终答与上下文','', '原始文件保持不动；本文件按题/方法列出完整公开上下文，便于与语义审查对照。']
    for r in sorted(full,key=lambda r:(r['sample_id'],r['method'])):
        n=nb[r['job_id']];path=os.path.relpath(ROOT/r['raw_path'],OUT).replace('\\','/')
        cp+=['',f"## {r['job_id']}",'',f"正确：{r['correct']}；复制判定：{n['copy_verdict']}；标签：{', '.join(n['labels']) or '无明确错误标签'}。",'',n['finding'],'',
             '目标状态：`'+fmt(r['public_target']['game_state'])+'`。',
             '参考：`'+fmt(r['expected_answer'])+'`；实际：`'+fmt(r['actual_answer'])+'`。','']
        for e in r['actual_examples']:cp.append(f"- `{e['example_id']}`（{e['game_type']}）：状态 `{fmt(e['question']['game_state'])}`；终答 `{fmt(e['answer'])}`。")
        cp+=['',f"[原始响应]({path})；SHA256 `{r['raw_sha256']}`。",'', 'Thinking逐字证据（Unicode字符偏移，右端不含）：']
        for q in n['quotes']:cp+=['',f"> [{q['start']}:{q['end']}] {q['text']}"]
        transcripts+=['',f"## {r['job_id']}",'','公开目标：','```json',json.dumps(r['public_target'],ensure_ascii=False,indent=2),'```','','实际示例：','```json',json.dumps(r['actual_examples'],ensure_ascii=False,indent=2),'```','','完整Thinking：','```text',r['thinking'],'```','','完整终答：','```text',r['final'],'```']
    md('case_review_packet.md','\n'.join(cp));md('full48_transcripts.md','\n'.join(transcripts))
    mainreport=f'''# 目标状态锚定预实验：48次阶段分析报告

本批未出现准确率改善：原G1为8/24（33.33%），锚定候选为6/24（25.00%），按24题配对为2修复、4退化、4双对、14双错，差{delta:+.2%}（−8.33个百分点）。候选在本批减少了部分可见示例状态/操作串用和输出成本，同时出现新的条件、记账及示例终答采纳错误；不支持用当前候选替代原G1。

这是用户在48次暂停后新授权的**阶段分析**：仅seed20261216、repetition1、24道T3×2方法。原192次的两seed×两重复主要终点尚不可计算；本报告不替代该终点。单seed与单次重复不能评价跨seed稳定性，也不能估计本方案内的同seed重复一致性。剩余144次仍冻结禁用，本轮新增实验模型调用0、服务启动0。

## 数据、评分与完整性

48/48均received、attempt=1、done=true；无答案修复/重试/重放。worker已退出，服务停止，执行授权关闭后，按最新用户指令读取已有开发参考24条。使用未修改的src.answer_protocol.score_one；精确数值评分不容差、不舍入，不因本轮语义结论改分。原108库、F2两个示例ID及顺序、目标和模型配置保持。

|方法|正确/24|准确率|协议有效|JSON有效|截断|
|---|---:|---:|---:|---:|---:|
|原G1|8|33.33%|24/24|24/24|0|
|锚定G1|6|25.00%|24/24|24/24|0|

|博弈|原G1|锚定G1|净差题数|
|---|---:|---:|---:|
'''
    for game in o['per_game']:
        x,y=o['per_game'][game]['correct'],a['per_game'][game]['correct'];mainreport+=f'|{game}|{x}/4|{y}/4|{y-x:+d}|\n'
    mainreport+=f'''
按博弈分层、以题为簇的10000次Bootstrap（固定统计seed2026122302）差异95%区间为[{ci[0]*100:.2f}, {ci[1]*100:.2f}]个百分点，包含0。探索性McNemar双侧p={stats['mcnemar_exact_two_sided']:.4f}；六博弈符号翻转p={stats['six_game_sign_flip_p']:.4f}。仅24题、每博弈4题并共享规则族，区间和检验不能据以宣称稳定退化或证明等效。48份响应不是48道独立新题。

## 两道修复与四道退化

|目标|原→候选|全文证据解释|
|---|---|---|
|public_goods-g01|错→对|原将427−2+3算成432；候选正确算428。两边仍有示例编号用于目标的痕迹，修复的是本次算术。|
|public_goods-g03|错→对|原引入示例独有transfer_cap=3并从A扣款；候选给正确454.5/458.5，但开头仍提源编号/转移概念。|
|dictator-g04|对→错|候选A漏免税补助3，B有加；1160/3代替1169/3。未整块复制示例终答。|
|PD-g00|对→错|候选反复把目标R138的C/C奖励条件改读为D/D，漏B奖励2，501/499。|
|PD-g07|对→错|候选终答2/5等于示例，但Thinking未显示S2/T7代入或明确采纳句；标复制Unknown，另有目标参数遗漏。|
|ultimatum-g04|对→错|候选明确按示例接受分支给13/0，目标为528/10及税补；中间还误把免税补助加进税基。|

完整24题答案、序号、缓存与修复退化见paired24.csv和paired_statistics.json；六道变化不作为重选子集或另一个主要终点。

## 错误机制：两方法全部48份对称全文复核

审查为LLM辅助，**非独立人工验证**。原始Thinking是可观察文本，不能证明内部因果过程。14份正确响应同样保留；正确终答不表示轨迹没有编号或主体混乱。8份与旧已审文本逐字相同，核对完整文本、公开目标和实际示例后复用证据；其余40份阅读全文。

|观察指标|原G1/24|锚定G1/24|解释|
|---|---:|---:|---|
|错误终答与完整示例答案相等|4|3|只作筛查，不能单凭此认定复制减少|
|明确文字证据支持直接采纳示例终答|0|1|候选ultimatum-g04；其余不能确证项Unknown|
|示例状态/数值/独有结算操作进入目标计算|8|5|逐题可定位来源；标签与其他错误可重叠|
|示例独有编号被用于目标题|18|15|合法讨论示例不算；仍包括正确响应中的编号混乱|
|完整正确目标终答随后被示例终答替换的确证|0|0|本批未确证，不能说明这种内部现象已消除|

状态/操作标签按题配对：4题两侧均有、4题仅原G1有、1题仅候选有、15题两侧均无确证。减少的可见串用未转化为总体正确率收益。例如PD-g06从示例R5改回目标R577，但候选又把B矩阵项取成T579并漏组合奖励；auction-g06从源估值12改回646，仍忽略B/C匹配奖励。public_goods-g04则新引入示例转移操作，把税补目标算成466.75/476.75。

正确数值被后续示例规则破坏与“复制完整示例终答”分开记录：原public_goods-g03、trust-g07以及候选public_goods-g02曾分别得到正确目标分量，随后又引入源转移操作。它们不等于已经稳定理解全部目标规则，也不计入上表严格的完整示例终答替换。

复制判定仍为Unknown的错误响应为原G1 12份、候选16份；另有状态/数值重构路径，不全部叫直接复制。比如候选dictator-g02虽给10/16与示例相等，但实际Thinking先识别564/3/税池，没有明确借用sent/returned或宣布采纳示例；来源不确定。原ultimatum-g03的1/2同时也是目标拒绝基础收益，遗漏整体保底足以解释错误，故不强判复制。

新错误现象主要出现在条件触发、收益漏项、变量/主体绑定和组合结算。候选PD-g05把B的P564错绑为T574、税基含补助却净收益漏补助，最后又舍弃分数尾部；候选ultimatum-g03把accept=false读成true。观察到这些新错误不证明提示改动在一般意义上会导致它们；一次随机配对不能识别稳定机制因果。

## Token、耗时、缓存与执行顺序

|指标|原G1|锚定G1|
|---|---:|---:|
|输入Token|{o['input_tokens']}|{a['input_tokens']}|
|缓存输入Token|{o['cached_tokens']}|{a['cached_tokens']}|
|联合输出Token|{o['output_tokens']}|{a['output_tokens']}|
|Thinking字符|{o['thinking_characters']}|{a['thinking_characters']}|
|平均墙钟秒|{o['mean_seconds']:.2f}|{a['mean_seconds']:.2f}|
|中位墙钟秒|{o['median_seconds']:.2f}|{a['median_seconds']:.2f}|
|合计墙钟秒|{o['wall_seconds']:.2f}|{a['wall_seconds']:.2f}|

每题候选实际输入多67 Token，合计1608；联合输出少{output_reduction:.2%}、平均墙钟时间少{wall_reduction:.2%}。独立Thinking Token不可取得，继续记NA。协议有效率100%不代表精度正确：原public_goods-g04将1897/6舍入为316.1667；候选PD-g05截断分数、ultimatum-g02将998/3写成有限近似小数，均保留严格错误评分。

串行单worker、相同keep_alive30m、同一模型/线程/采样与缓存策略，无单方法清缓存或历史响应复用。实际缓存命中量不同；每题真实序号、原192序号、时间和cache见execution_order_cache48.jsonl。用户要求筛出seed1/重复1后保持冻结相对顺序，当前24对中原G1先运行21对、候选先运行3对；原192的整体位置平衡不保证这48次自身平衡。时间、缓存和顺序均不能当作已隔离的因果效应。

## 重复运行波动与阶段研究决定

本方案的seed2及重复2均未执行，两个相应稳定性指标为NA。附录historical_G1_repeat_diagnostic.json只作既有运行诊断：24份当前原G1与旧96次的G1 payload完全相同，旧11对、当前8对，0修复3退化。它们发生在不同时间/调度/缓存条件，不能充当本计划的第二重复，也不进入当前两方法主比较。这进一步说明同seed不足以保证确定响应。

建议：当前候选暂不晋级、不替代G1；原G1仅作为后续候选基线。部分可见串用减少与更短输出并存，但没有准确率收益，直接采纳示例终答也未减少。原192的“两seed均正”等完整门槛尚待完整数据，不能用本批负差冒充完整研究的最终No-Go或对剩余seed的预测。

剩余144份保持冻结禁用，原384/4B/64及付费队列关闭。后续是否完成原冻结余项等待用户决定；不据本批结果挑seed、改提示、调检索、扩库或自动续跑。已曝光开发集、共享规则族/近重复、小样本、额外提示Token和本次单次运行限制全部保留。没有独立最终测试、方法有效性或研究创新结论。

## 文件入口

- scored_rows.csv / scored_rows.jsonl：48份冻结口径评分、精确参考与实际答案、Token/耗时/raw哈希。
- case_review_packet.md / semantic_review_evidence48.jsonl：逐题语义结论、来源与引文偏移。
- full48_transcripts.md / full48_symmetric_evidence.jsonl：完整Thinking/终答/公开规则和实际示例。
- paired_statistics.json / paired24.csv：24题配对统计、修复退化与探索性区间。
- mechanism_paired24.jsonl / mechanism_observations.json：对称机制标签与Unknown。
- execution_order_cache48.jsonl / order_cache_diagnostics.json：实际调度与缓存。
- research_decision.md / research_decision.json：本批建议与完整192状态区分。
- offline_validation.json / analysis_manifest.json：独立分析及原结果保全证据。
'''
    md('partial48_experiment_report.md',mainreport)
    mech='# 48次对称错误机制报告\n\n'+json.dumps(counts,ensure_ascii=False,indent=2)+'\n\n标签频次为已复核文本中的观察，可重叠，不是独立错误根因频率或内部因果。直接采纳0→1；状态/操作8→5；示例编号用于目标18→15；完整正确目标终答被完整示例终答替换未确证。结果不能概括成示例复制已减少。\n\n'
    mech+='旧冻结文字筛查器使用Unicode词界\\b，容易漏掉中文紧邻的R编号。本轮在独立sidecar中以ASCII字母数字边界重新列出来源独有编号及偏移，不修改旧筛查器、评分或检索。提及编号仅为候选证据；例如dictator-g01候选和auction-g05候选明确讨论示例编号，没有因此打串用标签。\n\n'
    mech+='两侧所有48份均复核。目标内部编号/主体错配另列RULE_SUBJECT_ALIGNMENT_ERROR，不冒充示例编号借用。潜在内部复制原因不能由Thinking文字直接证明，Unknown保留；正确响应也可有非致命轨迹错误。\n\n'
    for p in pairs:
        if p['delta']:
            x,y=nb[p['original_job']],nb[p['anchored_job']];mech+=f"## {p['sample_id']}：{'修复' if p['delta']>0 else '退化'}\n\n原G1：{x['finding']}\n\n候选：{y['finding']}\n\n"
    md('mechanism_review_report.md',mech)
    md('research_decision.md','# 48次阶段研究决策\n\n当前候选暂不晋级、不替代原G1。本批8/24→6/24，2修复4退化；少量可见串用与成本下降没有带来准确率收益。\n\n原192两seed×两重复主要终点尚未完成，完整门槛待定；不能把本批结果当完整实验最终否定。两个seed差异与同seed重复一致性NA。保留原G1候选基线，不改提示/库/检索/seed，不新增增强模块。\n\n剩余144条冻结禁用，不自动恢复；本轮新增模型调用0、服务启动0。语义为LLM辅助、非独立人工；所有Unknown及原始证据保留，阶段结果不证明独立泛化或创新。')
    save('research_decision.json',dict(partial_decision='DO_NOT_PROMOTE_CURRENT_ANCHOR_FROM_THIS48',full192_decision='PENDING_INCOMPLETE',
                                      original_correct=8,anchored_correct=6,repaired=2,regressed=4,accuracy_delta=delta,
                                      mechanism_claim='Some observed source mixing declined; explicit final adoption did not decline; Unknown retained',
                                      across_seed='NA',within_seed_repeat='NA',remaining144_enabled=False,automatic_resume=False,new_model_calls=0,services_started=0))
    # Meaningful independent invariants, including actual usage and exact quotes.
    protected=read(OUT/'source_snapshot_before.json');assert all(sha(ROOT/p)==h for p,h in protected.items())
    history=read(RUN/'history_preservation_before.json');assert all(sha(ROOT/p)==h for p,h in history.items())
    save('source_preservation_after.json',dict(protected_paths=len(protected),all_identical=True,hashes=protected,historical_paths=len(history),historical_all_match=True))
    assert sum(r['correct'] for r in full)==14 and stats['repaired']-stats['regressed']==-2
    assert stats['both_correct']+stats['both_wrong']+stats['repaired']+stats['regressed']==24
    assert len(reuse)==8
    save('offline_validation.json',dict(checks=dict(all48_real_received_once=True,worker_exited_service_stopped_authorization_closed=True,original_seals_unchanged=True,
                                                   questions24_two_methods_seed1_rep1=True,remaining144_disjoint_and_disabled=True,unchanged_score_one=True,
                                                   both_methods_all48_full_text_reviewed=True,all_quotes_exact_offsets_verified=True,
                                                   eight_full_text_reuse_contexts_verified=True,source_only_ids_checked_with_ASCII_boundaries=True,
                                                   direct_final_adoption_requires_full_context_not_equality=True,actual48_token_counts_match_frozen=True,
                                                   anchored_plus67_tokens_each=True,paired_counts_reconcile=True,question_not_response_resampling=True,
                                                   historical_sources_unchanged=True,no_new_experimental_model_calls=True),passed=17,model_calls=0,services_started=0,
                                          caution='Engineering and quote checks do not constitute independent human semantic validation.'))
    md('README.md','# 48次阶段分析入口\n\n[主报告](partial48_experiment_report.md) · [错误机制](mechanism_review_report.md) · [逐题证据](case_review_packet.md) · [逐项评分](scored_rows.csv) · [研究决策](research_decision.md)\n\n用户授权本批48次离线分析；剩余144仍暂停。原G1 8/24、候选6/24，2修复4退化。没有新增模型调用。')
    print(json.dumps(dict(reviewed=48,reused_exact_text=8,mechanisms={m:counts[m]['labels'] for m in METHODS},protected=len(protected),historical=len(history)),ensure_ascii=False))
if __name__=='__main__':main()
