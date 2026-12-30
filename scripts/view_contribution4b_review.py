"""Read complete saved response text, with reversible paragraph deduplication."""
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/qwen3_4b_rule_contribution_v1/execution_t3_24/analysis'


def render(text):
    chunks = [m.group() for m in re.finditer(r'.+?(?:\n\n|\Z)', text, re.S)]
    assert ''.join(chunks) == text
    seen = {}; parts = []; restored = []; pos = 0
    for number, chunk in enumerate(chunks):
        label = f'P{number}@{pos}:{pos+len(chunk)}'
        if chunk in seen:
            parts.append('[' + label + ' EXACT REPEAT OF ' + str(seen[chunk]) + ']')
        else:
            seen[chunk] = label
            parts.append('[' + label + '] ' + chunk)
        restored.append(chunk)
        pos += len(chunk)
    assert ''.join(restored) == text
    return '\n'.join(parts)


def main():
    game = sys.argv[1]; group = int(sys.argv[2]); method = sys.argv[3]
    packets = [json.loads(s) for s in (OUT / 'full24_symmetric_evidence.jsonl').read_text('utf-8').splitlines()]
    sid = f'srdev-{game}-g{group:02}-combined'
    x = next(p for p in packets if p['sample_id'] == sid and p['method'] == method)
    print('JOB', x['job_id'], 'CORRECT', x['correct'], 'ACTUAL', x['actual_answer'], 'EXPECTED', x['expected_answer'],
          'STATE', x['public_target']['game_state'], 'CHARS', len(x['thinking']))
    if len(sys.argv) > 4 and sys.argv[4] == 'reference':
        for c in x['reference_claims']:
            print('RULE', c['rule_id'], c['source_text'], 'SUBJECT', c['subject'], 'ACTIVE', c['active'], 'VALUE', c['value'])
    text = x['thinking']
    if len(sys.argv) > 4 and ':' in sys.argv[4]:
        start, end = map(int, sys.argv[4].split(':'))
        print('EXACT CHARACTER SLICE', start, end)
        text = text[start:end]
    print('THINKING\n' + render(text) + '\nFINAL\n' + x['final'])


if __name__ == '__main__':
    main()
