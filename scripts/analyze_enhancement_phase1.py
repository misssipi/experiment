"""Offline scoring/statistics for sealed prompt experiments; never calls a model."""
import argparse
from collections import Counter,defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.answer_protocol import score_one
OUT=ROOT/'results/enhancement_phase1_v1'
METHODS=('B0','B1','B2','M2');CORE=('identification','single','combined')
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def write(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def table(h,rows):return '\n'.join(['| '+' | '.join(h)+' |','| '+' | '.join(['---']*len(h))+' |']+['| '+' | '.join(map(str,r))+' |' for r in rows])
def summary(rows):
    n=len(rows);c=sum(r['semantic_correct'] for r in rows)
    out={'n':n,'correct':c,'incorrect':n-c,'accuracy':c/n if n else None,'protocol_valid':sum(r['protocol_valid'] for r in rows),'truncated':sum(r['truncated'] for r in rows)}
    for field in ('input_tokens','output_tokens','wall_seconds'):
      xs=sorted(r[field] for r in rows)
      out[field]={'sum':sum(xs),'mean':statistics.mean(xs) if xs else None,'median':statistics.median(xs) if xs else None,'p95':xs[math.ceil(.95*n)-1] if n else None}
    out['thinking_tokens']=None;return out
def paired(a,b):
    ids=sorted(set(a)&set(b));u=sum(not a[i] and b[i] for i in ids);d=sum(a[i] and not b[i] for i in ids);bc=sum(a[i] and b[i] for i in ids);bw=len(ids)-u-d-bc;n=u+d
    return {'n':len(ids),'both_correct':bc,'wrong_to_correct':u,'correct_to_wrong':d,'both_wrong':bw,'repair_rate':u/(u+bw) if u+bw else None,'degradation_rate':d/(bc+d) if bc+d else None,'net_change':(u-d)/len(ids) if ids else None,'mcnemar_exact_supplementary':min(1,2*sum(math.comb(n,k) for k in range(min(u,d)+1))/2**n) if n else 1,'sample_ids':ids}
def cluster_interval(a,b,lookup,cluster,metric):
    ids=sorted(set(a)&set(b));groups=defaultdict(list)
    for sid in ids:groups[lookup[sid][cluster]].append(sid)
    keys=sorted(groups);rng=random.Random(20261216);diff=[]
    for _ in range(5000):
      selected=[sid for _ in keys for sid in groups[rng.choice(keys)]]
      if metric=='core_macro':
        vals=[]
        for t in CORE:
          sub=[sid for sid in selected if lookup[sid]['task_type']==t]
          if sub:vals.append(statistics.mean(int(b[s])-int(a[s]) for s in sub))
        if len(vals)<3:continue
        diff.append(statistics.mean(vals))
      else:diff.append(statistics.mean(int(b[s])-int(a[s]) for s in selected))
    diff.sort();return {'cluster':cluster,'clusters':len(keys),'replicates_used':len(diff),'paired_difference_95ci':[diff[int(.025*len(diff))],diff[min(len(diff)-1,int(.975*len(diff)))]] if diff else None,'exploratory':True}

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--stage',choices=['smoke','formal'],default='smoke');args=parser.parse_args()
    assert not (OUT/'worker.lock').exists(),'Worker active; score only after exit'
    assert (OUT/(args.stage+'_completion.json')).exists(),'Stage incomplete; no outcome report'
    jobs=read(OUT/('smoke_jobs.json' if args.stage=='smoke' else 'jobs.json'));lookup={r['sample_id']:r for name in ('main','supplemental','accounting','smoke') for r in jl(OUT/'public'/(name+'.jsonl'))};gold={r['sample_id']:r for r in jl(OUT/'offline_reference/gold.jsonl')}
    seal=read(OUT/'preparation_seal.json');assert all(hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==h for p,h in seal['sha256'].items())
    rows=[]
    for j in jobs:
      p=OUT/'raw'/args.stage/(j['job_id']+'.json');r=read(p);assert r['status']=='received';s=lookup[j['sample_id']];msg=r['response'].get('message',{})
      score=score_one(s,msg.get('content',''),gold[s['sample_id']]['answer']);resp=r['response']
      rows.append({'sample_id':s['sample_id'],'group_id':s['group_id'],'template_id':s['rule_template_id'],'task':s['task_type'],'game':s['game_type'],'cohort':s['cohort'],'wording_id':s['wording_id'],'method':j['method'],**score,'input_tokens':resp.get('prompt_eval_count',0),'output_tokens':resp.get('eval_count',0),'thinking_tokens':None,'thinking_characters':len(msg.get('thinking','')),'content_characters':len(msg.get('content','')),'truncated':resp.get('done_reason')=='length','wall_seconds':r['wall_seconds'],'raw_path':p.relative_to(ROOT).as_posix()})
    path=OUT/('smoke_scored_rows.csv' if args.stage=='smoke' else 'enhancement_phase1_scored_rows.csv')
    with path.open('w',encoding='utf-8-sig',newline='') as f:
      w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    write(args.stage+'_scored_rows.json',rows)
    if args.stage=='smoke':
      receipt={'purpose':'engineering only; not method effectiveness','received':len(rows),'model_attempts':len(rows),'protocol_valid':sum(r['protocol_valid'] for r in rows),'interpretable':sum(r['interpretable'] for r in rows),'truncated':sum(r['truncated'] for r in rows),'thinking_nonempty':sum(r['thinking_characters']>0 for r in rows),'all_six_tasks':sorted({r['task'] for r in rows}),'all_four_methods':sorted({r['method'] for r in rows}),'score_pipeline_completed':True,'answer_retry_count':0,'wall_seconds':sum(r['wall_seconds'] for r in rows),'observed_correct_for_audit_only':sum(r['semantic_correct'] for r in rows),'not_a_performance_comparison':True}
      receipt['engineering_passed']=receipt['received']==8 and receipt['protocol_valid']==8 and receipt['truncated']==0 and receipt['score_pipeline_completed']
      write('smoke_validation.json',receipt);print(json.dumps(receipt));return
    mainrows=[r for r in rows if r['cohort']=='main'];perf={}
    for m in METHODS:
      rs=[r for r in mainrows if r['method']==m];perf[m]={'overall':summary(rs),'tasks':{t:summary([r for r in rs if r['task']==t]) for t in TASKS},'games':{g:summary([r for r in rs if r['game']==g]) for g in sorted({r['game'] for r in rs})},'core_macro':statistics.mean(summary([r for r in rs if r['task']==t])['accuracy'] for t in CORE)}
    comparisons=[];transitions=[]
    for baseline in METHODS[:3]:
      for scope in ('T3','core','overall'):
        rs=[r for r in mainrows if scope=='overall' or scope=='core' and r['task'] in CORE or scope=='T3' and r['task']=='combined']
        maps={m:{r['sample_id']:r['semantic_correct'] for r in rs if r['method']==m} for m in (baseline,'M2')}
        result=paired(maps[baseline],maps['M2']);result.update(baseline=baseline,method='M2',scope=scope,bootstrap=[cluster_interval(maps[baseline],maps['M2'],lookup,c,'core_macro' if scope=='core' else 'accuracy') for c in ('group_id','rule_template_id')]);comparisons.append(result)
      for r in [r for r in mainrows if r['method']==baseline]:
        m=next(x for x in mainrows if x['method']=='M2' and x['sample_id']==r['sample_id'])
        transitions.append({'sample_id':r['sample_id'],'baseline':baseline,'baseline_correct':r['semantic_correct'],'M2_correct':m['semantic_correct'],'baseline_raw':r['raw_path'],'M2_raw':m['raw_path'],'primary_error':'U1' if not m['semantic_correct'] else None,'annotation_status':'requires evidence review; no fabricated semantic label'})
    write('enhancement_phase1_performance.json',perf);write('enhancement_phase1_paired_comparison.json',comparisons)
    (OUT/'enhancement_phase1_error_transitions.jsonl').write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in transitions),encoding='utf8')
    # Actual formal plots only; preparation never renders invented performance.
    sys.path.insert(0,str(ROOT/'.research-libs'));import matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
    figdir=OUT/'figures';figdir.mkdir(exist_ok=True)
    fig,ax=plt.subplots();ax.bar(METHODS,[100*perf[m]['tasks']['combined']['accuracy'] for m in METHODS]);ax.set_ylabel('T3 accuracy (%)');ax.set_ylim(0,100)
    for ext in ('png','pdf','svg'):fig.savefig(figdir/('T3_performance.'+ext),dpi=300,bbox_inches='tight')
    plt.close(fig)
    print('Formal scores ready; semantic transitions still require single-agent evidence review before final decision.')

TASKS=('identification','single','combined','condition','subject','binding')
if __name__=='__main__':main()
