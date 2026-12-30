"""Calibrate on development ONLY, then score fixed weak predictors offline."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.benchmark_baselines import Prior,predict
from src.answer_protocol import canonical

def main():
    data=[json.loads(x) for x in (ROOT/'data/formal_candidate_v05/samples.jsonl').read_text(encoding='utf-8').splitlines()];gold={r['sample_id']:r['answer'] for r in [json.loads(x) for x in (ROOT/'data/private_gold/formal_candidate_v05.jsonl').read_text(encoding='utf-8').splitlines()]}
    dev=[r for r in data if r['split']=='development'];test=[r for r in data if r['split']!='development'];rows=[];methods=['all_rules','no_rules','random','keyword','always_active','constant_zero','surface','global_prior','game_prior','template_prior','rule_type_prior','participant_prior']
    for m in methods:
        prior=Prior(m).fit(dev,{r['sample_id']:gold[r['sample_id']] for r in dev}) if m.endswith('_prior') else None
        for seed in (range(20261213,20261243) if m=='random' else [20261213]):
            for r in test:
                a=prior.predict(r) if prior else predict(r,m,seed)
                try:correct=canonical(r,a)==canonical(r,gold[r['sample_id']]);valid=True
                except (ValueError,TypeError,ZeroDivisionError):correct=False;valid=False
                rows.append(dict(method=m,seed=seed,sample_id=r['sample_id'],task_type=r['task_type'],split=r['split'],correct=correct,shape_valid=valid,answer=a))
    groups=defaultdict(list)
    for r in rows:groups[(r['method'],r['task_type'],r['split'])].append(r['correct'])
    summary=[dict(method=m,task_type=t,split=s,observations=len(a),accuracy=sum(a)/len(a),random_seed_replicates=30 if m=='random' else 1) for (m,t,s),a in groups.items()]
    # Pair metrics require both members in evaluation. Dev/eval contrast is not
    # silently counted; IDs are joined, not guessed from aggregate accuracies.
    pairs=[json.loads(x) for x in (ROOT/'data/private_gold/formal_v05_contrast_gold.jsonl').read_text(encoding='utf-8').splitlines()];pred={(r['method'],r['seed'],r['sample_id']):r for r in rows};pairrows=[]
    for m in methods:
        for seed in (range(20261213,20261243) if m=='random' else [20261213]):
            for p in pairs:
                a=pred.get((m,seed,p['left']));b=pred.get((m,seed,p['right']))
                if a is None or b is None:continue
                aa=a['answer'];bb=b['answer'];rel=p['expected_relation']
                if rel=='equivariant':
                    mp=p['participant_map'];aa={mp[k]:v for k,v in aa.items()} if a['task_type']=='combined' else mp.get(aa,aa) if a['task_type']=='subject' else aa
                equal=sorted(aa)==sorted(bb) if a['task_type']=='identification' else aa==bb
                relation_correct=((not equal) if rel=='different' else equal) and a['shape_valid'] and b['shape_valid']
                pairrows.append(dict(method=m,seed=seed,pair_id=p['pair_id'],kind=p['kind'],pair_correct=a['correct'] and b['correct'],relation_correct=relation_correct,both_wrong_but_consistent=not a['correct'] and not b['correct'] and relation_correct))
    pairgroups=defaultdict(list)
    for r in pairrows:pairgroups[(r['method'],r['kind'])].append(r)
    pairsumm=[dict(method=m,kind=k,n=len(rs),pair_accuracy=sum(x['pair_correct'] for x in rs)/len(rs),semantic_response_accuracy=sum(x['relation_correct'] for x in rs)/len(rs),both_wrong_but_consistent=sum(x['both_wrong_but_consistent'] for x in rs)) for (m,k),rs in pairgroups.items()]
    out=ROOT/'results/formal_candidate_v05';out.mkdir(exist_ok=True)
    for name,rs in [('baseline_predictions',rows),('baseline_pair_scores',pairrows)]:
        (out/(name+'.jsonl')).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs),encoding='utf-8')
    report=dict(calibration_split='development ONLY',calibration_questions=len(dev),calibration_groups=len({r['group_id'] for r in dev}),evaluation_questions=len(test),evaluation_groups=len({r['group_id'] for r in test}),group_overlap=len({r['group_id'] for r in dev}&{r['group_id'] for r in test}),template_prior_ood_fallback='empty rule set / zero / false / first participant when no calibrated feature',task_scores=summary,pair_scores=pairsumm,random_note='30 fixed seeds, correlated replicates, not 30x independent test samples',rule_baselines_on_other_tasks='all/no/keyword/always-active map to documented zero/false/first-subject fallback; these are not substantive numeric solvers')
    (out/'baseline_audit.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k not in ('task_scores','pair_scores')},indent=2))
if __name__=='__main__':main()
