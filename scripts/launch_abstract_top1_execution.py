"""Current explicit authorization, unchanged frozen48 payloads, owned runtime."""
import json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_execution_common import OUT,PLAN,METHODS,read,jl,sha,save,stamp,verify_candidate,progress
def main():
    OUT.mkdir(exist_ok=True)
    assert not (OUT/'supervisor_start.json').exists() and not (OUT/'launch_receipt.json').exists(),'Existing execution; do not replay'
    assert not (OUT/'raw').exists() or not list((OUT/'raw').glob('*.json'))
    m=verify_candidate();progress(status='offline_preflight')
    t=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_abstract_top1_execution.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'offline_fixture_results.txt').write_text(t.stdout+t.stderr,encoding='utf-8')
    save('offline_fixture_checks.json',dict(tests=4,exit_code=t.returncode,model_calls=0,mock_transport=True));assert t.returncode==0,t.stderr
    for src,dest in [('jobs_top1_frozen_disabled48.jsonl','jobs_frozen.jsonl'),('public_targets24_unchanged.jsonl','public_targets.jsonl'),('static_input_tokens48.jsonl','input_token_measurements.jsonl'),('evaluation_protocol_frozen.json','evaluation_protocol_frozen.json')]:
        (OUT/dest).write_bytes((PLAN/src).read_bytes())
    cfg=read(PLAN/'experiment_config_disabled.json');cfg.update(enabled=True,readiness=True,execution_authorized=True,approval='USER_EXPLICIT48_TOP1_PAIRED_CALLS',
         version='abstract-v11-top1-execution48',cache_policy='Same30m keep_alive and serial order in both arms; no flush or saved-response reuse',interim_analysis=False)
    save('execution_config.json',cfg)
    directive=ROOT/'docs/USER_ABSTRACT_TOP1_EXECUTION_DIRECTIVE_20261223.md';assert directive.exists()
    protected=dict(read(PLAN/'preservation_before.json'));protected.update(m['files']);protected[(PLAN/'candidate_manifest.json').relative_to(ROOT).as_posix()]=sha(PLAN/'candidate_manifest.json')
    assert all(sha(ROOT/p)==h for p,h in protected.items()),'Historical drift'
    save('history_preservation_before.json',protected)
    worker=[OUT/p for p in ('jobs_frozen.jsonl','public_targets.jsonl','input_token_measurements.jsonl','execution_config.json')]+[ROOT/'scripts'/p for p in ('run_abstract_top1_worker.py','abstract_execution_common.py','coverage_execution_common.py')]+[ROOT/'src/answer_protocol.py']
    # Target reference is bound by prior sealed hash; no Gold parsing before collection.
    analysis=worker+[OUT/'evaluation_protocol_frozen.json',ROOT/'scripts/supervise_abstract_top1.py',ROOT/'scripts/launch_abstract_top1_execution.py',ROOT/'tests/test_abstract_top1_execution.py',directive]
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in analysis}
    ref=m['target_reference_binding'];assert sha(ROOT/ref['path'])==ref['sha256'];hashes[ref['path']]=ref['sha256']
    save('execution_seal.json',dict(sealed_at=stamp(),active_calls=48,parent_candidate_sha256=sha(PLAN/'candidate_manifest.json'),
         worker_guard_hashes={p.relative_to(ROOT).as_posix():sha(p) for p in worker},analysis_input_hashes=hashes,payloads_unchanged=True,target_gold_parsed=False,
         evaluation_frozen_sha256=sha(OUT/'evaluation_protocol_frozen.json'),directive_sha256=sha(directive)))
    save('execution_authorization.json',dict(enabled=True,max_model_calls=48,methods=list(METHODS),examples_per_arm=1,recorded_at=stamp(),
         directive=directive.relative_to(ROOT).as_posix(),automatic_retries=0,automatic_replay=False,other_two_example48_enabled=False,
         remaining_anchor144_enabled=False,original384_enabled=False,fourB_enabled=False,accounting64_enabled=False,paid_enabled=False))
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    block='# abstract_fewshot_v11 TOP1 EXECUTION AUTHORIZED48\n\n最新用户授权docs/USER_ABSTRACT_TOP1_EXECUTION_DIRECTIVE_20261223.md。仅冻结Top-1两组48次，24T3/每组1例/共同seed20261216/原平衡顺序/原模型及采样不变。候选保持原样禁用，独立执行授权在results/abstract_fewshot_v11/execution48。实时PROGRESS.md及execution_progress.json，以raw pending/received为准。无生成warmup、重试、重放或中途Gold评分；48齐全且worker退出、服务关闭后评分和对称全文审查，Unknown与未暴露复制NA保留。不以删除数值/编号证明干扰已解决。其余旧48、锚定144、384、4B、64与付费队列关闭。\n'
    for name,pre in [('AGENTS.md',True),('docs/PROJECT_STATE.md',True),('docs/EXPERIMENT_LOG.md',False),('docs/DECISIONS.md',False)]:
        p=ROOT/name;data=p.read_bytes();(archive/p.name).write_bytes(data);text=data.decode('utf-8')
        p.write_text(block+'\n---\n\n'+text if pre else text+'\n\n---\n\n'+block,encoding='utf-8')
    progress(status='launching',note='仅本轮48次；核验专属运行时，不进行额外生成。')
    with (OUT/'supervisor_stdout.log').open('ab') as stdout,(OUT/'supervisor_stderr.log').open('ab') as stderr:
        process=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/supervise_abstract_top1.py')],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,
                  creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
    save('supervisor_start.json',dict(pid=process.pid,started_at=stamp(),scope_calls=48))
    print(json.dumps(dict(supervisor_pid=process.pid,calls=48,progress=(OUT/'PROGRESS.md').as_posix())))
if __name__=='__main__':main()
