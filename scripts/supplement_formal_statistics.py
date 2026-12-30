"""Supplementary descriptive template bootstrap; frozen primary tests unchanged."""
from collections import defaultdict
import json
from pathlib import Path
import random
ROOT=Path(__file__).resolve().parents[1];CORE=('identification','single','combined')
def interval(rows,seed=20261215,repetitions=2000):
    groups=defaultdict(list)
    for r in rows:groups[r['rule_template_id']].append(r)
    cells=list(groups.values());rng=random.Random(seed)
    def value(rs):
        tasks={t:[r for r in rs if r['task_type']==t] for t in CORE};tasks={t:xs for t,xs in tasks.items() if xs}
        return sum(sum(r['semantic_correct'] for r in xs)/len(xs) for xs in tasks.values())/len(tasks) if tasks else None
    observed=value(rows)
    if observed is None:return dict(n=len(rows),estimate=None,interval95=None,clusters=len(cells))
    draws=[]
    for _ in range(repetitions):
        sample=[r for _ in cells for r in rng.choice(cells)];v=value(sample)
        if v is not None:draws.append(v)
    draws.sort();return dict(n=len(rows),estimate=observed,interval95=[draws[int(.025*(len(draws)-1))],draws[int(.975*(len(draws)-1))]],clusters=len(cells),seed=seed,repetitions=repetitions,dependence_warning='Templates share six game families; intervals need not capture every source of dependence')
def main():
    folder=ROOT/'results/formal_v05';summary=json.loads((folder/'summary.json').read_text(encoding='utf-8'))
    out=ROOT/'results/formal_v1_analysis';out.mkdir(exist_ok=True)
    if not summary['complete']:
        (out/'supplementary_confidence_intervals.json').write_text(json.dumps(dict(status='NOT_ESTIMATED_INCOMPLETE_FORMAL_RUN',reason='Fixed-prefix engineering data cannot support full-benchmark inference')),encoding='utf-8');return
    scores=json.loads((folder/'scored_rows.json').read_text(encoding='utf-8'));report=dict(status='supplementary_descriptive',primary_tests='Unchanged eight frozen paired comparisons and Holm correction in formal_v05/summary.json',cells={k:interval(v['rows']) for k,v in scores.items()})
    samples={r['sample_id']:r for r in [json.loads(x) for x in (ROOT/'configs/formal_v05/samples.jsonl').read_text(encoding='utf-8').splitlines()]};gaps={}
    for key,result in scores.items():
        groups=defaultdict(lambda:defaultdict(list))
        for r in result['rows']:
            s=samples[r['sample_id']]
            if s.get('wording_id')=='canonical' and '-contrast' not in r['sample_id'] and r['task_type'] in ('single','combined'):groups[r['group_id']][r['task_type']].append(r)
        pairs=[(x['single'][0],x['combined'][0]) for x in groups.values() if len(x['single'])==len(x['combined'])==1]
        clusters=defaultdict(list)
        for single,combined in pairs:clusters[single['rule_template_id']].append(int(combined['semantic_correct'])-int(single['semantic_correct']))
        cells=list(clusters.values());rng=random.Random(20261215);draws=[]
        if cells:
            for _ in range(2000):
                values=[v for _ in cells for v in rng.choice(cells)];draws.append(sum(values)/len(values))
            draws.sort()
        gaps[key]=dict(paired_states=len(pairs),templates=len(cells),combined_minus_single=sum(sum(v) for v in cells)/len(pairs) if pairs else None,percentile95=[draws[49],draws[1949]] if draws else None,status='supplementary exploratory association; different output width and target item; no causal claim')
    report['single_combined_matched_gap']=gaps
    (out/'supplementary_confidence_intervals.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()
