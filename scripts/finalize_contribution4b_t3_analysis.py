"""Finalize authorized offline T3 analysis from immutable responses and saved notes."""
import csv
import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from analyze_contribution4b_t3_24 import ROOT, PLAN, RUN, OUT, read, jl, sha, save, lines, stamp, table, gate
from contribution4b_semantic_notes import NOTES


def write(name, text):
    (OUT / name).write_text(text.strip() + '\n', encoding='utf-8')


def short(sid):
    return sid.removeprefix('srdev-').removesuffix('-combined')


def main():
    gate()
    assert not (OUT / 'analysis_seal.json').exists(), 'Analysis already sealed'
    rows = jl(OUT / 'scored_rows24.jsonl')
    packets = jl(OUT / 'full24_symmetric_evidence.jsonl')
    pairs = jl(OUT / 'paired_results12.jsonl')
    perf = read(OUT / 'performance_summary.json')
    eng = read(OUT / 'engineering_gate.json')
    resource = read(OUT / 'resource_and_sampling_summary.json')
    assert set(NOTES) == {x['job_id'] for x in packets} and len(NOTES) == 24
    reviews = []
    for p in packets:
        note = dict(NOTES[p['job_id']])
        quotes = []
        for section, quote, assessment in note.pop('evidence'):
            start = p[section].find(quote)
            assert start >= 0, (p['job_id'], quote)
            quotes.append(dict(section=section, quote=quote, start_character=start,
                end_character=start + len(quote), interpretation=assessment,
                coordinate='zero-based Unicode character, end exclusive; first exact occurrence'))
        refs = [dict(rule_id=c['rule_id'], source_text=c['source_text'], subject=c['subject'],
                     active=c['active'], value=c['value']) for c in p['reference_claims']]
        reviews.append(dict(job_id=p['job_id'], sample_id=p['sample_id'], method=p['method'],
            correct=p['correct'], actual_answer=p['actual_answer'], expected_answer=p['expected_answer'],
            raw_path=p['raw_path'], raw_sha256=p['raw_sha256'], thinking_characters=p['thinking_characters'],
            final_characters=p['final_characters'], **note, evidence=quotes, reference_rules=refs))
    lines('semantic_reviews24.jsonl', reviews)
    review_by = {r['job_id']: r for r in reviews}
    axes = ['omission', 'double_booking', 'binding', 'scope_dependency_override', 'output_truncation']
    mechanisms = {}
    for method in ('D0', 'C1'):
        subset = [r for r in reviews if r['method'] == method]
        unknown = sum(r['terminal_mechanism_unknown_due_to_truncation'] for r in subset)
        mechanisms[method] = dict(responses=12, correct=sum(r['correct'] for r in subset),
            fatal_contributing_counts={axis: sum(axis in r['fatal_axes'] for r in subset) for axis in axes},
            terminal_ledger_mechanism_known=12 - unknown, terminal_ledger_mechanism_unknown=unknown,
            nonfatal_process_response_count=sum(bool(r['nonfatal_process_observations']) for r in subset),
            process_observations=dict(Counter(o for r in subset for o in r['nonfatal_process_observations'])),
            visible_complete_five_field_tables=sum(r['complete_five_field_table_visible'] for r in subset),
            latent_table_use='Unknown', causal_root_unknown=12)
    save('mechanism_summary.json', mechanisms)
    events = [dict(job_id='contrib4b-T3-srdev-dictator-g02-combined-D0',
        event_kind='fatal_omission', rule_id='R084', subject='B', expected_signed_amount='-5/3',
        actual_aggregate='5+566/3', correct_aggregate='5-5/3+566/3',
        shared_error_construction_id='dictator2_missing_B_tax',
        cognitive_root='Unknown; omission vs helper scope interpretation not uniquely separated')]
    for rule, subject in [('R100', 'A'), ('R157', 'B')]:
        events.append(dict(job_id='contrib4b-T3-srdev-prisoners_dilemma-g06-combined-C1',
            event_kind='fatal_binding_and_scope', rule_id=rule, subject=subject,
            expected_signed_amount='579/2', actual_signed_amount='579',
            shared_error_construction_id='PD6_other_set_includes_self',
            cognitive_root='Unknown; two rule events share one erroneous collection construction'))
    lines('supported_error_rule_events.jsonl', events)
    write_reviews(pairs, packets, review_by)
    sensitivity = cost_report(rows, perf, resource)
    report(pairs, perf, eng, mechanisms, sensitivity)
    mechanism_report(mechanisms)
    decision()
    evidence_index()
    state_updates()
    checks = validate(rows, reviews, events, eng)
    save('validation_receipt.json', checks)
    save('semantic_review_receipt.json', dict(completed_at=stamp(), responses=24, correct_controls=21,
        incorrect_responses=3, both_methods_full_text=True, evidence_quotes=sum(len(r['evidence']) for r in reviews),
        quotes_exact=True, original_character_offsets=True, independent_human=False,
        reviewer='current assistant, LLM-assisted saved-text review; no new judge-model invocation',
        new_experiment_model_calls=0, T2_calls=0, services=0, network=0))
    sources = ['scripts/analyze_contribution4b_t3_24.py', 'scripts/view_contribution4b_review.py',
               'scripts/contribution4b_semantic_notes.py', 'scripts/contribution4b_semantic_notes_remaining.py',
               'scripts/finalize_contribution4b_t3_analysis.py',
               'docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md',
               'AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md']
    save('analysis_seal.json', dict(sealed_at=stamp(),
        files={p.relative_to(OUT).as_posix(): sha(p) for p in sorted(OUT.rglob('*')) if p.is_file()},
        sources={s: sha(ROOT / s) for s in sources}, status='ANALYSIS_COMPLETE24_T2_PAUSED_STOP',
        experiment_model_calls_in_analysis=0, T2_calls=0))
    print(json.dumps(dict(status='ANALYSIS_COMPLETE24_T2_PAUSED_STOP', validation=checks), ensure_ascii=False, indent=2))


def write_reviews(pairs, packets, by):
    labels = dict(repair='修复', regression='退化', both_correct='双对', both_wrong='双错')
    body = ['# T3逐题配对证据：12题、24份全文审查',
        '全部24份包括21份正确对照均由本分析助手对称阅读全文。审查为LLM辅助、非独立人工，不是额外模型裁判调用。下列引文为已保存模型响应；零起点Unicode字符区间采用[start,end)，重复引文取首次精确位置。规则全文、state、参考事件、Thinking与终答见full24_symmetric_evidence.jsonl及raw。可见错误不代表唯一认知根因。']
    compact = []
    for pair in pairs:
        sid = pair['sample_id']
        body.append(f"## {short(sid)}：{labels[pair['category']]}")
        body.append('参考完整答案：`' + json.dumps(pair['expected_answer'], ensure_ascii=False) + '`。')
        for method in ('D0', 'C1'):
            p = next(x for x in packets if x['sample_id'] == sid and x['method'] == method)
            r = by[p['job_id']]
            compact.append(dict(sample_id=sid, method=method, correct=r['correct'],
                observed_failure=';'.join(r['fatal_axes']) or '无确认终态实质性偏差',
                assessment=r['assessment'], earliest_supported_error=r['earliest_supported_error'],
                propagation=r['propagation'], unknown_terminal=r['terminal_mechanism_unknown_due_to_truncation'],
                raw_path=r['raw_path']))
            body.append(f"### {method}：{'正确' if r['correct'] else '错误'}")
            body.append(r['assessment'])
            if r['earliest_supported_error']:
                body.append('最早可确定的实质性偏差：' + r['earliest_supported_error'])
                body.append('传播：' + r['propagation'])
            body.append('保存的终答：`' + (p['final'] or '<EMPTY>') + '`。')
            body.append(f"原件：[raw](../raw/{p['job_id']}.json)，SHA256 `{r['raw_sha256']}`。")
            body.append(table(['通道/字符区间', '精确引文', '可支持的观察'],
                [(f"{q['section']} [{q['start_character']},{q['end_character']})", q['quote'], q['interpretation']) for q in r['evidence']]))
            body.append('公开规则与独立参考核算：')
            body.append(table(['编号', '主体', '参考最终生效', '有符号值/中间量', '公开原文'],
                [(c['rule_id'], c['subject'], c['active'], c['value'], c['source_text']) for c in r['reference_rules']]))
            body.append('表示：编号关联的散文/清单与贡献公式；未见完整五字段简表。内部是否使用表格与认知根因均Unknown。')
    write('paired_case_evidence.md', '\n\n'.join(body))
    lines('case_evidence_table24.jsonl', compact)
    with (OUT / 'case_evidence_table24.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(compact[0])); writer.writeheader(); writer.writerows(compact)


def cost_report(rows, perf, resource):
    gaps = resource['gaps_over15seconds_or_negative']
    excluded = {r['sample_id'] for r in rows if any(g['from_job'] == r['job_id'] for g in gaps)}
    retained = [r for r in rows if r['sample_id'] not in excluded]
    totals = {m: sum(r['wall_seconds'] for r in retained if r['method'] == m) for m in ('D0', 'C1')}
    diagnostic = dict(post_hoc=True, reason='resource sampling gaps over15s; exclude whole pairs, not candidate calls only',
        excluded_sample_ids=sorted(excluded), remaining_pairs=10, wall_totals_seconds=totals,
        wall_ratio=totals['C1'] / totals['D0'], replaces_primary_gate=False,
        adjusted_CPU_active_time='Unknown; not estimated')
    save('timing_sensitivity_posthoc.json', diagnostic)
    ms = perf
    metric_names = [('input_tokens', '输入Token'), ('cached_tokens', '缓存输入Token'), ('output_tokens', '联合输出Token'),
        ('thinking_characters', 'Thinking字符'), ('final_characters', 'final字符'), ('wall_seconds', '请求墙钟秒，含加载'),
        ('load_seconds', '加载秒'), ('prompt_seconds', 'prompt秒'), ('decode_seconds', 'decode秒'), ('total_seconds', 'API total秒')]
    def fmt(x):
        return 'NA' if x is None else str(x) if isinstance(x, int) else f'{x:.3f}'
    table_rows = []
    for key, name in metric_names:
        table_rows.append([name] + [fmt(ms[m]['metrics'][key][stat]) for m in ('D0', 'C1') for stat in ('total', 'mean', 'median', 'max')])
    call_rows = [(r['execution_ordinal'], short(r['sample_id']), r['method'], r['input_tokens'], r['cached_tokens'],
                  r['output_tokens'], f"{r['wall_seconds']:.3f}", r['done_reason'], r['empty_final']) for r in rows]
    write('cost_report.md', f'''# T3实际Token、墙钟、预算与资源

所有24次均为真实本地CPU调用且attempt=1；新增重试/重放/生成warmup为0。这里报告原始实际成本，不能将采样空档全部归因于提示的CPU活跃计算。

{table(['指标', 'D0总', 'D0均', 'D0中位', 'D0最大', 'C1总', 'C1均', 'C1中位', 'C1最大'], table_rows)}

D0输入14148，C1输入15876，增加1728（12.21%），恰为每题+144输入Token；静态分词与实际prompt_eval_count全部24份相符。联合输出47959→76493，增加28534（59.50%）。独立Thinking Token未提供，记NA，不能把eval_count叫独立Thinking Token。输出包括Thinking及最终通道，字符数不替代Token计量。

D0请求墙钟合计{ms['D0']['metrics']['wall_seconds']['total']/3600:.3f}小时，C1合计{ms['C1']['metrics']['wall_seconds']['total']/3600:.3f}小时；24次合计{sum(r['wall_seconds'] for r in rows)/3600:.3f}小时。组均时490.101→2762.729秒，原冻结含加载均时比5.637，未通过≤1.5门。中位数466.850→861.750秒。联合输出在11/12道配对题增加，唯一减少为修复题dictator-g02（−812 Token），并非只在两道异常长调用增加；没有总体更省输出的证据。

## 采样空档与时间解释

resource_samples共3434条；4段相邻采样间隔>15秒全部位于public_goods-g04/g05的C1请求。最长13337.206秒。间隔之和{sum(g['seconds'] for g in gaps):.3f}秒（约{sum(g['seconds'] for g in gaps)/3600:.3f}小时）只是没有中间样本的墙钟跨度，并非测得的休眠、停机或可扣除的CPU空闲时间。原因Unknown：现有记录不能区分系统休眠、调度、负载或其他原因。

{table(['前一采样UTC', '后一采样UTC', '间隔秒', '调用'], [(g['from_at'], g['to_at'], f"{g['seconds']:.3f}", g['from_job']) for g in gaps])}

PG-g04 C1墙钟17439.592秒、PG-g05 C1墙钟7114.738秒；API total/decode记录同样横跨这些长间隔，不能拿它们作为独立CPU活跃时长证据。后台负载、缓存及首调用自然加载也限制因果解释。组顺序6/6平衡不意味着每次缓存状态和系统环境相同。缓存原值均保留，未以去缓存估算真实新增Token或CPU成本。

仅作事后敏感性诊断：按上述采样证据排除两道题的**整对**调用，余10对D0墙钟{totals['D0']:.3f}秒，C1 {totals['C1']:.3f}秒，比值{diagnostic['wall_ratio']:.3f}，仍>1.5。此分析未预注册，不能代替完整12题主成本、改变工程门或被称为校正后的CPU推理成本；未从某一组单独扣除长空档。

## 预算与最终输出

D0到帽/length截断/空final/协议无效均0/12；C1各为1/12，同一PG-g04响应，原done_reason=length、eval_count=8192。传输均已完整received，不是pending或网络丢失，空final按原评分计错，不从Thinking提取JSON补答。其Thinking中已有正确完整候选，仍按冻结最终通道协议失败。

C1另有PG-g05=7927（余265）、ultimatum-g02=7902（余290）、trust-g05=7635（余557）个联合输出Token，接近同一8192预算。D0最大6476。三份接近上限但有效的终答不算截断；到帽与截断/空答分别保留原字段。

## 资源与费用

3434条样本中无unobserved_pids。owned进程RSS加总观测最大{resource['owned_sum_rss_bytes']['max']/2**30:.3f} GiB，private加总最大{resource['owned_sum_private_bytes']['max']/2**30:.3f} GiB；系统可用内存观测最低{resource['system_available_ram_bytes']['min']/2**30:.3f} GiB。RSS加总可能重复计共享页，private不是物理驻留量；两者既不是相同口径，也不是提示导致的增量内存。采样存在空档，不保证捕获真正峰值。

本地API费用0元；整机功率、电量、电费、CPU活跃秒均Unknown。分析阶段新增实验模型调用0、服务0、网络0，未把离线审查耗时算入推理成本。

## 逐调用原值

{table(['序号', '题目', '组', '输入', '缓存', '联合输出', '墙钟秒', 'done_reason', '空final'], call_rows)}

完整机器数据：[performance_summary.json](performance_summary.json)、[per_call_cost.jsonl](per_call_cost.jsonl)、[resource_and_sampling_summary.json](resource_and_sampling_summary.json)、[timing_sensitivity_posthoc.json](timing_sensitivity_posthoc.json)。''')
    return diagnostic


def report(pairs, perf, eng, mechanisms, sensitivity):
    answers = lambda x: json.dumps(x, ensure_ascii=False) if x is not None else '空final'
    labels = dict(repair='修复', regression='退化', both_correct='双对', both_wrong='双错')
    summary_rows = [(short(p['sample_id']), answers(p['expected_answer']), answers(p['D0_answer']),
                     answers(p['C1_answer']), labels[p['category']]) for p in pairs]
    game_rows = []
    for game in sorted({p['game_type'] for p in pairs}):
        subset = [p for p in pairs if p['game_type'] == game]
        game_rows.append((game, str(sum(p['D0_correct'] for p in subset))+'/2',
                          str(sum(p['C1_correct'] for p in subset))+'/2', sum(p['delta'] for p in subset)))
    write('experiment_report.md', f'''# 4B编号规则收益贡献表：首阶段T3实验分析

**结论：本批没有提升综合收益准确率，候选不晋级。** 新Direct D0为11/12（91.67%），贡献提示C1为10/12（83.33%）；修复1、退化2、双对9、双错0，净−1题（−8.33个百分点）。新增一份到8192帽、length截断且空终答。T3冻结初步工程门未通过；完整48次研究尚未完成，T2的24次继续暂停。

这只支持当前候选在已曝光小开发面板上的否定工程判断，不能证明贡献账本路线普遍无效，也不提供稳定改善、统计显著性或创新证明。全24份含21份正确对照已对称全文LLM辅助复核，非独立人工；可见轨迹错误不等于确定认知根因。

## 数据、执行和评分核查

用户在24次后台采集结束后明确要求分析，授权见[本轮指令](../../../../docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md)。独立analysis sidecar记录新授权；采集期analysis_authorized=false历史记录和封存文件保持原样。以raw、collection_complete、worker_exit、runtime_shutdown、执行封存及原study_freeze为准。

24/24收到，attempt均1、原序号均一致、无重试/重放/生成warmup，T2调用0；payload/model digest逐份匹配原冻结清单。worker exit0，锁已消失，执行授权enabled=false，专属端口11435已释放；shutdown原记录stopped=true，同时service_returncode=1、taskkill_returncode=1，原值保留，不把它们改写为0。分析没有启动或探测生成API。

六博弈各2道T3，全部复用原公开12题，未按本轮或历史正确率筛选；每题两组相邻，先后6/6平衡，每博弈各1对D0先/1对C1先。首调用UTC 2026-12-25T02:01:47.825695，24条采集完成12:52:23.936645，服务关闭12:52:39.310303。无新增数据集、无扩样、无恢复历史队列。

实际模型Qwen3-4B-Thinking-2507、Q4_K_M、Ollama0.40.22；digest `{read(RUN / 'execution_config.json')['model_digest']}`。think=true，seed20261216，temperature0.6、top_p0.95、top_k20、min_p0，num_ctx16384、num_predict8192、CPU8/GPU0，keep_alive30m、非流式。两组统一模型/采样/输出预算/原协议及score_one，唯一预定差异是C1追加固定系统段。

主指标仍是原src.answer_protocol.score_one的end_to_end_correct：全部主体精确映射且协议有效；任何一个主体错则整题错。不增加数值容差、不从Thinking补答、不修JSON。原12份Gold在完成及新授权后才解析；只读参考路径results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl。公开规则事件核算与封存参考全部12份精确一致；相关生成器/参考并非全新独立人工验证，来源与共享模板限制保留。

## 完整12题配对结果

{table(['题目', '正确参考', 'D0实际终答', 'C1实际终答', '配对'], summary_rows)}

机器评分：[scored_rows24.csv](scored_rows24.csv)、[paired_results12.jsonl](paired_results12.jsonl)。表中字符串为原评分规范化的精确值；原JSON数字/字符串类型与final全文保存在raw，未覆盖原响应。

{table(['博弈', 'D0', 'C1', '净题数差'], game_rows)}

各博弈只有2题，分层用于描述，不能从2题推出某类博弈稳定有效。T1/T2、本轮与历史Oracle面板条件成绩不混合。

## 五项重点判断

1. **综合准确率未提升。** 当前两组新响应11→10，净−1。历史Oracle实验Direct9/12仅作上下文，不能拿历史9与本轮10宣称+1。当前D0=11造成最大可修复仅1题，冻结净增≥2门事后已不可达；保留原门，不调阈值、不按错误换题。即使忽略天花板，本批仍有实际净退步、新退化、输出与成本问题。
2. **发现一次漏记修复，未证明全面改善。** dictator-g02 D0已读并算B税5/3，却最终用5+566/3，遗漏R084扣款；C1明确用5−5/3+566/3=192，修复。确认终态漏项响应数1→0，但C1另有1份截断的终态机制Unknown，不能把它补成“无漏记”。两组均未确认终态重复记账（D0 0/12；C1已判定11份中0、另1 Unknown），不存在已证实的重复减少。
3. **主体绑定/作用域未减少。** PD-g06 C1先正确base=579/579，再把每个主体的other集合错误扩成A+B=1158，奖励579而非579/2，终答1158而非1737/2；属于同一错误集合构造作用于两条规则的绑定及范围观察，不是重复记账。D0同题正确。dictator-g06 D0曾犯类似自身/其他范围错误但自行纠正，终答正确；候选没有证明修复能力更稳定。整体保底auction-g03两侧均正确替换为4/4/597，不能称其被候选新修复。
4. **两道原本正确题退化。** PD-g06是明确主体范围错误；PG-g04是最终输出失败。PG-g04 C1的Thinking后段已出现正确1897/6、631/2和完整JSON，随后继续复核直到8192且final为空；不能说模型从未解出，也不能越过冻结协议算对。这道的早期算术偏差后已纠正，不强行归为最终规则遗漏/覆盖错误。
5. **成本增加，纯CPU活跃耗时归因受限。** 输入14148→15876（+12.21%）；联合输出47959→76493（+59.50%），11/12对增长，修复题dictator-g02减少812。请求均时490.101→2762.729秒，原墙钟比5.637；两道C1长调用存在数小时采样空档，原因Unknown，不能把5.637全归提示计算负担。事后排除这两道整对后的10对比值{sensitivity['wall_ratio']:.3f}仍>1.5，但不替代冻结门。C1有1份length/到帽/空final；D0均0。详见[cost_report.md](cost_report.md)。

## 是否实际建立了贡献表

24份均有可见的编号关联散文、清单或贡献公式，但没有观察到完整且统一展示“编号、条件、主体、有符号贡献、作用范围”的五字段表。D0也自发逐编号核算；C1中较多复述与反复复核，以及一次修复、一次明确范围退化。不能因系统提示要求表格就判已使用，不能将内部表示Unknown填成“未使用”，也不能将无表格当协议失败：冻结提示明确无需输出简表，最终仍只给answer JSON。本实验检验该固定提示的总体表现，未隔离内部表格机制。

## 冻结工程门与研究决策

{table(['T3预定门', '实际', '通过'], [('净增≥2', '−1', False), ('退化0', '2', False), ('两组协议各12/12', '12/12、11/12', False), ('候选无到帽/截断/空答', '各1，同一响应', False), ('候选含加载请求均时≤1.5倍', '5.637倍，保留环境解释限制', False)])}

不晋级、不默认替换Direct、不修改本版提示或预算、不追加seed或调用；T2仍暂停，完整48次状态INCOMPLETE_T2_PAUSED。若将来研究其他版本，须另行提出与授权，本轮不冻结或执行新任务。历史Oracle≥3门及历史负结果不改。

已曝光开发集、共享规则族/近重复、依据历史错误设计提示、单seed单次运行、量化/修订/原生模板、缓存与运行时段、非独立人工审查均限制外推；本批不能估计同seed波动，不能由个别轨迹确立认知或机制因果。

完整证据：[逐题配对证据](paired_case_evidence.md)、[机制报告](mechanism_analysis_report.md)、[成本报告](cost_report.md)、[研究决策](research_decision.md)、[证据索引](analysis_evidence_index.md)。分析阶段新增实验模型调用0、服务0、网络0；原始实验和冻结文件哈希保留，见validation_receipt及analysis_seal。完成后停止，等待用户下一步。''')


def mechanism_report(m):
    rows = [(axis, m['D0']['fatal_contributing_counts'][axis], m['C1']['fatal_contributing_counts'][axis])
            for axis in ['omission', 'double_booking', 'binding', 'scope_dependency_override', 'output_truncation']]
    write('mechanism_analysis_report.md', f'''# 4B T3细粒度机制复核

审查全集为本轮24份响应（21正确/3错误），两侧对称全文LLM辅助审查，非独立人工。定位可观察的最早实质性偏差、后续传播和已纠正过程；并不把所有疑问或候选当已执行错误，也不由答案差值单独推根因。全部规则原文、参考直接项/中间量与引文位置见[逐题报告](paired_case_evidence.md)。所有24份潜在认知根因均Unknown。

## 致命/贡献性观察

{table(['轴，可重叠', 'D0确认响应数/12', 'C1确认响应数/12'], rows)}

C1 PG-g04没有final，终态记账、主体及作用域无法从终答判断，另列Unknown=1；上表确认数绝不是把该题填成0。D0已判定12份、C1已判定11份。输出失败本身可确定，不代表所有其他机制也可确定。binding与scope两轴来自同一份PD-g06同一other集合错误，不能相加成两个独立根因。没有确认最终符号错误、参数率值混用、精确分数失真或整体/局部替换错误；这不是证明模型在这些机制上已无瓶颈。

规则事件计数：D0漏记1条（dictator-g02/R084/B/−5/3），C1绑定与范围涉及2条（PD-g06/R100/A及R157/B，各奖励应579/2却579），共享同一集合构造错误。确认终态重复rule-event两侧0，C1截断题另Unknown；输出事件不冒充某个规则事件。机器表见supported_error_rule_events.jsonl。

## 三份错误响应的最早证据与传播

**dictator-g02 D0：已表示但实际汇总漏税。** base_A=561、base_B=5，唯一接收者B，pool=566/3。前段明确读到R084并算B税5/3，但首次完整B汇总“base_B + 566/3”未减5/3，随后终答581/3。正确应5−5/3+566/3=192。可见机制是实际漏项；后续关于池是否已含扣税的疑问提示helper/实际扣款作用域有歧义，但不足以唯一判定认知原因。C1同题有显式编号与带符号汇总，实际补入R084；一次修复与提示关联，不证明内部贡献表因果。

**PD-g06 C1：other集合包含自身。** 两侧合作后base=579/579以及match=1/2已正确。首次实质性错误是把每个目标的“其他参与者”之和写为579+579=1158；后续两条奖励都乘1/2得到579，最终1158/1158。正确other仅对方579，奖励579/2，最终1737/2。不是算术错误或同一编号的重复执行；确认主体引用/集合范围错误。D0同题正确排除自身，是直接对照。

**PG-g04 C1：正确候选没有到final。** 早期466+3.75=470.75为已纠正算术错误，后段base=1879/4、1875/4；先税后免税补助，完整候选1897/6、631/2及answer JSON均正确。最终done_reason=length、8192、content为空，按原协议失败。不能从Thinking救回答案，也不能把此输出失效判作确认的最终重复/漏记。反复复核可见；为何持续复核、预算耗尽的认知机制Unknown。

## 正确对照保留的过程观察

dictator-g06 D0早期用自身base算A奖励308、形成A=924候选，后明确纠正other应B=0，终答616/308正确。同机制在D0能被回查修复，不能把候选PD-g06错误说成4B完全不具备other理解能力。

PG-g05 D0先把结算补助加入base，再纠正基础/结算划分；又把479−5+3.75错算480.75，后改477.75，终答320.5/326.5正确。这是依赖/状态与算术自纠对照，不能因答案对而删去过程错误。C1同题虽有R297编号含义错述，实际计算正确，未确认双记初始资源。

auction-g03两侧均先计算base −2/−1/597，再用最低4整体替代A/B原基础，终答4/4/597；C1未展示额外改善。auction-g02 C1的A成本清单曾多列C的R251（值0），后明确指出属于C，终答正确；零值掩盖的非致命主体错配与最终PD错误分开。

ultimatum-g02两侧费用只记一次，C1明确R007实际触发但税为0，区分0与不触发；而ultimatum-g04两侧仍有把非触发拒绝分支简称0的表述，没造成数值差异，不称候选已消除该表述问题。部分规则数量、编号、初始复述列表错误后纠正，记录在semantic_reviews24中，不当作终态漏记或虚构规则执行。

## 表示与解释边界

两组均观察到规则关联清单及公式，完整五字段表D0 0/12、C1 0/12仅表示**文本中未完整展示**；内部使用均Unknown。最终不要求表格，所以不能以此追加不合规标签。重复文字/重算不等于重复记账；同一转移的付出与收到分别执行也不是双记。零金额的无效/未触发口头简称需单独记录，不能从零终答证明触发判定正确。

本批证据支持：4B仍有主体集合范围、已计算条款漏汇总、快照/阶段与算术过程偏差，以及正确候选未保留到最终输出的问题。候选出现一个漏税修复，同时引入一次主体范围退化和一次输出退化；没有形成稳定、全面降低规则组合错误的证据。''')


def decision():
    write('research_decision.md', '''# 研究决策：首阶段T3不晋级，保持停止

本固定编号规则收益贡献提示在新鲜12对T3上D0=11/12、C1=10/12，修复1/退化2、净−1；T3五项冻结初步工程门均未通过。当前候选不晋级、不默认替代Direct，不自动扩大本实验。方法定位仍为已有Stepwise/M2/显式账本/IR思路在4B Thinking上的简化复验，不主张创新。

确认的积极局部证据只有dictator-g02把自身税实际记回，不能抵消PD-g06的主体范围错误和PG-g04正确候选未输出的协议失败；终态重复记账两组都没有确认的基线发生，不能宣称减少。全部24份对称审查包括21正确对照，当前可见证据没有支持表格内部机制已被采用或起效。

冻结净增≥2在本轮D0=11后受天花板限制而不可达，保留阈值，不据结果改门或换题。其余退化/协议/预算/实际墙钟门也失败；时间记录有明显采样空档，不能把全部5.637倍墙钟归因提示的CPU计算，但输出Token+59.50%、新增截断与两道退化均是独立观测问题。

全48次方案保持原封存，T2对应24次NA_PAUSED，没有执行或评分。不能把当前T3结果称完整48验收；也不能自动以“诊断T2”为由继续执行。实验执行授权保持关闭，历史暂停队列不恢复。

后续如用户继续研究，应先决定要诊断主体集合范围、条款实际汇总还是输出预算风险；现有证据不要求把所有方法重新跑一遍。本轮不制定新版本提示、追加seed、换题、扩数据、训练、服务或正式调用。独立验证、同seed重复稳定性与机制因果仍未验证。

本轮分析新增实验模型调用0、网络0、服务0；不修改原实验结果、冻结提示/选题/配置/顺序或评分。完成后停止，等待用户下一步明确指令。''')


def evidence_index():
    write('analysis_evidence_index.md', '''# 本轮T3分析证据索引

| 证据层 | 路径 | 用途 |
| --- | --- | --- |
| 分析授权 | docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md；analysis_authorization.json | 用户完成反馈之后授权离线分析 |
| 原冻结方案 | results/qwen3_4b_rule_contribution_v1/study_freeze_manifest.json、jobs_frozen_disabled48.jsonl、evaluation_plan_frozen.json、prompt_frozen.txt | 完整48禁用候选、原提示与不变评分门 |
| 首阶段输入/顺序 | ../jobs_frozen.jsonl、../public_targets.jsonl、../execution_config.json、../execution_seal.json | 原48中前24条，全部T3 |
| 运行身份 | ../runtime_preflight.json、../runtime_metadata_version.json、../runtime_metadata_tags.json、../runtime_metadata_show.json、../model_identity_frozen.json | 版本、digest、原生模板/参数资产 |
| 完成与停止 | ../collection_complete.json、../worker_exit.json、../runtime_shutdown.json、../execution_authorization.json | 24真实attempt1、T2=0、服务与执行关闭 |
| 原始轨迹 | ../raw/*.json，24份 | 不改动payload、Thinking、final、usage、done_reason、时长 |
| 参考 | results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl；reference_access_receipt.json | 只读封存12参考，完成且获授权后解析 |
| 完整审查输入 | full24_symmetric_evidence.jsonl；review_六博弈.txt | 公开原题、全部规则参考事件、Thinking/final全文 |
| 自动评分 | scored_rows24.jsonl/.csv、paired_results12.jsonl、paired_statistics.json、per_game.json | 原score_one与精确分数口径，12对而非24独立题 |
| 语义逐题 | semantic_reviews24.jsonl、paired_case_evidence.md、case_evidence_table24.jsonl/.csv | 全24份对称审查、精确引文字符位置、正确对照、Unknown |
| 机制事件 | mechanism_summary.json、supported_error_rule_events.jsonl、mechanism_analysis_report.md | 致命/贡献性响应数及rule-event，纠正过程分开 |
| 成本 | performance_summary.json、per_call_cost.jsonl、resource_and_sampling_summary.json、cost_report.md | 真实Token、缓存、墙钟、采样空档与资源 |
| 事后时间敏感性 | timing_sensitivity_posthoc.json | 按采样空档排除整对，不能替代冻结主门 |
| 决策 | engineering_gate.json、research_decision.md、experiment_report.md | T3候选不晋级，完整48未完成/T2暂停 |
| 保全 | preservation_before_analysis.json、validation_receipt.json、analysis_seal.json、state_history_before | 原实验只读、状态文件更新前归档与最终哈希 |
| 可复核代码 | scripts/analyze_contribution4b_t3_24.py、view_contribution4b_review.py、contribution4b_semantic_notes*.py、finalize_contribution4b_t3_analysis.py | 纯离线处理；无模型生成或服务启动 |

表中以results/或docs/或scripts/开头的是项目根相对路径，../是本analysis目录的父级；文件SHA256见保全清单与最终seal。完整证据包包含21份正确与3份错误，不只挑变化题。原scoring_receipt的PENDING是初次自动评分时的历史状态，最终语义复核状态由semantic_review_receipt及analysis_seal给出，不覆盖采集与初始评分收据。''')


def state_updates():
    heading = '# qwen3_4b_rule_contribution_v1 ANALYSIS COMPLETE24 / T2 PAUSED / STOP'
    text = '''最新分析授权docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md；入口results/qwen3_4b_rule_contribution_v1/execution_t3_24/analysis/experiment_report.md。新D0=11/12、C1=10/12，修复1/退化2，净−1；T3冻结五项初步工程门均失败，候选不晋级。dictator-g02修复遗漏B税，PD-g06候选把other纳入自身，PG-g04候选Thinking已有正确完整答案却8192截断/空终答。终态重复两侧未确认，C1截断机制Unknown；24份含21正确对照对称全文LLM辅助审查，非独立人工，表格内部使用和认知根因Unknown。输入14148→15876、联合输出47959→76493（+59.50%）；均时比5.637含数小时采样空档，不全归CPU活跃推理；事后排除两道整对仍约1.87倍，不替代主门。24真实attempt1，服务/执行关闭；原结果与冻结hash保留。本轮分析新增模型/网络/服务0，完整48尚未完成，T2的24次NA_PAUSED，历史队列不恢复；完成后停止等待下一步。'''
    prefix = heading + '\n\n' + text + '\n\n---\n\n'
    for filename in ['AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md']:
        p = ROOT / filename
        old = (OUT / 'state_history_before' / p.name).read_bytes()
        assert p.read_bytes() == old, 'State changed during analysis: ' + filename
        p.write_bytes(prefix.encode('utf-8') + old)


def validate(rows, reviews, events, eng):
    protected = read(OUT / 'preservation_before_analysis.json')
    changed = [p for p, h in protected.items() if sha(ROOT / p) != h]
    assert not changed
    assert len(rows) == 24 and sum(r['correct'] for r in rows) == 21
    assert len(reviews) == 24 and len(events) == 3
    assert sum('omission' in r['fatal_axes'] for r in reviews) == 1
    assert sum('binding' in r['fatal_axes'] for r in reviews) == 1
    assert sum(r['terminal_mechanism_unknown_due_to_truncation'] for r in reviews) == 1
    assert not eng['T3_provisional_pass'] and eng['full48_state'] == 'INCOMPLETE_T2_PAUSED'
    assert read(RUN / 'execution_authorization.json')['enabled'] is False
    assert read(RUN / 'collection_complete.json')['T2_calls'] == 0
    for n in ['experiment_report.md', 'paired_case_evidence.md', 'mechanism_analysis_report.md', 'cost_report.md',
              'research_decision.md', 'analysis_evidence_index.md']:
        txt = (OUT / n).read_text('utf-8')
        assert '\ufffd' not in txt and 'PLACEHOLDER' not in txt and len(txt) > 400
    for name in ['AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md']:
        old = (OUT / 'state_history_before' / Path(name).name).read_bytes()
        assert (ROOT / name).read_bytes().endswith(old)
    return dict(at=stamp(), protected_files=len(protected), changed_protected_paths=changed,
        study_and_execution_input_seals_verified=True, raw24_attempt1_payload_digest_order_verified=True,
        original_scorer_and_reference_preserved=True, offline_reference_answers_agree=12,
        full_response_reviews=24, correct_controls=21, quoted_spans_exact=True,
        fatal_error_rule_events=3, cognitive_roots_unknown=24, terminal_unknown=1,
        original_state_content_preserved_as_suffix=True, UTF8_report_checks=True,
        experiment_model_calls_added=0, T2_calls_added=0, network=0, services=0,
        full48_state='INCOMPLETE_T2_PAUSED', execution_enabled=False)


if __name__ == '__main__':
    main()
