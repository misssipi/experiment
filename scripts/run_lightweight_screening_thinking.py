"""Local-only resumable experiment transport. Ordinary workers reject oracle files."""
import argparse,ctypes,hashlib,json,os,sys,threading,time,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.envelope_prompt import messages,schema
OUT=ROOT/'results/lightweight_thinking_v1'
MODELS=['qwen3:0.6b','qwen3:1.7b','qwen3:4b']

def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(8*1024*1024),b''):h.update(b)
    return h.hexdigest()

def call(path,payload=None,timeout=7200):
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req=urllib.request.Request('http://127.0.0.1:11435'+path,
        data=None if payload is None else json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    return json.load(opener.open(req,timeout=timeout))

def guard(oracle=False):
    def hook(event,args):
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            s=str(args[0]).replace('\\','/').lower()
            banned=['private_gold','.env','build_formal_candidate','phase1_v04_templates','phase1_oracle','document_benchmark','scored','evaluation_gold']
            if not oracle:banned+=['diagnostic_inputs','oracle_jobs','/raw/oracle/','E6_oracle_execution'.lower()]
            if any(x in s for x in banned):raise PermissionError('Inference input boundary')
        if event=='socket.connect' and args[1]!=('127.0.0.1',11435):raise PermissionError('Localhost only')
    sys.addaudithook(hook)

def stamp():return datetime.now(timezone(timedelta(hours=8))).isoformat()

def memory():
    class M(ctypes.Structure):
        _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ['total','available','p1','p2','v1','v2','extra']]
    m=M();m.length=ctypes.sizeof(m);ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return {'system_used_ram_bytes':m.total-m.available,'system_available_ram_bytes':m.available}

def identity(model):
    folder=OUT/'models';folder.mkdir(exist_ok=True)
    tag=next(x for x in call('/api/tags')['models'] if x['name']==model)
    p=folder/(model.replace(':','_')+'.json')
    if p.exists():
        saved=json.loads(p.read_text(encoding='utf-8'));assert saved['tag']['digest']==tag['digest'],'Model changed';return tag
    show=call('/api/show',{'model':model})
    assert show['details']['family']=='qwen3' and 'thinking' in show['capabilities']
    manifest=Path.home()/'.ollama/models/manifests/registry.ollama.ai/library/qwen3'/model.split(':')[1]
    md=json.loads(manifest.read_text(encoding='utf-8'));files=[]
    for layer in [md['config']]+md['layers']:
        blob=Path.home()/'.ollama/models/blobs'/layer['digest'].replace(':','-')
        actual=sha(blob);assert actual==layer['digest'].split(':')[1]
        files.append({'digest':layer['digest'],'bytes':blob.stat().st_size,'sha256_verified':True,'mediaType':layer['mediaType']})
    saved={'timestamp':stamp(),'tag':tag,'show':show,'framework':call('/api/version'),
           'manifest':md,'manifest_file_sha256':sha(manifest),'files':files,'gpu_requested':0}
    p.write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding='utf-8')
    return tag

def run_jobs(model,jobs,stage):
    tag=identity(model)
    dest=OUT/'raw'/stage/model.replace(':','_');dest.mkdir(parents=True,exist_ok=True)
    cache={}
    if stage!='oracle':
        for directory in ('screening','decoupling'):
            for p in (OUT/'raw'/directory/model.replace(':','_')).glob('*.json'):
                saved=json.loads(p.read_text(encoding='utf-8'))
                if saved['status']=='received':cache.setdefault(saved['cache_key'],p)
    assert call('/api/version')['version']=='0.40.22', 'Framework changed; do not mix engines'
    for index,job in enumerate(jobs):
        opts=dict(json.loads((OUT/'selection.json').read_text(encoding='utf-8'))['options'])
        opts['num_predict']=job.get('max_tokens',opts['num_predict'])
        payload={'model':model,'messages':job['messages'],'think':True,'stream':False,
                 'options':opts,'keep_alive':'30m','format':job['schema']}
        key=hashlib.sha256(json.dumps({'payload':payload,'digest':tag['digest']},sort_keys=True).encode()).hexdigest()
        path=dest/(job['job_id']+'.json')
        if path.exists():
            prior=json.loads(path.read_text(encoding='utf-8'))
            assert prior['cache_key']==key,'Cache identity mismatch'
            if prior['status']=='received':continue
            archive=OUT/'transport_failures'/stage/model.replace(':','_')
            attempts=list(archive.glob(job['job_id']+'__*.json')) if archive.exists() else []
            retryable=(prior.get('error')=='HTTPError' and prior.get('http_status') in (None,500,502,503,504)) or prior.get('error')=='TimeoutError'
            if not retryable or len(attempts)>=2:
                raise RuntimeError('Previous attempt failed; retry limit or non-transient failure')
            archive.mkdir(parents=True,exist_ok=True)
            path.replace(archive/(job['job_id']+'__'+str(len(attempts)+1)+'.json'))
        if key in cache:
            saved=json.loads(cache[key].read_text(encoding='utf-8'))
            saved.update(job_id=job['job_id'],instance_id=job.get('instance_id'),sample_id=job.get('sample_id'),
                condition=job['condition'],reused_from=cache[key].relative_to(ROOT).as_posix(),new_model_call=False)
            path.write_text(json.dumps(saved,ensure_ascii=False,indent=2),encoding='utf-8')
            continue
        record={'job_id':job['job_id'],'instance_id':job.get('instance_id'), 'sample_id':job.get('sample_id'),
                'condition':job['condition'],'cache_key':key,'model_digest':tag['digest'],'payload':payload,
                'started_at':stamp(),'status':'pending','memory_before':memory(),'paid_api_calls':0}
        path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        peak=[0];event=threading.Event()
        def monitor():
            while not event.is_set():peak[0]=max(peak[0],memory()['system_used_ram_bytes']);event.wait(.25)
        thread=threading.Thread(target=monitor,daemon=True);thread.start();start=time.perf_counter()
        try:
            record['response']=call('/api/chat',payload);record['status']='received'
        except Exception as exc:
            record.update(status='error',error=type(exc).__name__)
            if isinstance(exc,urllib.error.HTTPError):
                record.update(http_status=exc.code,http_error_body=exc.read().decode('utf-8',errors='replace'))
        finally:
            event.set();thread.join();record.update(wall_seconds=time.perf_counter()-start,ended_at=stamp(),
                system_used_ram_peak_sampled_bytes=peak[0],memory_after=memory(),peak_process_ram_bytes=None,peak_vram_bytes=None)
        record['thinking_observed']=bool(record.get('response',{}).get('message',{}).get('thinking'))
        record['thinking_characters']=len(record.get('response',{}).get('message',{}).get('thinking',''))
        record['resident_after']=call('/api/ps')
        path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
        if stage!='oracle' and record['status']=='received':cache[key]=path
        with (OUT/'run_events.jsonl').open('a',encoding='utf-8') as f:
            f.write(json.dumps({k:record[k] for k in ('job_id','condition','status','wall_seconds','ended_at')})+'\n')
        print(json.dumps({'model':model,'stage':stage,'i':index+1,'n':len(jobs),'job':job['job_id'],
                          'status':record['status'],'seconds':round(record['wall_seconds'],2)}),flush=True)
        if record['status']!='received':raise RuntimeError('Local request stopped on failure')
        # A native Thinking request may finish with an empty trace. Preserve it;
        # selecting/retrying by observed reasoning would bias the experiment.

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--model',choices=MODELS,required=True)
    ap.add_argument('--stage',choices=['screening','decoupling','oracle'],default='screening');ap.add_argument('--limit',type=int)
    a=ap.parse_args();guard(a.stage=='oracle')
    if a.stage=='screening':
        rows=[json.loads(l) for l in (OUT/'screening_public.jsonl').read_text(encoding='utf-8').splitlines()]
        jobs=[]
        for method in ('direct','step_by_step'):
            for s in rows:
                jobs.append({'job_id':method+'__'+s['sample_id'],'sample_id':s['sample_id'],'condition':method,
                             'messages':messages(s,method),'schema':schema(s)})
    else:
        path=OUT/('diagnostic_inputs/oracle_jobs.json' if a.stage=='oracle' else 'decoupling_jobs.json')
        jobs=json.loads(path.read_text(encoding='utf-8'))
    if a.limit:jobs=jobs[:a.limit]
    run_jobs(a.model,jobs,a.stage)
if __name__=='__main__':main()
