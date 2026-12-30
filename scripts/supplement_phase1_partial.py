"""Descriptive supplemental audits, using saved local scores only."""
from pathlib import Path
from collections import defaultdict,Counter
import json,random,sqlite3,sys
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/phase1_partial_analysis_v1'
sys.path.insert(0,str(ROOT))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def lines(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    from scripts.partial_analysis_stats import percentile
    from scripts.supplement_formal_statistics import interval
    performance=read(OUT/'performance.json');rr=lines(OUT/'scored_rows.jsonl');scored={c:[r for r in rr if r['cell']==c] for c in performance}
    sm={s['sample_id']:s for s in lines(OUT/'inputs/formal_selection.jsonl')}
    for c,rs in scored.items():
        core=[r for r in rs if r['task_type'] in ('identification','single','combined')]
        result=interval(core) if len({r['rule_template_id'] for r in core})>=2 else dict(interval95=None,clusters=1)
        performance[c]['core_task_macro'].update(ci95=result['interval95'],template_clusters=result['clusters'],bootstrap_repetitions=2000)
    save('performance.json',performance)
    ds='deepseek_official|deepseek-flash|';a={r['sample_id']:r for r in scored[ds+'direct']};b={r['sample_id']:r for r in scored[ds+'step_by_step']};common=set(a)&set(b)
    rescue=dict(protocol_unextractable_to_correct=sum(not a[s]['interpretable'] and b[s]['semantic_correct'] for s in common),extractable_wrong_to_correct=sum(a[s]['interpretable'] and not a[s]['semantic_correct'] and b[s]['semantic_correct'] for s in common),introduced_errors=[s for s in sorted(common) if a[s]['semantic_correct'] and not b[s]['semantic_correct']])
    gaps={}
    for c in (ds+'direct',ds+'step_by_step'):
        groups=defaultdict(lambda:defaultdict(list))
        for r in scored[c]:
            s=sm[r['sample_id']]
            if s['wording_id']=='canonical' and '-contrast' not in r['sample_id'] and '-scope-control' not in r['sample_id'] and r['task_type'] in ('single','combined'):groups[r['group_id']][r['task_type']].append(r)
        pairs=[(d['single'][0],d['combined'][0]) for d in groups.values() if len(d['single'])==len(d['combined'])==1]
        clusters=defaultdict(list)
        for x,y in pairs:clusters[x['rule_template_id']].append(int(y['semantic_correct'])-int(x['semantic_correct']))
        cells=list(clusters.values());rng=random.Random(20261215);draws=[]
        if len(cells)>1:
            for _ in range(2000):
                values=[v for _ in cells for v in rng.choice(cells)];draws.append(sum(values)/len(values))
        gaps[c]=dict(pairs=len(pairs),templates=len(cells),combined_minus_single=sum(sum(v) for v in cells)/len(pairs) if pairs else None,ci95=percentile(draws) if draws else None,single_correct_combined_wrong=sum(x['semantic_correct'] and not y['semantic_correct'] for x,y in pairs),limitation='One queried single component per state; does not establish all components correct or a causal combination effect')
    sensitivity=read(OUT/'sensitivity.json');overall={r['cell']:r for r in sensitivity['rows'] if r['dimension']=='all'}
    microbounds=[overall[ds+'step_by_step']['worst_all_missing_wrong']-overall[ds+'direct']['best_all_missing_correct'],overall[ds+'step_by_step']['best_all_missing_correct']-overall[ds+'direct']['worst_all_missing_wrong']]
    with sqlite3.connect((OUT/'inputs/calls.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
        failed_keys={r[0] for r in db.execute("select request_key from attempts where kind='model' and status like 'error_%'")}
        succeeded_keys={r[0] for r in db.execute("select request_key from attempts where kind='model' and status='success'")}
    missing_a=set(sm)-set(a);missing_b=set(sm)-set(b)
    supplement=dict(prompt_rescue=rescue,matched_single_combined=gaps,full_micro_prompt_difference_bounds=microbounds,missing_coverage=dict(direct=len(missing_a),stepwise=len(missing_b),unresolved_failed_unique_requests=len(failed_keys-succeeded_keys),never_attempted=len(missing_a)+len(missing_b)-len(failed_keys-succeeded_keys)),
        valid_semantic_wrong={c:sum(r['interpretable'] and not r['semantic_correct'] for r in scored[c]) for c in (ds+'direct',ds+'step_by_step')},protocol_failures={c:sum(not r['protocol_valid'] for r in scored[c]) for c in (ds+'direct',ds+'step_by_step')})
    save('supplementary_analysis.json',supplement)
    contrast_rows=lines(OUT/'contrast_rows.jsonl');conditional=[];contrast_common=[]
    for cell in performance:
        for relation in ['different','equal','equivariant']:
            selected=[r for r in contrast_rows if r['cell']==cell and r['expected_relation']==relation]
            valid=[r for r in selected if r['interpretable_both']];wrong=sum(not r['relation_correct'] for r in valid)
            conditional.append(dict(cell=cell,relation=relation,complete=len(selected),evaluable=len(valid),unevaluable=len(selected)-len(valid),observed_relation_violations=wrong,violation_rate_among_evaluable=wrong/len(valid) if valid else None,violation_share_of_complete=wrong/len(selected) if selected else None))
    ca={r['pair_id']:r for r in contrast_rows if r['cell']==ds+'direct'};cb={r['pair_id']:r for r in contrast_rows if r['cell']==ds+'step_by_step'};shared=set(ca)&set(cb)
    for cell,index in [(ds+'direct',ca),(ds+'step_by_step',cb)]:contrast_common.append(dict(cell=cell,n=len(shared),pair_accuracy=sum(index[k]['pair_correct'] for k in shared)/len(shared),relation_accuracy=sum(index[k]['relation_correct'] for k in shared)/len(shared)))
    save('conditional_contrast_failures.json',dict(conditional=conditional,shared_prompt_comparison=contrast_common))
    # Repeat only the updated diagnostic extractor, never scoring/statistics.
    from scripts.diagnose_phase1_partial import diagnose
    pred=lines(OUT/'inputs/predictions.jsonl');predmap={(p['provider']+'|'+p['model']+'|'+p['method'],p['sample_id']):p for p in pred}
    gm={g['sample_id']:g for g in lines(ROOT/'data/private_gold/benchmark_v1/answers.jsonl')};signatures={m['template_id']:m for m in read(ROOT/'data/private_gold/benchmark_v1/structural_signatures.json')}
    diagnose(list(sm.values()),scored,predmap,gm,signatures,read(OUT/'paired_comparison.json'))
    errors=lines(OUT/'error_cases.jsonl');summary=read(OUT/'error_summary.json')
    summary.update(unknown_internal_cause_count=sum(c['internal_cause']=='E15' for c in errors),visible_equation_contradictions_by_outcome=dict(Counter('answer_correct' if c['semantic_correct'] else 'answer_wrong' for c in errors if c['internal_cause']=='E7_visible_equation_error')))
    save('error_summary.json',summary)
    print(json.dumps(dict(supplement=supplement,error_counts=summary['visible_local_error_counts'],arithmetic_outcomes=summary['visible_equation_contradictions_by_outcome']),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
