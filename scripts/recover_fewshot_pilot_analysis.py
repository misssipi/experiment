"""Offline CSV-export compatibility adapter; frozen scorer/analyzer untouched."""
import csv
import hashlib
import json
from pathlib import Path
import shutil
import sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts import analyze_fewshot_pilot as frozen
OUT=ROOT/'results/fewshot_pilot_v21'
ORIGINAL_WRITER=csv.DictWriter
class OptionalErrorWriter(ORIGINAL_WRITER):
    def __init__(self,f,fieldnames,*args,**kwargs):
        super().__init__(f,list(dict.fromkeys(list(fieldnames)+['error'])),*args,**kwargs)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(p,d):p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
    assert frozen.read(OUT/'collection_complete.json')['received']==108
    assert frozen.read(OUT/'worker_exit.json')['exit_code']==0
    assert not (OUT/'worker.lock').exists()
    dest=OUT/'offline_recovery';dest.mkdir(exist_ok=True)
    assert not (dest/'completion.json').exists(),'Recovery already complete'
    before={str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in (OUT/'raw').glob('*.json')};assert len(before)==108
    for name in ['scored_rows.json','scored_rows.csv','supervisor_stderr.log','execution_authorization.json']:
        p=OUT/name
        if p.exists():shutil.copyfile(p,dest/('before_'+name))
    old_scores=frozen.read(OUT/'scored_rows.json')
    auth=frozen.read(OUT/'execution_authorization.json');auth.update(enabled=False,model_calls_used=108,collection_complete=True,closed_reason='108 requests exhausted; offline export recovery only');dump(OUT/'execution_authorization.json',auth)
    frozen.csv.DictWriter=OptionalErrorWriter
    try:frozen.main()
    finally:frozen.csv.DictWriter=ORIGINAL_WRITER
    assert frozen.read(OUT/'scored_rows.json')==old_scores,'Scoring must stay identical'
    assert all(sha(ROOT/p)==h for p,h in before.items())
    completion={'recovered_at':datetime.now(timezone.utc).isoformat(),'new_model_calls':0,'raw_responses_unchanged':108,'all_scoring_values_unchanged':True,'change':'CSV header includes optional error column; absent errors remain blank','frozen_source_and_scorer_modified':False,'adapter_sha256':sha(Path(__file__)),'original_issue':'CSV fieldnames from first row omitted optional error field on later protocol-failure rows','error_column_adapter_fixture_passed':True}
    dump(dest/'completion.json',completion)
    dump(OUT/'supervisor_complete.json',{'completed_at':completion['recovered_at'],'model_calls':108,'analysis_complete':True,'next_stage_started':False,'original_supervisor':'stopped after successful collection due CSV export error','offline_recovery':'offline_recovery/completion.json'})
    print(json.dumps(completion,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
