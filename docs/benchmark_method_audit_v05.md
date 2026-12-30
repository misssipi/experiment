# 第一阶段方法补读与评分器代码核验（2026-12-13）

本轮只研究评测可靠性、对照构建和统计设计；没有重启CGPR算法查重。已有RuleArena、LogicGame、RuleTrek、RuleWeaver、GAMEBoT等核验深度见benchmark_related_work.md，不重复下载后冒称新增阅读。

|来源|本轮实际读到哪里|对项目的影响|未完成项|
|---|---|---|---|
|[Gardner等，Contrast Sets，Findings EMNLP2020](https://aclanthology.org/2020.findings-emnlp.117.pdf)|官方全文§2.1–2.4定义/构建，§4.2–4.5、Table2–3的实验及人类检查；附录仅定位|专家列出现象、局部修改、模型中立构造，以及整个集合均答对的consistency已有。本项目成对收益诊断是领域适配，不能宣称新算法|未逐条审完10数据集附录，也未复现实验|
|[Mirzadeh等，GSM-Symbolic，ICLR2025](https://proceedings.iclr.cc/paper_files/paper/2025/file/ec2e7a896f8250986b3907f57621ce94-Paper-Conference.pdf)|官方全文§3.1模板/域/校验、§3.2设置、§4实验设计及相关图；附录算术控制未通读|一个模板的多次数值实例不等于多个独立模板。变体、数字幅度与条款数应分开。其关于内在推理的强解释不能直接迁移为本项目结论|作者完整数据/代码未运行；不采用模型答不对就删题的质量筛选策略|
|[Długosz等，The Importance of Being Statistically Earnest，arXiv2605.28700v3](https://arxiv.org/abs/2605.28700v3)|官方PDF§3.1–3.6，尤其两种GLMM公式、模板聚类重采样/多重校正；§4和Limitations，附录D部分对照表|重复模板观察有相关性；数字负荷与Prompt形式可混杂。变量绑定、算术与格式干扰须基于分案证据，不能统一推断“没有推理”|原文称EMNLP2026录用，尚未与正式会议记录交叉确认；未运行作者仓库，未读完41页附录|
|[Hugging Face Math-Verify](https://github.com/huggingface/Math-Verify/blob/main/src/math_verify/metric.py)|实际下载并完整读metric.py（4146 bytes），核对math_metric→parse→verify调用、默认precision、聚合及Known issues注释；README网页也读到抽取流程|现有评分库自己指出可能把待化简表达式误算为正确答案。当前域只接受精确数值及有限包装恢复，不提取任意片段/表达式，也不自动完成运算|没有完整审计parser/grader依赖、未安装/运行库、不把一个文件阅读称为全库代码核验|

Math-Verify快照内容SHA256：`957a81ee8d0328e9e069b57f29454f3255adc9031028d78e8ce3c989317d9814`。这是取回内容的哈希，不是假称固定了上游commit。公开下载最初遇到网络沙箱与IncompleteRead，归档实际成功/失败见references/benchmark_methods_20261213/manifest.json；网页读取不伪称本地完整归档。

方法取舍：CheckList的MFT/INV/DIR和Contrast Sets已提供行为测试范式；SCAN/CFQ等已研究组合划分。收益规则原子化、依赖、独立答案、程序评分以及以上方法的组合并非新算法。当前可能有价值的是明确收益主体和输入绑定、单项/组合的成对测量、非默认结算契约与可复现精确评分的联合资源。是否足以形成Benchmark贡献仍须多模型真实结果、近邻代码比较及局限支持，不能只凭经济博弈场景不同作创新声明。

统计方案先采用模板/对照家族聚类Bootstrap及分层结果；六家族样本有限，明确家族敏感性。没有复制原论文的显著性数字来当本项目结果。正式数据冻结前固定指标与Prompt；有限测试、有限病例和同Agent多实现都不能替代普遍语义正确性证明。

归档补充：README取回文本在句中截断，已标partial_text_snapshot；metric.py是可解析且与官方网页末尾一致的完整单文件。3篇新增PDF均未通过完整性检查，因此没有计入新增本地完整PDF数量。官方网页/PDF解析工具实际阅读的上述方法段落仍可核查。
