"""Post-shutdown, authorized offline scoring and evidence preparation only.

No model client, generation, service launcher or scoring of paused T2 tasks.
Full-response semantic notes are supplied separately after reading all24 texts.
"""
import csv
import hashlib
import json
from pathlib import Path
import socket
import statistics
import sys
from datetime import datetime, timezone
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from src.answer_protocol import score_one, inspect_response, canonical

PLAN = ROOT / 'results/qwen3_4b_rule_contribution_v1'
RUN = PLAN / 'execution_t3_24'
OUT = RUN / 'analysis'
METHODS = ('D0', 'C1')
DIRECTIVE = ROOT / 'docs/USER_4B_RULE_CONTRIBUTION_T3_ANALYSIS_DIRECTIVE_20261225.md'


def read(p):
    return json.loads(Path(p).read_text(encoding='utf-8'))


def jl(p):
    return [json.loads(s) for s in Path(p).read_text(encoding='utf-8').splitlines() if s.strip()]


def sha(p):
    h = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(8 * 1024 * 1024), b''):
            h.update(block)
    return h.hexdigest()


def digest(x):
    return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def save(n, x):
    (OUT / n).write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def lines(n, xs):
    (OUT / n).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in xs), encoding='utf-8')


def stamp():
    return datetime.now(timezone.utc).isoformat()


def table(head, rows):
    f = lambda v: str(v).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(['---'] * len(head)) + ' |'] +
                     ['| ' + ' | '.join(f(v) for v in row) + ' |' for row in rows])


def summary(rows):
    fields = ['input_tokens', 'cached_tokens', 'output_tokens', 'thinking_characters', 'final_characters',
              'wall_seconds', 'prompt_seconds', 'decode_seconds', 'total_seconds', 'load_seconds']
    metrics = {}
    for name in fields:
        vals = [r[name] for r in rows if r[name] is not None]
        metrics[name] = dict(observed=len(vals), missing=len(rows) - len(vals), total=sum(vals) if len(vals) == len(rows) else None,
                             mean=statistics.mean(vals) if vals else None, median=statistics.median(vals) if vals else None,
                             max=max(vals) if vals else None)
    return dict(n=len(rows), correct=sum(r['correct'] for r in rows), accuracy=sum(r['correct'] for r in rows) / len(rows),
                semantic_correct=sum(r['semantic_correct'] for r in rows), protocol_valid=sum(r['protocol_valid'] for r in rows),
                truncated=sum(r['truncated'] for r in rows), cap_reached=sum(r['cap_reached'] for r in rows),
                empty_final=sum(r['empty_final'] for r in rows), metrics=metrics)


def gate():
    assert DIRECTIVE.exists(), 'User completion feedback and analysis instruction required'
    assert read(RUN / 'collection_complete.json')['received'] == 24
    assert read(RUN / 'worker_exit.json')['exit_code'] == 0
    assert not (RUN / 'worker.lock').exists() and not (RUN / 'supervisor.lock').exists()
    assert read(RUN / 'runtime_shutdown.json')['stopped'] is True
    auth = read(RUN / 'execution_authorization.json')
    assert auth['enabled'] is False and auth['T2_authorized'] is False
    manifest = read(PLAN / 'study_freeze_manifest.json')
    assert all(sha(PLAN / p) == h for p, h in manifest['files'].items())
    assert all(sha(ROOT / p) == h for p, h in manifest['sources'].items())
    seal = read(RUN / 'execution_seal.json')
    assert all(sha(ROOT / p) == h for p, h in seal['collection_input_hashes'].items())
    jobs = jl(RUN / 'jobs_frozen.jsonl')
    original = jl(PLAN / 'jobs_frozen_disabled48.jsonl')
    assert jobs == original[:24] and all(j['task'] == 'T3' for j in jobs)
    assert len(list((RUN / 'raw').glob('*.json'))) == 24
    for i, j in enumerate(jobs):
        r = read(RUN / 'raw' / (j['job_id'] + '.json'))
        assert r['status'] == 'received' and r['attempt'] == 1 and r['execution_ordinal'] == i + 1
        assert r['payload'] == j['payload'] and digest(r['payload']) == j['payload_sha256']
        assert r['model_digest'] == j['model_digest'] and r['response']['done'] is True
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 11435))
    return jobs


def main():
    jobs = gate()
    OUT.mkdir(exist_ok=True)
    assert not (OUT / 'scoring_receipt.json').exists(), 'Scoring already saved; do not overwrite'
    protected = {}
    for p in PLAN.rglob('*'):
        if p.is_file() and OUT not in p.parents and 'runtime_tmp' not in p.parts:
            protected[p.relative_to(ROOT).as_posix()] = sha(p)
    reference_path = ROOT / 'results/staged_reasoning_oracle_v1/offline_reference/gold12.jsonl'
    protected[reference_path.relative_to(ROOT).as_posix()] = sha(reference_path)
    old = ROOT / 'results/staged_reasoning_oracle_4b_v1/execution24/analysis'
    for n in ['scored_rows24.jsonl', 'semantic_reviews24.jsonl', 'analysis_seal.json']:
        protected[(old / n).relative_to(ROOT).as_posix()] = sha(old / n)
    for n in ['src/answer_protocol.py', 'scripts/audit_fewshot_feasibility.py', 'scripts/build_formal_candidate.py',
              'scripts/phase1_v04_templates.py']:
        protected[n] = sha(ROOT / n)
    if (OUT / 'preservation_before_analysis.json').exists():
        assert read(OUT / 'preservation_before_analysis.json') == protected
    else:
        save('preservation_before_analysis.json', protected)
    state = OUT / 'state_history_before'
    state.mkdir(exist_ok=True)
    for n in ['AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md', 'docs/PROJECT_STATE.md']:
        dest = state / Path(n).name
        if dest.exists():
            assert dest.read_bytes() == (ROOT / n).read_bytes()
        else:
            dest.write_bytes((ROOT / n).read_bytes())
    save('analysis_authorization.json', dict(authorized=True, at=stamp(), source=DIRECTIVE.relative_to(ROOT).as_posix(),
        directive_sha256=sha(DIRECTIVE), execution_authorization_remains_closed=True, T2_still_paused=True,
        collection_analysis_hold_preserved=True, new_model_calls=0, network=0, services=0))
    public = {r['sample_id']: r for r in jl(RUN / 'public_targets.jsonl')}
    gold = {r['sample_id']: r for r in jl(reference_path)}
    assert set(public) == set(gold) and len(gold) == 12
    save('reference_access_receipt.json', dict(parsed_at=stamp(), path=reference_path.relative_to(ROOT).as_posix(),
        sha256=sha(reference_path), records=12, after_complete_exit_shutdown_and_user_feedback=True, port_released=True))
    from scripts.audit_fewshot_feasibility import computations
    refs = {}
    for sid, target in public.items():
        _, claims, answer, events = computations(target)
        assert canonical(target, answer) == canonical(target, gold[sid]['answer'])
        refs[sid] = dict(answer=answer, claims=claims, events=events)
    tokens = {r['job_id']: r['input_tokens'] for r in jl(RUN / 'input_token_measurements.jsonl')}
    rows, packets = [], []
    for index, job in enumerate(jobs):
        path = RUN / 'raw' / (job['job_id'] + '.json')
        raw = read(path); response = raw['response']; msg = response.get('message', {})
        thinking, final = msg.get('thinking', ''), msg.get('content', '')
        target = public[job['sample_id']]
        score = score_one(target, final, gold[job['sample_id']]['answer'])
        actual = inspect_response(target, final).get('answer')
        row = dict(job_id=job['job_id'], sample_id=job['sample_id'], game_type=job['game_type'], method=job['method'],
            execution_ordinal=index + 1, position_in_pair=index % 2 + 1, seed=20261216,
            correct=score['end_to_end_correct'], **score,
            actual_answer={p: str(v) for p, v in actual.items()} if isinstance(actual, dict) else actual,
            expected_answer=refs[job['sample_id']]['answer'], input_tokens=response.get('prompt_eval_count'),
            static_input_tokens=tokens[job['job_id']], cached_tokens=response.get('prompt_eval_cached_count'),
            output_tokens=response.get('eval_count'), thinking_tokens=None, thinking_characters=len(thinking),
            final_characters=len(final), wall_seconds=raw['wall_seconds'], done_reason=response.get('done_reason'),
            truncated=response.get('done_reason') in ['length', 'max_tokens'],
            cap_reached=response.get('eval_count', 0) >= 8192, empty_final=not final.strip(),
            raw_path=path.relative_to(ROOT).as_posix(), raw_sha256=sha(path), payload_sha256=job['payload_sha256'],
            started_at=raw['started_at'], ended_at=raw['ended_at'])
        for name, source in [('prompt_seconds', 'prompt_eval_duration'), ('decode_seconds', 'eval_duration'),
                             ('total_seconds', 'total_duration'), ('load_seconds', 'load_duration')]:
            row[name] = response[source] / 1e9 if response.get(source) is not None else None
        rows.append(row)
        packets.append(dict(**row, public_target=target, reference_claims=refs[job['sample_id']]['claims'],
            reference_events=refs[job['sample_id']]['events'], thinking=thinking, final=final,
            review_status='PENDING_FULL_TEXT_SYMMETRIC_REVIEW'))
    lines('scored_rows24.jsonl', rows)
    lines('full24_symmetric_evidence.jsonl', packets)
    with (OUT / 'scored_rows24.csv').open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows({k: json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for k, v in r.items()} for r in rows)
    by = {(r['sample_id'], r['method']): r for r in rows}
    pairs = []
    for sid in public:
        d, c = by[sid, 'D0'], by[sid, 'C1']
        label = 'repair' if c['correct'] and not d['correct'] else 'regression' if d['correct'] and not c['correct'] else 'both_correct' if d['correct'] else 'both_wrong'
        pairs.append(dict(sample_id=sid, game_type=d['game_type'], D0_correct=d['correct'], C1_correct=c['correct'],
            category=label, delta=int(c['correct']) - int(d['correct']), D0_answer=d['actual_answer'], C1_answer=c['actual_answer'],
            expected_answer=d['expected_answer'], wall_seconds_delta=c['wall_seconds'] - d['wall_seconds'],
            wall_ratio=c['wall_seconds'] / d['wall_seconds'], output_tokens_delta=c['output_tokens'] - d['output_tokens']))
    lines('paired_results12.jsonl', pairs)
    perf = {m: summary([r for r in rows if r['method'] == m]) for m in METHODS}
    pair_stats = dict(n=12, **{key: sum(p['category'] == key for p in pairs) for key in ['repair', 'regression', 'both_correct', 'both_wrong']},
        net_correct=sum(p['delta'] for p in pairs), percentage_point_delta=100 * sum(p['delta'] for p in pairs) / 12,
        unit='paired question, not24 independent responses', seed=20261216, repeats=1)
    ratio = perf['C1']['metrics']['wall_seconds']['mean'] / perf['D0']['metrics']['wall_seconds']['mean']
    gates = dict(net_gain_at_least2=pair_stats['net_correct'] >= 2, zero_regressions=pair_stats['regression'] == 0,
        both_protocol_valid=all(perf[m]['protocol_valid'] == 12 for m in METHODS),
        candidate_no_cap_truncation_empty=all(perf['C1'][k] == 0 for k in ['truncated', 'cap_reached', 'empty_final']),
        wall_ratio_le1_5=ratio <= 1.5, actual_wall_ratio=ratio)
    gates['T3_provisional_pass'] = all(gates[k] for k in ['net_gain_at_least2', 'zero_regressions', 'both_protocol_valid',
                                                       'candidate_no_cap_truncation_empty', 'wall_ratio_le1_5'])
    gates['full48_state'] = 'INCOMPLETE_T2_PAUSED'
    gates['historical_Oracle_gate_unchanged'] = True
    save('performance_summary.json', perf)
    save('paired_statistics.json', pair_stats)
    save('engineering_gate.json', gates)
    save('per_game.json', {g: {m: summary([r for r in rows if r['game_type'] == g and r['method'] == m])
                              for m in METHODS} for g in sorted({r['game_type'] for r in rows})})
    for game in sorted({r['game_type'] for r in rows}):
        out = []
        for sid in sorted(sid for sid, t in public.items() if t['game_type'] == game):
            out.append('TARGET ' + sid + '\n' + json.dumps(public[sid], ensure_ascii=False) + '\nREFERENCE ' + json.dumps(refs[sid], ensure_ascii=False))
            for method in METHODS:
                p = next(p for p in packets if p['sample_id'] == sid and p['method'] == method)
                out.append('\n' + p['job_id'] + ' CORRECT=' + str(p['correct']) + '\nTHINKING\n' + p['thinking'] + '\nFINAL\n' + p['final'])
        (OUT / ('review_' + game + '.txt')).write_text('\n\n'.join(out), encoding='utf-8')
    resources(rows)
    save('scoring_receipt.json', dict(scored_at=stamp(), responses=24, questions=12, all_attempts_one=True,
        all_input_counts_match_static=all(r['input_tokens'] == r['static_input_tokens'] for r in rows),
        reference_recalculation_agrees=12, scoring_source_sha256=sha(ROOT / 'src/answer_protocol.py'),
        semantic_review_status='PENDING_ALL24_FULL_TEXT', new_model_calls=0, network=0, services=0, T2_calls=0))
    print(json.dumps(dict(performance={m: {k: perf[m][k] for k in ['n', 'correct', 'accuracy', 'protocol_valid', 'cap_reached', 'empty_final']} for m in METHODS},
                         paired=pair_stats, gate=gates), ensure_ascii=False, indent=2))


def resources(rows):
    observations = jl(RUN / 'resource_samples.jsonl')
    gaps = []
    for a, b in zip(observations, observations[1:]):
        seconds = (datetime.fromisoformat(b['at']) - datetime.fromisoformat(a['at'])).total_seconds()
        if seconds > 15 or seconds < 0:
            gaps.append(dict(seconds=seconds, from_at=a['at'], to_at=b['at'], from_job=a.get('job_id'), to_job=b.get('job_id')))
    fields = ['owned_sum_rss_bytes', 'owned_sum_private_bytes', 'system_available_ram_bytes', 'system_used_ram_bytes']
    result = dict(sample_count=len(observations), gaps_over15seconds_or_negative=gaps,
                  max_gap_seconds=max((g['seconds'] for g in gaps), default=0), samples_with_missing_processes=sum(bool(x['unobserved_pids']) for x in observations),
                  cause_of_clock_or_sampling_gaps='Unknown; cannot identify sleep,load or scheduling cause from gaps alone')
    for key in fields:
        vals = [x[key] for x in observations if x.get(key) is not None]
        result[key] = dict(observed=len(vals), missing=len(observations) - len(vals), min=min(vals) if vals else None, max=max(vals) if vals else None)
    save('resource_and_sampling_summary.json', result)
    lines('per_call_cost.jsonl', [dict(job_id=r['job_id'], method=r['method'], wall_seconds=r['wall_seconds'],
        total_seconds=r['total_seconds'], decode_seconds=r['decode_seconds'], input_tokens=r['input_tokens'],
        cached_tokens=r['cached_tokens'], output_tokens=r['output_tokens'],
        within_call_sample_gaps=[g for g in gaps if g['from_job'] == r['job_id'] and g['to_job'] == r['job_id']],
        started_at=r['started_at'], ended_at=r['ended_at']) for r in rows])


if __name__ == '__main__':
    main()
