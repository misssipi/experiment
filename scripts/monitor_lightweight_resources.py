"""Read-only Windows process sampling for local Ollama, no WMI or credentials."""
import ctypes,json,time
from ctypes import wintypes as W
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_screening_v1'
K=ctypes.WinDLL('kernel32',use_last_error=True)
K.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];K.OpenProcess.restype=W.HANDLE
K.CloseHandle.argtypes=[W.HANDLE]
K.QueryFullProcessImageNameW.argtypes=[W.HANDLE,W.DWORD,W.LPWSTR,ctypes.POINTER(W.DWORD)]
class Counters(ctypes.Structure):
    _fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(k,ctypes.c_size_t) for k in ('peak_rss','rss','p1','p2','p3','p4','pagefile','peak_pagefile','private')]
K.K32GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.POINTER(Counters),W.DWORD]
def sample():
    pids=(W.DWORD*4096)();count=W.DWORD()
    if not K.K32EnumProcesses(pids,ctypes.sizeof(pids),ctypes.byref(count)):raise OSError('EnumProcesses')
    result=[]
    for pid in list(pids)[:count.value//ctypes.sizeof(W.DWORD)]:
        handle=K.OpenProcess(0x1010,False,pid)
        if not handle:continue
        try:
            buf=ctypes.create_unicode_buffer(2048);size=W.DWORD(2048)
            if not K.QueryFullProcessImageNameW(handle,0,buf,ctypes.byref(size)):continue
            name=Path(buf.value).name
            if 'ollama' not in name.lower() and 'llama' not in name.lower():continue
            counters=Counters();counters.cb=ctypes.sizeof(counters)
            if K.K32GetProcessMemoryInfo(handle,ctypes.byref(counters),counters.cb):
                result.append({'pid':pid,'name':name,'rss_bytes':counters.rss,'private_bytes':counters.private,'process_lifetime_peak_rss_bytes':counters.peak_rss})
        finally:K.CloseHandle(handle)
    return {'unix_time':time.time(),'timestamp':datetime.now(timezone.utc).isoformat(),'processes':result,'sum_rss_bytes':sum(x['rss_bytes'] for x in result),'sum_private_bytes':sum(x['private_bytes'] for x in result)}
def main():
    print(json.dumps(sample()),flush=True)
    with (OUT/'resource_samples.jsonl').open('a',encoding='utf-8') as f:
        while not (OUT/'monitor.stop').exists():
            f.write(json.dumps(sample())+'\n');f.flush();time.sleep(.5)
if __name__=='__main__':main()
