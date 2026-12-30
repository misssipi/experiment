"""Observed-only descriptive statistics. No filesystem/network/model imports."""
from collections import defaultdict,Counter
import random,math
SEED=20261215;REPS=2000;CORE=('identification','single','combined')
FLAGS=('protocol_valid','interpretable','semantic_correct','end_to_end_correct')

def holm(pvalues):
    order=sorted(pvalues,key=pvalues.get);last=0.;out={}
    for rank,k in enumerate(order):
        last=max(last,min(1.,pvalues[k]*(len(order)-rank)));out[k]=last
    return out

def mcnemar_exact(b,c):
    n=b+c
    if not n:return 1.
    # Stable exact binomial tail (supplement only; clustered samples violate IID).
    tail=sum(math.comb(n,k) for k in range(min(b,c)+1))
    return min(1.,2*tail/2**n)

def percentile(values):
    v=sorted(values)
    return [v[int(.025*(len(v)-1))],v[int(.975*(len(v)-1))]]

def aggregate(rows,flags=FLAGS,reps=REPS):
    n=len(rows);clusters=defaultdict(list)
    for r in rows:clusters[r['rule_template_id']].append(r)
    result=dict(n=n,templates=len(clusters),groups=len({r['group_id'] for r in rows}),
        counts={k:sum(bool(r[k]) for r in rows) for k in flags},rates={k:sum(bool(r[k]) for r in rows)/n if n else None for k in flags},ci95={},
        evidence='insufficient_for_strong_stratum_inference' if n<20 or len(clusters)<5 else 'observed_subset_only')
    if len(clusters)<2:
        result['ci95']={k:None for k in flags};result['ci_reason']='Fewer than two template clusters; interval not estimated'
    else:
        rng=random.Random(SEED);cells=list(clusters.values());totals=[(len(c),[sum(bool(r[k]) for r in c) for k in flags]) for c in cells]
        draws=[[] for k in flags]
        for _ in range(reps):
            chosen=[rng.choice(totals) for c in cells];den=sum(c[0] for c in chosen)
            for i,k in enumerate(flags):draws[i].append(sum(c[1][i] for c in chosen)/den)
        result['ci95']={k:percentile(v) for k,v in zip(flags,draws)}
    result['ci_basis']='template cluster percentile bootstrap, 2000 draws, seed20261215; conditional on observed coverage'
    return result

def macro(rows,field,levels=None):
    levels=levels or sorted({r[field] for r in rows});rates=[]
    for level in levels:
        rs=[r for r in rows if r[field]==level]
        if rs:rates.append(sum(r['semantic_correct'] for r in rs)/len(rs))
    return dict(estimate=sum(rates)/len(rates) if rates else None,unit=field,observed_units=len(rates),planned_units=len(levels),complete_units=len(rates)==len(levels))

def bounds(correct,observed,planned):
    return dict(correct=correct,observed=observed,planned=planned,missing=planned-observed,
                observed_accuracy=correct/observed if observed else None,
                worst_all_missing_wrong=correct/planned,best_all_missing_correct=(correct+planned-observed)/planned,
                interpretation='deterministic completion bounds, NOT a performance estimate or confidence interval')

def paired_micro(left,right,reps=REPS):
    a={r['sample_id']:r for r in left};b={r['sample_id']:r for r in right};ids=sorted(set(a)&set(b));clusters=defaultdict(list)
    joint=dict(both_correct=0,direct_only=0,stepwise_only=0,both_wrong=0)
    for sid in ids:
        x,y=bool(a[sid]['semantic_correct']),bool(b[sid]['semantic_correct'])
        joint['both_correct' if x and y else 'direct_only' if x else 'stepwise_only' if y else 'both_wrong']+=1
        clusters[a[sid]['rule_template_id']].append(int(y)-int(x))
    cells=list(clusters.values());draws=[];rng=random.Random(SEED)
    if len(cells)>=2:
        totals=[(len(c),sum(c)) for c in cells]
        for _ in range(reps):
            chosen=[rng.choice(totals) for c in cells];draws.append(sum(c[1] for c in chosen)/sum(c[0] for c in chosen))
    n=len(ids);dc=joint['both_correct']+joint['direct_only'];sc=joint['both_correct']+joint['stepwise_only']
    # Exact independent sign flips at game-family level are a separate sensitivity.
    games=defaultdict(list)
    for sid in ids:games[a[sid]['game_type']].append(int(b[sid]['semantic_correct'])-int(a[sid]['semantic_correct']))
    sums=[sum(v) for v in games.values()];target=sum(sums)
    from itertools import product
    null=[sum(s*v for s,v in zip(signs,sums)) for signs in product((-1,1),repeat=len(sums))]
    p=sum(abs(v)>=abs(target) for v in null)/len(null) if null else None
    return dict(n=n,templates=len(cells),games=len(games),joint=joint,direct_accuracy=dc/n if n else None,
        stepwise_accuracy=sc/n if n else None,difference=(sc-dc)/n if n else None,
        relative_error_reduction=(sc-dc)/(n-dc) if n>dc else None,ci95=percentile(draws) if draws else None,
        game_family_signflip_p=p,mcnemar_exact_p_IID_supplement=mcnemar_exact(joint['direct_only'],joint['stepwise_only']),
        limitation='Observed common IDs only; template bootstrap may understate shared-game dependence; exact family sign flips coarse; McNemar assumes independent question pairs and is supplementary')

def score_observed(samples,predictions,gold):
    from scripts.score_protocol_v4 import score
    ids={p['sample_id'] for p in predictions}
    if len(ids)!=len(predictions):raise ValueError('Duplicate predictions')
    ss=[s for s in samples if s['sample_id'] in ids];gg=[g for g in gold if g['sample_id'] in ids]
    if len(ss)!=len(ids):raise ValueError('Unexpected sample identity')
    return score(ss,predictions,gg)
