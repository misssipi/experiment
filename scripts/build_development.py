"""Generate deterministic development-only fixtures and private answers.

Reference formulas deliberately do not import runtime or construct a Gold IR.
All bonus rules are custom extensions, not claimed as canonical games.
"""
import hashlib
import json
from fractions import Fraction as F
from pathlib import Path
import random
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from state_validation import validate_state

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261212

def reference(game: str, s: dict) -> dict:
    validate_state(game,s)
    if game == 'public_goods':
        public = F(s['multiplier'] * (s['cA'] + s['cB']), 2)
        a = s['endowment'] - s['cA'] + public
        b = s['endowment'] - s['cB'] + public
        a += s['bonus'] if s['cA'] >= s['threshold'] else 0
        b += s['bonus'] if s['cB'] >= s['threshold'] else 0
        return {'component': public, 'payoff_A': a, 'payoff_B': b}
    if game == 'trust':
        received = s['multiplier'] * s['sent']
        a = s['endowment'] - s['sent'] + s['returned']
        b = received - s['returned']
        if s['returned'] >= s['threshold']:
            a += s['bonus']  # external award explicitly belongs to A
        return {'component': F(received), 'payoff_A': F(a), 'payoff_B': F(b)}
    if game == 'ultimatum':
        accepted = s['offer'] >= s['minimum']
        a = s['pot'] - s['offer'] if accepted else 0
        b = s['offer'] if accepted else 0
        if accepted and s['offer'] >= s['threshold']:
            b += s['bonus']
        return {'component': F(s['offer'] if accepted else 0), 'payoff_A': F(a), 'payoff_B': F(b)}
    raise ValueError('Unknown game')

RULES = {
 'public_goods': [
  'R1：A、B各有endowment金币，分别贡献cA、cB，从本人初始金币中扣除。',
  'R2：总贡献乘以multiplier形成公共资金，由A和B各分一半。',
  'R3：自定义外部奖励：个人贡献不少于threshold时，该人额外获得bonus金币，奖励与R1、R2叠加。'],
 'trust': [
  'R1：A初始有endowment金币，B初始为0。A送出sent后，自己扣除sent，B收到multiplier乘以sent。',
  'R2：B从收到的资金中返还returned给A。',
  'R3：自定义外部奖励：returned不少于threshold时，仅A额外获得bonus金币，奖励在返还之后叠加。'],
 'ultimatum': [
  'R1：待分配资金为pot，A提议给B的金额为offer。B当且仅当offer不少于minimum时接受。',
  'R2：接受时A得pot减offer，B得offer；拒绝时两人均得0。',
  'R3：自定义外部奖励：仅在接受且offer不少于threshold时，B额外获得bonus金币，与R2叠加。']}

def states(game: str, rng: random.Random):
    for i in range(20):
        threshold = rng.randint(2, 8)
        # Force equality and adjacent cases, not only random states.
        x = max(0, threshold + [-1, 0, 1, 2][i % 4])
        if game == 'public_goods':
            yield dict(endowment=20, cA=x, cB=rng.randint(0, 20), multiplier=rng.choice([2, 3]), threshold=threshold, bonus=rng.randint(1, 5))
        elif game == 'trust':
            sent = rng.randint(5, 15)
            yield dict(endowment=20, sent=sent, multiplier=3, returned=x, threshold=threshold, bonus=rng.randint(1, 5))
        else:
            yield dict(pot=20, offer=x, minimum=threshold if i % 2 else threshold+1, threshold=threshold, bonus=rng.randint(1, 5))

def build():
    rng = random.Random(SEED)
    public, private = [], []
    for game in RULES:
        for i, state in enumerate(states(game, rng)):
            answer = reference(game, state)
            for task in ['identification', 'single', 'combined']:
                sid = f'dev-v0.1-{game}-{i:02d}-{task}'
                question = {'identification': '列出自定义外部奖励的规则编号，返回rule_ids列表。',
                            'single': '计算R2中的单项收益：公共物品每人公共分红；信任博弈中B返还前收到的资金（R1）；最后通牒中B从资金pot中分得的金额。返回component。',
                            'combined': '计算全部规则执行后A、B的最终收益，返回payoff_A和payoff_B。'}[task]
                if task == 'single' and game == 'trust': question = '计算R1中B返还前收到的资金，返回component。'
                public.append(dict(sample_id=sid, game_type=game, rule_template_id=game+'-bonus-v1', natural_language_rules=RULES[game], game_state=state, question=question, task_type=task, generation_seed=SEED, split='development', custom_extensions=True))
                target = {'rule_ids': ['R3']} if task == 'identification' else {k: str(v) for k, v in answer.items() if (k == 'component') == (task == 'single')}
                private.append(dict(sample_id=sid, answer=target))
    paths = [(ROOT/'data/development/samples.jsonl', public), (ROOT/'data/private_gold/development.jsonl', private)]
    manifest = {'version': '0.1.0-dev', 'seed': SEED, 'records': len(public), 'states': 60, 'formal_test_set': False}
    for path, records in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(''.join(json.dumps(r, ensure_ascii=False, sort_keys=True)+'\n' for r in records), encoding='utf-8')
        manifest[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    (ROOT/'data/development/manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
    print(json.dumps(manifest, indent=2))

if __name__ == '__main__': build()
