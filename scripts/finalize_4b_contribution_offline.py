"""Validate and seal offline preparation; update only authorized project logs.

No inference, service, subprocess, network or new data construction. Synthetic
arithmetic checks below validate the user-requested instructional examples only.
"""
import copy
import hashlib
import json
import re
import sys
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/qwen3_4b_rule_contribution_v1'
sys.path.insert(0, str(ROOT))
from src.answer_protocol import score_one


def guard(event, args):
    if event.startswith('socket.') or event in ['subprocess.Popen', 'os.system', 'os.startfile']:
        raise PermissionError('Offline finalization forbids process launch and network')


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def read(n):
    return json.loads((OUT / n).read_text('utf-8-sig'))


def jl(n):
    return [json.loads(s) for s in (OUT / n).read_text('utf-8').splitlines() if s.strip()]


def save(n, x):
    p = OUT / n
    assert not p.exists(), str(p)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def validate():
    core = read('freeze_manifest.json')
    assert all(sha(OUT / p) == h for p, h in core['files'].items())
    assert all(sha(ROOT / p) == h for p, h in core['sources'].items())
    jobs = jl('jobs_frozen_disabled48.jsonl')
    prompt = (OUT / 'prompt_frozen.txt').read_text('utf-8').rstrip('\n')
    checks = dict(core_artifact_hashes_match=True)
    pairs = defaultdict(dict)
    assert len(jobs) == 48 and len({x['job_id'] for x in jobs}) == 48
    for x in jobs:
        pairs[x['sample_id']][x['method']] = x
        assert not x['enabled'] and not x['execution_authorized']
    for pair in pairs.values():
        a = copy.deepcopy(pair['D0']['payload']); b = copy.deepcopy(pair['C1']['payload'])
        assert b['messages'][0]['content'] == a['messages'][0]['content'] + '\n\n' + prompt
        b['messages'][0]['content'] = a['messages'][0]['content']
        assert a == b
        assert set(json.loads(a['messages'][1]['content'])) == {
            'natural_language_rules', 'game_state', 'question', 'participants', 'public_constraints', 'answer_format'}
    checks['pairs_only_frozen_system_append'] = len(pairs)
    assert [x['job_id'] for x in jobs[:24]] == read('phase1_t3_job_ids24.json')
    assert [x['job_id'] for x in jobs[24:]] == read('paused_t2_job_ids24.json')
    assert all(x['task'] == 'T3' for x in jobs[:24]) and all(x['task'] == 'T2' for x in jobs[24:])
    for task in ['T2', 'T3']:
        for game in {x['game_type'] for x in jobs}:
            rs = [x for x in jobs if x['task'] == task and x['game_type'] == game and x['position_in_pair'] == 1]
            assert Counter(x['method'] for x in rs) == {'D0': 1, 'C1': 1}
    checks['phase_membership_and_per_game_balance'] = True
    assert read('tokenizer_calibration316.json')['all_match']
    budget = jl('input_token_measurements48.jsonl')
    for pair in pairs.values():
        cs = {x['method']: next(r['input_tokens'] for r in budget if r['job_id'] == x['job_id']) for x in pair.values()}
        assert cs['C1'] - cs['D0'] == 144
    assert max(x['input_tokens'] for x in budget) == 1677
    assert all(x['input_tokens'] + 8192 + 256 <= 16384 for x in budget)
    checks['calibrated_316_and_budget_48'] = True
    gate = read('phase_gate.json')
    assert gate['current_authorized_calls'] == 0
    assert not gate['stage1']['authorized'] and not gate['stage2']['authorized'] and not gate['auto_advance']
    metric = read('evaluation_plan_frozen.json')
    assert metric['primary_correct_field'].endswith('end_to_end_correct')
    assert metric['execution_authorized'] is False and metric['analysis_authorized'] is False
    checks['T3_waiting_T2_paused_all_authorization_closed'] = True

    # Input/model identity test, not outcome-based evaluation.
    path06 = ROOT / 'results/lightweight_thinking_v1/raw/screening/qwen3_0.6b/step_by_step__v05-trust-v1-s0-combined.json'
    path4 = ROOT / 'results/lightweight_thinking_v1/raw/screening/qwen3_4b/step_by_step__v05-trust-v1-s0-combined.json'
    p06, p4 = [json.loads(p.read_text('utf-8'))['payload'] for p in [path06, path4]]
    assert p06['messages'][0]['content'] == p4['messages'][0]['content']
    save('historical_prompt_identity_checks.json', dict(
        old06_native_Thinking_stepwise_system_equals_old4b=True,
        sources={str(p.relative_to(ROOT)): sha(p) for p in [path06, path4]},
        old06_think=p06['think'], old4b_think=p4['think'],
        exact_system=p06['messages'][0]['content'], new_model_calls=0))
    history = {x['name']: x for x in jl('historical_actual_prompts.jsonl')}
    actual_m2 = json.loads((ROOT / history['M2_actual']['source']).read_text('utf-8'))['payload']['messages'][0]['content']
    assert history['M2_actual']['exact_instruction'] == actual_m2
    checks['history_prompt_sources_and_actual_M2_join'] = True

    # Three explanatory examples are hand-specified educational operations, not new evaluation samples.
    assert Fraction(10) - 2 == 8
    base = Fraction(12) - 2; transfer = min(Fraction(4), max(base, 0)) if base >= 10 else 0
    assert (base - transfer, Fraction(3) + transfer) == (6, 7) and base == 10
    original = Fraction(10) - 4
    final = Fraction(8) if original < 8 else original
    assert final == 8 and Fraction(10) - 1 == 9
    checks['three_instructional_examples_exact_arithmetic'] = True

    s2 = dict(task_type='single', participants=['A', 'B'])
    s3 = dict(task_type='combined', participants=['A', 'B'])
    assert score_one(s2, '{"answer":"2/3"}', '2/3')['end_to_end_correct']
    assert not score_one(s2, '{"answer":0.6666667}', '2/3')['semantic_correct']
    bare = score_one(s2, '"2/3"', '2/3')
    assert bare['semantic_correct'] and not bare['end_to_end_correct'] and not bare['protocol_valid']
    assert score_one(s3, '{"answer":{"A":6,"B":7}}', {'A': 6, 'B': 7})['end_to_end_correct']
    assert not score_one(s3, '{"answer":{"A":6}}', {'A': 6, 'B': 7})['end_to_end_correct']
    assert not score_one(s2, '{"answer":2,"ledger":[]}', 2)['protocol_valid']
    assert not score_one(s2, '{"answer":', 2)['end_to_end_correct']
    checks['original_scorer_exact_fractions_envelope_and_no_new_fields'] = True
    before = read('preservation_before.json')
    assert all(sha(ROOT / path) == value for path, value in before.items())
    checks['historical_files_unchanged'] = len(before)
    return checks


def logs():
    # Last turn's prefixes were encoded through a legacy PowerShell pipe. Preserve
    # the damaged full files, replace only that prefix, retain older history bytes.
    repaired = []
    oldroot = ROOT / 'results/qwen3_4b_bottleneck_review_v1/state_history_before'
    fixed_previous = {
        'AGENTS.md': '''# qwen3_4b_bottleneck_review_v1 OFFLINE COMPLETE / DESIGN ONLY / STOP

2026-12-25离线瓶颈复核完成，入口results/qwen3_4b_bottleneck_review_v1/README.md。316条逻辑4B Thinking响应、302成功缓存身份；旧Direct T2=9/12、T3=10/12，新B0=9/12、O1=8/12。旧E2失败22/24全部到帽空终答，local46/52子调用到帽空终答，不能全归语义。推荐单次编号贡献表思路；当时仅设计、不冻结不执行。模型/网络/服务0，旧结果保全。此段为编码损坏摘要的语义修复，损坏原件保存于下一轮state_history_before。

---

''',
        'DECISIONS.md': '''# 2026-12-25 4B瓶颈复核与方法选型：离线完成

暂用4B为小规模主开发模型、1.7B为低成本对照。已分别分析旧Thinking筛选/解耦与新Oracle，保留规则语义、主体绑定、依赖传播及贡献漏记/重复的可观察证据。E2与局部IR预算混杂明确保留；方法推荐为编号贡献表，未验证有效或创新。当时只提出24题两组方案，未冻结或运行。入口results/qwen3_4b_bottleneck_review_v1/README.md。此段按保存报告修复前次摘要编码，损坏原件完整归档。

---

''',
        'EXPERIMENT_LOG.md': '''# 2026-12-25 4B能力瓶颈离线复核完成

新增模型/网络/服务/训练/数据重建0。交付六项报告、31条自然语言或Oracle错误证据、41份既有正确对照及IR48条转换/24条目标检查，316逻辑响应对应302缓存身份。旧E1/E4各1份错误补读完整文本，其他证据优先复用；非独立人工，根因Unknown。原结果保持，未启动新实验。入口results/qwen3_4b_bottleneck_review_v1/README.md。本摘要由保存报告恢复中文，前次损坏原件保留。

---

'''}
    new_common = '''# qwen3_4b_rule_contribution_v1 OFFLINE READY48 / T3 FIRST24 DISABLED / T2 PAUSED

最新指令docs/USER_4B_RULE_CONTRIBUTION_OFFLINE_DIRECTIVE_20261225.md；入口results/qwen3_4b_rule_contribution_v1/readiness_report.md，完整冻结study_freeze_manifest.json。整体复用12T2+12T3，D0/C1共48份禁用payload；第一阶段仅计划T3的24次，T2的24次暂停，全部执行/分析授权false。211字符短提示，实际输入每题+144 Token，最大1677，316历史计数校准全过；6模型资产与固定0.40.22二进制核验，权重不加载、tensor数值读取0。历史Stepwise/M2/IR高度重合，定位既有规则检查/贡献账本在4B Thinking的简化复验；独立0.6B显式账本实际条件未定位，近邻原文与来源缺口保留。原最终协议/score_one不变，统一end_to_end_correct主指标；T3净增>=2且零退化、协议/预算与均时<=1.5倍仅初步工程门，T2未执行不得称完整48验收。普通加减/跨主体依赖/整体替换教学例不进入payload。新增模型/网络/服务0，原实验及7927保护文件hash一致；不恢复历史队列，完成后等用户确认。

---

'''
    newlogs = {
        'AGENTS.md': new_common,
        'docs/DECISIONS.md': '''# 2026-12-25 编号规则收益贡献表：离线48次冻结完成

定位为既有Stepwise/M2/IR及贡献账本思路的4B Thinking简化复验，无已证明机制新增、有效或创新。当前0.6B原始记录未定位独立显式账本条件，已列真实短Stepwise/顺序程序与统一Stepwise原文并保留缺口。211字符固定段，保持原answer协议，不强制额外输出；三个教学例只在文档。

全12旧T2+全12原Oracle T3，不按历史正确率筛选。48份payload已冻结；首阶段仅计划T3的24次，T2的24次暂停，执行/分析授权0，不能自动衔接。每题+144输入Token，最大1677，316历史计数全校准；24对仅固定system追加段不同。评分和机制/截断/成本口径预先冻结，主字段统一end_to_end_correct；T3门只作初步工程信号，T2未检验不得宣告完整方案通过。模型/网络/服务0，旧队列不恢复。

入口：[就绪报告](../results/qwen3_4b_rule_contribution_v1/readiness_report.md)，[完整研究冻结](../results/qwen3_4b_rule_contribution_v1/study_freeze_manifest.json)。前次日志摘要编码损坏已按保存报告修复，原文件保留在本轮state_history_before。

---

''',
        'docs/EXPERIMENT_LOG.md': '''# 2026-12-25 4B编号贡献表离线准备完成，未推理

新增模型调用0、网络0、服务0。48份禁用payload和24题顺序、历史实际提示对照、211字符最终提示、三类教学例、统一配置、分阶段门、评价标准和就绪报告均已保存。实际每题+144 Token，最大1677，316条历史分词校准一致，48预算全过，6模型资产及固定二进制hash核验；不加载tensor、不开发执行器。

首阶段仅计划12道T3的24次，12道T2的24次保持暂停；全部执行授权仍关闭。原实验和7927条源/结果文件保持，未恢复队列。历史M2实际消息换行与配置精确对齐；提示来源提取修正保留回执，48payload未变。前次3份摘要中文编码损坏已恢复，原损坏文件完整归档。

入口：[就绪报告](../results/qwen3_4b_rule_contribution_v1/readiness_report.md)、[提示和示例](../results/qwen3_4b_rule_contribution_v1/prompt_and_handling_examples.md)、[评价标准](../results/qwen3_4b_rule_contribution_v1/evaluation_standards.md)。本轮完成后停止，等待用户确认。

---

''',
        'docs/PROJECT_STATE.md': new_common}
    for path, prefix in newlogs.items():
        p = ROOT / path
        current = p.read_bytes()
        archived = (OUT / 'state_history_before' / p.name).read_bytes()
        assert current == archived
        if p.name in fixed_previous:
            old = (oldroot / p.name).read_bytes()
            assert current.endswith(old)
            damaged = current[:-len(old)]
            assert damaged.count(b'?') > 100
            body = fixed_previous[p.name].encode('utf-8') + old
            repaired.append(dict(path=path, before_sha256=sha(p), damaged_prefix_question_marks=damaged.count(b'?'),
                                  archived_original='state_history_before/' + p.name,
                                  older_history_sha256=hashlib.sha256(old).hexdigest(), older_history_unchanged=True))
        else:
            body = current
        p.write_bytes(prefix.encode('utf-8') + body)
        assert p.read_text('utf-8').splitlines()[0] == prefix.splitlines()[0]
        if p.name in fixed_previous:
            assert p.read_bytes().endswith((oldroot / p.name).read_bytes())
        else:
            assert p.read_bytes().endswith(archived)
    save('state_update_and_encoding_repair_receipt.json', dict(
        intended_state_files=list(newlogs), previous_turn_encoding_repairs=repaired,
        experiment_results_modified=False, current_prefixes_utf8=True,
        current_state_sha256={n: sha(ROOT / n) for n in newlogs}))


def main():
    assert not (OUT / 'study_freeze_manifest.json').exists(), 'Already delivered; do not alter frozen preparation.'
    sys.addaudithook(guard)
    checks = validate()
    logs()
    checks['project_log_updates_utf8_and_history_preserved'] = True
    # Resolve forward links to two files written immediately below.
    forward = {'study_freeze_manifest.json', 'validation_receipt.json'}
    link_count = 0
    for p in OUT.glob('*.md'):
        for target in re.findall(r'\]\(([^)]+)\)', p.read_text('utf-8')):
            if target.startswith(('http', 'mailto:', '#')):
                continue
            link_count += 1
            file = p.parent / target.split('#')[0]
            assert file.exists() or target in forward, (p.name, target)
    checks['local_report_links_valid'] = link_count
    save('validation_receipt.json', dict(status='PASS', checks=checks, model_calls=0, network=0, services=0,
        historical_results_changed=False, enabled=False, readiness=False, execution_authorized=False,
        study_state='OFFLINE_READY_T3_FIRST24_DISABLED_T2_PAUSED', user_confirmation_required=True))
    files = {p.relative_to(OUT).as_posix(): sha(p) for p in OUT.rglob('*') if p.is_file()}
    # This is the final immutable study manifest: plan+payload+metrics+phase gates+provenance.
    save('study_freeze_manifest.json', dict(version='4b-contribution-revalidation-v1',
        frozen_at=datetime.now(timezone.utc).isoformat(), offline_ready=True, enabled=False, readiness=False,
        execution_authorized=False, analysis_authorized=False, frozen_total_calls=48,
        first_stage_planned_calls=24, paused_T2_calls=24, authorized_calls=0,
        files=files, sources={
            'scripts/prepare_4b_rule_contribution_offline.py': sha(ROOT / 'scripts/prepare_4b_rule_contribution_offline.py'),
            'scripts/finalize_4b_contribution_offline.py': sha(Path(__file__)),
            'src/answer_protocol.py': sha(ROOT / 'src/answer_protocol.py'),
            'src/staged_4b_offline.py': sha(ROOT / 'src/staged_4b_offline.py'),
            'scripts/tokenize_structure_offline.py': sha(ROOT / 'scripts/tokenize_structure_offline.py')},
        experiment_model_calls=0, network=0, services=0, executor_created=False,
        note='Full48 design frozen; no inference authorized. T3 pass cannot activate T2 or rewrite this plan.'))
    final = read('study_freeze_manifest.json')
    assert all(sha(OUT / p) == h for p, h in final['files'].items())
    print(json.dumps(read('validation_receipt.json'), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
