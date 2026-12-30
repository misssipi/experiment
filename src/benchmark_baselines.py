"""Public-only weak predictors; calibration is supplied explicitly by caller."""
from collections import Counter,defaultdict
import json
import random
import re
from src.shortcut_baselines import infer_subject

def target(sample):
    m=re.search(r'目标参与者为([A-Z])',sample['question']);return m.group(1) if m else sample['participants'][0]
def role_type(text):
    for words,label in [(('中间量','快照','只计算'),'helper'),(('覆盖','替代'),'override'),(('分配池','分配项','公共池'),'distribution'),(('转入','转出','赠','返还','转给'),'transfer'),(('扣除','支付','税','罚'),'debit'),(('奖励','补助','补偿'),'bonus')]:
        if any(w in text for w in words):return label
    return 'other'
def feature(sample,rule,scope):
    if scope=='global_prior':return ()
    if scope=='game_prior':return (sample['game_type'],)
    if scope=='template_prior':return (sample['rule_template_id'],target(sample),rule['text'])
    if scope=='rule_type_prior':return (role_type(rule['text']),)
    if scope=='participant_prior':return (target(sample),infer_subject(rule['text']))
    raise ValueError(scope)

class Prior:
    def __init__(self,scope):self.scope=scope;self.rules=defaultdict(lambda:[0,0]);self.answers=defaultdict(Counter);self.groups=set();self.sample_ids=set()
    def fit(self,samples,labels):
        for r in samples:
            self.groups.add(r['group_id']);self.sample_ids.add(r['sample_id']);a=labels[r['sample_id']]
            if r['task_type']=='identification':
                for rr in r['natural_language_rules']:
                    key=feature(r,rr,self.scope);self.rules[key][0]+=int(rr['rule_id'] in a);self.rules[key][1]+=1
            else:
                key=self.answer_key(r);self.answers[key][json.dumps(a,sort_keys=True)]+=1
        return self
    def answer_key(self,r):
        extra={'global_prior':(), 'game_prior':(r['game_type'],), 'template_prior':(r['rule_template_id'],), 'rule_type_prior':(), 'participant_prior':(target(r),)}[self.scope]
        return (r['task_type'],)+extra
    def predict(self,r):
        if r['group_id'] in self.groups or r['sample_id'] in self.sample_ids:raise ValueError('Calibration/evaluation overlap')
        if r['task_type']=='identification':
            selected=[]
            for rr in r['natural_language_rules']:
                p,n=self.rules.get(feature(r,rr,self.scope),(0,0))
                if n and 2*p>=n:selected.append(rr['rule_id'])
            return selected
        counter=self.answers.get(self.answer_key(r),{})
        if not counter:return fallback(r)
        # Deterministic lexical tie breaking, no evaluation labels consulted.
        return json.loads(min(counter,key=lambda x:(-counter[x],x)))

def fallback(r):
    return {'identification':[], 'single':0, 'combined':{p:0 for p in r['participants']}, 'condition':False,'subject':r['participants'][0], 'binding':0}[r['task_type']]

def predict(r,method,seed=20261213):
    task=r['task_type'];rules=r['natural_language_rules'];who=target(r);rng=random.Random(str(seed)+'|'+r['sample_id'])
    if method=='constant_zero':return fallback(r)
    if method=='random':
        if task=='identification':return [x['rule_id'] for x in rules if rng.random()<.5]
        if task=='condition':return rng.choice([True,False])
        if task=='subject':return rng.choice(r['participants'])
        nums=[x for x in r['game_state'].values() if type(x)is int]
        if task=='combined':return {p:rng.choice(nums) if nums else 0 for p in r['participants']}
        return rng.choice(nums) if nums else 0
    if task=='identification':
        if method=='all_rules':return [x['rule_id'] for x in rules]
        if method=='no_rules':return []
        if method=='keyword':return [x['rule_id'] for x in rules if who in x['text']]
        if method in ('always_active','surface'):
            return [x['rule_id'] for x in rules if infer_subject(x['text'].removeprefix('基础阶段：'))==who and not re.search(r'若|仅当|仅在|当|否则|覆盖|中间量|快照',x['text'])]
    # These rule-set methods have no natural numeric semantics. Their explicit
    # extension is zero/false/first participant, never an invented computation.
    if method in ('all_rules','no_rules','keyword','always_active'):return fallback(r)
    if method=='surface':
        if task=='condition':return True
        if task=='binding':
            m=re.search(r'字段([a-zA-Z_]+)的数值',r['question']);return r['game_state'].get(m.group(1),0) if m else 0
        if task=='subject':
            rr=next((x for x in rules if x['rule_id'] in r['question']),None);subject=infer_subject(rr['text'].removeprefix('基础阶段：')) if rr else None;return subject if subject in r['participants'] else r['participants'][0]
        if task in ('single','combined'):
            val=next((x for x in r['game_state'].values() if type(x)is int),0);return {p:val for p in r['participants']} if task=='combined' else val
    raise ValueError(method)
