"""Authorized post-pause offline48 analysis. No inference/client/service code."""
import collections,csv,hashlib,itertools,json,math,random,re,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.anchor_execution_common import OUT as RUN,METHODS,read,jl,sha,digest,stamp
from scripts.analyze_target_anchor_pilot import mechanism_evidence
from scripts.coverage_analysis_stats import fingerprints
from src.answer_protocol import score_one,inspect_response,canonical
OUT=ROOT/'results/target_anchor_pilot_v1/analysis48_v1'
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def lines(n,xs):(OUT/n).write_text(''.join(json.dumps(x,ensure_ascii=False,default=str)+'\n' for x in xs),encoding='utf-8')
def table(n,rows):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False,default=str) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows)

def gather():
    OUT.mkdir(exist_ok=True)
    assert read(RUN/'phase_collection_complete.json')['received']==48
    assert read(RUN/'worker_exit.json')['exit_code']==0 and not (RUN/'worker.lock').exists()
    assert read(RUN/'runtime_shutdown.json')['stopped'] is True and not read(RUN/'execution_authorization.json')['enabled']
    assert len(list((RUN/'raw').glob('*.json')))==48
    parent=read(RUN/'final_result_manifest.json');assert all(sha(ROOT/p)==h for p,h in parent['files'].items())
    seal=read(RUN/'execution_seal.json');assert all(sha(ROOT/p)==h for p,h in seal['analysis_input_hashes'].items())
    protected=dict(parent['files']);protected[(RUN/'final_result_manifest.json').relative_to(ROOT).as_posix()]=sha(RUN/'final_result_manifest.json')
    protected.update(seal['analysis_input_hashes'])
    if (OUT/'source_snapshot_before.json').exists():assert read(OUT/'source_snapshot_before.json')==protected
    else:save('source_snapshot_before.json',protected)
    jobs=jl(RUN/'active_jobs_frozen.jsonl');alljobs=jl(RUN/'jobs_frozen.jsonl');remaining=jl(RUN/'remaining_jobs_frozen.jsonl')
    assert len(jobs)==48 and jobs==[j for j in alljobs if j['seed']==20261216 and j['repetition']==1]
    assert len(remaining)==144 and {j['job_id'] for j in jobs}.isdisjoint(j['job_id'] for j in remaining)
    public={r['sample_id']:r for r in jl(RUN/'public_targets.jsonl')};gold={};seen=0
    goldpath=ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl'
    with goldpath.open(encoding='utf-8') as f:
        for line in f:
            seen+=1;m=re.search(r'"sample_id"\s*:\s*"([^"]+)"',line)
            if m and m.group(1) in public:gold[m.group(1)]=json.loads(line)
    assert len(gold)==24
    save('reference_access_receipt.json',dict(reference_sha256=sha(goldpath),lines_read=seen,selected_records_parsed=24,
                                            user_authorized_partial_analysis=True,worker_exited=True,service_stopped=True,
                                            independent_final_test_opened=False))
    bank={e['example_id']:e for e in jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')};assert len(bank)==108
    rows=[];packets=[];config=read(RUN/'execution_config.json')
    for i,j in enumerate(jobs):
        path=RUN/'raw'/(j['job_id']+'.json');raw=read(path)
        assert raw['payload']==j['payload'] and raw['payload_sha256']==digest(j['payload'])==j['payload_sha256']
        assert raw['status']=='received' and raw['attempt']==1 and raw['response']['done'] is True
        assert raw['execution_ordinal']==i+1 and raw['payload']['options']==config['options'] and raw['model_digest']==config['model_digest']
        s=public[j['sample_id']];g=gold[j['sample_id']];msg=raw['response'].get('message',{});thinking=msg.get('thinking','');final=msg.get('content','')
        score=score_one(s,final,g['answer']);actual=inspect_response(s,final).get('answer');expected=canonical(s,g['answer']);es=[bank[e] for e in j['example_ids']]
        ev=mechanism_evidence(s,es,thinking,actual,expected,score['end_to_end_correct'])
        signals=fingerprints(actual,expected,g['claims'],s['game_state']) if actual is not None and not score['semantic_correct'] else []
        row=dict(job_id=j['job_id'],sample_id=j['sample_id'],game_type=j['game_type'],method=j['method'],seed=j['seed'],repetition=j['repetition'],
                 execution_ordinal=i+1,original_frozen_ordinal=j['ordinal'],correct=score['end_to_end_correct'],**score,
                 actual_answer={p:str(v) for p,v in actual.items()} if actual else None,expected_answer={p:str(v) for p,v in expected.items()},
                 example_ids=j['example_ids'],input_tokens=raw['response'].get('prompt_eval_count'),cached_tokens=raw['response'].get('prompt_eval_cached_count'),
                 output_tokens=raw['response'].get('eval_count'),thinking_tokens=None,thinking_characters=len(thinking),
                 wall_seconds=raw['wall_seconds'],prompt_seconds=raw['response'].get('prompt_eval_duration',0)/1e9,decode_seconds=raw['response'].get('eval_duration',0)/1e9,
                 truncated=raw['response'].get('done_reason')=='length',payload_sha256=raw['payload_sha256'],started_at=raw['started_at'],ended_at=raw['ended_at'],
                 raw_path=path.relative_to(ROOT).as_posix(),raw_sha256=sha(path),wrong_example_answer_equal=ev['wrong_final_answer_equal'],amount_fingerprints=signals)
        rows.append(row);packets.append(dict(**row,public_target=s,reference_claims=g['claims'],actual_examples=[dict(example_id=e['example_id'],game_type=e['game_type'],question=e['question'],concise_reasoning=e['concise_reasoning'],answer=e['answer']) for e in es],thinking=thinking,final=final,screening=ev))
    save('scored_rows.json',rows);lines('scored_rows.jsonl',rows);table('scored_rows.csv',rows);lines('full48_symmetric_evidence.jsonl',packets)
    performance={}
    def summary(rs):return dict(n=len(rs),correct=sum(r['correct'] for r in rs),accuracy=statistics.mean(r['correct'] for r in rs),
                                protocol_valid=sum(r['protocol_valid'] for r in rs),json_valid=sum(r['json_valid'] for r in rs),truncated=sum(r['truncated'] for r in rs),
                                input_tokens=sum(r['input_tokens'] or 0 for r in rs),cached_tokens=sum(r['cached_tokens'] or 0 for r in rs),output_tokens=sum(r['output_tokens'] or 0 for r in rs),
                                thinking_tokens=None,thinking_characters=sum(r['thinking_characters'] for r in rs),wall_seconds=sum(r['wall_seconds'] for r in rs),
                                mean_seconds=statistics.mean(r['wall_seconds'] for r in rs),median_seconds=statistics.median(r['wall_seconds'] for r in rs),
                                mean_cached_tokens=statistics.mean(r['cached_tokens'] or 0 for r in rs),median_cached_tokens=statistics.median(r['cached_tokens'] or 0 for r in rs))
    for m in METHODS:
        rs=[r for r in rows if r['method']==m];performance[m]=summary(rs)|dict(per_game={g:summary([r for r in rs if r['game_type']==g]) for g in sorted({r['game_type'] for r in rs})})
    save('performance.json',performance)
    ix={(r['sample_id'],r['method']):r for r in rows};pairs=[]
    for sid in sorted(public):
        a,b=[ix[sid,m] for m in METHODS]
        pairs.append(dict(sample_id=sid,game_type=a['game_type'],original_correct=a['correct'],anchored_correct=b['correct'],delta=int(b['correct'])-int(a['correct']),
                          original_answer=a['actual_answer'],anchored_answer=b['actual_answer'],expected_answer=a['expected_answer'],
                          original_job=a['job_id'],anchored_job=b['job_id'],original_ordinal=a['execution_ordinal'],anchored_ordinal=b['execution_ordinal'],
                          original_cached=a['cached_tokens'],anchored_cached=b['cached_tokens'],first_method=METHODS[0] if a['execution_ordinal']<b['execution_ordinal'] else METHODS[1]))
    grouped=collections.defaultdict(list)
    for p in pairs:grouped[p['game_type']].append(p['delta'])
    assert len(grouped)==6 and all(len(v)==4 for v in grouped.values())
    rng=random.Random(2026122302);boot=sorted(statistics.mean(rng.choice(v) for _,v in sorted(grouped.items()) for _ in v) for _ in range(10000))
    repair=sum(p['delta']==1 for p in pairs);regress=sum(p['delta']==-1 for p in pairs);n=repair+regress
    mcnemar=min(1,2*sum(math.comb(n,k) for k in range(min(repair,regress)+1))/2**n) if n else 1
    mean=statistics.mean(p['delta'] for p in pairs);gamemeans=[statistics.mean(v) for _,v in sorted(grouped.items())]
    signs=[abs(statistics.mean(sign*v for sign,v in zip(ss,gamemeans))) for ss in itertools.product((-1,1),repeat=6)]
    stats=dict(analysis='USER_AUTHORIZED_PARTIAL48_SINGLE_SEED_SINGLE_REPETITION',n_questions=24,n_paired_cells=24,
               seed=20261216,repetition=1,accuracy_delta=mean,repaired=repair,regressed=regress,
               both_correct=sum(p['original_correct'] and p['anchored_correct'] for p in pairs),both_wrong=sum(not p['original_correct'] and not p['anchored_correct'] for p in pairs),
               question_cluster_CI95=[boot[int(.025*9999)],boot[int(.975*9999)]],bootstrap_reps=10000,bootstrap_seed=2026122302,
               resampling_unit='question within game, not response',mcnemar_exact_two_sided=mcnemar,
               six_game_sign_flip_p=sum(x>=abs(mean)-1e-12 for x in signs)/64,
               across_seed_comparison='NA_NOT_RUN',within_seed_repeat_consistency='NA_ONLY_REPETITION1_RUN',
               planned192_primary_endpoint='NOT_AVAILABLE_DO_NOT_SUBSTITUTE_PARTIAL_RESULT',pairs=pairs)
    save('paired_statistics.json',stats);table('paired24.csv',pairs)
    lines('execution_order_cache48.jsonl',[{k:r[k] for k in ('job_id','method','seed','repetition','execution_ordinal','original_frozen_ordinal','cached_tokens','input_tokens','payload_sha256','started_at','ended_at')} for r in rows])
    save('order_cache_diagnostics.json',dict(first_method_counts=dict(collections.Counter(p['first_method'] for p in pairs)),
                                           first_method_explanation='Preserved relative order after user-requested seed1/repetition1 filter. Full192 position balance does not imply this48 subset is order-balanced.',
                                           equal_cache_strategy=True,causal_cache_effect='UNKNOWN_NOT_IDENTIFIED',same_seed_determinism='NOT_ASSUMED'))
    # Historical same-payload baseline is diagnostic only; not a prespecified repeat.
    oldrows={r['sample_id']:r for r in read(ROOT/'results/coverage_fewshot_v1/execution96/scored_rows.json') if r['method']=='G1'}
    h=[]
    for r in rows:
        if r['method']!=METHODS[0]:continue
        prior=oldrows[r['sample_id']];oldraw=read(ROOT/prior['raw_path'])
        assert oldraw['payload']==read(ROOT/r['raw_path'])['payload']
        h.append(dict(sample_id=r['sample_id'],same_payload=True,old_correct=prior['correct'],current_correct=r['correct'],delta=int(r['correct'])-int(prior['correct']),
                      old_raw_sha256=sha(ROOT/prior['raw_path']),current_raw_sha256=r['raw_sha256']))
    save('historical_G1_repeat_diagnostic.json',dict(n=24,old_correct=sum(r['old_correct'] for r in h),current_correct=sum(r['current_correct'] for r in h),
                                                  repaired=sum(r['delta']==1 for r in h),regressed=sum(r['delta']==-1 for r in h),
                                                  note='Unplanned cross-run diagnostic only, different schedule/cache/time; never substitutes for frozen repetition2 or primary comparison',rows=h))
    print(json.dumps(dict(performance={m:dict(correct=d['correct'],accuracy=d['accuracy']) for m,d in performance.items()},paired={k:stats[k] for k in ('accuracy_delta','repaired','regressed','both_correct','both_wrong','question_cluster_CI95')},suspects=[r['job_id'] for r in rows if r['wrong_example_answer_equal']]),ensure_ascii=False))

if __name__=='__main__':gather()
