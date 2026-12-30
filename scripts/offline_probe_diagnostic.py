"""ORACLE diagnostic evaluator. Never called by runtime verifier/repair."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from probe_selection import select_all,behavior
from build_development import reference
from fractions import Fraction

if __name__=='__main__':
    public={r['sample_id']:r for r in map(json.loads,(ROOT/'data/development_v02/samples.jsonl').read_text(encoding='utf-8').splitlines())}
    cases=[json.loads(l) for l in (ROOT/'results/real_semantic_errors.jsonl').read_text(encoding='utf-8').splitlines()]
    rows=[]
    for case in cases:
        item=public[case['sample_id']];program=[{k:r[k] for k in ['id','target','expression']} for r in case['predicted_rule_ir']['program']]
        for seed in range(5):
            selected=select_all(item['game_type'],item['game_state'],program,seed,budget=3)
            # Oracle used HERE only, after selection has returned.
            for method,indices in selected['orders'].items():
                found=None
                for rank,index in enumerate(indices,1):
                    state=selected['pool'][index];pred=behavior(program,state);gold=reference(item['game_type'],state)
                    mismatch=pred==('ERROR',) or any(Fraction(v)!=gold[k] for v,k in zip(pred,['payoff_A','payoff_B']))
                    if mismatch and found is None: found=rank
                rows.append({'sample_id':case['sample_id'],'mode':case['mode'],'seed':seed,'method':method,'detected':found is not None,'first_difference':found,'probe_budget':selected['budget'],'candidate_count':len(selected['pool']),'search_executions':selected['search_executions']})
    summary={}
    for method in ['random','boundary','generic_mutation','typed_coverage','mutation_plus_typed']:
        group=[r for r in rows if r['method']==method];summary[method]={'detected_case_seeds':sum(r['detected'] for r in group),'case_seeds':len(group)}
    report={'kind':'ORACLE_DIAGNOSTIC_NOT_RUNTIME_SEMANTIC_VERIFICATION','cases':len(cases),'seeds':5,'summary':summary,'details':rows,
      'limits':'Same 3 simple structures, repeated error families, no held-out operators; public template types hand-defined. No reliable verifier or repair measured. No innovation claim.'}
    dest=ROOT/'results/offline_probe';dest.mkdir(exist_ok=True)
    (dest/'diagnostic.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='details'},indent=2))
