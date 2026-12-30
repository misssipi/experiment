"""Meaningful offline boundary, math, payload and isolation checks."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest
from fractions import Fraction as F

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.prepare_staged_oracle import OUT, base_formula, eligibility, digest, jl, read


class StagedOracleTests(unittest.TestCase):
    def test_base_math_existing_domains(self):
        from scripts.build_formal_candidate import template, state_rows
        from scripts.phase1_v04_templates import reference, ledger
        checked = 0
        for game in ('public_goods', 'trust', 'ultimatum', 'prisoners_dilemma', 'dictator', 'auction'):
            for variant in range(3):
                for state in state_rows(game, variant):
                    sample = dict(game_type=game, game_state=state, rule_template_id=f'{game}-v{variant}', participants=template(game, variant)['participants'])
                    self.assertEqual(base_formula(sample), reference(game, variant, state)['payoffs'])
                    self.assertEqual(base_formula(sample), ledger(game, variant, state)[0])
                    checked += 1
        self.assertEqual(checked, 108)

    def test_noop_and_all_constant_floor_excluded(self):
        rows = {s['sample_id']: s for s in jl(ROOT/'results/structure_retrieval_v1/development_public.jsonl')}
        for sid in ('srdev-trust-g07-combined', 'srdev-public_goods-g02-combined', 'srdev-ultimatum-g03-combined', 'srdev-ultimatum-g06-combined'):
            self.assertFalse(eligibility(rows[sid])[0], sid)
        self.assertTrue(eligibility(rows['srdev-auction-g03-combined'])[0])

    def test_oracle_contains_only_correct_named_cut(self):
        states = {s['sample_id']: s for s in jl(OUT/'oracle_states12.jsonl')}
        for s in jl(OUT/'public_targets12.jsonl'):
            values = states[s['sample_id']]['values']
            self.assertEqual(set(values), {'base_'+p for p in s['participants']})
            self.assertEqual({k.removeprefix('base_'): F(v) for k, v in values.items()}, base_formula(s))
            self.assertTrue(eligibility(s)[0])

    def test_only_oracle_suffix_differs_and_no_extra_methods(self):
        from src.envelope_prompt import messages, schema
        from scripts.prepare_staged_oracle import ORACLE_HEADER
        rows = {s['sample_id']: s for s in jl(OUT/'public_targets12.jsonl')}
        states = {s['sample_id']: s['values'] for s in jl(OUT/'oracle_states12.jsonl')}
        jobs = jl(OUT/'jobs_frozen_disabled24.jsonl')
        self.assertEqual(len(jobs), 24)
        for sid, s in rows.items():
            pair = {j['method']: j for j in jobs if j['sample_id'] == sid}
            self.assertEqual(set(pair), {'B0', 'O1'})
            b, o = (pair[m]['payload'] for m in ('B0', 'O1'))
            self.assertEqual(b['messages'], messages(s, 'direct'))
            self.assertEqual(o['messages'][-1]['content'], b['messages'][-1]['content']+'\n\n'+ORACLE_HEADER+'\n'+json.dumps(states[sid], ensure_ascii=False, sort_keys=True))
            b2, o2 = copy.deepcopy(b), copy.deepcopy(o)
            b2.pop('messages'); o2.pop('messages')
            self.assertEqual(b2, o2)
            self.assertEqual(b['format'], schema(s))
            for j in pair.values():
                self.assertFalse(j['enabled'])
                self.assertEqual(j['payload_sha256'], digest(j['payload']))

    def test_order_budget_and_authorization(self):
        cfg = read(OUT/'experiment_config_disabled.json')
        for key in ('enabled', 'readiness', 'execution_authorized'):
            self.assertFalse(cfg[key])
        balance = read(OUT/'execution_order_balance.json')
        self.assertEqual(balance['first_counts'], {'B0': 6, 'O1': 6})
        jobs = jl(OUT/'jobs_frozen_disabled24.jsonl')
        for i in range(0, 24, 2):
            self.assertEqual(jobs[i]['sample_id'], jobs[i+1]['sample_id'])
        for r in jl(OUT/'input_token_measurements24.jsonl'):
            self.assertLessEqual(r['input_tokens']+8192+256, 16384)

    def probe(self, code):
        result = subprocess.run([sys.executable, '-X', 'utf8', '-c', code], cwd=ROOT, capture_output=True, text=True, encoding='utf8')
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)

    def test_preparation_guard_denies_references_and_network(self):
        self.probe("from scripts.prepare_staged_oracle import guard; guard(); import socket\nfor action in [lambda:open('results/structure_retrieval_v1/offline_reference/gold.jsonl'), lambda:socket.socket()]:\n try: action()\n except PermissionError: pass\n else: raise AssertionError('isolation failed')")

    def test_runtime_guard_denies_gold_oracle_proof_and_old_results(self):
        self.probe("from pathlib import Path\nfrom src.staged_oracle_runtime import install_input_guard\nr=Path('.').resolve(); b=r/'results/staged_reasoning_oracle_v1'; install_input_guard(r,b)\nfor p in [r/'results/structure_retrieval_v1/offline_reference/gold.jsonl', b/'oracle_verification12.jsonl', r/'results/atomic_rule_knowledge_v11/jobs_frozen_disabled72.jsonl']:\n try:p.read_bytes()\n except PermissionError:pass\n else:raise AssertionError('runtime isolation failed')\n(b/'jobs_frozen_disabled24.jsonl').read_bytes()")

    def test_runtime_loader_cannot_authorize_candidate(self):
        self.probe("from pathlib import Path\nfrom src.staged_oracle_runtime import load_authorized_jobs\nr=Path('.').resolve()\ntry:load_authorized_jobs(r,r/'results/staged_reasoning_oracle_v1')\nexcept PermissionError:pass\nelse:raise AssertionError('disabled candidate loaded')")


if __name__ == '__main__':
    unittest.main()
