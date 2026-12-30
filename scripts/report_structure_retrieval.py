"""Evidence reports for offline structure retrieval; never invokes a model."""
import json,sys,re,statistics
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_structure_retrieval import OUT,PILOT,BANK,jl,read,sha,dump,lines,md,digest
from src.structure_retrieval import PATTERNS
from src.fewshot_retrieval import public_question,present

# LLM-assisted observable-text review. This is neither human annotation nor
# a causal claim about internal model reasoning. Unknown remains explicit.
NOTES={
('public_goods','g00'):['排除列明初始资源；B奖励2误记3，终答3.75/3.75。','将示例14/16作为目标终答，反复用示例否定目标数值。','终答117.75/120.75正确；不据此证明所有思考句正确。'],
('public_goods','g01'):['用倍率3/2的一半3/4代替公共池9的一半；中间量到分配项的绑定错误。','将“不直接计入pool”扩大为忽略公共分配收益项，输出120/124。','反复说目标计算与“答案14”矛盾，最终复制示例14/16。'],
('trust','g00'):['终答132/134正确。','终答132/134正确，过程中反复怀疑转出成本；正确终答不等于过程无错。','已得到132/134候选，仍以示例13/13覆盖目标终答；可观察上下文混用。'],
('trust','g01'):['已指出B奖励2，最终132+12-6=138，遗漏奖励。','遗漏A返还6；写132-6+12+2=138，存在可见算术错误。','终答140/140正确，但引用示例规则编号；过程对齐仍有风险。'],
('ultimatum','g00'):['终答145/-1正确。','将pot-offer写为148+3=151；可见操作符理解/执行分歧。','将目标offer=3写成0（示例offer=0），计算148/-4；支持数值混用现象，内部因果Unknown。'],
('ultimatum','g01'):['终答0/0正确，但过程反复考虑错误152候选。','终答0/0正确；接受费随accept=false不触发。','终答0/0正确，仍以示例和目标的不同数值反复怀疑规则。'],
('prisoners_dilemma','g00'):['混淆T/S数值并将只在C/C触发的bonus用于D/C。','明确写T对应S=154，S对应T=159；变量数值绑定交叉。','先排除bonus又把矩阵规则误述为额外奖励，A=159+2=161。'],
('prisoners_dilemma','g01'):['终答162/162正确，过程曾提出B=164/166候选。','把B的P=162绑定成T=166。','将C/C奖励误改为D/D，且把P=162当166，B=168。'],
('dictator','g00'):['终答179/5正确。','终答179/5正确；疑虑赠送项是否适用但未改错最终数值。','终答179/5正确；未观察到终答数值迁移。'],
('dictator','g01'):['终答185/6正确，思考曾误述输出为数组；实际终答协议有效。','终答185/6正确；过程反复考虑双扣gift但终答未双扣。','终答185/6正确；未观察到终答数值迁移。'],
('auction','g00'):['正确识别B获胜，却把未获胜A/C估值当无条件资源计入。','继续将未获胜A/C估值计入，并在过程引用示例第二价规则。','继续将未获胜A/C估值计入，三方法同错不是简单算术错误。'],
('auction','g01'):['正确识别C获胜，却保留未获胜A/B估值。','终答0/0/195正确，过程仍引用示例第二价条款。','已识别bidC最高，仍按同价优先顺序选A；优先级适用范围错误。'],
}
LABELS={
('public_goods','g00'):[['accounting_scope','input_binding'],['example_answer_mixing'],[]],
('public_goods','g01'):[['intermediate_binding'],['accounting_scope'],['example_answer_mixing']],
('trust','g00'):[[],[],['example_answer_mixing']],
('trust','g01'):[['omitted_term'],['omitted_term','numerical_execution'],[]],
('ultimatum','g00'):[[],['operator_mismatch'],['example_value_mixing']],
('ultimatum','g01'):[[],[],[]],
('prisoners_dilemma','g00'):[['input_binding','condition_scope'],['input_binding'],['condition_scope','rule_alignment']],
('prisoners_dilemma','g01'):[[],['input_binding'],['input_binding','condition_scope']],
('dictator','g00'):[[],[],[]],('dictator','g01'):[[],[],[]],
('auction','g00'):[['condition_scope','accounting_scope']]*3,
('auction','g01'):[['condition_scope','accounting_scope'],[],['priority_scope']],
}

def t3():
    targets={r['sample_id']:r for r in jl(PILOT/'public_targets.jsonl')};scores=read(PILOT/'scored_rows.json')
    retrieval={r['sample_id']:r for r in jl(OUT/'retrieval_all132.jsonl')};bank={r['example_id']:r for r in jl(BANK)}
    table=[];packet=[];review=[]
    for sid,s in targets.items():
        if s['task_type']!='combined':continue
        key=(s['game_type'],s['group_id'].rsplit('-',1)[1]);rs={r['method']:r for r in scores if r['sample_id']==sid}
        correct={m:rs[m]['correct'] for m in ('P0','P1','P2')}
        transition={ (False,True):'repair',(True,False):'regression',(True,True):'stable_correct',(False,False):'stable_error'}[correct['P0'],correct['P2']]
        raws={m:read(ROOT/rs[m]['raw_path']) for m in rs};actual=raws['P2']['example_ids']
        proposed=[r['example_id'] for r in retrieval[sid]['selections']['F3']]
        same=set(actual)==set(proposed)
        # Semantic scope judgment independent of similarity scores, nonblind.
        match='相同示例，结构匹配不变' if same else 'Unknown：F3引入sent>0时向A收费的v2示例，目标是returned阈值且sent>0时给B奖励；条件结构接近但收益主体及方向不匹配'
        item=dict(sample_id=sid,game_type=s['game_type'],target_public=public_question(s),key_rule_structure=retrieval[sid]['features'],actual_F2_ids=actual,F3_ids=proposed,correct=correct,transition=transition,semantic_matching_judgment=match,F3_can_repair_original_error='Unknown; no new inference',review_type='LLM_ASSISTED_NONBLIND',methods=[])
        for i,m in enumerate(('P0','P1','P2')):
            raw=raws[m];msg=raw['response']['message'];labels=LABELS[key][i]
            row=dict(method=m,correct=correct[m],primary_observable_type=labels[0] if labels else ('no_final_answer_error' if correct[m] else 'Unknown'),secondary=labels[1:],note=NOTES[key][i],example_value_subject_rule_answer_migration='SUPPORTED_OBSERVABLE_MIXING' if any('mixing' in x for x in labels) else 'Unknown (not excluded)',internal_causal_root='Unknown',raw_path=rs[m]['raw_path'],raw_sha256=sha(ROOT/rs[m]['raw_path']),final=msg['content'],thinking=msg.get('thinking',''))
            item['methods'].append({k:v for k,v in row.items() if k!='thinking'})
            packet.append(dict(sample_id=sid,**row))
        table.append(item)
        review.append(dict(sample_id=sid,verdict='tie_identical_examples' if same else 'Unknown',note=match,review_type='LLM_ASSISTED_NONBLIND',independent_human=False))
    lines('t3_all12_analysis.jsonl',table);lines('t3_full36_response_evidence.jsonl',packet);lines('t3_matching_semantic_review.jsonl',review)
    head='# 全部12道T3逐题审查\n\nLLM辅助、非盲、非独立人工；可观察文本分歧与内部因果分开。完整36份Thinking和终答保存在t3_full36_response_evidence.jsonl，不改原评分。能力需求标签与本文件错误观察标签不是同一体系。\n\n'
    for r in table:
        head+=f"## {r['sample_id']}\n\nP0/P1/P2：{r['correct']}；P0→P2：{r['transition']}。\n\n实际示例：{r['actual_F2_ids']}。F3：{r['F3_ids']}。{r['semantic_matching_judgment']}。\n\n"
        for x in r['methods']:head+=f"- {x['method']}：{x['note']} 观察标签：{x['primary_observable_type']}；迁移：{x['example_value_subject_rule_answer_migration']}。原始证据：{x['raw_path']}（SHA256 {x['raw_sha256']}）。\n"
        head+='\nF3是否修复：Unknown，须新推理对照；正确样本的干扰风险已同样记录。\n\n'
    counts=Counter(x['transition'] for x in table)
    head+=f'配对计数：{dict(counts)}。P0的6/12到P2的5/12由修复与退化共同组成。新增可观察例包括公共物品g01的P2示例终答复制、最后通牒g00的offer混用。正确终答也伴随示例规则编号混用、重复怀疑或曾提出错误候选，不能把正确对照排除在过程审查外。\n'
    md('t3_all12_error_and_matching_report.md',head);return counts

def main():
    counts=t3();bank=jl(OUT/'example_bank_structure_v1.jsonl');rs=jl(OUT/'retrieval_all132.jsonl');stats=read(OUT/'retrieval_comparison_summary.json');budget=read(OUT/'budget_and_time.json');iso=read(OUT/'data_isolation_audit.json')
    definitions='# 标签体系及逐条修改审计\n\n108条独立版本仅更改rule_features、skill_tags、public_rule_features并新增retrieval_metadata；题面、ID、顺序、推理、答案、旧verification与来源均保留。原V2.1 SHA256：'+sha(BANK)+'。旧verification描述历史验证，新标签语义状态以retrieval_metadata为准。\n\n规则结构是公开文本可见运算，不是博弈名称。present是规则文本出现；required是题型相关的潜在需求，actual_active_branch/actual_override_activation及单项传递依赖保留Unknown。不能声称required已精确刻画当前状态的实际执行路径。输入数值不用于计算触发真值。\n\n'
    definitions+='|结构标签|公开文本判据（正则）|命中示例|\n|---|---|---|\n'
    for tag,pat in PATTERNS.items():
        examples=[e['example_id'] for e in bank if tag in e['rule_features']]
        definitions+=f"|{tag}|`{pat.replace('|',' / ')}`|{', '.join(examples[:2]) or '本库无可靠命中；保持空'}|\n"
    definitions+='\n能力判据：规则理解与主体/编号对齐用于三任务；条件判断仅在题型相关规则含条件/互斥/阈值/平局线索时添加；输入绑定与数值执行用于T2/T3；中间状态仅在T2/T3所需候选规则有依赖线索时添加；多规则组合仅用于T3。它们是需求推断，不是模型出错记录。multi_subject_total由公开多主体与T3共同确定，证据为participants和question。\n\n逐条旧/新标签与原文字符位置见label_change_audit.jsonl。否定覆盖泛词不再算覆盖；明确“本条覆盖”“由minimum替代offer”算覆盖；叠加、互斥、覆盖可同时出现在不同条款，不能合成一个标签。抽取仍可能漏掉隐含互斥、跨条款逻辑、主体改名后的行为组合；Unknown不等于结构不存在。标签属于可解释候选元数据，尚未独立人工验证。\n'
    md('label_taxonomy_and_change_audit.md',definitions)
    md('algorithm_design.md','''# F3离线算法设计

F2保留原字符2/3-gram、sublinear TF-IDF、候选库拟合IDF和余弦公式；状态数值、随机规则编号按旧方案遮蔽，字段名仍保留。新的F3替换旧试验性F3，alpha固定0.5，无参数搜索，不使用能力权重、覆盖优化或反思。

Sim_structure为present:/required:两类特征集合的Jaccard。F3=0.5*cosine+0.5*Jaccard。候选库108条，公开task_type过滤，固定两条，分数降序、example_id升序破平局。36组在每任务各一条，故两条不同ID也不同状态组。F1按种子20261222加公开题面哈希确定随机顺序。所有方法候选池、渲染格式与上下文帽相同。

公开提取器只接受六个白名单题面键，selector候选只允许example_id/task_type/question。答案、claims、参考轨迹、生成器模板及历史正确率不能进入API；字段值只携带、不得求值。没有任何目标答案生成。目标编号仅用于题面明确问某编号的单项范围。game_type不进入结构特征。

无可识别结构时F3回退TF-IDF并记录；候选不足两条抛错弃权；结构匹配错误由独立语义审查留Unknown，禁止Gold补标签。每个入选结果记录三分数和原因。候选示例长度已有V2.1真实GGUF缓存，单条最大1393；两个示例按2832保守预留，但目标完整输入实际Token尚未新测。统一输入帽7936，输出8192，余量256，满足16384；超帽必须在执行前拒绝，不能静默截断或只给一条示例。当前无执行器，全部任务禁用。

11项测试覆盖表述变体、数值/一般主体名变换、条件变化、叠加/互斥/覆盖区别、次序存在识别、跨博弈共同结构、否定误报、白名单、缺失回退、短池与确定性。测试不证明任意释义等价；“先税再补助”与“先补助再税”均会命中stage_order，细粒度次序区别尚不能识别，是已知关键漏判。未使用模型输出调整alpha。
''')
    changes={p:(v['changed'],v['total']) for p,v in stats.items()}
    report=f'''# F2/F3离线检索比较

集合变化：原36题{changes['pilot36'][0]}/36；新96题{changes['development96'][0]}/96。完整顺序和逐例text/structure/score见retrieval_all132.jsonl。集合变化不是匹配改善。

独立于F3分数的语义审查标准：先看任务直接收益范围，再逐项比较条件的变量及逻辑方向、初始资源/成本是否单次计账、叠加/互斥/覆盖关系、优先级只在何种条件适用、中间量与收益项的数据流。每维以目标和示例原文为证据，给匹配/部分/不匹配/Unknown；两示例成对比较。改善要求至少一维明确更合适且无关键维退化，退化反之，其余为混合/Unknown。绝不使用hybrid/Jaccard作为人工裁决依据。

全部132条有隐藏算法和分数的A/B公开题面审查包；映射另存review_mapping_separate.jsonl。包保留ID故并非完全盲；本轮作者已知道方法，不能称盲评或独立人工。全部独立人工状态PENDING。

12道T3完成LLM辅助非盲评阅：10道示例完全相同（比较持平），2道信任题更换示例但语义优劣Unknown。暂未确认纯改善或纯退化。其余120道未完成独立语义裁决，不填成持平或改善。对新96题不能报告匹配优越率。

反例：信任目标returned>=threshold且sent>0向B奖励，F3选sent>0向A收费的v2。通用条件标签相近，却不保证条件变量、收益主体及方向匹配；不能简单称改善。拍卖题表面相似的第二价示例对应第一价目标，支付机制不同，粗ranking/tie标签不足。跨博弈共同结构正例仅由fixture展示：贡献阈值/返还阈值均是条件外部奖励，不能据此宣称实际语义检索已成功。

新增面板包含复杂结算，库中覆盖较少，混合或错误结构匹配风险实际保留。正式准确率、是否修复历史错误均Unknown；本轮不调用模型。
'''
    md('f2_f3_offline_comparison_report.md',report)
    md('data_isolation_report.md',f'''# 新96题开发面板隔离审计

六博弈各T1=4/T2=4/T3=8；48状态组、48生成器模板，T3每组一条，T1/T2在偶/奇组交错分配。参考通过闭式、事件账本、注释表达式三路终值一致，单项/识别答案由确定性条目生成；三路共享题面/生成器，不等于独立自然语言语义验证。

公开历史清单重合：{iso['overlap']}。新ID/组及新数值状态不能当成新结构；全部模板复用原生成器。历史公开开发清单中有{iso['overlap']['rule_template_id']}题模板ID重合，其他模板也来自历史公开生成器，绝不称未见语义家族。规则文本Jaccard逐题保存，审计不把数字变化当隔离。只扫描data_isolation_audit.json所列公开清单，未证明所有外部/未登记运行都未见过。

新状态按固定游戏/variant/索引和固定delta生成，不按历史正确率筛选。v1/v2及v4—v9覆盖行为分支、覆盖、税收再分配、先税后补/先补后税、同伴配捐和条件传播；每模板仅一状态，不能宣称覆盖每个分支真值。新增参数主要改变初始资源/估值，部分结算触发覆盖不均；新96题仍是探索性开发集。

offline_reference/gold.jsonl在独立--generate进程生成；selector主进程不读取它。公开检索与冻结payload都没有目标参考答案。人工诊断读取的是既有36题评分而非新96题答案。未读取任何private_gold文件；历史2419曝光保留。正式测试集未打开或构建。
''')
    md('f0_f3_frozen_experiment_plan.md','''# F0—F3冻结实验方案（384调用禁用）

96题共享F0原Direct+Thinking无示例；F1同任务随机两条带推理示例；F2原TF-IDF两条；F3固定0.5融合两条。示例均来自本轮元数据新库，渲染题面/推理/答案与V2.1逐字一致。实际选择、F1种子、目标顺序和四行平衡方法顺序已封存。模型digest/模板/采样/Thinking/输出协议和score_one沿用原预实验，不因新结果调参。

主要方法比较F3−F2；主要终点Core Macro=(T1 acc+T2 acc+T3 acc)/3；T3为关键次要终点。Overall按96题计，因T3占一半不能代替Core。额外报告F2−F0、F1−F0、F2−F1及任务/博弈、修复/退化、协议率、输入/联合输出Token、Thinking字符与耗时。单独Thinking Token为NA。已返回但格式无效计错，工程失败/未决另列覆盖边界，不自动重发或答案修复。

主95%区间：48状态组按游戏分层有放回重采样10000次，seed20261222，每次对共同样本计算三任务等权Macro；模板组敏感性同样重采样（本面板模板/状态一一对应，不能冒充两份独立证据）。先以状态组差值符号翻转100000次蒙特卡洛，p=(1+更极端数)/(1+抽样数)，给双侧p；T3及其余三比较一起列为探索性Holm族，原始和校正p并报。仅6游戏家族，再作游戏级符号翻转64种的稳健性检查，不以逐题独立McNemar替代聚类主分析。

预定继续F3标准：Core提升至少5个百分点、状态组95%区间下界>0、T3不下降、协议有效率不低于F2，平均墙钟不超F2的1.5倍。若Core点估计>0但未过门或发生T3下降，定位为调整候选，下一版本需新开发面板重验；Core<=0或明显负效应则暂缓固定F3，不反复搜权重直至成功。所有规则是开发工程决策门，非创新性证明。样本小，无功效保证。

执行前门：语义可靠性、公开提取器已知次序/细条件缺陷和匹配反例须明确接受或修订；实际完整输入Token核验；确认384份payload/库/配置/代码哈希；用户后续明确确认。当前enabled=false/readiness=false，无worker启动，不复用历史额度。批准前只可离线复核。模型启动时才核验digest/GGUF/runtime，不在本轮探测服务。
''')
    md('token_budget_and_time_report.md',f'''# Token预算与时间情景

模型qwen3:1.7b Q4_K_M、CPU8线程、上下文16384、输出8192、输入上限7936、余量256不变。历史V2.1相同示例渲染单条真实Token最大1393；共同两示例块预留2832。目标新文本及完整payload本轮实际分词NA，逐输入UTF-8字节数与保守界见input_length_audit.jsonl；不能把字节当Token。{budget['certified_by_byte_bound']}/384份可用byte上界证明容量；其余须实际分词，未认证不等于超帽。不启动Ollama或llama-server，不把历史Tokenizer数据称本轮实测。

实际输入Token长度差异不能完整报告，当前报告字节差并保留未测门；F1/F2/F3共用例数、候选池、上限，不声称等Token。未来必须逐题报告输入Token差异及其对耗时/效果的可能混杂，不做准确率收益的长度单因果解释。

按历史P0/P2分任务墙钟均值与24/24/48任务权重投影，384调用约{budget['total_hours']:.2f}小时；1.5—2倍压力情景约{budget['stress_hours'][0]:.2f}—{budget['stress_hours'][1]:.2f}小时。新题更复杂、F3示例不同，非可靠预测、区间或完成承诺。实际模型调用0，预计付费API费用0元；CPU电费无法估算，缺整机功耗与电价。输出理论帽384×8192={384*8192} Token，Thinking独立Token仍NA。
''')
    summary=f'''# 本轮综合结论与研究决策

完成108条独立标签候选库、公开题面特征与F3实现、132题选例清单、全部12道T3的36份响应审查、新96题及独立参考、384份禁用payload和冻结方案。旧108响应及旧库/配置等1143文件哈希一致；本轮模型调用0、服务启动0、网络0、付费0，不动M2负结果及64记账控制未执行状态。

集合变化为原36题{stats['pilot36']['changed']}/36，新96题{stats['development96']['changed']}/96；不是质量改善率。T3辅助语义比较10持平（示例相同）、2 Unknown，尚无独立人工结论；其余120语义比较待审。T3配对{dict(counts)}，新发现包括示例终答复制、offer数值混用及正确终答中的规则编号/候选混淆。F3仍可能保留或引入错误匹配，不预测修复。

提取器可通过有限词法/蜕变fixture，但仍不识别细粒度结算次序、条件逻辑差异及精确当前激活范围。标签是可审候选，部分实际执行结构Unknown。新96题无公开清单中的完整题面/状态重合，模板复用与历史曝光保留，不称最终独立测试。

384调用本地费用0元API，约{budget['total_hours']:.2f}小时的历史代理情景。当前结论为准备材料已封存但正式No-Go：实际Token未测、语义标签/匹配审查及关键提取边界未验收。只允许离线继续复核；等待用户明确确认后再决定修订候选或开展受控推理，当前不启动384、4B、训练、付费队列或64记账控制。该成熟TF-IDF/Jaccard组合仅为领域候选，不主张创新或有效。

复现顺序：python scripts/prepare_structure_retrieval.py --generate（独立参考进程）；python scripts/prepare_structure_retrieval.py（公开检索/禁用计划）；python -m unittest discover -s tests -p test_structure_retrieval.py -v；python scripts/report_structure_retrieval.py。使用项目现有Python3.14绝对路径；封存后仅在新目录验证重建，不覆盖本轮产物。
'''
    exact=jl(OUT/'exact_input_token_measurements.jsonl') if (OUT/'exact_input_token_measurements.jsonl').exists() else []
    if exact:
        cal=read(OUT/'offline_vocabulary_tokenizer_calibration.json');assert cal['all_match'] and len(cal['checks'])==216
        groups={m:[x['input_tokens'] for x in exact if x['method']==m] for m in ('F0','F1','F2','F3')}
        lengths={m:dict(min=min(v),median=statistics.median(v),max=max(v),total=sum(v)) for m,v in groups.items()}
        pairs={}
        for r in exact:pairs.setdefault(r['sample_id'],{})[r['method']]=r['input_tokens']
        differences=[v['F3']-v['F2'] for v in pairs.values()]
        budget.update(actual_tokens_available=True,measurement='offline static input tokens; vocabulary only; 216 historical count calibrations exact; no new inference usage',input_tokens_by_method=lengths,F3_minus_F2=dict(min=min(differences),median=statistics.median(differences),max=max(differences)),max_input=max(x['input_tokens'] for x in exact),all_context_fit=all(x['within_context'] for x in exact))
        budget.pop('reason',None);dump('budget_and_time.json',budget)
        config=read(OUT/'experiment_config.json');config['blockers']=[x for x in config['blockers'] if 'token' not in x];config['exact_static_input_budget_verified']=True;dump('experiment_config.json',config)
        # Replace the initial conservative-byte report with calibrated static counts.
        md('token_budget_and_time_report.md',f'''# Token预算与耗时

本轮直接读取原GGUF词表元数据，标准库Qwen2 BPE离线分词；权重/tensor读取0，服务启动0，推理0。先校准108条V2.1示例与108个已保存实际prompt_eval_count，216/216完全一致。相邻user消息合并及末尾/think按原固定模板处理，未通过修改权重或常数平移凑数。最初简化ChatML渲染不一致，已修正为固定模板并验证；字节初检另存，不冒充Token。

384份完整静态输入已测，分组min/median/max/total：{lengths}。F3−F2逐题输入差min/median/max：{budget['F3_minus_F2']}。最大{budget['max_input']} Token，加8192输出与256余量，384/384满足16384。此为校准过的静态模板计数，新推理实际prompt_eval_count仍须执行时保存；有限历史校准不是所有文本的形式化证明。全体方法例数和上限一致，实际长度不同，不能把长度影响直接归因于结构检索。

耗时按旧P0/P2分任务均值乘24/24/48题量：约{budget['total_hours']:.2f}小时；1.5—2倍压力情景{budget['stress_hours'][0]:.2f}—{budget['stress_hours'][1]:.2f}小时。新目标更复杂且示例不同，非预测保证。384次预计付费API费用0元；电费Unknown，缺功耗/电价。联合输出理论帽3145728 Token，独立Thinking Token仍NA。未启动任何384调用。
''')
        for name in ('algorithm_design.md','f0_f3_frozen_experiment_plan.md'):
            text=(OUT/name).read_text(encoding='utf8')
            text=text.replace('目标完整输入实际Token尚未新测','384份完整静态输入Token已用离线词表分词核验，216历史计数校准一致')
            text=text.replace('实际完整输入Token核验；','实际完整输入静态Token核验已通过（最大4234）；')
            text=text.replace('11项测试','16项测试（包含两项已知细粒度盲区的特征碰撞记录，并不代表这些区分能力已通过）')
            md(name,text.rstrip())
        summary=summary.replace('实际Token未测、','').replace('384调用本地费用0元API，',f'384份静态输入最大{budget["max_input"]} Token、全部容量通过（词表分词，216历史计数校准一致，无权重加载）；384调用本地费用0元API，')
        summary=summary.replace('python scripts/prepare_structure_retrieval.py（公开检索/禁用计划）；','python scripts/prepare_structure_retrieval.py（公开检索/禁用计划）；python scripts/tokenize_structure_offline.py（只读GGUF词表）；')
    md('research_decision.md',summary)
    guide='复现时为三个构建/分词/报告脚本统一附加 --output-dir results/structure_retrieval_reproduction（选择尚未封存的新目录）；默认结果目录已封存，prepare脚本会拒绝覆盖。测试默认验证本轮原交付。'
    md('research_decision.md',summary+'\n'+guide)
    # Offline coverage diagnosis is deliberately after public selection, in this
    # separate report process. It never feeds back into ranking or panel choice.
    gold=jl(OUT/'offline_reference/gold.jsonl');coverage={}
    for row in gold:
        if not row['sample_id'].endswith('-combined'):continue
        for c in row['claims']:
            if c['condition']=='True':continue
            entry=coverage.setdefault(c['role'],Counter())
            entry['active' if c['active'] else 'inactive']+=1
    dump('offline_reference/branch_coverage_diagnostic.json',{k:dict(v) for k,v in coverage.items()})
    with (OUT/'data_isolation_report.md').open('a',encoding='utf8') as f:
        f.write('\n独立离线报告进程在选例完成后读取新开发参考，输出branch_coverage_diagnostic.json；此为覆盖诊断，不反馈给选例或题目选择。按规则role汇总的激活/未激活计数保留；单模板单状态不提供完整分支覆盖。\n')
    files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='freeze_manifest.json'}
    for name in ('src/structure_retrieval.py','scripts/prepare_structure_retrieval.py','scripts/report_structure_retrieval.py','scripts/tokenize_structure_offline.py','scripts/verify_structure_preparation.py','tests/test_structure_retrieval.py','src/fewshot_retrieval.py','src/answer_protocol.py','src/envelope_prompt.py','docs/USER_STRUCTURE_RETRIEVAL_OFFLINE_DIRECTIVE_20261222.md'):
        files[name]=sha(ROOT/name)
    dump('freeze_manifest.json',dict(status='OFFLINE_PREPARATION_SEALED_EXECUTION_DISABLED',enabled=False,files=files,new_model_calls=0,services_started=0,network_calls=0))
    print(summary+'\n'+guide)

if __name__=='__main__':main()
