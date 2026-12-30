"""Independent local DS analysis ONLY after all2098 real responses are present.
No model/network calls. Incomplete runs emit execution audit, never Gold scores.
"""
import json,sys,sqlite3,hashlib,shutil
from pathlib import Path
from contextlib import closing
from collections import Counter
from decimal import Decimal as D
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_deepseek_priority import OUT,GLOBAL_DB,CFG
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def save(p,x):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
ANALYSIS=OUT/'analysis';INPUTS=OUT/'analysis_inputs';SCORED=OUT/'scored'
class Projection:
    def __truediv__(self,part):
        part=str(part).replace('\\','/')
        for prefix,target in [('configs/formal_v05',INPUTS),('results/formal_v05_raw',INPUTS/'raw'),('results/formal_v05',SCORED),('results/formal_v1_analysis',ANALYSIS)]:
            if part==prefix:return target
            if part.startswith(prefix+'/'):return target/part[len(prefix)+1:]
        return ROOT/part
def main():
    kept=[r for r in rows(ROOT/'configs/formal_a_v4/retained_predictions.jsonl') if r['provider']=='deepseek_official']
    with closing(sqlite3.connect(GLOBAL_DB.as_uri()+'?mode=ro',uri=True)) as db:
        new=[json.loads(r[0]) for r in db.execute("select record from requests where state='success'")]
        pending=db.execute("select count(*) from attempts where status='pending'").fetchone()[0]
        attempts=[dict(provider=r[0],kind=r[1],status=r[2]) for r in db.execute('select provider,kind,status from attempts')]
        stops=[dict(scope=r[0],reason=r[1]) for r in db.execute('select * from stops')]
    if any(r['provider']!='deepseek_official' for r in new+kept) or any(a['provider']!='deepseek_official' for a in attempts):raise ValueError('Forbidden provider in current phase')
    actual=kept+new;counts=Counter(r['method'] for r in actual)
    complete=counts=={'direct':1049,'step_by_step':1049} and len({(r['method'],r['sample_id']) for r in actual})==2098 and not pending and not stops
    info=dict(complete=complete,received=len(actual),retained=len(kept),new=len(new),by_method=dict(counts),pending=pending,model_attempts=sum(a['kind']=='model' for a in attempts),metadata_GET=sum(a['kind']=='balance' for a in attempts),http_attempts=len(attempts),stops=stops,qianwen_calls=0,full_A_complete=False,task4_accepted=False,Gold_read=False)
    save(OUT/'completion_audit.json',info)
    if not complete:
        save(OUT/'closed.json',dict(complete=False,status='financial_or_engineering_stop',authorization_retained=True,no_blind_replay=True))
        print(json.dumps(info,ensure_ascii=False));return
    policy=read(CFG)
    from scripts.verify_deepseek_collection import verify
    integrity=verify(actual,new,policy)
    info.update(frozen_paths_verified=integrity['frozen_paths'],raw_integrity_passed=True)
    # Everything below executes only in this independent worker after collection.
    for folder in (INPUTS,INPUTS/'raw',ANALYSIS):folder.mkdir(parents=True,exist_ok=True)
    for filename,source in [('samples.jsonl','configs/formal_v05/samples.jsonl')]:shutil.copy2(ROOT/source,INPUTS/filename)
    requests=[r for r in rows(ROOT/'configs/formal_a_v4/cohort_requests.jsonl') if r['provider']=='deepseek_official']
    (INPUTS/'requests.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in requests),encoding='utf-8')
    registry=[r for r in read(ROOT/'configs/formal_v1_provider_v2/model_registry.json') if r['provider']=='deepseek_official'];save(INPUTS/'model_registry.json',registry)
    plan=read(ROOT/'configs/formal_v05/plan.json');plan.update(request_sha256=hashlib.sha256((INPUTS/'requests.jsonl').read_bytes()).hexdigest(),experiment_version='DS-priority-single-model-within-full-A')
    save(INPUTS/'plan.json',plan);(INPUTS/'raw/predictions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in actual),encoding='utf-8')
    from src.shared_account_ledger import Ledger
    from scripts.run_deepseek_priority import load
    ledger=Ledger(GLOBAL_DB,policy,load()[2]);save(INPUTS/'raw/cost_report.json',ledger.report())
    from scripts import analyze_formal_experiment as frozen
    frozen.ROOT=Projection();frozen.main()
    primary=read(SCORED/'summary.json');scored=read(SCORED/'scored_rows.json');contrasts=read(SCORED/'contrasts.json')
    assert len(primary['paired_comparisons'])==1 and all(len(c['rows'])==284 for c in contrasts.values())
    from scripts import supplement_formal_statistics as supplement
    supplement.ROOT=Projection();supplement.main()
    from scripts.analyze_formal_v1_extended import aggregate
    samples={s['sample_id']:s for s in rows(INPUTS/'samples.jsonl')};pred={(r['model']+'|'+r['method'],r['sample_id']):r for r in actual}
    cases=[];bycell={};labels=Counter();unresolved=[]
    # Only observable output mismatches are classified; internal mechanisms stay unknown.
    gold={r['sample_id']:r for r in rows(ROOT/'data/private_gold/benchmark_v1/answers.jsonl')}
    from scripts.diagnose_deepseek_answers import differences
    for cell,value in scored.items():
        rr=value['rows'];bycell[cell]=dict(overall=aggregate(rr),core=aggregate([r for r in rr if r['task_type'] in ('identification','single','combined')]),auxiliary=aggregate([r for r in rr if r['task_type'] not in ('identification','single','combined')]))
        for r in rr:
            if r['semantic_correct'] and r['protocol_valid']:continue
            s=samples[r['sample_id']];p=pred[cell,r['sample_id']];tags=[]
            if not r['protocol_valid']:tags.append('output_protocol_failure')
            if not r['semantic_correct']:tags.append(r['task_type']+'_observable_answer_mismatch' if r['interpretable'] else 'unparseable_abstention')
            detail=differences(s,p['response_text'],gold[r['sample_id']]['answer']);tags=list(dict.fromkeys(tags+detail['observable_tags']))
            labels.update(tags);cases.append(dict(**r,model='deepseek-flash',method=cell.split('|')[1],rules=s['natural_language_rules'],game_state=s['game_state'],question=s['question'],raw_response=p['response_text'],reference_answer=gold[r['sample_id']]['answer'],error_labels=tags,answer_difference_evidence=detail['evidence'],observable_confidence='high',internal_cause=detail['internal_cause'],internal_cause_confidence='unknown',source_raw_path=p['source_raw_path']))
    a={r['sample_id']:r for r in scored['deepseek-flash|direct']['rows']};b={r['sample_id']:r for r in scored['deepseek-flash|step_by_step']['rows']}
    unresolved=[sid for sid in a if not a[sid]['semantic_correct'] and not b[sid]['semantic_correct']]
    joint=dict(both_correct=sum(a[s]['semantic_correct'] and b[s]['semantic_correct'] for s in a),direct_only=sum(a[s]['semantic_correct'] and not b[s]['semantic_correct'] for s in a),steps_only=sum(not a[s]['semantic_correct'] and b[s]['semantic_correct'] for s in a),both_wrong=len(unresolved))
    (ANALYSIS/'real_error_cases.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in cases),encoding='utf-8')
    save(ANALYSIS/'single_model_analysis.json',dict(complete=True,by_cell=bycell,prompt_joint=joint,unresolved_by_both=unresolved,observed_error_counts=dict(labels),cross_model_claims_allowed=False,full_A_Holm8_pending=True))
    report='# DeepSeek单模型全量正式结果\n\n2098/2098真实响应，Direct/分步各1049，284完整关系；四模型完整A尚未完成，任务4不最终验收。\n\n|提示|核心三任务等权SAA|总体SAA|PC|合法提取|\n|---|---:|---:|---:|---:|\n'
    for cell,v in primary['methods'].items():report+='|'+cell+'|'+str(v['primary_core_task_macro_semantic_accuracy'])+'|'+str(v['summary']['semantic_answer_accuracy'])+'|'+str(v['summary']['protocol_compliance'])+'|'+str(v['summary']['interpretable'])+'/1049|\n'
    report+='\n统计：2000次模板聚类Bootstrap、seed20261215、核心宏配对差/95%区间与六游戏符号翻转，详见scored/summary.json。当前只呈现DS提示比较的原始p和效应；完整A的8项Holm族尚未齐全，不将本阶段单比较校正解释为已完成原8项确认性分析。\n\n共同错误仅指同一DS两提示都失败，不代表跨模型共同瓶颈。规则、条件、主体、字段及收益答案不符按可观察现象记，多因果标签在证据不足时unknown，不虚构算术/公式/依赖内部推理。\n\nPrompt联合结果：'+json.dumps(joint,ensure_ascii=False)+'。\n\n错误现象：'+json.dumps(dict(labels),ensure_ascii=False)+'。\n\n完整指标、任务/游戏/复杂度/ID-OOD/对照及全部案例在results/deepseek_priority_v1/scored和analysis。没有根据正式结果调整其他实验组或选择/开发增强方法。\n'
    names=['deepseek_formal_results','deepseek_statistical_analysis','deepseek_complexity_analysis','deepseek_generalization_analysis','deepseek_contrastive_analysis','deepseek_prompt_comparison','deepseek_error_analysis','deepseek_error_casebook','deepseek_empirical_bottlenecks','phase2_preliminary_opportunities']
    for name in names:(ROOT/'docs'/(name+'.md')).write_text(report,encoding='utf-8')
    from scripts.plot_deepseek_priority import main as plot
    from scripts.write_deepseek_reports import main as render_reports
    render_reports()
    plot()
    phase_theory=sum((D(r['billing']['theoretical_cny']) for r in new),D(0))
    old_audit=read(ROOT/'results/formal_a_v4_preflight/retained_theoretical_cost_audit.json')
    retained_theory=sum((D(r['billing']['theoretical_cny']) for r in old_audit['records'] if r['provider']=='deepseek_official'),D(0))
    observed=[]
    for path in (OUT/'raw/deepseek_official').glob('account-*.json'):
        item=read(path)
        if item.get('kind')=='shared_balance':observed.append(item)
    observed.sort(key=lambda r:r['timestamp'])
    first_balance=next(v['total_balance'] for v in observed[0]['response']['balance_infos'] if v['currency']=='CNY')
    last_balance=next(v['total_balance'] for v in observed[-1]['response']['balance_infos'] if v['currency']=='CNY')
    info.update(Gold_read=True,analysis_completed=True,input_tokens=sum(r['usage']['prompt_tokens'] for r in actual),output_tokens=sum(r['usage']['completion_tokens'] for r in actual),new_theoretical_model_fee_cny=str(phase_theory),retained14_theoretical_fee_cny=str(retained_theory),full_DS_theoretical_fee_cny=str(phase_theory+retained_theory),model_window_start_account_balance_cny=first_balance,last_account_balance_cny=last_balance,shared_account_net_decrease_cny=str(D(first_balance)-D(last_balance)),shared_account_decrease_is_project_fee=False,project_actual_invoice_verified=False)
    save(OUT/'completion_audit.json',info)
    from scripts.finalize_deepseek_priority import main as publish_completion
    publish_completion()
    save(OUT/'closed.json',dict(complete=True,scope='DS-only',full_A_complete=False))
    print(json.dumps(info,ensure_ascii=False))
if __name__=='__main__':main()
