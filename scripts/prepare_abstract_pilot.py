"""Render-after-selection48 proposal; no target answers/outcomes or inference."""
import collections,copy,json,random,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,read,jl,sha,digest,save,lines
SEED=20261216
ORDER_SEED=2026122304
METHODS=('H0_ORIGINAL','H1_ABSTRACT')
def main():
    assert not (OUT/'candidate_manifest.json').exists(),'Frozen proposal; use another version'
    built=read(OUT/'source_build_receipt.json')
    assert sha(OUT/'abstract_renderings108.jsonl')==built['renderings_sha256']
    assert sha(ROOT/'src/abstract_fewshot.py')==built['renderer_sha256']
    assert read(OUT/'deterministic_verification_receipt.json')['all_original_answers_claims_events_pass']
    def guard(event,args):
        if event=='socket.connect':raise PermissionError('Offline payload preparation only')
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            name=str(args[0]).replace('\\','/').lower()
            if any(k in name for k in ('private_gold','offline_reference','scored_rows','full48','full72','full96','semantic_notes')):
                raise PermissionError('Target reference, outcomes or review notes forbidden')
    sys.addaudithook(guard)
    # Written before public panel/request load. No correctness/expected gain input.
    design=dict(status='OFFLINE_PROPOSAL_NOT_EXECUTION',enabled=False,execution_authorized=False,targets=24,calls=48,
                methods=list(METHODS),sampling_seed=SEED,order_seed=ORDER_SEED,bootstrap_seed=2026122302,examples_per_job=2,
                selection='Exact original G1 F2 example IDs and order from frozen24; no retrieval recomputation',
                ordering='Within each game, rank4 public sample IDs by fixed hash; first2 original-first, next2 abstract-first. Shuffle24 paired blocks with fixed order_seed. Each pair adjacent.',
                intervention='Only examples user-message content after F2 changes. No boundary anchoring, added check instructions, ledger, reflection or retrieval modules.',
                baseline='Fresh24 original-G1 requests; historical responses never reused as current controls',
                primary='End-to-end accuracy and question-paired repair/regression on all24, not a favorable subset',
                limitation='One common seed, one repetition; no deterministic-output guarantee or cross-seed/within-seed repeat estimate',
                frozen_gate='Exploratory: net repairs at least2/24, protocol-valid count not lower, and comparable target-inapplicable-operation errors not higher after symmetric review. One net gain inconclusive; nonpositive not supportive. Unknown not treated as no interference. No automatic next stage.',
                remaining_anchor144='PAUSED_DISABLED',other384_4B_64='DISABLED')
    save('experiment_design_before_panel.json',design)
    parents=[j for j in jl(ROOT/'results/coverage_fewshot_v1/execution96/jobs_frozen.jsonl') if j['method']=='G1']
    assert len(parents)==24 and all(j['payload']['options']['seed']==SEED for j in parents)
    rendered={e['example_id']:e for e in jl(OUT/'abstract_renderings108.jsonl')};bank={e['example_id']:e for e in jl(BANK)}
    grouped=collections.defaultdict(list)
    for j in parents:grouped[j['game_type']].append(j)
    assert len(grouped)==6 and all(len(v)==4 for v in grouped.values())
    original_first={}
    for game,js in sorted(grouped.items()):
        ranked=sorted(js,key=lambda j:digest(dict(order_seed=ORDER_SEED,sample_id=j['sample_id'])))
        original_first.update({j['sample_id']:i<2 for i,j in enumerate(ranked)})
    blocks=sorted(parents,key=lambda j:j['sample_id']);random.Random(ORDER_SEED).shuffle(blocks)
    jobs=[];choices=[];invariants=[]
    for block,j in enumerate(blocks):
        es=[rendered[eid] for eid in j['example_ids']]
        assert len(es)==2 and all(e['task_type']=='combined' for e in es)
        abstract=copy.deepcopy(j['payload'])
        abstract['messages'][1]['content']='以下为两个已解示例：\n'+'\n'.join(e['rendered_example'] for e in es)
        assert abstract['messages'][0]==j['payload']['messages'][0] and abstract['messages'][2]==j['payload']['messages'][2]
        assert {k:v for k,v in abstract.items() if k!='messages'}=={k:v for k,v in j['payload'].items() if k!='messages'}
        order=METHODS if original_first[j['sample_id']] else tuple(reversed(METHODS))
        for position,method in enumerate(order):
            payload=j['payload'] if method==METHODS[0] else abstract
            jobs.append(dict(job_id=j['sample_id']+'__'+method,sample_id=j['sample_id'],game_type=j['game_type'],method=method,
                             seed=SEED,example_ids=j['example_ids'],parent_G1_payload_sha256=j['payload_sha256'],
                             pair_block=block+1,position_in_pair=position+1,ordinal=len(jobs)+1,payload=payload,payload_sha256=digest(payload),enabled=False))
        choices.append(dict(sample_id=j['sample_id'],game_type=j['game_type'],example_ids=j['example_ids'],
                            abstract_text_hashes=[e['rendered_sha256'] for e in es],identical_abstract_examples=es[0]['rendered_example']==es[1]['rendered_example'],
                            original_first=original_first[j['sample_id']],selection_unchanged=True,
                            source_family_labels=[bank[eid]['source_template_id'] for eid in j['example_ids']]))
        invariants.append(dict(sample_id=j['sample_id'],system_unchanged=True,target_user_message_unchanged=True,model_options_format_unchanged=True,
                               selected_IDs_and_order_unchanged=True,source_state_not_in_abstract=True,no_extra_anchor_or_check_instruction=True,
                               original_payload_exact=digest(j['payload'])==j['payload_sha256']))
    lines('jobs_frozen_disabled48.jsonl',jobs);lines('retrieval_choices24_unchanged.jsonl',choices);lines('payload_invariants24.jsonl',invariants)
    save('order_balance.json',dict(overall_original_first=sum(original_first.values()),overall_abstract_first=24-sum(original_first.values()),
                                   per_game={g:dict(original_first=sum(original_first[j['sample_id']] for j in v),abstract_first=sum(not original_first[j['sample_id']] for j in v)) for g,v in grouped.items()},
                                   adjacent_pairs=True,duplicate_abstract_pairs=sum(c['identical_abstract_examples'] for c in choices),
                                   policy='Keep two original selected slots even when abstract texts coincide; no deduplication/refill/retrieval change'))
    config=copy.deepcopy(read(ROOT/'results/coverage_fewshot_v1/execution96/execution_config.json'))
    config.update(enabled=False,readiness=False,approval='WAIT_USER_ABSTRACT_EXAMPLE_REVIEW_AND_EXPLICIT_EXECUTION_CONFIRMATION',calls=48,groups=list(METHODS),version='abstract-fewshot-v1',
                  seed=SEED,order_seed=ORDER_SEED,sampling_seed=SEED,rerank_or_weight_changes=False,exact_retrieval_reused=True)
    save('experiment_config_disabled.json',config)
    panel=ROOT/'results/coverage_fewshot_v1/pilot_public24.jsonl';(OUT/'public_targets24_unchanged.jsonl').write_bytes(panel.read_bytes())
    save('payload_build_receipt.json',dict(source_renderings_sha256=sha(OUT/'abstract_renderings108.jsonl'),source_compiler_completed_before_panel_load=True,
                                          parent_G1_jobs_sha256=sha(ROOT/'results/coverage_fewshot_v1/execution96/jobs_frozen.jsonl'),
                                          public24_sha256=sha(panel),jobs=48,model_calls=0,network_calls=0,services_started=0,target_reference_read=False,outcomes_read=False))
    print(json.dumps(dict(jobs=48,duplicates=sum(c['identical_abstract_examples'] for c in choices),original_first=sum(original_first.values()),enabled=False)))
if __name__=='__main__':main()
