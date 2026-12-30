"""Offline public-text retrieval. No oracle, model, filesystem or network imports."""
import hashlib
import json
import math
import random
import re
import itertools
from collections import Counter

PUBLIC_KEYS = ('natural_language_rules', 'participants', 'game_state', 'question', 'answer_format', 'public_constraints')
PATTERNS = {
    'conditional': r'仅当|若|否则|不满足|当.+?时',
    'transfer': r'转给|转出|转入|返还|赠给|收到|赠送',
    'ratio': r'乘|一半|比例|倍率|/|配捐',
    'deduction': r'扣除|另扣|成本|税额|支付|罚款',
    'threshold': r'不少于|严格大于|严格小于|小于|大于|最高|第二高|平局|同价',
    'override': r'覆盖|替代|互斥|不再累加',
    'dependency': r'中间量|快照|先只按|前述|结算顺序',
    'addition': r'另给|额外|追加|相加|另付|补助|补贴|奖励',
    'accounting': r'初始资源|净收益|不直接记|不计收益|计账|记账',
}

def public_question(sample):
    """Projection deliberately drops sample/template IDs, split and all private keys."""
    return {k: sample[k] for k in PUBLIC_KEYS}

def public_features(question):
    # Constraints contain generic language for every game. Use actual rules only.
    evidence = {}
    for rule in question['natural_language_rules']:
        for tag, pattern in PATTERNS.items():
            match = re.search(pattern, rule['text'])
            if match:
                evidence.setdefault(tag, []).append({'rule_id': rule['rule_id'], 'span': match.group(), 'start': match.start(), 'end': match.end()})
    return evidence

def retrieval_text(q):
    # State field names retained; values and randomized rule IDs masked.
    text = ' '.join(r['text'] for r in q['natural_language_rules']) + ' ' + q['question'] + ' ' + ' '.join(sorted(q['game_state']))
    text = re.sub(r'R\d+|K\d+', 'RULE', text)
    return re.sub(r'\d+(?:/\d+)?', '#', text)

def grams(text):
    text = re.sub(r'\s+', '', text)
    return Counter(text[i:i+n] for n in (2, 3) for i in range(max(0, len(text)-n+1)))

def jaccard(a, b):
    a, b = set(a), set(b)
    return len(a & b)/len(a | b) if a | b else 0.0

class Retriever:
    def __init__(self, examples):
        self.examples = examples
        counts = [grams(retrieval_text(e['question'])) for e in examples]
        df = Counter(k for row in counts for k in row)
        self.idf = {k: math.log((1+len(counts))/(1+v))+1 for k, v in df.items()}
        self.vectors = [self.vector(c) for c in counts]
        self.features = [public_features(e['question']) for e in examples]

    def vector(self, counts):
        v = {k: (1+math.log(n))*self.idf[k] for k, n in counts.items() if k in self.idf}
        norm = math.sqrt(sum(x*x for x in v.values())) or 1
        return {k: x/norm for k, x in v.items()}

    def retrieve(self, question, task_type, method, k=2, seed=20261222, token_lengths=None, pair_budget=None):
        assert method in ('F1', 'F2', 'F3')
        qv = self.vector(grams(retrieval_text(question)))
        qf = public_features(question)
        pool = [i for i, e in enumerate(self.examples) if e['task_type'] == task_type]
        scores = {}
        for i in pool:
            cosine = sum(v*self.vectors[i].get(t, 0) for t, v in qv.items())
            structure = jaccard(qf, self.features[i])
            scores[i] = (cosine, structure, .5*cosine+.5*structure)
        if token_lengths is not None:
            assert k == 2 and pair_budget is not None
            pairs = [(i, j) for i, j in itertools.combinations(pool, 2)
                     if self.examples[i]['source_state_group_id'] != self.examples[j]['source_state_group_id']
                     and abs(token_lengths[self.examples[i]['example_id']] + token_lengths[self.examples[j]['example_id']] + 1 - pair_budget) <= .05*pair_budget]
            if not pairs: raise ValueError('No pair within common token budget; abstain')
            if method == 'F1':
                key = json.dumps(question, ensure_ascii=False, sort_keys=True)
                rng = random.Random(seed+int(hashlib.sha256(key.encode()).hexdigest()[:16], 16))
                rng.shuffle(pairs); chosen_pair = pairs[0]
            else:
                index = 0 if method == 'F2' else 2
                chosen_pair = min(pairs, key=lambda pair: (-sum(scores[i][index] for i in pair), tuple(self.examples[i]['example_id'] for i in pair)))
                chosen_pair = sorted(chosen_pair, key=lambda i: (-scores[i][index], self.examples[i]['example_id']))
            return [{'example_id': self.examples[i]['example_id'], 'cosine': scores[i][0], 'jaccard': scores[i][1], 'hybrid': scores[i][2]} for i in chosen_pair]
        if method == 'F1':
            key = json.dumps(question, ensure_ascii=False, sort_keys=True)
            rng = random.Random(seed+int(hashlib.sha256(key.encode()).hexdigest()[:16], 16))
            order = list(pool); rng.shuffle(order)
        else:
            index = 0 if method == 'F2' else 2
            order = sorted(pool, key=lambda i: (-scores[i][index], self.examples[i]['example_id']))
        # Different state groups, to avoid two task variants of one state.
        chosen = []; groups = set()
        for i in order:
            e = self.examples[i]
            if e['source_state_group_id'] in groups: continue
            groups.add(e['source_state_group_id']); chosen.append({'example_id': e['example_id'], 'cosine': scores[i][0], 'jaccard': scores[i][1], 'hybrid': scores[i][2]})
            if len(chosen) == k: break
        return chosen

def present(example, reasoning=False):
    row = {'question': example['question']}
    if reasoning: row['concise_reasoning'] = example['concise_reasoning']
    row['answer'] = example['answer']
    return json.dumps(row, ensure_ascii=False, separators=(',', ':'))
