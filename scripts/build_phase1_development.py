"""Build method-neutral development data. Never creates a formal test split."""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from src.phase1_games import GAMES, VERSION, specification, states, validate
from scripts.phase1_oracle import reference, ledger

SEED=20261213
def write_jsonl(path, rows):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(''.join(json.dumps(r,ensure_ascii=False,sort_keys=True)+'\n' for r in rows),encoding='utf-8')

def build():
    public=[]; gold=[]; checks=[]; templates=[]
    rng=random.Random(SEED)
    for game in GAMES:
        for variant in range(3):
            spec=specification(game,variant); tid=f'{game}-v{variant}'
            templates.append({'template_id':tid,'game':game,'variant':variant,'mechanism_status':spec['mechanism_status'],
                              'semantic_rule_blocks':len(spec['rules']), 'atomic_rule_count':None,
                              'dependency_depth':None,'annotation_status':'block_count_only; atomic/dependency annotation pending'})
            for index,state in enumerate(states(game,variant)):
                validate(game,variant,state); ref=reference(game,variant,state); other,trace=ledger(game,variant,state)
                if ref['payoffs']!=other: raise AssertionError((tid,state,ref,other))
                gid=f'{tid}-s{index}'; ids=rng.sample(['K2','K7','K9','K4','K6','K8'],len(spec['rules']))
                rules=[{'rule_id':k,'text':text} for k,(text,_) in zip(ids,spec['rules'])]
                # A-level applicability: each numbered block contributes a triggered term to A.
                applicable=[ids[i] for i in ref['active_indices'] if 'A' in spec['rules'][i][1]]
                questions={
                    'identification':'列出当前状态下实际适用、直接规定A收益项或分配结果的编号规则。返回全部对应rule_id；不选只影响其他人的规则。无条件规则即使数值为0也算适用。',
                    'single':f'计算{spec["component_question"]}。',
                    'combined':'计算全部评测参与者的最终收益；资源保留、外部奖励和全部扣减均按给定规则处理。',
                    'condition':f'判断命题“{spec["condition_question"]}”是否为真。'}
                answers={'identification':{'rule_ids':applicable},'single':{'value':str(ref['component'])},
                         'combined':{p:str(v) for p,v in ref['payoffs'].items()},'condition':{'active':ref['condition']}}
                formats={'identification':{'rule_ids':['编号字符串']},'single':{'value':'精确整数或分数字符串'},
                         'combined':{p:'精确整数或分数字符串' for p in spec['participants']},'condition':{'active':'JSON boolean'}}
                for wording in (('canonical','rule_order_reversed') if index==1 and len(rules)>1 and game!='auction' else ('canonical',)):
                    for task in questions:
                        sid=f'{gid}-{wording}-{task}'
                        question=questions[task]
                        row={'sample_id':sid,'group_id':gid,'dataset_version':VERSION,'split':'development',
                             'game_type':game,'rule_template_id':tid,'task_type':task,'wording_id':wording,
                             'natural_language_rules':rules if wording=='canonical' else list(reversed(rules)),
                             'participants':spec['participants'],'game_state':state,
                             'question':question,'answer_format':formats[task],
                             'public_constraints':'仅按列出的规则计算。所有资源及数值参数为给定非负整数，若有m则m>=1；若有m_num、m_den，则0<m_den<m_num<2*m_den。布尔行动及C/D行动按字段给定；不舍入；最终净收益可为负。未列出的规则不适用。',
                             'generation_seed':SEED}
                        public.append(row)
                        gold.append({'sample_id':sid,'group_id':gid,'rule_template_id':tid,'game_type':game,'task_type':task,
                                     'answer':answers[task],'applicable_rule_ids_for_A':applicable,'gold_final_payoffs':answers['combined'],
                                     'gold_execution_trace':trace,'oracle_version':'formula-ledger-v1'})
                checks.append({'group_id':gid,'payoffs_match':True,'state_sha256':hashlib.sha256(json.dumps(state,sort_keys=True).encode()).hexdigest()})
    folder=ROOT/'data/phase1_development'; write_jsonl(folder/'samples.jsonl',public)
    write_jsonl(ROOT/'data/private_gold/phase1_development.jsonl',gold)
    write_jsonl(ROOT/'results/phase1_data_audit/crosscheck.jsonl',checks)
    digest=hashlib.sha256((folder/'samples.jsonl').read_bytes()).hexdigest()
    canonical=[r for r in public if r['wording_id']=='canonical']
    normalized=[json.dumps({k:r[k] for k in ('natural_language_rules','game_state','question','answer_format')},ensure_ascii=False,sort_keys=True) for r in public]
    normalized_without_ids=[json.dumps({'rules':[item['text'] for item in r['natural_language_rules']],
                                       **{k:r[k] for k in ('game_state','question','answer_format')}},ensure_ascii=False,sort_keys=True) for r in public]
    statistics={'version':VERSION,'seed':SEED,'records':len(public),'groups':len(checks),'templates':len(templates),
                'games':len(GAMES),'canonical_records':len(canonical),'rule_order_variants':len(public)-len(canonical),
                'rule_text_paraphrases':0,'by_game':dict(Counter(r['game_type'] for r in public)),
                'by_task':dict(Counter(r['task_type'] for r in public)),
                'semantic_block_distribution':dict(Counter(t['semantic_rule_blocks'] for t in templates)),
                'exact_question_duplicates':len(normalized)-len(set(normalized)),
                'duplicates_ignoring_rule_ids':len(normalized_without_ids)-len(set(normalized_without_ids)),
                'unique_game_state_pairs':len({(r['game_type'],json.dumps(r['game_state'],sort_keys=True)) for r in public}),
                'crosscheck_groups':len(checks),'crosscheck_mismatches':0,
                'structure_count':None,'atomic_rule_distribution':None,'dependency_depth_distribution':None,
                'formal_test_created':False,'sha256':digest}
    (folder/'manifest.json').write_text(json.dumps(statistics,ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'template_inventory.json').write_text(json.dumps(templates,ensure_ascii=False,indent=2),encoding='utf-8')
    (folder/'split_policy.json').write_text(json.dumps({'development_templates':[t['template_id'] for t in templates],
        'formal_test_templates':[],'status':'development_only',
        'isolation_unit':'template/combination/structure; group holds tasks and question variants together',
        'not_claimed':['structural_OOD','rule_paraphrase_generalization','causal_effect_of_complexity']},ensure_ascii=False,indent=2),encoding='utf-8')
    return statistics

if __name__=='__main__': print(json.dumps(build(),ensure_ascii=False,indent=2))
