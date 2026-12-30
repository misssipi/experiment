"""Freeze a disabled 48-request revalidation, without inference or an executor.

Selection reads only two existing public panels. Original prompt strings, raw
usage and vocabulary metadata are read after selection. Gold is only byte-hashed
for preservation; never parsed. No network, subprocess or model client imports.
"""
import ast
import copy
import csv
import hashlib
import json
import random
import re
import statistics
import struct
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/qwen3_4b_rule_contribution_v1'
MODEL_DIGEST = '359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7'
WEIGHT_DIGEST = '3e4cb14174460404e7a233e531675303b2fbf7749c02f91864fe311ab6344e4f'
SAMPLING = dict(temperature=0.6, seed=20261216, num_ctx=16384, num_predict=8192,
                num_gpu=0, num_thread=8, top_p=0.95, top_k=20, min_p=0)
ORDER_SEED = 2026122501
PROMPT = ('计算中用简表核对“编号、条件、主体、有符号贡献、作用范围”。单项题仅处理目标规则及必要依赖，综合题覆盖全部编号。'
          '列明初始资源计入；中间量只供引用，不入账。按条件选分支，生效金额为0不等于未触发。'
          '结算按题面依赖和次序，固定快照不回写。局部替代只停用指定项；整体替换只保留原文指定范围的替换结果，不再叠加被覆盖项。'
          '最终按主体汇总生效的直接贡献，每项只记一次，并核对终答。无需输出简表或复述规则，仍只给原answer JSON。')
PUBLIC_KEYS = {'natural_language_rules', 'game_state', 'question', 'participants', 'public_constraints', 'answer_format'}


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for chunk in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(chunk)
    return h.hexdigest()


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def read(n):
    p = ROOT / n
    lower = p.as_posix().lower()
    assert not any(s in lower for s in ['private_gold', 'offline_reference', 'evaluation_gold', 'scored_rows', 'screening_scores'])
    return json.loads(p.read_text(encoding='utf-8-sig'))


def jl(n):
    p = ROOT / n
    lower = p.as_posix().lower()
    assert not any(s in lower for s in ['private_gold', 'offline_reference', 'evaluation_gold', 'scored_rows', 'screening_scores'])
    return [json.loads(s) for s in p.read_text(encoding='utf-8-sig').splitlines() if s.strip()]


def write(n, x):
    p = OUT / n
    assert not p.exists(), str(p)
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def lines(n, xs):
    p = OUT / n
    assert not p.exists(), str(p)
    p.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in xs), encoding='utf-8')


def md(n, text):
    p = OUT / n
    assert not p.exists(), str(p)
    p.write_text(text + '\n', encoding='utf-8')


def table(head, rows):
    cell = lambda x: str(x).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(['---'] * len(head)) + ' |'] +
                     ['| ' + ' | '.join(cell(x) for x in row) + ' |' for row in rows])


def guard(event, args):
    if event.startswith('socket.') or event in ['subprocess.Popen', 'os.system', 'os.startfile']:
        raise PermissionError('Offline preparation: network/service/process launch forbidden')


def snapshot():
    protected = {}
    for dirname in ['results', 'data', 'configs', 'src', 'scripts', 'tests']:
        for p in (ROOT / dirname).rglob('*'):
            if p.is_file() and OUT not in p.parents and p.suffix.lower() in ['.json', '.jsonl', '.csv', '.md', '.txt', '.py']:
                if p == Path(__file__).resolve():
                    continue
                protected[p.relative_to(ROOT).as_posix()] = sha(p)
    write('preservation_before.json', protected)
    state = OUT / 'state_history_before'
    state.mkdir()
    for n in ['AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md']:
        (state / Path(n).name).write_bytes((ROOT / n).read_bytes())


def select_public():
    # No raw responses or accuracy files are opened until this selection is written.
    p2 = 'results/lightweight_thinking_v1/screening_public.jsonl'
    p3 = 'results/staged_reasoning_oracle_v1/public_targets12.jsonl'
    s2 = read('results/lightweight_thinking_v1/selection.json')
    s3 = read('results/staged_reasoning_oracle_v1/selection_freeze.json')
    t2 = [x for x in jl(p2) if x['task_type'] == 'single']
    t3 = jl(p3)
    assert len(t2) == len(t3) == 12
    assert set(x['sample_id'] for x in t2) <= set(s2['screening_ids'])
    assert set(x['sample_id'] for x in t3) == set(s3['selected_ids'])
    assert all(x['task_type'] == 'combined' for x in t3)
    for rs in [t2, t3]:
        assert Counter(x['game_type'] for x in rs) == dict.fromkeys(
            ['auction', 'dictator', 'prisoners_dilemma', 'public_goods', 'trust', 'ultimatum'], 2)
        assert all(x['split'] == 'development' for x in rs)
    lines('public_t2_12.jsonl', t2)
    lines('public_t3_12.jsonl', t3)
    write('selection_freeze.json', dict(
        selected_at=datetime.now(timezone.utc).isoformat(), rule='all original 12 T2 + all original 12 publicly selected Oracle T3',
        t2_source=p2, t2_source_sha256=sha(ROOT / p2), t3_source=p3, t3_source_sha256=sha(ROOT / p3),
        t2_original_selection_sha256=sha(ROOT / 'results/lightweight_thinking_v1/selection.json'),
        t3_original_selection_sha256=sha(ROOT / 'results/staged_reasoning_oracle_v1/selection_freeze.json'),
        t2_ids=[x['sample_id'] for x in t2], t3_ids=[x['sample_id'] for x in t3],
        source_questions_states_rules_unchanged=True, selection_reads_accuracy_or_responses=False,
        known_prior_exposure=True, new_dataset_constructed=False,
        note='No blindness claim: methods were designed after previous analyses; selection uses whole fixed panels.'))
    return t2, t3


def historical_prompts():
    records = []
    examples = [
        ('06_stepwise_smoke', 'results/lightweight_phase2_20261215/dev_smoke/stepwise__v05-auction-v0-s1-binding.json'),
        ('4b_thinking_stepwise', 'results/lightweight_thinking_v1/raw/screening/qwen3_4b/step_by_step__v05-trust-v1-s0-combined.json'),
        ('4b_IR_global', 'results/lightweight_thinking_v1/raw/decoupling/qwen3_4b/global__v05-trust-v1-s1.json'),
        ('4b_IR_local', 'results/lightweight_thinking_v1/raw/decoupling/qwen3_4b/local__v05-trust-v1-s1__0.json'),
        ('4b_IR_E2', 'results/lightweight_thinking_v1/raw/decoupling/qwen3_4b/E2__v05-trust-v1-s1.json'),
        ('4b_IR_E4', 'results/lightweight_thinking_v1/raw/oracle/qwen3_4b/E4__v05-trust-v1-s1.json'),
    ]
    # Actual early0.6B IR prompt, retained in raw_response envelopes.
    p06 = next(p for p in (ROOT / 'results/local_smoke/ir').glob('*.json') if len(p.stem) == 64)
    x06 = json.loads(p06.read_text('utf-8'))
    records.append(dict(name='06_ordered_program', source=p06.relative_to(ROOT).as_posix(),
                        source_sha256=sha(p06), model=x06['model'], think=False, options=x06['options'],
                        exact_instruction=x06['prompt'].split('\n{')[0], final_protocol='program, not answer envelope'))
    for name, path in examples:
        if not (ROOT / path).exists() and name == '4b_IR_local':
            p = next((ROOT / 'results/lightweight_thinking_v1/raw/decoupling/qwen3_4b').glob('local__*__0.json'))
            path = p.relative_to(ROOT).as_posix()
        x = read(path); payload = x['payload']
        text = payload['messages'][0]['content'].split('\n{')[0]
        records.append(dict(name=name, source=path, source_sha256=sha(ROOT / path), model=payload['model'],
                            think=payload['think'], options=payload['options'], exact_instruction=text,
                            final_schema=payload.get('format')))
    m2path = 'results/enhancement_phase1_v1/enhancement_phase1_prompt_config.json'
    m2 = read(m2path)
    m2rawpath = 'results/enhancement_phase1_v1/raw/formal/ep1-main-auction-g020-binding__M2.json'
    m2raw = read(m2rawpath)
    actual_m2 = m2raw['payload']['messages'][0]['content']
    assert actual_m2 == m2['base_stepwise'] + '\n' + m2['M2']
    records.append(dict(name='M2_actual', source=m2rawpath, source_sha256=sha(ROOT / m2rawpath),
                        config_source=m2path, config_sha256=sha(ROOT / m2path), exact_instruction=actual_m2,
                        base=m2['base_stepwise'], addition=m2['M2'], model='Qwen3-1.7B', think=True,
                        note='Actual served system message; exact one-newline join cross-checked against frozen configuration.'))
    lines('historical_actual_prompts.jsonl', records)
    md('historical_prompt_texts.md', '# 历史实际提示原文\n\n逐字提取自原始请求或冻结提示配置。来源SHA256见同名JSONL；示例user题面没有作为新实验Few-shot插入。\n\n' + '\n\n'.join(
        f"## {r['name']}\n\n来源：{r['source']}\n\n```text\n{r['exact_instruction']}\n```" for r in records))
    # Search all saved0.6B raw envelopes, including duplicates; counts are search records, not calls.
    variants = defaultdict(list)
    for p in (ROOT / 'results').rglob('*.json'):
        if OUT in p.parents or p.stat().st_size > 1500000:
            continue
        if not any(part in p.parts for part in ['raw', 'local_smoke', 'dev_smoke', 'transport_failures']):
            continue
        try:
            text = p.read_text('utf-8-sig')
            if '0.6b' not in text.lower():
                continue
            x = json.loads(text)
        except (ValueError, UnicodeError):
            continue
        if not isinstance(x, dict):
            continue
        payload = x.get('payload', x.get('request', {}))
        if not isinstance(payload, dict):
            continue
        name = str(payload.get('model', x.get('model', '')))
        if '0.6b' not in name.lower():
            continue
        msgs = payload.get('messages', [])
        instruction = msgs[0].get('content', '') if msgs else x.get('prompt', '')
        instruction = instruction.split('\n{')[0]
        if instruction:
            variants[instruction].append(p.relative_to(ROOT).as_posix())
    write('historical_06_search_receipt.json', dict(
        scope='results raw/local_smoke/dev_smoke/transport_failures/**/*.json <=1.5MB; actual request envelopes with model containing0.6b; aggregate score/reference files excluded before reading',
        raw_record_variants=[dict(instruction=k, count=len(v), paths=v) for k, v in variants.items()],
        distinct_instruction_strings=len(variants),
        independent_named_explicit_ledger_prompt_found=False,
        finding='No independently named explicit ledger condition located; nearest actual0.6B prompts are short stepwise and ordered JSON program. This is not proof it never existed elsewhere.'))
    return records


def prepare_jobs(t2, t3):
    oldjobs = {x['sample_id']: x for x in jl('results/staged_reasoning_oracle_4b_v1/jobs_frozen_disabled24.jsonl') if x['method'] == 'B0'}
    jobs, pairs, source_audits = [], [], []
    rng = random.Random(ORDER_SEED)
    for task, rows in [('T3', t3), ('T2', t2)]:
        games = sorted({x['game_type'] for x in rows}); rng.shuffle(games)
        for game in games:
            rs = sorted([x for x in rows if x['game_type'] == game], key=lambda x: x['sample_id']); rng.shuffle(rs)
            first = rng.choice(['D0', 'C1'])
            for i, row in enumerate(rs):
                sid = row['sample_id']
                control_first = (first == 'D0') if i == 0 else (first != 'D0')
                if task == 'T3':
                    source = 'results/staged_reasoning_oracle_4b_v1/jobs_frozen_disabled24.jsonl'
                    payload = copy.deepcopy(oldjobs[sid]['payload'])
                else:
                    source = f'results/lightweight_thinking_v1/raw/screening/qwen3_4b/direct__{sid}.json'
                    payload = copy.deepcopy(read(source)['payload'])
                assert payload['model'] == 'qwen3:4b' and payload['think'] is True
                assert payload['options'] == SAMPLING
                assert [m['role'] for m in payload['messages']] == ['system', 'user']
                public = json.loads(payload['messages'][1]['content'])
                assert set(public) == PUBLIC_KEYS
                for k in PUBLIC_KEYS - {'answer_format'}:
                    assert public[k] == row[k]
                # Uniform residency setting for both groups/tasks. Original final schemas/messages stay byte-for-byte.
                original_keep_alive = payload.get('keep_alive', 'UNSET')
                payload['keep_alive'] = '30m'
                source_audits.append(dict(sample_id=sid, task=task, source=source, source_sha256=sha(ROOT / source),
                                           user_message_unchanged=True, final_schema_unchanged=True,
                                           old_keep_alive=original_keep_alive, new_common_keep_alive='30m'))
                pair_ids = []
                for method in (['D0', 'C1'] if control_first else ['C1', 'D0']):
                    p = copy.deepcopy(payload)
                    if method == 'C1':
                        p['messages'][0]['content'] += '\n\n' + PROMPT
                    jid = f'contrib4b-{task}-{sid}-{method}'
                    pair_ids.append(jid)
                    jobs.append(dict(job_id=jid, sample_id=sid, task=task, game_type=game, method=method,
                        sequence=len(jobs) + 1, position_in_pair=len(pair_ids), phase='stage1_T3' if task == 'T3' else 'paused_T2',
                        enabled=False, execution_authorized=False, model_digest=MODEL_DIGEST,
                        run_namespace='qwen3_4b_rule_contribution_v1_future_execution', payload=p, payload_sha256=digest(p)))
                pairs.append(dict(sample_id=sid, task=task, game_type=game, control_first=control_first, job_ids=pair_ids))
    assert len(jobs) == 48 and len({x['job_id'] for x in jobs}) == 48
    lines('jobs_frozen_disabled48.jsonl', jobs)
    write('execution_order_balance.json', dict(order_seed=ORDER_SEED, pairs=pairs,
        D0_first_by_task={t: sum(x['control_first'] for x in pairs if x['task'] == t) for t in ['T2', 'T3']},
        per_game_each_task_one_pair_each_order=True))
    write('payload_source_alignment.json', source_audits)
    write('phase1_t3_job_ids24.json', [x['job_id'] for x in jobs if x['task'] == 'T3'])
    write('paused_t2_job_ids24.json', [x['job_id'] for x in jobs if x['task'] == 'T2'])
    write('phase_gate.json', dict(enabled=False, readiness=False, execution_authorized=False, analysis_authorized=False,
        offline_ready=True, frozen_calls=48, new_model_calls=0, current_authorized_calls=0,
        stage1=dict(task='T3', planned_calls=24, authorized=False, state='WAIT_USER_CONFIRMATION', stop_after=True),
        stage2=dict(task='T2', planned_calls=24, authorized=False, state='PAUSED_SEPARATE_CONFIRMATION_REQUIRED'),
        auto_start=False, auto_advance=False, executor_created=False, replay_historical_responses=False,
        stop_on_transport_failure=True, retry=False, generation_warmup=False))
    md('prompt_frozen.txt', PROMPT)
    write('experiment_config_disabled.json', dict(version='4b-contribution-revalidation-v1', model='qwen3:4b',
        model_digest=MODEL_DIGEST, revision='Qwen3-4B-Thinking-2507', quantization='Q4_K_M', framework='Ollama0.40.22',
        options=SAMPLING, keep_alive='30m', think=True, stream=False, methods=['D0', 'C1'],
        prompt_sha256=hashlib.sha256(PROMPT.encode()).hexdigest(), prompting_difference='append one fixed system paragraph only',
        final_protocol='original per-question format/schema and answer envelope unchanged',
        scorer='src.answer_protocol.score_one', scoring_source_sha256=sha(ROOT / 'src/answer_protocol.py'),
        enabled=False, readiness=False, execution_authorized=False, offline_ready=True))
    md('panel_and_order.md', '# 冻结题目与顺序\n\n全12旧T2和全12原Oracle面板T3，六博弈各2题/任务。选题复用公开选择，不筛历史错题。前24序号为T3，后24为暂停T2；编号仅为计划，不表示已授权。\n\n' + table(
        ['序号对', '任务', '题目', '博弈', '先后'],
        [(f'{2*i+1}/{2*i+2}', x['task'], x['sample_id'], x['game_type'], 'D0→C1' if x['control_first'] else 'C1→D0') for i, x in enumerate(pairs)]))
    md('full_prompt_review_packet.md', '# 24题逐对完整消息审阅包\n\n两组完整system与共同user均逐字展示，保留每题原format。D0/C1仅system末尾固定段落不同；不含Gold、示例、Oracle状态或外部语义标签。\n\n' + '\n\n'.join(
        f"## {x['sample_id']}（{x['task']}）\n\n" + '\n\n'.join(
            f"### {m} system\n\n```text\n{next(j for j in jobs if j['sample_id']==x['sample_id'] and j['method']==m)['payload']['messages'][0]['content']}\n```"
            for m in ['D0', 'C1']) +
        '\n\n### 共同user与原format\n\n```json\n' + json.dumps(dict(
            user=json.loads(next(j for j in jobs if j['sample_id'] == x['sample_id'])['payload']['messages'][1]['content']),
            format=next(j for j in jobs if j['sample_id'] == x['sample_id'])['payload']['format']), ensure_ascii=False, indent=2) + '\n```'
        for x in pairs))
    return jobs


def vocabulary_only():
    # Reuse audited offline code definitions without importing their preparation runners.
    ns = dict(Path=Path, re=re, struct=struct, unicodedata=unicodedata)
    definitions = [('scripts/tokenize_structure_offline.py', ['VocabularyTokenizer']),
                   ('src/staged_4b_offline.py', ['gguf_metadata', 'Native4BTokenizer', 'render_native4b'])]
    for path, names in definitions:
        tree = ast.parse((ROOT / path).read_text('utf-8'))
        selected = [n for n in tree.body if isinstance(n, (ast.ClassDef, ast.FunctionDef)) and n.name in names]
        assert len(selected) == len(names)
        exec(compile(ast.Module(body=selected, type_ignores=[]), path, 'exec'), ns)
    weight = ROOT / '.local-models/oracle4b_24/blobs' / ('sha256-' + WEIGHT_DIGEST)
    metadata, receipt = ns['gguf_metadata'](weight)
    assert metadata['general.version'] == '2507' and metadata['general.file_type'] == 15
    tok = ns['Native4BTokenizer'](weight, metadata=metadata)
    return tok, ns['render_native4b'], receipt, definitions


def model_identity():
    info = read('results/lightweight_thinking_v1/models/qwen3_4b.json')
    assert info['tag']['digest'] == MODEL_DIGEST
    assets = []
    for x in info['files']:
        path = ROOT / '.local-models/oracle4b_24/blobs' / x['digest'].replace(':', '-')
        assert path.stat().st_size == x['bytes']
        value = sha(path)
        assert value == x['digest'].split(':')[1]
        assets.append(dict(path=path.relative_to(ROOT).as_posix(), sha256=value, bytes=x['bytes'], media_type=x['mediaType']))
    exe = ROOT / '.local-runtimes/ollama-0.40.22/ollama.exe'
    previous = read('results/staged_reasoning_oracle_4b_v1/model_identity_receipt.json')
    assert sha(exe) == previous['runtime_executable_sha256']
    write('offline_model_identity.json', dict(model_digest=MODEL_DIGEST, assets=assets,
        runtime_executable_sha256=sha(exe), pinned_runtime='0.40.22',
        template_sha256=sha(ROOT / '.local-models/oracle4b_24/blobs/sha256-2d54db2b9bb29ce7db54fea63a891f5859603813c555b1f88b5e0994652897f9'),
        service_started=False, live_metadata_probe=False, live_probe_required_after_future_authorization=True,
        tensor_values_deserialized=0, weights_loaded=False,
        weight_hash_note='Whole asset streamed as bytes for SHA256; this is not tensor loading or inference.'))


def tokens_and_cost(jobs):
    tok, render, receipt, definitions = vocabulary_only()
    checks = []
    inventory = jl('results/qwen3_4b_bottleneck_review_v1/response_inventory.jsonl')
    for item in inventory:
        raw = read(item['path']); payload = raw['payload']
        actual = len(tok.encode(render(payload))); expected = raw['response']['prompt_eval_count']
        checks.append(dict(path=item['path'], actual=actual, expected=expected, match=actual == expected))
    assert len(checks) == 316 and all(x['match'] for x in checks)
    write('tokenizer_calibration316.json', dict(all_match=True, calibration_records=316,
        independent_samples=False, metadata_receipt=receipt, tensor_values_deserialized=0,
        code_sources={path: sha(ROOT / path) for path, _ in definitions}, checks=checks,
        note='316 logical historical records, including14 duplicated cache records; calibration is serialization checking, not model testing.'))
    counts = []
    for x in jobs:
        n = len(tok.encode(render(x['payload'])))
        assert n + 8192 + 256 <= 16384
        counts.append(dict(job_id=x['job_id'], sample_id=x['sample_id'], task=x['task'], method=x['method'],
                           input_tokens=n, output_cap=8192, reserve=256, context=16384, within_context=True))
    lines('input_token_measurements48.jsonl', counts)
    st = []
    for task in ['T2', 'T3']:
        for method in ['D0', 'C1']:
            ns = [x['input_tokens'] for x in counts if x['task'] == task and x['method'] == method]
            st.append(dict(task=task, method=method, n=len(ns), min=min(ns), max=max(ns), total=sum(ns), mean=statistics.mean(ns)))
    md('input_budget_report.md', '# 离线输入预算\n\n316条历史原始prompt计数全部校准一致（含14条缓存重复，不是316次独立验证），仅GGUF词表元数据分词。全部48份输入+8192联合输出+256余量≤16384。未加载tensor或启动服务。\n\n' + table(
        ['任务', '方法', 'n', '最小输入', '最大输入', '输入合计', '均值'],
        [(x['task'], x['method'], x['n'], x['min'], x['max'], x['total'], round(x['mean'], 2)) for x in st]))
    write('input_budget_summary.json', dict(strata=st, max_input=max(x['input_tokens'] for x in counts),
        all_within_context=True, appended_prompt_characters=len(PROMPT),
        appended_prompt_tokens_standalone=len(tok.encode(PROMPT)), note='Standalone paragraph token count need not equal the contextual input delta.'))
    hist = defaultdict(list)
    for x in jobs:
        if x['method'] != 'D0':
            continue
        if x['task'] == 'T2':
            raw = read(f"results/lightweight_thinking_v1/raw/screening/qwen3_4b/direct__{x['sample_id']}.json")
        else:
            path = ROOT / 'results/staged_reasoning_oracle_4b_v1/execution24/raw' / ('stage4b-' + x['sample_id'] + '-B0.json')
            raw = read(path)
        hist[x['task']].append(raw['wall_seconds'])
    scenarios = []
    for task in ['T3', 'T2']:
        base = sum(hist[task])
        for ratio in [1, 1.5, 2]:
            scenarios.append(dict(task=task, historical_D0_mean_seconds=statistics.mean(hist[task]),
                                  candidate_time_multiplier=ratio, paired_calls=24, proxy_hours=base * (1 + ratio) / 3600))
    write('cpu_cost_scenarios.json', dict(scenarios=scenarios, actual_new_usage='NA_NOT_RUN',
        independent_thinking_tokens=None, api_cost_cny_scenario=0, electricity='Unknown',
        note='Historical per-panel wall-time scenarios, not guarantees. No token-to-time proportionality assumption.'))


def verify_and_seal(jobs):
    by = defaultdict(dict)
    for x in jobs:
        by[x['sample_id']][x['method']] = x
        assert x['enabled'] is False and x['execution_authorized'] is False
        assert x['payload_sha256'] == digest(x['payload'])
    for pair in by.values():
        a, b = copy.deepcopy(pair['D0']['payload']), copy.deepcopy(pair['C1']['payload'])
        b['messages'][0]['content'] = b['messages'][0]['content'].removesuffix('\n\n' + PROMPT)
        assert a == b
    assert len(by) == 24
    assert [x['task'] for x in jobs[:24]] == ['T3'] * 24
    assert [x['task'] for x in jobs[24:]] == ['T2'] * 24
    for task in ['T2', 'T3']:
        js = [x for x in jobs if x['task'] == task]
        assert Counter(x['method'] for x in js) == {'D0': 12, 'C1': 12}
        assert sum(x['method'] == 'D0' and x['position_in_pair'] == 1 for x in js) == 6
    before = read('results/qwen3_4b_rule_contribution_v1/preservation_before.json')
    changed = [n for n, value in before.items() if not (ROOT / n).is_file() or sha(ROOT / n) != value]
    assert not changed, changed
    write('preservation_after.json', dict(protected_paths=len(before), changed_paths=changed, all_unchanged=True))
    write('preparation_validation.json', dict(status='PASS', frozen_jobs=48, t3_first_stage_jobs=24, t2_paused_jobs=24,
        pairs_with_only_fixed_system_append_difference=24, identical_sampling_and_schema=True,
        outcome_based_selection=False, gold_parsed=False, dataset_rebuilt=False,
        historical_result_changes=0, old_files_unchanged=len(before),
        network_requests=0, service_starts=0, model_calls=0, generation_warmup=0,
        offline_ready=True, enabled=False, readiness=False, execution_authorized=False,
        historical_06_named_ledger='not located; see provenance limitation in comparison report'))
    # Only computational preparation artifacts are sealed here; narrative reports receive a separate final delivery seal.
    files = {p.relative_to(OUT).as_posix(): sha(p) for p in OUT.rglob('*')
             if p.is_file() and 'state_history_before' not in p.parts and p.name != 'preservation_before.json'}
    write('freeze_manifest.json', dict(version='4b-contribution-revalidation-v1', frozen_at=datetime.now(timezone.utc).isoformat(),
        state='OFFLINE_READY_DISABLED', offline_ready=True, enabled=False, readiness=False, execution_authorized=False,
        first_stage_planned_calls=24, t2_calls_paused=24, frozen_total_calls=48,
        files=files, sources={'scripts/prepare_4b_rule_contribution_offline.py': sha(Path(__file__))},
        model_calls=0, executor_created=False))


def main():
    assert not (OUT / 'freeze_manifest.json').exists(), 'Already frozen; do not regenerate or overwrite.'
    OUT.mkdir(exist_ok=True)
    sys.addaudithook(guard)
    snapshot()
    t2, t3 = select_public()
    historical_prompts()
    jobs = prepare_jobs(t2, t3)
    model_identity()
    tokens_and_cost(jobs)
    verify_and_seal(jobs)
    print(json.dumps(read('results/qwen3_4b_rule_contribution_v1/preparation_validation.json'), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
