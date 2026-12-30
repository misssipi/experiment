"""Offline-only snapshot and pause authorized dispatch; no API or credential reads."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter
import sys,json,sqlite3,hashlib,shutil,zipfile,xml.etree.ElementTree as ET
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/phase1_partial_analysis_v1'
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def save(p,obj):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    if (OUT/'snapshot.json').exists():raise SystemExit('Snapshot already exists; use it, do not overwrite')
    OUT.mkdir(exist_ok=True);(OUT/'inputs').mkdir(exist_ok=True);(OUT/'before').mkdir(exist_ok=True)
    directive=Path('C:/Users/lenovo/.codex/attachments/a1c9b82d-3668-4c03-9107-33744afa701b/\u5df2\u7c98\u8d34\u7684\u6587\u672c.txt')
    shutil.copy2(directive,ROOT/'docs/USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md')
    with zipfile.ZipFile(ROOT/'\u4efb\u52a1\u4e66.docx') as z:
        doc=ET.fromstring(z.read('word/document.xml'))
        taskbook=''.join(n.text or '' for n in doc.findall('.//{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'))
        (OUT/'inputs/taskbook_actual.txt').write_text(taskbook,encoding='utf-8')
    context=['RESEARCH_PROMPT.md','AGENTS.md','docs/PROJECT_STATE.md','docs/DECISIONS.md','docs/NOVELTY_STATUS.md','data/benchmark_v1/statistical_analysis_plan.md','data/benchmark_v1/evaluation_protocol.md','docs/benchmark_dataset_overview.md','docs/benchmark_dataset_statistics.md','docs/deepseek_formal_execution_report.md','docs/phase1_error_analysis_protocol.md']
    context_hashes={}
    for name in context:
        path=ROOT/name
        if path.exists():
            path.read_text(encoding='utf-8');context_hashes[name]=sha(path)
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json');locked={}
    for key in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):locked.update(freeze[key])
    if len(locked)!=44 or any(sha(ROOT/n)!=v for n,v in locked.items()):raise SystemExit('Frozen hash failed')
    source=ROOT/'results/formal_a_v4/calls.sqlite3'
    with sqlite3.connect(source) as db,sqlite3.connect(OUT/'inputs/calls.sqlite3') as snapshot:
        if db.execute("select count(*) from attempts where status='pending'").fetchone()[0]:raise SystemExit('Pending attempt exists')
        if not snapshot.execute("select count(*) from sqlite_master where name='attempts'").fetchone()[0]:db.backup(snapshot)
        new=[json.loads(r[0]) for r in db.execute("select record from requests where state='success' order by idx")]
        attempts=[dict(kind=r[0],status=r[1],n=r[2]) for r in db.execute('select kind,status,count(*) from attempts group by kind,status')]
        stops=db.execute('select * from stops').fetchall()
    # Disable only unfrozen operational dispatch policy; preserve all stops/counts.
    plan=ROOT/'configs/deepseek_priority_v1/plan.json';approval=ROOT/'configs/deepseek_priority_v1/approval.json'
    for p in (plan,approval):
        if not (OUT/'before'/p.name).exists():shutil.copy2(p,OUT/'before'/p.name)
    p=read(plan);p.update(enabled=False,readiness=False,authorization_status='paused_by_user_offline_only',current_directive='docs/USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md')
    a=read(approval);a.update(enabled=False,authorization_status='paused_by_user_offline_only')
    plan.write_text(json.dumps(p,ensure_ascii=False,indent=2),encoding='utf-8');a['plan_sha256']=sha(plan)
    approval.write_text(json.dumps(a,ensure_ascii=False,indent=2),encoding='utf-8')
    with sqlite3.connect(source) as db:
        db.execute('create table if not exists offline_analysis_pause(epoch text,directive text,previous_policy text)')
        db.execute('insert into offline_analysis_pause values(?,?,?)',(datetime.now(timezone(timedelta(hours=8))).isoformat(),p['current_directive'],(OUT/'before/plan.json').read_text(encoding='utf-8')))
        db.execute("update settings set v=? where k='policy'",(json.dumps(p,sort_keys=True),))
    (ROOT/'results/deepseek_priority_v1/pause.requested').write_text('User directive: offline analysis only; no API including metadata GET.\n',encoding='utf-8')
    kept=rows(ROOT/'configs/formal_a_v4/retained_predictions.jsonl');records=kept+new
    if len(records)!=1783:raise SystemExit('Unexpected snapshot response count')
    formal=rows(ROOT/'data/benchmark_v1/formal_selection.jsonl');ids={s['sample_id'] for s in formal}
    keys=[(r['provider'],r['model'],r['method'],r['sample_id']) for r in records]
    assert len(set(keys))==len(keys) and all(r['sample_id'] in ids and r['stage']=='formal' for r in records)
    raw_hashes={}
    old_index={}
    for path in (ROOT/'results/formal_v05_raw').glob('attempt-*.json'):
        obj=read(path)
        if 'response' not in obj:continue
        method='step_by_step' if obj['prompt_version'].endswith('step_by_step') else 'direct'
        key=(obj['request']['model'],method,obj['sample_id'])
        if key in old_index:raise SystemExit('Ambiguous historical raw mapping')
        old_index[key]=path
    for r in records:
        if 'source_raw_path' not in r:
            r['source_raw_path']=str(old_index[r['model'],r['method'],r['sample_id']].relative_to(ROOT)).replace('\\','/')
        raw=ROOT/r['source_raw_path'];obj=read(raw);response=obj['response']
        assert response['model']==r['model'] and response['choices'][0]['message']['content']==r['response_text']
        assert response['usage']==r['usage'];raw_hashes[r['source_raw_path']]=sha(raw)
    (OUT/'inputs/predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in records),encoding='utf-8')
    for name in ['data/benchmark_v1/formal_selection.jsonl','configs/formal_a_v4/cohort_requests.jsonl','configs/deepseek_priority_v1/global_remaining_requests.jsonl']:
        shutil.copy2(ROOT/name,OUT/'inputs'/Path(name).name)
    latest=read(ROOT/'results/deepseek_priority_v1/raw/deepseek_official/account-1937.json')
    result=dict(at=datetime.now(timezone(timedelta(hours=8))).isoformat(),responses=len(records),cells=dict(Counter(r['provider']+'|'+r['model']+'|'+r['method'] for r in records)),
        frozen_paths=44,frozen_hashes=locked,raw_hashes=raw_hashes,context_hashes=context_hashes,pending=0,stops=stops,attempts=attempts,
        account_last_observation=latest,model_process_check='CIM matched project runner processes: zero',all_dispatch_disabled=True,
        new_API_calls=0,archived_old_provider_DS_excluded=70,formal_complete=False,task4_accepted=False,
        amendment='User authorized observed-only partial scoring after formal start; unexecuted outcomes excluded, unlike original full-completion SAP. No frozen scorer or SAP edits.')
    save(OUT/'snapshot.json',result);print(json.dumps({k:v for k,v in result.items() if k not in ['raw_hashes','frozen_hashes','context_hashes','account_last_observation']},ensure_ascii=False,indent=2))
if __name__=='__main__':main()
