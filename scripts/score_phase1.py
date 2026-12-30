"""Offline scoring; missing/invalid outputs remain in the end-to-end denominator."""
import argparse
import json
import re
import sys
from fractions import Fraction
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT))
from src.phase1_protocol import parse_response

def numeric(value):
    if type(value) not in (str,int) or len(str(value))>128: raise ValueError('Exact number required')
    if type(value) is str and not re.fullmatch(r'[+-]?(?:[0-9]+/[+-]?[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',value):
        raise ValueError('Bounded integer/fraction/decimal notation required; no exponent expansion')
    return Fraction(value)

def score(predictions,gold):
    expected={r['sample_id']:r for r in gold}
    if len(expected)!=len(gold): raise ValueError('Duplicate gold ID')
    lookup={}
    for row in predictions:
        sid=row['sample_id']
        if sid not in expected or sid in lookup: raise ValueError('Unknown/duplicate prediction ID')
        lookup[sid]=row
    rows=[]
    for sid,g in expected.items():
        pred=lookup.get(sid); parsed=parse_response(pred.get('response_text')) if pred else {'json_valid':False,'protocol_valid':False}
        actual=parsed.get('answer'); target=g['answer']; valid=False; exact=False; partial={}
        if g['task_type']=='identification':partial={'tp':0,'fp':0,'fn':len(target['rule_ids'])}
        try:
            if not parsed['protocol_valid'] or not isinstance(actual,dict) or set(actual)!=set(target): raise ValueError('Answer fields')
            task=g['task_type']
            if task=='identification':
                ids=actual['rule_ids']
                if not isinstance(ids,list) or any(type(k) is not str for k in ids) or len(ids)!=len(set(ids)): raise ValueError('Rule IDs')
                p,t=set(ids),set(target['rule_ids']); tp=len(p&t)
                precision=tp/len(p) if p else float(not t); recall=tp/len(t) if t else float(not p)
                partial={'precision':precision,'recall':recall,'f1':2*precision*recall/(precision+recall) if precision+recall else 0.0,
                         'tp':tp,'fp':len(p-t),'fn':len(t-p)}
                exact=p==t
            elif task=='condition':
                if type(actual['active']) is not bool: raise ValueError('Boolean')
                exact=actual==target
            else:
                deltas=[abs(numeric(actual[k])-numeric(v)) for k,v in target.items()]
                exact=all(x==0 for x in deltas)
                partial={'mae':str(sum(deltas,Fraction(0))/len(deltas)),
                         'participant_exact':sum(x==0 for x in deltas)/len(deltas),
                         'numeric_fields':len(deltas),'numeric_correct_fields':sum(x==0 for x in deltas)}
            valid=True
        except (ValueError,TypeError,ZeroDivisionError,KeyError,OverflowError): pass
        rows.append({'sample_id':sid,'group_id':g['group_id'],'rule_template_id':g['rule_template_id'],'game_type':g['game_type'],
                     'task_type':g['task_type'],'submitted':pred is not None,'json_valid':parsed['json_valid'],
                     'protocol_valid':parsed['protocol_valid'],'answer_schema_valid':valid,'correct':bool(exact and valid),**partial})
    def aggregate(items):
        n=len(items); valid=sum(r['answer_schema_valid'] for r in items); correct=sum(r['correct'] for r in items)
        result={'total':n,'submitted':sum(r['submitted'] for r in items),'json_valid':sum(r['json_valid'] for r in items),
                'protocol_valid':sum(r['protocol_valid'] for r in items),'answer_schema_valid':valid,'correct':correct,
                'end_to_end_accuracy':correct/n if n else None,'accuracy_given_valid_answer':correct/valid if valid else None,
                'accuracy_given_valid_protocol':correct/sum(r['protocol_valid'] for r in items) if any(r['protocol_valid'] for r in items) else None}
        if items and all(r['task_type']=='identification' for r in items):
            for key in ('precision','recall','f1'):
                result['end_to_end_macro_'+key]=sum(r.get(key,0) for r in items)/n
            tp=sum(r['tp'] for r in items);fp=sum(r['fp'] for r in items);fn=sum(r['fn'] for r in items)
            result.update(tp=tp,fp=fp,fn=fn,micro_precision=tp/(tp+fp) if tp+fp else float(fn==0),
                          micro_recall=tp/(tp+fn) if tp+fn else float(fp==0),
                          micro_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 1.0)
        numeric_rows=[r for r in items if 'mae' in r]
        if numeric_rows:
            result['mae_given_valid_numeric_answer']=str(sum((Fraction(r['mae']) for r in numeric_rows),Fraction(0))/len(numeric_rows))
            result['numeric_mae_denominator']=len(numeric_rows)
            result['field_accuracy_given_valid_numeric_answer']=sum(r['numeric_correct_fields'] for r in numeric_rows)/sum(r['numeric_fields'] for r in numeric_rows)
        return result
    return {'summary':aggregate(rows),'by_task':{t:aggregate([r for r in rows if r['task_type']==t]) for t in sorted({r['task_type'] for r in rows})},
            'by_game':{t:aggregate([r for r in rows if r['game_type']==t]) for t in sorted({r['game_type'] for r in rows})},
            'by_template':{t:aggregate([r for r in rows if r['rule_template_id']==t]) for t in sorted({r['rule_template_id'] for r in rows})},
            'by_group':{t:aggregate([r for r in rows if r['group_id']==t]) for t in sorted({r['group_id'] for r in rows})},
            'by_game_task':{game+'/'+task:aggregate([r for r in rows if r['game_type']==game and r['task_type']==task])
                            for game,task in sorted({(r['game_type'],r['task_type']) for r in rows})},'rows':rows}

def read(path): return [json.loads(x) for x in Path(path).read_text(encoding='utf-8').splitlines() if x.strip()]
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('predictions');ap.add_argument('--gold',default='data/private_gold/phase1_development.jsonl');ap.add_argument('--output',required=True)
    args=ap.parse_args(); result=score(read(args.predictions),read(args.gold));Path(args.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result['summary'],ensure_ascii=False,indent=2))
