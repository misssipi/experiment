"""Write prospective analysis/review artifacts and seal an offline-only candidate."""
import json
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_staged_oracle import OUT, dump, lines, read, jl, sha, variant, GAMES


def md(name, text):
    p = OUT/name
    assert not p.exists()
    p.write_text(text+'\n', encoding='utf8')


def main():
    assert not (OUT/'freeze_manifest.json').exists(), 'Already sealed; do not overwrite'
    rows = jl(OUT/'public_targets12.jsonl')
    states = {x['sample_id']: x['values'] for x in jl(OUT/'oracle_states12.jsonl')}
    proofs = {x['sample_id']: x for x in jl(OUT/'oracle_verification12.jsonl')}
    boundaries = jl(OUT/'answer_boundary_audit12.jsonl')
    assert len(rows) == len(boundaries) == 12 and not any(x['complete_snapshot_vector_equals_final'] for x in boundaries)
    cfg = read(OUT/'experiment_config_disabled.json')
    assert not any(cfg[k] for k in ('enabled', 'readiness', 'execution_authorized'))
    parent_jobs = jl(ROOT/'results/atomic_rule_knowledge_v1/pilot_jobs_frozen_disabled.jsonl')
    parent = next(j['payload'] for j in parent_jobs if j['method'] == 'B0')
    assert all(j['payload']['options'] == parent['options'] and j['payload']['model'] == parent['model']
               and j['payload']['think'] == parent['think'] and j['payload']['messages'][0] == parent['messages'][0]
               for j in jl(OUT/'jobs_frozen_disabled24.jsonl'))
    dump('inherited_controls_check.json', dict(model_and_options_and_system_match_prior_B0=True,
        parent_jobs_sha256=sha(ROOT/'results/atomic_rule_knowledge_v1/pilot_jobs_frozen_disabled.jsonl'),
        model_digest=cfg['model_digest'], seed=20261216, reasoning_mode=True,
        residency_note='Prior keep_alive=30m is not set in this candidate; both methods use the same server default. Record realized load/cache/timing; make no timing-causality claim. Not a sampling change.'))
    plan = dict(primary_unit='12 paired development questions, not 24 independent questions',
        primary_metric='end_to_end_correct from unchanged src.answer_protocol.score_one; exact full-participant mapping and valid answer envelope',
        diagnostic_metric='semantic_correct, protocol_valid, interpretable, per-participant exact accuracy (secondary only)',
        score_source='src/answer_protocol.py', score_source_sha256=sha(ROOT/'src/answer_protocol.py'),
        fresh_B0_required=True, reuse_historical_responses=False,
        pair_table=['both_correct', 'repair_B0_wrong_O1_correct', 'regression_B0_correct_O1_wrong', 'both_wrong'],
        net_correct_gain='repair - regression = O1_correct - B0_correct',
        positive_signal=dict(minimum_net_correct_gain=3, minimum_net_percentage_point_gain=25,
            no_obvious_new_protocol_issue='Conservative prospective interpretation: zero O1-only invalid final envelopes, zero O1-only empty final/truncation events; O1 totals not worse than B0. Any newly observed class blocks a positive claim pending review, no post-hoc relaxation.',
            not_significance_criterion=True, not_deployable_algorithm_score=True),
        errors=['base_rule_understanding_or_execution', 'intermediate_state_participant_or_variable_binding',
                'remaining_rule_trigger_or_dependency', 'multiple_rule_combination_or_ledger',
                'oracle_ignored', 'oracle_misread', 'oracle_recomputed_wrong', 'oracle_double_counted', 'other_new_error'],
        evidence_policy='All24 symmetric full Thinking+final review, including correct controls; verbatim short spans, locations and rule IDs, visible error distinguished from causal Unknown; overlapping tags allowed.',
        missing_observation='Unknown; no visible execution of a stage is NA_NOT_EXECUTED_OR_NOT_OBSERVED, never counted as understood or error-free',
        oracle_effect_limit='Base execution bypass + trusted-state framing + extra context jointly change. A repair is diagnostic, not proof of an isolated causal bottleneck. Continued errors only localize visible remaining operations.',
        usage=['actual_prompt_eval_count', 'joint_completion_eval_count', 'independent_thinking_tokens_NA_unless_explicitly_available',
               'thinking_chars', 'final_chars', 'wall_seconds', 'total_duration', 'load_duration', 'prompt_eval_duration', 'eval_duration',
               'cache_metadata_available_else_NA', 'done_reason', '8192_cap', 'empty_final', 'protocol_failures'],
        truncation_policy='Record done_reason=length and reached-cap evidence separately; empty final is a separate indicator. Failures retained, no repairs/retries/replays.',
        lifecycle='After user authorization only: exactly24 fresh requests; pending before send, received only on complete response; no warmup/retry/interim Gold. Stop worker and service, close authorization before separate scoring.',
        decision='If positive, prepare a model-generated-state two-stage candidate for separately authorized independent validation. Otherwise stop current candidate/record inconclusive or negative; no automatic expansion.',
        limitations=['single seed and repeat', 'small exposed development panel', 'shared rule families',
            'selection intentionally excludes no-op/degenerate cuts; cannot generalize to all T3',
            'five settlement structures; no eligible nontrivial conditional-penalty/compensation chain in this source pool',
            'base-stage operations can include bonus/fee/local replacement specified as base; Oracle only supplied fixed base, not later settlements',
            'whole-vector answer exclusion does not forbid individual unchanged-participant payoff equality',
            'overall order balanced; per-game order not guaranteed', 'extra Oracle input tokens and trust framing confound mechanism attribution'],
        enabled=False, inference_calls_so_far=0)
    dump('evaluation_plan_frozen.json', plan)
    jobs = jl(OUT/'jobs_frozen_disabled24.jsonl')
    lines('response_review_template24.jsonl', [dict(job_id=j['job_id'], sample_id=j['sample_id'], method=j['method'],
        review_status='PENDING_NO_INFERENCE', correct=None, protocol_valid=None, truncation=None,
        base_stage_status='NOT_OBSERVED', error_tags=[], evidence_spans=[], oracle_use_status='NA_B0' if j['method']=='B0' else 'PENDING',
        visible_error_explanation=None, causal_attribution='Unknown', independent_human_review=False) for j in jobs])
    labels = {4:'税池再分配', 5:'整体保底覆盖', 6:'先税后补助', 7:'先补助后税', 8:'跨主体快照匹配'}
    table = '\n'.join('| '+s['sample_id']+' | '+labels[variant(s)]+' | '+', '.join(k+'='+v for k,v in states[s['sample_id']].items())+' |' for s in rows)
    remainder = {4:'自行确定接收者与人数，计算税池、每人的税与返还，再合并收益；不得把税后值反馈到base。',
        5:'逐主体判断整体保底条件，区分替换与叠加，保留未被覆盖者的收益。',
        6:'计算正base的税与免税补助，并合并最终收益。',
        7:'先把补助纳入税基，计算税与最终收益，不把税基额外入账。',
        8:'绑定其他主体，分别截取正base、计算匹配奖励并记入接收者，不循环更新快照。'}
    md('cut_and_remaining_work_review.md', '# Oracle切分与剩余任务审查\n\n12题均为原开发题，题面、状态、规则顺序和问题不改。只提供题面已定义的固定base变量。基础阶段包含哪些奖励、费用或局部替代，由原题的“基础阶段”边界决定；不是只提供经典博弈的朴素收益。\n\n'
        + '\n\n'.join('## '+s['sample_id']+'\n\nOracle：'+json.dumps(states[s['sample_id']],ensure_ascii=False)+'。\n\n快照定义编号：'+json.dumps(proofs[s['sample_id']]['snapshot_rule_ids'],ensure_ascii=False)+'。\n\n模型剩余任务：'+remainder[variant(s)]+'\n\n保留待执行的后续编号：'+', '.join(proofs[s['sample_id']]['remaining_rule_ids'])+'。未附加这些规则的触发结果或金额。' for s in rows)
        + '\n\n核验结论：所有完整快照向量都不同于完整最终答案。部分不受后续结算改变的单个主体收益可以与其最终值相同，详见answer_boundary_audit12.jsonl；不能声称每个数字都不是最终分量。审查为LLM辅助、非独立人工。')
    md('analysis_and_decision_plan.md', '# 冻结分析与研究决策\n\n主要单位为12道配对题；主分数使用原v3评分器的end_to_end_correct，必须全主体精确且协议有效。另报semantic_correct、协议有效、修复/退化/双对/双错，净增=修复−退化。不给部分主体正确替代整题主要终点，不按结果换分组或题目。\n\n'
        '全部24份Thinking与终答对称阅读全文，包含正确对照。逐项记录基础规则理解执行、主体/变量绑定、后续触发依赖、组合记账与新增错误；O1额外检查忽略、误读、错误重算及重复计算快照。没有可见执行的阶段记NA或Unknown，不把O1跳过基础阶段称为已经学会。可见轨迹错误与原因解释分开，修复也不能单独证明基础执行是唯一瓶颈。\n\n'
        '同时记录实际输入、联合输出Token、Thinking字符数、耗时、服务加载/缓存信息、空终答、done_reason与8192帽；独立Thinking Token不可得时记NA。比较各组总量、中位/均值与题内差异；缓存、额外输入、不同轨迹长度不作单独耗时因果解释。\n\n'
        '暂定积极信号：O1净增至少3道（25个百分点），并满足保守的无新增协议/截断问题条件：无O1独有的无效终答封装、空终答或截断事件，两组总数不恶化；新类别问题须人工讨论，不能自动放宽。该门不是统计显著性或通用效果证明。若不满足，记录负向或不确定，不挑子集晋级。\n\n'
        '积极后只准备模型自行生成中间状态的真实两阶段候选，另行验证上游状态正确率、错误传播、后续推理与额外调用成本；不得将Oracle正确状态的分数当可部署算法成绩，不自动增加调用或启动新阶段。\n\n'
        '将来执行也只允许24个新请求，pending/received留痕，无warmup、重试、重放或中途Gold评分；采集后关闭服务与授权，再启动单独评分进程。所有原始失败和截断保留。执行授权当前尚未开放。')
    # Durable receipt of the immediately preceding successful offline command.
    dump('test_receipt.json', dict(command='python -X utf8 -m unittest discover -s tests -p test_staged_oracle.py -v',
        tests=8, passed=8, result='OK', base_domain_checks=108,
        checks=['base arithmetic across108 states', 'no-op and degenerate cut exclusion', 'Oracle variable/value boundary',
                'paired prompt-only difference', 'order/budget/disabled authorization', 'preparation denied Gold and network',
                'runtime input guard denied Gold/proofs/history', 'disabled runtime loader refused'],
        reported_after_actual_success=True, model_calls=0))
    tokens = read(OUT/'token_summary.json')
    counts = Counter(variant(s) for s in rows)
    exposure = []
    for folder, name in [('coverage_fewshot_v1', 'pilot_public24.jsonl'), ('atomic_rule_knowledge_v1', 'pilot_public24.jsonl')]:
        p = ROOT/'results'/folder/name
        ids = {s['sample_id'] for s in jl(p)}
        exposure.append(dict(path=str(p.relative_to(ROOT)), sha256=sha(p), overlap=[s['sample_id'] for s in rows if s['sample_id'] in ids]))
    dump('public_history_exposure.json', dict(sources=exposure, only_public_manifests_parsed=True,
        historical_responses_or_scores_used=False, independent_final_test=False))
    md('readiness_report.md', '# 分阶段规则推理Oracle诊断：离线就绪，等待确认\n\n'
        '已完成12道T3选题、必要快照核验、两组提示审查及24份禁用请求。当前offline_ready=true；enabled/readiness/execution_authorized=false。本轮新增模型调用0、网络0、服务启动0、权重tensor读取0；没有启动任何暂停队列。动态Few-shot、原子规则检索和示例干扰抑制方向暂停迭代。\n\n'
        '## 选题与切分\n\n'
        '来源为现有structure_retrieval_v1的48道T3开发题，不新增题或改写题面。先依据公开规则、输入与明确基础/结算边界，排除快照即答案、无实质调整及全主体直接常数保底的候选，得到21道适用题。基础阶段适用性数值仅用于切分资格，不使用历史正确率、响应或预期增强效果。随后按六博弈广度轮转两轮，每次优先已选次数最少的结算结构，再按结构编号/题ID确定；全部入选题先通过资格门，没有为平衡数量纳入不适用题。\n\n'
        '最终六博弈各2题；五类结构为'+ '、'.join(labels[v]+str(n)+'题' for v,n in sorted(counts.items()))+'。源题中的罚款补偿链在当前状态下均无实质调整，因此本轮不覆盖这种链，不修改状态补齐。先冻结选题，再在单独进程生成快照与payload；之后独立参考核查只验12题，不重选或改提示。\n\n'
        '| 题目 | 后续结构 | 仅额外提供的快照 |\n|---|---|---|\n'+table+'\n\n'
        'Oracle只提供题面定义的base_A/base_B（拍卖含base_C），位于完整原始基础阶段之后、所有结算扩展之前。基础阶段内已有条件奖励/费用仍计入快照；后续条件、金额、税池、接收者、保底分支与最终收益均不提供。O1明确这些快照替代已完成的基础计算，不能与原基础项重复相加。它是可信中间状态干预，额外的信任说明与输入长度仍是解释限制。\n\n'
        '12题快照由独立手写基础公式、基础模板逐项求值、既有基础闭式公式及事件账本四路一致；108个既有基础状态回归通过。独立事后参考进程又核对原题快照声明及最终参考，12/12一致，完整快照向量等于完整答案为0。部分未受影响主体的分量可等于其最终收益，不能据此声称Oracle完全不暴露任何最终分量。\n\n'
        '## 分组与控制\n\n'
        'B0为完整原题Direct+Thinking；O1只在同一原题末尾附加快照与其作用域说明。无示例、知识单元或其他增强。原系统、JSON答复协议、全主体精确评分、模型digest和采样一致；Qwen3:1.7b，Thinking=true，seed20261216，temperature0.6/top_p0.95/top_k20/min_p0，CPU num_gpu0/num_thread8，16384上下文/8192输出。digest为`'+cfg['model_digest']+'`。\n\n'
        '共24次拟新增请求，题内两组相邻，B0先6题/O1先6题。游戏内部顺序不保证各1/1；顺序已冻结，未来不得看结果修改。必须运行新B0，不复用历史响应。请求未设置原实验的keep_alive=30m，两组使用相同服务默认值；这不改变采样，但加载/缓存/耗时须如实记录，不能跨实验作因果比较。\n\n'
        '## 输入预算与隔离\n\n'
        '历史分词元数据校准216/216一致；只读GGUF词表，无权重加载、服务或生成。B0总输入'+str(tokens['B0']['total'])+'，O1总输入'+str(tokens['O1']['total'])+'；O1共多'+str(tokens['O1']['total']-tokens['B0']['total'])+' Token。最大输入1664，加8192输出与256余量为10112，24/24通过16384预算。实际输出、Thinking独立Token、耗时、缓存与截断均未观测，记NA，不宣称性能收益。\n\n'
        '选择、Oracle生成、payload准备为独立离线进程，审计钩子禁止网络、子进程、Gold及历史响应/评分读取。历史示例/请求仅用于词表校准，不进入24份实验prompt。最终参考核查在冻结选题/快照/payload后独立进行，答案保存在offline_reference，不能进入运行输入。\n\n'
        'src/staged_oracle_runtime.py只含输入守卫和授权检查，无推理客户端。守卫在读取数据前安装，只允许冻结jobs/config/manifest，阻断Gold、历史数据和Oracle核验全文；八项测试包含实际拒读和禁用授权拒绝。没有声称OS级隔离，也未启动运行worker；授权后应另建执行目录与授权侧车，保留本候选原样，再接入该守卫。\n\n'
        '## 核验、分析及决策\n\n'
        '8项离线测试通过；12对提示及原题全文列于prompt_review_packet.md，切分/剩余编号列于cut_and_remaining_work_review.md。自然语言审查为LLM辅助，非独立人工。原评分器及公共输入不改；统计和机制审查见evaluation_plan_frozen.json、analysis_and_decision_plan.md及24行待填审查模板。\n\n'
        '主终点为12题的协议有效整题精确准确率及修复/退化，O1净增至少3题且无明显新增协议问题才记暂定积极工程信号；保守协议解释已冻结。不是显著性、创新或正式增强算法成绩。全部24份含正确对照对称全文审查，重点区分基础计算被绕过、变量绑定、后续触发依赖及组合记账；忽略/误读/重算/重复计算快照逐项留证。可见错误不等于已确定根因，Unknown和未执行阶段NA保留。\n\n'
        '12题均属于已曝光开发面板，规则族共享、每结构样本少、单seed/单重复，不能称独立最终测试。积极后才准备模型自产状态的真实两阶段候选，独立验证正确率与成本，不自动开跑。不积极也不按结果挑题或扩大实验。\n\n'
        '## 审阅入口与当前动作\n\n'
        '- 先审阅prompt_review_packet.md的12对完整提示，以及cut_and_remaining_work_review.md的切分和剩余任务。\n'
        '- 冻结清单：jobs_frozen_disabled24.jsonl；最终哈希：freeze_manifest.json。\n'
        '- 历史文件逐路径校验见preservation_after.json；AGENTS旧版全文另存，当前仅增加本轮状态入口。\n'
        '- 按用户明确要求等待确认；确认前24次调用均不执行，其他旧48/144/384/4B/64及付费队列继续关闭。')
    # Update only the current instruction entry; retain every previous byte.
    agents = ROOT/'AGENTS.md'
    saved = (OUT/'state_history_before/AGENTS.md').read_bytes()
    assert agents.read_bytes() == saved
    header = ('# staged_reasoning_oracle_v1 OFFLINE READY /24 INFERENCE DISABLED\n\n'
        '最新指令docs/USER_STAGED_ORACLE_OFFLINE_DIRECTIVE_20261224.md。暂停动态Few-shot、原子规则知识检索及示例干扰抑制迭代。入口results/staged_reasoning_oracle_v1/readiness_report.md。'
        '按公开结构从48道既有T3筛21适用并选12题，六博弈各2、五类后续结构；无历史正确率/响应选题。固定base快照四路核验，108基础状态/8测试/216词表校准通过；LLM辅助审查非独立人工。'
        '先冻结选题/Oracle/payload，再独立参考审查，完整快照即完整答案0，部分不变主体分量限制保留。B0/O1共24禁用请求、先后6/6，原digest/seed20261216/采样/Thinking/协议。'
        'O1净增>=3且无新增协议问题仅暂定积极工程信号，非显著性/可部署算法成绩；真实两阶段另行准备验证。输入14148/15675、最大1664；实际效果/输出/耗时NA。'
        '历史hash保留，新增调用/网络/服务0，offline_ready=true而enabled/readiness/execution_authorized=false。等用户确认；所有旧暂停队列不恢复。\n\n---\n\n')
    agents.write_bytes(header.encode('utf8')+saved)
    previous = read(OUT/'preservation_before.json')
    changed = [p for p,h in previous.items() if sha(ROOT/p) != h]
    assert changed == ['AGENTS.md'], changed
    dump('preservation_after.json', dict(protected_paths=len(previous), unchanged_paths=len(previous)-1,
        changes=changed, old_agents_sha256=sha(OUT/'state_history_before/AGENTS.md'),
        current_agents_sha256=sha(agents), original_agents_retained_exactly=sha(OUT/'state_history_before/AGENTS.md')==previous['AGENTS.md'],
        all_historical_results_data_code_unchanged=True))
    code_paths = ['scripts/prepare_staged_oracle.py', 'scripts/check_staged_oracle_reference.py',
        'scripts/finalize_staged_oracle.py', 'src/staged_oracle_runtime.py', 'tests/test_staged_oracle.py',
        'src/answer_protocol.py', 'src/envelope_prompt.py', 'scripts/tokenize_structure_offline.py',
        'scripts/build_formal_candidate.py', 'scripts/phase1_v04_templates.py', 'scripts/phase1_oracle.py',
        'docs/USER_STAGED_ORACLE_OFFLINE_DIRECTIVE_20261224.md']
    dump('freeze_manifest.json', dict(created_at=datetime.now(timezone.utc).isoformat(),
        version='staged-reasoning-oracle-diagnostic-v1', status='OFFLINE_READY_WAITING_USER_CONFIRMATION',
        enabled=False, readiness=False, execution_authorized=False, offline_ready=True, planned_calls=24,
        model_calls=0, network=0, service_starts=0,
        files={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file()},
        code={p:sha(ROOT/p) for p in code_paths},
        reference_not_worker_input=True, full_reference_path='offline_reference/gold12.jsonl',
        runtime_data_allowlist=['jobs_frozen_disabled24.jsonl', 'experiment_config_disabled.json', 'freeze_manifest.json'],
        future_authorization='Separate execution directory/receipt; do not mutate this frozen candidate',
        required_action='Await explicit user confirmation; no automatic inference or next-stage experiment'))
    print('Offline candidate sealed; protected historical paths unchanged:', len(previous)-1)


if __name__ == '__main__':
    main()
