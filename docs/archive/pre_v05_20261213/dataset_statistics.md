# 开发数据统计（程序实测）

来源：data/phase1_development/manifest.json；scripts/build_phase1_development.py可重建。

|指标|值|
|---|---|
|records|292|
|groups|60|
|templates|18|
|games|6|
|canonical_records|240|
|rule_order_variants|52|
|rule_text_paraphrases|0|
|exact_question_duplicates|0|
|duplicates_ignoring_rule_ids|0|
|unique_game_state_pairs|49|

任务：identification/single/combined/condition各73条。游戏：{"public_goods": 48, "trust": 48, "ultimatum": 48, "prisoners_dilemma": 56, "dictator": 44, "auction": 48}。规则块分布按18模板统计：1块2模板、2块12模板、3块4模板；块不等于原子。

独立结构数、原子数分布、依赖深度分布均null（未标注），不从模板数猜测。60组保留模板身份；忽略模板看game+state只有49种。18模板只是明确文本/机制分支ID，不是18独立算法结构。52重排题不增加独立状态。

去重对照：旧v0.1 180题/3模板/57不同状态/9去ID重复；v0.2 48题/3模板/12状态；本版292题/18模板/60模板状态组/49去模板状态，去规则编号后精确问题重复0。未完成语义近重复聚类，不能以精确重复0证明题目完全独立。

SHA256：4143f40e615e8f4412cbcdd38781a230ff346042893f9daac6fcd70e8b2b04ca。正式测试集0条，规则改写真正配对0组。

## 当前开发修订v0.4
原292题保留。新432题=18模板×6状态×4任务，108模板状态组，90种去模板game+state，四任务各108；忽略编号后精确问题重复0。本轮72题来自36组，不是72独立结构。规则计数改为单主体记账项与中间量分开，具体复杂度和17/10/12/16/4种表示签名口径见template_diversity_audit.md，不称语义独立结构精确数。

最新范围说明：432题及全部108模板状态组仍为开发；本轮调用样本72题/36组。Oracle随机检查按1800次抽查计，不当作1800种独立结构/独立样本。候选正式数据未生成或冻结。
