# 补充：严格输出错误与事后内容错误分开

严格错误97份，包含69份答案Schema/协议问题；事后内容诊断仍错40份（Direct36、Steps4）。这些不是新增响应，两套计数不可相加。完整内容案例及原文见phase1_content_error_casebook.md与reviewed_content_errors.jsonl。

Steps四例：

- PD合作规则识别将A规则K01当作B规则：可见主体绑定错误；条件CC判断本身正确。
- PD单项明确选对P公式，却写“已知P=8”；输入P=3、R=8：新增L_input_value_binding类别，不能标作纯算术错。
- 拍卖全零报价时写bidC=6，而实际bidC=0、valueC=6：L_input_field_binding及其后果——错误把物品给C；不是已证实的平局优先级理解错。
- 独裁者识别选入含“B初始0且不额外记项”背景句的A初始资源规则：严格Gold不选；但原子规则文本夹带B背景会影响零项边界理解，列为需独立复核的任务定义敏感例，不作为已确认的普遍语义失败。

Direct可见：12份规则识别集合错误均含跨主体假阳性，5份命题真假错，5份单项数值错、14份组合数值错；直接数值输出没有过程证据，公式/输入绑定/纯算术的底层归因保持K。不从“答错8恰等于R”推断Direct也发生了同一种内部错误。

这次监测缺陷与零项规则文本混合均为Benchmark自身问题，已写入ISSUES/DECISIONS；没有删错、悄悄改Gold或把敏感性成绩改称主结果。CGPR必要性不能由这些样例确认，仍只推进第一阶段。

# 本轮真实错误分析

共有97份严格评分错误响应；错误不等于独立错误机制，配对问题和同模板可能重复。逐份原始规则/状态/问题/响应/Gold/受影响编号/证据保存于results/phase1_pilot_v04/reviewed_errors.jsonl及phase1_pilot_error_review_packet.md。没有额外模型调用标注，无独立人工裁决。

|可观察标签|Direct|Structured Steps|
|---|---|---|
|A output protocol/answer shape|32|37|
|B rule identification|11|2|
|C condition truth/applicability|0|0|
|D payoff recipient/scope|11|2|
|E payoff formula|0|0|
|F payoff combination|0|0|
|G dependency/order|0|0|
|H transfer/redistribution|0|0|
|I pure arithmetic|0|0|
|J classical-memory interference|0|0|
|K unreliably attributable cause|25|1|
|L visible input field/value binding|0|2|

上述标签可多选。A是JSON/协议/答案格式；B是规则集合选择不符；C是明确命题真假不符；D是可从原文直接核验的他人收益规则被选入目标账户。E公式、F组合、G依赖/顺序、H转移再分配、I算术、J经典记忆干扰只有可见推理提供证据时才赋予；不能因为数值错就自动给I，不能从答对猜测内在理解。

K保留不可可靠归因的底层原因。即使B/D可见，也不证明模型“没有注意目标”或某种内部机制失败。直接答案几乎没有过程证据，更应限制因果判断；结构化解释也只是可观察文本。

有1份严格协议错误可在离线单独解码最后answer对象后与Gold匹配。典型现象是explanation中的引号未转义（未发生输出截断）；这类错误主分数仍计错，同时单列恢复敏感性，不能解释为数学不足，也不在运行时修复后重算主成绩。每份恢复记录not_primary_grade=true。

当前错误分布不能直接推出CGPR必要性：本轮没有生成或执行Rule IR，没有足够证据判断“可执行但语义错误程序”的比例。识别、条件、账目归属与协议的误差应分别诊断。对本轮未观察到的类型只可写未在此样本中确认，不能说模型不会犯该类错。

完整A—K及新增L分类、严格与内容两口径计数见error_taxonomy.csv。0仅表示没有足够可观察证据赋类，并非模型没有该错误。对因果未知K与可见错误类型可同时标注。

恢复口径：早期仅对象恢复字段记录1份正确answer对象；完整事后适配另处理3个bare bool的损坏外层JSON，共4份外层格式失败。统一事后表以posthoc_content_sensitivity.json为准，均不替代主分。
