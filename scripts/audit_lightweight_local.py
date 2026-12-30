"""Read-only host/local Ollama audit; no credentials or cloud transport."""
import ctypes
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import shutil
import sys
import urllib.request
import winreg
from datetime import datetime, timezone, timedelta

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/lightweight_phase2_20261215'

def local(path, payload=None):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    data = None if payload is None else json.dumps(payload).encode()
    req = urllib.request.Request('http://127.0.0.1:11434'+path, data=data,
                                 headers={'Content-Type':'application/json'})
    return json.load(opener.open(req, timeout=15))

def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    class Memory(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ('total','available','page_total','page_available','virtual_total','virtual_available','extended')]
    m=Memory();m.length=ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    cpu=winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'HARDWARE\DESCRIPTION\System\CentralProcessor\0')
    display=[]
    try:
        key=winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,r'SYSTEM\CurrentControlSet\Control\Video')
        for i in range(winreg.QueryInfoKey(key)[0]):
            name=winreg.EnumKey(key,i)
            try:
                dev=winreg.OpenKey(key,name+r'\0000')
                values={}
                for field in ('DriverDesc','HardwareInformation.qwMemorySize','HardwareInformation.MemorySize','DriverVersion'):
                    try: values[field]=winreg.QueryValueEx(dev,field)[0]
                    except OSError: pass
                if values: display.append(values)
            except OSError: pass
    except OSError: pass
    packages={}
    for name in ('torch','transformers','llama-cpp-python','accelerate','psutil'):
        try: packages[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError: packages[name]=None
    data={'timestamp':datetime.now(timezone(timedelta(hours=8))).isoformat(),
          'cpu':winreg.QueryValueEx(cpu,'ProcessorNameString')[0],
          'logical_processors':os.cpu_count(),'ram_total_bytes':m.total,'ram_available_bytes':m.available,
          'platform':platform.platform(),'python':sys.version,'python_executable':sys.executable,
          'disk_workspace':dict(zip(('total','used','free'),shutil.disk_usage(ROOT))),
          'display_registry':display,'packages_current_python':packages,
          'executables':{k:shutil.which(k) for k in ('ollama','nvidia-smi','llama-cli','llama-server')},
          'wmi_status':'Win32_Processor/ComputerSystem/OperatingSystem/VideoController denied by sandbox',
          'cloud_calls':0,'balance_calls':0}
    for path in ('version','tags','ps'):
        try: data['ollama_'+path]=local('/api/'+path)
        except Exception as exc: data['ollama_'+path]={'error':type(exc).__name__}
    try: data['ollama_show']=local('/api/show',{'model':'qwen3:0.6b','verbose':False})
    except Exception as exc: data['ollama_show']={'error':type(exc).__name__}
    data['cache_locations']={}
    for name,p in [('ollama_default',Path.home()/'.ollama/models'),('hf_default',Path.home()/'.cache/huggingface/hub')]:
        data['cache_locations'][name]={'exists':p.exists(),'model_dirs':[x.name for x in p.glob('models--*')] if p.exists() else []}
    (OUT/'hardware_audit.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    manifest=json.loads((ROOT/'data/benchmark_v1/freeze_manifest.json').read_text(encoding='utf-8'))
    hashes={}
    for field in ('public_artifact_sha256','scoring_source_hashes','inference_source_hashes'):
        hashes.update(manifest[field])
    checks={p:{'expected':v,'actual':sha(ROOT/p)} for p,v in hashes.items()}
    evidence_paths=[ROOT/'data/benchmark_v1/freeze_manifest.json']
    for directory in ('results/phase1_partial_analysis_v1','results/deepseek_priority_v1/raw','results/formal_provider_v2_parallel/raw'):
        evidence_paths.extend(p for p in (ROOT/directory).rglob('*') if p.is_file())
    snap={'frozen_public_checks':checks,'all_match':all(v['expected']==v['actual'] for v in checks.values()),
          'private_gold_read':False,'preserved_hashes':{p.relative_to(ROOT).as_posix():sha(p) for p in evidence_paths},
          'approval_files':{p:json.loads((ROOT/p).read_text(encoding='utf-8')) for p in ('configs/deepseek_priority_v1/approval.json','configs/formal_a_v4/approval.json','configs/formal_v1_provider_v2/restore_readiness.json')},
          'pause_present':(ROOT/'results/deepseek_priority_v1/pause.requested').exists()}
    (OUT/'preservation_before.json').write_text(json.dumps(snap,indent=2),encoding='utf-8')
    print(json.dumps({k:data[k] for k in ('cpu','ram_total_bytes','ram_available_bytes','display_registry','packages_current_python')},ensure_ascii=False,default=str))
    print('frozen public checks',len(checks),snap['all_match'],'preserved',len(snap['preserved_hashes']))

if __name__=='__main__': main()
