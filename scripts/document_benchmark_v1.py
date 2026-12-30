"""Read-only v1 documentation. Only development inputs are evaluated locally.

Never opens private_gold, never calls APIs, never rebuilds the benchmark.
Outputs only three requested Markdown documents and supporting local artifacts.
"""
import sys
sys.dont_write_bytecode = True
from pathlib import Path
from collections import Counter
from fractions import Fraction as F
import hashlib, json, re

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
PUBLIC = ROOT / 'data/benchmark_v1'
OUT = ROOT / 'results/benchmark_documentation_v1'
NAMES = ['benchmark_dataset_overview.md', 'benchmark_real_examples.md', 'benchmark_dataset_statistics.md']
GAMES = dict(public_goods='公共物品博弈', trust='信任博弈', ultimatum='最后通牒博弈',
             prisoners_dilemma='囚徒困境', dictator='独裁者博弈', auction='拍卖博弈')
TASKS = dict(identification='T1 收益规则识别', single='T2 单项收益计算', combined='T3 多项收益组合',
             condition='T4 条件判断', subject='T5 收益主体识别', binding='T6 输入变量绑定')
POLICIES = ['基础机制', '基础机制变体一', '基础机制变体二', '有上限直接转移', '税收与再分配',
            '整体净收益保底', '先征税后补助', '先补助后征税', '其他主体快照匹配', '罚款触发外部补偿']
CORE = {'identification', 'single', 'combined'}


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def rows(path):
    return [json.loads(s) for s in path.read_text(encoding='utf-8').splitlines() if s.strip()]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(headers, data):
    def cell(x):
        return str(x).replace('|', '&#124;').replace('\n', ' ')
    return '| '+' | '.join(headers)+' |\n| '+' | '.join('---' for _ in headers)+' |\n'+''.join(
        '| '+' | '.join(cell(x) for x in row)+' |\n' for row in data)


def block(obj):
    return '```json\n'+json.dumps(obj, ensure_ascii=False, indent=2)+'\n```\n'


def write(name, text):
    (ROOT / 'docs' / name).write_text(text, encoding='utf-8')


def guard(event, args):
    if event in ('socket.connect', 'socket.getaddrinfo'):
        raise RuntimeError('Documentation has no network permission')
    if event == 'open' and isinstance(args[0], (str, bytes, Path)):
        path = Path(args[0]).resolve()
        if 'private_gold' in path.parts:
            raise RuntimeError('Documentation cannot open any private Gold file')
        mode = args[1] or ''
        flags = args[2] if len(args) > 2 else 0
        writing = any(c in str(mode) for c in 'wax+') or bool(flags & 0x301)
        if writing and path not in {ROOT/'docs'/n for n in NAMES} and OUT not in path.parents:
            raise RuntimeError('Unexpected documentation write: '+str(path))


def derive(sample):
    """Evaluate one real DEVELOPMENT input, never a formal input."""
    if sample['split'] != 'development':
        raise ValueError('Development-only calculation boundary')
    from scripts.build_formal_candidate import template, reference, ledger, annotate, calculate
    game = sample['game_type']; variant = int(sample['rule_template_id'].rsplit('-v',1)[1])
    t = template(game, variant)
    textids = {r['text']:r['rule_id'] for r in sample['natural_language_rules']}
    if set(textids) != {r['text'] for r in t['rules']}:
        raise ValueError('Development rule source differs from actual public record')
    rid = {r['role']:textids[r['text']] for r in t['rules']}
    match = re.search(r'目标参与者为([ABC])', sample['question'])
    target = match[1] if match else 'A'
    state = sample['game_state']
    active, truth, annotated = annotate(t,state,target)
    closed = reference(game,variant,state); event,trace = ledger(game,variant,state)
    if closed != annotated or event != closed:
        raise ValueError('Independent development payoff calculation disagrees')
    env = {k:F(v) if type(v) is int else v for k,v in state.items()}
    details = []
    for rule in t['rules']:
        enabled = bool(calculate(rule['condition'],env))
        value = calculate(rule['formula'],env) if enabled else F(0)
        env[rule['role']] = value
        details.append(dict(rule_id=rid[rule['role']],role=rule['role'],target=rule['target'],
                            condition=rule['condition'],formula=rule['formula'],active=enabled,value=str(value)))
    task = sample['task_type']; note = ''
    if task == 'identification':
        answer = sorted(rid[a] for a in active)
        note = f'目标为{target}；仅取直接记入{target}且属于最终生效分支的编号规则。金额为0的无条件规则仍选；helper和其他主体规则不选。'
    elif task == 'combined':
        answer = {p:str(closed[p]) for p in sample['participants']}
        note = '分别合计各主体生效记账项。下面闭式/事件账本/规则注释三个本地实现的最终收益完全一致。'
    elif task in ('single','subject'):
        queried = re.search(r'编号规则(R\d+)',sample['question'])[1]
        component = next(d for d in details if d['rule_id']==queried)
        answer = component['value'] if task == 'single' else component['target']
        note = (f'只回答{queried}的有符号金额{answer}，不把它替换为主体最终收益。'
                if task=='single' else f'{queried}的文本指定主体是{answer}；当前是否触发不影响这一静态主体答案。')
    elif task == 'condition':
        answer = bool(truth)
        note = f'仅判断题目命题：{t["condition"].format(target=target)}，代入实际状态/中间量后为{str(truth).lower()}。'
    elif task == 'binding':
        field = re.search(r'输入状态字段(.+?)的数值',sample['question'])[1]
        answer = str(state[field]); note = f'直接读取game_state["{field}"]={state[field]}；本题不执行收益运算，也不使用名称近似字段。'
    else:
        raise ValueError(task)
    return dict(sample_id=sample['sample_id'],split='development',answer=answer,explanation=note,
                rule_calculations=details,final_payoffs={p:str(v) for p,v in closed.items()},event_trace=trace,
                formula_event_annotation_agree=True,private_Gold_opened=False)


def main():
    sys.addaudithook(guard)
    OUT.mkdir(parents=True,exist_ok=True)
    freeze = read(PUBLIC/'freeze_manifest.json')
    public_hashes = {}
    for group in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256'):
        public_hashes.update(freeze[group])
    public_hashes['data/benchmark_v1/freeze_manifest.json'] = sha(PUBLIC/'freeze_manifest.json')
    before = {p:sha(ROOT/p) for p in public_hashes}
    if any(before[p]!=h for p,h in public_hashes.items()):
        raise ValueError('Public frozen source mismatch')
    if sha(ROOT/'scripts/build_formal_candidate.py') != freeze['generator_version']:
        raise ValueError('Generator differs from frozen release')
    allrows = rows(PUBLIC/'samples.jsonl'); dev=rows(PUBLIC/'development.jsonl')
    held=rows(PUBLIC/'heldout_test.jsonl'); formal=rows(PUBLIC/'formal_selection.jsonl')
    lookup={r['sample_id']:r for r in allrows}; devmap={r['sample_id']:r for r in dev}
    assert len(allrows)==2419 and len(dev)==376 and len(held)==2043 and len(formal)==1049
    assert not set(devmap)&{r['sample_id'] for r in formal}
    assert all(lookup[r['sample_id']]==r for r in dev+held+formal)
    cohorts={'全量':allrows,'开发':dev,'Heldout':held,'正式选择':formal}
    labels=read(ROOT/'configs/formal_revision_v3/structural_metadata.json')
    prior=read(ROOT/'results/benchmark_final_audit_v05/final_quality_statistics.json')
    assert len(labels)==60
    def diff(r):
        m=labels[r['rule_template_id']]
        return 'base_low' if m['dependency_depth']<=3 and m['payoff_atom_count']<=8 else 'composed_medium' if m['dependency_depth']<=4 else 'composed_high'
    dimensions={f:{c:dict(Counter((diff(r) if f=='difficulty' else r[f]) for r in rs)) for c,rs in cohorts.items()}
                for f in ['game_type','task_type','split','rule_template_id','difficulty']}
    assert dimensions['game_type']['全量']==prior['by_game']
    assert dimensions['task_type']['全量']==prior['by_task']
    assert dimensions['difficulty']['全量']==prior['difficulty_by_record']
    pairs=rows(PUBLIC/'contrast_pairs.jsonl');fids={r['sample_id'] for r in formal}
    dp=[p for p in pairs if p['left'] in devmap and p['right'] in devmap]
    fp=[p for p in pairs if p['left'] in fids and p['right'] in fids]
    assert len(dp)==16 and len(fp)==284 and not any((p['left'] in fids) != (p['right'] in fids) for p in pairs)
    group_summary={c:dict(questions=len(rs),groups=len({r['group_id'] for r in rs}),templates=len({r['rule_template_id'] for r in rs}),
                          core=sum(r['task_type'] in CORE for r in rs),auxiliary=sum(r['task_type'] not in CORE for r in rs)) for c,rs in cohorts.items()}
    selected=[
        'v05-public_goods-v0-s0-identification','v05-trust-v3-s1-identification',
        'v05-public_goods-v0-s1-single','v05-auction-v0-s1-single',
        'v05-trust-v4-s4-combined','v05-dictator-v2-s1-combined',
        'v05-ultimatum-v0-s1-condition','v05-trust-v1-s1-condition',
        'v05-prisoners_dilemma-v2-s0-subject','v05-dictator-v1-s1-subject',
        'v05-auction-v0-s1-binding','v05-trust-v0-s1-binding']
    examples=[dict(sample=devmap[sid],derivation=derive(devmap[sid])) for sid in selected]
    assert Counter(e['sample']['task_type'] for e in examples)=={k:2 for k in TASKS}
    assert {e['sample']['game_type'] for e in examples}==set(GAMES)
    devcontrasts=[]
    for p in dp:
        a,b=devmap[p['left']],devmap[p['right']];aa,bb=derive(a),derive(b)
        relation='equal' if aa['answer']==bb['answer'] else 'different'
        kind=p['perturbation_type'] if p['perturbation_type']!='state_change' else ('state_semantic_invariance' if relation=='equal' else 'state_semantic_change')
        changed=[k for k in set(a['game_state'])|set(b['game_state']) if a['game_state'].get(k)!=b['game_state'].get(k)]
        devcontrasts.append(dict(**p,kind=kind,relation=relation,changed_state_fields=changed,left_answer=aa['answer'],right_answer=bb['answer']))
    template_rows=[]
    for tid,m in labels.items():
        r=next(r for r in allrows if r['rule_template_id']==tid and r['wording_id']=='canonical')
        template_rows.append(dict(template_id=tid,game=r['game_type'],variant=int(tid.rsplit('-v',1)[1]),
            payoff_atoms=m['payoff_atom_count'],helpers=len(r['natural_language_rules'])-m['payoff_atom_count'],
            total_rules=len(r['natural_language_rules']),conditional_rules=m['conditional_rule_count'],depth=m['dependency_depth'],
            interactions=m['interaction_types'],questions=dimensions['rule_template_id']['全量'].get(tid,0),
            development=dimensions['rule_template_id']['开发'].get(tid,0),formal=dimensions['rule_template_id']['正式选择'].get(tid,0)))
    stats=dict(release=freeze['release'],dataset_sha256=sha(PUBLIC/'samples.jsonl'),cohorts=group_summary,
        dimensions=dimensions,templates=template_rows,contrast_public_counts=dict(Counter(p['perturbation_type'] for p in pairs)),
        contrast_kind_counts_from_prior_aggregate=prior['contrast_by_kind'],development_contrast_counts=dict(Counter(p['kind'] for p in devcontrasts)),
        formal_complete_pairs=len(fp),formal_one_sided_pairs=0,Gold_opened=False)
    (OUT/'statistics.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'development_examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2),encoding='utf-8')
    make_statistics(cohorts,dimensions,group_summary,template_rows,labels,prior,pairs,devcontrasts)
    make_examples(examples,devmap,devcontrasts)
    make_overview(cohorts,dimensions,group_summary,freeze)
    after={p:sha(ROOT/p) for p in before}
    assert after==before
    audit=dict(passed=True,requested_documents=NAMES,public_frozen_paths_checked=len(before),frozen_files_changed=0,
        private_Gold_files_opened=0,formal_answers_computed=0,model_or_balance_API_calls=0,
        development_examples=12,two_per_task=True,six_games_represented=True,development_contrast_pairs_recomputed=len(dp),
        dataset_sha256=sha(PUBLIC/'samples.jsonl'),generator_sha256=sha(ROOT/'scripts/build_formal_candidate.py'),
        formal_runner_modified=False,budget_or_authorization_modified=False,statistics_source='actual frozen public records + existing non-answer structural/QA aggregates')
    (OUT/'audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(audit,ensure_ascii=False,indent=2))


def make_statistics(cohorts,dims,groups,templates,labels,prior,pairs,devpairs):
    out=['# Benchmark v1.0 数据集统计表\n\n统计来源为实际冻结JSONL逐行计数。生成代码：`scripts/document_benchmark_v1.py`；机器可读统计：`results/benchmark_documentation_v1/statistics.json`。本表不含模型成绩，不打开私有Gold，不重建数据集。\n']
    out+=['## 1. 总体规模与统计单位\n',table(['集合','题数','状态组ID数','模板ID数','核心题','辅助题'],[[c,g['questions'],g['groups'],g['templates'],g['core'],g['auxiliary']] for c,g in groups.items()])]
    out+=['全量=开发+Heldout；正式选择是Heldout子集，不能与Heldout再相加。420个group_id不是420种独立博弈机制，也不保证420个数值状态互不相同。\n']
    split_names=dict(development='开发集',id_test='同模板状态留出',structural_ood='结算结构留出',counterfactual_rule='罚款触发补偿',compositional_ood='游戏×结算组合留出',paraphrase_test='有限改写/主体重命名')
    difficulty_names=dict(base_low='深度≤3且原子项≤8',composed_medium='非低档且深度≤4',composed_high='其余（深度>4）')
    for field,title,names in [('game_type','六种博弈',GAMES),('task_type','六种任务',TASKS),('split','分区',split_names),('difficulty','结构难度',difficulty_names)]:
        out+=['## '+title+'\n',table(['类别','中文名称' if field in ('game_type','task_type') else '说明项','全量','开发','Heldout','正式选择'],[[k,names[k],*(dims[field][c].get(k,0) for c in cohorts)] for k in names])]
    out+=['## 核心/辅助任务分布\n',table(['类别','定义','全量','开发','Heldout','正式选择'],[
        ['核心','T1+T2+T3',*(sum(r['task_type'] in CORE for r in rs) for rs in cohorts.values())],
        ['辅助','T4+T5+T6',*(sum(r['task_type'] not in CORE for r in rs) for rs in cohorts.values())]])]
    for cohort in ('全量','正式选择'):
        rs=cohorts[cohort]
        out+=['## '+cohort+'：博弈×任务\n',table(['博弈',*TASKS,'合计'],[[game,*(sum(r['game_type']==game and r['task_type']==task for r in rs) for task in TASKS),sum(r['game_type']==game for r in rs)] for game in GAMES])]
    out+=['## 60个模板完整清单\n\n`原子项`为指定单一主体的直接收益项；helper本身不计收益。条件数为有非恒真显式guard的规则数量，不等同于当前触发数或条件谓词出现次数。深度含最终聚合节点、排除原始输入节点。\n',
           table(['模板ID','结算类别','全量题','开发题','正式题','原子项','helper','总规则','条件规则','依赖深度'],[[t['template_id'],POLICIES[t['variant']],t['questions'],t['development'],t['formal'],t['payoff_atoms'],t['helpers'],t['total_rules'],t['conditional_rules'],t['depth']] for t in templates])]
    out+=['## 复杂度边际分布\n\n以下同时给模板数和题数，避免把一个模板的重复状态/任务当独立结构。结构标签来自既有非答案元信息`configs/formal_revision_v3/structural_metadata.json`，总规则数直接从公开规则数组重计。\n']
    tm={t['template_id']:t for t in templates}
    for key,title in [('payoff_atoms','收益原子项数'),('total_rules','全部编号规则数（含helper）'),('conditional_rules','条件规则数'),('depth','规则依赖深度')]:
        values=sorted({t[key] for t in templates})
        out+=['### '+title+'\n',table(['取值','模板数','全量题','开发题','Heldout题','正式题'],[[x,sum(t[key]==x for t in templates),*(sum(tm[r['rule_template_id']][key]==x for r in rs) for rs in cohorts.values())] for x in values])]
    interactions=Counter(i for t in templates for i in t['interactions'])
    out+=['## 交互类型覆盖\n\n多标签覆盖数不可相加当作模板总数；snapshot属于依赖/快照标记，不是外加收益。\n',table(['类型','覆盖模板数','覆盖全量题数','覆盖正式题数'],[[i,interactions[i],sum(i in labels[r['rule_template_id']]['interaction_types'] for r in cohorts['全量']),sum(i in labels[r['rule_template_id']]['interaction_types'] for r in cohorts['正式选择'])] for i in sorted(interactions)])]
    counts=prior['contrast_by_kind'];dc=Counter(p['kind'] for p in devpairs)
    out+=['## 语义对照关系\n\n公开关系文件只给`pair_id/left/right/perturbation_type`，其中状态扰动统一标作state_change，并不公开每条正确变化关系。下表细分类总数引用冻结前既有质检聚合`results/benchmark_final_audit_v05/final_quality_statistics.json`；开发部分仅用开发输入本地重算，正式列按总量减开发得到，没有读取正式Gold或求正式答案。\n',
           table(['细分类','全部关系','仅开发','正式完整关系'],[[k,n,dc[k],n-dc[k]] for k,n in counts.items()]),
           f'共{len(pairs)}条关系；正式284条完整关系、0单侧关系；另16条两端均在开发。关系涉及532道唯一题（开发32、Heldout500），这些是既有题的重叠成员，不是新增532题。开发/正式细分类关系可能共享同一题，关系数不是独立样本数。\n']
    out+=['## 数据质量计数与解释\n',table(['项目','冻结前既有核验结果'],[
        ['规范构建','60模板×6状态×6任务=2160题'],
        ['扩展与去重','2160+144状态扰动题+48查询范围题+72改写/重命名题−5重复题=2419；顺序对照直接连接既有v6/v7题，不另加题'],
        ['最终全量','2419题、420组、60模板、6博弈'],['精确重复公开题',prior['exact_duplicate_questions']],
        ['未预设的group跨分区重叠',prior['split_group_overlap']],['随机合法状态校验','6000次，有放回，非6000种保证唯一状态'],
        ['同游戏模板两两比较','6×C(10,2)=270对，270对已有合法数值差异见证'],
        ['独立人类审核','未完成；多个实现由同一Agent编写'],['正式模型难度验证','本文件不使用运行中的正式模型结果']])]
    out+=['\n难度定义：`dependency_depth<=3且payoff_atom_count<=8`为base_low；其余`depth<=4`为composed_medium；其余为composed_high。该预定分层不是经典博弈难度等级或已证实的认知难度。模板/游戏/规则类型之间相关，不能凭边际表声称因果。\n']
    write(NAMES[2],'\n'.join(out))


def make_examples(examples,devmap,devpairs):
    out=['# Benchmark v1.0 开发集真实样本与逐步计算\n\n以下12条原始字段值取自`data/benchmark_v1/development.jsonl`，六任务各2条、覆盖六种博弈。每节JSON是完整公开记录，未改写题目、状态或规则。标准答案由冻结构建程序仅针对该开发输入重算；没有打开`data/private_gold/`中的任何文件，因此不声称本轮逐字读取了归档Gold。金额使用Fraction精确计算；最终收益在闭式公式、事件账本及规则注释三种实现间核对。\n\n规则ID集合排序仅为展示；评分按冻结集合语义。数值答案沿用构建器的整数/分数字符串表示，可放入冻结终止答案块。helper中间值与记账金额分列语义说明，不把helper当收益原子项。主体/绑定题只需静态阅读，下列额外收益账本是复核材料，不属于该任务必需计算。\n']
    for i,entry in enumerate(examples,1):
        s,d=entry['sample'],entry['derivation']
        out += [f'## {i}. {TASKS[s["task_type"]]}：{GAMES[s["game_type"]]}\n',f'来源ID：`{s["sample_id"]}`。分区：development。\n',
                '### 完整真实公开样本\n',block(s),'### 标准答案\n',block(d['answer']),
                '### 计算与判定过程\n',d['explanation']+'\n',
                table(['编号','内部角色（仅离线解释）','记账主体/helper','条件','成立','有符号金额/中间量'],[[r['rule_id'],r['role'],r['target'] or 'helper',r['condition'],str(r['active']).lower(),r['value']] for r in d['rule_calculations']]),
                '各编号规则公式及代入结果：\n']
        for r in d['rule_calculations']:
            out.append(f'- `{r["rule_id"]}`：`{r["formula"]}`；'+('条件成立' if r['active'] else '条件不成立，按任务契约金额为0')+f'；结果`{r["value"]}`。')
        out.append('\n按主体逐项求和（不计helper、不重复计未生效分支）：\n')
        for who in s['participants']:
            terms=[r for r in d['rule_calculations'] if r['target']==who and r['active']]
            assert sum((F(r['value']) for r in terms),F(0))==F(d['final_payoffs'][who])
            out.append('- '+who+'：'+(' + '.join(r['rule_id']+'('+r['value']+')' for r in terms) if terms else '0')+' = '+d['final_payoffs'][who]+'。')
        out+=['\n独立事件账本：\n',table(['事件来源','主体','金额'],[[e['source'],e['participant'],e['amount']] for e in d['event_trace']]),
              '闭式公式=事件账本=规则注释的最终收益：\n',block(d['final_payoffs'])]
    out+=['## 13. 仅使用开发集的真实语义对照\n\n开发集只有状态扰动和查询范围两类公开操作；其状态扰动又分答案变化和答案不变。顺序语义变化、文本改写和主体重命名的对照端点在Heldout，依本轮限制不展示这些正式样本的答案，也不伪造开发例子。\n']
    chosen={}
    for p in devpairs:
        chosen.setdefault(p['kind'],p)
    for kind,p in chosen.items():
        a,b=devmap[p['left']],devmap[p['right']]
        out += ['### '+kind+'\n',f'真实关系ID：`{p["pair_id"]}`。左端`{p["left"]}`；右端`{p["right"]}`。两端均development。\n',
                '左端问题：'+a['question']+'\n\n右端问题：'+b['question']+'\n',
                '共同完整规则原文：\n',block(a['natural_language_rules']),
                '左端输入状态：\n',block(a['game_state']),'右端输入状态：\n',block(b['game_state']),
                f'变化的状态字段：{p["changed_state_fields"]}；规则文本相同：{a["natural_language_rules"]==b["natural_language_rules"]}。\n',
                '左端标准答案：\n',block(p['left_answer']),'右端标准答案：\n',block(p['right_answer']),
                f'由开发参考计算得到的关系：`{p["relation"]}`。相同答案只说明该查询对本次干预不敏感，不等同于状态没有改变；不同答案也不证明模型已经理解变化原因。\n']
    out+=['## 复核方式\n\n运行`python -X utf8 scripts/document_benchmark_v1.py`（本机Python路径见README）。该脚本显式拒绝打开private_gold、拒绝网络连接、拒绝对开发集以外输入求答案，写入范围仅为这三份说明和results/benchmark_documentation_v1。`development_examples.json`保留同一12条样本、计算结果及事件账本；不会接入正式Prompt或评分配置。\n']
    write(NAMES[1],'\n'.join(out))


def make_overview(cohorts,dims,groups,freeze):
    intro=f'''# Benchmark v1.0 数据集详细介绍

本说明对应实际已冻结的`payoff-benchmark-v1.0`，冻结日期为{freeze['freeze_date']}。所有数量来自当前数据文件，不将历史v0.1—v0.5候选、研究设想或模型响应数混入题量。全量2419题、60个规则组合模板、420个状态组ID；开发376题，Heldout2043题，其中固定正式选择1049题。六种博弈、六种任务和284组完整正式语义对照均已落实为文件。

可用于论文的概述：本研究构建面向经济博弈收益规则理解的参数化评测数据集。在参与者行动已给定的条件下，以自然语言规则、有限状态和明确问题为输入，将收益规则识别、单项记账金额计算与多项收益组合设为核心任务，并用条件判断、收益主体识别和输入变量绑定提供辅助诊断。数据覆盖六类经济博弈及其显式结算扩展，采用精确有理数答案、多个本地参考实现交叉核对、状态组隔离与预先固定的正式评测子集。研究对象是给定规则下的收益推导，不以对战胜率、偏好、公平选择或均衡求解代替规则理解能力。

本文与[完整统计表](benchmark_dataset_statistics.md)、[12条开发集真实样本及推导](benchmark_real_examples.md)配套。统计代码为`../scripts/document_benchmark_v1.py`，原始统计与文档核验在`../results/benchmark_documentation_v1/`。正文不使用正在进行的正式模型表现。

## 1. 实际目录和文件用途

```text
data/benchmark_v1/
  samples.jsonl                 全量2419条公开题
  development.jsonl             376条开发题
  heldout_test.jsonl             2043条Heldout题
  heldout_core.jsonl             Heldout核心1041题
  heldout_diagnostics.jsonl      Heldout辅助1002题
  formal_selection.jsonl        固定正式1049题
  id_test.jsonl                 同模板新状态ID测试
  compositional_ood.jsonl       游戏×结算组合留出
  structural_ood.jsonl          结算结构留出
  counterfactual_rule.jsonl     条件传播结算规则分区
  paraphrase_test.jsonl         有限改写与主体重命名
  contrast_pairs.jsonl          300条公开对照边（不是300道新题）
  answer_protocol_v4.md         冻结终止答案协议
  evaluation_protocol.md       冻结指标与评分定义
  statistical_analysis_plan.md 冻结统计分析方案
  compatibility_receipt.json   冻结前协议兼容性回执
  dataset_card.md               简版数据卡
  environment.json              构建环境
  freeze_manifest.json          版本、种子及冻结哈希
  experiment_config/            发布时的样本/请求/模型/分批/计划快照
data/private_gold/benchmark_v1/
  answers.jsonl                 逐题答案及离线计算证据
  templates.json                完整形式化模板与编号映射
  structural_signatures.json    形式化结构签名
  contrast_gold.jsonl            每条对照的正确关系
  semantic_witnesses.json        模板差异见证
  source_sha256.json             冻结源文件哈希映射
  code_snapshot.zip              冻结代码快照
```

这些JSONL多为同一批题的不同视图，不能把各文件行数相加当规模。private_gold与推理输入隔离；本轮仅列出其已知用途，不打开其中任何文件。`data/formal_candidate_v05/`是保留的构建候选；`data/phase1_development/`及其他旧版开发数据不属于v1.0的额外样本。`configs/formal_a_v4/`及`configs/deepseek_priority_v1/`是当前执行操作层，不另建或删减数据集；原发布模型接入快照与后来官方DeepSeek执行顺序应在实验章节分别说明。

## 2. 六种博弈的实际定义

各游戏的v0基础主干如下；v1/v2及v3—v9是明确列入题面的参数化规则变体，不将所有扩展称经典标准规则。参与者行动已固定。

|游戏及代码|基础机制与收益定义|全量题|开发题|正式题|
|---|---|---:|---:|---:|
'''
    definitions={
        'public_goods':'两人贡献cA、cB，公共池P=(m_num/m_den)(cA+cB)，基础净收益u_i=e_i−c_i+P/2；合法域要求1<m_num/m_den<2。',
        'trust':'A转出sent，B收到m×sent后返还returned；u_A=eA−sent+returned，u_B=eB+m×sent−returned；返还不得超过放大后转入额。',
        'ultimatum':'B的accept行动已给定。接受时u_A=pot−offer、u_B=offer；拒绝时基础收益均0；接受与拒绝分支互斥。',
        'prisoners_dilemma':'给定C/D行动及T>R>P>S；CC=(R,R)，CD=(S,T)，DC=(T,S)，DD=(P,P)。',
        'dictator':'A无条件给B赠予gift，u_A=endowment−gift、u_B=gift；B无需接受，B的0初始资源不另作编号收益项。',
        'auction':'三人单物品拍卖；最高报价获胜，并列按A优先于B优先于C；v0支付第二高报价（含并列最高），胜者收益=自身估值−支付，其他人为0。卖方在评测主体之外。'}
    out=[intro]
    for game,name in GAMES.items():out.append(f'|{name} `{game}`|{definitions[game]}|'+ '|'.join(str(dims['game_type'][c].get(game,0)) for c in ('全量','开发','正式选择'))+'|')
    out+=['''
### 基础v1/v2差异（共18个主干）

|博弈|v1|v2|
|---|---|---|
|公共物品|总贡献≥threshold且本人贡献>0时，本人另得外部bonus|公共池按贡献比例分配；总贡献0时公共分配0，该规则仍适用|
|信任|returned≥threshold且sent>0时，B另得外部bonus|sent>0时，从A扣外部手续费fee，不改变B收到/返还额|
|最后通牒|仅接受时从B另扣fee，允许负收益|接受且offer<minimum时B分配由minimum替代；拒绝时给outsideA/outsideB；A仍保留pot−offer|
|囚徒困境|双方均C时各得外部合作bonus|每名选D者各扣fine|
|独裁者|gift≥threshold时B另得外部bonus|B另得(m−1)gift配捐，使其总接收为m×gift，A仍只付gift|
|拍卖|第一价格：胜者支付自己的报价|全支付：每人支付自己的报价，只有胜者获得物品价值|

具体自然语言规则以样本原文为准。尤其v1公共物品的“本人贡献>0”、信任的“sent>0”和v2最后通牒的“保底替代而非相加”均在真实规则中，不能只按经典博弈常识推算。

## 3. 六种任务的操作性定义

|任务|输入问题及标准输出|判定边界|全量题|开发题|正式题|
|---|---|---|---:|---:|---:|
''']
    taskdefs={
        'identification':('给定目标主体，输出最终生效且直接记账的规则ID集合','排除helper、别人规则、未触发/被覆盖项；无条件0额项仍选'),
        'single':('输出指定编号规则的有符号记账金额','不问最终净收益；扣减为负；未触发或被覆盖=0'),
        'combined':('输出全部评测主体到最终净收益的完整映射','须同时处理资源、成本、分支、覆盖及结算；不能漏主体'),
        'condition':('判断题面明确命题，输出JSON布尔值','是指定条件诊断，不代表检查了全部规则条件'),
        'subject':('输出指定编号规则的记账主体字符串','问静态主体归属，不问此刻是否触发'),
        'binding':('读取指定输入字段，输出精确数值','直接字段读取诊断，不做收益运算')}
    for task,name in TASKS.items():out.append('|'+name+' `'+task+'`|'+taskdefs[task][0]+'|'+taskdefs[task][1]+'|'+ '|'.join(str(dims['task_type'][c][task]) for c in ('全量','开发','正式选择'))+'|')
    out+=['''
T1/T2/T3为核心任务；T4/T5/T6为辅助诊断。全量核心1231、辅助1188；开发核心190、辅助186；Heldout核心1041、辅助1002；正式核心580、辅助469。核心三任务等权宏平均是主要语义指标，不能让较容易的主体/字段读取题掩盖组合推理表现。依赖预测、公式生成没有作为第七/第八项正式任务发布。

## 4. 60个模板的组织与收益交互

模板由6博弈×10变体组成。v0—v2共18个基础主干；v3—v9共42个结算扩展模板。后者继承下表指定基础版本，先按基础条款形成固定快照b_i，再执行结算；快照不因结算结果回流而重算。v0—v2之间的变动依游戏而异，上表已逐项列出。

|变体|每类模板数|继承主干|代表性结算结构|
|---|---:|---|---|
|v0|6|各游戏基础机制|按已给行动计算基础收益|
|v1|6|各游戏显式变体一|条件奖励/手续费/第一价格等|
|v2|6|各游戏显式变体二|比例分配/保底/罚款/配捐/全支付等|
|v3|6|v0|若b_A≥阈值，t=min(cap,max(b_A,0))，A扣t、B加t|
|v4|6|v1|S={i:b_i<阈值}；S非空才按max(b_i,0)征税，税池均分给S；S空时不征税不分配|
|v5|6|v2|若b_i<保底，则全部基础项被保底金额整体替代；不能再把原项累加|
|v6|6|v0|先对max(b_i,0)征税，再加免税补助g|
|v7|6|v0|先加补助g，再对max(b_i+g,0)征税|
|v8|6|v1|外部给i匹配其他主体正快照均值×比例，不从其他主体扣款|
|v9|6|v2|b_A低于阈值时向外部交罚款；实际罚款>0才触发B的有上限外部补偿|

60个模板逐项题数、规则原子数、helper数、条件数和深度见统计文档完整清单。60是“规则组合模板数”，不能称60种独立经济博弈，也不称60个独立函数类。冻结前同游戏270对模板均找到合法输入差异见证，结论仅为所比较模板在其共同合法域中有不同收益实例。

### 收益规则与关系类型

|标签|含义及实际用途|
|---|---|
|additive|资源、无条件补助等加性记账项|
|subtractive|成本、手续费、罚款、税款等有符号扣减|
|conditional_additive|满足条件才记的奖励或物品价值|
|transfer|主体间直接转出/转入，方向必须绑定正确|
|multiplicative_transfer|信任放大转入、独裁者配捐等乘性结构|
|redistribution|公共分配或税池再分配|
|mutual_exclusion|接受/拒绝、矩阵行动分支等互斥项|
|override|保底替代旧收益项，旧项被抑制|
|snapshot|固定基础净收益的中间快照，不直接记账|
|order_sensitive|先税后补助与先补助后税对计税基数不同|
|cross_agent_coupling|本主体收益读取其他主体快照|
|conditional_activation|上游条件控制罚款是否产生|
|conditional_propagation|实际罚款继续控制下游补偿|

helper另用于池、胜者、价格、转移金额、接收者人数等中间量。一个模板可有多个交互标签，模板覆盖数不可相加。依赖边来自公式和guard的读变量，含最终聚合节点；跨主体边是输入所有权与快照传递的保守语法分析，代数抵消或不可达条件可能过近似，不能称精确功能依赖证明。只有局部直接转移/再分配满足参与者内守恒；外部补助、税收、罚款、保底不默认全局守恒。

## 5. 实际JSON字段与公开输入边界

v1.0每条公开题实际含以下17个顶层字段；没有公开answer字段。

|字段|实际含义|
|---|---|
|sample_id|唯一题ID；保留v05构建血统前缀，不代表发布版本未冻结|
|group_id|同一规则/状态实例的任务组；变体组可另建关联ID|
|contrast_family_id|关联规则家族标识，用于组织对照；不是独立题数|
|game_type|六种博弈代码|
|rule_template_id|60种组合模板ID之一|
|task_type|六任务代码之一|
|dataset_version|固定为payoff-benchmark-v1.0|
|generation_source_version|构建来源payoff-benchmark-v0.5-candidate|
|generation_seed|实际种子20261215；数值种子不是生成日期|
|split|development/id_test/compositional_ood/structural_ood/counterfactual_rule/paraphrase_test|
|wording_id|canonical/paraphrase/rename等公开文本版本|
|natural_language_rules|规则数组；每项只有rule_id和中文text，规则ID随机化、文本顺序打乱|
|participants|评测主体列表，通常A/B，拍卖另有C；重命名版本使用X/Y/Z|
|game_state|资源、行动、参数的键值映射；包含整数、布尔或C/D行动字符串|
|question|本条具体查询，限定目标主体、规则或字段|
|answer_format|任务对应的预期类型说明；组合任务为全主体映射|
|public_constraints|合法域、精确分数、快照/顺序与计账范围等公开契约|

正式Prompt仅使用`natural_language_rules/participants/game_state/question/answer_format/public_constraints`六字段白名单。样本ID、split、模板、复杂度及私有公式/答案不进入模型输入。Prompt会把answer_format转换为相应类型约束，并要求一次终止答案块：

```text
<<<ANSWER>>>
单个符合类型的JSON值
<<<END>>>
```

T1为唯一规则ID数组，T2/T6为精确数值或分数字符串，T3为全主体数值映射，T4为布尔，T5为主体JSON字符串。分步提示只在答案块前要求简短规则、条件、绑定及计算说明。冻结解析器对预先声明的整段JSON形式作有限恢复；协议合规PC、可提取性、语义准确率SAA和严格E2E分别报告，不临时修补错误输出。

### game_state常见字段

|作用域|字段及含义|
|---|---|
|公共物品|eA/eB初始资源；cA/cB贡献；m_num/m_den放大比例；threshold/bonus奖励阈值和金额|
|信任|eA/eB资源；sent转出；m倍数；returned返还；threshold/bonus奖励；fee手续费|
|最后通牒|pot总额；offer分配给B；accept已给接受行动；fee费用；outsideA/outsideB拒绝收益；minimum接受保底|
|囚徒困境|aA/aB为C或D；T/R/P/S矩阵收益；bonus合作奖励或fine背叛罚款|
|独裁者|endowment初始资源；gift赠予；threshold/bonus补贴；m配捐倍数|
|拍卖|bidA/bidB/bidC报价；valueA/valueB/valueC自身估值|
|结算扩展|settle_threshold阈值；transfer_cap上限；tax_num/tax_den税率；settle_minimum整体保底；settle_grant补助；match_num/match_den匹配比例；settle_fee罚款|

具体字段按模板启用，不是每题都有全部字段。有限非负整数域受校验；accept是真布尔，不能当整数1/0；净收益允许负数。所有分母须合法，运算不舍入。

## 6. 生成与标准答案机制

实际构建入口为`scripts/build_formal_candidate.py`，其规则定义继承`scripts/phase1_v04_templates.py`、`src/phase1_games.py`和`scripts/phase1_oracle.py`。本轮只导入其纯函数对开发样本求值，不运行build/main，不生成新数据。

1. 手工规定六种基础博弈合法域和三种主干，再构造七类结算扩展，形成60模板。
2. 每模板列6个规范状态，覆盖零值、阈值/行动、接受拒绝或拍卖并列等情况；按模板/状态选取目标主体、单项规则和输入字段，生成六任务。
3. 用种子20261215随机分配不含语义提示的规则ID并打乱规则文本；v6/v7受控比较保持ID/排列/状态，改变计税语义。
4. 构造单字段状态扰动、查询范围控制、顺序语义控制、有限文本改写及主体重命名，检查合法域并建立成对关系。
5. 发现与已有公开题完全相同时复用已有题ID、重定向关系端点，拒绝跨开发/测试重复；最终2419题、300关系。
6. 用三个本地参考实现交叉核对：闭式收益公式不调用规则表达式执行器；独立事件账本通过转入、扣减、替代操作结算；受限表达式注释程序逐规则计算条件/金额并聚合。T1从单主体生效原子表取ID；T2从该条规则取金额；T4取指定条件；T5由原文主体标注；T6直接索引公开字段。
7. 经数据质量、冻结评分与真实开发协议门后，由`scripts/release_benchmark_v1.py`复制发布数据、私有答案及代码快照并记录哈希。冻结后不重建或覆盖。

“独立”指公式与事件实现的计算路径不同，不代表作者团队独立。三套实现和中文规则由同一Agent编写，仍可能有共同误解；主体/字段标签也不是三个完全独立语义系统。6000随机合法状态、固定状态与对照检查是有限测试，不是整个合法域的形式化证明。

题量可精确分解为：2160规范题+144单字段状态扰动题+48查询范围控制题+72改写/主体重命名题−5条完全重复构建项=2419题。36条顺序关系连接既有v6/v7题，不增加题数。去重后最后通牒399题，其余五类各404题；最终重复公开题为0。构建过程去掉5个重复项与最终仍有5个重复项是不同概念。

```mermaid
flowchart LR
    A[六类博弈与合法域] --> B[60组合模板与360规范状态组]
    B --> C[六任务与受控变体]
    C --> D[开发隔离与对照重定向去重]
    D --> E[多实现答案核验及质量检查]
    E --> F[v1.0冻结与固定1049题]
```

## 7. 数据划分与正式1049题组成

|分区|实际构造原则|解释边界|
|---|---|---|
|development|v0/v1/v2各模板前两个规范状态；另公共物品/信任的v3/v4全部规范状态及其同分区变体|允许协议开发与本轮示例，不代表公开训练大模型参数|
|id_test|v0/v1/v2其余规范状态及关联控制样本|规则模板与开发共享，变化是行动/数值实例；不是未见模板|
|compositional_ood|其余四博弈的v3/v4及其关联样本|开发见过游戏主干和公共物品/信任上的结算结构，留出游戏×结算组合|
|structural_ood|六博弈的v5/v6/v7/v8及关联样本|整体保底、顺序、快照匹配结构留出；多因素一起变化，不是单一因果干预|
|counterfactual_rule|六博弈v9及关联样本|具体为罚款触发外部补偿结算；不是所有状态反事实对照的总称|
|paraphrase_test|六博弈v1的ID锚点作有限改写和主体重命名|与ID端点共享潜在状态是有意配对，不称未见结构或完全独立样本|

开发376题/64组；Heldout2043题/356组。正式选择程序`scripts/prepare_formal_experiment.py`只看公开数据：每个可评估模板选按group_id排序的首组与倒数第二组，再补齐所有非开发对照关系的两端，按sample_id固定排序。未依据Gold、模型成绩或错误率抽样。完整正式集覆盖56模板；4个只在开发出现的模板为public_goods-v3/v4及trust-v3/v4。

1049题的逐任务、逐游戏、逐分区和交叉组成见统计文档；正式核心580+辅助469，完整关系284、单侧0。不是对2043 Heldout简单随机抽样，也不能把1049×两提示说成2098道独立题。完整A四模型各用同一1049题，Qwen/DeepSeek两提示、GLM/Kimi Direct，共6294份响应；当前执行顺序和模型响应进度不改变这些数据统计。

## 8. 难度、复杂度与ID/OOD含义

收益原子项按“一个具名经济记账项×一个接收主体”计数，helper不计；全部编号规则数=原子项+helper。条件规则数统计非恒真显式guard，不等于嵌套条件比较次数，也不等于当前激活项数。依赖深度为不含原始输入节点、以最终聚合节点结束的最长规则节点路径，根规则深度1。

操作性难度：深度≤3且原子项≤8为base_low（972题）；其余深度≤4为composed_medium（1041题）；其余为composed_high（406题）。深度在2—6之间，不用模型正确率反推这些标签。它们用于结构关联分层，不是标准经济学难度，也不能单靠规则数量确定困难来源。

ID/OOD全部相对本项目开发分布；六博弈均在开发出现，没有跨博弈家族OOD。模型可能预训练见过经典机制，不能声称“预训练未见”或无污染。多任务共享规则/状态，多模板共享游戏主干；统计应考虑模板聚类与六博弈家族相关性。

## 9. 语义对照的定义、分类与使用

语义对照是在一个受控因素变化后比较两道已存在题的答案/输出关系。correct两端、是否按预定关系变化、以及“两端都错但关系一致”必须区分；只报告一致率会把相同错误当成良好理解。

|类别|全量关系|正式完整关系|操作|
|---|---:|---:|---|
|state_semantic_change|74|见统计表|只改一个合法状态字段，所查询答案实际变化|
|state_semantic_invariance|70|见统计表|只改一个状态字段，该查询答案应不变|
|query_scope_change|48|44|保持规则/状态，换目标主体或被查询规则|
|rule_order_semantic_change|36|36|保持ID/排列/状态，改变先税后补助与先补助后税的计税基数语义|
|text_invariance|36|36|有限同义替换并重排规则列表，收益语义不变|
|rename_equivariance|36|36|A/B/C一致重命名为X/Y/Z，主体相关输出随映射等变|

state两类正式合计132；全部正式284关系，另16仅开发。总细分类数引用冻结前非答案质检聚合；本轮没有读取正式对照Gold。公共文件把两种状态细类合并为state_change，不向推理公开正确关系。实际开发例子见样本文档末节，包含答案变化、答案不变和查询范围变化。开发没有后三种关系的可展示例子，不能为了凑示例把正式Gold提前读出。state_semantic_change等是离线结果关系标签，不是向模型提供的任务提示。

## 10. 数据质量机制和已知局限

已有质量核验覆盖：唯一ID、六任务类型与答案形状、合法行动/参数、精确有理数、公式/事件/注释一致、显式原子触发与金额、候选逐题评分器自一致、300条对照正确关系、精确公开题去重、分组划分隔离、非开发题与旧付费输入重用检查、同游戏模板合法差异见证和发布哈希。冻结清单并集44条路径，覆盖数据、Prompt、协议/评分、配置与私有证据。新文档仅对可读公开冻结文件作前后哈希核验，不更动任何冻结文件。

需在论文披露：数据为规则化合成而非真实参与者行为；只有六家族/有限状态和有限措辞；60模板共享主干；辅助主体/字段题可能词面可解；ID模板共享先验；组合题输出宽度及参与者数与复杂度混杂；不同关系共享题；结构/组合OOD多因素变化；无跨游戏OOD；无独立人类审核；未知预训练污染；闭式与事件仍可能同源偏差。正确最终答案不能证明解释每步正确；错误数值不能直接归因为算术、公式、执行顺序或依赖错误。

冻结前曾澄清税池helper“只计算池，不再次扣税”的表述；归档记录说明Gold/ID/状态/划分未改。旧协议开发失败结果保留，后续终止协议通过工程门才发布；工程协议通过不等同于模型能力优秀。本次统计不重做兼容验证，不调整冻结评分或正在运行实验。许可/对外发布条款仍须由数据所有者决定，不能从本地存在推定为已公开授权数据集。

## 11. 与相关基准的可核验区别

以下比较聚焦任务定位和数据形式，不宣称本数据集首次实现规则识别、依赖图、自动答案或对照评测。外部文献核验时间2026-12-14；RuleArena与LogicGame查看论文正文任务定义，GLEE查看v3摘要，GTBench查看正文任务环境概述，GAMEBoT查看摘要。未运行其代码，不对未核验的附录或规模作推断。

|基准|原作关注点|与本项目的具体关系|
|---|---|---|
|[RuleArena（ACL 2025）](https://aclanthology.org/2025.acl-long.27/)|航空行李收费、NBA交易、税务等真实规则应用与数值计算|规则应用和数学计算已有直接近邻；本项目换为显式经济收益结算，并按主体记账项分出识别、单项与组合任务。数据更规则化，不能声称更真实或全面优于RuleArena|
|[LogicGame（Findings ACL 2025）](https://aclanthology.org/2025.findings-acl.77/)|按给定规则进行执行或规划，含确定性中间步骤验证|共享“规则+初始状态+自动校验”思路；本项目集中给定行动后的跨主体收益，不包含一般目标规划，六任务是领域诊断设计|
|[GLEE v3](https://arxiv.org/abs/2410.05254v3)|双人顺序语言博弈中的交互表现、个体收益、效率与公平|经济博弈相邻，但主要测交互行为；本项目固定行动计算收益，不从准确率推断理性、公平或谈判能力|
|[GTBench（NeurIPS 2024）](https://papers.neurips.cc/paper_files/paper/2024/file/3191170938b6102e5c203b036b7c16dd-Paper-Conference.pdf)|棋/牌等竞争环境、模型对战与策略推理|与本项目都用游戏，测量对象不同；此处不靠胜率或均衡性质评价收益规则理解|
|[GAMEBoT（ACL 2025）](https://aclanthology.org/2025.acl-long.378/)|游戏推理模块化子问题、程序生成中间标准答案及行动质量|“子任务分解+程序Gold”已有先例；本项目的候选贡献是明确收益原子契约、结算组合覆盖和冻结对照证据，仍须真实实验支持其研究价值|

开题/论文建议表述：“本研究面向给定行动下的经济博弈收益规则推导，提供具备明确原子记账语义、核心/辅助任务分解和受控对照的数据集及评测流程。”避免写成“首次用经济博弈评测LLM”“60种独立博弈”“证明模型内部推理正确”或“完全消除数据污染”。本数据集说明不构成完整四模型研究验收。
''']
    write(NAMES[0],'\n'.join(out))


if __name__=='__main__':
    main()
