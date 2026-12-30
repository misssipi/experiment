"""Small corrected protocol slice, not larger or structurally novel benchmark."""
import hashlib
import json
from pathlib import Path
from build_development import reference,RULES
ROOT=Path(__file__).resolve().parents[1]
LEGAL='两名参与者A、B，单轮确定性。所有参数为非负整数，收益以精确分数表示，不舍入；自定义bonus来自外部，不默认全局收益守恒。'
DOMAINS={
 'public_goods':'multiplier至少1；贡献cA、cB分别不超过endowment。公共资金固定两人均分。',
 'trust':'multiplier至少1；sent不超过endowment；returned不超过multiplier乘以sent。',
 'ultimatum':'offer、minimum分别不超过pot；拒绝时外部奖励也不触发。'}
IDENT={
 'public_goods':['识别扣除参与者贡献成本的规则。','识别公共资金增值并均分的规则。','识别外部贡献奖励的规则。'],
 'trust':['识别送出资金并使收款增值的规则。','识别B向A返还资金的规则。','识别返还触发外部奖励的规则。'],
 'ultimatum':['识别决定接受或拒绝的规则。','识别基础资金如何支付的规则。','识别外部奖励的规则。']}
SINGLE={'public_goods':'计算每人的公共分红，返回component。','trust':'计算B返还前收到的增值资金，返回component。','ultimatum':'计算B从pot中实际分得的基础金额（不含bonus），返回component。'}

def build_records():
    old=[json.loads(l) for l in (ROOT/'data/development/samples.jsonl').read_text(encoding='utf-8').splitlines()]
    rows=[];gold=[];ir_ids=[]
    for game in RULES:
        states=[r['game_state'] for r in old if r['game_type']==game and r['task_type']=='combined'][:4]
        for i,s in enumerate(states):
            names=['K7','K2','K9'];names=names[i%3:]+names[:i%3]
            rules=[text.replace('R1',names[0]).replace('R2',names[1]).replace('R3',names[2]) for text in RULES[game]]
            component=reference(game,s)
            active=(s['cA']>=s['threshold']) if game=='public_goods' else (s['returned']>=s['threshold']) if game=='trust' else (s['offer']>=s['minimum'] and s['offer']>=s['threshold'])
            actor='B' if game=='ultimatum' else 'A'
            for task in ['identification','condition','single','combined']:
                sid=f'dev-v0.2-{game}-{i:02d}-{task}'
                question={'identification':IDENT[game][i%3]+'返回rule_ids列表。','condition':f'本状态下参与者{actor}是否满足外部bonus奖励的全部触发条件？返回active布尔值。','single':SINGLE[game],'combined':'计算最终收益，返回payoff_A、payoff_B。'}[task]
                rows.append(dict(sample_id=sid,game_type=game,rule_template_id=game+'-bonus-v1',natural_language_rules=rules,game_state=s,legal_state_contract=LEGAL+DOMAINS[game],question=question,task_type=task,split='development',dataset_version='0.2-protocol',custom_extensions=True))
                answer=({'rule_ids':[names[i%3]]} if task=='identification' else {'active':active} if task=='condition' else {k:str(v) for k,v in component.items() if (k=='component')==(task=='single')})
                gold.append(dict(sample_id=sid,answer=answer))
                if task=='combined': ir_ids.append(sid)
    return rows,gold,ir_ids

if __name__=='__main__':
    rows,gold,ids=build_records()
    paths=[(ROOT/'data/development_v02/samples.jsonl',rows),(ROOT/'data/private_gold/development_v02.jsonl',gold)]
    hashes={}
    for p,records in paths:
        p.parent.mkdir(parents=True,exist_ok=True);p.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in records),encoding='utf-8');hashes[str(p.relative_to(ROOT))]=hashlib.sha256(p.read_bytes()).hexdigest()
    manifest=dict(version='0.2-protocol',records=len(rows),states=12,templates=3,structural_expansion=False,ir_sample_ids=ids,hashes=hashes,warning='Protocol development only, not OOD or final benchmark. No model calls.')
    (ROOT/'data/development_v02/manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8');print(json.dumps(manifest,indent=2))
