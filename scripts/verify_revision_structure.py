"""User-authorized limited offline hashing and NON-ANSWER metadata export.
Authorization: explicit reply in this session, 2026-12-14.
Never reads answer contents or sends private information to a model.
"""
import json,hashlib
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def save(p,x):(ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def main():
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for p,h in freeze[group].items():
            if sha(p)!=h:raise ValueError('Frozen hash mismatch')
            checked[p]=h
    path='data/private_gold/benchmark_v1/structural_signatures.json'
    # Exact whitelist, no formula, graph, execution trace or answer is exported.
    source=read(path)
    allowed=('dependency_depth','payoff_atom_count','conditional_rule_count','interaction_types')
    meta={r['template_id']:{k:r[k] for k in allowed}|{'cross_participant_dependency_edge_count':len(r.get('cross_participant_structural_coupling_edges',[]))} for r in source}
    save('configs/formal_revision_v3/structural_metadata.json',meta)
    def rows(p):return [json.loads(s) for s in (ROOT/p).read_text(encoding='utf-8').splitlines() if s.strip()]
    full=rows('data/benchmark_v1/formal_selection.jsonl');common=rows('configs/formal_revision_v3/common_subset.jsonl')
    fields=allowed[:-1]+('cross_participant_dependency_edge_count',)
    coverage={}
    for f in fields:
        a=Counter(str(meta[r['rule_template_id']][f]) for r in full);b=Counter(str(meta[r['rule_template_id']][f]) for r in common)
        coverage[f]=dict(full=dict(a),subset=dict(b),missing_bins=sorted(set(a)-set(b)))
    a=Counter(v for r in full for v in meta[r['rule_template_id']]['interaction_types']);b=Counter(v for r in common for v in meta[r['rule_template_id']]['interaction_types'])
    coverage['interaction_types']=dict(full=dict(a),subset=dict(b),missing_bins=sorted(set(a)-set(b)))
    receipt=dict(authorization='explicit user permission for limited offline private hash checks and non-answer label export, 2026-12-14',
        frozen_paths_rechecked=len(checked),all_hashes_match=True,private_answer_contents_read=False,
        structural_source_sha256=sha(path),export_sha256=sha('configs/formal_revision_v3/structural_metadata.json'),
        template_coverage=dict(full=len({r['rule_template_id'] for r in full}),subset=len({r['rule_template_id'] for r in common})),
        coverage=coverage,all_structural_bins_present=all(not v['missing_bins'] for v in coverage.values()),
        conditional_activation_values_not_exported=True,no_observed_model_outcomes_used=True,model_calls=0)
    save('results/formal_revision_v3_preflight/structural_coverage.json',receipt)
    print(json.dumps(receipt,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
