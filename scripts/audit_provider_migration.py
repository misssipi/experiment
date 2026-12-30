"""Offline post-pause integrity check. Never invokes model or account APIs."""
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import preflight, sha, read, rows, folder

def main():
    pause=read('results/formal_v1_pause_20261214/pause_audit.json')
    for path,h in pause['raw_sha256'].items():
        if sha(path)!=h:raise ValueError('Original experiment artifact changed: '+path)
        snapshot=ROOT/'results/formal_v1_pause_20261214/raw_snapshot'/Path(path).name
        if hashlib.sha256(snapshot.read_bytes()).hexdigest()!=h:raise ValueError('Snapshot hash mismatch')
    freeze=read('data/benchmark_v1/freeze_manifest.json');verified={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[group].items():
            if sha(path)!=h:raise ValueError('Benchmark v1.0 changed: '+path)
            verified[path]=h
    for scope in ('compat','formal'):
        preflight(scope)
        if read(folder(scope)/'approval.json')['enabled']:raise ValueError('Migration calls unexpectedly enabled')
    dbpath=(ROOT/'results/formal_v05_raw/calls.sqlite3').resolve().as_uri()+'?mode=ro'
    with closing(sqlite3.connect(dbpath,uri=True))as db:
        if db.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('Original ledger integrity')
        attempts=db.execute('select count(*)from calls').fetchone()[0]
        pending=db.execute("select count(*)from calls where status='pending'").fetchone()[0]
    if attempts!=209 or pending:raise ValueError('Ledger advanced/unresolved after pause')
    # Probe the exact private-file read boundary in a separate Python process.
    code="from src.inference_guard import install\ninstall()\ntry:\n open('data/private_gold/benchmark_v1/answers.jsonl','rb')\nexcept PermissionError:\n print('private_read_denied')\nelse:\n raise SystemExit('private file unexpectedly readable')"
    probe=subprocess.run([sys.executable,'-X','utf8','-c',code],cwd=ROOT,capture_output=True,text=True)
    if probe.returncode or probe.stdout.strip()!='private_read_denied':raise ValueError('Inference private-file guard failed')
    # Secret comparison stays in memory; never output the values or dotenv contents.
    secrets=[]
    for name in ('.env','.env.deepseek'):
        path=ROOT/name
        if path.exists():
            for line in path.read_text(encoding='utf-8-sig').splitlines():
                k,sep,v=line.strip().partition('=')
                if sep and k in ('LLM_API_KEY','DEEPSEEK_API_KEY'):
                    value=v.strip().strip('"').strip("'")
                    if len(value)>=12:secrets.append(value)
    candidates=[]
    for name in ('configs/formal_v1_provider_v2','configs/deepseek_official_compat_v1','results/provider_migration_preflight'):
        candidates.extend(p for p in (ROOT/name).rglob('*')if p.is_file()and p.suffix in ('.json','.jsonl','.txt'))
    candidates.extend(ROOT/name for name in ('src/provider_migration_client.py','scripts/run_provider_migration.py',
        'scripts/prepare_provider_migration.py','scripts/analyze_deepseek_official_compat.py','scripts/assemble_provider_v2_results.py',
        'docs/deepseek_provider_migration.md','docs/provider_migration_budget.md','docs/provider_migration_resume.md'))
    for path in candidates:
        text=path.read_text(encoding='utf-8')
        if any(secret in text for secret in secrets):raise ValueError('Configured credential detected in export; stop without printing it')
    ignored=(ROOT/'.gitignore').read_text(encoding='utf-8').splitlines()
    if '.env'not in ignored or '.env.deepseek'not in ignored:raise ValueError('Local credential file ignore missing')
    official_attempts=list((ROOT/'results/deepseek_official_compat_v1_raw').rglob('attempt-*.json'))if (ROOT/'results/deepseek_official_compat_v1_raw').exists()else []
    if official_attempts:raise ValueError('Unexpected official API evidence during unauthorized preparation')
    report=dict(status='paused_integrity_verified',original_attempts=attempts,original_saved_responses=len(rows('results/formal_v05_raw/predictions.jsonl')),
        pending=pending,original_artifact_hashes_verified=len(pause['raw_sha256']),benchmark_unique_frozen_paths_verified=len(verified),
        original_snapshot_matches=True,original_ledger_integrity='ok',old_approval_enabled=False,new_approvals_enabled=False,
        new_official_api_attempts=0,private_file_guard_denied_read=True,private_guard_is_not_OS_sandbox=True,
        configured_credential_detected_in_exports=False,secret_values_printed=False,credential_files_ignored=True,
        formal_plan_sha256=sha(folder('formal')/'plan.json'),compat_plan_sha256=sha(folder('compat')/'plan.json'))
    target=ROOT/'results/provider_migration_preflight/integrity_receipt.json';target.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report,indent=2))

if __name__=='__main__':main()
