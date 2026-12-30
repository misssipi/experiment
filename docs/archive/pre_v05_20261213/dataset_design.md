# 数据设计与划分

当前版本phase1-dev-v0.3：292条记录、60个模板状态组、49种去模板的game+state、18个模板ID、6种博弈。生成脚本scripts/build_phase1_development.py，公开模板src/phase1_games.py，答案实现scripts/phase1_oracle.py，种子20261213。按模板→合法状态→规则编号→任务/问题→私有答案生成，原180和48不覆盖。

公开输入data/phase1_development/samples.jsonl；私有答案data/private_gold/phase1_development.jsonl。Prompt通过六字段白名单投影，只发送规则、参与者、状态、问题、格式、公开约束；不发送group/模板/难度、激活答案、依赖图或Gold收益。训练污染无法保证没有；经典参数和设计扩展都必须依据当前文本计算。

60组×4任务=240规范题；13组各增加4任务的规则倒序版本=52题；倒序保持rule_id和语义不变，是文本顺序控制，不是规则改写。无单规则倒序伪重复。自然语言规则语义有18个模板版本；重排仅增加呈现，不增加规则语义模板。

划分文件split_policy.json当前仅development。未来ID正式集可共享开发模板但必须明确共享程度；组合/结构OOD必须隔离组合或结构族；改写集与原始版本同group；反事实规则指明确替代机制，不是Gold生成反馈；跨博弈集需保留整类机制。当前18模板全部已用于开发，不能事后改名为未见模板。任何未来正式样本先完成去重/关系审计与冻结，不随机切分这些近重复题冒充OOD。
