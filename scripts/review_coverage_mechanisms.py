"""Offline evidence sidecar. Reads completed responses; contains no inference client.

Run gather first, add explicit LLM-assisted review notes, then finalize. Historical
results, scoring and frozen retrieval outputs are never rewritten.
"""
from pathlib import Path
import argparse, collections, csv, hashlib, json, re, statistics, sys

ROOT = Path(__file__).resolve().parents[1]
OLD = ROOT / 'results/coverage_fewshot_v1'
RUN = OLD / 'execution96'
OUT = ROOT / 'results/coverage_mechanism_review_v1'

def read(p): return json.loads(p.read_text(encoding='utf-8'))
def jl(p): return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x): return hashlib.sha256(json.dumps(x, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
def dump(name, x): (OUT / name).write_text(json.dumps(x, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
def lines(name, xs): (OUT / name).write_text(''.join(json.dumps(x, ensure_ascii=False)+'\n' for x in xs), encoding='utf-8')
def table(name, xs):
    with (OUT/name).open('w', encoding='utf-8-sig', newline='') as f:
        w=csv.DictWriter(f, fieldnames=list(xs[0])); w.writeheader(); w.writerows(xs)

def inputs():
    rows=read(RUN/'scored_rows.json')
    jobs=jl(RUN/'jobs_frozen.jsonl')
    packets={r['sample_id']+'__'+r['method']:r for r in jl(RUN/'full96_error_evidence_packet.jsonl')}
    bank={r['example_id']:r for r in jl(OLD/'expanded_example_bank144.jsonl')}
    return rows,jobs,packets,bank

def gather():
    OUT.mkdir(exist_ok=True)
    sources=[p for p in OLD.rglob('*') if p.is_file()]
    sources += [ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl', ROOT/'src/answer_protocol.py', ROOT/'src/fewshot_retrieval.py']
    snapshot={p.relative_to(ROOT).as_posix():sha(p) for p in sources}
    if (OUT/'source_snapshot_before.json').exists():
        assert snapshot==read(OUT/'source_snapshot_before.json'), 'Historical inputs drifted'
    else: dump('source_snapshot_before.json', snapshot)
    rows,jobs,packets,bank=inputs(); ordinals={j['job_id']:i+1 for i,j in enumerate(jobs)}
    summary=[]; full=[]
    for r in rows:
        path=ROOT/r['raw_path']; raw=read(path); j=jobs[ordinals[r['job_id']]-1]
        assert sha(path)==r['raw_sha256'] and raw['payload']==j['payload']
        assert digest(raw['payload'])==raw['payload_sha256']==j['payload_sha256']
        assert raw['attempt']==1 and raw['status']=='received'
        if r['method']=='G0': continue
        q=json.loads(raw['payload']['messages'][-1]['content']); t=raw['response']['message'].get('thinking','')
        a=json.loads(raw['response']['message']['content'])['answer']
        a={k:str(v) for k,v in a.items()}
        expected=packets[r['job_id']]['reference_answer']
        es=[bank[eid] for eid in r['example_ids']]
        exact=[e['example_id'] for e in es if {k:str(v) for k,v in e['answer'].items()}==a]
        # Exact fraction normalization, avoiding string-only false negatives.
        from fractions import Fraction
        equal=lambda x,y: set(x)==set(y) and all(Fraction(str(x[k]))==Fraction(str(y[k])) for k in x)
        exact=[e['example_id'] for e in es if equal(e['answer'],a)]
        partial=[dict(example_id=e['example_id'],participants=[k for k in a if k in e['answer'] and Fraction(str(a[k]))==Fraction(str(e['answer'][k]))]) for e in es]
        partial=[p for p in partial if p['participants']]
        target_ids={x['rule_id'] for x in q['natural_language_rules']}
        source_ids={x['rule_id'] for e in es for x in e['question']['natural_language_rules']}
        mentions=set(re.findall(r'\bR\d{3}\b', t))
        source_only=sorted((mentions & source_ids)-target_ids)
        fields={k for e in es for k in e['question']['game_state']}-set(q['game_state'])
        foreign_fields=sorted(k for k in fields if re.search(r'(?<![A-Za-z_0-9])'+re.escape(k)+r'(?![A-Za-z_0-9])',t))
        hints=[dict(start=m.start(),end=m.end(),text=m.group()) for m in re.finditer(r'[^\n]*(?:示例|例子)[^\n]*(?:答案|最终|调整|结果)[^\n]*',t)]
        cross=any(e['game_type']!=r['game_type'] for e in es)
        s=dict(job_id=r['job_id'],sample_id=r['sample_id'],method=r['method'],game_type=r['game_type'],correct=r['correct'],
               wrong_full_example_answer_equal=bool(exact) and not r['correct'],matching_examples=exact,
               participant_equalities=partial,explicit_deference_screen=hints,
               example_only_rule_ids_mentioned=source_only,example_only_state_fields_mentioned=foreign_fields,
               cross_game=cross,example_games=[e['game_type'] for e in es],new_example_count=r['new_example_count'],
               input_tokens=r['input_tokens'],example_message_characters=len(raw['payload']['messages'][1]['content']),
               reasoning_characters=sum(len(e['concise_reasoning']) for e in es),thinking_characters=len(t),
               raw_path=r['raw_path'],raw_sha256=sha(path),payload_sha256=raw['payload_sha256'],ordinal=ordinals[r['job_id']],
               started_at=raw['started_at'],ended_at=raw['ended_at'],seed=raw['payload']['options']['seed'],
               options=raw['payload']['options'],model_digest=raw['model_digest'],cached_tokens=raw['response'].get('prompt_eval_cached_count'),
               done_reason=raw['response'].get('done_reason'),response_sha256=digest(raw['response']['message']))
        summary.append(s)
        full.append(dict(**s,public_target=q,reference_answer=expected,actual_answer=a,examples=[dict(example_id=e['example_id'],game_type=e['game_type'],question=e['question'],concise_reasoning=e['concise_reasoning'],answer=e['answer']) for e in es],thinking=t,final=raw['response']['message']['content'],review_status='SCREEN_ONLY_NOT_ROOT_CAUSE'))
    lines('screening72.jsonl',summary);lines('full72_evidence.jsonl',full)
    suspects=[r for r in full if r['wrong_full_example_answer_equal']]
    assert len(suspects)==20
    lines('suspected_copy20_full_evidence.jsonl',suspects)
    lines('correct20_control_full_evidence.jsonl',[r for r in full if r['correct']])
    table('execution72_audit.csv',[{k:r[k] for k in ('job_id','method','correct','ordinal','payload_sha256','seed','cached_tokens','input_tokens','started_at','ended_at','model_digest','raw_sha256')} for r in summary])
    by={(r['sample_id'],r['method']):r for r in full}; regress=[]; same12=[]; same23=[]
    for sid in sorted({r['sample_id'] for r in full}):
        a,b,c=[by[sid,m] for m in ('G1','G2','G3')]
        def pair(x,y):
            return dict(sample_id=sid,left=x['method'],right=y['method'],same_payload=x['payload_sha256']==y['payload_sha256'],
                        left_correct=x['correct'],right_correct=y['correct'],same_message=x['response_sha256']==y['response_sha256'],
                        same_final=x['final']==y['final'],same_thinking=x['thinking']==y['thinking'],
                        left_payload_sha256=x['payload_sha256'],right_payload_sha256=y['payload_sha256'],
                        same_options=x['options']==y['options'],same_seed=x['seed']==y['seed'],same_model_digest=x['model_digest']==y['model_digest'],
                        ordinals=[x['ordinal'],y['ordinal']],cached_tokens=[x['cached_tokens'],y['cached_tokens']],input_tokens=[x['input_tokens'],y['input_tokens']],
                        new_example_counts=[x['new_example_count'],y['new_example_count']],example_ids=[[e['example_id'] for e in z['examples']] for z in (x,y)],
                        responses=[x,y],causal_attribution='NOT_IDENTIFIED')
        p=pair(a,b)
        if a['correct'] and not b['correct']:regress.append(p)
        if p['same_payload']:same12.append(p)
        p=pair(b,c)
        if p['same_payload']:same23.append(p)
    assert len(regress)==7 and sum(p['same_payload'] for p in regress)==3
    lines('regression7_full_evidence.jsonl',regress);lines('same_payload_G1_G2_5.jsonl',same12);lines('same_payload_G2_G3_17.jsonl',same23)
    # No directional causal interpretation. Same targets are repeated across groups.
    grouped=[]
    for method in ('G1','G2','G3','ALL'):
        rs=[r for r in full if method=='ALL' or r['method']==method]
        for cross in (False,True):
            ss=[r for r in rs if r['cross_game']==cross]
            if ss:grouped.append(dict(method=method,cross_game=cross,n=len(ss),correct=sum(r['correct'] for r in ss),answer_equal_wrong=sum(r['wrong_full_example_answer_equal'] for r in ss),median_input_tokens=statistics.median(r['input_tokens'] for r in ss),min_input_tokens=min(r['input_tokens'] for r in ss),max_input_tokens=max(r['input_tokens'] for r in ss),median_example_reasoning_characters=statistics.median(r['reasoning_characters'] for r in ss)))
    dump('descriptive_cross_game_length.json',grouped)
    print(json.dumps(dict(rows=len(full),suspects=len(suspects),regressions=len(regress),same12=len(same12),same23=len(same23)),ensure_ascii=False))

def finalize():
    notes=read(OUT/'semantic_notes.json'); full={r['job_id']:r for r in jl(OUT/'full72_evidence.jsonl')}
    evidence=[]
    for n in notes:
        r=full[n['job_id']]; ev=[]
        for text in n['quotes']:
            start=r['thinking'].find(text)
            assert start>=0, (n['job_id'],text)
            ev.append(dict(source='response.message.thinking',start=start,end=start+len(text),text=text))
        evidence.append(dict(**{k:v for k,v in n.items() if k!='quotes'},evidence=ev,raw_path=r['raw_path'],raw_sha256=r['raw_sha256'],
                             full_evidence_file='full72_evidence.jsonl',review_type='LLM-assisted full-response review; NOT independent human validation',
                             latent_reasoning_causality='NOT_ESTABLISHED'))
    suspects={r['job_id'] for r in full.values() if r['wrong_full_example_answer_equal']}
    assert suspects <= {n['job_id'] for n in notes}
    lines('semantic_review_evidence.jsonl',evidence)
    primary=[n for n in notes if n['job_id'] in suspects]
    counts=collections.Counter(n['primary'] for n in primary)
    labels=collections.Counter(l for n in primary for l in n['labels'])
    dump('semantic_counts.json',dict(primary_suspects20=dict(counts),overlapping_labels20=dict(labels),reviewed_rows=len(notes),primary_scope=20,
                                   caution='Selected suspects, not prevalence of causal mechanisms across all errors. Labels may overlap.'))
    snapshots=read(OUT/'source_snapshot_before.json');after={p:sha(ROOT/p) for p in snapshots}
    assert snapshots==after, 'Historical source changed'
    dump('source_preservation_after.json',dict(all_identical=True,paths=len(after),hashes=after))
    print(json.dumps(dict(primary=dict(counts),labels=dict(labels),preserved=len(after)),ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['gather','finalize']);args=p.parse_args()
    (gather if args.mode=='gather' else finalize)()
