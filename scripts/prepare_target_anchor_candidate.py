"""Freeze a DISABLED prompt-only proposal. No execution function or model client.

Only public frozen G1 jobs and the original bank enter prompt construction.
Two seeds and two within-seed repetitions address observed same-seed variation.
"""
import copy, hashlib, json, random, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/coverage_mechanism_review_v1/anchor_candidate'
RUN=ROOT/'results/coverage_fewshot_v1/execution96'
BANK=ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'
SEEDS=(20261216,20261223)
ORDER_SEED=2026122301
ANCHOR='仅回答<TARGET_TO_ANSWER>中的目标题。<REFERENCE_EXAMPLES>中的状态数值、规则编号、主体对应关系和答案只属于各自示例，不得替代目标题的输入或答案。'

def read(p):return json.loads(p.read_text(encoding='utf-8'))
def jl(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(x):return hashlib.sha256(json.dumps(x,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
def dump(n,x):(OUT/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def lines(n,xs):(OUT/n).write_text(''.join(json.dumps(x,ensure_ascii=False)+'\n' for x in xs),encoding='utf-8')

def anchored_payload(p):
    p=copy.deepcopy(p)
    p['messages'][1]['content']='<REFERENCE_EXAMPLES>\n'+p['messages'][1]['content']+'\n</REFERENCE_EXAMPLES>'
    p['messages'][2]['content']='<TARGET_TO_ANSWER>\n'+p['messages'][2]['content']+'\n</TARGET_TO_ANSWER>\n'+ANCHOR
    return p

def main():
    OUT.mkdir(exist_ok=True)
    assert not (OUT/'candidate_manifest.json').exists(), 'Frozen proposal; never overwrite'
    # Audit hook for this construction process: no scores, target Gold or network.
    def guard(event,args):
        if event=='socket.connect':raise PermissionError('Offline construction only')
        if event=='open' and isinstance(args[0],(str,bytes,Path)):
            name=str(args[0]).replace('\\','/').lower()
            if any(k in name for k in ('private_gold','offline_reference','scored_rows','full72_evidence','semantic_notes','full96_error_evidence','reference.json')):
                raise PermissionError('Outcome/reference input prohibited in candidate construction')
    sys.addaudithook(guard)
    alljobs=jl(RUN/'jobs_frozen.jsonl');g1=sorted([j for j in alljobs if j['method']=='G1'],key=lambda j:j['sample_id'])
    bank={e['example_id']:e for e in jl(BANK)}
    assert len(g1)==24 and len(bank)==108
    for j in g1:assert len(j['example_ids'])==2 and all(e in bank for e in j['example_ids'])
    protocol=dict(status='OFFLINE_PROPOSAL_DISABLED',enabled=False,readiness=False,execution_authorized=False,
                  methods=['G1_ORIGINAL','G1_ANCHORED'],targets=24,seeds=list(SEEDS),within_seed_repetitions=2,prospective_calls=192,
                  order_seed=ORDER_SEED,selection='Reuse exact original24 G1 F2 selected IDs/order; no retrieval re-run',
                  bank_sha256=sha(BANK),parent_jobs_sha256=sha(RUN/'jobs_frozen.jsonl'),
                  candidate_change='Boundary tags around unchanged example and target messages; one fixed scope instruction. System and all example/target contents unchanged inside tags.',
                  sampling='Original options except the common prespecified seed',
                  no_ledger=True,no_reflection=True,no_retrieval_change=True,no_new_examples=True,
                  primary='Question-level mean paired end_to_end_correct difference across 2 seeds x 2 repetitions; 24 question clusters, not 96 independent questions',
                  secondary=['per seed and per game accuracy; repair/regression/stable counts','within-seed repeat disagreement per method','wrong full-answer equality screen followed by full-response LLM-assisted review with Unknown','protocol validity, tokens and wall time'],
                  uncertainty='Exploratory game-stratified question bootstrap (10000; fixed seed2026122302); also report all seed/repetition cell outcomes. No independent final test or innovation claim.',
                  decision='Consider further independent validation only if mean paired gain >0 and both seeds show positive mean paired gain, protocol-valid count is not lower, and wrong full-example equality does not increase. Mixed/zero gains or gains confined to one seed: no promotion; no search for a third seed or posthoc variant.',
                  stopping='Exactly192 completed attempts if separately authorized; no retries/replays/optional stopping. Infrastructure pending stops collection; protocol failures retained as incorrect. No scoring until worker exit and service stop.',
                  limitation='Second prompt adds text/tokens; effect is of boundary+scope package. Same seed does not guarantee deterministic outputs; two repetitions only estimate variability imprecisely. Historical G1 not reused as a new control.')
    dump('validation_protocol.json',protocol)  # Seeds fixed before any prospective outputs exist.
    rng=random.Random(ORDER_SEED);rng.shuffle(g1)
    # Eight distinct cells; cyclic rotations give every cell each position 3 times.
    cells=[(SEEDS[0],1,'G1_ORIGINAL'),(SEEDS[0],1,'G1_ANCHORED'),
           (SEEDS[0],2,'G1_ANCHORED'),(SEEDS[0],2,'G1_ORIGINAL'),
           (SEEDS[1],1,'G1_ANCHORED'),(SEEDS[1],1,'G1_ORIGINAL'),
           (SEEDS[1],2,'G1_ORIGINAL'),(SEEDS[1],2,'G1_ANCHORED')]
    jobs=[];invariants=[]
    for block,j in enumerate(g1):
        order=cells[block%8:]+cells[:block%8]
        for pos,(seed,rep,method) in enumerate(order):
            p=copy.deepcopy(j['payload']);p['options']['seed']=seed
            if method=='G1_ANCHORED':p=anchored_payload(p)
            jobs.append(dict(job_id=f"{j['sample_id']}__{method}__seed{seed}__rep{rep}",sample_id=j['sample_id'],game_type=j['game_type'],method=method,
                             seed=seed,repetition=rep,ordinal=len(jobs)+1,block=block+1,position=pos+1,
                             example_ids=j['example_ids'],parent_G1_payload_sha256=j['payload_sha256'],payload_sha256=digest(p),payload=p,enabled=False))
        candidate=anchored_payload(j['payload']);assert candidate['messages'][0]==j['payload']['messages'][0]
        assert len(candidate['messages'])==3 and [m['role'] for m in candidate['messages']]==['system','user','user']
        assert candidate['messages'][1]['content']=='<REFERENCE_EXAMPLES>\n'+j['payload']['messages'][1]['content']+'\n</REFERENCE_EXAMPLES>'
        assert candidate['messages'][2]['content']=='<TARGET_TO_ANSWER>\n'+j['payload']['messages'][2]['content']+'\n</TARGET_TO_ANSWER>\n'+ANCHOR
        assert {k:v for k,v in candidate.items() if k!='messages'}=={k:v for k,v in j['payload'].items() if k!='messages'}
        invariants.append(dict(sample_id=j['sample_id'],example_ids=j['example_ids'],original_example_body_sha256=digest(j['payload']['messages'][1]['content']),
                               original_target_body_sha256=digest(j['payload']['messages'][2]['content']),prompt_only_verified=True))
    lines('jobs_proposed_disabled192.jsonl',jobs);lines('prompt_invariants24.jsonl',invariants)
    # Static vocabulary metadata only, never model tensors, warmup or generation.
    from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    calibration=[]
    for j in alljobs:
        r=read(RUN/'raw'/(j['job_id']+'.json'))
        calibration.append(dict(job_id=j['job_id'],expected=r['response']['prompt_eval_count'],actual=len(tok.encode(rendered(j['payload'])))))
    assert all(c['actual']==c['expected'] for c in calibration)
    measures=[]
    for j in jobs:
        n=len(tok.encode(rendered(j['payload'])));assert n+8192+256<=16384
        measures.append(dict(job_id=j['job_id'],method=j['method'],input_tokens=n,within_context=True))
    lines('static_input_tokens192.jsonl',measures)
    dump('token_budget_receipt.json',dict(calibration=calibration,all96_match=True,max_input=max(r['input_tokens'] for r in measures),
                                        max_original=max(r['input_tokens'] for r in measures if r['method']=='G1_ORIGINAL'),
                                        max_anchored=max(r['input_tokens'] for r in measures if r['method']=='G1_ANCHORED'),
                                        added_tokens_by_target=[len(tok.encode(rendered(anchored_payload(j['payload']))))-len(tok.encode(rendered(j['payload']))) for j in g1],
                                        metadata_bytes_read=tok.metadata_bytes,tensors_read=0,services_started=0,model_calls=0,weights_loaded=False))
    # A concrete readable complete prompt, chosen by ID without referring to outcomes.
    first=min(g1,key=lambda j:j['sample_id']);example=anchored_payload(first['payload'])
    (OUT/'prompt_preview.txt').write_text('\n\n'.join('ROLE '+m['role']+'\n'+m['content'] for m in example['messages']),encoding='utf-8')
    dump('candidate_manifest.json',dict(status='OFFLINE_PROPOSAL_DISABLED',enabled=False,execution_authorized=False,seeds=list(SEEDS),prospective_calls=192,
                                      parent_bank_sha256=sha(BANK),parent_jobs_sha256=sha(RUN/'jobs_frozen.jsonl'),
                                      files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.iterdir() if p.is_file()},
                                      builder_sha256=sha(Path(__file__)),model_calls=0,network_calls=0,services_started=0))
    print(json.dumps(dict(prospective_calls=192,enabled=False,max_input=max(r['input_tokens'] for r in measures)),ensure_ascii=False))

if __name__=='__main__':main()
