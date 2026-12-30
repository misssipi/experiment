"""Offline scorer only. Never import this module from inference."""
import argparse
import json
from fractions import Fraction
from pathlib import Path

def score(predictions: list[dict], gold: list[dict]) -> dict:
    lookup = {}
    valid_ids = {r['sample_id'] for r in gold}
    if len(valid_ids)!=len(gold): raise ValueError('Duplicate gold ID')
    for row in predictions:
        key = row['sample_id']
        if key not in valid_ids or key in lookup: raise ValueError('Unknown or duplicate prediction ID')
        lookup[key] = row['answer']
    correct, invalid = 0, 0
    groups = {}
    for row in gold:
        expected, actual = row['answer'], lookup.get(row['sample_id'])
        ok = False
        if actual is not None:
            try:
                if not isinstance(actual, dict) or set(actual) != set(expected): raise ValueError('Fields')
                if 'rule_ids' in expected:
                    ids=actual['rule_ids']
                    if not isinstance(ids,list) or any(type(i) is not str for i in ids) or len(set(ids))!=len(ids): raise ValueError('Rule ID list')
                    ok = sorted(ids) == sorted(expected['rule_ids'])
                elif 'active' in expected:
                    if type(actual['active']) is not bool: raise ValueError('Boolean required')
                    ok=actual['active']==expected['active']
                else:
                    if any(type(x) not in (str, int) for x in actual.values()): raise ValueError('Number')
                    if any(len(str(x))>128 for x in actual.values()): raise ValueError('Numeric length')
                    ok = all(Fraction(actual[k]) == Fraction(v) for k, v in expected.items())
            except (ValueError, TypeError, ZeroDivisionError): invalid += 1
        correct += ok
        task = row['sample_id'].rsplit('-', 1)[-1]
        bucket = groups.setdefault(task, {'correct': 0, 'total': 0})
        bucket['correct'] += int(ok); bucket['total'] += 1
    return dict(total=len(gold), submitted=len(lookup), missing=len(gold)-len(lookup), invalid=invalid,
                correct=correct, exact_match=correct/len(gold) if gold else None, by_task=groups)

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('predictions', type=Path)
    ap.add_argument('--gold', type=Path, default=Path('data/private_gold/development.jsonl'))
    a = ap.parse_args()
    read = lambda p: [json.loads(line) for line in p.read_text(encoding='utf-8').splitlines() if line.strip()]
    print(json.dumps(score(read(a.predictions), read(a.gold)), indent=2))
