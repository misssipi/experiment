"""Prospective prompt-only clarification. The v3 parser/scorer is unchanged."""
import copy
import json
from src.answer_protocol import PUBLIC_FIELDS
VERSION='payoff-prompt-v3.1-explicit-envelope'

def schema(sample):
    numeric={'anyOf':[{'type':'number'},{'type':'string','pattern':r'^[+-]?(?:[0-9]+/[+-]?[0-9]+|[0-9]+(?:\.[0-9]*)?|\.[0-9]+)$'}]}
    task=sample['task_type']
    if task=='identification':answer=dict(type='array',uniqueItems=True,items=dict(type='string',enum=[r['rule_id'] for r in sample['natural_language_rules']]))
    elif task=='condition':answer=dict(type='boolean')
    elif task=='subject':answer=dict(type='string',enum=sample['participants'])
    elif task=='combined':answer=dict(type='object',properties={p:copy.deepcopy(numeric) for p in sample['participants']},required=sample['participants'],additionalProperties=False)
    else:answer=numeric
    return dict(type='object',properties=dict(answer=answer,explanation=dict(type='string')),required=['answer'],additionalProperties=False)

def messages(sample,method='direct'):
    if method not in ('direct','step_by_step'):raise ValueError('Unknown method')
    public={k:sample[k] for k in PUBLIC_FIELDS};public['answer_format']=schema(sample)
    instruction=('仅依据给定规则和状态作答。answer_format是整个回复对象的JSON Schema。最终回复必须是含answer键的JSON对象，'
                 'answer字段内部直接放数组、布尔、数值、主体标识或参与者映射。不要只输出answer字段的值，也不要增加value/active/rule_ids内层包装。'
                 '数值精确，不加单位、不舍入；分数可用字符串。explanation如需引用字段或参与者，使用单引号或中文引号，确保整个回复是合法JSON。')
    instruction+=('先在explanation字符串内简要列明主体/规则、条件/覆盖、输入绑定及必要计算，然后在answer给最终结果。' if method=='step_by_step' else '只给answer，不附解释。')
    return [{'role':'system','content':instruction},{'role':'user','content':json.dumps(public,ensure_ascii=False,sort_keys=True)}]
