"""Explicit single free official balance GET; never invokes model endpoints."""
import sys,json,time,urllib.request,urllib.error
from pathlib import Path
from datetime import datetime,timezone,timedelta
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.provider_migration_client import credentials,DEEPSEEK
from src.model_client import NoRedirect
def main():
    out=ROOT/'results/formal_a_v4_preflight';out.mkdir(exist_ok=True)
    record=dict(timestamp_beijing=datetime.now(timezone(timedelta(hours=8))).isoformat(),epoch=time.time(),model_calls=0,metadata_attempts=1,endpoint=DEEPSEEK+'/user/balance')
    key=credentials(ROOT,'deepseek_official')
    try:
        req=urllib.request.Request(record['endpoint'],headers={'Authorization':'Bearer '+key,'Accept':'application/json'})
        with urllib.request.build_opener(NoRedirect).open(req,timeout=20) as response:record['response']=json.load(response)
        record['status']='success'
    except Exception as e:
        record.update(status='failed',error_type=type(e).__name__,reason_type=type(getattr(e,'reason',None)).__name__)
    if key and key in json.dumps(record):raise RuntimeError('Credential detected; output suppressed')
    path=out/f'official_balance_{time.time_ns()}.json';path.write_text(json.dumps(record,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(record,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
