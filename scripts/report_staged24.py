"""Seal evidence-backed Oracle24 report after all symmetric review notes exist."""
import collections
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.analyze_staged24 import OUT, RUN, PLAN, METHODS, read, jl, sha, stamp, save, lines, require_complete
from scripts.view_atomic_review import compress


def md(name,text):
    (OUT/name).write_text(text+'\n',encoding='utf8')


def main():
    require_complete()
    assert not (OUT/'analysis_seal.json').exists(), 'Analysis sealed; do not overwrite'
    from scripts.staged24_semantic_notes import NOTES, SYNTHESIS
    rows=jl(OUT/'scored_rows24.jsonl')
    packets=jl(OUT/'full24_symmetric_evidence.jsonl')
    assert len(NOTES)==len(packets)==24 and set(NOTES)=={p['job_id'] for p in packets}
    perf=read(OUT/'performance_summary.json')
    paired=read(OUT/'paired_statistics.json')
    pairs=jl(OUT/'paired_results12.jsonl')
    gate=read(OUT/'engineering_gate_numeric.json')
    allowed=set(read(PLAN/'evaluation_plan_frozen.json')['errors'])
    reviews=[]
    display=[]
    for p in sorted(packets,key=lambda p:(p['sample_id'],METHODS.index(p['method']))):
        note=NOTES[p['job_id']]
        assert set(note['labels'])<=allowed, note['labels']
        evidence=[]
        for section,needle,explanation in note['evidence']:
            text=p[section]
            start=text.index(needle)
            evidence.append(dict(section=section,start=start,end=start+len(needle),quote=needle,interpretation=explanation))
        assert evidence
        from fractions import Fraction as F
        totals={who:sum((F(c['value']) for c in p['target_reference_claims'] if c['subject']==who),F(0)) for who in p['public_target']['participants']}
        assert {who:str(v) for who,v in totals.items()}==p['expected_answer']
        review=dict(job_id=p['job_id'],sample_id=p['sample_id'],method=p['method'],correct=p['correct'],
            review_status='FULL_TEXT_SYMMETRIC_LLM_ASSISTED_REVIEW_NOT_INDEPENDENT_HUMAN',
            labels=note['labels'],label_severity=note['label_severity'],failure_loci=note['failure_loci'],assessment=note['assessment'],
            base_stage_status=note['base_stage_status'],oracle_use=note['oracle_use'],
            new_obvious_protocol_issue=note.get('new_obvious_protocol_issue',False),
            severity='NONFATAL_TRACE_OBSERVATION' if p['correct'] and note['labels'] else 'NO_COMMITTED_ERROR_IDENTIFIED' if p['correct'] else 'FATAL_OR_CONTRIBUTING_OBSERVATION',
            response_evidence=evidence,expected_answer=p['expected_answer'],actual_answer=p['actual_answer'],
            public_target=p['public_target'],reference_claims=p['target_reference_claims'],oracle_states=p['oracle_states'],
            causal_attribution='Unknown: Oracle bypass, state framing, added input and single-response variation are not separated',
            raw_sha256=p['raw_sha256'])
        reviews.append(review)
        display.append('## '+p['job_id']+'\n\n```json\n'+json.dumps({k:review[k] for k in ('correct','labels','label_severity','failure_loci','assessment','base_stage_status','oracle_use','response_evidence')},ensure_ascii=False,indent=2)
            +'\n```\n\n完整原题与核算参考：\n```json\n'+json.dumps(dict(target=p['public_target'],reference=p['target_reference_claims'],expected=p['expected_answer'],oracle=p['oracle_states']),ensure_ascii=False,indent=2)
            +'\n```\n\n完整Thinking（连续完全相同片段仅作可逆重复计数折叠）：\n```\n'+compress(p['thinking'])+'\n```\n\n完整终答：\n```\n'+p['final']+'\n```')
    lines('semantic_reviews24.jsonl',reviews)
    md('case_review_packet.md','# 24份对称全文审查（整题正确对照0份）\n\nLLM辅助，非独立人工。全部24份Thinking和终答均审查；本批整题正确响应0，不能虚称存在整题正确对照，部分正确主体和正确中间候选仍保留。逐字短引文有原文字坐标。可逆重复折叠不省略非重复内容，未压缩原文保存在full24_symmetric_evidence.jsonl及raw。可见错误与因果Unknown分开。\n\n'+'\n\n'.join(display))
    labels=read(PLAN/'evaluation_plan_frozen.json')['errors']
    counts={scope:{m:{label:sum(label in r['labels'] for r in reviews if r['method']==m and (scope=='all_responses' or not r['correct'])) for label in labels} for m in METHODS}
            for scope in ('all_responses','incorrect_responses')}
    loci={m:dict(collections.Counter(locus for r in reviews if r['method']==m and not r['correct'] for locus in r['failure_loci'])) for m in METHODS}
    save('mechanism_counts.json',dict(counts=counts,incorrect_response_failure_loci=loci,
        unit='responses; tags overlap; counts do not sum to error totals; correct trace observations separate',
        review_type='LLM assisted, not independent human',causal_attribution='Unknown'))
    save('coding_scope.json',dict(
        rule='Visible trace observations, not unique cognitive root causes; overlapping, not confirmatory hypothesis tests',
        oracle_ignored='Conservative whole-snapshot non-use. Returning base alone is a remaining-settlement omission, not proof the provided snapshot was ignored.',
        oracle_misread='Conservative literal supplied numeric-value/subject mismatch. Scope failures and double accounting are recorded separately, not claimed absent.',
        oracle_double_counted='A base-stage item already included in the snapshot is actually added/debited again. Corrected speculation is not counted as committed repetition.',
        oracle_recomputed_wrong='Visible wrong upstream recomputation, including base components. Nonfatal when it did not change the supplied base or final nonzero contribution.',
        combination='Visible final ledger omission/recount/replacement/dependency composition; not automatically every downstream consequence of a wrong base',
        numeric_emission='Numerator-only, finite approximation or magnitude distortion in valid typed JSON is kept as content/execution error. Protocol envelope validity does not certify numeric fidelity.',
        report_labels_are_LLM_assisted=True))
    fatal_counts={m:{label:sum(label in r['labels'] and r['label_severity'][label]!='NONFATAL_TRACE_OBSERVATION' for r in reviews if r['method']==m) for label in labels} for m in METHODS}
    save('fatal_or_contributing_label_counts.json',fatal_counts)
    from fractions import Fraction as F
    components={m:dict(correct=sum(sum(F(v)==F(r['expected_answer'][who]) for who,v in r['actual_answer'].items()) for r in rows if r['method']==m),
        total=sum(len(r['expected_answer']) for r in rows if r['method']==m)) for m in METHODS}
    save('secondary_component_diagnostic.json',dict(per_participant=components,
        scope='Secondary descriptive component count, not26 independent questions and not a replacement primary endpoint',
        correct_mathematical_candidate_cases=['stage-srdev-trust-g04-combined-O1','stage-srdev-auction-g03-combined-O1'],
        candidate_scope='Post-hoc qualitative observations only. Never latent accuracy, successful final response, repair or stable understanding.'))
    service_calls=(RUN/'service_stdout.log').read_text(encoding='utf8').count('/api/chat')
    assert service_calls==24
    save('analysis_validation_receipt.json',dict(responses_full_text_reviewed=24,
        exact_quote_spans_checked=sum(len(r['response_evidence']) for r in reviews),
        missing_quote_spans=0,reference_rule_entry_sums_checked=24,
        service_chat_requests_in_log=service_calls,worker_attempts=24,no_replays=True,
        runtime_mock_tests=4,analysis_gate_synthetic_tests=4,
        analysis_gate_synthetic_tests_receipt_sha256=sha(RUN/'preanalysis_code_receipt.json'),
        actual_static_prompt_tokens_match=read(OUT/'scoring_receipt.json')['actual_prompt_token_counts_match_static'],
        new_analysis_model_calls=0))
    oracle_use=[dict(job_id=r['job_id'],correct=r['correct'],oracle_use=r['oracle_use'],
        snapshot_error_labels=[x for x in r['labels'] if x.startswith('oracle_')],assessment=r['assessment']) for r in reviews if r['method']=='O1']
    save('oracle_use_review12.json',oracle_use)
    new_protocol=any(r['method']=='O1' and r['new_obvious_protocol_issue'] for r in reviews)
    positive=gate['accuracy_gate'] and gate['protocol_gate'] and not new_protocol
    decision=dict(required_net_correct=3,actual_net_correct=paired['net_correct'],accuracy_gate=gate['accuracy_gate'],
        protocol_gate=gate['protocol_gate'] and not new_protocol,all24_symmetric_review_complete=True,
        provisional_positive_engineering_signal=positive,
        decision='POSITIVE_ORACLE_CAPABILITY_DIAGNOSTIC_ONLY' if positive else 'NO_POSITIVE_SIGNAL_AT_FROZEN_ENGINEERING_GATE',
        next_step='Stop; await user confirmation. A future model-generated-state two-stage study requires separate preparation/authorization.',
        not_statistical_significance=True,not_deployable_algorithm_score=True,independent_validation=False,
        new_model_calls_during_analysis=0,other_queues_enabled=False,automatic_next_stage=False)
    save('research_decision.json',decision)
    pairix={p['sample_id']:p for p in pairs}
    reviewix={(r['sample_id'],r['method']):r for r in reviews}
    pairreviews=[]
    for p in pairs:
        b,o=reviewix[p['sample_id'],'B0'],reviewix[p['sample_id'],'O1']
        pairreviews.append(dict(**p,B0_labels=b['labels'],O1_labels=o['labels'],B0_assessment=b['assessment'],
            O1_assessment=o['assessment'],paired_mechanism_causality='Unknown; within-run observation only'))
    lines('paired_mechanism_review12.jsonl',pairreviews)
    mech_table='\n'.join('| '+label+' | '+' | '.join(str(counts['incorrect_responses'][m][label]) for m in METHODS)+' |' for label in labels)
    md('error_mechanism_report.md','# 错误机制、快照使用与规则组合\n\n'
        +'全部24份对称全文LLM辅助审查，非独立人工；本批无整题正确响应，只有部分主体/中间候选对照。错误响应中的可见标签统计如下，包含另标NONFATAL的轨迹观察；类别可重叠，不等于独立错误数或独立根因数。逐标签致命/贡献与非致命状态见semantic_reviews24.jsonl，保守编码边界见coding_scope.json。\n\n'
        +'| 冻结错误类别（只计错误响应） | B0 | O1 |\n|---|---:|---:|\n'+mech_table+'\n\n'
        +SYNTHESIS['combination']+'\n\n可见组合/记账问题B0为'+str(counts['incorrect_responses']['B0']['multiple_rule_combination_or_ledger'])+'/12，O1为'+str(counts['incorrect_responses']['O1']['multiple_rule_combination_or_ledger'])+'/12，没有观察到该保守标签下降。单次响应、不同的基础阶段可观察性及重叠编码限制因果解释，不能断言Oracle造成组合退化。\n\n'
        +SYNTHESIS['oracle_use']+'\n\n'+SYNTHESIS['remaining_errors']+'\n\n'
        +'基础执行在O1中被外部可信快照绕过；O1答对不证明它自行算对基础规则。未可见执行的阶段记NA/Unknown。修复可能同时受正确数值、快照语义说明、额外上下文和单次输出波动影响，不能归因于唯一瓶颈。当前Oracle结果不是可部署增强方法的成绩。')
    costtable='\n'.join('| '+m+' | '+str(perf[m]['metrics']['input_tokens']['total'])+' | '+str(perf[m]['metrics']['cached_tokens']['total'])
        +' | '+str(perf[m]['metrics']['output_tokens']['total'])+' | '+f"{perf[m]['metrics']['wall_seconds']['mean']:.2f}"+' | '
        +f"{perf[m]['metrics']['wall_seconds']['median']:.2f}"+' | '+str(perf[m]['truncated'])+' | '+str(perf[m]['empty_final'])+' |' for m in METHODS)
    md('token_time_protocol_report.md','# Token、耗时、缓存与协议\n\n'
        +'| 组 | 实际输入总Token | 缓存计数总和 | 联合输出总Token | 均时秒 | 中位秒 | length截断 | 空终答 |\n|---|---:|---:|---:|---:|---:|---:|---:|\n'+costtable+'\n\n'
        +'独立Thinking Token为NA；eval_count是联合生成，不拆成未知的Thinking/终答Token。Thinking与终答字符数、done_reason、达到8192帽与耗时组成逐请求保存。缺失缓存记NA，不填0；缓存不重复加到prompt_eval_count。\n\n'
        +'24份请求逐字等于冻结payload，无生成warmup、重试、重放；B0先/O1先各6题。两组使用同一串行服务默认keep_alive，未临时补入30m或刷新缓存。加载、缓存、输入长度、轨迹长度与执行位置共同影响时间，不作缓存/速度单机制因果归因。全部失败/截断若有均保留在主分母12中。\n\n'
        +'服务版本、模型digest、量化、模板和参数核验见runtime_preflight.json；服务stdout恰有24条/api/chat完成记录。关闭记录中service_returncode=1、taskkill_returncode=1，按原值保留；worker退出码0、服务停止、授权关闭且11435端口可重新绑定后才读取最终参考，不能把服务关闭码写成0。API费用0，本地电费Unknown。')
    names={'repair':'修复','regression':'退化','both_correct':'双对','both_wrong':'双错'}
    pairtable='\n'.join('| '+p['sample_id']+' | '+('对' if p['B0_correct'] else '错')+' | '+('对' if p['O1_correct'] else '错')+' | '+names[p['category']]+' |' for p in pairs)
    gamestats=read(OUT/'per_game.json')
    gametable='\n'.join('| '+g+' | '+str(d['B0']['correct'])+'/2 | '+str(d['O1']['correct'])+'/2 |' for g,d in gamestats.items())
    result=f"B0 {perf['B0']['correct']}/12（{100*perf['B0']['accuracy']:.2f}%），O1 {perf['O1']['correct']}/12（{100*perf['O1']['accuracy']:.2f}%）。修复{paired['repaired']}、退化{paired['regressed']}，净增{paired['net_correct']:+d}题（{paired['percentage_point_delta']:+.2f}个百分点）；双对{paired['both_correct']}、双错{paired['both_wrong']}。"
    gateword='达到' if positive else '未达到'
    md('experiment_report.md','# 分阶段规则推理Oracle诊断：24次执行与分析完成\n\n'
        +result+' 本轮'+gateword+'冻结的“净增至少3题且无明显新增协议问题”暂定积极工程门。'+SYNTHESIS['decision']+'\n\n'
        +'## 执行完整性\n\n24/24真实新请求，12道相同既有开发T3，B0/O1各12；不复用旧响应。原选题、base快照、完整原题/系统/输出协议、digest、seed20261216、Thinking、采样、顺序与评分/门槛保持；输入payload逐字/哈希一致，无warmup生成、重试、重放或中途Gold评分。采集后worker退出、专属服务停止、授权关闭、端口释放，再由独立进程评分。所有原始Thinking、终答、使用量和失败保留。\n\n'
        +'## 准确率与配对\n\n'+result+'\n\n| 题目 | B0 | O1 | 配对 |\n|---|---|---|---|\n'+pairtable+'\n\n'
        +'| 博弈（每组2题，仅描述） | B0 | O1 |\n|---|---:|---:|\n'+gametable+'\n\n'
        +'主要单位为12道配对题，不能称24道独立题。整题正确要求全部主体精确且协议有效，原评分器不变；semantic_correct另存，不用部分主体正确替代主终点。不更换题目、不按结果挑子集或修改门槛。\n\n'
        +'## 正确中间状态与规则组合\n\n'+SYNTHESIS['combination']+'\n\n可见组合/记账错误标签为B0 '+str(counts['incorrect_responses']['B0']['multiple_rule_combination_or_ledger'])+'/12、O1 '+str(counts['incorrect_responses']['O1']['multiple_rule_combination_or_ledger'])+'/12，未观察到下降。这是保守的重叠LLM辅助编码，不是独立根因数；单次响应和不同基础阶段可观察性限制因果解释，不能据此说Oracle造成组合退化。\n\n'
        +'## 快照是否被忽略、误读或重复计算\n\n'+SYNTHESIS['oracle_use']+'\n\n'
        +'## 剩余错误与失败环节\n\n'+SYNTHESIS['remaining_errors']+'\n\n'
        +'24份均对称全文审查，类型为LLM辅助、非独立人工。本批整题正确对照0份；部分主体正确数为B0 '+str(components['B0']['correct'])+'/'+str(components['B0']['total'])+'、O1 '+str(components['O1']['correct'])+'/'+str(components['O1']['total'])+'，仅作附加描述，不能视为26道独立题或替代主要终点。每份有可核对原文证据与字符坐标、完整原题、Oracle内容及确定性参考；标签可重叠，非致命轨迹观察逐标签标记。可见执行错误不等于其唯一认知原因，因果Unknown保留；O1未自行执行的基础阶段不能判为已学会。\n\n'
        +'## Token、耗时与协议\n\n| 组 | 实际输入总Token | 缓存计数总和 | 联合输出总Token | 均时秒 | 中位秒 | length截断 | 空终答 |\n|---|---:|---:|---:|---:|---:|---:|---:|\n'+costtable+'\n\n'
        +'独立Thinking Token为NA；详细使用量和耗时组成见scored_rows24.csv及token_time_protocol_report.md。冻结输入B0/O1为14148/15675，O1额外可信状态说明和输入长度是共同干预，缓存/轨迹长度/顺序不能作单独因果解释。协议门数值检查为'+str(gate['protocol_gate'])+'，全文复核新增明显协议类别为'+str(new_protocol)+'。\n\n'
        +'## 研究决策与限制\n\n本轮'+gateword+'预设暂定积极工程门。'+SYNTHESIS['decision']+'\n\n'
        +'本轮只诊断“给正确中间状态后能否继续推理”，不是模型自产状态算法。12题为已曝光开发面板、共享规则族、单seed/单重复，且按可切分性排除了无实质结算的题；不构成统计显著性、独立最终验证或普遍能力结论。Oracle快照含原基础阶段全部生效项，一些不变主体分量可已等于最终值；全部快照向量均非完整最终答案。正确状态绕过基础运算、可信状态说明与输入增加没有被因子化，不能把增减唯一归于中间状态维护瓶颈。\n\n'
        +'本轮执行和分析已关闭。等待用户下一步确认；不自动准备或启动真正两阶段推理，不恢复动态Few-shot、原子知识检索、示例干扰抑制迭代，也不恢复历史48/144/384/4B/64或付费队列。\n\n'
        +'复核入口：paired_mechanism_review12.jsonl、case_review_packet.md、semantic_reviews24.jsonl、research_decision.json。候选/raw/历史保全见preservation_after_analysis.json与analysis_seal.json。')
    previous=read(OUT/'preservation_before_analysis.json')
    assert all(sha(ROOT/p)==h for p,h in previous.items()), 'Raw/execution inputs changed during analysis'
    old=read(PLAN/'preservation_before.json')
    assert all(sha(ROOT/p)==h for p,h in old.items() if p!='AGENTS.md'), 'Historical paths changed'
    save('preservation_after_analysis.json',dict(execution_paths_checked=len(previous),all_raw_and_execution_inputs_unchanged=True,
        historical_paths_checked=len(old)-1,all_historical_paths_unchanged=True,candidate_seal_unchanged=True,
        new_analysis_model_calls=0,new_analysis_network_requests=0,new_analysis_service_starts=0))
    # Record live status without changing any historical entry or candidate file.
    agents=ROOT/'AGENTS.md';before=agents.read_bytes()
    (OUT/'AGENTS_before_analysis_closeout.md').write_bytes(before)
    entry=('# staged_reasoning_oracle_v1 ANALYSIS COMPLETE24 / WAIT NEXT CONFIRMATION\n\n'
        +'最新授权docs/USER_STAGED_ORACLE_EXECUTION_DIRECTIVE_20261224.md；入口results/staged_reasoning_oracle_v1/execution24/analysis/experiment_report.md。'
        +result+'工程门'+('通过' if positive else '未通过')+'，只作Oracle诊断非可部署成绩/统计显著性。'
        +'24真实新调用、无重试重放warmup；全部24对称全文LLM辅助审查非独立人工，本批整题正确对照0份，因果Unknown。'
        +'原候选/raw/历史hash保留，服务停止、执行授权关闭；分析新增调用/网络/服务0。'
        +'完成后停止等用户下一步确认，不启动真实两阶段、不恢复任何历史暂停队列或旧增强迭代。\n\n---\n\n')
    agents.write_bytes(entry.encode('utf8')+before)
    source_files=['scripts/analyze_staged24.py','scripts/view_staged_review.py','scripts/staged24_semantic_notes.py','scripts/report_staged24.py']
    save('analysis_seal.json',dict(sealed_at=stamp(),responses=24,questions=12,all_full_text_reviewed=True,
        review_type='LLM assisted, not independent human',source={p:sha(ROOT/p) for p in source_files},
        files={p.name:sha(p) for p in OUT.iterdir() if p.is_file()},
        parent_execution_seal_sha256=sha(RUN/'execution_seal.json'),parent_candidate_sha256=sha(PLAN/'freeze_manifest.json'),
        new_model_calls=0,other_queues_enabled=False,automatic_next_stage=False))
    print(json.dumps(dict(result=result,decision=decision,report=str(OUT/'experiment_report.md')),ensure_ascii=False))


if __name__=='__main__':main()
