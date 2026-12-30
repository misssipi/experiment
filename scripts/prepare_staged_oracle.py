"""Offline, separately invoked selection, cut generation and payload freezing.

No inference implementation. Every preparation process denies networking,
subprocess creation, historical responses/scores and final references.
"""
import ast
import copy
import hashlib
import json
import random
import sys
from collections import Counter
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / 'results/staged_reasoning_oracle_v1'
SOURCE = ROOT / 'results/structure_retrieval_v1/development_public.jsonl'
GAMES = ('public_goods', 'trust', 'ultimatum', 'prisoners_dilemma', 'dictator', 'auction')
SEED = 20261216
READS = set()


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def digest(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def read(p):
    return json.loads(p.read_text(encoding='utf8'))


def jl(p):
    return [json.loads(x) for x in p.read_text(encoding='utf8').splitlines() if x.strip()]


def dump(name, x):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists(), f'Already exists: {p}'
    p.write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf8')


def lines(name, rows):
    p = OUT / name
    p.parent.mkdir(parents=True, exist_ok=True)
    assert not p.exists(), f'Already exists: {p}'
    p.write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in rows), encoding='utf8')


def guard():
    def hook(event, args):
        if event.startswith('socket.') or event in ('subprocess.Popen', 'os.system'):
            raise PermissionError('Offline preparation: networking and subprocesses disabled')
        if event != 'open' or not isinstance(args[0], (str, bytes)):
            return
        p = str(args[0]).replace('\\', '/').lower()
        if any(x in p for x in ('/offline_reference/', '/private_gold/', '/raw/', 'evaluation_gold',
                                 'case_review', 'semantic_notes', 'scored', 'experiment_report', 'analysis_final/')):
            raise PermissionError('Preparation cannot read final references, historical responses or scores: ' + p)
        READS.add(p)
    sys.addaudithook(hook)


def variant(s):
    return int(s['rule_template_id'].rsplit('v', 1)[1])


def base_formula(s):
    """Hand-written stage-only formula; never computes downstream settlements."""
    from scripts.build_formal_candidate import base_variant
    g, st, v = s['game_type'], s['game_state'], base_variant(variant(s))
    if g == 'public_goods':
        total = st['cA'] + st['cB']
        pool = F(st['m_num'], st['m_den']) * total
        out = {p: F(st['e'+p] - st['c'+p]) + (pool * st['c'+p] / total if total else F(0))
               if v == 2 else F(st['e'+p] - st['c'+p]) + pool / 2 for p in s['participants']}
        if v == 1:
            for p in out:
                if total >= st['threshold'] and st['c'+p] > 0:
                    out[p] += st['bonus']
    elif g == 'trust':
        out = dict(A=F(st['eA']-st['sent']+st['returned']), B=F(st['eB']+st['m']*st['sent']-st['returned']))
        if v == 1 and st['returned'] >= st['threshold'] and st['sent'] > 0:
            out['B'] += st['bonus']
        if v == 2 and st['sent'] > 0:
            out['A'] -= st['fee']
    elif g == 'ultimatum':
        out = {p: F(st['pot']-st['offer'] if p == 'A' else max(st['offer'], st['minimum']) if v == 2 else st['offer'])
               if st['accept'] else F(st.get('outside'+p, 0)) for p in s['participants']}
        if v == 1 and st['accept']:
            out['B'] -= st['fee']
    elif g == 'prisoners_dilemma':
        out = {}
        for p, q in (('A', 'B'), ('B', 'A')):
            own, other = st['a'+p], st['a'+q]
            key = ('R' if other == 'C' else 'S') if own == 'C' else ('T' if other == 'C' else 'P')
            out[p] = F(st[key])
            if v == 1 and own == other == 'C':
                out[p] += st['bonus']
            if v == 2 and own == 'D':
                out[p] -= st['fine']
    elif g == 'dictator':
        out = dict(A=F(st['endowment']-st['gift']), B=F(st['gift']))
        if v == 1 and st['gift'] >= st['threshold']:
            out['B'] += st['bonus']
        if v == 2:
            out['B'] += (st['m']-1)*st['gift']
    else:
        winner = min(s['participants'], key=lambda p: (-st['bid'+p], p))
        price = sorted(st['bid'+p] for p in s['participants'])[-2] if v == 0 else st['bid'+winner]
        out = {p: F(st['value'+p]-price) if p == winner else F(-st['bid'+p] if v == 2 else 0)
               for p in s['participants']}
    return out


def eligibility(s):
    """Public stage boundaries + public input applicability; no final calculation.

    Excluding a no-op settlement prevents supplying the entire answer. This is
    an explicit eligibility rule, never a prediction of model improvement.
    """
    v, st = variant(s), s['game_state']
    if v < 3:
        return False, '无明确的独立结算阶段'
    b = base_formula(s)
    if v == 4:
        ok = any(x < st['settle_threshold'] for x in b.values()) and any(x > 0 for x in b.values()) and len(set(b.values())) > 1
    elif v == 5:
        # Require mixed replacement/retention, keeping actual remaining arithmetic.
        ok = any(x < st['settle_minimum'] for x in b.values()) and any(x >= st['settle_minimum'] for x in b.values())
    elif v in (6, 7):
        ok = st['settle_grant'] > 0 and st['tax_num'] > 0
    elif v == 8:
        ok = any(x > 0 for x in b.values()) and st['match_num'] > 0
    elif v == 9:
        ok = b['A'] < st['settle_threshold'] and st['settle_fee'] > 0
    else:
        ok = b['A'] >= st['settle_threshold'] and st['transfer_cap'] > 0 and b['A'] > 0
    return ok, '公开输入下仍有实质后续计算' if ok else '排除无实质调整或全部常数替换；避免快照即答案/残余任务退化'


def select():
    rows = [s for s in jl(SOURCE) if s['task_type'] == 'combined']
    audit = [dict(sample_id=s['sample_id'], game_type=s['game_type'], variant=variant(s),
                  eligible=eligibility(s)[0], reason=eligibility(s)[1]) for s in rows]
    pool = {s['sample_id']: s for s in rows if eligibility(s)[0]}
    chosen, counts = [], Counter()
    # Breadth-first public structural coverage, soft game breadth. No quota can
    # admit an ineligible item. Fewest-used policy first; then variant and ID.
    for _ in range(2):
        for game in GAMES:
            candidates = [s for s in pool.values() if s['game_type'] == game and s not in chosen]
            if candidates:
                s = min(candidates, key=lambda s: (counts[variant(s)], variant(s), s['sample_id']))
                chosen.append(s)
                counts[variant(s)] += 1
    assert len(chosen) == 12
    lines('selection_audit48.jsonl', audit)
    lines('public_targets12.jsonl', chosen)
    dump('selection_freeze.json', dict(source=str(SOURCE.relative_to(ROOT)), source_sha256=sha(SOURCE),
        selected_ids=[s['sample_id'] for s in chosen], selected_sha256=sha(OUT/'public_targets12.jsonl'),
        criterion='Public stage applicability/no-answer eligibility; two breadth rounds, least-used settlement variant then variant/id. Never model correctness.',
        eligible=sum(x['eligible'] for x in audit), candidates=48, final_gold_access=False,
        historical_response_access=False, model_calls=0, reads=sorted(READS)))
    print('Selection frozen:', [(s['game_type'], variant(s)) for s in chosen])


def generate_oracle():
    from scripts.build_formal_candidate import template, base_variant, base_state
    from scripts.phase1_v04_templates import calculate, reference, ledger
    rows = jl(OUT/'public_targets12.jsonl')
    assert sha(OUT/'public_targets12.jsonl') == read(OUT/'selection_freeze.json')['selected_sha256']
    oracles, proofs = [], []
    for s in rows:
        t = template(s['game_type'], variant(s))
        assert sorted(r['text'] for r in t['rules']) == sorted(r['text'] for r in s['natural_language_rules'])
        base_t = template(s['game_type'], base_variant(variant(s)))
        env = {k: F(v) if type(v) is int else v for k, v in s['game_state'].items()}
        totals = {p: F(0) for p in s['participants']}
        proof = []
        # The base-only template has no settlement rules or snapshot override.
        for r in base_t['rules']:
            enabled = bool(calculate(r['condition'], env))
            value = calculate(r['formula'], env) if enabled else F(0)
            env[r['role']] = value
            if r['target'] is not None:
                totals[r['target']] += value
            proof.append(dict(role=r['role'], active=enabled, amount=str(value), target=r['target']))
        formula = base_formula(s)
        existing = reference(s['game_type'], base_variant(variant(s)), base_state(s['game_state']))['payoffs']
        events, _ = ledger(s['game_type'], base_variant(variant(s)), base_state(s['game_state']))
        assert totals == formula == existing == events
        cut = {'base_'+p: str(x) for p, x in totals.items()}
        oracles.append(dict(sample_id=s['sample_id'], cut='after_complete_original_base_stage_before_all_settlement', values=cut))
        source_ids = {r['role']: next(x['rule_id'] for x in s['natural_language_rules'] if x['text'] == r['text']) for r in t['rules']}
        proofs.append(dict(sample_id=s['sample_id'], values=cut, four_stage_only_implementations_agree=True,
            base_only_proof=proof, snapshot_rule_ids={p: source_ids['base_'+p] for p in s['participants']},
            remaining_rule_ids=[source_ids[r['role']] for r in t['rules'] if not r['text'].startswith('基础阶段：') and r['kind'] != 'snapshot'],
            forbidden_downstream_values_emitted=False, final_gold_access=False,
            semantic_review='LLM_ASSISTED_SOURCE_AND_CUT_REVIEW_NOT_INDEPENDENT_HUMAN'))
    lines('oracle_states12.jsonl', oracles)
    lines('oracle_verification12.jsonl', proofs)
    dump('oracle_freeze.json', dict(selection_sha256=sha(OUT/'selection_freeze.json'),
        states_sha256=sha(OUT/'oracle_states12.jsonl'), verification_sha256=sha(OUT/'oracle_verification12.jsonl'),
        final_gold_access=False, downstream_rules_executed=False, networking=0, model_calls=0,
        reads=sorted(READS)))
    print('12 stage-only Oracle records verified and frozen')


ORACLE_HEADER = ('以下是经核验的已知中间状态，替代题面所定义的基础阶段计算结果。'
    '这些base值已经包含所有基础阶段生效收益项，是结算前固定快照，尚未应用任何结算扩展或整体保底。'
    '请从这些已知快照继续处理原题后续规则，自行判断其触发条件、依赖、覆盖与结算顺序，计算最终净收益。'
    '不要将快照与其包含的基础收益项重复累加；快照不会随结算更新。保持原题最终回复格式。')


def prepare():
    from src.envelope_prompt import messages, schema
    from scripts.tokenize_structure_offline import VocabularyTokenizer, rendered
    from src.fewshot_retrieval import present
    rows = jl(OUT/'public_targets12.jsonl')
    states = {x['sample_id']: x for x in jl(OUT/'oracle_states12.jsonl')}
    assert sha(OUT/'oracle_states12.jsonl') == read(OUT/'oracle_freeze.json')['states_sha256']
    parent = read(ROOT/'results/atomic_rule_knowledge_v1/experiment_config.json')
    config = dict(enabled=False, readiness=False, offline_ready=True, execution_authorized=False,
        approval='PENDING_USER_CONFIRMATION_OFFLINE_ONLY', groups=['B0', 'O1'], calls=24, repeat=1,
        model='qwen3:1.7b', model_digest=parent['model_digest'], options=parent['options'],
        thinking=True, sampling_seed=SEED, common_context=16384, fresh_responses_required=True,
        fewshot_examples=0, atomic_knowledge_units=0, retries=0, replays=0, generation_warmup=False,
        interim_gold_scoring=False, other_queues_enabled=False, automatic_next_stage=False)
    assert config['options']['seed'] == SEED
    order = rows[:]
    random.Random(SEED).shuffle(order)
    first = ['B0', 'O1'] * 6
    random.Random(SEED+1).shuffle(first)
    jobs, blocks, reviews = [], [], []
    for s, lead in zip(order, first):
        methods = [lead, 'O1' if lead == 'B0' else 'B0']
        blocks.append(dict(sample_id=s['sample_id'], game_type=s['game_type'], order=methods))
        for method in methods:
            ms = messages(s, 'direct')
            if method == 'O1':
                ms[-1]['content'] += '\n\n' + ORACLE_HEADER + '\n' + json.dumps(states[s['sample_id']]['values'], ensure_ascii=False, sort_keys=True)
            payload = dict(model=config['model'], messages=ms, think=True, stream=False,
                           options=copy.deepcopy(config['options']), format=schema(s))
            jobs.append(dict(job_id=f'stage-{s["sample_id"]}-{method}', sample_id=s['sample_id'],
                game_type=s['game_type'], method=method, sequence=len(jobs)+1, enabled=False,
                payload=payload, payload_sha256=digest(payload)))
        reviews.append(dict(sample_id=s['sample_id'], original_question_unchanged=True,
            same_system_and_answer_protocol=True, oracle_keys=list(states[s['sample_id']]['values']),
            contains_final_answer=False, contains_downstream_trigger_results=False,
            contains_downstream_adjustment_amounts=False, contains_full_solution_trace=False,
            review_type='LLM_ASSISTED_ALL12_PAIR_REVIEW_NOT_INDEPENDENT_HUMAN',
            scope_note='Only complete original base stage supplied, including any base-stage bonus/fee/local floor explicitly inside the original base definition. All settlement rules remain.'))
    assert len(jobs) == 24 and Counter(b['order'][0] for b in blocks) == {'B0': 6, 'O1': 6}
    dump('experiment_config_disabled.json', config)
    lines('jobs_frozen_disabled24.jsonl', jobs)
    dump('execution_order_balance.json', dict(seed=SEED, blocks=blocks, first_counts=dict(Counter(first)),
        pair_adjacency=True, per_game_balance='Not guaranteed; overall 6/6 is frozen. No result-dependent changes.'))
    lines('prompt_review12.jsonl', reviews)
    tok = VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    bank = {e['example_id']: e for e in jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')}
    historical = {j['job_id']: j for j in jl(ROOT/'results/fewshot_pilot_v21/jobs_frozen.jsonl')}
    calibration = read(ROOT/'results/structure_retrieval_v1/offline_vocabulary_tokenizer_calibration.json')
    checks = []
    for c in calibration['checks']:
        text = present(bank[c['id']], True) if c['id'] in bank else rendered(historical[c['id']]['payload'])
        n = len(tok.encode(text))
        checks.append(dict(id=c['id'], actual=n, expected=c['expected'], match=n == c['expected']))
    assert len(checks) == 216 and all(c['match'] for c in checks)
    dump('tokenizer_calibration216.json', dict(checks=checks, metadata_bytes_read=tok.metadata_bytes, tensors_read=0))
    counts = [dict(job_id=j['job_id'], sample_id=j['sample_id'], method=j['method'],
                   input_tokens=len(tok.encode(rendered(j['payload'])))) for j in jobs]
    assert all(x['input_tokens']+8192+256 <= 16384 for x in counts)
    lines('input_token_measurements24.jsonl', counts)
    dump('token_summary.json', {m: dict(total=sum(x['input_tokens'] for x in counts if x['method'] == m),
        min=min(x['input_tokens'] for x in counts if x['method'] == m),
        max=max(x['input_tokens'] for x in counts if x['method'] == m)) for m in ('B0', 'O1')})
    dump('preparation_access_receipt.json', dict(reads=sorted(READS), final_gold_access=False,
        historical_response_or_score_access=False, tokenizer_calibration_inputs='Historical prompts/example library used only for tokenizer calibration, never added to experiment prompts',
        network=0, service_starts=0, generation_calls=0, weight_tensor_reads=0,
        isolation='Python audit hooks and separate offline processes; no claim of OS sandbox isolation'))
    (OUT/'prompt_review_packet.md').write_text('# 12题完整原题与两组实际提示审查包\n\nLLM辅助审查，非独立人工；O1只附加固定base快照。\n\n' + '\n\n'.join(
        '## '+s['sample_id']+'\n\n### 原始完整题目\n\n```json\n'+json.dumps(s, ensure_ascii=False, indent=2)+'\n```\n\n'+
        '\n\n'.join('### '+j['method']+'完整payload\n\n```json\n'+json.dumps(j['payload'], ensure_ascii=False, indent=2)+'\n```'
                    for j in jobs if j['sample_id'] == s['sample_id']) for s in rows), encoding='utf8')
    print('24 disabled payloads, 216 tokenizer calibrations; input max', max(c['input_tokens'] for c in counts))


if __name__ == '__main__':
    guard()
    {'select': select, 'oracle': generate_oracle, 'prepare': prepare}[sys.argv[1]]()
