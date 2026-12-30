"""Prepare only the replacement Top1-vs-Top1 48-call DISABLED candidate."""
import collections,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import BANK,read,jl,sha,digest
from scripts.review_abstract_branches_v11 import OUT,OLD,save,lines
from src.fewshot_retrieval import present
METHODS=('J0_ORIGINAL_TOP1','J1_ABSTRACT_BRANCH_TOP1')

def main():
    assert not (OUT/'candidate_manifest.json').exists()
    def guard(event,args):
        if event=='socket.connect':raise PermissionError('Offline only')
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            s=str(args[0]).replace('\\','/').lower()
            if any(k in s for k in ('private_gold','offline_reference','scored_rows','semantic_notes','full48','full72','full96')):
                raise PermissionError('No target gold or historical outcomes')
    sys.addaudithook(guard)
    review=read(OUT/'source_branch_review_receipt.json');assert review['identical_pairs']==11 and review['source_path_different_pairs']==13
    save('experiment_design_before_payload.json',dict(enabled=False,execution_authorized=False,calls=48,targets=24,methods=METHODS,
         examples_per_job=1,selection='First original frozen F2 ID, no rerank or refill; same source in both methods',
         reason='11/24 selected Top2 pairs remain identical after source branch preservation; both arms one example',
         sampling_seed=20261216,order_seed=2026122304,bootstrap_seed=2026122302,
         ordering='Exact old balanced paired-block order; 12/12 overall, 2/2 per game, adjacent pairs',
         baseline='Fresh original Top1, not historical two-example G1; no old responses reused',
         intervention='Only render the selected Top1 example differently between arms; all other messages and settings identical',
         not_prepared='No new two-example48 run, no extra comparison, no change to library/retrieval',
         old_two_example_candidate='Preserved byte-for-byte and disabled; not part of this future48',
         source_branch_premises='Conditions describe the source instance class, never facts about the target',
         new_model_calls=0))
    bank={e['example_id']:e for e in jl(BANK)};rs={r['example_id']:r for r in jl(OUT/'selected_source_renderings24.jsonl')}
    parents=jl(OLD/'jobs_frozen_disabled48.jsonl');choices=jl(OLD/'retrieval_choices24_unchanged.jsonl')
    byid={c['sample_id']:c for c in choices};jobs=[];invariants=[];newchoices=[]
    for j in parents:
        eid=byid[j['sample_id']]['example_ids'][0];method=METHODS[0] if j['method']=='H0_ORIGINAL' else METHODS[1]
        payload=copy.deepcopy(j['payload']);text=present(bank[eid],True) if method==METHODS[0] else rs[eid]['rendered_example']
        payload['messages'][1]['content']='以下为一个已解示例：\n'+text
        assert payload['messages'][0]==j['payload']['messages'][0] and payload['messages'][2:]==j['payload']['messages'][2:]
        assert {k:v for k,v in payload.items() if k!='messages'}=={k:v for k,v in j['payload'].items() if k!='messages'}
        jobs.append(dict(job_id=j['sample_id']+'__'+method,sample_id=j['sample_id'],game_type=j['game_type'],method=method,
                         seed=20261216,example_ids=[eid],original_F2_top2=byid[j['sample_id']]['example_ids'],examples_per_job=1,
                         parent_V1_job_id=j['job_id'],parent_V1_payload_sha256=j['payload_sha256'],
                         pair_block=j['pair_block'],position_in_pair=j['position_in_pair'],ordinal=j['ordinal'],
                         payload=payload,payload_sha256=digest(payload),enabled=False))
    grouped=collections.defaultdict(list)
    for j in jobs:grouped[j['sample_id']].append(j)
    for sid,pair in grouped.items():
        a,b=[next(j for j in pair if j['method']==m) for m in METHODS];x,y=a['payload'],b['payload']
        assert len(a['example_ids'])==len(b['example_ids'])==1 and a['example_ids']==b['example_ids']==byid[sid]['example_ids'][:1]
        assert x['messages'][0]==y['messages'][0] and x['messages'][2:]==y['messages'][2:]
        assert {k:v for k,v in x.items() if k!='messages'}=={k:v for k,v in y.items() if k!='messages'}
        invariants.append(dict(sample_id=sid,both_exactly_one_example=True,same_original_F2_top1=True,
                               target_system_protocol_and_config_unchanged=True,only_example_rendering_differs=True,
                               source_branch_premises_not_target_state=True,payload_hashes=[a['payload_sha256'],b['payload_sha256']]))
        newchoices.append(dict(sample_id=sid,game_type=a['game_type'],original_F2_top2=byid[sid]['example_ids'],
                               used_top1=a['example_ids'][0],both_arms_count=1,original_first=pair[0]['method']==METHODS[0]))
    lines('jobs_top1_frozen_disabled48.jsonl',jobs);lines('top1_selection24.jsonl',newchoices);lines('payload_invariants24.jsonl',invariants)
    balance=dict(overall_original_first=sum(c['original_first'] for c in newchoices),overall_abstract_first=sum(not c['original_first'] for c in newchoices),
                 per_game={g:dict(original_first=sum(c['original_first'] for c in newchoices if c['game_type']==g),
                                  abstract_first=sum(not c['original_first'] for c in newchoices if c['game_type']==g)) for g in sorted({c['game_type'] for c in newchoices})},
                 adjacent_pairs=True,exact_parent_order=True,examples_per_arm=1)
    assert balance['overall_original_first']==balance['overall_abstract_first']==12
    assert all(v==dict(original_first=2,abstract_first=2) for v in balance['per_game'].values())
    save('order_balance.json',balance)
    cfg=read(OLD/'experiment_config_disabled.json');cfg.update(version='abstract-fewshot-v1.1-top1',groups=list(METHODS),fixed_examples=1,
         enabled=False,readiness=False,execution_authorized=False,approval='WAIT_USER_REVIEW_AND_NEW_EXPLICIT_EXECUTION_CONFIRMATION',
         max_input_tokens=7936,exact_static_input_budget_verified=False)
    save('experiment_config_disabled.json',cfg)
    protocol=read(OLD/'evaluation_protocol_frozen.json');protocol['methods']=list(METHODS)
    protocol['exposure_specific_metrics']={METHODS[0]:protocol['exposure_specific_metrics']['H0_ORIGINAL'],METHODS[1]:protocol['exposure_specific_metrics']['H1_ABSTRACT']}
    protocol['symmetric_review']['labels'].append('source instance symbolic branch premise incorrectly adopted as a target fact')
    protocol['common_mechanism_endpoints'].append('source-only branch premise substituted for target condition evaluation')
    protocol['limitations']=['one common seed, one repetition, no generation determinism guarantee',
       'only one source example in each arm; results do not compare against historical two-example G1',
       'Top1 can omit a useful alternative branch shown by old Top2; this pilot only compares corresponding single-example representations',
       'format, length, numeric detail and conditional source-path representation change as a package',
       'original source coverage gaps unchanged; no new rule knowledge',
       'development questions, shared source families and historical exposure retained; no independent final test']
    protocol.update(examples_per_job=1,baseline='Fresh original F2 Top1',candidate='Corresponding source-branch abstract F2 Top1',
                    cache_policy='Identical in both arms, sequential adjacent requests, same keep_alive; do not reuse saved responses. Log prompt_eval/cache counters if exposed, NA otherwise; no fabricated cache zero.',
                    execution_record='Log seed/options, ordinal, start/end, pending/received, raw payload/response/Thinking/final and hash; no retries or automatic remaining runs.')
    save('evaluation_protocol_frozen.json',protocol)
    (OUT/'public_targets24_unchanged.jsonl').write_bytes((OLD/'public_targets24_unchanged.jsonl').read_bytes())
    save('payload_build_receipt.json',dict(jobs=48,only_one_candidate=True,examples_per_arm=1,public24_sha256=sha(OUT/'public_targets24_unchanged.jsonl'),
         parent_jobs_sha256=sha(OLD/'jobs_frozen_disabled48.jsonl'),parent_choices_sha256=sha(OLD/'retrieval_choices24_unchanged.jsonl'),
         source_compilation_preceded_target_payload_load=True,source_compiler_opened_no_target_panel=True,
         target_gold_read=False,historical_outputs_read=False,model_calls=0,network_calls=0,services_started=0))
    print(json.dumps(dict(jobs=len(jobs),examples_per_arm=1,balanced=balance,enabled=False)))
if __name__=='__main__':main()
