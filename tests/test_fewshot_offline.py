"""Meaningful negative checks for reference integrity and retrieval leakage."""
import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.audit_fewshot_feasibility import verify, public_question
from src.fewshot_retrieval import Retriever

def jl(path): return [json.loads(l) for l in path.read_text(encoding='utf8').splitlines()]

class FewshotOfflineTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.bank = jl(ROOT/'results/fewshot_feasibility_v1/fewshot_example_bank.jsonl')
        cls.dev = jl(ROOT/'results/fewshot_feasibility_v1/new_development_public.jsonl')
        cls.source = {r['sample_id']: r for r in jl(ROOT/'data/benchmark_v1/development.jsonl')}
        cls.retriever = Retriever(cls.bank)

    def test_every_reference_recomputed(self):
        for e in self.bank:
            with self.subTest(example=e['example_id']):
                self.assertTrue(verify(e, self.source[e['provenance']['sample_id']]))

    def test_corrupt_intermediates_and_natural_language_rejected(self):
        for field, value in [('value', '99999'), ('active', False), ('subject', 'INVALID'), ('source_text', '虚构规则')]:
            e = copy.deepcopy(self.bank[0]); c = e['verification']['claims'][0]
            c[field] = not c[field] if field == 'active' else value
            with self.subTest(field=field), self.assertRaises(AssertionError):
                verify(e, self.source[e['provenance']['sample_id']])
        e = copy.deepcopy(self.bank[0]); e['concise_reasoning'] += '再加99999。'
        with self.assertRaises(AssertionError): verify(e, self.source[e['provenance']['sample_id']])

    def test_private_metadata_never_enters_query(self):
        target = self.dev[0]; poisoned = dict(target, answer='999', gold_graph={'x': 'y'}, actual_error_label='A4', rule_template_id='private', split='private')
        self.assertEqual(public_question(target), public_question(poisoned))
        for method in ('F1', 'F2', 'F3'):
            self.assertEqual(self.retriever.retrieve(public_question(target), target['task_type'], method), self.retriever.retrieve(public_question(poisoned), target['task_type'], method))

    def test_common_pool_two_distinct_state_groups(self):
        mapping = {e['example_id']: e for e in self.bank}
        for q in self.dev:
            for method in ('F1', 'F2', 'F3'):
                found = self.retriever.retrieve(public_question(q), q['task_type'], method)
                self.assertEqual(len(found), 2)
                self.assertTrue(all(mapping[r['example_id']]['task_type'] == q['task_type'] for r in found))
                self.assertEqual(len({mapping[r['example_id']]['source_state_group_id'] for r in found}), 2)

    def test_pilot_form_pairs_share_order(self):
        plan = json.loads((ROOT/'results/fewshot_feasibility_v1/pilot_plan.json').read_text(encoding='utf8'))
        self.assertFalse(plan['enabled'])
        for row in plan['items']: self.assertEqual(row['P1'], row['P2'])

    def test_budgeted_selection_and_no_feasible_pair(self):
        measurements = json.loads((ROOT/'results/fewshot_feasibility_v1/token_budget_measurements.json').read_text(encoding='utf8'))
        lengths = {e['example_id']: e['reasoning_tokens'] for e in measurements['examples']}
        budgets = measurements['budget_matched']['pair_budgets_by_task']
        saved = jl(ROOT/'results/fewshot_feasibility_v1/retrieval_budget_matched.jsonl')
        for s, row in zip(self.dev, saved):
            for method in ('F1', 'F2', 'F3'):
                found = self.retriever.retrieve(public_question(s), s['task_type'], method, token_lengths=lengths, pair_budget=budgets[s['task_type']])
                self.assertEqual(found, row['selections'][method])
                self.assertLessEqual(abs(row['actual_reasoning_block_tokens'][method]-budgets[s['task_type']]), .05*budgets[s['task_type']]+3)
        with self.assertRaises(ValueError):
            self.retriever.retrieve(public_question(self.dev[0]), self.dev[0]['task_type'], 'F3', token_lengths=lengths, pair_budget=1)

if __name__ == '__main__': unittest.main()
