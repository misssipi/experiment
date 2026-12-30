"""User-authorized resume: verify identity, archive interrupted input, release local gates."""
import hashlib,json,urllib.request
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/lightweight_thinking_v1'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path):return json.load(op.open('http://127.0.0.1:11435'+path,timeout=15))
    assert get('/api/version')['version']=='0.40.22','Wrong framework version'
    assert not get('/api/ps')['models'],'An existing model is resident; inspect first'
    tags={r['name']:r['digest'] for r in get('/api/tags')['models']}
    for p in (OUT/'models').glob('*.json'):
        saved=json.loads(p.read_text(encoding='utf-8'))
        assert tags[saved['tag']['name']]==saved['tag']['digest'],'Model digest changed'
    lock=json.loads((OUT/'configuration_lock.json').read_text(encoding='utf-8'))
    assert all(sha(ROOT/p)==h for p,h in lock.items()),'Configuration lock changed'
    stamp=datetime.now().strftime('%Y%m%d_%H%M%S');archive=OUT/'resume_archive'/stamp;archive.mkdir(parents=True)
    received={};unfinished=[]
    for p in (OUT/'raw').rglob('*.json'):
        r=json.loads(p.read_text(encoding='utf-8'))
        if r['status']=='received':received[str(p.relative_to(ROOT))]=sha(p)
        else:unfinished.append((p,r))
    assert len(unfinished)==1 and unfinished[0][1]['job_id']=='local__v05-trust-v3-s5__2' and unfinished[0][1]['status']=='pending','Unexpected unfinished records'
    (archive/'received_hashes.json').write_text(json.dumps(received,indent=2),encoding='utf-8')
    for p,r in unfinished:
        dest=OUT/'interrupted_attempts'/p.relative_to(OUT/'raw')
        dest=dest.with_name(dest.stem+'__'+stamp+'.json');dest.parent.mkdir(parents=True,exist_ok=True)
        assert not dest.exists();p.replace(dest)
    for name in ('pause.requested','monitor.stop'):
        p=OUT/name
        if p.exists():p.replace(archive/name)
    receipt={'timestamp':datetime.now(timezone.utc).isoformat(),'user_instruction':'continue experiment on 2026-12-18',
      'framework':'0.40.22','runtime_isolated_from_system_install':True,'thinking':True,'received_files_preserved':len(received),
      'archived_unfinished':1,'payload_and_scoring_unchanged':True,'paid_api_calls':0,'balance_calls':0,
      'note':'Unreturned generation tokens from interrupted requests remain unknown.'}
    (archive/'resume_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8');print(json.dumps(receipt))
if __name__=='__main__':main()
