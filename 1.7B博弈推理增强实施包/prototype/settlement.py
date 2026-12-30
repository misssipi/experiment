"""Research prototype. Standard library only. No file/model/network access.
Only handles an explicit subset of Chinese staged payoff clauses.
The caller must gate inputs to the audited public T3 contract and preserve
the project's normal final-answer validator. No answer or tool retries.
"""
import json
import re
from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from fractions import Fraction as F


class Unsupported(ValueError):
    """Decide to route to Direct BEFORE generation only."""


class InvalidPrediction(ValueError):
    """After generation: score as failure. Do NOT substitute Direct."""


@dataclass(frozen=True)
class Plan:
    actors: tuple
    mode: str
    params: tuple
    evidence: tuple  # (source rule_id, operation, participant); for audit only


PARAMS = {
    'tax_then_grant': ('tax_num', 'tax_den', 'settle_grant'),
    'grant_then_tax': ('tax_num', 'tax_den', 'settle_grant'),
    'redistribute': ('tax_num', 'tax_den', 'settle_threshold'),
    'floor': ('settle_minimum',),
    'peer': ('match_num', 'match_den'),
}
BASE_REQUEST = ('仅按下列基础阶段条款计算每位参与者的结算前净收益。'
                '计入题面列明的初始资源和所有生效的基础收益与成本，'
                '中间量只用于引用。按原 answer_format 返回各主体精确值，分数不舍入。')
T3 = '计算所有评测参与者的最终净收益。计入列明资源、成本及结算扩展；不推测经典博弈默认规则。'
PUBLIC = {'仅列明的编号规则计账', '初始资源与参数是非负整数；税率在0和1之间，比例分母严格大于0',
          '净收益允许为负，精确分数不舍入', '快照依基础条款计算，顺序由规则语义决定，与文本排列无关',
          '拍卖卖方在评测主体之外'}
BACKGROUND = '仅列明的编号规则计账；B的零初始资源为背景，不构成独立编号项' 


def _lang(actors):
    # Grammar at the level of individual operations, not games or template IDs.
    forms = {}
    for p in actors:
        def add(code, text):
            forms[text] = (code, p)
        add('snap', f'先只按标有“基础阶段”的条款计算{p}的结算前净收益base_{p}：将该主体基础阶段生效收益项相加；此时不应用任何结算扩展或整体保底覆盖限制。base是固定快照，后续结算不反馈改变它；本条只定义中间量。')
        add('tax_then_grant', f'{p}结算顺序：先按正的base快照征税，再另加免税补助。税额为max(base_{p},0)*tax_num/tax_den，从{p}扣除，支付给外部机构。')
        add('grant_then_tax', f'{p}结算顺序：先加补助，再按base与补助之和的正值征税。税额为max(base_{p}+settle_grant,0)*tax_num/tax_den，从{p}扣除，支付给外部机构。')
        add('grant', f'外部机构无条件给{p}补助settle_grant；适用前述明确的计税顺序。')
        add('debit', f'仅当recipient_count大于0，从{p}扣除max(base_{p},0)*tax_num/tax_den并转入分配池。')
        add('credit', f'仅当recipient_count大于0且base_{p}严格小于settle_threshold，{p}收到levy_pool/recipient_count；其余人不分配。')
        add('floor', f'仅当base_{p}严格小于settle_minimum，{p}的全部基础净收益由settle_minimum整体替代；原基础收益项不再累加，差额由外部机构补足。')
        add('peer', f'外部机构给{p}追加匹配奖励：其他评测参与者各自正的base快照之和，乘match_num/match_den，再除以其他人数{len(actors)-1}。不扣其他人的钱，不使用结算后的收益。')
    forms['接收者集合为结算前净收益严格小于settle_threshold的评测参与者；人数为recipient_count。以快照判定，本条不计收益。'] = ('recipients', None)
    forms['只计算中间量levy_pool：若recipient_count大于0，levy_pool等于每名参与者max(base,0)*tax_num/tax_den的税额之和；否则池为0。实际扣税仅由各主体的扣税编号条款记账，本条本身不扣款、不直接记收益。'] = ('pool', None)
    return forms


def _mode(actors, seen):
    extras = {'tax_then_grant':['tax_then_grant','grant'],
              'grant_then_tax':['grant_then_tax','grant'],
              'redistribute':['debit','credit'], 'floor':['floor'], 'peer':['peer']}
    for op, codes in extras.items():
        want = Counter((code,p) for p in actors for code in ['snap'] + codes)
        if op == 'redistribute':
            want.update([('recipients',None),('pool',None)])
        if seen == want:
            return op
    raise Unsupported("missing, duplicate, unsupported or conflicting settlement clauses")


def prepare(public):
    """Return (base user object, immutable plan). Only pass actual public fields.
    The input must be a canonical T3 instance, not an entire dataset record.
    Base clauses are passed to the model, not solved by this code.
    """
    required = {'participants','natural_language_rules','game_state','question',
                'answer_format','public_constraints'}
    if not isinstance(public,dict) or set(public) != required or public['question'] != T3:
        raise Unsupported("only the audited public T3 input shape")
    constraints = public['public_constraints']
    if not isinstance(constraints,str):
        raise Unsupported("missing public constraints")
    statements = {s.strip() for s in constraints.split('。') if s.strip()}
    if statements not in (PUBLIC, PUBLIC | {BACKGROUND}):
        raise Unsupported("unrecognised public constraints")
    raw = public['participants']
    if not isinstance(raw,list) or len(raw) < 2 or not all(isinstance(p,str) and re.fullmatch('[A-Z]',p) for p in raw) or len(set(raw)) != len(raw):
        raise Unsupported("participants")
    people = tuple(raw)
    if BACKGROUND in statements and 'B' not in people:
        raise Unsupported("background actor")
    state = public['game_state']
    if not isinstance(state,dict) or not all(isinstance(k,str) for k in state):
        raise Unsupported("state")
    if any(k.startswith('base_') or k in ('levy_pool','recipient_count') for k in state):
        raise Unsupported("precomputed values")
    rules = public['natural_language_rules']
    if not isinstance(rules,list) or not rules:
        raise Unsupported('rules')
    lex = _lang(people)
    seen, ids, base, evidence = Counter(), set(), [], []
    tails = []
    for rule in rules:
        if not isinstance(rule,dict) or set(rule) != {'text','rule_id'}:
            raise Unsupported('rule shape')
        rid, text = rule['rule_id'], rule['text']
        if not isinstance(rid,str) or not rid or rid in ids or not isinstance(text,str):
            raise Unsupported("rule identity")
        ids.add(rid)
        text = text.strip()
        if text.startswith('基础阶段：'):
            body = text[len('基础阶段：'):].strip()
            m = re.fullmatch(r'(.+。)\s*但当base_([A-Z])小于settle_minimum时，本条最终被整体保底结算覆盖，不再单独计账。',body)
            if m:
                body,p = m.groups()
                # Restrict the annotated floor suffix to unambiguous ownership.
                owners = set(re.findall(r'(?:^|，|从|给)([A-Z])(?:的|获得|收益|向|合作|无条件|收到|支付)',body))
                if p not in people or owners != {p}:
                    raise Unsupported("ambiguous floor subject")
                tails.append(p)
                evidence.append((rid,'floor_suffix',p))
            if not body or re.search(r'base_|settle_|tax_|match_|recipient_count|levy_pool|结算扩展|结算覆盖|整体保底',body):
                raise Unsupported('unresolved dependency inside base text')
            base.append({'rule_id':rid, 'text':'基础阶段：'+body})
            evidence.append((rid,'base',None))
        else:
            if text not in lex:
                raise Unsupported('unrecognized settlement or missing phase marking')
            code,p = lex[text]
            seen[code,p] += 1
            evidence.append((rid,code,p))
    if not base:
        raise Unsupported("no base rules")
    if len({row['text'] for row in base}) != len(base):
        raise Unsupported('duplicate base clause')
    op = _mode(people,seen)
    if tails and op!='floor':
        raise Unsupported("unmatched override")
    needed = PARAMS[op]
    for k in needed:
        if type(state.get(k)) is not int or state[k]<0 or (k.endswith('_den') and state[k]==0):
            raise Unsupported('invalid or missing parameter '+k)
    if 'tax_num' in needed and state['tax_num']>state['tax_den']:
        raise Unsupported('tax rate')
    # Conservative check. Require every retained public state key to occur
    # as an identifier in the base clauses; do not pass settlement-only data.
    base_state = {k:v for k,v in state.items() if k not in needed}
    words = set(re.findall(r'[a-zA-Z_][a-zA-Z_0-9]*',' '.join(x['text'] for x in base)))

    # The public grammar also names action literals and a few intermediate
    # quantities. Require every other visible identifier to have a binding.
    extra_words = words - set(base_state) - set(people) - {'C','D','true','false','pool','winner','price'}
    if (extra_words or not base_state or not set(base_state).issubset(words)
            or any(k.startswith(('settle_', 'tax_', 'match_')) for k in base_state)):
        raise Unsupported('unresolved field in base projection')
    payload = {'participants':list(people),'natural_language_rules':base,'game_state':base_state,
               'answer_format':public['answer_format'],'question':BASE_REQUEST,
               'public_constraints':constraints.replace('快照依基础条款计算，','')}
    return payload,Plan(people,op,tuple((k,state[k]) for k in needed),tuple(evidence))


def _fraction(x):
    if type(x) is int or isinstance(x,F):
        return F(x)
    if isinstance(x,Decimal) and x.is_finite() and abs(x.as_tuple().exponent)<4096:
        return F(x)
    if not isinstance(x,str) or len(x)>2048:
        raise InvalidPrediction("exact number required")
    m = re.fullmatch(r'([+-]?[0-9]+)/([+-]?[0-9]+)',x)
    if m and int(m.group(2)):
        return F(int(m.group(1)),int(m.group(2)))
    if re.fullmatch(r'[+-]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)',x):
        return F(Decimal(x))
    raise InvalidPrediction("invalid numeric value or zero denominator")


def _dedupe(pairs):
    out = {}
    for k,v in pairs:
        if k in out:
            raise InvalidPrediction("duplicate JSON key")
        out[k] = v
    return out


def parse_base(raw_final, actors):
    """Parse only final JSON after the existing protocol validator. No repair."""
    try:
        obj = json.loads(raw_final,parse_float=Decimal,object_pairs_hook=_dedupe)
    except (TypeError, ValueError) as exc:
        raise InvalidPrediction("invalid JSON") from exc
    if not isinstance(obj,dict) or set(obj)-{'answer','explanation'} or not isinstance(obj.get('explanation',''),str):
        raise InvalidPrediction('schema')
    values = obj.get('answer')
    if not isinstance(values,dict) or set(values)!=set(actors):
        raise InvalidPrediction('incomplete or extra actors')
    return {p:_fraction(values[p]) for p in actors}


def settle(plan, base):
    """No access to base state or to other answers. Returns final JSON object and trace."""
    if set(base) != set(plan.actors):
        raise InvalidPrediction('actor mismatch')
    b = {p:_fraction(base[p]) for p in plan.actors}
    params = dict(plan.params)
    trace = {p:{'base':str(b[p])} for p in b}
    out = {}
    if plan.mode in ('tax_then_grant','grant_then_tax'):
        rate = F(params['tax_num'],params['tax_den'])
        g = params['settle_grant']
        for p,x in b.items():
            tax = rate * max(0,x + (g if plan.mode=='grant_then_tax' else 0))
            out[p] = x + g - tax
            trace[p].update(grant=str(g),tax=str(tax))
    elif plan.mode == 'redistribute':
        rate = F(params['tax_num'],params['tax_den'])
        recipients = {p for p,x in b.items() if x<params['settle_threshold']}
        tax = {p:(rate*max(0,x) if recipients else F(0)) for p,x in b.items()}
        pool = sum(tax.values(),F(0))
        for p,x in b.items():
            share = pool / len(recipients) if p in recipients else F(0)
            out[p] = x - tax[p] + share
            trace[p].update(recipient=p in recipients,tax=str(tax[p]),share=str(share),pool=str(pool))
        if sum(out.values())!=sum(b.values()):
            raise ArithmeticError('redistribution invariant')
    elif plan.mode == 'floor':
        minimum = params['settle_minimum']
        for p,x in b.items():
            out[p] = max(x,F(minimum))
            trace[p]['replaced'] = x<minimum
    elif plan.mode == 'peer':
        rate = F(params['match_num'],params['match_den'])
        for p,x in b.items():
            reward = rate * sum(max(0,t) for q,t in b.items() if q!=p) / (len(b)-1)
            out[p] = x + reward
            trace[p]['reward'] = str(reward)
    else:
        raise Unsupported('unknown mode')
    return {'answer':{p:str(v) for p,v in out.items()}}, trace
