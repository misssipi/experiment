"""GGUF vocabulary metadata only. No weights, model service, warmup or generation."""
import json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,read,jl,sha,save,lines
from scripts.tokenize_structure_offline import VocabularyTokenizer,rendered
from src.fewshot_retrieval import present
def main():
    tok=VocabularyTokenizer(Path.home()/'.ollama/models/blobs/sha256-3d0b790534fe4b79525fc3692950408dca41171676ed7e21db57af5c65ef6ab6')
    bank={e['example_id']:e for e in jl(BANK)};cached=read(ROOT/'results/fewshot_feasibility_v21/tokenizer_measurements_v21.json');checks=[]
    for e in cached['examples']:
        n=len(tok.encode(present(bank[e['example_id']],True)));checks.append(dict(id=e['example_id'],expected=e['V21_present_tokens'],actual=n))
    old=ROOT/'results/fewshot_pilot_v21'
    for j in jl(old/'jobs_frozen.jsonl'):
        raw=read(old/'raw'/(j['job_id']+'.json'));checks.append(dict(id=j['job_id'],expected=raw['response']['prompt_eval_count'],actual=len(tok.encode(rendered(j['payload'])))))
    assert len(checks)==216 and all(c['actual']==c['expected'] for c in checks),'Tokenizer calibration failed'
    jobs=jl(OUT/'jobs_frozen_disabled48.jsonl');measure=[]
    for j in jobs:
        n=len(tok.encode(rendered(j['payload'])));assert n+8192+256<=16384
        measure.append(dict(job_id=j['job_id'],sample_id=j['sample_id'],method=j['method'],input_tokens=n,output_cap=8192,margin=256,context=16384,within_budget=True))
    lines('static_input_tokens48.jsonl',measure)
    idx={(r['sample_id'],r['method']):r for r in measure};deltas=[idx[s,'H1_ABSTRACT']['input_tokens']-idx[s,'H0_ORIGINAL']['input_tokens'] for s in sorted({r['sample_id'] for r in measure})]
    save('offline_token_budget_receipt.json',dict(all216_calibration_match=True,checks=checks,max_input=max(r['input_tokens'] for r in measure),
                                               by_method={m:dict(min=min(r['input_tokens'] for r in measure if r['method']==m),max=max(r['input_tokens'] for r in measure if r['method']==m),total=sum(r['input_tokens'] for r in measure if r['method']==m),median=statistics.median(r['input_tokens'] for r in measure if r['method']==m)) for m in ('H0_ORIGINAL','H1_ABSTRACT')},
                                               abstract_minus_original=dict(min=min(deltas),median=statistics.median(deltas),max=max(deltas),per_question=deltas),
                                               all_fit=True,metadata_bytes_read=tok.metadata_bytes,tensors_read=0,weights_loaded=False,model_calls=0,services_started=0,network_calls=0))
    print(json.dumps(dict(calibration=216,max_input=max(r['input_tokens'] for r in measure),delta_min=min(deltas),delta_max=max(deltas),model_calls=0)))
if __name__=='__main__':main()
