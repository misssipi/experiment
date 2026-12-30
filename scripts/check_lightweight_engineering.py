"""Meaningful offline execution/provenance checks, never contacts a model."""
import json,sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.lightweight_ir import execute,expression,reads
from src.answer_protocol import score_one
OUT=ROOT/'results/lightweight_screening_v1'
def main():
    checks={}
    checks['exact_fraction']=expression('1/3+1/6',{})==Fraction(1,2)
    checks['categorical_action']=expression("aA=='C' and aB=='D'",{'aA':'C','aB':'D'}) is True
    checks['lazy_zero_denominator']=expression('1/0 if False else 0',{})==0
    for name,expr in [('no_attributes','x.y'),('no_import',"__import__('os')"),('no_index','x[0]')]:
        try:expression(expr,{});checks[name]=False
        except (ValueError,KeyError):checks[name]=True
    sample={'game_state':{},'participants':['A','B'],'natural_language_rules':[{'rule_id':'R1'},{'rule_id':'R2'},{'rule_id':'R3'}]}
    doc={'rules':[{'id':'R2','subject':'B','condition':'True','expression':'r_R1'},
        {'id':'R1','subject':'','condition':'True','expression':'1/3'},
        {'id':'R3','subject':'A','condition':'True','expression':'-r_R1'}]}
    checks['topological_transfer_no_double_count']=execute(doc,sample)['answer']=={'A':'-1/3','B':'1/3'}
    doc['rules'][1]['expression']='r_R2'
    try:execute(doc,sample);checks['cycle_rejected']=False
    except ValueError:checks['cycle_rejected']=True
    checks['existing_scorer_strict_numeric']=score_one({'task_type':'single'},'{"answer":"1/2"}','1/2')['semantic_correct']
    checks['E6_all_24_reference_agree']=all(r['matches_independent_reference'] for r in json.loads((OUT/'E6_oracle_execution.json').read_text(encoding='utf-8')))
    gold=json.loads((OUT/'diagnostic_inputs/evaluation_gold.json').read_text(encoding='utf-8'))
    jobs=json.loads((OUT/'decoupling_jobs.json').read_text(encoding='utf-8'));closure=[]
    for job in jobs:
        if job['condition'] not in ('E2','local'):continue
        public=json.loads(job['messages'][1]['content']);required=set(public['target_rule_ids']);available={r['rule_id'] for r in public['natural_language_rules']}
        expected={r['id']:r for r in gold[job['instance_id']]['oracle_ir']['rules']}
        pending=list(required);state_fields=set()
        while pending:
            rid=pending.pop();r=expected[rid]
            for name in reads(r['condition'])|reads(r['expression']):
                if name.startswith('r_R'):
                    dep=name[2:]
                    if dep not in required:required.add(dep);pending.append(dep)
                else:state_fields.add(name)
        missing_rules=required-available;missing_state=state_fields-set(public['game_state'])
        closure.append({'job_id':job['job_id'],'missing_rule_ids':sorted(missing_rules),'missing_inputs':sorted(missing_state),
                        'context_rules':len(available),'target_rules':len(public['target_rule_ids'])})
    checks['public_context_complete_against_offline_diagnostic']=all(not r['missing_rule_ids'] and not r['missing_inputs'] for r in closure)
    result={'checks':checks,'all_pass':all(checks.values()),'closure':closure,
            'note':'Oracle dependency checks are offline validation of a public-only context selection algorithm; no oracle data goes into E2/E3/E5 prompts.'}
    (OUT/'engineering_checks.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(checks));print('missing',[(r['job_id'],r['missing_rule_ids'],r['missing_inputs']) for r in closure if r['missing_rule_ids'] or r['missing_inputs']])
    assert all(checks.values())
if __name__=='__main__':main()
