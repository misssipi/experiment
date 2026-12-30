"""Preserve failed interface probe, freeze a narrow adapter, then recheck."""
import json, shutil, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_atomic_knowledge import OUT,read,dump,sha,prepare
from src.atomic_rule_adapter import retrieve
import src.atomic_rule_knowledge as core
if __name__=='__main__':
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Sealed')
    if not (OUT/'interface_adapter_freeze.json').exists():
        freeze=read(OUT/'knowledge_freeze_manifest.json')
        generated=[p for p in OUT.iterdir() if p.is_file() and p.name not in freeze['files'] and p.name not in ('knowledge_freeze_manifest.json','historical_hashes_before.json')]
        target=OUT/'interface_probe0';target.mkdir(exist_ok=True)
        for p in generated:shutil.copyfile(p,target/p.name)
        dump('interface_adapter_freeze.json',dict(change='Only adjacent identical constraint sentences collapsed, plus whitespace; discovered after public-panel probe, before revised retrieval. No knowledge or source clause edits.',original_probe='interface_probe0/retrieval_choices24.jsonl',original_abstentions=24,knowledge_sha256=sha(OUT/'knowledge_bank16.jsonl'),contracts_sha256=sha(OUT/'public_contracts60.jsonl'),adapter_sha256=sha(ROOT/'src/atomic_rule_adapter.py'),wrapper_sha256=sha(Path(__file__))))
    core.retrieve=retrieve
    prepare()
