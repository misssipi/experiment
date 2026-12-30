"""Method-neutral prompt construction and strict output parsing; no private imports."""
import json
import re
from fractions import Fraction

PROMPT_VERSION='phase1-answer-v1'
PUBLIC_FIELDS=('natural_language_rules','participants','game_state','question','answer_format','public_constraints')

def answer_shape_valid(sample,answer):
    """Public-only monitor for the full answer shape; never reads expected values."""
    if not isinstance(answer,dict) or set(answer)!=set(sample['answer_format']):return False
    if sample['task_type']=='identification':
        ids=answer.get('rule_ids')
        return isinstance(ids,list) and all(type(x)is str for x in ids) and len(ids)==len(set(ids))
    if sample['task_type']=='condition':return type(answer.get('active'))is bool
    for value in answer.values():
        if type(value) not in (str,int) or len(str(value))>128:return False
        if type(value)is str and not re.fullmatch(r'[+-]?(?:[0-9]+/[+-]?[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',value):return False
        try:Fraction(value)
        except (ValueError,ZeroDivisionError):return False
    return True

def messages(sample, method='direct'):
    if method not in ('direct','step_by_step'): raise ValueError('Unknown prompt method')
    instruction='仅根据公开规则与状态作答。输出单个JSON对象，键为answer，其值符合answer_format。数值用精确整数或分数字符串，布尔值用JSON true/false。'
    if method=='step_by_step':
        instruction+='先在explanation字符串中逐步说明使用的规则、条件与计算，再提供answer。'
    else:
        instruction+='只给出answer，不附解释。'
    # Whitelist prevents accidental transfer of offline metadata/gold in callers.
    public={k:sample[k] for k in PUBLIC_FIELDS}
    return [{'role':'system','content':instruction},{'role':'user','content':json.dumps(public,ensure_ascii=False,sort_keys=True)}]

def parse_response(content):
    if not isinstance(content,str): return {'json_valid':False,'protocol_valid':False,'error':'non_text'}
    try:
        def unique(pairs):
            obj={}
            for key,value in pairs:
                if key in obj: raise ValueError('duplicate_json_key')
                obj[key]=value
            return obj
        obj=json.loads(content,object_pairs_hook=unique,parse_constant=lambda _: (_ for _ in ()).throw(ValueError('nonfinite')))
    except (ValueError,TypeError): return {'json_valid':False,'protocol_valid':False,'error':'invalid_json'}
    valid=isinstance(obj,dict) and 'answer' in obj and set(obj)<= {'answer','explanation'} and ('explanation' not in obj or isinstance(obj['explanation'],str))
    return {'json_valid':True,'protocol_valid':valid,'answer':obj.get('answer') if valid else None,'error':None if valid else 'protocol_fields'}
