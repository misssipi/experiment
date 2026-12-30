"""Stop only the recorded local Thinking pipeline tree; preserve pending files."""
import ctypes,json,time,urllib.request
from ctypes import wintypes as W
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/lightweight_thinking_v1'
class Entry(ctypes.Structure):
    _fields_=[('size',W.DWORD),('usage',W.DWORD),('pid',W.DWORD),('heap',ctypes.c_size_t),('module',W.DWORD),('threads',W.DWORD),('parent',W.DWORD),('priority',W.LONG),('flags',W.DWORD),('exe',W.WCHAR*260)]
def main():
    (OUT/'pause.requested').write_text(datetime.now(timezone.utc).isoformat(),encoding='utf-8')
    (OUT/'monitor.stop').touch()
    k=ctypes.WinDLL('kernel32',use_last_error=True)
    k.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];k.CreateToolhelp32Snapshot.restype=W.HANDLE
    k.Process32FirstW.argtypes=[W.HANDLE,ctypes.POINTER(Entry)];k.Process32NextW.argtypes=[W.HANDLE,ctypes.POINTER(Entry)]
    k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
    k.TerminateProcess.argtypes=[W.HANDLE,W.UINT];k.CloseHandle.argtypes=[W.HANDLE]
    snap=k.CreateToolhelp32Snapshot(2,0);e=Entry();e.size=ctypes.sizeof(e);rows={}
    try:
        ok=k.Process32FirstW(snap,ctypes.byref(e))
        while ok:
            rows[e.pid]={'parent':e.parent,'exe':e.exe};ok=k.Process32NextW(snap,ctypes.byref(e))
    finally:k.CloseHandle(snap)
    parent=int((OUT/'pipeline_resume.pid').read_text().strip());targets=[]
    if parent in rows:
        assert rows[parent]['exe'].lower()=='python.exe','Recorded PID is not Python; refuse'
        targets=[parent]
        while True:
            children=[pid for pid,r in rows.items() if r['parent'] in targets and pid not in targets]
            if not children:break
            targets+=children
        assert all(rows[p]['exe'].lower() in ('python.exe','conhost.exe') for p in targets),str({p:rows[p] for p in targets})
    stopped=[]
    for pid in targets:
        handle=k.OpenProcess(1,False,pid)
        if not handle:raise ctypes.WinError(ctypes.get_last_error())
        try:
            if not k.TerminateProcess(handle,0):raise ctypes.WinError(ctypes.get_last_error())
            stopped.append(pid)
        finally:k.CloseHandle(handle)
    time.sleep(2)
    pending=[]
    for p in (OUT/'raw').rglob('*.json'):
        r=json.loads(p.read_text(encoding='utf-8'))
        if r['status']!='received':pending.append({'file':str(p.relative_to(ROOT)),'job_id':r['job_id'],'status':r['status'],'started_at':r.get('started_at')})
    receipt={'timestamp':datetime.now(timezone.utc).isoformat(),'user_requested_pause':True,'terminated_pipeline_pids':stopped,'unfinished_records_preserved':pending,'paid_api_calls':0,'balance_calls':0,'unknown_unreturned_tokens':'not observed; do not count as zero'}
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        req=urllib.request.Request('http://127.0.0.1:11435/api/generate',data=json.dumps({'model':'qwen3:4b','keep_alive':0}).encode(),headers={'Content-Type':'application/json'})
        receipt['unload_result']=json.load(opener.open(req,timeout=30))
        receipt['resident_after']=json.load(opener.open('http://127.0.0.1:11435/api/ps',timeout=10))
    except Exception as exc:receipt['unload_error']=str(exc)
    name='pause_receipt_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.json'
    (OUT/name).write_text(json.dumps(receipt,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
