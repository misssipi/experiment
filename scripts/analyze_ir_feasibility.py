"""OFFLINE ONLY: private scoring and finite action-domain diagnostics.

Gold/reference access is confined here, after model inference. Witnesses must never
be fed to runtime verifier or repair. Finite pass is not universal equivalence.
"""
import ast
import collections
import csv
from fractions import Fraction
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'src'),str(ROOT/'scripts')]
from runtime import execute
from ir_tools import prepare
from build_development import reference

def action_domain(game,s):
    if game=='public_goods':
        for a in range(s['endowment']+1):
            for b in range(s['endowment']+1): yield dict(s,cA=a,cB=b)
    elif game=='trust':
        for sent in range(s['endowment']+1):
            for returned in range(s['multiplier']*sent+1): yield dict(s,sent=sent,returned=returned)
    else:
        for offer in range(s['pot']+1): yield dict(s,offer=offer)

def values_match(observed,expected):
    try: return all(Fraction(observed[k])==expected[k] for k in ['payoff_A','payoff_B'])
    except (KeyError,ValueError,ZeroDivisionError): return False

def main():
    directory=ROOT/'results/qwen_ir_feasibility'
    public={r['sample_id']:r for r in map(json.loads,(ROOT/'data/development_v02/samples.jsonl').read_text(encoding='utf-8').splitlines())}
    summaries={};details=[];errors=[];correct=[]
    raw_files=sorted(directory.glob('attempt-*.json'),key=lambda p:int(p.stem.split('-')[-1]))
    seen=set()
    for path in raw_files:
        record=json.loads(path.read_text(encoding='utf-8'))
        sid=record['sample_id'];mode=record['prompt_version'].removeprefix('ir-feasibility-v1-')
        if (sid,mode) in seen: raise ValueError('Duplicate successful response requires explicit policy')
        seen.add((sid,mode));row=public[sid]
        stats=summaries.setdefault(mode,collections.Counter())
        stats['responses']+=1
        item={'sample_id':sid,'game_type':row['game_type'],'rule_template_id':row['rule_template_id'],'mode':mode,'raw_file':str(path.relative_to(ROOT)),'gold_access':'offline_only','source_rule_spans':row['natural_language_rules']}
        try: document=json.loads(record['response']['choices'][0]['message']['content'])
        except (ValueError,KeyError,TypeError):
            item['error_type']=['E16_JSON'];details.append(item);continue
        stats['json_valid']+=1
        statements=document.get('program') if isinstance(document,dict) else None
        schema=isinstance(statements,list) and bool(statements) and all(isinstance(r,dict) and set(r)=={'id','target','expression','source_span'} and all(type(v) is str for v in r.values()) for r in statements)
        if not schema:
            item['error_type']=['E16_Schema'];details.append(item);continue
        stats['schema_fields_valid']+=1
        source_valid=all(bool(r['source_span']) and any(r['source_span'] in text for text in row['natural_language_rules']) for r in statements)
        stats['source_spans_valid']+=int(source_valid)
        item.update(predicted_rule_ir=document,source_spans_valid=source_valid)
        # Raw execution preserves statement order and expressions exactly. Stripping
        # provenance fields is the documented adapter, not a semantic correction.
        program=[{k:r[k] for k in ['id','target','expression']} for r in statements]
        try:
            observed=execute(row['game_state'],program)
            if not {'payoff_A','payoff_B'}<=set(observed): raise ValueError('Final outputs absent')
        except (ValueError,KeyError,TypeError,SyntaxError,ZeroDivisionError,RecursionError) as exc:
            item.update(error_type=['E16_Execution'],execution_error=type(exc).__name__);details.append(item);continue
        stats['raw_executable']+=1
        item['predicted_execution_trace']=observed
        expected=reference(row['game_type'],row['game_state'])
        matched=values_match(observed,expected)
        stats['current_payoff_correct']+=int(matched)
        item['current_payoff_correct']=matched
        try:
            compiled,_=prepare(document,row['game_state'],row['natural_language_rules'])
            execute(row['game_state'],compiled);stats['pipeline_valid']+=1;item['pipeline_valid']=True
        except (ValueError,KeyError,TypeError,SyntaxError,ZeroDivisionError): item['pipeline_valid']=False
        witness=None;checked=0
        for state in action_domain(row['game_type'],row['game_state']):
            checked+=1
            try: observed_probe=execute(state,program)
            except (ValueError,KeyError,TypeError,SyntaxError,ZeroDivisionError) as exc:
                witness={'state':state,'execution_error':type(exc).__name__,'provenance':'OFFLINE ORACLE DIAGNOSTIC ONLY'};break
            expected_probe=reference(row['game_type'],state)
            if not values_match(observed_probe,expected_probe):
                witness={'state':state,'observed':observed_probe,'expected':{k:str(v) for k,v in expected_probe.items()},'provenance':'OFFLINE ORACLE DIAGNOSTIC ONLY'};break
        item['finite_domain_states_checked']=checked
        if witness:
            stats['finite_domain_mismatch']+=1
            item.update(error_type=['semantic_mismatch_unlocalized'],offline_witness=witness,annotation_status='automatic_behavioral_witness; manual localization pending')
            state_reads=set()
            for statement in program:
                state_reads.update(n.id for n in ast.walk(ast.parse(statement['expression'],mode='eval')) if isinstance(n,ast.Name) and n.id in row['game_state'])
            if matched and not state_reads:
                stats['instance_specialization']+=1
                item['error_type']=['counterfactual_failure_instance_specialization']
                item['annotation_status']='May be valid for fixed-instance computation; exclude from confirmed semantic-error cohort.'
            else: errors.append(item)
        else:
            stats['finite_domain_pass']+=1
            item.update(verification_scope='finite_actions_fixed_parameters_only; not universal semantic correctness')
            correct.append(item)
        details.append(item)
    report={'kind':'offline_IR_feasibility_analysis','partial':len(details)<36,'planned_responses':36,'observed_responses':len(details),'by_mode':summaries,'details':details,'interpretation':'finite behavior diagnostics, not semantic proof or independent runtime verification'}
    (directory/'offline_analysis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    for filename,items in [('real_semantic_errors.jsonl',errors),('correct_rule_programs.jsonl',correct)]:
        (ROOT/'results'/filename).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in items),encoding='utf-8')
    with (ROOT/'results/error_taxonomy.csv').open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.writer(f);writer.writerow(['sample_id','mode','automatic_category','manual_status','evidence'])
        for item in details:
            writer.writerow([item['sample_id'],item['mode'],';'.join(item.get('error_type',[])) or 'finite_domain_pass','manual_review_pending',item['raw_file']])
    print(json.dumps({k:v for k,v in report.items() if k!='details'},indent=2))
if __name__=='__main__': main()
