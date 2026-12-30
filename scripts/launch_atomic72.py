"""Explicitly authorized 72 fresh attempts; launch and return, no analysis."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.atomic_execution_common import OUT,PLAN,read,jl,sha,save,stamp,verify_candidate,progress
def main():
    OUT.mkdir(exist_ok=True)
    assert not any((OUT/n).exists() for n in ('supervisor_start.json','launch_receipt.json','worker.lock','supervisor.lock')),'No replay'
    assert not (OUT/'raw').exists() or not list((OUT/'raw').glob('*.json'))
    verify_candidate()
    protected=read(PLAN/'preservation_before.json')
    assert all(sha(ROOT/p)==h for p,h in protected.items()),'Historical drift before launch'
    save('history_preservation_prelaunch.json',dict(protected_paths=len(protected),all_hashes_match=True,checked_at=stamp()))
    test=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_atomic_execution72.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    (OUT/'offline_fixture_results.txt').write_text(test.stdout+test.stderr,encoding='utf8');save('offline_fixture_checks.json',dict(exit_code=test.returncode,mock_transport=True,model_calls=0));assert test.returncode==0,test.stderr
    for src,dest in [('jobs_frozen_disabled72.jsonl','jobs_frozen.jsonl'),('public_targets.jsonl','public_targets.jsonl'),('input_token_measurements72.jsonl','input_token_measurements.jsonl'),('evaluation_protocol_frozen.json','evaluation_protocol_frozen.json'),('analysis_strata_frozen.json','analysis_strata_frozen.json')]:
        (OUT/dest).write_bytes((PLAN/src).read_bytes())
    cfg=read(PLAN/'experiment_config_disabled.json');cfg.update(enabled=True,readiness=True,execution_authorized=True,approval='USER_EXPLICIT_20261224_72_CALLS',interim_analysis=False,automatic_analysis=False)
    save('execution_config.json',cfg)
    directive=ROOT/'docs/USER_ATOMIC_EXECUTION_DIRECTIVE_20261224.md'
    worker=[OUT/n for n in ('jobs_frozen.jsonl','public_targets.jsonl','input_token_measurements.jsonl','execution_config.json')]+[ROOT/n for n in ('scripts/run_atomic_worker72.py','scripts/atomic_execution_common.py','scripts/coverage_execution_common.py','src/answer_protocol.py')]
    analysis=worker+[OUT/'evaluation_protocol_frozen.json',OUT/'analysis_strata_frozen.json',ROOT/'scripts/supervise_atomic72.py',ROOT/'scripts/launch_atomic72.py',ROOT/'tests/test_atomic_execution72.py',directive]
    # Reference byte hash only: no target answer parsing during preparation/collection.
    ref=ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl';assert ref.exists()
    save('execution_seal.json',dict(sealed_at=stamp(),active_calls=72,parent_candidate_sha256=sha(PLAN/'candidate_manifest.json'),worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in worker},analysis_input_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in analysis+[ref]},target_gold_parsed=False,directive_sha256=sha(directive),automatic_analysis=False))
    save('execution_authorization.json',dict(enabled=True,max_model_calls=72,recorded_at=stamp(),directive=directive.relative_to(ROOT).as_posix(),automatic_retry=False,automatic_replay=False,automatic_analysis=False,other_queues_enabled=False))
    agent=ROOT/'AGENTS.md';old=agent.read_bytes();(OUT/'AGENTS_before_launch.md').write_bytes(old)
    block='# atomic_rule_knowledge_v11 AUTHORIZED72 / COLLECTION ONLY\n\n最新明确授权docs/USER_ATOMIC_EXECUTION_DIRECTIVE_20261224.md。exclusive两字段有限修订，原版/hash保留，仅2份M payload变化，70份不变。原24题、B0/B1/M、seed20261216、模型/采样/顺序与工程门不变；保留独裁者4题弃配。12个实际检索单元有限LLM辅助检查非独立人工。独立执行results/atomic_rule_knowledge_v11/execution72；以raw pending/received及PROGRESS.md为准。仅72新调用，无重试/重放/生成warmup/中途Gold评分；完成后关闭服务及授权，等待用户报告指令再分析all24/enhanced20/abstain4，不将弃配响应差异归因知识。启动后Codex结束本轮，旧144、384、4B、64及付费队列不启动。\n\n---\n\n'
    agent.write_bytes(block.encode('utf8')+old)
    progress(status='launching',note='72 fresh requests only; stop after launch; await report directive after collection')
    with (OUT/'supervisor_stdout.log').open('ab') as stdout,(OUT/'supervisor_stderr.log').open('ab') as stderr:
        process=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/supervise_atomic72.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json',dict(pid=process.pid,started_at=stamp(),scope_calls=72))
    print(json.dumps(dict(supervisor_pid=process.pid,planned_calls=72,progress=(OUT/'PROGRESS.md').as_posix())))
if __name__=='__main__':main()
