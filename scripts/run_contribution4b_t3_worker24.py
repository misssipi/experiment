"""Exactly24 fresh T3 chat attempts; no Gold, scoring, retries or T2 dispatch."""
import json
import os
from pathlib import Path
import sys
import threading
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.contribution4b_execution_common import OUT, PORT, METHODS, read, jl, sha, digest, atomic, save, stamp, progress, validate_jobs
from scripts.oracle4b_resources import sample as sample_resources
from src.answer_protocol import inspect_response


def guard():
    def hook(event, args):
        if event == 'open' and isinstance(args[0], (str, bytes, Path)):
            path = Path(args[0]).resolve()
            name = path.as_posix().lower()
            if any(word in name for word in ('private_gold', 'offline_reference', 'evaluation_gold', 'scored_rows',
                    'semantic_reviews', 'oracle_verification', 'answer_boundary', '.env', 'phase1_oracle',
                    'phase1_v04_templates', 'build_formal_candidate')):
                raise PermissionError('Collection worker cannot access references, generators, scores or secrets')
            if path.is_relative_to(ROOT / 'results') or path.is_relative_to(ROOT / 'data'):
                if not path.is_relative_to(OUT):
                    raise PermissionError('Collection worker restricted to its fresh T3 execution directory')
        if event == 'socket.connect' and args[1] != ('127.0.0.1', PORT):
            raise PermissionError('Only owned pinned localhost service is allowed')
        if event in ('subprocess.Popen', 'os.system', 'os.startfile'):
            raise PermissionError('Worker cannot launch other queues, services or analysis')
    sys.addaudithook(hook)


def call(path, payload=None):
    assert path in ('/api/version', '/api/tags', '/api/chat')
    req = urllib.request.Request(f'http://127.0.0.1:{PORT}' + path,
        data=None if payload is None else json.dumps(payload, ensure_ascii=False).encode(),
        headers={'Content-Type': 'application/json'})
    return json.load(urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=3600))


def main():
    guard()
    auth = read(OUT / 'execution_authorization.json')
    assert auth['enabled'] and auth['max_model_calls'] == 24 and auth['tasks'] == ['T3']
    assert auth['analysis_authorized'] is False and auth['T2_authorized'] is False
    config = read(OUT / 'execution_config.json')
    seal = read(OUT / 'execution_seal.json')
    jobs = jl(OUT / 'jobs_frozen.jsonl')
    validate_jobs(jobs, config)
    public = {r['sample_id']: r for r in jl(OUT / 'public_targets.jsonl')}
    tokens = {r['job_id']: r['input_tokens'] for r in jl(OUT / 'input_token_measurements.jsonl')}
    assert len(public) == 12 and len(tokens) == 24
    dest = OUT / 'raw'
    dest.mkdir(exist_ok=True)
    assert not list(dest.glob('*.json')), 'Any prior attempt forbids automatic replay'
    def check():
        active = read(OUT / 'execution_authorization.json')
        assert active['enabled'] and active['max_model_calls'] == 24 and active['T2_authorized'] is False
        assert all(sha(ROOT / p) == h for p, h in seal['worker_guard_hashes'].items()), 'Execution inputs drift'
    check()
    assert call('/api/version')['version'] == '0.40.22'
    assert next(m['digest'] for m in call('/api/tags')['models'] if m['name'] == 'qwen3:4b') == config['model_digest']
    state = dict(status='running', received=0, model_attempts=0, target=24, worker_pid=os.getpid(),
                 started_at=stamp(), current_job=None, received_by_method={m: 0 for m in METHODS}, answer_retries=0)
    lock = threading.RLock()
    done = threading.Event()
    durations = []
    def heartbeat_progress():
        with lock:
            avg = sum(durations) / len(durations) if durations else 548
            progress(**dict(state, estimated_remaining_seconds=(24 - state['received']) * avg,
                            estimate_caveat='Historical/completed-call timing only; output length and CPU load uncertain'))
    def heartbeat():
        while not done.wait(30):
            try:
                heartbeat_progress()
            except Exception as exc:
                save('heartbeat_notice.json', dict(error=str(exc), at=stamp()))
    def resources():
        if not (OUT / 'launch_receipt.json').exists():
            return
        pid = read(OUT / 'launch_receipt.json')['service_pid']
        with (OUT / 'resource_samples.jsonl').open('a', encoding='utf-8') as stream:
            while not done.is_set():
                try:
                    observation = sample_resources(pid)
                    with lock:
                        observation.update(at=stamp(), job_id=state.get('current_job'))
                    stream.write(json.dumps(observation, ensure_ascii=False) + '\n')
                    stream.flush()
                except Exception as exc:
                    save('resource_sampling_notice.json', dict(error=str(exc), at=stamp(), sampling_only=True))
                if done.wait(5):
                    break
    with (OUT / 'worker.lock').open('x') as stream:
        stream.write(str(os.getpid()))
    threads = [threading.Thread(target=heartbeat, daemon=True), threading.Thread(target=resources, daemon=True)]
    for thread in threads:
        thread.start()
    heartbeat_progress()
    try:
        for index, job in enumerate(jobs):
            assert not (OUT / 'pause.requested').exists(), 'Pause requested at request boundary'
            check()
            assert index < auth['max_model_calls'] and job['task'] == 'T3'
            assert tokens[job['job_id']] + 8192 + 256 <= 16384
            path = dest / (job['job_id'] + '.json')
            assert not path.exists(), 'No retry/replay of any recorded request'
            record = dict(job, status='pending', attempt=1, execution_ordinal=index + 1,
                          started_at=stamp(), execution_seal_sha256=sha(OUT / 'execution_seal.json'), thinking_tokens=None)
            atomic(path, record)
            with lock:
                state.update(current_job=job['job_id'], current_started_at=stamp(), model_attempts=index + 1)
            heartbeat_progress()
            save('first_model_attempt_started.json' if index == 0 else 'current_attempt.json',
                 dict(job_id=job['job_id'], ordinal=index + 1, at=stamp(), historical_response_reuse=False))
            start = time.perf_counter()
            try:
                response = call('/api/chat', job['payload'])
                record['response'] = response
                assert response.get('done') is True, 'Incomplete returned response'
                record.update(status='received', response=response)
                try:
                    record['online_protocol'] = {k: v for k, v in inspect_response(
                        public[job['sample_id']], response.get('message', {}).get('content', '')).items() if k != 'answer'}
                except Exception as exc:
                    record['online_protocol'] = dict(protocol_valid=False, monitor_error=str(exc))
            except Exception as exc:
                record.update(status='infrastructure_error', error_type=type(exc).__name__, error_detail=str(exc))
            finally:
                record.update(wall_seconds=time.perf_counter() - start, ended_at=stamp())
                atomic(path, record)
            with lock:
                state['current_job'] = None
                if record['status'] == 'received':
                    state['received'] += 1
                    state['received_by_method'][job['method']] += 1
                    durations.append(record['wall_seconds'])
            heartbeat_progress()
            print(json.dumps(dict(ordinal=index + 1, job_id=job['job_id'], status=record['status'], received=state['received'])), flush=True)
            if record['status'] != 'received':
                raise RuntimeError('Infrastructure failure; stop without retry, replacement or replay')
        state['status'] = 'collection_complete'
        heartbeat_progress()
        save('collection_complete.json', dict(received=24, model_attempts=24, retries=0, T2_calls=0,
                                              automatic_analysis=False, analysis_authorized=False, completed_at=stamp()))
    except Exception as exc:
        state.update(status='stopped', reason=str(exc))
        heartbeat_progress()
        save('stop_notice.json', state)
        raise
    finally:
        done.set()
        for thread in threads:
            thread.join()
        (OUT / 'worker.lock').unlink(missing_ok=True)


if __name__ == '__main__':
    main()
