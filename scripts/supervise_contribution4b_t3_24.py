"""Own only T3 collection and its runtime; always close authority, never analyze."""
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.contribution4b_execution_common import OUT, PLAN, PORT, read, jl, sha, save, stamp, progress, close_authorization, validate_jobs


def main():
    service = worker = None
    complete = False
    locked = False
    try:
        assert not (OUT / 'launch_receipt.json').exists(), 'No relaunch/replay'
        seal = read(OUT / 'execution_seal.json')
        assert all(sha(ROOT / p) == h for p, h in seal['collection_input_hashes'].items())
        assert read(OUT / 'offline_fixture_checks.json')['exit_code'] == 0
        config = read(OUT / 'execution_config.json')
        validate_jobs(jl(OUT / 'jobs_frozen.jsonl'), config)
        auth = read(OUT / 'execution_authorization.json')
        assert auth['enabled'] and auth['max_model_calls'] == 24 and auth['T2_authorized'] is False
        identity = read(OUT / 'model_identity_frozen.json')
        for asset in identity['assets']:
            p = ROOT / asset['path']
            assert p.stat().st_size == asset['bytes'] and sha(p) == asset['sha256']
        store = ROOT / '.local-models/oracle4b_24'
        assert sha(store / 'manifests/registry.ollama.ai/library/qwen3/4b') == config['model_digest']
        exe = ROOT / '.local-runtimes/ollama-0.40.22/ollama.exe'
        assert sha(exe) == identity['runtime_executable_sha256']
        info = read(OUT / 'model_show_frozen.json')
        with socket.socket() as sock:
            sock.bind(('127.0.0.1', PORT))
        with (OUT / 'supervisor.lock').open('x') as stream:
            stream.write(str(os.getpid()))
        locked = True
        env = os.environ.copy()
        (OUT / 'runtime_tmp').mkdir(exist_ok=True)
        env.update(OLLAMA_HOST=f'127.0.0.1:{PORT}', OLLAMA_NO_CLOUD='true', OLLAMA_MODELS=str(store),
                   OLLAMA_CONTEXT_LENGTH='16384', OLLAMA_NUM_PARALLEL='1', OLLAMA_MAX_LOADED_MODELS='1',
                   OLLAMA_TMPDIR=str(OUT / 'runtime_tmp'))
        with (OUT / 'service_stdout.log').open('ab') as stdout, (OUT / 'service_stderr.log').open('ab') as stderr:
            service = subprocess.Popen([str(exe), 'serve'], cwd=ROOT, env=env, stdin=subprocess.DEVNULL,
                stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW)
        save('launch_receipt.json', dict(supervisor_pid=os.getpid(), service_pid=service.pid, started_at=stamp(),
                                         scope='T3_ONLY24', other_queues_started=False, service_sha256=sha(exe)))
        progress(status='runtime_starting', service_stopped=False, note='Only metadata checks; no generation warmup')
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        requests = []
        def local(path, payload=None):
            assert path in ('/api/version', '/api/tags', '/api/show')
            requests.append(dict(path=path, at=stamp(), generation=False))
            req = urllib.request.Request(f'http://127.0.0.1:{PORT}' + path,
                data=None if payload is None else json.dumps(payload).encode(), headers={'Content-Type': 'application/json'})
            value = json.load(opener.open(req, timeout=10))
            save('runtime_metadata_' + path.rsplit('/', 1)[1] + '.json', value)
            return value
        for _ in range(100):
            assert service.poll() is None, 'Owned runtime exited before metadata verification'
            try:
                version = local('/api/version')
                break
            except (OSError, ValueError):
                time.sleep(.3)
        else:
            raise RuntimeError('Runtime startup metadata timeout')
        assert version['version'] == '0.40.22'
        tag = next(m for m in local('/api/tags')['models'] if m['name'] == 'qwen3:4b')
        assert tag['digest'] == config['model_digest']
        show = local('/api/show', dict(model='qwen3:4b'))
        normalized = lambda text: sorted(' '.join(s.split()) for s in text.splitlines() if s.strip())
        assert show['template'] == info['show']['template']
        assert normalized(show['parameters']) == normalized(info['show']['parameters'])
        assert show['details']['quantization_level'] == 'Q4_K_M'
        assert show['model_info']['general.finetune'] == 'Thinking' and str(show['model_info']['general.version']) == '2507'
        save('runtime_preflight.json', dict(version=version, model_digest=tag['digest'], quantization='Q4_K_M',
            template_match=True, parameters_match=True, metadata_requests=requests, generation_calls=0,
            original_payloads_unchanged=True, keep_alive='30m', serial=True, CPU_threads=8, GPU=0))
        with (OUT / 'worker_stdout.log').open('ab') as stdout, (OUT / 'worker_stderr.log').open('ab') as stderr:
            worker = subprocess.Popen([sys.executable, '-B', '-X', 'utf8', str(ROOT / 'scripts/run_contribution4b_t3_worker24.py')],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, creationflags=subprocess.CREATE_NO_WINDOW)
            save('active_worker.json', dict(pid=worker.pid, started_at=stamp()))
            code = worker.wait()
        save('worker_exit.json', dict(pid=worker.pid, exit_code=code, exited_at=stamp()))
        complete = code == 0 and (OUT / 'collection_complete.json').exists()
        assert complete, 'T3 worker stopped; inspect pending/received, never replay automatically'
    except Exception as exc:
        save('supervisor_stop.json', dict(error=str(exc), type=type(exc).__name__, at=stamp(), retry=False))
        progress(status='stopped', note=str(exc))
        raise
    finally:
        try:
            if worker is not None and worker.poll() is None:
                worker.terminate()
                worker.wait(timeout=15)
                save('worker_exit.json', dict(pid=worker.pid, exit_code=worker.returncode, terminated=True, at=stamp()))
        finally:
            stopped = service is None
            kill_code = None
            if service is not None:
                try:
                    kill = subprocess.run([str(Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'System32/taskkill.exe'),
                        '/PID', str(service.pid), '/T', '/F'], capture_output=True)
                    kill_code = kill.returncode
                    try:
                        service.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        service.terminate()
                        service.wait(timeout=15)
                finally:
                    stopped = service.poll() is not None
            close_authorization('T3 collection complete' if complete else 'T3 stopped or preflight failed')
            save('runtime_shutdown.json', dict(stopped=stopped, owned_service_pid=service.pid if service else None,
                service_returncode=service.returncode if service else None, taskkill_returncode=kill_code,
                at=stamp(), other_services_untouched=True))
            if locked:
                (OUT / 'supervisor.lock').unlink(missing_ok=True)
            save('analysis_hold.json', dict(analysis_authorized=False, automatic_analysis=False, T2_authorized=False,
                collection_complete=complete, await_user_completion_feedback=True, at=stamp(),
                contribution_table_use='Do not infer actual table use from the instruction alone'))
            progress(status='collected_service_stopped' if complete else 'stopped', service_stopped=stopped, current_job=None)


if __name__ == '__main__':
    try:
        main()
    except BaseException as exc:
        close_authorization('Supervisor failure: ' + str(exc))
        save('supervisor_failure.json', dict(error=str(exc), at=stamp(), automatic_retry=False))
        raise
