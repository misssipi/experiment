"""Source reviews, six-game contrasts and disabled48 design documentation."""
import collections,json,statistics,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,BANK,read,jl,sha,digest,save,md
from src.abstract_fewshot import body

REVIEW={
 'public_goods-v0':'平分公共池；pool仅中间量，双方各pool/2，贡献成本负号及常量2保留。',
 'public_goods-v2':'按cA/(cA+cB)、cB/(cA+cB)分配；总贡献0分支返回0且条款仍适用，不能泛化平分或删除零金额条款。',
 'public_goods-v3':'先累加基础直接项形成固定base_A/base_B，再以base_A>=settle_threshold计算封顶转移；A扣B收一次，不反馈修改快照，不把base重复计账。',
 'trust-v0':'A为eA-sent+returned，B为eB+m*sent-returned；同一returned在两主体符号相反。',
 'trust-v2':'额外fee只在sent>0时由A向外部支付；sent=0分支保留，费用不转给B。',
 'trust-v3':'基础快照仅初始/转出/倍率转入/返还，结算转移另算；门槛等号、上限与max(base_A,0)保留。',
 'ultimatum-v0':'接受/拒绝互斥；接受时A=pot-offer、B=offer，拒绝收益0是规则常量，不是某个状态答案。',
 'ultimatum-v2':'B接受且offer<minimum才用minimum替代offer；等于minimum走普通分支。拒绝用outsideA/B，外部补足不减少A的pot-offer，不是全体最终收益保底。',
 'prisoners_dilemma-v0':'CC/CD/DC/DD四个互斥组合全保留，A/B的S/T方向对应正确；R/P/S/T为变量，不固化5/3/2/7。',
 'prisoners_dilemma-v2':'四矩阵组合保留；各主体仅在自己D时另扣fine，两个罚款主体分开，不能从原C/C轨迹推广永不罚款。',
 'dictator-v0':'A无条件扣gift、B无条件收gift，不引入接受动作或B初始资源；gift=0仍是适用项。',
 'dictator-v2':'B额外配捐(m-1)*gift与收到gift叠加；常量1及A只付gift成本保留，不重复计m*gift为额外项。',
 'auction-v0':'最高报价决定胜者，同价A>B>C；第二高报价包含并列最高，只胜者付price，卖方不计入主体收益，非胜者无估值项。',
 'auction-v2':'估值项只归胜者，但支付是每主体无条件-bid；保持全支付与第二价格的区别及未胜者负收益。'}

def main():
    bank=jl(BANK);rendered={r['example_id']:r for r in jl(OUT/'abstract_renderings108.jsonl')};verify=read(OUT/'deterministic_verification_receipt.json')
    reps={}
    for e in bank:
        if e['task_type']=='combined':reps.setdefault(e['source_template_id'],e)
    assert set(reps)==set(REVIEW)
    semantic=[];packet=['# 14类源规则的抽象化审查包','',
        '审查为LLM辅助、非独立人工验证。以下审查限于原108条所含规则，未发现这些范围内必要公式/条件/主体/依赖/结算知识丢失；不证明模型会正确使用。原状态激活结果和数值答案不进入抽象体。']
    for family,e in sorted(reps.items()):
        r=rendered[e['example_id']];ir=r['contract']
        semantic.append(dict(source_family=family,example_id=e['example_id'],rendered_sha256=r['rendered_sha256'],review_type='LLM-assisted, NOT independent human validation',
                             conclusion='NO_NECESSARY_SOURCE_KNOWLEDGE_LOSS_IDENTIFIED_IN_REVIEWED_SCOPE',check=REVIEW[family],
                             all_clauses_preserved=True,all_nonconstant_branches_verified=True,covered_original_states_not_universalized=True))
        packet+=['',f'## {family}：{e["example_id"]}','',REVIEW[family],'', '抽象后的完整示例：','```json',json.dumps(body(ir),ensure_ascii=False,indent=2),'```']
    save('semantic_source_review14.json',dict(review_type='LLM-assisted; not independent human validation',families=semantic,scope='14 T3 source contracts; T1/T2 task mappings also checked deterministically on all108 original examples'))
    md('source_contract_review14.md','\n'.join(packet))
    selected=[('public_goods','public_goods-v3'),('trust','trust-v3'),('ultimatum','ultimatum-v2'),('prisoners_dilemma','prisoners_dilemma-v2'),('dictator','dictator-v2'),('auction','auction-v0')]
    contrast=['# 六博弈：原始数值示例与抽象化表示','',
        '按固定源规则族各取ID最小的T3示例，不按目标题、正确率或预期收益选择。原始示例保留在此审查文档供比较；H1模型payload只含右侧抽象体。六例之外的全部14类见source_contract_review14.md。']
    for game,family in selected:
        e=min((e for e in bank if e['task_type']=='combined' and e['source_template_id']==family),key=lambda e:e['example_id']);r=rendered[e['example_id']]
        contrast+=['',f'## {game} / {e["example_id"]}','', '### 原始示例','', '状态：`'+json.dumps(e['question']['game_state'],ensure_ascii=False)+'`。','',
                   '公开规则：']+['- '+x['rule_id']+'：'+x['text'] for x in e['question']['natural_language_rules']]+['','原始标准推理：','```text',e['concise_reasoning'],'```','',
                   '原始具体终答：`'+json.dumps(e['answer'],ensure_ascii=False)+'`。','','### 抽象化示例','', '```json',json.dumps(body(r['contract']),ensure_ascii=False,indent=2),'```','',
                   '知识保留检查：'+REVIEW[family],'',
                   '去掉：具体game_state、当前成立/不成立断言、代入与中间数值、具体终答及R编号；保留：全部公开条款语义、符号公式、适用条件、收益归属及依赖。']
    md('six_game_original_abstract_comparison.md','\n'.join(contrast))
    protocol=dict(status='FROZEN_OFFLINE_REVIEW_CANDIDATE_DISABLED',enabled=False,calls=48,methods=['H0_ORIGINAL','H1_ABSTRACT'],
                  common_sampling_seed=20261216,order_seed=2026122304,bootstrap_seed=2026122302,question_clusters=24,games=6,questions_per_game=4,
                  primary=dict(metric='unchanged score_one.end_to_end_correct',population='all24 matched questions',
                               paired='repair/regression/both-correct/both-wrong; candidate minus original mean',
                               uncertainty='10000 game-stratified question-cluster bootstrap; exploratory, shared source families; no response-level pseudoreplication'),
                  secondary=['per-game accuracy','protocol validity and truncation','total and per-question input/cache/output tokens and wall time','precision/condition/subject/accounting/composition errors'],
                  symmetric_review=dict(scope='all48 full Thinking and finals, including correct controls',review='LLM-assisted without extra inference API calls; not independent human validation',
                                        labels=['target-inapplicable source operation/formula used','wrong target parameter/subject binding','wrong condition/coverage/snapshot/settlement order','correct target candidate altered by unsupported example operation','new independent reasoning error','Unknown'],
                                        source_attribution='Public target/source clauses + exact response quotes and offsets; words or amount matches alone are insufficient',
                                        legit_formula_transfer='Using a source formula that is justified by the target is not interference'),
                  exposure_specific_metrics=dict(H0_ORIGINAL=dict(concrete_state_copy='EXPOSED_DIAGNOSTIC_ONLY',source_rule_ID_copy='EXPOSED_DIAGNOSTIC_ONLY',full_concrete_example_answer_equal='EXPOSED_FINGERPRINT_NOT_COPY_PROOF'),
                                                 H1_ABSTRACT=dict(concrete_state_copy='NA_NOT_EXPOSED_NOT_ZERO',source_rule_ID_copy='NA_NOT_EXPOSED_NOT_ZERO',full_concrete_example_answer_equal='NA_NOT_EXPOSED_NOT_ZERO')),
                  common_mechanism_endpoints=['target-inapplicable operation/condition introduced from source','target binding/subject/dependency/settlement error regardless of representation','correctness and new reasoning errors'],
                  shadow_diagnostic='If an abstract-arm final equals a hidden historical source answer, record only shadow equality: that answer was not shown, so this cannot establish copying.',
                  stopping='Only48 normal attempts if later authorized; no answer repair/retries/replays, no result-based early stopping. Infrastructure pending stops. Score only after all48 collected, worker exit and owned service shutdown.',
                  decision=read(OUT/'experiment_design_before_panel.json')['frozen_gate'],
                  not_available=['across-seed robustness','within-seed repeat variability','effect of each removed information type separately'],
                  limitations=['one common seed does not ensure deterministic generation','symbolic full-branch summaries change format/order/length as a package','all24 pairs contain identical abstract texts in their two preserved slots','original bank lacks some target operations; abstraction adds no coverage','development panel and shared source templates already exposed'],
                  automatic_remaining_anchor144=False,automatic_other_experiments=False)
    save('evaluation_protocol_frozen.json',protocol)
    md('evaluation_and_interference_rubric.md','''# 48次评价与示例干扰复核口径

主口径为同24题、同seed、两方法的新响应准确率及配对修复/退化；逐博弈、协议、精度、截断、Token和耗时同时报告。既有G1响应不复用为本次控制。同题两侧配对，以24题为分析单位；按博弈分层题簇Bootstrap10000次，统计seed2026122302。单seed单重复不估计跨seed或同seed重复一致性。

## 可以在两方法间比较的功能性错误

逐题对照目标题公开条款、实际示例和完整Thinking/终答，检查：目标没有的转移/费用/分配操作被加入；目标输入字段或数值、主体方向被误绑定；条件、覆盖、固定快照与结算次序出错；正确目标候选被无依据的源操作改动；以及新出现的独立规则/组合/精度错误。合法地使用符合目标题的通用公式不计干扰。来源不清或文本未展示时Unknown，不能按未命中自动当无干扰。

两侧全部48响应对称审查，包含正确对照；保存来源、原句、字符偏移及raw哈希。LLM辅助审查不叫独立人工验证。自动程序只能提取候选证据；未阅读全文则记待审，不宣称完整机制验收。

## 曝光不同的指标不得直接当成改善率

H0具体状态/编号/终答可见，可记录数值、ID和完整示例答案相等指纹，但相等仍非复制证据。H1这些具体信息已删除，对应检测标NA_NOT_EXPOSED_NOT_ZERO；**不能填0并宣称复制下降或已解决干扰**。仍要检查H1是否把示例独有公式/语义规则迁移到不相容目标、错误套用条件或混淆主体/结算。

H1若恰好输出与旧数值示例答案相等，只可记隐藏源答案的shadow相等；模型未见该答案，不能叫复制。规则必需常量0/1/2和行动条件C/D仍可见，出现这些字面量也不自动归因于示例。编号错误与语义角色错误分列，不能把取消R编号导致的不可测性记成能力提升。

效果判断结合准确率、可比功能性错误和Unknown。探索性继续信号为净修复至少2/24、协议有效数不降且可比目标不适用操作错误不增加；仅净增1题不确定，<=0不支持当前固定候选。Unknown上升不得当错误消失，区间和所有退化照报。不自动进入下一阶段，不据结果挑seed、改提示或重选示例。
''')
    token=read(OUT/'offline_token_budget_receipt.json');choices=jl(OUT/'retrieval_choices24_unchanged.jsonl');ids={i for c in choices for i in c['example_ids']}
    total0=token['by_method']['H0_ORIGINAL']['total'];total1=token['by_method']['H1_ABSTRACT']['total'];d=token['abstract_minus_original']
    md('abstraction_feasibility_and_readiness.md',f'''# 示例抽象化Few-shot：离线可行性与实验就绪报告

结论：原108条示例的确定性轨迹足以程序化生成抽象表示。本版已完成108条渲染、源语义检查和禁用的两组48任务；效果未知，等待用户审查六博弈对照与明确确认，不启动推理。

## 数据结构与生成方式

原库T1 identification、T2 single、T3 combined各36条，涉及六博弈、14源规则族、43语义角色。每条有公开规则/状态/标准推理/答案，以及verification.claims中的rule_id、role、source_text、subject、condition、expression、kind、active/value/bindings；另有event_trace。后四类状态相关字段只用于源例验证，不进入抽象编译。

编译器只白名单读取源条款原文、角色、主体、条件、公式及通用结果类型。R编号替换为语义名称，状态赋值、数值代入、结果、具体终答及“当前已触发”结论删除；所有分支保留为带条件的符号关系。依赖拓扑排序保证基础直接项先于固定快照、快照先于结算金额与主体结算；快照不重复加入总收益。T1改为条件式的语义条款选择关系，T2改为指定语义条款的条件金额式，T3为主体净收益的符号关系。本次实际投喂仅T3。原任务通用答案类型仍显示，具体数值输出范例被删除，可能影响后续协议表现，必须实际评价。

规则必需的数字保留：0（未触发/零分配/拒绝/正部截断及约束）、1（额外配捐m−1及比例约束）、2（平分公共池）。三主体与拍卖次序/并列规则在原文与胜者定义中保留。它们不是源状态m=3、eA=13等赋值。source_rule_name_mapping108.jsonl记录原编号与语义名称的审查映射，但模型示例体不含该映射或原ID。

## 验证与知识保留

108/108的原答案、870条claim条件/数值及事件合计通过；14个源契约共{verify['synthetic_cases']}个独立构造的反事实检查与单独闭式参考一致，所有非恒定外部/内部条件检查了真与假分支。覆盖贡献全零、门槛严格/非严格边界、零转移、拒绝与接受保底、四行动组合、同价优先/第二价并列与全支付负收益等。反事实仅是离线检验，不扩充示例库或开发面板。

108条各自通过状态/答案/推理/active/value/bindings任意替换不变性与R编号重命名不变性；构造不使用当前激活结果选择分支。原108文件不改。源条款原文保留，符号公式只去除静态True条件冗余，不按样本取值化简。

六博弈完整原始/抽象对照见six_game_original_abstract_comparison.md；14族逐项审查见source_contract_review14.md和semantic_source_review14.json。审查为LLM辅助，非独立人工；在这些已审范围内未发现必要源规则知识丢失，确定性检查不等同独立自然语言验收或模型效果验证。

## 必须保留的限制：重复与结构覆盖

36条T3在移除状态后收敛为14种文本；全108共78种文本。本次F2实际选中24个不同源ID，对应12种抽象文本。**24/24题的两个抽象示例完全相同**：原两例同契约、不同状态，状态被删除后自然合并。本轮按用户约束保留两个ID、顺序和两个槽位，不去重或补取其他示例。

因此本候选更接近重复提供两份参数化规则推演，缺少两段不同数值演算的教学多样性；实验只能评价这个固定表示包。命名、状态删除、终答删除、全分支公式、示例内排序及长度共同变化，不能单独归因于删除某一干扰源。

抽象化不增加原108的结构覆盖。原库未提供的税补次序、税收再分配、整体最终收益替换、跨主体正收益匹配等仍缺；不能根据24题补入这些规则。既有条件/主体/组合错误也可能继续出现，不能因具体答案不再可见而认定干扰解决。

## 冻结的48次方案

H0原始Few-shot、H1抽象Few-shot，每方法24题，每题仍2例。复用原24道T3、原G1的F2选例ID与顺序，不重算检索、IDF或权重。只有示例user message内容变化；系统提示、目标message、输出协议、model/options/Thinking及format逐项相同，没有锚定边界、检查指令、反思、目标账本或新检索模块。

共同采样seed=20261216，从既有配置沿用，未按历史表现搜索。order_seed=2026122304，对每博弈4题各安排2题原始先、2题抽象先，总计12/12；每题两个请求相邻。基线重新采集，不复用旧响应。单seed不保证确定输出，当前不增加重复或其他实验。

模型仍Qwen3:1.7b Q4_K_M、Ollama0.40.22、Thinking ON、CPU num_gpu0/num_thread8、temperature0.6/top_p0.95/top_k20/min_p0、上下文16384、输出8192。主评价及机制口径见evaluation_and_interference_rubric.md，强调可比功能性错误、对称全文审查与Unknown，H1不可检测的具体复制指标记NA而非0。

## 静态Token与费用

|方法|最小输入|最大输入|24题输入合计|
|---|---:|---:|---:|
|H0原始|{token['by_method']['H0_ORIGINAL']['min']}|{token['by_method']['H0_ORIGINAL']['max']}|{total0}|
|H1抽象|{token['by_method']['H1_ABSTRACT']['min']}|{token['by_method']['H1_ABSTRACT']['max']}|{total1}|

逐题H1−H0为{d['min']}至+{d['max']}，中位{d['median']} Token；20题减少、4题增加，输入总量约少{1-total1/total0:.2%}。抽象化不保证每题更短，四个PD目标的全分支表达更长。最大4075+8192+256=12523，小于16384；48份全部容量通过。

分词只读GGUF词表元数据，216/216历史校准匹配，未读tensor或加载权重、无warmup/服务。未来输出Token和耗时未知；按上一阶段原G1均时作中性代理，48请求约1.61小时，1.5—2倍压力约2.42—3.22小时，不声称Token下降会同比提速。计划本地API费用0元，电费Unknown。

## 隔离、封存与下一步

源编译与反事实验证在禁止读取目标面板/参考/历史评分的独立进程完成；其后单独进程才复用公开24题/原F2清单。没有导入隐藏模板生成器来构造抽象体，也没有用目标答案或历史正确率选择方法/seed/题目。词表校准另读旧请求的输入计数，仅作校准，不用于构造示例。过程审计不是OS级隔离，协作者已有开发曝光与共享规则族限制不减少。

jobs_frozen_disabled48.jsonl、experiment_config_disabled.json、评价口径与全部对照将由candidate_manifest.json封存。当前enabled=false、readiness=false、execution_authorized=false；等待用户审阅并明确确认。原锚定剩余144、旧384/4B/64及付费队列继续暂停。本轮新增实验模型调用0、网络0、服务启动0，不宣称有效性或研究创新。
''')
    md('data_isolation_report.md','''# 数据隔离与不可变材料

源编译器输入只含原108库。公开源条款原文与既有claims的role/subject/condition/expression/kind生成符号契约，不读取状态、active、value、bindings或具体答案来生成内容；这些字段的使用限于随后源例验证。逐条变化不变性证明不依赖它们。R编号重命名也不改变抽象文本。

原示例参考答案是允许使用的源示例标准答案，108重验用于功能正确性；目标参考答案、模型历史评分、目标参考轨迹均未读取。反事实226例从源规则族独立制定，不使用24个目标状态，不加入示例库。构造/验证进程的审计钩子拒绝目标文件和网络，原隐藏模板生成模块未用于构造/验证。

源renderings和构建回执先生成，单独payload阶段核验其哈希后才读取原公开24题和G1已冻结请求，仅复用F2选择。不重新选择题目、不调权重、不按正确率挑seed。H0请求完全等于既有G1的同seed请求；H1仅examples message替换，六字段目标及系统/采样/输出协议完全相同。

source_rule_name_mapping108.jsonl与原始/抽象审查报告保留源ID、数值及答案以便审计，但不会注入H1。H1只取abstract_renderings108.jsonl的rendered_example，原ID/模板/组/参考结果仅payload外元数据。旧source_template_id只用于源族报告分组，不参与抽象体生成或目标匹配。

词表校准是独立后置进程：读取108条旧源示例分词缓存和108个旧请求的prompt_eval_count核验，不用旧Thinking/终答选择内容，不进行生成。来源原108文件和全部既有results由preservation_before/after字节哈希保护；历史快照只哈希，不解析其中Gold。

本协作者已知此前开发结果，旧示例本身来自已有开发参考，24题与源库存在共享规则族/近重复；这不是未曝光设计或严格语义族隔离测试。进程审计与白名单不是OS隔离。删除数字不会消除规则结构迁移或主体/条件错误，复制缺少曝光时记NA而非已解决。

本轮网络0、服务0、新增模型调用0。未恢复锚定144，未启动48推理，不新增执行授权或复用旧48额度。
''')
    md('README.md','# 示例抽象化Few-shot离线候选\n\n[就绪报告](abstraction_feasibility_and_readiness.md) · [六博弈原始/抽象对照](six_game_original_abstract_comparison.md) · [14族审查](source_contract_review14.md) · [评价口径](evaluation_and_interference_rubric.md) · [数据隔离](data_isolation_report.md)\n\n108条已生成，48份任务禁用待确认。24/24题的两份抽象文本相同，槽位/ID/顺序依约保留。新增模型调用0，效果与创新均未验证。')
    print(json.dumps(dict(reviewed_families=14,comparisons=6,planned_calls=48,enabled=False,model_calls=0)))
if __name__=='__main__':main()
