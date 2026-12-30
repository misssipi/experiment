# 检索与访问日志

2026-12-12，检索截至本轮访问日期；优先原始arXiv、ACL和作者仓库。搜索引擎的“几个月前/抓取日期”不作发表日期；以原始页面版本信息核对。

|实际检索词/访问|得到的线索/核查动作|状态|
|---|---|---|
|CLOVER Divide and Translate 2410.08047；CLOVER Divide Translate github 2410.08047|arXiv v2、ICLR与Hyun-Ryu/clover|PDF下载；方法和源码部分核查|
|VERGE Hedge PrefRAG neuro symbolic semantic verification|VERGE 2601.20055、PrefRAG ACL2026|一手全文入口后续打开|
|Hedge autoformalization semantic errors counterexample LLM|Hedge 2612.10817，及两篇2026-10自动形式化线索|Hedge v1下载；新线索正文定向核对|
|明确访问Logic-LM、Logic-LM++、RuleArena任务指定ACL URL|核实标题/作者/出版位置；下载PDF|成功|
|metamorphic testing mutation testing distinguishing test generation financial contracts Marlowe Catala|跨领域候选|检索结果不足，后续改用具体题名|
|business decision tables MC DC test generation rule interaction verification|规则交互及覆盖线索|仍需补查MC/DC与组合交互测试|
|counterexample guided inductive synthesis program repair distinguishing inputs semantic verification|CEGIS、MaxSAT修复、reference implementation前提|原始2502.07786摘要核对；其他仍为线索|
|metamorphic testing survey Segura Fraser Sanchez McMinn 2016|找到Segura等综述，纠正检索词作者猜测：该综述作者为Segura/Fraser/Sánchez/Ruiz-Cortés|已链接作者存档，未全文精读|
|Catala programming language law examples tax verification 2021；Marlowe financial contracts static analysis 2018|Catala与Marlowe不同年份版本|Catala全文结构已见；Marlowe确认FC2020论文，未混用2018版本|
|decision table verification overlap missing rules SMT DMN Calvanese 2016；mutation testing survey Jia Harman 2011|DMN 1603.07466与TSE变异综述|一手PDF/作者页入口核对|
|Logic-LM++ github Kirtania Gupta；VERGE 2601.20055 github；2612.10817 github|未获得可确认作者官方实现|不声称不开源|
|arXiv HTML 2610.30059v1、2610.20573v1|无oracle规格验证与机械忠实性检查|正文局部已读，完整方法/附录待续|

失败/替代记录：首次沙箱Invoke-WebRequest无法连接，按权限流程获准后PDF成功下载。GitHub API三次文件树请求限流，公开codeload归档下载成功。全文存在并不等于已逐页读完，阅读状态明确记录在reproducibility_review.md。

待扩展：经济博弈收益基准候选全表；传统fault-based/interaction testing；独立测试生成与变异选择的2024–2026论文；规则引擎/Drools/金融合约验证全文。当前不能宣称检索穷尽。


## 2026-12-13 本轮更新

实际检索：site.platform.qianwenai.com Qwen3.7-Flash base_url；官方llms.txt→模型/Thinking/结构化输出/Chat；NIST combinatorial testing；Fraser Zeller mutation driven generation；metamorphic testing financial software payoff functions；metamorphic testing smart contracts token transfer；rule interaction testing business rules。一手来源与阅读深度见api_setup.md和novelty_followup_20261213.md。首次百炼structured-output旧URL返回404，改用用户指定千问官方新文档；没有沿用猜测URL。


## 2026-12-13 已授权阶段收尾

补查金融/合约：metamorphic testing financial software payoff functions；smart contracts token transfer；business rules test generation。核对IBM ICST2015作者页、Rahman/Izurieta2023方法/实验、2501.09955方法。Contrapuntal §3–6及Mechanical Verification §6案例继续定向阅读。

## 2026-12-13 第一阶段检索补充
检索RuleArena/LogicGame/RuleTrek/RuleWeaver/GLEE/GTBench/GAMEBoT/GovSim/CoopEval/TMGBench、LLM Game Rule Understanding、Game-theoretic LLM；补查FinQA/TAT-QA/GSM8K/PoT及四类经典博弈。渠道：ACL Anthology、arXiv、NeurIPS proceedings、作者GitHub/项目页、HF数据卡、AAAI出版页。9份新增PDF成功落盘；AIIDE PDF HTTP失败、eScholarship反机器人页面，未绕过。新下载清单references/phase1_manifest.json；阅读深度和待核实项见benchmark_related_work.md。当前是定向补检，非声称完整系统综述。


补查多家族官方目录Qwen、DeepSeek、GLM、Kimi的模型ID/结构化能力/价格；仅公开文档阅读，未探测账户权限或发模型请求。详见model_candidates.md。补核CoT 2201.11903与PAL PMLR2023官方元数据，未作为全文已读。

## 本轮Benchmark方法补核
官方ACL/PMLR PDF补读Gururangan2018 §2–3、Feng2019 §2–4、SCAN2018 Experiments1–3。CFQ官方代码README确认，OpenReview挑战阻塞全文；未绕过。阅读深度及对本基准的限制见benchmark_methods_followup_20261213.md。未进行CGPR专项新查重。


## 2026-12-13 v0.5：协议、对照与统计专项检索

查询官方ACL Contrast Sets全文、Apple/ICLR GSM-Symbolic方法、arXiv2605.28700v3统计重评，以及Hugging Face Math-Verify评分源码。并核实千问Qwen3.7-Flash、DeepSeek-v4.1-Flash-1017、GLM-5.1、Kimi-k2.6模型页及Thinking/API参数文档。记录官方价格和版本/别名区别，不用网页目录证明账户可用。

Contrast Sets从此前摘要核验升级至§2与§4；Math-Verify已实取metric.py并完整读流程。GSM重评实际读§3.1—3.6、统计公式、实验及局限，不称通读41页。新论文明示录用信息未单独核实，引用arXiv版本。没有开展CGPR新检索或模型调用。阅读深度表见benchmark_method_audit_v05.md，下载清单references/benchmark_methods_20261213/manifest.json。


## 2026-12-15 轻量模型方向定向更新

查询、来源、版本差异、方法阅读深度及未核实项见lightweight_reasoning_literature_review.md；含2026 PTC-Decoder/PA-Tool/Artifact Distillation及模型官方卡。无代码复现、无付费模型文献裁判。
