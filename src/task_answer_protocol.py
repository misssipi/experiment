"""Protocol v4.0: terminal typed JSON plus conservative whole-response recovery.

Frozen before cross-model development calls. Never re-scores prior experiments.
Semantic equality and exact types reuse the unchanged v3 canonical function.
"""
import json
from src.answer_protocol import PUBLIC_FIELDS, canonical, loads
from src.envelope_prompt import schema

VERSION = 'payoff-answer-v4.0-terminal'
BEGIN = '<<<ANSWER>>>'
END = '<<<END>>>'

def inspect_response(sample, text):
    result = dict(protocol_valid=False, interpretable=False, json_valid=False,
                  normalization=[], protocol_version=VERSION)
    try:
        if not isinstance(text, str) or len(text) > 100000:
            raise ValueError('Missing/oversize response')
        begins,ends=text.count(BEGIN),text.count(END)
        strict=begins==1 and ends==1
        if begins or ends:
            if not strict:raise ValueError('Missing/duplicate marker; no fragment recovery')
            prefix, block = text.split(BEGIN)
            payload, suffix = block.split(END)
            if suffix.strip() or not payload.strip():raise ValueError('Empty answer or trailing response')
            value = loads(payload.strip())
        else:
            payload=text.strip()
            if payload.startswith('```json\n') and payload.endswith('\n```') and payload.count('```')==2:
                payload=payload[len('```json\n'):-len('\n```')]
                result['normalization'].append('whole_json_fence')
            value=loads(payload)
            result['normalization'].append('whole_json_without_markers')
            if isinstance(value,dict) and 'answer' in value:
                if not set(value)<= {'answer','explanation'} or ('explanation' in value and type(value['explanation']) is not str):raise ValueError('Ambiguous/mistyped legacy envelope')
                value=value['answer'];result['normalization'].append('legacy_answer_envelope')
        result['json_valid'] = True
        result['answer'] = canonical(sample, value)
        result.update(protocol_valid=bool(strict), interpretable=True)
    except (ValueError, TypeError, ZeroDivisionError, OverflowError, RecursionError) as exc:
        result['error'] = type(exc).__name__
    return result

def score_one(sample, text, expected):
    r = inspect_response(sample, text)
    correct = r['interpretable'] and r['answer'] == canonical(sample, expected)
    return {k:v for k,v in r.items() if k != 'answer'} | dict(
        semantic_correct=bool(correct), end_to_end_correct=bool(correct and r['protocol_valid']))

def messages(sample, method='direct'):
    if method not in ('direct','step_by_step'):
        raise ValueError('Unknown method')
    public = {k:sample[k] for k in PUBLIC_FIELDS}
    public['answer_format'] = schema(sample)['properties']['answer']
    instruction = (
        '仅依据公开规则和状态作答。回复末尾必须且只能出现一次以下答案块：\n'
        + BEGIN + '\n符合answer_format的单个JSON值\n' + END + '\n'
        '块内直接放规则ID数组、布尔、数值、主体字符串或全部参与者映射，'
        '不增加answer/value/active/rule_ids包装。数值精确、不舍入、不加单位，分数用字符串。'
        '块后不得有其他内容。不要输出模板中的占位文字。')
    instruction += (
        '答案块之前用简短普通文本列明收益主体与规则、条件与覆盖、输入绑定及必要计算；解释无需放入JSON字符串。'
        if method == 'step_by_step' else '只输出答案块，不附解释。')
    return [{'role':'system','content':instruction},
            {'role':'user','content':json.dumps(public,ensure_ascii=False,sort_keys=True)}]
