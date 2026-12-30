"""Wait for the owned supervisor, then seal stable completed results. No API."""
import os,sys,time,json,hashlib,subprocess,ctypes
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.coverage_execution_common import OUT,PLAN,read,sha,save,stamp,require_analysis_complete_gate
def alive(pid):
    api=ctypes.windll.kernel32;api.OpenProcess.argtypes=[ctypes.c_uint32,ctypes.c_int,ctypes.c_uint32];api.OpenProcess.restype=ctypes.c_void_p
    api.GetExitCodeProcess.argtypes=[ctypes.c_void_p,ctypes.POINTER(ctypes.c_uint32)];api.CloseHandle.argtypes=[ctypes.c_void_p]
    handle=api.OpenProcess(0x1000,False,pid)
    if not handle:return False
    value=ctypes.c_uint32();ok=api.GetExitCodeProcess(handle,ctypes.byref(value));api.CloseHandle(handle)
    return bool(ok and value.value==259)
def main():
    if '--launch' in sys.argv:
        assert not (OUT/'closeout_watcher_start.json').exists()
        with (OUT/'closeout_watcher_stdout.log').open('ab') as stdout,(OUT/'closeout_watcher_stderr.log').open('ab') as stderr:
            p=subprocess.Popen([sys.executable,'-X','utf8',str(Path(__file__))],cwd=ROOT,stdin=subprocess.DEVNULL,stdout=stdout,stderr=stderr,creationflags=subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP)
        save('closeout_watcher_start.json',dict(pid=p.pid,started_at=stamp(),source_sha256=sha(Path(__file__)),model_calls=0));print(p.pid);return
    owner=read(OUT/'supervisor_start.json')['pid']
    while alive(owner):time.sleep(5)
    if not (OUT/'analysis_completion.json').exists():
        save('offline_closeout_notice.json',dict(status='collection_or_analysis_incomplete',at=stamp(),instruction='Inspect supervisor/worker/analysis logs; no automatic model replay',model_calls_added=0));return
    require_analysis_complete_gate();completion=read(OUT/'analysis_completion.json')
    assert all(sha(ROOT/p)==h for p,h in completion['all_raw_hashes'].items())
    before=read(PLAN/'history_preservation_before.json');assert all(sha(ROOT/p)==h for p,h in before.items())
    p=ROOT/'docs/NOVELTY_STATUS.md';text=p.read_text(encoding='utf8');heading='# coverage_fewshot_v1 96-CALL RESULTS / NO AUTOMATIC NEXT STAGE'
    if heading not in text:p.write_text(text+'\n\n'+heading+'\n\n96/96 local responses scored after worker exit and owned service shutdown. See results/coverage_fewshot_v1/execution96/research_decision.md. Shared-template developmental results and coverage associations do not prove originality, causal mechanism or independent generalization. No 384/4B/64-control expansion. Error fingerprints remain hypotheses pending semantic evidence review.\n',encoding='utf8')
    save('closeout_receipt.json',dict(completed_at=stamp(),received=96,source_sha256=sha(Path(__file__)),historical_paths_unchanged=len(before),model_calls_added=0,services_stopped=read(OUT/'runtime_shutdown.json')['stopped'],no_next_stage=True))
    # analysis_result_manifest is an analysis-time snapshot; stdout can still
    # flush afterwards. This final manifest is taken after its process has exited.
    excluded={'final_result_manifest.json','closeout_watcher_stdout.log','closeout_watcher_stderr.log'}
    save('final_result_manifest.json',dict(created_at=stamp(),snapshot_note='Stable after supervisor/analysis exit; analysis-time stdout snapshot may differ',files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name not in excluded and p.suffix not in ('.tmp','.lock')},all_raw_hashes=completion['all_raw_hashes'],history_unchanged=len(before)))
if __name__=='__main__':main()
