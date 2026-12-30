"""Protocol v3: public-only parsing, shape monitoring and representation normalization.

No oracle, reference formula, or expected answer is available to this module.
The same inspect_response function is used online and by the offline scorer.
"""
import json
import re
from decimal import Decimal
from fractions import Fraction

VERSION = 'payoff-answer-v3'
PUBLIC_FIELDS = ('natural_language_rules', 'participants', 'game_state', 'question', 'answer_format', 'public_constraints')

def number(value):
    if type(value) not in (str, int, Decimal) or len(str(value)) > 128:
        raise ValueError('Expected bounded exact number')
    if type(value) is str and not re.fullmatch(r'[+-]?(?:[0-9]+/[+-]?[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)', value):
        raise ValueError('No units, exponent strings, or arithmetic expressions')
    if isinstance(value, Decimal) and (not value.is_finite() or abs(value.as_tuple().exponent) > 128):
        raise ValueError('Unbounded decimal')
    return Fraction(value)

def unique(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError('Duplicate JSON key')
        obj[key] = value
    return obj

def loads(text):
    if not isinstance(text, str) or len(text) > 100000:
        raise ValueError('Missing/oversize response')
    def reject(value):
        raise ValueError('Nonfinite JSON number')
    return json.loads(text, parse_float=Decimal, parse_constant=reject, object_pairs_hook=unique)

def canonical(sample, value):
    task = sample['task_type']
    if task == 'identification' or task == 'dependency':
        if not isinstance(value, list) or any(type(x) is not str for x in value) or len(value) != len(set(value)):
            raise ValueError('Expected unique ID list')
        allowed = {r['rule_id'] for r in sample['natural_language_rules']}
        if not set(value) <= allowed:
            raise ValueError('Unknown rule ID')
        return sorted(value)
    if task == 'condition':
        if type(value) is not bool:
            raise ValueError('Expected JSON boolean')
        return value
    if task == 'subject':
        if type(value) is not str or value not in sample['participants']:
            raise ValueError('Unknown participant')
        return value
    if task == 'single' or task == 'binding':
        return number(value)
    if task == 'combined':
        if not isinstance(value, dict) or set(value) != set(sample['participants']):
            raise ValueError('Missing or extra participant')
        return {who: number(value[who]) for who in sample['participants']}
    raise ValueError('Unknown task')

def inspect_response(sample, text):
    result = dict(protocol_valid=False, interpretable=False, json_valid=False, normalization=[])
    try:
        obj = loads(text)
        result['json_valid'] = True
        # Predeclared recovery ONLY: a bare typed answer, or a singleton legacy
        # value/active/rule_ids wrapper. Never recover fragments from broken JSON.
        outer = isinstance(obj, dict) and 'answer' in obj
        if outer:
            if not set(obj) <= {'answer', 'explanation'} or ('explanation' in obj and type(obj['explanation']) is not str):
                raise ValueError('Extra/mistyped outer fields')
            value = obj['answer']
        else:
            value = obj
            result['normalization'].append('bare_answer')
        try:
            answer = canonical(sample, value)
            result['protocol_valid'] = outer
        except (ValueError, TypeError, ZeroDivisionError, OverflowError):
            key = {'single': 'value', 'condition': 'active', 'identification': 'rule_ids'}.get(sample['task_type'])
            if not key or not isinstance(value, dict) or set(value) != {key}:
                raise
            answer = canonical(sample, value[key])
            result['normalization'].append('singleton_legacy_wrapper')
        result.update(interpretable=True, answer=answer)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError, RecursionError) as exc:
        result['error'] = type(exc).__name__
    return result

def messages(sample, method='direct'):
    if method not in ('direct', 'step_by_step'):
        raise ValueError('Unknown method')
    instruction = ('仅根据给定公开规则和状态作答。输出一个JSON对象，键answer的值直接使用answer_format规定的数据类型：'
                   '规则ID数组、布尔值、单个数值、参与者标识或参与者到数值的映射。不要额外包裹value/active/rule_ids。'
                   '数值可以是整数、有限小数或精确分数字符串；不舍入，不加单位。')
    instruction += ('先在explanation字符串中简要列出：(1)有关规则与收益主体；(2)条件与覆盖关系；(3)输入字段及其数值；(4)必要的计算步骤，再给answer。无需计算的题不要编造算术。' if method == 'step_by_step'
                    else '仅给answer，不附解释。')
    return [{'role': 'system', 'content': instruction}, {'role': 'user', 'content': json.dumps({k: sample[k] for k in PUBLIC_FIELDS}, ensure_ascii=False, sort_keys=True)}]

def score_one(sample, text, expected):
    result = inspect_response(sample, text)
    correct = result['interpretable'] and result['answer'] == canonical(sample, expected)
    return {k: v for k, v in result.items() if k != 'answer'} | dict(semantic_correct=bool(correct), end_to_end_correct=bool(correct and result['protocol_valid']))
