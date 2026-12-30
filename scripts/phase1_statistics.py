"""Paired, template-cluster bootstrap. Statistical unit must be disclosed."""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path

def paired_bootstrap(left,right,seed=20261213,repetitions=2000):
    def index(rows):
        found={r['sample_id']:r for r in rows}
        if len(found)!=len(rows): raise ValueError('Duplicate scored ID')
        return found
    a,b=index(left),index(right)
    if not a or set(a)!=set(b): raise ValueError('Identical nonempty sample sets required')
    clusters=defaultdict(list)
    for sid,r in a.items():
        if any(r[k]!=b[sid][k] for k in ('rule_template_id','group_id','task_type')): raise ValueError('Pair metadata mismatch')
        clusters[r['rule_template_id']].append(int(b[sid]['correct'])-int(r['correct']))
    means=[sum(v)/len(v) for _,v in sorted(clusters.items())]
    rng=random.Random(seed)
    boot=sorted(sum(rng.choice(means) for _ in means)/len(means) for _ in range(repetitions))
    # Percentile interval over template means; not an assertion of independent templates.
    return {'estimand':'macro-template accuracy(right)-accuracy(left)','unit':'rule_template_id',
            'clusters':len(means),'records':len(a),'mean_difference':sum(means)/len(means),
            'percentile_95_interval':[boot[int(.025*(repetitions-1))],boot[int(.975*(repetitions-1))]],
            'seed':seed,'repetitions':repetitions,'warning':'Templates within a game may remain correlated. Descriptive pilot interval; no causal or population claim.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('left');p.add_argument('right');p.add_argument('--output',required=True);a=p.parse_args()
    result=paired_bootstrap(json.loads(Path(a.left).read_text(encoding='utf-8'))['rows'],json.loads(Path(a.right).read_text(encoding='utf-8'))['rows'])
    Path(a.output).write_text(json.dumps(result,indent=2),encoding='utf-8'); print(json.dumps(result,indent=2))
