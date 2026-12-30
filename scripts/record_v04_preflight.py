"""Record completed pre-call audits and unlock only the authorized frozen manifest."""
import hashlib
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def main():
    old=load('results/phase1_v04_audit/shortcuts_v03.json');new=load('results/phase1_v04_audit/shortcuts_v04.json');pilot=load('results/phase1_v04_audit/shortcuts_pilot_v04.json')
    diversity=load('results/phase1_v04_audit/template_diversity.json');m=load('data/phase1_development_v04/manifest.json');tests=load('results/local_tests.json')
    assert tests['exit_code']==0 and m['crosscheck_mismatches']==0
    records=load('configs/phase1_pilot_v04/plan.json')
    table=['|基线|v0.3 EM|v0.4 EM|72题内18道T1 EM|','|---|---|---|---|']
    for method in old['summaries']:
        table.append('|'+method+'|'+ '|'.join(f'{r["summaries"][method]["mean"]["end_to_end_accuracy"]:.4f}' for r in (old,new,pilot))+'|')
    report='''# 非LLM捷径基线报告（调用前冻结）

58.33%指原v0.3全部60道规范识别题的集合Exact Match，即35/60；宏F1为0.86389，不是58.33% F1。原目标已经是“当前状态实际适用、直接影响A的规则块”，并非文本存在性；但规则块同时描述多人、多项后果，目标固定A，无条件块多。平均正例/候选比例79.72%，35题全部候选为正，导致全选有高召回和较高EM。

新版明确四个概念：A存在性=哪些规则在文本中（本轮不测）；B范围适用=规则指向哪个参与者/收益项；C条件生效=当前分支是否触发/被覆盖；D依赖=哪些前置规则提供输入（不等于直接记账）。T1测明示的B∩C：给定目标参与者、最终生效且直接记账的规则。T4只测明确命题真假。中间量规则、其他参与者规则和被覆盖规则不计入T1，不要求列依赖。无条件0额仍生效，拒绝0收益分支也生效。

v0.4把一个规则编号限定为一位参与者的一项经济记账后果，或一个明确中间量；18模板未扩为大量新模板。新增合理的贡献者资格AND条件、非零转出AND返还阈值、由外部机构补足的接受分配保底覆盖。经典版本与这些扩展明确分开。所有其他参与者/中间量规则都有经济计算作用，未添加虚假/无意义干扰条目。108组覆盖零额、阈值两侧、双方行动、拍卖并列和接受/拒绝；不追求50%激活。

下表是确定性/随机程序基线，不是LLM响应。v0.3与v0.4的语义粒度、状态/目标分布均改变，差异是质量诊断，不能解释为同任务模型性能提升。原292题和原请求清单保留。

'''+ '\n'.join(table)+'''

随机逐规则以0.5独立选择；30个种子20261213—20261242，原始逐次结果、均值/标准差在results/phase1_v04_audit/shortcuts_*.json。完整报告同时提供宏P/R/F1/EM、微P/R/F1、按游戏/模板和逐样本正例比例。随机的每游戏/模板分组目前保存第一种子，30次总体统计单独提供，不伪称所有分组已聚合。

Majority以规则原文/目标/游戏为特征，按其他开发组Gold统计经验适用率；不把随机rule_id当类别。全开发质量审查按group留一交叉拟合，评估当前组时不读取其标签；本轮pilot则排除全部36个选中状态组后，仅在剩余开发组拟合。预测器只收公开样本和已拟合统计，不读Gold。Keyword只看目标字母是否出现，忽略条件；Always-Active用公开后件主体线索和条件词过滤，不调用答案程序。

新版全选EM为0、平均正例比例约32.46%，但Majority在全开发58.33%、pilot识别72.22%，Always-Active在pilot55.56%。这些结果说明**仍有明显先验/范围线索**，特别是经典无条件账目。不能以All Rules降至0证明捷径已清除。预实验目的包括检验模型是否超越这些先验，以及哪些任务出现天花板；不在此冻结正式集。未来需分开报告条件选择题与静态范围题，并以同文本同目标的触发反转成对评分。
'''
    (ROOT/'docs/shortcut_baseline_report.md').write_text(report,encoding='utf-8')
    rows=diversity['templates']
    text='''# 模板结构多样性审查（本轮18模板）

目前按任务设计分为6类经济机制、18个经典/扩展模板。数量不是18种数学独立机制的证明。旧v0.3按1—3个复合语义块编号，新v0.4按单主体记账项/中间量编号，两者规则数不可直接比较。

可复算统计：未内联辅助计算的记账项alpha-renamed表达式/条件集合17类；条件AST集合10类；数据DAG度数/深度多重集桶12类；交互类型多重集16类；跨参与者行动影响图4类。**这些是不同定义下的表示签名，不能互换为独立语义结构数。**目前没有仅改数值参数的模板对；同模板6种状态不另算模板。

17个记账式集合的口径忽略helper定义，因此第一/第二价格扣减项都可呈现“减一个输入量”，会合并，即使两支付机制不同。12个图桶不是图同构检验；不能据此宣称恰有12个独立依赖结构。三种PD均可化为2×2收益矩阵，属于共享骨架。按贡献权重分配的PG在非负贡献域可约为各自倍率贡献，故不再有对方贡献的数值影响；不能把未化简文本读集误作真实跨人耦合。

数据依赖DAG只连接规则派生变量和最终聚合器；公共输入不算规则节点。深度是路径节点数，根规则深度1。覆盖/互斥是语义关系，单列，不虚构为数值依赖。条件数量为带guard的规则数，条件比较操作数另列；一条条件可多次出现在不同主体的独立记账项中，所以不是唯一命题数。

|模板|收益项数|辅助规则|条件规则数|DAG深度|DAG边数|交互类型|
|---|---|---|---|---|---|---|
'''
    text+='\n'.join(f'|{r["template_id"]}|{r["payoff_atom_count"]}|{r["helper_rule_count"]}|{r["conditional_rule_count"]}|{r["dependency_depth"]}|{r["data_dependency_edge_count"]}|{", ".join(r["interaction_types"])}|' for r in rows)
    text+='''

不足：仅2/3人、DAG浅、参数范围小；人数/机制/输出维度混杂；几乎无长期资源、费用阶梯、上限下限、复杂多阶段计息/再分配及同规则数深度控制。本轮仅在PG-v1/trust-v1/ultimatum-v2作三项明确语义修订，不增加CGPR模块。后续60—120模板只能作为候选规模；应先构造真正不同的条件/依赖/资源分配结构，去除代数等价、同图换名和仅参数变体，再决定规模。正式扩展计划由真实预实验决定。

原始逐模板注释、AST签名、数据边、复杂度定义：results/phase1_v04_audit/template_diversity.json；手写注释不作为模型输入，不等于已独立人工裁决。
'''
    (ROOT/'docs/template_diversity_audit.md').write_text(text,encoding='utf-8')
    protocol=f'''# 本轮Qwen开发预实验：冻结协议

用户已在USER_PILOT_DIRECTIVE_20261213.md明确批准：72题、两提示、144正常请求、含重试最多160网络尝试、累计5元；两个硬帽同时生效，不转用其他任务。无需再次询问。

整改完成后的v0.4共432开发题、108模板状态组、90种去模板状态、18模板/6游戏。72题仍每模板四任务各一题，但T1/condition共用一状态、single/combined共用另一状态，共36组；两种提示使用完全相同ID。比原18组增加状态覆盖。单项/组合可在相同状态配对；不同任务/参与者数量仍有混杂，不声称72独立结构。

旧292题与原144请求位于原路径/ configs/archive/phase1_v03_pre_revision/，无模型响应被覆盖。重采样因任务定义及三项机制修订，用户已允许。种子20261213；选择基于游戏/模板/公开边界状态，不根据模型输出或Gold难易挑选。

数据hash：{records['dataset_sha256']}；请求hash：{records['request_sha256']}。完整72题和144请求、模型设置在configs/phase1_pilot_v04/。模型qwen3.7-flash-2026-07-15；temperature0、max_tokens2048、enable_thinking=false、无native Schema；串行6RPM，失败最多2次重试；8192输入预留+UTF8字节代理按最高阶梯记账，初始保守预留{records['estimated_reservation_without_retry_cny']}元。原价估计和保守记账分开，账单未知不编造。

A Direct只给answer；B Structured Step-by-Step按目标/规则→条件/互斥覆盖→公式→精确计算说明，并给同格式answer。B不提供Gold、正确图或执行轨迹；两者规则/状态/问题/答案格式完全一致。解释不视为内部思考或自动语义证明。主评分同时报告JSON、外层协议、答案Schema、端到端与有效答案条件准确率；缺失/格式错不剔除。数值Fraction精确匹配。

预调用校验：50工程测试通过；108组公式/独立流水账/手写记账注释一致；另1800随机合法状态三路比对通过，含阈值和保底覆盖手算断言。共享域校验及同一Agent开发仍是限制，未冒称人工全量审核。

安全：执行器仅读公开数据与冻结请求，网络客户端无Oracle导入；Key从本地.env读取但不输出或改写。已批准计划覆盖旧.env阶段/限额，解析后的实际冻结设置另存；不复用旧IR额度。缓存以端点/模型/样本/Prompt/参数完整键区分，缓存命中不计网络调用。预算采用持久SQLite，未知失败保留预留；连续3次外层协议无效/截断即停，API异常按策略停，不为完成数量盲目调用。

真实原始响应存results/phase1_pilot_v04_raw/；分析脚本另进程读取Gold，不反馈模型。Template聚类Bootstrap报告配对四格、准确率差和区间；有限18模板/36状态组、单次采样、同模型同开发集，不作稳定性或正式多模型结论。正式集不冻结，CGPR继续Deferred。
'''
    (ROOT/'docs/phase1_pilot_protocol.md').write_text(protocol,encoding='utf-8')
    evidence=dict(tests_exit_code=tests['exit_code'],test_count=50,new_seeded_states_checked=1800,crosscheck_groups=108,
                  shortcut_reports=['shortcuts_v03.json','shortcuts_v04.json','shortcuts_pilot_v04.json'],
                  remaining_shortcuts_disclosed=True,template_audit='template_diversity.json',
                  dataset_sha256=m['sha256'],request_sha256=records['request_sha256'],new_api_calls_before_gate=0)
    path=ROOT/'results/phase1_v04_audit/preflight.json';path.write_text(json.dumps(evidence,indent=2),encoding='utf-8')
    records.update(quality_gate_passed=True,quality_gate_evidence='results/phase1_v04_audit/preflight.json')
    (ROOT/'configs/phase1_pilot_v04/plan.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Pre-call audits recorded; only amended approved 144 requests unlocked, maximum 160 attempts / 5 CNY.')
if __name__=='__main__':main()
