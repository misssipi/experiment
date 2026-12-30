"""Local file helpers for the offline abstract-example candidate only."""
import hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/abstract_fewshot_v1'
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def jl(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(4*1024*1024),b''):h.update(b)
    return h.hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def lines(n,xs):(OUT/n).write_text(''.join(json.dumps(x,ensure_ascii=False,default=str)+'\n' for x in xs),encoding='utf-8')
def md(n,s):(OUT/n).write_text(s.strip()+'\n',encoding='utf-8')
def source_only_guard(log):
    blocked=('private_gold','offline_reference','scored_rows','public_targets','pilot_public','jobs_frozen','pilot_jobs','new_development_public',
             'development_public','full48','full72','full96','phase1_v04_templates','build_formal_candidate','benchmark_v1/development')
    def hook(event,args):
        if event=='socket.connect':raise PermissionError('Offline source-only process: no network')
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            path=str(args[0]).replace('\\','/').lower()
            if any(k in path for k in blocked):
                log.append(dict(event='blocked_open',path=path));raise PermissionError('Target panel, reference, outcome or generator access blocked')
    sys.addaudithook(hook)
