"""Offline vocabulary token accounting for revised Top1 candidate."""
import json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import read,jl
from scripts.review_abstract_branches_v11 import OUT,save,lines
from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
from scripts.prepare_abstract_top1_v11 import METHODS

def main():
    assert not (OUT/'candidate_manifest.json').exists()
    # Reuse the established 216 exact tokenizer calibration cases in a fresh
    # measurement process; raw historical correctness/Thinking are not loaded.
    parent=read(ROOT/'results/abstract_fewshot_v1/offline_token_budget_receipt.json')
    assert parent['all216_calibration_match'] and len(parent['checks'])==216
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    from scripts.abstract_fewshot_common import BANK
    from src.fewshot_retrieval import present
    bank={e['example_id']:e for e in jl(BANK)};old=ROOT/'results/fewshot_pilot_v21'
    oldjobs={j['job_id']:j for j in jl(old/'jobs_frozen.jsonl')};checks=[]
    for c in parent['checks']:
        text=present(bank[c['id']],True) if c['id'] in bank else rendered(oldjobs[c['id']]['payload'])
        n=len(tok.encode(text));assert n==c['expected'];checks.append(dict(id=c['id'],actual=n,expected=c['expected']))
    measure=[]
    for j in jl(OUT/'jobs_top1_frozen_disabled48.jsonl'):
        n=len(tok.encode(rendered(j['payload'])));assert n+8192+256<=16384
        measure.append(dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=n,output_cap=8192,margin=256,context=16384,within_budget=True))
    lines('static_input_tokens48.jsonl',measure)
    idx={(r['sample_id'],r['method']):r['input_tokens'] for r in measure};deltas=[idx[s,METHODS[1]]-idx[s,METHODS[0]] for s in sorted({r['sample_id'] for r in measure})]
    receipt=dict(all216_calibration_match=True,checks=checks,all_fit=True,max_input=max(r['input_tokens'] for r in measure),
        by_method={m:dict(min=min(r['input_tokens'] for r in measure if r['method']==m),median=statistics.median(r['input_tokens'] for r in measure if r['method']==m),max=max(r['input_tokens'] for r in measure if r['method']==m),total=sum(r['input_tokens'] for r in measure if r['method']==m)) for m in METHODS},
        abstract_minus_original=dict(min=min(deltas),median=statistics.median(deltas),max=max(deltas)),
        metadata_bytes_read=tok.metadata_bytes,tensors_read=0,weights_loaded=False,model_calls=0,services_started=0,network_calls=0,
        calibration_expected_counts='Prior sealed216 tokenizer counts; no historical raw answers or Thinking read')
    save('offline_token_budget_receipt.json',receipt)
    cfg=read(OUT/'experiment_config_disabled.json');cfg['exact_static_input_budget_verified']=True;save('experiment_config_disabled.json',cfg)
    print(json.dumps({k:v for k,v in receipt.items() if k!='checks'}))
if __name__=='__main__':main()
