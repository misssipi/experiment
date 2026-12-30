"""OFFLINE real-response scoring, paired analysis and review queue. Never feedback."""
import argparse
from collections import Counter,defaultdict
from datetime import datetime,timezone,timedelta
from decimal import Decimal
from fractions import Fraction
import json
import math
from pathlib import Path
import sqlite3
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.score_phase1 import score
from scripts.phase1_statistics import paired_bootstrap

RAW=ROOT/'results/phase1_pilot_v04_raw';OUT=ROOT/'results/phase1_pilot_v04'
def read(path):return [json.loads(x) for x in path.read_text(encoding='utf-8').splitlines() if x.strip()]
def save(name,obj): (OUT/name).write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def paired(left,right):
    a={r['sample_id']:r for r in left};b={r['sample_id']:r for r in right}
    table=Counter((r['correct'],b[s]['correct']) for s,r in a.items())
    improved=table[False,True];regressed=table[True,False];n=improved+regressed
    p=min(1,2*sum(math.comb(n,k) for k in range(min(improved,regressed)+1))/2**n) if n else 1.0
    group_left=[dict(r,rule_template_id=r['group_id']) for r in left]
    group_right=[dict(r,rule_template_id=r['group_id']) for r in right]
    group_bootstrap=paired_bootstrap(group_left,group_right)
    group_bootstrap.update(unit='group_id',estimand='macro-state-group accuracy(right)-accuracy(left)',warning='State groups share templates; descriptive sensitivity interval, not independent-cluster proof.')
    return dict(both_correct=table[True,True],incorrect_to_correct=improved,correct_to_incorrect=regressed,
                both_incorrect=table[False,False],accuracy_difference=(improved-regressed)/len(a),
                template_cluster_bootstrap=paired_bootstrap(left,right),
                state_group_bootstrap=group_bootstrap,
                exploratory_mcnemar_exact_p=p,
                inference_caveat='Discordant-item test ignores shared templates; p is descriptive only. One sampled output per setting cannot establish stable superiority.')

def run(allow_partial=False):
    OUT.mkdir(exist_ok=True)
    plan=json.loads((ROOT/'configs/phase1_pilot_v04/plan.json').read_text(encoding='utf-8'))
    public=read(ROOT/'configs/phase1_pilot_v04/samples.jsonl');lookup={r['sample_id']:r for r in public}
    gold_all=read(ROOT/'data/private_gold/phase1_development_v04.jsonl');gold=[r for r in gold_all if r['sample_id'] in lookup];glookup={r['sample_id']:r for r in gold}
    predictions={method:read(RAW/(method+'.jsonl')) if (RAW/(method+'.jsonl')).exists() else [] for method in plan['methods']}
    if not allow_partial and any(len(r)!=72 for r in predictions.values()):raise SystemExit('Real response batch not complete; refusing to present an interim analysis as final.')
    scores={method:score(rows,gold) for method,rows in predictions.items()}
    for method,result in scores.items():save(method+'_scores.json',result)
    comparison=paired(scores['direct']['rows'],scores['step_by_step']['rows']);save('paired.json',comparison)
    meta=json.loads((ROOT/'results/phase1_v04_audit/template_diversity.json').read_text(encoding='utf-8'))['templates'];meta={r['template_id']:r for r in meta}
    raw_lookup={(r['sample_id'],method):r for method,rows in predictions.items() for r in rows}
    cost={};queue=[];complexity={}
    for method,result in scores.items():
        tokens=Counter();cost_original=Decimal(0);unknown_usage=0
        for raw in predictions[method]:
            u=raw.get('usage') or {};inp=u.get('prompt_tokens');out=u.get('completion_tokens');cached=(u.get('prompt_tokens_details') or {}).get('cached_tokens',0)
            if type(inp)is not int or type(out)is not int:unknown_usage+=1;continue
            if type(cached)is not int:cached=0
            tokens.update(input=inp,output=out,cached_input=cached)
            cost_original+=(Decimal(inp-cached)*Decimal('0.2')+Decimal(cached)*Decimal('0.04')+Decimal(out)*Decimal('0.8'))/1000000
        cost[method]=dict(input_tokens=tokens['input'],output_tokens=tokens['output'],cached_input_tokens=tokens['cached_input'],
                          estimated_original_price_cny=str(cost_original),unknown_usage=unknown_usage,submitted=len(predictions[method]))
        buckets=defaultdict(lambda:defaultdict(list))
        for row in result['rows']:
            sample=lookup[row['sample_id']];ann=meta[row['rule_template_id']]
            for feature in ('payoff_atom_count','conditional_rule_count','dependency_depth','participants','arithmetic_operator_count'):
                buckets[feature][str(ann[feature])].append(row)
            for interaction in ann['interaction_types']:buckets['interaction_types'][interaction].append(row)
            maxdigits=max((len(str(v)) for v in sample['game_state'].values() if type(v)is int),default=0)
            buckets['max_input_integer_digits'][str(maxdigits)].append(row)
            if not row['correct']:
                raw=raw_lookup.get((row['sample_id'],method),{});expected=glookup[row['sample_id']]['answer'];actual=(raw.get('parse') or {}).get('answer')
                types=['A_output_protocol'] if not row['answer_schema_valid'] else ['B_rule_identification','K_cause_uncertain'] if row['task_type']=='identification' else ['C_condition_truth','K_cause_uncertain'] if row['task_type']=='condition' else ['K_cause_uncertain']
                queue.append(dict(sample_id=row['sample_id'],method=method,group_id=row['group_id'],game_type=row['game_type'],template=row['rule_template_id'],task=row['task_type'],
                                  source_rules=sample['natural_language_rules'],state=sample['game_state'],question=sample['question'],raw_response=raw.get('response_text'),
                                  expected_answer=expected,actual_answer=actual,initial_error_types=types,
                                  evidence='Observed output mismatch only; causal labels require review of visible statements.',
                                  affected_rule_ids=sorted(set((actual or {}).get('rule_ids',[]))^set(expected.get('rule_ids',[]))) if isinstance(actual,dict) and isinstance(actual.get('rule_ids',[]),list) else [],
                                  attribution_confidence='observable_outcome_only; cause_undetermined',independent_human_review=False))
        complexity[method]={feature:{value:dict(total=len(rows),correct=sum(r['correct'] for r in rows),accuracy=sum(r['correct'] for r in rows)/len(rows),
                                              template_count=len({r['rule_template_id'] for r in rows}),templates=sorted({r['rule_template_id'] for r in rows}))
                                      for value,rows in cells.items()} for feature,cells in buckets.items()}
    save('cost_by_method.json',cost);save('complexity_groups.json',complexity)
    (OUT/'review_queue.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in queue),encoding='utf-8')
    summary=dict(experiment_kind='real_Qwen_development_pilot_not_formal_multimodel',data_version=plan['data_version'],dataset_sha256=plan['dataset_sha256'],
                 request_sha256=plan['request_sha256'],planned_samples=72,groups=36,templates=18,complete=all(len(v)==72 for v in predictions.values()),
                 methods={m:r['summary'] for m,r in scores.items()},by_task={m:r['by_task'] for m,r in scores.items()},
                 by_game={m:r['by_game'] for m,r in scores.items()},paired=comparison,cost=cost,wrong_responses=len(queue),
                 limitations=['same Qwen snapshot','one output per setting','36 correlated states,18 templates','development not held-out formal','same Agent annotations, no independent human review','complexity/game/output dimensions confounded'])
    save('summary.json',summary)
    with sqlite3.connect(RAW/'calls.sqlite3') as db:
        attempts=db.execute('SELECT id,status,stamp,reserved,charged,tokens FROM calls WHERE phase=?',(plan['phase'],)).fetchall()
    attempt_report=[dict(attempt_id=i,status=status,utc=datetime.fromtimestamp(stamp,timezone.utc).isoformat(),
                         shanghai=datetime.fromtimestamp(stamp,timezone(timedelta(hours=8))).isoformat(),reservation_cny=reserved,
                         conservative_known_charge_cny=charge,usage=json.loads(usage) if usage else None) for i,status,stamp,reserved,charge,usage in attempts]
    save('network_attempts.json',attempt_report)
    print(json.dumps(dict(methods=summary['methods'],by_task=summary['by_task'],paired=comparison,cost=cost,wrong_responses=len(queue)),ensure_ascii=False,indent=2))
    return summary

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--allow-partial',action='store_true');a=p.parse_args();run(a.allow_partial)
