"""Offline evaluation only. Fits priors without the evaluation group or pilot groups."""
import json
import statistics
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.shortcut_baselines import Majority,predict
from scripts.score_phase1 import score

SEEDS=[20261213+i for i in range(30)]
def read(path):return [json.loads(x) for x in (ROOT/path).read_text(encoding='utf-8').splitlines()]

def evaluate(public,gold,calibration=None):
    rows=[r for r in public if r['task_type']=='identification' and r['wording_id']=='canonical']
    ids={r['sample_id'] for r in rows};targets=[r for r in gold if r['sample_id'] in ids];gold_lookup={r['sample_id']:r['answer'] for r in gold}
    eval_groups={r['group_id'] for r in rows}
    summaries={};details={}
    for method in ('all_rules','no_rules','random','majority','keyword','always_active'):
        runs=[]
        for seed in (SEEDS if method=='random' else SEEDS[:1]):
            predictions=[]
            for row in rows:
                fit=None
                if method=='majority':
                    train=[r for r in (calibration if calibration is not None else public) if r['task_type']=='identification' and r['wording_id']=='canonical' and r['group_id'] not in (eval_groups if calibration is not None else {row['group_id']})]
                    fit=Majority().fit(train,{r['sample_id']:gold_lookup[r['sample_id']] for r in train})
                answer=predict(row,method,seed,fit)
                predictions.append(dict(sample_id=row['sample_id'],response_text=json.dumps({'answer':{'rule_ids':answer}})))
            result=score(predictions,targets)
            runs.append(dict(seed=seed,metrics=result['by_task']['identification'],by_game=result['by_game'],by_template=result['by_template']))
            if len(runs)==1:details[method]=dict(by_game=result['by_game'],by_template=result['by_template'],per_sample=result['rows'])
        metrics=runs[0]['metrics'].keys()
        summaries[method]={'runs':runs,'mean':{k:statistics.mean(r['metrics'][k] for r in runs) for k in metrics if isinstance(runs[0]['metrics'][k],(int,float))},
                           'sd':{k:statistics.stdev(r['metrics'][k] for r in runs) if len(runs)>1 else 0 for k in metrics if isinstance(runs[0]['metrics'][k],(int,float))}}
        for grouping in ('by_game','by_template'):
            summaries[method][grouping+'_across_seeds']={}
            for label,first in runs[0][grouping].items():
                numeric=[k for k,v in first.items() if isinstance(v,(int,float))]
                summaries[method][grouping+'_across_seeds'][label]={
                    'mean':{k:statistics.mean(r[grouping][label][k] for r in runs) for k in numeric},
                    'sd':{k:statistics.stdev(r[grouping][label][k] for r in runs) if len(runs)>1 else 0 for k in numeric}}
    distribution=[]
    for row in rows:
        n=len(gold_lookup[row['sample_id']]['rule_ids']);total=len(row['natural_language_rules'])
        distribution.append(dict(sample_id=row['sample_id'],group_id=row['group_id'],game=row['game_type'],template=row['rule_template_id'],
                                 positive=n,candidates=total,positive_fraction=n/total,all_selected=n==total))
    return dict(kind='deterministic_non_LLM_shortcut_evaluation',evaluation_questions=len(rows),seeds=SEEDS,
                calibration_policy='pilot groups all excluded' if calibration is not None else 'leave-one-group-out development cross-fitting; no evaluation-row gold in fit',
                summaries=summaries,first_seed_details=details,label_distribution=distribution,
                all_selected=sum(r['all_selected'] for r in distribution),mean_positive_fraction=statistics.mean(r['positive_fraction'] for r in distribution),
                mean_rule_positive_count=statistics.mean(r['positive'] for r in distribution),new_model_calls=0)

def main():
    folder=ROOT/'results/phase1_v04_audit';folder.mkdir(exist_ok=True)
    old=read('data/phase1_development/samples.jsonl');old_gold=read('data/private_gold/phase1_development.jsonl')
    new=read('data/phase1_development_v04/samples.jsonl');new_gold=read('data/private_gold/phase1_development_v04.jsonl')
    pilot=read('configs/phase1_pilot_v04/samples.jsonl');pilot_groups={r['group_id'] for r in pilot}
    for name,result in [('v03',evaluate(old,old_gold)),('v04',evaluate(new,new_gold)),('pilot_v04',evaluate(pilot,new_gold,[r for r in new if r['group_id'] not in pilot_groups]))]:
        (folder/f'shortcuts_{name}.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps({'version':name,'questions':result['evaluation_questions'],'all_selected':result['all_selected'],
                          'positive_fraction':result['mean_positive_fraction'],
                          'baseline_em':{k:v['mean']['end_to_end_accuracy'] for k,v in result['summaries'].items()}},ensure_ascii=False))
if __name__=='__main__':main()
