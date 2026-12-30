"""Separate post-selection reference audit, never imported by preparation/runtime.

Checks that the already-frozen Oracle vector is not a final answer. Does not
modify selection, cuts or prompts. Full answers remain in offline_reference.
"""
import json
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_staged_oracle import OUT, dump, lines, read, jl, sha


def main():
    assert sha(OUT/'public_targets12.jsonl') == read(OUT/'selection_freeze.json')['selected_sha256']
    assert sha(OUT/'oracle_states12.jsonl') == read(OUT/'oracle_freeze.json')['states_sha256']
    # This process is deliberately invoked only AFTER selection/cuts/payloads
    # exist. Its verdict cannot select or replace any item.
    frozen_before = {n: sha(OUT/n) for n in ('public_targets12.jsonl', 'oracle_states12.jsonl', 'jobs_frozen_disabled24.jsonl')}
    from scripts.audit_fewshot_feasibility import computations
    source = ROOT/'results/structure_retrieval_v1/offline_reference/gold.jsonl'
    gold = {r['sample_id']: r for r in jl(source)}
    cuts = {r['sample_id']: r['values'] for r in jl(OUT/'oracle_states12.jsonl')}
    evidence, selected_gold = [], []
    for s in jl(OUT/'public_targets12.jsonl'):
        _, claims, answer, _ = computations(s)
        expected = gold[s['sample_id']]['answer']
        assert {p: F(v) for p, v in answer.items()} == {p: F(v) for p, v in expected.items()}
        base = {p: F(cuts[s['sample_id']]['base_'+p]) for p in s['participants']}
        is_final = base == {p: F(v) for p, v in answer.items()}
        assert not is_final, 'Snapshot is complete final answer: stop; no reselection'
        for p, v in base.items():
            assert v == F(next(c['value'] for c in claims if c['role'] == 'base_'+p))
        evidence.append(dict(sample_id=s['sample_id'], reference_recalculation_matches=True,
            snapshot_matches_original_snapshot_claims=True, complete_snapshot_vector_equals_final=False,
            unchanged_participant_count=sum(base[p] == F(answer[p]) for p in base),
            limitation='An unchanged participant may have its own final payoff already present as base; whole task still requires later rules. No claim that individual numbers never equal final components.'))
        selected_gold.append(dict(sample_id=s['sample_id'], answer=expected))
    lines('offline_reference/gold12.jsonl', selected_gold)
    lines('answer_boundary_audit12.jsonl', evidence)
    assert all(sha(OUT/n) == h for n, h in frozen_before.items())
    dump('reference_access_receipt.json', dict(process='Separate post-freeze reference audit, not selection/Oracle/payload preparation or worker',
        source_path=str(source.relative_to(ROOT)), source_sha256=sha(source), selected_count=12,
        reference_rows_parsed=96, only_selected12_evaluated=True,
        inputs_frozen_before_gold_parse=frozen_before, no_reselection=True, no_payload_changes=True,
        complete_final_answer_exposures=0, model_calls=0, network=0, service_starts=0))
    print('Post-freeze reference audit: 12/12 stage snapshots match; 0 full-answer exposures')


if __name__ == '__main__':
    main()
