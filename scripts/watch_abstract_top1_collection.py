"""Wait for owned-service shutdown, then offline scoring only; never inference."""
import subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_execution_common import OUT,read,save,stamp,sha,progress
def main():
    program=ROOT/'scripts/analyze_abstract_top1_execution.py'
    save('analysis_preparation_manifest.json',dict(at=stamp(),program=program.relative_to(ROOT).as_posix(),sha256=sha(program),new_model_calls=0,
        endpoint='Unchanged frozen all24 paired accuracy, protocol, efficiency; full symmetric source/target evidence before manual review'))
    expected=sha(program)
    while True:
        if (OUT/'supervisor_failure.json').exists() or (OUT/'supervisor_stop.json').exists():
            save('analysis_wait_exit.json',dict(at=stamp(),reason='Collection stopped; no scoring or additional inference'));return
        if (OUT/'runtime_shutdown.json').exists() and (OUT/'worker_exit.json').exists() and not read(OUT/'execution_authorization.json')['enabled']:
            break
        time.sleep(5)
    assert read(OUT/'runtime_shutdown.json')['stopped'] and read(OUT/'worker_exit.json')['exit_code']==0
    assert sha(program)==expected
    with (OUT/'analysis_stdout.log').open('ab') as stdout,(OUT/'analysis_stderr.log').open('ab') as stderr:
        result=subprocess.run([sys.executable,'-X','utf8',str(program)],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW)
    save('automatic_scoring_exit.json',dict(at=stamp(),exit_code=result.returncode,new_model_calls=0,semantic_review='PENDING_FULL_TEXT_REVIEW'))
    progress(status='scored_pending_semantic_review' if result.returncode==0 else 'analysis_failed_service_stopped',service_stopped=True,
             note='48次采集结束，专属服务与授权关闭。自动评分结束；完整Thinking对称语义审查及最终研究报告尚待完成。')
if __name__=='__main__':main()
