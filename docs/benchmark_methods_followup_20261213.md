# 评测捷径与结构划分：本轮文献补核

服务任务书1—4，不扩展CGPR专项查重。以下记录实际阅读位置，不把摘要/目录访问写成全文通读，也不迁移其他领域论文的数值作为本项目实验。

|文献|本轮核验|对本项目的约束|
|---|---|---|
|[Gururangan等，Annotation Artifacts in Natural Language Inference Data，NAACL2018](https://aclanthology.org/N18-2017/)|官方PDF；§2只用hypothesis的fastText基线，§3.1词与类别PMI、§3.2长度偏差，Table2/4；未复现代码|应检查任务生成带来的固定标签与词面相关性，不能只看总分。我们的Keyword/Always-Active是规则领域的弱基线，非该论文算法复现。|
|[Feng等，Misleading Failures of Partial-input Baselines，ACL2019](https://aclanthology.org/P19-1554/)|官方PDF；§2实验定义，§3.1/3.2组合标签构造，§4假设加一个premise词的试验；未复现代码|一种简单基线失效不能证明没有其他捷径。因此All Rules从58.33%降到0仍不足以验收，必须保留Majority高分等负面证据。|
|[Lake与Baroni，Generalization without Systematicity，ICML2018](https://proceedings.mlr.press/v80/lake18a.html)|官方PDF；Experiment1随机划分背景，Experiment2按执行长度外推，Experiment3新原语组合设置/结果定位；未审完全部附录和代码|随机数值留出不能替代组合泛化。未来必须分别指定训练/开发已见原子项、新组合及结构留出单位。不能将SCAN的RNN结论直接归于本次Qwen。|
|[Keysers等，Measuring Compositional Generalization: A Comprehensive Method on Realistic Data](https://github.com/google-research/google-research/tree/master/cfq)|Google研究官方CFQ README确认出处/方法入口；OpenReview页面机器人挑战，本轮未读论文方法全文|原子分布与组合分布分别控制值得后续核验。目前不声称已实现其最大组合散度划分或取得可比OOD。|

已下载的LogicGame、RuleTrek、RuleWeaver及GAMEBoT核验深度沿用benchmark_related_work.md。这里的三篇补读不增加“9篇本地新增PDF”的历史统计：本轮通过官方网页PDF读取，尚未落盘归档。区分检索、方法阅读、代码复现三种深度。

当前设计据此采用：六种非LLM基线、按group隔离校准、按模板的配对Bootstrap、逐题标签比例报告、真实出错案例以及正式集暂不冻结。仍缺独立评审、真正语义等价/图同构去重、组合留出验证和多模型复现；当前文献补核不能替代这些实证。

## 诊断测试与统计补充

[CheckList，ACL2020](https://aclanthology.org/2020.acl-main.442/)：官方PDF实际读§2.1–2.2的能力×测试类型框架及MFT/INV/DIR定义，未复现工具。可作为范围/条件/转移基础测试、表达改写不变性和明确方向关系设计依据；这些行为测试不是本项目原创。

[Contrast Sets，Findings EMNLP2020](https://aclanthology.org/2020.findings-emnlp.117/)：官方页面与摘要核实，小幅有意义变动考察局部决策边界；PDF在本工具访问失败，未声称方法正文已读。[CFQ arXiv1912.09713](https://arxiv.org/abs/1912.09713)补核题名/摘要，仍未通读方法；[Dror等统计指南](https://aclanthology.org/P18-1128/)仅官方元数据及方法摘要/检验选择段落定位，未运行作者代码。

GAMEBoT源码目录尝试：沙箱连接失败后已用允许的网络重试，GitHub匿名API限流；没有索取或使用GitHub密钥，没有执行第三方代码，也没有把此次失败标为源码核验完成。可在后续通过正常作者HTML/归档路径补读。
