"""Non-LLM predictors. Prediction functions receive public samples ONLY.

Majority.fit accepts a separately supplied calibration set; evaluation group
exclusion is enforced by the offline harness. No oracle/private file imports.
"""
import random
import re
from collections import defaultdict

def target(sample):
    match=re.search(r'目标参与者为([ABC])',sample['question'])
    return match.group(1) if match else 'A'

def candidate_rules(sample):return sample['natural_language_rules']

def infer_subject(text):
    # Conservative lexical consequent matching; does not evaluate conditions.
    if '只计算中间' in text or '只定胜者' in text or '只计算支付额' in text:return None
    matches=re.findall(r'(?:^|，)([ABC])(?:的|获得|向|无条件|选择|拥有|保留|收到)',text)
    if not matches:matches=re.findall(r'从([ABC])(?:的)?收益中',text)
    return matches[-1] if matches else None

def predict(sample,method,seed=0,majority=None):
    rules=candidate_rules(sample);who=target(sample)
    if method=='all_rules':return [r['rule_id'] for r in rules]
    if method=='no_rules':return []
    if method=='random':
        rng=random.Random(str(seed)+'|'+sample['sample_id'])
        return [r['rule_id'] for r in rules if rng.random()<0.5]
    if method=='keyword':
        # Surface-level mention baseline deliberately ignores truth of antecedents.
        return [r['rule_id'] for r in rules if who in r['text']]
    if method=='always_active':
        conditional=r'若|仅当|当|否则|覆盖|只计算|只定胜者|只计算支付额'
        return [r['rule_id'] for r in rules if infer_subject(r['text'])==who and not re.search(conditional,r['text'])]
    if method=='majority':
        if majority is None:raise ValueError('Calibration required')
        return [r['rule_id'] for r in rules if majority.selected(sample,r)]
    raise ValueError('Unknown shortcut')

class Majority:
    """Empirical per-text/target applicability prior. IDs never used as class names."""
    def __init__(self):self.counts=defaultdict(lambda:[0,0]);self.training_groups=set()
    def fit(self,samples,labels):
        for row in samples:
            if row['task_type']!='identification':continue
            self.training_groups.add(row['group_id']);positive=set(labels[row['sample_id']]['rule_ids'])
            for rule in row['natural_language_rules']:
                cell=self.counts[(row['game_type'],target(row),rule['text'])]
                cell[0]+=int(rule['rule_id'] in positive);cell[1]+=1
        return self
    def selected(self,sample,rule):
        if sample['group_id'] in self.training_groups:raise ValueError('Evaluation group present in calibration')
        pos,total=self.counts.get((sample['game_type'],target(sample),rule['text']),(0,0))
        return total>0 and 2*pos>=total
