"""Finite public-clause features, version 1.1. No execution or private metadata.
The revision is fixed from specification/fixtures, not model accuracy.
"""
import re
from src.structure_retrieval import extract as coarse_extract, StructureRetriever as Original
from src.fewshot_retrieval import grams,retrieval_text,jaccard

VERSION='public-structure-v1.1'
COMPARATORS=[('ge',r'不少于|不低于|至少|>=|≥'),('le',r'不多于|不高于|至多|<=|≤'),('gt',r'严格大于|大于|超过|>'),('lt',r'严格小于|小于|低于|<')]

def clause_features(text,participants):
    """Local facts only. No arithmetic, activation tests or graph execution."""
    found={}
    def add(tag,span):found.setdefault(tag,[]).append(span)
    guard=re.search(r'(?:仅当|只有|如果|若|当)([^，。；]*?)(?:时[，；]|[，；])',text)
    if guard:
        g=guard.group(1);add('guard:present',g)
        for part in re.split(r'且|并且|同时|或者|或',g):
            for op,pat in COMPARATORS:
                m=re.search(pat,part)
                if m:add('guard:compare:'+op,m.group());break
        if re.search(r'且|并且|同时|&&|\band\b',g):add('guard:logic:and',g)
        if re.search(r'或者|或|\|\||\bor\b',g):add('guard:logic:or',g)
        if re.search(r'不满足|并非|不是|非真|\bnot\b',g):add('guard:logic:not',g)
        for val in ('true','false'):
            if val in g:add('guard:boolean:'+val,g)
        if 'base' in g or '快照' in g:add('guard:source:snapshot',g)
        elif 'winner' in g:add('guard:source:winner',g)
        else:add('guard:source:public_state',g)
    # Positive, explicit economic operations; negated constraints do not add facts.
    if re.search(r'先[^。；]*征税[^。；]*再[^。；]*(?:补助|补贴)',text):add('order:tax_then_grant',text)
    if re.search(r'先[^。；]*(?:补助|补贴)[^。；]*再[^。；]*征税',text):add('order:grant_then_tax',text)
    if re.search(r'由[^。；]*替代|本条覆盖|被整体[^。；]*覆盖',text):add('combine:replacement',text)
    if re.search(r'互斥|其余行动组合下本条不触发',text):add('combine:exclusive',text)
    if re.search(r'额外奖励|另给|追加|另付|无条件给[^。；]*补助|收益项相加',text):add('combine:additive',text)
    operations=[('initial',r'初始资源项'),('cost',r'扣除|另扣'),('matrix',r'基础矩阵收益项'),('distribution',r'公共分配|公共池的一半'),('transfer',r'转给|转出的|赠给|返还的|赠送的'),('external_reward',r'外部机构[^。；]*(?:奖励|补贴|补偿|配捐|补助)'),('value_if_winner',r'物品价值收益项'),('pay_first',r'第一价格支付'),('pay_second',r'第二价格支付'),('pay_all',r'全支付拍卖'),('levy_redistribute',r'levy_pool|recipient_count'),('peer_matching',r'其他评测参与者各自正的base快照'),('floor_total',r'全部基础净收益[^。；]*整体替代')]
    ops=[]
    for name,pat in operations:
        # "Initial resource; cost separately deducted" references a different
        # numbered item. It does not make this initial-resource item a debit.
        if name=='cost' and '初始资源项' in text:continue
        m=re.search(pat,text)
        if m:ops.append(name);add('operation:'+name,m.group())
    if guard:
        # Bind guard kind to effect, rather than conflating conditional reward/fee.
        logic='and' if 'guard:logic:and' in found else ('or' if 'guard:logic:or' in found else 'atomic')
        for op in ops:add('guard_effect:'+logic+':'+op,guard.group())
    # Do not infer a payee from variable names or evaluate any state field.
    for i,p in enumerate(participants):
        escaped=re.escape(p)
        if re.search(r'(?:从|另给|给)'+escaped+r'|'+escaped+r'(?:获得|收到|的初始)',text):
            for op in ops:add('subject_operation:'+str(i)+':'+op,p)
    return found

def extract(question,task):
    old=coarse_extract(question,task)  # strict public-key validation
    ev={};rules={}
    for r in question['natural_language_rules']:
        tags=clause_features(r['text'],question['participants']);rules[r['rule_id']]=tags
        for tag,spans in tags.items():
            ev.setdefault(tag,[]).extend(dict(rule_id=r['rule_id'],span=s,source_text=r['text']) for s in spans)
    relevant=set(ev)
    if task=='single':
        m=re.search(r'编号规则(R\d+)',question['question'])
        relevant=set(rules.get(m.group(1),{})) if m else set()
    # Retain broad public presence; add local required facts for requested rule.
    features=set(old['features'])|{'detail:'+t for t in ev}|{'focus:'+t for t in relevant}
    return dict(version=VERSION,features=sorted(features),evidence=ev,coarse=old,
                unknown=['unrecognized_paraphrases','nested_condition_scope','actual_activation','transitive_dependency_scope'],
                limitations='Finite lexical clauses; AND/OR membership is not a Boolean AST; no condition truth or payoff computed')

class StructureRetriever(Original):
    def __init__(self,candidates):
        super().__init__(candidates)
        self.revised_features=[extract(e['question'],e['task_type']) for e in self.examples]

    def retrieve(self,q,task,method,seed=20261222):
        if method in ('F1','F2'):return super().retrieve(q,task,method,seed)
        if method!='F3':raise ValueError(method)
        qf=extract(q,task);qv=self.text.vector(grams(retrieval_text(q)));pool=[]
        for i,e in enumerate(self.examples):
            if e['task_type']!=task:continue
            cosine=sum(v*self.text.vectors[i].get(t,0) for t,v in qv.items())
            structure=jaccard(qf['features'],self.revised_features[i]['features'])
            fallback=not qf['evidence'] or not self.revised_features[i]['evidence']
            score=cosine if fallback else .5*cosine+.5*structure
            pool.append(dict(example_id=e['example_id'],text_similarity=cosine,structure_similarity=structure,score=score,fallback=fallback,selection_reason='public clause V1.1; fixed alpha=.5; ID breaks ties' if not fallback else 'TF-IDF fallback'))
        if len(pool)<2:raise ValueError('Fewer than two candidates; abstain')
        return sorted(pool,key=lambda x:(-x['score'],x['example_id']))[:2]
