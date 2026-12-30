"""Build a new developer-only revision, retaining v0.3 and its request manifest."""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_games import GAMES
from scripts.phase1_v04_templates import VERSION,template,states,validate,reference,ledger,annotate

SEED=20261213
def write_jsonl(path,rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')

def build():
    public=[];gold=[];cross=[];annotations=[];rng=random.Random(SEED)
    for game in GAMES:
        for variant in range(3):
            t=template(game,variant);ids=rng.sample([f'K{i:02d}' for i in range(1,40)],len(t['rules']))
            role_id={r['role']:k for r,k in zip(t['rules'],ids)}
            natural=[{'rule_id':role_id[r['role']],'text':r['text']} for r in t['rules']];rng.shuffle(natural)
            annotations.append(dict(t,role_to_id=role_id))
            for i,state in enumerate(states(game,variant)):
                validate(game,variant,state)
                target=(['A','B','B','C','C','A'] if game=='auction' else ['A','A','A','B','B','B'])[i]
                roles,condition,annotated_payoffs=annotate(t,state,target);ref=reference(game,variant,state);pay,trace=ledger(game,variant,state)
                if ref['payoffs']!=pay or annotated_payoffs!=pay:raise AssertionError((t['template_id'],state,annotated_payoffs,ref,pay))
                gid=f'p04-{t["template_id"]}-s{i}'
                questions={
                    'identification':f'目标参与者为{target}。选择在当前状态下直接对该参与者最终净收益记账、且属于最终生效分支的全部编号规则。未触发、只作用于别人、只计算中间量或被覆盖的规则不选。无条件生效规则即使金额为0也选择。这里不询问文本中规则是否存在，也不询问所有前置依赖。',
                    'single':f'计算{t["component_question"]}。',
                    'combined':'按所列规则计算全部评测参与者的最终净收益，包含资源保留、成本、外部奖惩及适用的互斥或覆盖。未列出的规则不适用。',
                    'condition':f'目标参与者为{target}。只判断命题“{t["statement"]}”是否为真；不要求返回规则列表。'}
                answers={'identification':{'rule_ids':[role_id[r] for r in roles]},'single':{'value':str(ref['component'])},
                         'combined':{k:str(v) for k,v in pay.items()},'condition':{'active':condition}}
                formats={'identification':{'rule_ids':['编号字符串']},'single':{'value':'精确整数或分数字符串'},
                         'combined':{k:'精确整数或分数字符串' for k in t['participants']},'condition':{'active':'JSON boolean'}}
                for task in questions:
                    sid=gid+'-'+task
                    public.append(dict(sample_id=sid,group_id=gid,game_type=game,rule_template_id=t['template_id'],task_type=task,
                                       dataset_version=VERSION,split='development',generation_seed=SEED,wording_id='canonical',
                                       natural_language_rules=natural,participants=t['participants'],game_state=state,question=questions[task],
                                       target_participant=target,answer_format=formats[task],
                                       public_constraints='只依据明确规则，不推测策略偏好。资源和数值参数为给定非负整数；若有m则m>=1，若有m_num/m_den则0<m_den<m_num<2*m_den；参与者最终净收益允许为负。所有除法精确处理，不舍入。拍卖卖方在评测参与者之外。'))
                    gold.append(dict(sample_id=sid,group_id=gid,game_type=game,rule_template_id=t['template_id'],task_type=task,
                                     answer=answers[task],target_participant=target,gold_applicable_roles=roles,
                                     gold_final_payoffs=answers['combined'],gold_execution_trace=trace,
                                     source_rule_ids={r['role']:role_id[r['role']] for r in t['rules']},oracle_version='v04-formula-ledger-annotation'))
                cross.append(dict(group_id=gid,formula_equals_ledger=True,annotation_equals_ledger=True))
    folder=ROOT/'data/phase1_development_v04';write_jsonl(folder/'samples.jsonl',public)
    write_jsonl(ROOT/'data/private_gold/phase1_development_v04.jsonl',gold)
    write_jsonl(ROOT/'results/phase1_v04_audit/crosscheck.jsonl',cross)
    (ROOT/'data/private_gold/phase1_v04_template_annotations.json').write_text(json.dumps(annotations,ensure_ascii=False,indent=2),encoding='utf-8')
    norm=[json.dumps({k:r[k] for k in ('game_type','game_state','question','answer_format')}|{'rules':sorted(x['text'] for x in r['natural_language_rules'])},ensure_ascii=False,sort_keys=True) for r in public]
    m=dict(version=VERSION,seed=SEED,records=len(public),groups=len(cross),templates=len(annotations),games=len(GAMES),
           by_task=dict(Counter(r['task_type'] for r in public)),by_game=dict(Counter(r['game_type'] for r in public)),
           unique_game_state_pairs=len({(r['game_type'],json.dumps(r['game_state'],sort_keys=True)) for r in public}),
           duplicate_questions_ignoring_ids=len(norm)-len(set(norm)),crosscheck_mismatches=0,formal_test_created=False,
           sha256=hashlib.sha256((folder/'samples.jsonl').read_bytes()).hexdigest(),
           predecessor='phase1-dev-v0.3',semantic_changes=['public_goods-v1 own contribution required','trust-v1 nonzero sent required','ultimatum-v2 external acceptance minimum overrides B offer term'],
           task_definition='identification = effective direct ledger contributions to a named recipient; helper/existence/dependency tasks distinct')
    (folder/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(m,ensure_ascii=False,indent=2));return m

if __name__=='__main__':build()
