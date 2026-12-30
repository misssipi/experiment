"""Offline v4 scoring: v3 aggregation/equality unchanged; new frozen parser only."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import score_one,inspect_response

def score(samples,predictions,gold):
    lookup={r['sample_id']:r for r in samples};g={r['sample_id']:r for r in gold};pred={r['sample_id']:r for r in predictions}
    if len(pred)!=len(predictions) or not set(pred)<=set(lookup) or set(g)!=set(lookup):raise ValueError('Unknown, duplicate or missing sample/gold ID')
    rows=[]
    for sid,s in lookup.items():
        p=pred.get(sid,{});text=p.get('response_text');r=score_one(s,text,g[sid]['answer'])
        r.update(sample_id=sid,group_id=s['group_id'],rule_template_id=s['rule_template_id'],game_type=s['game_type'],task_type=s['task_type'],split=s.get('split','development'))
        if s['task_type']=='identification':
            actual=inspect_response(s,text);ps=set(actual['answer']) if actual['interpretable'] else set();gs=set(g[sid]['answer']);r.update(tp=len(ps&gs),fp=len(ps-gs),fn=len(gs-ps))
            r['identification_f1']=(2*r['tp']/(2*r['tp']+r['fp']+r['fn']) if 2*r['tp']+r['fp']+r['fn'] else 1.0) if actual['interpretable'] else 0.0
        rows.append(r)
    def agg(rs):
        n=len(rs);return dict(n=n,protocol_compliance=sum(x['protocol_valid'] for x in rs)/n if n else None,semantic_answer_accuracy=sum(x['semantic_correct'] for x in rs)/n if n else None,end_to_end_accuracy=sum(x['end_to_end_correct'] for x in rs)/n if n else None,interpretable=sum(x['interpretable'] for x in rs),semantic_correct=sum(x['semantic_correct'] for x in rs),end_to_end_correct=sum(x['end_to_end_correct'] for x in rs))
    report=dict(summary=agg(rows),rows=rows)
    for field in ('task_type','game_type','split','rule_template_id'):report['by_'+field]={k:agg([r for r in rows if r[field]==k]) for k in sorted({r[field] for r in rows})}
    core=[report['by_task_type'][t] for t in ('identification','single','combined') if t in report['by_task_type']]
    report['primary_core_task_macro_semantic_accuracy']=sum(x['semantic_answer_accuracy'] for x in core)/len(core) if core else None
    report['secondary_core_task_macro_end_to_end_accuracy']=sum(x['end_to_end_accuracy'] for x in core)/len(core) if core else None
    ids=[r for r in rows if r['task_type']=='identification']
    if ids:
        tp=sum(r['tp'] for r in ids);fp=sum(r['fp'] for r in ids);fn=sum(r['fn'] for r in ids)
        report['identification']=dict(macro_f1=sum(r['identification_f1'] for r in ids)/len(ids),micro_f1=2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 1.0,tp=tp,fp=fp,fn=fn)
    return report

def read(p):return [json.loads(x) for x in Path(p).read_text(encoding='utf-8').splitlines() if x.strip()]
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--samples',required=True);a.add_argument('--predictions',required=True);a.add_argument('--gold',required=True);a.add_argument('--output',required=True);p=a.parse_args();result=score(read(p.samples),read(p.predictions),read(p.gold));Path(p.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8');print(json.dumps(result['summary'],indent=2))
