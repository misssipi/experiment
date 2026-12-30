"""Read-only5-second samples of the owned service process tree; no model calls."""
import ctypes
from ctypes import wintypes as W

K=ctypes.WinDLL('kernel32',use_last_error=True)
class ProcessEntry(ctypes.Structure):
    _fields_=[('size',W.DWORD),('usage',W.DWORD),('pid',W.DWORD),('heap',ctypes.c_size_t),
        ('module',W.DWORD),('threads',W.DWORD),('parent_pid',W.DWORD),('base_priority',W.LONG),
        ('flags',W.DWORD),('image',W.WCHAR*260)]
class Counters(ctypes.Structure):
    _fields_=[('cb',W.DWORD),('faults',W.DWORD)]+[(k,ctypes.c_size_t) for k in ('peak_rss','rss','p1','p2','p3','p4','pagefile','peak_pagefile','private')]
class MemoryStatus(ctypes.Structure):
    _fields_=[('length',W.DWORD),('load',W.DWORD)]+[(name,ctypes.c_ulonglong) for name in ('total','available','pagefile','available_pagefile','virtual','available_virtual','extended')]
K.CreateToolhelp32Snapshot.argtypes=[W.DWORD,W.DWORD];K.CreateToolhelp32Snapshot.restype=W.HANDLE
K.Process32FirstW.argtypes=[W.HANDLE,ctypes.POINTER(ProcessEntry)]
K.Process32NextW.argtypes=[W.HANDLE,ctypes.POINTER(ProcessEntry)]
K.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];K.OpenProcess.restype=W.HANDLE
K.CloseHandle.argtypes=[W.HANDLE]
K.K32GetProcessMemoryInfo.argtypes=[W.HANDLE,ctypes.POINTER(Counters),W.DWORD]


def sample(root_pid):
    snapshot=K.CreateToolhelp32Snapshot(2,0)
    if snapshot==ctypes.c_void_p(-1).value:raise OSError('Process snapshot unavailable')
    tree={}
    try:
        entry=ProcessEntry();entry.size=ctypes.sizeof(entry)
        valid=K.Process32FirstW(snapshot,ctypes.byref(entry))
        while valid:
            tree[entry.pid]=(entry.parent_pid,entry.image)
            valid=K.Process32NextW(snapshot,ctypes.byref(entry))
    finally:K.CloseHandle(snapshot)
    owned={root_pid}
    for _ in range(len(tree)):
        children={pid for pid,(parent,_) in tree.items() if parent in owned}
        if children<=owned:break
        owned|=children
    observations=[];missing=[]
    for pid in sorted(owned):
        if pid not in tree:missing.append(pid);continue
        handle=K.OpenProcess(0x1010,False,pid)
        if not handle:missing.append(pid);continue
        try:
            value=Counters();value.cb=ctypes.sizeof(value)
            if K.K32GetProcessMemoryInfo(handle,ctypes.byref(value),value.cb):
                observations.append(dict(pid=pid,image=tree[pid][1],rss_bytes=value.rss,private_bytes=value.private,lifetime_peak_rss_bytes=value.peak_rss))
            else:missing.append(pid)
        finally:K.CloseHandle(handle)
    mem=MemoryStatus();mem.length=ctypes.sizeof(mem)
    ok=K.GlobalMemoryStatusEx(ctypes.byref(mem))
    return dict(owned_root_pid=root_pid,owned_pids=sorted(owned),processes=observations,unobserved_pids=missing,
        owned_sum_rss_bytes=sum(p['rss_bytes'] for p in observations) if not missing else None,
        owned_sum_private_bytes=sum(p['private_bytes'] for p in observations) if not missing else None,
        system_used_ram_bytes=mem.total-mem.available if ok else None,system_available_ram_bytes=mem.available if ok else None,
        limitation='Sampled instantaneous sum, not isolated incremental usage or guaranteed true peak; missing observations are NA, not zero')
