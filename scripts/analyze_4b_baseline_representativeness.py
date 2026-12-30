"""Offline saved-result inventory and public-text structural analysis. No inference."""
import json, hashlib, re, statistics
from pathlib import Path
from collections import Counter, defaultdict
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/qwen3_4b_baseline_representativeness_v1'
def read(p): return json.loads((ROOT/p).read_text('utf-8-sig'))
def jl(p): return [json.loads(s) for s in (ROOT/p).read_text('utf-8-sig').splitlines() if s.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def dg(x): return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
def save(n,x): (OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf-8')
def lines(n,x): (OUT/n).write_text(''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in x),'utf-8')
def structural(x):
    texts=[r['text'] for r in x['natural_language_rules']]; t='\n'.join(texts)
    # Public text stage projection, not execution depth or inferred cognitive difficulty.
    variables=set(re.findall(r'(?<![A-Za-z0-9_])(?:base_[ABC]|winner|pool|recipient_count|levy_pool)(?![A-Za-z0-9_])',t))
    cond=sum(bool(re.search(r'仅当|若|否则|同价|未胜出|当.+?时|如果',s)) for s in texts)
    markers=sum(len(re.findall(r'仅当|若|否则|同价|未胜出|当.+?时|如果',s)) for s in texts)
    base=any('快照' in s and 'base_' in s and ('定义中间量' in s or '结算前净收益base_' in s) for s in texts)
    redistribution='recipient_count' in variables and 'levy_pool' in variables
    matching=any(('其他' in s and ('base' in s or '匹配' in s)) for s in texts)
    ordered=any('结算顺序' in s for s in texts)
    override=any('整体替代' in s or '整体保底' in s and '仅当' in s for s in texts)
    local=any('替代' in s or '取代' in s or '不再' in s for s in texts) and not override
    helper=bool({'pool','winner'} & variables)
    depth=1+int(helper)+int(base)+int(redistribution or matching or ordered or override)+2*int(redistribution)
    tier='复杂' if redistribution or ordered or matching or depth>=4 else '中等' if override or local or depth>=2 else '简单'
    cross=matching or redistribution or any(re.search(r'cA\s*\+\s*cB|bidA.*bidB|m\s*\*\s*sent|B返还',s) for s in texts)
    families=[]
    for name,flag in [('再分配',redistribution),('其他主体匹配',matching),('税补顺序',ordered),('整体替换',override),('局部替换',local)]:
        if flag: families.append(name)
    if not families: families=['基础/其他局部条款']
    return dict(rule_count=len(texts), conditional_clause_count=cond, branch_marker_count=markers,
        named_intermediate_count=len(variables), named_intermediates=sorted(variables),
        dependency_stage_depth_proxy=depth,cross_subject_dependency_proxy=cross,
        snapshot=base,structure_families=families,tier=tier,
        template=x.get('rule_template_id'),game=x['game_type'],
        public_contract_sha256=dg(dict(texts=sorted(texts),participants=x['participants'])),
        public_instance_sha256=dg(dict(texts=sorted(texts),participants=x['participants'],state=x['game_state'])))
def summary(rs):
    times=[r['wall_seconds'] for r in rs if r.get('wall_seconds') is not None]
    return dict(n_responses=len(rs),unique_ids=len({r['sample_id'] for r in rs}),
        unique_instances=len({r['features']['public_instance_sha256'] for r in rs}),
        correct=sum(r['correct'] for r in rs),protocol_valid=sum(r['protocol_valid'] for r in rs),
        semantic_correct=sum(r['semantic_correct'] for r in rs),truncated=sum(r['truncated'] for r in rs),
        time_observed=len(times),wall_total=sum(times),wall_mean=statistics.mean(times) if times else None,
        wall_median=statistics.median(times) if times else None,
        output_tokens=sum(r['output_tokens'] for r in rs))
def main():
    OUT.mkdir(exist_ok=True)
    protected={}
    for dirname in ['results','data','configs']:
        for p in (ROOT/dirname).rglob('*'):
            if p.is_file() and OUT not in p.parents and p.suffix.lower() in ['.json','.jsonl','.md','.csv','.txt']:
                protected[p.relative_to(ROOT).as_posix()]=sha(p)
    save('preservation_before.json',protected)
    sources={'full415':'data/benchmark_v1/samples.jsonl','development64':'data/benchmark_v1/development.jsonl',
        'same_source48':'results/structure_retrieval_v1/development_public.jsonl',
        'recent12':'results/staged_reasoning_oracle_v1/public_targets12.jsonl'}
    pools={name:[x for x in jl(p) if x['task_type']=='combined'] for name,p in sources.items()}
    public={x['sample_id']:x for p in sources.values() for x in jl(p)}
    public.update({x['sample_id']:x for x in jl('results/lightweight_thinking_v1/screening_public.jsonl')})
    # All completed raw envelopes: use actual model/think, not folder labels.
    rawscan=[]; exposure=set(); known_paths=set()
    for p in (ROOT/'results').rglob('*.json'):
        if OUT in p.parents or 'raw' not in p.parts: continue
        try: x=json.loads(p.read_text('utf-8-sig'))
        except (ValueError,UnicodeError): continue
        if not isinstance(x,dict): continue
        payload=x.get('payload',x.get('request',{}))
        if not isinstance(payload,dict) or not x.get('response'): continue
        sid=x.get('sample_id') or x.get('instance_id')
        if sid: exposure.add(sid)
        if '4b' in str(payload.get('model','')).lower() and payload.get('think') is True:
            rawscan.append(dict(path=p.relative_to(ROOT).as_posix(),sample_id=sid,
                condition=x.get('method',x.get('condition')),digest=x.get('model_digest'),
                payload_sha256=dg(payload),response_sha256=dg(x['response']),cache_key=x.get('cache_key')))
    lines('all_4b_thinking_discovery.jsonl',rawscan)
    scores=[]
    for r in read('results/lightweight_thinking_v1/screening_scores.json'):
        if r['model']=='qwen3_4b' and r['method']=='direct': scores.append(dict(r,panel='legacy_screening72'))
    for r in read('results/lightweight_thinking_v1/decoupling_scores.json'):
        if r['model']=='qwen3_4b' and r['condition']=='E1': scores.append(dict(r,panel='legacy_E1_24',task='combined'))
    for panel,path,method in [('oracle_B0_12','results/staged_reasoning_oracle_4b_v1/execution24/analysis/scored_rows24.jsonl','B0'),
        ('contribution_D0_12','results/qwen3_4b_rule_contribution_v1/execution_t3_24/analysis/scored_rows24.jsonl','D0')]:
        for r in jl(path):
            if r['method']==method: scores.append(dict(r,panel=panel,task='combined'))
    inventory=[]
    for r in scores:
        if 'raw_path' not in r:
            matches=[z for z in rawscan if z['sample_id']==r['sample_id'] and z['condition']=='E1']
            if not matches:
                matches=[z for z in rawscan if z['sample_id']==r['sample_id'].removesuffix('-combined') and z['condition']=='E1']
            assert len(matches)==1,(r['sample_id'],matches)
            r['raw_path']=matches[0]['path']
        raw=read(r['raw_path']); payload=raw['payload']; sid=r['sample_id']
        assert payload['think'] is True and raw.get('response')
        target=json.loads(payload['messages'][-1]['content'])
        target['game_type']=r.get('game',r.get('game_type',public.get(sid,{}).get('game_type')))
        # Reuse public full metadata only; actual prompt fields remain the content being measured.
        target.update({k:public.get(sid,{}).get(k) for k in ['rule_template_id']})
        ft=structural(target)
        response=raw['response']; identity=raw.get('cache_key') or dg(dict(payload=payload,response=response))
        inventory.append(dict(panel=r['panel'],sample_id=sid,task=r['task'],game=target['game_type'],
            correct=r['end_to_end_correct'],semantic_correct=r['semantic_correct'],protocol_valid=r['protocol_valid'],
            wall_seconds=r.get('wall_seconds',raw.get('wall_seconds')),output_tokens=response.get('eval_count',0),
            truncated=response.get('done_reason') in ['length','max_tokens'],raw_path=r['raw_path'],raw_sha256=sha(ROOT/r['raw_path']),
            cache_identity=identity,model_digest=raw['model_digest'],payload_sha256=dg(payload),
            format=payload.get('format'),options=payload['options'],keep_alive=payload.get('keep_alive','UNSET'),
            messages_sha256=dg(payload['messages']), features=ft))
        known_paths.add(r['raw_path'])
    unknown=[r for r in rawscan if r['condition'] in ['direct','E1','B0','D0'] and r['path'] not in known_paths]
    assert not unknown,unknown
    lines('inventory.jsonl',inventory)
    save('discovery_receipt.json',dict(all_thinking_records=len(rawscan),direct_logical_records=len(inventory),
        unique_cache_identities=len({r['cache_identity'] for r in inventory}),
        unique_question_ids=len({r['sample_id'] for r in inventory}),unmapped_direct_raw=unknown,
        same_digest=len({r['model_digest'] for r in inventory})==1))
    stats=[]
    for panel in sorted({r['panel'] for r in inventory}):
        for task in sorted({r['task'] for r in inventory if r['panel']==panel}):
            subset=[r for r in inventory if r['panel']==panel and r['task']==task]
            stats.append(dict(panel=panel,task=task,stratum='ALL',**summary(subset)))
            for field in ['game','tier','dependency_stage_depth_proxy','cross_subject_dependency_proxy']:
                vals=sorted({str(r[field] if field=='game' else r['features'][field]) for r in subset})
                for v in vals:
                    xs=[r for r in subset if str(r[field] if field=='game' else r['features'][field])==v]
                    stats.append(dict(panel=panel,task=task,stratum=field,value=v,**summary(xs)))
            for family in sorted({f for r in subset for f in r['features']['structure_families']}):
                stats.append(dict(panel=panel,task=task,stratum='overlapping_structure_family',value=family,
                    **summary([r for r in subset if family in r['features']['structure_families']])))
    lines('stratified_statistics.jsonl',stats)
    features=[dict(pool=pool,sample_id=x['sample_id'],**structural(x)) for pool,xs in pools.items() for x in xs]
    lines('public_structure_features.jsonl',features)
    distributions={}
    for pool in pools:
        fs=[f for f in features if f['pool']==pool]
        distributions[pool]=dict(n=len(fs),templates=len({f['template'] for f in fs}),contracts=len({f['public_contract_sha256'] for f in fs}),
            game=dict(Counter(f['game'] for f in fs)),tier=dict(Counter(f['tier'] for f in fs)),
            families=dict(Counter(z for f in fs for z in f['structure_families'])),
            cross=sum(f['cross_subject_dependency_proxy'] for f in fs),
            metrics={k:dict(min=min(f[k] for f in fs),median=statistics.median(f[k] for f in fs),max=max(f[k] for f in fs),
                mean=statistics.mean(f[k] for f in fs)) for k in ['rule_count','conditional_clause_count','branch_marker_count','named_intermediate_count','dependency_stage_depth_proxy']})
    save('structure_distributions.json',distributions)
    old={r['sample_id']:r for r in inventory if r['panel']=='oracle_B0_12'}
    new={r['sample_id']:r for r in inventory if r['panel']=='contribution_D0_12'}
    pairs=[]
    for sid in old:
        a,b=old[sid],new[sid]; aa=read(a['raw_path'])['payload'];bb=read(b['raw_path'])['payload']
        diffs=[k for k in set(aa)|set(bb) if aa.get(k)!=bb.get(k)]
        pairs.append(dict(sample_id=sid,old_correct=a['correct'],new_correct=b['correct'],
            delta=int(b['correct'])-int(a['correct']),changed_payload_fields=diffs,
            messages_same=a['messages_sha256']==b['messages_sha256'],old_raw=a['raw_path'],new_raw=b['raw_path']))
    lines('same_panel_two_runs12.jsonl',pairs)
    # Candidate selection uses public structures and conservative prior-response exposure only, never scores.
    candidates=[]
    for x in pools['development64']:
        f=structural(x)
        candidates.append(dict(sample_id=x['sample_id'],game=f['game'],tier=f['tier'],
            prior_any_raw_response=x['sample_id'] in exposure,features=f))
    lines('supplement_candidate_pool64.jsonl',candidates)
    save('candidate_availability.json',{g:{t:dict(Counter('exposed' if x['prior_any_raw_response'] else 'no_recorded_response' for x in candidates if x['game']==g and x['tier']==t))
        for t in ['简单','中等','复杂']} for g in sorted({x['game'] for x in candidates})})
    save('sources.json',sources)
    save('preservation_after.json',dict(files=len(protected),changed=[p for p,h in protected.items() if sha(ROOT/p)!=h],model_calls=0,services=0,network=0))
    print(json.dumps(dict(discovery=read(str((OUT/'discovery_receipt.json').relative_to(ROOT))),distributions=distributions,
        stats=[r for r in stats if r['stratum']=='ALL'],availability=read(str((OUT/'candidate_availability.json').relative_to(ROOT)))),ensure_ascii=False,indent=2))
if __name__=='__main__': main()
