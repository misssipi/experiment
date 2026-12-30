"""A small public-input prototype for the *base* stage only.

No files, data loader, model, solver, reference states or answer retries.
The caller supplies the V1 audited public base projection. Match the amounts
of single-posting clauses. The model supplies applicability, owner and sign.
"""
from dataclasses import dataclass
from fractions import Fraction as F
import json
import re


class Unsupported(ValueError):
    """Unrecognised inputs must be routed before generation."""


class Invalid(ValueError):
    """Invalid model output. Score a failure, never ask twice."""


@dataclass(frozen=True)
class Item:
    key: str
    source_id: str
    text: str
    expression: str


@dataclass(frozen=True)
class BasePlan:
    actors: tuple
    state: tuple
    definitions: tuple
    items: tuple
    constraints: str


# Only monetary expressions are extracted. No actor, sign, activity, group
# answer, template IDs or rule numbers are encoded as outputs in this table.
# Expressions denote the amount BEFORE applying the model's +/- operation.
_RULES = (
    (r'[A-Z]的初始资源项(?:计)?为(?P<amount>e[A-Z]|endowment)(?:，贡献成本另按成本规则扣除|，转出成本另扣|；赠送成本另扣)?。', None),
    (r'从[A-Z]的收益中扣除其贡献(?P<amount>c[A-Z])；此成本项始终适用，包括贡献为0时。', None),
    (r'[A-Z]获得公共池的一半，作为公共分配收益项。', 'pool/2'),
    (r'外部机构(?:另)?给[A-Z](?:额外奖励|奖励|合作奖励|补贴)bonus(?:；不满足时(?:此|本)奖励规则不触发)?。', 'bonus'),
    (r'[A-Z]无条件赠给[A-Z]金额gift，从[A-Z]收益中扣除gift，包括gift为0时。', 'gift'),
    (r'[A-Z]无条件收到[A-Z]赠送的gift，包括gift为0时，不需要[A-Z]接受。', 'gift'),
    (r'外部机构给[A-Z]另付\(m-1\)\*gift的配捐项，[A-Z]赠送成本不变；包括gift为0时。', '(m-1)*gift'),
    (r'从[A-Z]收益中扣除已转出的sent，包括sent为0时。', 'sent'),
    (r'[A-Z]获得m\*sent的转入收益项，包括sent为0时。', 'm*sent'),
    (r'从[A-Z]收益中扣除其已返还的returned，包括returned为0时。', 'returned'),
    (r'[A-Z]获得[A-Z]返还的returned，包括returned为0时。', 'returned'),
    (r'[A-Z]向外部机构支付fee，从[A-Z]收益中扣除；[A-Z]金额不受影响。', 'fee'),
    (r'从[A-Z]收益中另扣fee支付给外部机构；允许净收益为负。', 'fee'),
    (r'[A-Z]获得pot\s*[-−]\s*offer的接受收益项。', 'pot-offer'),
    (r'[A-Z]获得offer的接受分配收益项。', 'offer'),
    (r'[A-Z]的接受分配项为offer。若后述保底替代规则生效，本条不再作为最终生效项，不与保底项叠加。', 'offer'),
    (r'[A-Z]的拒绝收益项为0；与[A-Z]的接受收益互斥。', '0'),
    (r'[A-Z]的拒绝收益项为(?P<amount>outside[A-Z])，由外部机构支付。', None),
    (r'[A-Z]的接受分配项由minimum替代offer；本条覆盖普通[A-Z]接受分配项，不是再加minimum。外部机构承担补足差额，[A-Z]仍保留pot-offer。', 'minimum'),
    (r'[A-Z]的基础矩阵收益项为(?P<amount>[PRST])；其余行动组合下本条不触发。', None),
    (r'从[A-Z]收益中另扣fine支付给外部机构，允许负净收益。', 'fine'),
    (r'[A-Z]的物品价值收益项记为自身估值(?P<amount>value[A-Z])；未胜出时本条不触发。', None),
    (r'从[A-Z]收益中扣除(?P<amount>bid[A-Z])作为第一价格支付。', None),
    (r'从[A-Z]收益中扣除price作为第二价格支付。', 'price'),
    (r'无论是否胜出，从[A-Z]收益中扣除自己的(?P<amount>bid[A-Z])作为全支付拍卖的支付项，包括报价为0时。', None),
)
# Ordered adjacent clauses stay in the same order as the public input.
_POOL = '只计算中间量pool=(m_num/m_den)*(cA+cB)，本条本身不直接记入任何参与者的最终收益。'
_PRICE = '中间量price为三人第二高报价，包含并列的最高报价。本条只计算支付额，不直接记收益。'
_WINNER = (r'中间量winner为最高报价者的标识；报价为bidA、bidB、bidC，'
           r'同价按([ABC])优先于([ABC])优先于([ABC])决胜。本条只定胜者，不直接记收益。')
_VAR = r'(?:[PRST]|[ec][A-Z]|(?:bid|value|outside|a)[A-Z]|pot|offer|minimum|fee|fine|bonus|threshold|gift|endowment|m|sent|returned|m_num|m_den|accept)'
_COND = (r'(?:accept是[A-Z]已作出的接受行动。)?仅当(?P<cond>'
         r'accept为(?:true|false)(?:且offer小于minimum)?|winner为[A-Z]|'
         r'a[A-Z]=[CD](?:且a[A-Z]=[CD])?|gift不少于threshold|sent严格大于0|'
         r'returned不少于threshold且sent严格大于0|'
         r'总贡献cA\+cB不少于threshold且[A-Z]自己的贡献c[A-Z]严格大于0)，')


def _read_amount(text):
    # Strip only the prefix for grammar matching. The full predicate is sent
    # to the model. This function never evaluates a predicate on game state.
    body = re.sub(_COND, '', text, count=1) if re.match(_COND, text) else text
    options = [e if e is not None else m.group('amount') for pat, e in _RULES
               if (m := re.fullmatch(pat, body))]
    if len(options) != 1:
        raise Unsupported('unknown or ambiguous amount')
    return options[0]


def _amount(expr, s):
    if expr == 'pool/2':
        return F(s['m_num']*(s['cA']+s['cB']),2*s['m_den'])
    if expr == 'price':
        # Multiplicity is required by the supported public definition.
        return F(sorted((s['bidA'],s['bidB'],s['bidC']), reverse=True)[1])
    if expr == 'pot-offer':
        return F(s['pot']-s['offer'])
    if expr == 'm*sent':
        return F(s['m']*s['sent'])
    if expr == '(m-1)*gift':
        return F((s['m']-1)*s['gift'])
    if expr == '0':
        return F(0)
    if not re.fullmatch(_VAR, expr) or type(s.get(expr)) is not int:
        raise Unsupported('unbound amount')
    return F(s[expr])


def prepare_base(*, participants, natural_language_rules, game_state, public_constraints=''):
    """Only call with a previously audited V1 base projection. No rule filtering
    based on outcomes, no computed values in the question or model choices."""
    actors = tuple(participants)
    if (len(actors) not in (2,3) or not all(isinstance(a,str) and
        re.fullmatch('[A-Z]',a) for a in actors) or len(set(actors)) != len(actors)):
        raise Unsupported('actors')
    if set(actors) not in (set('AB'),set('ABC')):
        raise Unsupported('unsupported actor alphabet')
    if not isinstance(public_constraints,str) or not isinstance(game_state,dict):
        raise Unsupported('public inputs')
    for key,val in game_state.items():
        if not isinstance(key,str) or not re.fullmatch(_VAR,key):
            raise Unsupported('unrecognised state')
        if key == 'accept':
            valid = type(val) is bool
        elif re.fullmatch('a[A-Z]',key):
            valid = val in ('C','D')
        else:
            valid = type(val) is int and val >= 0
        if not valid:
            raise Unsupported('state value')
    defs, items, ids, seen = {}, [], set(), set()
    if not isinstance(natural_language_rules,(tuple,list)):
        raise Unsupported('public rules')
    for r in natural_language_rules:
        if not isinstance(r,dict) or set(r) != {'text','rule_id'}:
            raise Unsupported('rule keys')
        rid,t = r['rule_id'], r['text']
        if not isinstance(rid,str) or not rid or rid in ids or not isinstance(t,str):
            raise Unsupported('rule identity')
        ids.add(rid)
        t=t.strip().removeprefix('基础阶段：').strip()
        if t in seen:
            raise Unsupported('duplicate text')
        seen.add(t)
        win=re.fullmatch(_WINNER,t)
        helper = 'pool' if t==_POOL else 'price' if t==_PRICE else 'winner' if win else None
        if helper:
            if helper in defs or (win and set(win.groups())!=set('ABC')):
                raise Unsupported('bad definition')
            defs[helper]=(rid,t)
        else:
            expr=_read_amount(t)
            items.append(Item('s'+str(len(items)+1),rid,t,expr))
    if not items:
        raise Unsupported('empty base')
    text=' '.join(seen)
    if ('winner为' in ' '.join(i.text for i in items)) != ('winner' in defs):
        raise Unsupported('winner dependency')
    if {'price','winner'} & defs.keys() and (set(actors)!=set('ABC') or
       not {'bidA','bidB','bidC'} <= game_state.keys()):
        raise Unsupported('auction fields')
    if ('price' in defs) != any(i.expression=='price' for i in items):
        raise Unsupported('second-price dependency')
    if ('pool' in defs) != any(i.expression=='pool/2' for i in items):
        raise Unsupported('pool dependency')
    if 'pool' in defs and (set(actors)!=set('AB') or not game_state.get('m_den')):
        raise Unsupported('pool params')
    if any(i.expression=='minimum' for i in items) != any('后述保底替代' in i.text for i in items):
        raise Unsupported('local replacement pair')
    names=set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*',text))
    # P,R,S,T in matrix clauses are money, even if also used as participant IDs.
    needed={w for w in names if re.fullmatch(_VAR,w)}
    if needed!=set(game_state):
        raise Unsupported('state/variable mismatch')
    for i in items:
        if i.expression not in {'price','pool/2','(m-1)*gift','m*sent','pot-offer','0'} and type(game_state.get(i.expression)) is not int:
            raise Unsupported('unbound amount')
        if 'C' not in actors and re.search(r'(?:winner为C|从C|给C|[ce]C|bidC|valueC|C的|C获得|C收益)',i.text):
            raise Unsupported('unknown actor')
    return BasePlan(actors,tuple(game_state.items()),tuple(defs.values()),tuple(items),public_constraints)


def choices(plan):
    return ['X']+[sgn+p for p in plan.actors for sgn in '+-']


def model_input(plan):
    """For integration, apply the returned schema to the model's internal
    response only. System answer after settlement retains the V1 score schema."""
    schema={'type':'object','additionalProperties':False,'required':['answer'],
            'properties':{'answer':{'type':'object','additionalProperties':False,
                'required':[i.key for i in plan.items],
                'properties':{i.key:{'type':'string','enum':choices(plan)} for i in plan.items}}}}
    question={
        'participants':list(plan.actors),'game_state':dict(plan.state),
        'public_constraints':plan.constraints,
        'definitions':[text for _,text in plan.definitions],
        'rules':[{'slot':i.key,'rule':i.text,'amount':i.expression} for i in plan.items],
        'question':('只判断每条基础规则的去向，不算金额。每个槽填一个标签。X 表示条件不成立或本项已被局部替代。'
                    '+主体 表示给该主体加上整项金额，-主体 表示从该主体扣除整项金额。'
                    '生效金额为零也标记归属。仅规则明确列出的项目入账。中间定义只供引用。只返回含 answer 键的 JSON 对象，各槽标签写在 answer 中。'),
        'allowed_labels':choices(plan)}
    return question,schema


def _pairs(pairs):
    result={}
    for k,v in pairs:
        if k in result: raise Invalid('duplicate JSON key')
        result[k]=v
    return result


def base_from_final(plan,raw_final):
    """Never read thinking, reference, game ID or a second model response."""
    try:
        obj=json.loads(raw_final,object_pairs_hook=_pairs)
    except (ValueError,TypeError) as e:
        raise Invalid('JSON') from e
    if not isinstance(obj,dict) or set(obj)!={'answer'} or not isinstance(obj['answer'],dict):
        raise Invalid('answer schema')
    tags=obj['answer']
    if set(tags)!={i.key for i in plan.items} or any(t not in choices(plan) for t in tags.values()):
        raise Invalid('slots or label')
    s=dict(plan.state)
    b={p:F(0) for p in plan.actors}
    trace=[]
    for item in plan.items:
        t=tags[item.key]
        delta=F(0)
        if t!='X':
            delta=(1 if t[0]=='+' else -1)*_amount(item.expression,s)
            b[t[1]]+=delta
        trace.append(dict(slot=item.key,source=item.source_id,expression=item.expression,
                          label=t,delta=str(delta)))
    return b,trace
