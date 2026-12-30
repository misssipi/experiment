"""Record current user approval, validate offline fixtures, detach supervisor."""
import os,sys,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    out=ROOT/'results/coverage_fewshot_v1/execution96';out.mkdir(exist_ok=True)
    assert not (out/'launch_receipt.json').exists(),'Existing execution; inspect only'
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_coverage_execution.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    (out/'offline_fixture_results.txt').write_text(result.stdout+result.stderr,encoding='utf8')
    (out/'offline_fixture_checks.json').write_text(json.dumps(dict(tests=8,exit_code=result.returncode,model_generations=0))+'\n',encoding='utf8');assert result.returncode==0,result.stderr
    heading='# coverage_fewshot_v1 96-CALL EXECUTION AUTHORIZED'
    block=heading+'\n\n最新授权docs/USER_COVERAGE_EXECUTION_DIRECTIVE_20261222.md：用户明确确认原冻结96次本地预实验立即执行，不重复申请。候选文件保留，独立执行授权位于results/coverage_fewshot_v1/execution96。进度与raw pending/received为准，不提前称完成。\n\n原24题/144库/G0—G3/payload/17-6-1分层与评价不变。无修复重试、不自动重放；96齐全且worker退出、服务关闭后独立评分。原384、4B、64控制及旧付费队列仍关闭。\n'
    for name,prepend in [('docs/PROJECT_STATE.md',True),('AGENTS.md',True),('docs/DECISIONS.md',False),('docs/EXPERIMENT_LOG.md',False)]:
        p=ROOT/name;text=p.read_text(encoding='utf8')
        if heading not in text:p.write_text(block+'\n---\n\n'+text if prepend else text+'\n\n'+block,encoding='utf8')
    with (out/'supervisor_stdout.log').open('ab') as stdout,(out/'supervisor_stderr.log').open('ab') as stderr:
        process=subprocess.Popen([sys.executable,'-X','utf8',str(ROOT/'scripts/supervise_coverage_pilot.py'),'--run'],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
    (out/'supervisor_start.json').write_text(json.dumps(dict(pid=process.pid,command='supervise_coverage_pilot.py --run',scope=96))+'\n',encoding='utf8')
    print(json.dumps(dict(supervisor_pid=process.pid,offline_tests=8,scope_calls=96)),flush=True)
if __name__=='__main__':main()
