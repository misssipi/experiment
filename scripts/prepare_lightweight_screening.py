"""Freeze public-only stratified selections before any model outcome is examined."""
import hashlib,json,random
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/lightweight_screening_v1'
SEED=20261216
GAMES=['public_goods','trust','ultimatum','prisoners_dilemma','dictator','auction']
TASKS=['identification','single','combined','condition','subject','binding']
def dump(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2),encoding='utf-8')
def main():
    OUT.mkdir(parents=True,exist_ok=True)
    if (OUT/'selection.json').exists():raise SystemExit('Selection already frozen; do not redraw')
    raw=(ROOT/'data/benchmark_v1/development.jsonl').read_bytes()
    rows=[json.loads(l) for l in raw.decode().splitlines()]
    assert len(rows)==376 and all(r['split']=='development' for r in rows)
    rng=random.Random(SEED); usage=Counter();chosen=[]
    for game in GAMES:
        for task in TASKS:
            pool=[r for r in rows if r['game_type']==game and r['task_type']==task and r.get('wording_id')=='canonical']
            rng.shuffle(pool)
            first=min(pool,key=lambda r:(usage[r['rule_template_id']],len(r['natural_language_rules'])))
            chosen.append(first);usage[first['rule_template_id']]+=1
            pool=[r for r in pool if r['rule_template_id']!=first['rule_template_id']]
            second=min(pool,key=lambda r:(usage[r['rule_template_id']],-len(r['natural_language_rules'])))
            chosen.append(second);usage[second['rule_template_id']]+=1
    instances=[]
    for game in GAMES:
        pool=[r for r in rows if r['game_type']==game and r['task_type']=='combined' and r.get('wording_id')=='canonical']
        rng.shuffle(pool);taken=set()
        variants=[0,1,3,4] if game in ('public_goods','trust') else [0,1,2,0]
        for v in variants:
            sub=[r for r in pool if r['rule_template_id']==f'{game}-v{v}' and r['group_id'] not in taken]
            row=sub[0];taken.add(row['group_id']);instances.append(row)
    assert len(chosen)==72 and len({r['sample_id'] for r in chosen})==72 and len(instances)==24
    for name,rs in [('screening_public.jsonl',chosen),('instances_public.jsonl',instances)]:
        (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in rs),encoding='utf-8')
    meta=json.loads((ROOT/'results/benchmark_documentation_v1/statistics.json').read_text(encoding='utf-8'))
    mt={x['template_id']:x for x in meta['templates']}
    coverage={}
    for name,rs in [('screening',chosen),('decoupling',instances)]:
        coverage[name]={'n':len(rs),'game':dict(Counter(r['game_type'] for r in rs)),
           'task':dict(Counter(r['task_type'] for r in rs)), 'template':dict(Counter(r['rule_template_id'] for r in rs)),
           'depth':dict(Counter(mt[r['rule_template_id']]['depth'] for r in rs)),
           'rules':dict(Counter(len(r['natural_language_rules']) for r in rs)),
           'interactions':dict(Counter(t for r in rs for t in mt[r['rule_template_id']]['interactions']))}
    selection={'seed':SEED,'source_sha256':hashlib.sha256(raw).hexdigest(),'screening_ids':[r['sample_id'] for r in chosen],
        'instance_ids':[r['sample_id'] for r in instances],'coverage':coverage,
        'selection_uses_gold_or_model_outcomes':False,'selection_rule':'6 games x 6 tasks x 2; template under-use, small/large public rule count tie-break; seeded shuffle',
        'models':['qwen3:0.6b','qwen3:1.7b','qwen3:4b'],'screening_cells':432,
        'options':{'temperature':0,'seed':SEED,'num_ctx':8192,'num_predict':1024,'num_gpu':0,'num_thread':8},
        'protocol':'existing src.envelope_prompt.messages + schema; existing src.answer_protocol.score_one; non-thinking',
        'decoupling':'24 instances; E1, E2 selected local rule, E3 global IR, E4 oracle IR model, E5 predicted IR execution, E6 oracle IR execution; local groups max4',
        'ir_budget':{'global_output_max':2048,'local_total_output_max':2048,'local_group_max_rules':4,'wall_timeout_seconds':240},
        'engineering_checks':'first 2 screening items in each model/method are exact planned cells; cache reused only exact identity'}
    dump(OUT/'selection.json',selection)
    freeze=json.loads((ROOT/'data/benchmark_v1/freeze_manifest.json').read_text(encoding='utf-8'))
    paths={}
    for k in ('public_artifact_sha256','inference_source_hashes','scoring_source_hashes'): paths.update(freeze[k])
    preservation={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths}
    assert all(preservation[p]==h for p,h in paths.items())
    for d in ('results/phase1_partial_analysis_v1','results/lightweight_phase2_20261215'):
        for p in (ROOT/d).rglob('*'):
            if p.is_file():preservation[p.relative_to(ROOT).as_posix()]=hashlib.sha256(p.read_bytes()).hexdigest()
    dump(OUT/'preservation_before.json',preservation)
    print(json.dumps(coverage,ensure_ascii=False))
if __name__=='__main__':main()
