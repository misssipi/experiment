"""OFFLINE real-result pipeline: scoring, contrasts, paired statistics, review.

No model calls. Requires actual response files; engineering fixtures are only
used in unit tests, never written as model evidence.
"""
from collections import Counter,defaultdict
from itertools import combinations,product
import argparse
import json
import hashlib
from pathlib import Path
import random
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_protocol_v4 import score
from src.task_answer_protocol import inspect_response
CORE=('identification','single','combined')

def read(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
def paired_statistics(left,right,cluster='rule_template_id',seed=20261215,repetitions=2000):
    a={r['sample_id']:r for r in left};b={r['sample_id']:r for r in right}
    if len(a)!=len(left) or len(b)!=len(right) or set(a)!=set(b) or not a:raise ValueError('Paired sample IDs required')
    groups=defaultdict(lambda:dict(n=Counter(),diff=Counter()));gamegroups=defaultdict(lambda:dict(n=Counter(),diff=Counter()))
    for sid,r in a.items():
        s=b[sid]
        if any(r[k]!=s[k] for k in ('task_type','group_id','rule_template_id','game_type')):raise ValueError('Pair metadata mismatch')
        task=r['task_type']
        if task not in CORE:continue
        delta=int(s['semantic_correct'])-int(r['semantic_correct'])
        for item in (groups[r[cluster]],gamegroups[r['game_type']]):item['n'][task]+=1;item['diff'][task]+=delta
    def statistic(items):
        n=Counter();diff=Counter()
        for item in items:n.update(item['n']);diff.update(item['diff'])
        tasks=[t for t in CORE if n[t]]
        return sum(diff[t]/n[t] for t in tasks)/len(tasks) if tasks else 0.0
    cells=list(groups.values());observed=statistic(cells);rng=random.Random(seed);bootstrap=sorted(statistic([rng.choice(cells) for _ in cells]) for _ in range(repetitions))
    # Family-level exact sign flips: six groups yield coarse p values. This is
    # deliberately separate from the more granular template bootstrap interval.
    n=Counter()
    for cell in gamegroups.values():n.update(cell['n'])
    tasks=[t for t in CORE if n[t]];contributions=[sum(cell['diff'][t]/n[t] for t in tasks)/len(tasks) for cell in gamegroups.values()] if tasks else []
    null=[sum(s*x for s,x in zip(signs,contributions)) for signs in product((-1,1),repeat=len(contributions))]
    p=sum(abs(x)>=abs(observed)-1e-12 for x in null)/len(null) if null else 1.0
    return dict(estimand='core-task macro semantic accuracy(right)-accuracy(left)',observed_difference=observed,cluster=cluster,clusters=len(cells),percentile_95_interval=[bootstrap[int(.025*(repetitions-1))],bootstrap[int(.975*(repetitions-1))]],seed=seed,repetitions=repetitions,game_family_signflip_p=p,game_families=len(contributions),inference_warning='Template interval can understate shared-game dependence. Family sign flips assume exchangeability and have coarse resolution with six games; neither proves a causal complexity effect.')

def contrast_scores(samples,predictions,scored,pairs):
    lookup={r['sample_id']:r for r in samples};texts={r['sample_id']:r['response_text'] for r in predictions};scores={r['sample_id']:r for r in scored};parsed={sid:inspect_response(s,texts.get(sid)) for sid,s in lookup.items()};rows=[]
    for p in pairs:
        if p['left'] not in lookup or p['right'] not in lookup:continue
        a,b=parsed[p['left']],parsed[p['right']];valid=a['interpretable'] and b['interpretable'];equal=False
        if valid:
            aa,bb=a['answer'],b['answer']
            if p['expected_relation']=='equivariant':
                mp=p['participant_map'];task=lookup[p['left']]['task_type'];aa={mp[k]:x for k,x in aa.items()} if task=='combined' else mp[aa] if task=='subject' else aa
            equal=aa==bb
        relation=valid and ((not equal) if p['expected_relation']=='different' else equal)
        ac=scores[p['left']]['semantic_correct'];bc=scores[p['right']]['semantic_correct']
        rows.append(dict(pair_id=p['pair_id'],kind=p['kind'],expected_relation=p['expected_relation'],pair_correct=ac and bc,relation_correct=relation,both_wrong_but_consistent=not ac and not bc and relation,interpretable_both=bool(valid)))
    grouped=defaultdict(list)
    for r in rows:grouped[r['kind']].append(r)
    summary={k:dict(n=len(rs),pair_accuracy=sum(r['pair_correct'] for r in rs)/len(rs),relation_accuracy=sum(r['relation_correct'] for r in rs)/len(rs),both_wrong_but_consistent=sum(r['both_wrong_but_consistent'] for r in rs)) for k,rs in grouped.items()}
    changes=[r for r in rows if r['expected_relation']=='different'];summary['all_semantic_change_pairs']=dict(n=len(changes),contrastive_accuracy=sum(r['pair_correct'] for r in changes)/len(changes) if changes else None,semantic_change_response_accuracy=sum(r['relation_correct'] for r in changes)/len(changes) if changes else None)
    return dict(rows=rows,summary=summary)

def main(allow_partial=False):
    freeze=ROOT/'data/benchmark_v1/freeze_manifest.json'
    if freeze.exists():
        locked=json.loads(freeze.read_text(encoding='utf-8'))
        if any(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h for p,h in locked['scoring_source_hashes'].items()):raise SystemExit('Scoring source differs from frozen release; use a new version and correction report.')
    raw=ROOT/'results/formal_v05_raw/predictions.jsonl'
    if not raw.exists():raise SystemExit('No real formal responses. No scores or synthetic evidence generated.')
    allrows=read(raw);preds=[r for r in allrows if r['stage']=='formal'];samples=read(ROOT/'configs/formal_v05/samples.jsonl');ids={r['sample_id'] for r in samples};plan=json.loads((ROOT/'configs/formal_v05/plan.json').read_text(encoding='utf-8'))
    expected={(r['model'],r['method']) for r in read(ROOT/'configs/formal_v05/requests.jsonl') if r['stage']=='formal'};buckets={key:[r for r in preds if (r['model'],r['method'])==key] for key in expected}
    complete=all(len(rs)==len(ids) and {r['sample_id'] for r in rs}==ids for rs in buckets.values())
    if not complete and not allow_partial:raise SystemExit('Formal batch incomplete; use --allow-partial only for explicit diagnostic results.')
    private=ROOT/'data/private_gold/benchmark_v1' if freeze.exists() else ROOT/'data/private_gold'
    gold_path=private/'answers.jsonl' if freeze.exists() else private/'formal_candidate_v05.jsonl'
    gold=[r for r in read(gold_path) if r['sample_id'] in ids];goldmap={r['sample_id']:r for r in gold};publicmap={r['sample_id']:r for r in samples};pairs=read(private/('contrast_gold.jsonl' if freeze.exists() else 'formal_v05_contrast_gold.jsonl'));results={};contrasts={};queue=[]
    structural={r['template_id']:r for r in json.loads((private/('structural_signatures.json' if freeze.exists() else 'formal_v05_structural_signatures.json')).read_text(encoding='utf-8'))};factor_results={}
    for (model,method),rs in sorted(buckets.items()):
        key=model+'|'+method;result=score(samples,rs,gold);results[key]=result;contrasts[key]=contrast_scores(samples,rs,result['rows'],pairs);submitted={r['sample_id']:r for r in rs}
        strata=defaultdict(lambda:defaultdict(list))
        for row in result['rows']:
            sample=publicmap[row['sample_id']];meta=structural[sample['rule_template_id']];difficulty='base_low' if meta['dependency_depth']<=3 and meta['payoff_atom_count']<=8 else 'composed_medium' if meta['dependency_depth']<=4 else 'composed_high'
            for field,value in [('difficulty',difficulty),('dependency_depth',meta['dependency_depth']),('payoff_atom_count',meta['payoff_atom_count']),('conditional_rule_count',meta['conditional_rule_count']),('participants',len(sample['participants'])),('structural_coupling_edges',len(meta.get('cross_participant_structural_coupling_edges',[]))),('max_input_integer_digits',max((len(str(x)) for x in sample['game_state'].values() if type(x)is int),default=0))]:strata[field][str(value)].append(row)
            for value in meta['interaction_types']:strata['interaction_type'][value].append(row)
            if row['task_type']=='single':
                from fractions import Fraction
                strata['single_gold_zero'][str(Fraction(goldmap[row['sample_id']]['answer'])==0)].append(row)
        factor_results[key]={field:{value:dict(n=len(items),semantic_answer_accuracy=sum(r['semantic_correct'] for r in items)/len(items),protocol_compliance=sum(r['protocol_valid'] for r in items)/len(items),end_to_end_accuracy=sum(r['end_to_end_correct'] for r in items)/len(items),template_count=len({r['rule_template_id'] for r in items}),group_count=len({r['group_id'] for r in items})) for value,items in cells.items()} for field,cells in strata.items()}
        for row in result['rows']:
            if not row['semantic_correct']:
                sid=row['sample_id'];s=publicmap[sid];g=goldmap[sid];queue.append(dict(sample_id=sid,model=model,method=method,task_type=s['task_type'],rules=s['natural_language_rules'],state=s['game_state'],question=s['question'],expected=g['answer'],raw_response=submitted.get(sid,{}).get('response_text'),error_status='missing_or_uninterpretable' if not row['interpretable'] else 'observed_answer_mismatch_cause_requires_source_review',causal_annotation='not inferred automatically',gold_offline_only=True))
    comparisons=[]
    directs=sorted(k for k in results if k.endswith('|direct'))
    for left,right in combinations(directs,2):comparisons.append(dict(left=left,right=right,**paired_statistics(results[left]['rows'],results[right]['rows'])))
    for key in sorted(results):
        if key.endswith('|step_by_step'):
            left=key.replace('|step_by_step','|direct');comparisons.append(dict(left=left,right=key,**paired_statistics(results[left]['rows'],results[key]['rows'])))
    ordered=sorted(range(len(comparisons)),key=lambda i:comparisons[i]['game_family_signflip_p']);last=0.0
    for rank,index in enumerate(ordered):last=max(last,min(1.0,comparisons[index]['game_family_signflip_p']*(len(ordered)-rank)));comparisons[index]['holm_adjusted_family_signflip_p']=last
    out=ROOT/'results/formal_v05';out.mkdir(exist_ok=True)
    report=dict(complete=complete,partial_diagnostic=not complete,dataset_sha256=plan['dataset_sha256'],request_sha256=plan['request_sha256'],methods={k:dict(summary=v['summary'],primary_core_task_macro_semantic_accuracy=v['primary_core_task_macro_semantic_accuracy'],by_task=v['by_task_type'],by_game=v['by_game_type'],by_split=v['by_split']) for k,v in results.items()},paired_comparisons=comparisons,cost=json.loads((ROOT/'results/formal_v05_raw/cost_report.json').read_text(encoding='utf-8')),limitations=plan['limitations'])
    for name,obj in [('summary',report),('scored_rows',results),('contrasts',contrasts),('complexity_interaction_strata',factor_results)]: (out/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'error_review_queue.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in queue),encoding='utf-8');print(json.dumps(dict(complete=complete,method_cells=len(results),wrong_or_missing=len(queue),cost=report['cost']),ensure_ascii=False,indent=2))

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--allow-partial',action='store_true');main(a.parse_args().allow_partial)
