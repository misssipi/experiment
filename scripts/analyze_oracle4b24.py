"""Post-shutdown scoring/evidence preparation; no inference or auto expansion."""
import csv
import json
from pathlib import Path
import socket
import statistics
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.oracle4b_execution_common import OUT as RUN, PLAN, METHODS, verify_candidate, read, jl, sha, digest, stamp
from src.answer_protocol import score_one, inspect_response, canonical
OUT = RUN/'analysis'
ORIGINAL = ROOT/'results/staged_reasoning_oracle_v1'
DIRECTIVE = ROOT/'docs/USER_STAGED_ORACLE_4B_ANALYSIS_DIRECTIVE_20261224.md'


def save(name, value):
    (OUT/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, default=str)+'\n', encoding='utf8')


def lines(name, rows):
    (OUT/name).write_text(''.join(json.dumps(r, ensure_ascii=False, default=str)+'\n' for r in rows), encoding='utf8')


def number(rows, key):
    values = [r[key] for r in rows if r[key] is not None]
    return dict(observed=len(values), missing=len(rows)-len(values), total=sum(values) if len(values)==len(rows) else None,
                mean=statistics.mean(values) if values else None, median=statistics.median(values) if values else None)


def summary(rows):
    return dict(n=len(rows), correct=sum(r['correct'] for r in rows), accuracy=sum(r['correct'] for r in rows)/len(rows),
        semantic_correct=sum(r['semantic_correct'] for r in rows), protocol_valid=sum(r['protocol_valid'] for r in rows),
        truncated=sum(r['truncated'] for r in rows), reached_output_cap=sum(r['reached_output_cap'] for r in rows),
        empty_final=sum(r['empty_final'] for r in rows),
        metrics={k:number(rows,k) for k in ('static_input_tokens', 'input_tokens', 'cached_tokens', 'output_tokens',
            'wall_seconds', 'prompt_seconds', 'decode_seconds', 'total_seconds', 'load_seconds', 'thinking_characters', 'final_characters')})


def require_complete():
    assert DIRECTIVE.exists(), 'User completion feedback/analysis directive required'
    verify_candidate()
    assert read(RUN/'collection_complete.json')['received'] == 24
    assert read(RUN/'worker_exit.json')['exit_code'] == 0 and not (RUN/'worker.lock').exists()
    assert read(RUN/'runtime_shutdown.json')['stopped'] is True
    assert read(RUN/'execution_authorization.json')['enabled'] is False
    seal = read(RUN/'execution_seal.json')
    assert all(sha(ROOT/p)==h for p,h in seal['collection_input_hashes'].items()), 'Execution seal drift'
    jobs = jl(RUN/'jobs_frozen.jsonl')
    assert len(jobs)==24 and len(list((RUN/'raw').glob('*.json')))==24
    assert sha(RUN/'jobs_frozen.jsonl') == sha(PLAN/'jobs_frozen_disabled24.jsonl')
    for i,j in enumerate(jobs):
        record = read(RUN/'raw'/(j['job_id']+'.json'))
        assert record['status']=='received' and record['attempt']==1 and record['execution_ordinal']==i+1
        assert record['payload']==j['payload'] and record['payload_sha256']==j['payload_sha256']==digest(j['payload'])
        assert record['response']['done'] is True
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 11435))
    return jobs


def main():
    jobs = require_complete()
    assert not (OUT/'scoring_receipt.json').exists(), 'Scoring sealed; use separate sidecars'
    OUT.mkdir(exist_ok=True)
    save('analysis_authorization.json',dict(authorized=True,at=stamp(),source=DIRECTIVE.relative_to(ROOT).as_posix(),directive_sha256=sha(DIRECTIVE),user_completion_feedback_received=True,collection_analysis_hold_preserved_as_history=True,new_model_calls=0))
    readonly = {p.relative_to(ROOT).as_posix():sha(p) for p in RUN.iterdir() if p.is_file()}
    readonly.update({p.relative_to(ROOT).as_posix():sha(p) for p in (RUN/'raw').glob('*.json')})
    save('preservation_before_analysis.json', readonly)
    public = {r['sample_id']:r for r in jl(RUN/'public_targets.jsonl')}
    reference_path = ORIGINAL/'offline_reference/gold12.jsonl'
    gold = {r['sample_id']:r for r in jl(reference_path)}
    assert set(gold)==set(public) and len(gold)==12
    save('reference_access_receipt.json', dict(parsed_at=stamp(), reference_path=reference_path.relative_to(ROOT).as_posix(),
        reference_sha256=sha(reference_path), selected_records=12, after_collection_and_worker_exit_and_shutdown=True,
        execution_authorization_closed=True, owned_port_released=True, model_calls=0, new_network_requests=0))
    from scripts.audit_fewshot_feasibility import computations
    from scripts.view_atomic_review import compress
    states = {r['sample_id']:r['values'] for r in jl(PLAN/'oracle_states12.jsonl')}
    references = {}
    for sid,s in public.items():
        _, claims, answer, events = computations(s)
        assert canonical(s, answer)==canonical(s, gold[sid]['answer'])
        references[sid] = dict(claims=claims, answer=answer, events=events)
    tokens = {r['job_id']:r['input_tokens'] for r in jl(RUN/'input_token_measurements.jsonl')}
    rows, packets = [], []
    for i,j in enumerate(jobs):
        path = RUN/'raw'/(j['job_id']+'.json')
        record = read(path)
        response = record['response']
        thinking = response.get('message',{}).get('thinking','')
        final = response.get('message',{}).get('content','')
        s = public[j['sample_id']]
        score = score_one(s,final,gold[j['sample_id']]['answer'])
        actual = inspect_response(s,final).get('answer')
        row = dict(job_id=j['job_id'], sample_id=j['sample_id'], game_type=j['game_type'], method=j['method'],
            execution_ordinal=i+1, position_in_pair=i%2+1, seed=20261216, correct=score['end_to_end_correct'], **score,
            actual_answer={p:str(v) for p,v in actual.items()} if isinstance(actual,dict) else actual,
            expected_answer=references[j['sample_id']]['answer'], static_input_tokens=tokens[j['job_id']],
            input_tokens=response.get('prompt_eval_count'), cached_tokens=response.get('prompt_eval_cached_count'),
            output_tokens=response.get('eval_count'), thinking_tokens=None,
            thinking_characters=len(thinking), final_characters=len(final), wall_seconds=record['wall_seconds'],
            done_reason=response.get('done_reason'), truncated=response.get('done_reason')=='length',
            reached_output_cap=response.get('eval_count',0)>=8192, empty_final=not final.strip(),
            raw_path=path.relative_to(ROOT).as_posix(), raw_sha256=sha(path), payload_sha256=j['payload_sha256'],
            started_at=record['started_at'], ended_at=record['ended_at'])
        for name,field in [('prompt_seconds','prompt_eval_duration'), ('decode_seconds','eval_duration'),
                           ('total_seconds','total_duration'), ('load_seconds','load_duration')]:
            row[name] = response[field]/1e9 if response.get(field) is not None else None
        rows.append(row)
        packets.append(dict(**row, public_target=s, oracle_states=states[j['sample_id']] if j['method']=='O1' else None,
            target_reference_claims=references[j['sample_id']]['claims'], target_event_trace=references[j['sample_id']]['events'],
            actual_user_message=j['payload']['messages'][-1]['content'], thinking=thinking, final=final,
            review_status='PENDING_SYMMETRIC_FULL_TEXT_REVIEW'))
    lines('scored_rows24.jsonl',rows)
    lines('full24_symmetric_evidence.jsonl',packets)
    with (OUT/'scored_rows24.csv').open('w',encoding='utf-8-sig',newline='') as file:
        keys = list(dict.fromkeys(k for r in rows for k in r))
        writer = csv.DictWriter(file,fieldnames=keys);writer.writeheader()
        writer.writerows({k:json.dumps(v,ensure_ascii=False) if isinstance(v,(list,dict)) else v for k,v in r.items()} for r in rows)
    ix = {(r['sample_id'],r['method']):r for r in rows}
    pairs = []
    for sid in public:
        b,o = ix[sid,'B0'],ix[sid,'O1']
        category = 'repair' if o['correct'] and not b['correct'] else 'regression' if b['correct'] and not o['correct'] else 'both_correct' if b['correct'] else 'both_wrong'
        pairs.append(dict(sample_id=sid, game_type=b['game_type'], B0_correct=b['correct'], O1_correct=o['correct'],
            category=category, delta=int(o['correct'])-int(b['correct']), B0_answer=b['actual_answer'], O1_answer=o['actual_answer'],
            expected_answer=b['expected_answer'], O1_only_protocol_failure=not o['protocol_valid'] and b['protocol_valid'],
            O1_only_empty_final=o['empty_final'] and not b['empty_final'], O1_only_truncation=o['truncated'] and not b['truncated'],
            wall_seconds_delta=o['wall_seconds']-b['wall_seconds']))
    lines('paired_results12.jsonl',pairs)
    perf = {m:summary([r for r in rows if r['method']==m]) for m in METHODS}
    pair_summary = dict(n=12, repaired=sum(p['category']=='repair' for p in pairs), regressed=sum(p['category']=='regression' for p in pairs),
        both_correct=sum(p['category']=='both_correct' for p in pairs), both_wrong=sum(p['category']=='both_wrong' for p in pairs),
        net_correct=sum(p['delta'] for p in pairs), percentage_point_delta=100*sum(p['delta'] for p in pairs)/12,
        unit='paired question; 24 responses are not24 independent questions', seed=20261216, repeat=1)
    protocol_gate = not any(p[k] for p in pairs for k in ('O1_only_protocol_failure','O1_only_empty_final','O1_only_truncation'))
    protocol_gate = protocol_gate and all(perf['O1'][k]<=perf['B0'][k] for k in ('empty_final','truncated')) and perf['O1']['protocol_valid']>=perf['B0']['protocol_valid']
    numeric_gate = pair_summary['net_correct']>=3
    save('performance_summary.json',perf)
    save('paired_statistics.json',pair_summary)
    save('per_game.json',{g:{m:summary([r for r in rows if r['game_type']==g and r['method']==m]) for m in METHODS} for g in sorted({r['game_type'] for r in rows})})
    save('engineering_gate_numeric.json',dict(required_net_correct=3, actual_net_correct=pair_summary['net_correct'], accuracy_gate=numeric_gate,
        protocol_gate=protocol_gate, provisional_positive=numeric_gate and protocol_gate,
        new_protocol_classes_review='Pending semantic/manual evidence review; any new obvious issue blocks positive claim',
        not_statistical_significance=True, oracle_not_deployable_algorithm=True, automatic_next_stage=False))
    for game in sorted({r['game_type'] for r in rows}):
        contents=[]
        for sid in sorted(sid for sid,s in public.items() if s['game_type']==game):
            contents.append('TARGET '+sid+'\n'+json.dumps(public[sid],ensure_ascii=False)+'\nREFERENCE '+json.dumps(references[sid],ensure_ascii=False))
            for p in sorted([p for p in packets if p['sample_id']==sid],key=lambda p:METHODS.index(p['method'])):
                contents.append('\n'+p['job_id']+' CORRECT='+str(p['correct'])+' ACTUAL='+str(p['actual_answer'])+'\nORACLE '+str(p['oracle_states'])+'\nTHINKING\n'+compress(p['thinking'])+'\nFINAL\n'+p['final'])
        (OUT/('review_'+game+'.txt')).write_text('\n\n'.join(contents),encoding='utf8')
    save('scoring_receipt.json',dict(scored_at=stamp(), responses=24, unique_questions=12, new_model_calls=0,
        all_attempts_one=True, collection_and_shutdown_verified=True, candidate_unchanged=True,
        actual_prompt_token_counts_match_static=all(r['input_tokens']==r['static_input_tokens'] for r in rows),
        full_reference_recalculation_agrees=12, score_one_sha256=sha(ROOT/'src/answer_protocol.py'),
        review_status='PENDING_ALL24_FULL_TEXT_REVIEW', other_queues_enabled=False))
    print(json.dumps(dict(performance={m:{k:v[k] for k in ('n','correct','accuracy','protocol_valid','truncated','empty_final')} for m,v in perf.items()},
        pairs=pair_summary, gate=dict(accuracy=numeric_gate, protocol=protocol_gate)),ensure_ascii=False))


if __name__=='__main__':
    main()
