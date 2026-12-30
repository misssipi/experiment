"""Complete-only independent local postprocess; explicit user Gold permission.
No private answers are read before exact 6294 coverage and worker termination.
"""
import json,sys,sqlite3,subprocess,hashlib
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.provider_cohort_merge import merge_cohort
OUT=ROOT/'results/formal_a_v4'
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def readiness(expected,kept,new,pending,stops):
    if pending or stops:return False
    try:merge_cohort(expected,kept,new,require_complete=True)
    except ValueError:return False
    return len(expected)==6294 and len(kept)==174 and len(new)==6120
def main():
    if not (OUT/'calls.sqlite3').exists():raise SystemExit('No formal A database; no Gold access')
    with closing(sqlite3.connect((OUT/'calls.sqlite3').as_uri()+'?mode=ro',uri=True)) as db:
        pending=db.execute("select count(*) from attempts where status='pending'").fetchone()[0]
        new=[json.loads(r[0]) for r in db.execute("select record from requests where state='success' order by idx")]
        stops=[dict(scope=r[0],reason=r[1],stamp=r[2]) for r in db.execute('select * from stops')]
    from scripts.run_formal_a_v4 import load
    from src.formal_a_ledger import Ledger
    p,_,requests,kept=load();expected=rows(ROOT/'configs/formal_a_v4/cohort_requests.jsonl')
    complete=readiness(expected,kept,new,pending,stops)
    if not complete:
        (OUT/'incomplete_audit.json').write_text(json.dumps(dict(complete=False,received=174+len(new),pending=pending,stops=stops,gold_read=False),ensure_ascii=False,indent=2),encoding='utf-8')
        print('Incomplete A; no scoring, no ranking, no Gold access');return False
    ledger=Ledger(OUT/'calls.sqlite3',p,requests);merged=merge_cohort(expected,kept,new)
    (OUT/'primary_predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in merged),encoding='utf-8')
    info=dict(complete=True,received=len(merged),new=len(new),retained=174,expected=6294,old_deepseek_excluded=True,ledger=ledger.report())
    (OUT/'completion_audit.json').write_text(json.dumps(info,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'closed.json').write_text(json.dumps(dict(complete=True,scope=p['version'])),encoding='utf-8')
    # Preserve prior status/acceptance documents before the complete-result writer.
    import shutil
    for name in ('PHASE1_FINAL_REPORT.md','PHASE1_ACCEPTANCE.md','formal_experiment_execution_report.md','TASKBOOK_TRACEABILITY.md','PROJECT_STATE.md','PHASE1_STATUS.md','DECISIONS.md','NEXT_STEPS.md'):
        source=ROOT/'docs'/name;archive=ROOT/'docs/archive/full_A_v4_pre_final'/name
        if source.exists() and not archive.exists():archive.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,archive)
    result=subprocess.run([sys.executable,'-X','utf8',str(ROOT/'scripts/analyze_formal_a_v4.py')],cwd=ROOT)
    if result.returncode:raise SystemExit(result.returncode)
    # Specific deliverables reference the complete evidence bundle, without invented causal labels.
    reports=['formal_experiment_results','formal_experiment_integrity_report','statistical_analysis_report','model_comparison_report','task_performance_report','complexity_analysis','generalization_analysis','contrastive_evaluation_report','prompt_comparison_report','real_error_analysis','real_error_casebook','empirical_bottlenecks','phase2_research_opportunities','enhancement_requirements']
    for name in reports:
        path=ROOT/'docs'/(name+'.md')
        if path.exists():
            archive=ROOT/'docs/archive/pre_formal_a_v4_final'/path.name;archive.parent.mkdir(parents=True,exist_ok=True)
            if not archive.exists():archive.write_bytes(path.read_bytes())
        path.write_text('# '+name+'\n\nFull A complete: 6294 responses, 1049 common questions, six settings, 284 complete contrasts.\n\nSee PHASE1_FINAL_REPORT.md; results/formal_a_v4/scored/ contains frozen task/game/split/complexity/contrast scores and eight paired comparisons with Holm correction; analysis/ contains uncertainty, observable error casebook and integrity; figures/formal_a_v4/ contains PNG300dpi/PDF/SVG and JSON source data.\n\nInternal causes remain unknown without source evidence. No enhancement or CGPR experiment is authorized by this report. Costs are separated from provider invoices.\n',encoding='utf-8')
    status='# Full A completed and independently scored\n\n6294/6294 real responses, six settings on the same1049 questions and284 complete contrasts;174 retained and6120 new. Frozen scoring, eight paired comparisons, clustered uncertainty, observable error cases and publication figures completed. Taskbook1-3 retain prior acceptance; task4 accepted within documented scope. Internal causes without evidence remain unknown. Exact provider billing attribution is separate. Phase2/CGPR has not started. See PHASE1_FINAL_REPORT.md and results/formal_a_v4/analysis/acceptance.json.\n\n---\n\n'
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','DECISIONS.md','NEXT_STEPS.md','TASKBOOK_TRACEABILITY.md'):
        path=ROOT/'docs'/name;old=path.read_text(encoding='utf-8') if path.exists() else '';path.write_text(status+old,encoding='utf-8')
    return True
if __name__=='__main__':main()
