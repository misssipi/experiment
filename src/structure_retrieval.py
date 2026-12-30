"""Public-only, deterministic retrieval. No executor, file or network access.

Input is a strict public projection; rule IDs are only used for evidence and
explicit single-rule scope. Feature presence never means a condition is true.
"""
import re
import hashlib
import random
from src.fewshot_retrieval import PUBLIC_KEYS, Retriever, grams, retrieval_text, jaccard

VERSION = 'public-structure-v1'
PATTERNS = {
    'conditional': r'仅当|只有|如果|若|当[^。；]*时|否则|不满足',
    'action_combination': r'aA\s*=|aB\s*=|双方.*[CD]|都合作|均合作',
    'ownership': r'从.+?扣除|给.+?奖励|获得|收到|初始资源项|净收益|支付',
    'initial_resource': r'初始资源项|初始禀赋|初始资金|起始资源',
    'deduction': r'从[^。；]*扣除|另扣|支付给|扣减',
    'additive': r'另加|追加|额外|再加|另给|另付|收益项相加|收益项之和|收益加总',
    'exclusive': r'否则|其余情况|二者互斥|互斥分支',
    # Explicit positive phrases; generic public constraints are excluded.
    'override': r'被整体[^。；]*覆盖|由[^。；]*替代|本条覆盖|改为|取代原|替代原',
    'ranking': r'最高|第二高|最大|最小|较小者|较大者',
    'tie_handling': r'同价|平局|并列',
    'dependency': r'中间量|快照|前述|只算金额|只计算|公共池|接收者集合',
    'stage_order': r'结算顺序|先[^。；]*再|固定快照',
    'transfer': r'转给|转入|转出|返还给|返还的|返还金额|赠送|赠给',
    'ratio': r'一半|乘|比例|倍率|/|配捐',
    'threshold': r'不少于|至少|严格大于|严格小于|大于|小于|>=|<=|超过',
}

def extract(question, task):
    if set(question) != set(PUBLIC_KEYS):
        raise ValueError('Only the six public question fields are accepted')
    if task not in ('identification', 'single', 'combined'):
        raise ValueError('Unsupported public task')
    evidence = {}
    rule_tags = {}
    for rule in question['natural_language_rules']:
        text = rule['text']; tags = []
        for tag, pattern in PATTERNS.items():
            m = re.search(pattern, text)
            if m:
                tags.append(tag)
                evidence.setdefault(tag, []).append(dict(rule_id=rule['rule_id'], span=m.group(), start=m.start(), end=m.end()))
        rule_tags[rule['rule_id']] = tags
    present = sorted(evidence)
    if task == 'combined':
        required = present + (['multi_subject_total'] if len(question['participants']) > 1 else [])
        scope = 'all rules potentially needed; no activation evaluated'
    elif task == 'single':
        m = re.search(r'编号规则(R\d+)', question['question'])
        required = list(rule_tags.get(m.group(1), [])) if m else []
        scope = 'explicit requested rule only; transitive dependencies Unknown'
    else:
        required = [x for x in present if x in ('conditional', 'action_combination', 'ownership', 'exclusive', 'override', 'tie_handling', 'ranking', 'threshold')]
        scope = 'selection relevance; no arithmetic execution'
    skills = ['semantic_understanding', 'subject_rule_alignment']
    if any(x in required for x in ('conditional', 'exclusive', 'threshold', 'tie_handling')): skills.append('condition_judgment')
    if task != 'identification':
        skills += ['input_binding', 'numerical_execution']
        if 'dependency' in required: skills.append('intermediate_state')
        if task == 'combined': skills.append('multi_rule_composition')
    features = sorted({'present:'+x for x in present} | {'required:'+x for x in required})
    return dict(version=VERSION, present=present, required=sorted(set(required)),
                skills=sorted(skills), evidence=evidence, scope=scope,
                unknown=['actual_active_branch', 'actual_override_activation', 'transitive_single_rule_scope', 'unrecognized_paraphrases'], features=features,
                status='LLM_ASSISTED_RULE_DESIGN_NOT_INDEPENDENT_HUMAN_VALIDATION')

class StructureRetriever:
    """F2 retains the frozen character TF-IDF formula; only F3 adds structure."""
    def __init__(self, candidates):
        # Never retain answers, explanations, generator or group/template metadata.
        if any(set(e) != {'example_id', 'task_type', 'question'} for e in candidates):
            raise ValueError('Candidate metadata must be projected before retrieval')
        self.examples = sorted(candidates, key=lambda e: e['example_id'])
        self.text = Retriever(self.examples)
        self.features = [extract(e['question'], e['task_type']) for e in self.examples]

    def retrieve(self, q, task, method, seed=20261222):
        if method not in ('F1', 'F2', 'F3'): raise ValueError(method)
        qf = extract(q, task)
        qv = self.text.vector(grams(retrieval_text(q)))
        pool = []
        for i, e in enumerate(self.examples):
            if e['task_type'] != task: continue
            cosine = sum(v*self.text.vectors[i].get(t, 0) for t, v in qv.items())
            structure = jaccard(qf['features'], self.features[i]['features'])
            fallback = not qf['present'] or not self.features[i]['present']
            hybrid = cosine if fallback else .5*cosine + .5*structure
            pool.append(dict(example_id=e['example_id'], text_similarity=cosine, structure_similarity=structure,
                             score=cosine if method in ('F1','F2') else hybrid,
                             fallback=fallback, selection_reason='seeded random' if method=='F1' else ('TF-IDF fallback' if method=='F3' and fallback else method+' fixed score; ID breaks ties')))
        if len(pool) < 2: raise ValueError('Fewer than two candidates; abstain')
        # Byte budget enforced against rendered examples outside this public selector.
        # No answer or reasoning length can enter the scoring API.
        if method == 'F1':
            import json
            key = json.dumps(q, ensure_ascii=False, sort_keys=True)
            random.Random(seed + int(hashlib.sha256(key.encode()).hexdigest()[:16],16)).shuffle(pool)
        else: pool.sort(key=lambda x: (-x['score'], x['example_id']))
        return pool[:2]
