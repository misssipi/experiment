# 模板结构多样性审查（本轮18模板）

目前按任务设计分为6类经济机制、18个经典/扩展模板。数量不是18种数学独立机制的证明。旧v0.3按1—3个复合语义块编号，新v0.4按单主体记账项/中间量编号，两者规则数不可直接比较。

可复算统计：未内联辅助计算的记账项alpha-renamed表达式/条件集合17类；条件AST集合10类；数据DAG度数/深度多重集桶12类；交互类型多重集16类；跨参与者行动影响图4类。**这些是不同定义下的表示签名，不能互换为独立语义结构数。**目前没有仅改数值参数的模板对；同模板6种状态不另算模板。

17个记账式集合的口径忽略helper定义，因此第一/第二价格扣减项都可呈现“减一个输入量”，会合并，即使两支付机制不同。12个图桶不是图同构检验；不能据此宣称恰有12个独立依赖结构。三种PD均可化为2×2收益矩阵，属于共享骨架。按贡献权重分配的PG在非负贡献域可约为各自倍率贡献，故不再有对方贡献的数值影响；不能把未化简文本读集误作真实跨人耦合。

数据依赖DAG只连接规则派生变量和最终聚合器；公共输入不算规则节点。深度是路径节点数，根规则深度1。覆盖/互斥是语义关系，单列，不虚构为数值依赖。条件数量为带guard的规则数，条件比较操作数另列；一条条件可多次出现在不同主体的独立记账项中，所以不是唯一命题数。

|模板|收益项数|辅助规则|条件规则数|DAG深度|DAG边数|交互类型|
|---|---|---|---|---|---|---|
|public_goods-v0|6|1|0|3|8|additive, redistribution, subtractive|
|public_goods-v1|8|1|2|3|10|additive, conditional_additive, redistribution, subtractive|
|public_goods-v2|6|1|0|3|8|additive, redistribution, subtractive|
|trust-v0|6|0|0|2|6|additive, multiplicative_transfer, transfer|
|trust-v1|7|0|1|2|7|additive, conditional_additive, multiplicative_transfer, transfer|
|trust-v2|7|0|1|2|7|additive, multiplicative_transfer, subtractive, transfer|
|ultimatum-v0|4|0|4|2|4|mutual_exclusion|
|ultimatum-v1|5|0|5|2|5|mutual_exclusion, subtractive|
|ultimatum-v2|5|0|5|2|5|mutual_exclusion, override|
|prisoners_dilemma-v0|8|0|8|2|8|mutual_exclusion|
|prisoners_dilemma-v1|10|0|10|2|10|conditional_additive, mutual_exclusion|
|prisoners_dilemma-v2|10|0|10|2|10|mutual_exclusion, subtractive|
|dictator-v0|3|0|0|2|3|additive, transfer|
|dictator-v1|4|0|1|2|4|additive, conditional_additive, transfer|
|dictator-v2|4|0|0|2|4|additive, multiplicative_transfer, transfer|
|auction-v0|6|2|6|3|15|conditional_additive, subtractive|
|auction-v1|6|1|6|3|12|conditional_additive, subtractive|
|auction-v2|6|1|3|3|9|conditional_additive, subtractive|

不足：仅2/3人、DAG浅、参数范围小；人数/机制/输出维度混杂；几乎无长期资源、费用阶梯、上限下限、复杂多阶段计息/再分配及同规则数深度控制。本轮仅在PG-v1/trust-v1/ultimatum-v2作三项明确语义修订，不增加CGPR模块。后续60—120模板只能作为候选规模；应先构造真正不同的条件/依赖/资源分配结构，去除代数等价、同图换名和仅参数变体，再决定规模。正式扩展计划由真实预实验决定。

原始逐模板注释、AST签名、数据边、复杂度定义：results/phase1_v04_audit/template_diversity.json；手写注释不作为模型输入，不等于已独立人工裁决。

## 精确拓扑复核（离线补充，不改变任何模型输入）

在度数/深度桶之外，新增逐节点有向邻接回溯同构检查，保留“最终聚合节点/普通规则节点”颜色，允许参与者及规则重命名，忽略公式/条件语义。确认为12个非同构数据DAG类，映射见JSON的data_DAG_groups。该计数可称当前定义下的12种拓扑，但仍不能称12种独立经济语义结构。

重复骨架例：PG v0/v2相同；trust v1/v2可交换参与者后相同；ultimatum v0与dictator v1/v2相同（条件/公式不同）；ultimatum v1/v2相同；PD v1/v2相同。说明只数模板或只数图拓扑都不足以衡量收益机制多样性。

补充口径：包含辅助计算规则后，完整规则AST签名为18类；未内联的记账式集合为17类。尚未证明的函数语义等价类数保持null。加权PG中的两个内联零贡献分支单列inline_piecewise_count，不假称为两条独立触发规则。

原18个v0.3模板也已在统一粒度下重建结构注释，并对原60状态收益交叉验证：完整AST18、记账式17、条件集合8、精确DAG12、行动影响图4。新版条件集合10；不是从18模板扩成更多模板。原始语义块编号与重建原子注释不可混用。证据v03_structure_reconstruction.json。
