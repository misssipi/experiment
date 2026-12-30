"""Post-shutdown scoring and symmetric evidence assembly, never generation."""
import collections,csv,json,random,re,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_execution_common import OUT as RUN,PLAN,METHODS,analysis_gate,read,jl,sha,digest,stamp
from src.answer_protocol import score_one,inspect_response,canonical
OUT=RUN/'analysis';OUT.mkdir(exist_ok=True)
def save(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2,default=str)+'\n',encoding='utf-8')
def lines(n,xs):(OUT/n).write_text(''.join(json.dumps(x,ensure_ascii=False,default=str)+'\n' for x in xs),encoding='utf-8')
def csvout(n,rows):
    with (OUT/n).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader()
        w.writerows({k:json.dumps(v,ensure_ascii=False,default=str) if isinstance(v,(dict,list)) else v for k,v in r.items()} for r in rows)
def numeric_summary(rows,key):
    known=[r[key] for r in rows if r[key] is not None]
    return dict(n_observed=len(known),n_missing=len(rows)-len(known),total=sum(known) if len(known)==len(rows) else None,
                observed_sum=sum(known) if known else None,mean=statistics.mean(known) if known else None,median=statistics.median(known) if known else None)
def summary(rs):
    return dict(n=len(rs),correct=sum(r['correct'] for r in rs),accuracy=statistics.mean(r['correct'] for r in rs),
         protocol_valid=sum(r['protocol_valid'] for r in rs),json_valid=sum(r['json_valid'] for r in rs),truncated=sum(r['truncated'] for r in rs),
         efficiency={k:numeric_summary(rs,k) for k in ('static_input_tokens','input_tokens','cached_tokens','output_tokens','thinking_characters','wall_seconds','prompt_seconds','decode_seconds','decode_tokens_per_second')})
def main():
    assert not (OUT/'analysis_seal.json').exists(),'Analysis already sealed; use a new version'
    jobs=analysis_gate();public={r['sample_id']:r for r in jl(RUN/'public_targets.jsonl')};gold={};seen=0
    ref=ROOT/read(PLAN/'candidate_manifest.json')['target_reference_binding']['path']
    with ref.open(encoding='utf-8') as f:
        for line in f:
            seen+=1;m=re.search(r'"sample_id"\s*:\s*"([^"]+)"',line)
            if m and m.group(1) in public:gold[m.group(1)]=json.loads(line)
    assert len(gold)==24
    save('reference_access_receipt.json',dict(at=stamp(),reference_sha256=sha(ref),lines_streamed=seen,selected_records_parsed=24,
         worker_exited=True,service_stopped=True,inference_authorization_closed=True,final_independent_test_opened=False))
    bank={e['example_id']:e for e in jl(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl')}
    tok={r['job_id']:r['input_tokens'] for r in jl(RUN/'input_token_measurements.jsonl')};rows=[];packets=[]
    for i,j in enumerate(jobs):
        path=RUN/'raw'/(j['job_id']+'.json');raw=read(path);res=raw['response'];msg=res.get('message',{});thinking=msg.get('thinking','');final=msg.get('content','')
        s=public[j['sample_id']];g=gold[j['sample_id']];e=bank[j['example_ids'][0]]
        score=score_one(s,final,g['answer']);actual=inspect_response(s,final).get('answer');expected=canonical(s,g['answer'])
        assert raw['execution_ordinal']==i+1 and raw['seed']==20261216 and raw['example_ids']==j['example_ids']
        sourceanswer=canonical(s,e['answer']) if set(e['answer'])==set(s['participants']) else None
        equal=actual is not None and sourceanswer is not None and actual==sourceanswer
        t_sec=res.get('eval_duration',0)/1e9
        row=dict(job_id=j['job_id'],sample_id=j['sample_id'],game_type=j['game_type'],method=j['method'],seed=j['seed'],execution_ordinal=i+1,
             example_id=e['example_id'],source_game=e['game_type'],correct=score['end_to_end_correct'],**score,
             actual_answer={p:str(v) for p,v in actual.items()} if isinstance(actual,dict) else actual,expected_answer={p:str(v) for p,v in expected.items()},
             static_input_tokens=tok[j['job_id']],input_tokens=res.get('prompt_eval_count'),cached_tokens=res.get('prompt_eval_cached_count'),
             output_tokens=res.get('eval_count'),thinking_tokens=None,thinking_characters=len(thinking),wall_seconds=raw['wall_seconds'],
             prompt_seconds=res.get('prompt_eval_duration')/1e9 if res.get('prompt_eval_duration') is not None else None,
             decode_seconds=t_sec if res.get('eval_duration') is not None else None,
             decode_tokens_per_second=res.get('eval_count')/t_sec if res.get('eval_count') is not None and t_sec>0 else None,
             truncated=res.get('done_reason')=='length',payload_sha256=j['payload_sha256'],raw_sha256=sha(path),raw_path=path.relative_to(ROOT).as_posix(),
             started_at=raw['started_at'],ended_at=raw['ended_at'],pair_position=j['position_in_pair'],
             source_answer_equality=bool(equal),equality_interpretation='EXPOSED_FINGERPRINT_NOT_COPY_PROOF' if j['method']==METHODS[0] else 'SHADOW_NOT_EXPOSED_NOT_COPY_EVIDENCE',
             concrete_copy_detection_status='EXPOSED_DIAGNOSTIC' if j['method']==METHODS[0] else 'NA_NOT_EXPOSED_NOT_ZERO')
        rows.append(row)
        packets.append(dict(**row,public_target=s,target_reference_claims=g['claims'],source_example=e,
             actual_rendered_source=j['payload']['messages'][1]['content'],thinking=thinking,final=final,
             semantic_review_status='PENDING_LLM_ASSISTED_FULL_TEXT_REVIEW',causal_attribution='Unknown'))
    lines('scored_rows.jsonl',rows);save('scored_rows.json',rows);csvout('scored_rows.csv',rows);lines('full48_symmetric_evidence.jsonl',packets)
    perf={m:summary([r for r in rows if r['method']==m])|dict(per_game={g:summary([r for r in rows if r['method']==m and r['game_type']==g]) for g in sorted({r['game_type'] for r in rows})}) for m in METHODS}
    save('performance.json',perf)
    ix={(r['sample_id'],r['method']):r for r in rows};pairs=[]
    for sid in sorted(public):
        a,b=[ix[sid,m] for m in METHODS]
        pairs.append(dict(sample_id=sid,game_type=a['game_type'],original_correct=a['correct'],abstract_correct=b['correct'],
            delta=int(b['correct'])-int(a['correct']),original_job_id=a['job_id'],abstract_job_id=b['job_id'],original_answer=a['actual_answer'],abstract_answer=b['actual_answer'],
            expected_answer=a['expected_answer'],first_method=METHODS[0] if a['execution_ordinal']<b['execution_ordinal'] else METHODS[1],
            wall_delta_seconds=b['wall_seconds']-a['wall_seconds'],output_token_delta=b['output_tokens']-a['output_tokens'] if b['output_tokens'] is not None and a['output_tokens'] is not None else None,
            original_cached_tokens=a['cached_tokens'],abstract_cached_tokens=b['cached_tokens']))
    groups=collections.defaultdict(list)
    for p in pairs:groups[p['game_type']].append(p['delta'])
    assert len(groups)==6 and all(len(v)==4 for v in groups.values())
    rng=random.Random(2026122302);boot=sorted(statistics.mean(rng.choice(v) for _,v in sorted(groups.items()) for _ in v) for _ in range(10000))
    stats=dict(n_questions=24,n_pairs=24,seed=20261216,repetitions=1,accuracy_delta=statistics.mean(p['delta'] for p in pairs),
        repaired=sum(p['delta']==1 for p in pairs),regressed=sum(p['delta']==-1 for p in pairs),
        both_correct=sum(p['original_correct'] and p['abstract_correct'] for p in pairs),both_wrong=sum(not p['original_correct'] and not p['abstract_correct'] for p in pairs),
        bootstrap_CI95=[boot[int(.025*9999)],boot[int(.975*9999)]],bootstrap_seed=2026122302,bootstrap_reps=10000,
        unit='question within game; source-family dependence remains, exploratory interval only',across_seed_robustness='NA',repeat_consistency='NA',pairs=pairs)
    save('paired_statistics.json',stats);csvout('paired24.csv',pairs)
    lines('execution_order_cache48.jsonl',[{k:r[k] for k in ('job_id','method','seed','execution_ordinal','pair_position','payload_sha256','static_input_tokens','input_tokens','cached_tokens','started_at','ended_at')} for r in rows])
    save('order_cache_diagnostics.json',dict(first_method_counts=dict(collections.Counter(p['first_method'] for p in pairs)),
        per_position={m:{str(pos):summary([r for r in rows if r['method']==m and r['pair_position']==pos]) for pos in (1,2)} for m in METHODS},
        equal_cache_policy=True,cache_effect_causal='Unknown',no_response_reuse=True,same_seed_deterministic='NOT_ASSUMED',
        actual_cache_counter='prompt_eval_cached_count when present, NA when absent; not inferred from elapsed time or prompt_eval_count'))
    for start in range(0,48,8):
        text=['# 对称全文审查批次 '+str(start//8+1)+'\n\n两侧均审查，正确响应也保留；精确引文后续映射到thinking/final字符偏移。\n']
        for p in packets[start:start+8]:
            text.append('\n## '+p['job_id']+'\n\n公开目标题面：\n```json\n'+json.dumps(p['public_target'],ensure_ascii=False,indent=2)+'\n```\n\n实际源例表示：\n```\n'+p['actual_rendered_source']+'\n```\n\n目标参考（仅离线）：\n```json\n'+json.dumps(dict(answer=p['expected_answer'],claims=p['target_reference_claims']),ensure_ascii=False,indent=2)+'\n```\n\n完整Thinking：\n```\n'+p['thinking']+'\n```\n\n完整终答：\n```\n'+p['final']+'\n```\n')
        (OUT/('review_batch'+str(start//8+1)+'.md')).write_text('\n'.join(text),encoding='utf-8')
    save('scoring_receipt.json',dict(at=stamp(),responses=48,pairs=24,raw_hashes={r['raw_path']:r['raw_sha256'] for r in rows},
        execution_seal_sha256=sha(RUN/'execution_seal.json'),score_one_sha256=sha(ROOT/'src/answer_protocol.py'),
        all_payload_hashes_match=True,all_single_attempt=True,service_stopped=True,new_model_calls=0,
        semantic_reviews='PENDING_FULL_TEXT_REVIEW',no_copy_verdict_from_equality=True))
    print(json.dumps(dict(correct={m:d['correct'] for m,d in perf.items()},paired={k:v for k,v in stats.items() if k!='pairs'}),ensure_ascii=False))
if __name__=='__main__':main()
