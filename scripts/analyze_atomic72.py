"""Authorized post-shutdown analysis only. No inference or service imports."""
import collections,csv,json,math,random,re,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.atomic_execution_common import OUT as RUN,PLAN,read,jl,sha,digest,stamp,verify_candidate
from src.answer_protocol import score_one,inspect_response,canonical
OUT=RUN/'analysis'
METHODS=('B0','B1','M')
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf8')
def lines(n,rs):(OUT/n).write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in rs),encoding='utf8')
def csvout(n,rs):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        fields=list(dict.fromkeys(k for r in rs for k in r));w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:json.dumps(v,ensure_ascii=False,default=str) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rs)
def number(rs,k):
    v=[r[k] for r in rs if r[k] is not None]
    return dict(observed=len(v),missing=len(rs)-len(v),total=sum(v) if len(v)==len(rs) else None,mean=statistics.mean(v) if v else None,median=statistics.median(v) if v else None)
def summary(rs):
    return dict(n=len(rs),correct=sum(r['correct'] for r in rs),accuracy=sum(r['correct'] for r in rs)/len(rs),protocol_valid=sum(r['protocol_valid'] for r in rs),truncated=sum(r['truncated'] for r in rs),efficiency={k:number(rs,k) for k in ('static_input_tokens','input_tokens','cached_tokens','output_tokens','wall_seconds','prompt_seconds','decode_seconds','thinking_characters','total_seconds','load_seconds')})
def paired(rs,left,right):
    ix={(r['sample_id'],r['method']):r for r in rs};pairs=[]
    for sid in sorted({r['sample_id'] for r in rs}):
        a,b=ix[sid,left],ix[sid,right]
        pairs.append(dict(sample_id=sid,game_type=a['game_type'],stratum=a['stratum'],left_correct=a['correct'],right_correct=b['correct'],delta=int(b['correct'])-int(a['correct']),left_answer=a['actual_answer'],right_answer=b['actual_answer']))
    ds=[p['delta'] for p in pairs];rng=random.Random(20261216);n=len(ds);boot=sorted(sum(rng.choice(ds) for _ in ds)/n for _ in range(10000));repair=ds.count(1);regress=ds.count(-1);discordant=repair+regress
    return dict(comparison=right+'-'+left,n=n,repaired=repair,regressed=regress,both_correct=sum(p['left_correct'] and p['right_correct'] for p in pairs),both_wrong=sum(not p['left_correct'] and not p['right_correct'] for p in pairs),delta=sum(ds)/n,CI95=[boot[int(.025*9999)],boot[int(.975*9999)]],bootstrap_seed=20261216,bootstrap_reps=10000,bootstrap_unit='paired question, not response; shared templates remain',McNemar_exact_two_sided=min(1,2*sum(math.comb(discordant,k) for k in range(min(repair,regress)+1))/2**discordant) if discordant else 1,pairs=pairs)
def main():
    assert not (OUT/'analysis_seal.json').exists(),'Sealed; use new sidecars'
    OUT.mkdir(exist_ok=True);verify_candidate()
    assert read(RUN/'collection_complete.json')['received']==72
    assert read(RUN/'worker_exit.json')['exit_code']==0 and not (RUN/'worker.lock').exists()
    assert read(RUN/'runtime_shutdown.json')['stopped'] and not read(RUN/'execution_authorization.json')['enabled']
    seal=read(RUN/'execution_seal.json');assert all(sha(ROOT/n)==h for n,h in seal['analysis_input_hashes'].items())
    jobs=jl(RUN/'jobs_frozen.jsonl');assert len(jobs)==72 and len(list((RUN/'raw').glob('*.json')))==72
    for i,j in enumerate(jobs):
        r=read(RUN/'raw'/(j['job_id']+'.json'));assert r['status']=='received' and r['attempt']==1 and r['execution_ordinal']==i+1
        assert digest(j['payload'])==j['payload_sha256']==r['payload_sha256'] and r['payload']==j['payload']
    # Protect raw/config/candidates and historical paths; byte-only preservation check.
    protected=read(PLAN/'preservation_before.json');assert all(sha(ROOT/n)==h for n,h in protected.items())
    save('preservation_before_analysis.json',dict(protected,**{p.relative_to(ROOT).as_posix():sha(p) for p in RUN.iterdir() if p.is_file()},**{p.relative_to(ROOT).as_posix():sha(p) for p in (RUN/'raw').glob('*.json')}))
    public={r['sample_id']:r for r in jl(RUN/'public_targets.jsonl')};ref=ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl';gold={};streamed=0
    with ref.open(encoding='utf8') as f:
        for line in f:
            streamed+=1;m=re.search(r'"sample_id"\s*:\s*"([^"]+)"',line)
            if m and m.group(1) in public:gold[m.group(1)]=json.loads(line)
    assert len(gold)==24
    save('reference_access_receipt.json',dict(at=stamp(),reference_path=ref.relative_to(ROOT).as_posix(),sha256=sha(ref),lines_streamed=streamed,selected_records_parsed=24,after_shutdown=True,new_model_calls=0,independent_final_test_opened=False))
    stratum=read(RUN/'analysis_strata_frozen.json')['assignment'];tokens={r['job_id']:r['input_tokens'] for r in jl(RUN/'input_token_measurements.jsonl')};bank={e['example_id']:e for e in jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')};units={u['unit_id']:u for u in jl(PLAN/'knowledge_bank16_revised.jsonl')}
    rows=[];packets=[]
    for i,j in enumerate(jobs):
        path=RUN/'raw'/(j['job_id']+'.json');raw=read(path);res=raw['response'];msg=res['message'];thinking=msg.get('thinking','');final=msg.get('content','');s=public[j['sample_id']];g=gold[j['sample_id']]
        score=score_one(s,final,g['answer']);actual=inspect_response(s,final).get('answer');expected=canonical(s,g['answer'])
        row=dict(job_id=j['job_id'],sample_id=j['sample_id'],game_type=j['game_type'],method=j['method'],stratum=stratum[j['sample_id']],seed=20261216,execution_ordinal=i+1,position_in_triple=i%3+1,knowledge_ids=j['knowledge_ids'],example_ids=j['example_ids'],correct=score['end_to_end_correct'],**score,actual_answer={p:str(v) for p,v in actual.items()} if isinstance(actual,dict) else actual,expected_answer={p:str(v) for p,v in expected.items()},static_input_tokens=tokens[j['job_id']],input_tokens=res.get('prompt_eval_count'),cached_tokens=res.get('prompt_eval_cached_count'),output_tokens=res.get('eval_count'),thinking_tokens=None,thinking_characters=len(thinking),wall_seconds=raw['wall_seconds'],truncated=res.get('done_reason')=='length',raw_path=path.relative_to(ROOT).as_posix(),raw_sha256=sha(path),payload_sha256=j['payload_sha256'],started_at=raw['started_at'],ended_at=raw['ended_at'],source_numeric_copy_detection='EXPOSED_DIAGNOSTIC_NOT_PROOF' if j['method']=='B1' else 'NA_NOT_EXPOSED_NOT_ZERO')
        for name,field in [('prompt_seconds','prompt_eval_duration'),('decode_seconds','eval_duration'),('total_seconds','total_duration'),('load_seconds','load_duration')]:row[name]=res[field]/1e9 if res.get(field) is not None else None
        rows.append(row);packets.append(dict(**row,public_target=s,target_reference_claims=g['claims'],target_event_trace=g.get('event_trace'),actual_auxiliary_message=j['payload']['messages'][1]['content'] if len(j['payload']['messages'])==3 else None,source_examples=[bank[eid] for eid in j['example_ids']],knowledge_units=[units[uid] for uid in j['knowledge_ids']],thinking=thinking,final=final,review_status='PENDING_FULL_TEXT_REVIEW'))
    lines('scored_rows.jsonl',rows);csvout('scored_rows.csv',rows);lines('full72_symmetric_evidence.jsonl',packets)
    allstats={};pairs={}
    for name in ('all24','enhanced20','abstain4'):
        rs=rows if name=='all24' else [r for r in rows if r['stratum']==name]
        allstats[name]={m:summary([r for r in rs if r['method']==m]) for m in METHODS}
        pairs[name]={right+'-'+left:paired(rs,left,right) for left,right in [('B0','M'),('B1','M'),('B0','B1')]}
    save('performance_by_stratum.json',allstats);save('paired_statistics.json',pairs)
    save('per_game.json',{g:{m:summary([r for r in rows if r['game_type']==g and r['method']==m]) for m in METHODS} for g in sorted({r['game_type'] for r in rows})})
    # Human-readable review display is source-deduplicated; stored packet retains everything.
    for g in sorted({r['game_type'] for r in rows}):
        texts=[]
        for sid in sorted(sid for sid,s in public.items() if s['game_type']==g):
            pp=sorted([p for p in packets if p['sample_id']==sid],key=lambda p:METHODS.index(p['method']))
            texts.append('\nTARGET '+sid+'\n'+json.dumps(public[sid],ensure_ascii=False)+'\nGOLD '+json.dumps(dict(answer=pp[0]['expected_answer'],claims=pp[0]['target_reference_claims']),ensure_ascii=False))
            for p in pp:texts.append('\n## '+p['job_id']+' correct='+str(p['correct'])+'\nAUX '+str(p['actual_auxiliary_message'])+'\nTHINKING\n'+p['thinking']+'\nFINAL\n'+p['final'])
        (OUT/('review_'+g+'.txt')).write_text('\n'.join(texts),encoding='utf8')
    save('scoring_receipt.json',dict(responses=72,unique_questions=24,seed=20261216,repetitions=1,new_model_calls=0,service_stopped=True,score_one_sha256=sha(ROOT/'src/answer_protocol.py'),execution_seal_sha256=sha(RUN/'execution_seal.json'),all_attempts_one=True,semantic_reviews='PENDING_FULL_TEXT_REVIEW'))
    print(json.dumps(dict(performance={s:{m:(d['correct'],d['n']) for m,d in methods.items()} for s,methods in allstats.items()},pairs={s:{m:{k:v for k,v in d.items() if k!='pairs'} for m,d in comparisons.items()} for s,comparisons in pairs.items()}),ensure_ascii=False))
if __name__=='__main__':main()
