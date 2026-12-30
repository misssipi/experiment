# 复现核验进度

2026-12-12；论文运行结果均未复现。下载证据及哈希见 ../references/manifest.json。

|工作|论文阅读深度|代码/数据实际检查|剩余事项|
|---|---|---|---|
|Logic-LM|框架、执行反馈和实验概述；未读完全部附录|作者 [Logic-LLM](https://github.com/teacherpeterpan/Logic-LLM) 归档904个条目，包含数据、solver和self_refinement.py；未执行，核心修正文件待逐行读|依赖/许可证/原始划分与精确版本核查|
|Logic-LM++|§3、§4、表1/2及错误讨论已核对|官方代码尚未核实，不把同名第三方仓库视为官方|代码发布状态与完整提示词|
|CLOVER|§3、算法1、§4、附录 F/G/H 定向阅读|作者 [clover](https://github.com/Hyun-Ryu/clover) 归档41条目；读 first_order_logic_verification.py、sat_code_verifier.py 1–220与256–395行。verify_candidates_counterexample 在285行起，323/329行把原句和反解释传给判断器。支持AR-LSAT/ZebraLogic的分支已见。|其余任务数据与发布脚本覆盖不同，不能把论文全部任务默认成一键可复现；需查verify prompt、全部solver异常分支|
|VERGE|§3关键段落、§4和附录结构/部分实现说明|官方库未核实|附录E/F完整阅读；MCS实现、软验证准确性和计算匹配复查|
|Hedge|§2–3、式1–3与附录 B–D定向阅读|代码/数据未核实|依赖校准训练流程和反例判定器的具体可得性；不是完全免训练的可直接复用实现|
|PrefRAG|§3–5、附录 A/B及C部分|作者 [PrefRAG](https://github.com/sysulic/PrefRAG) 归档173条目，确有SemanticPref文件；读models/test_RAG_as_fixer-step2n3kb.py，检查utils.py的RAGFixer入口与参数。样本数量未全量复算|Fixer内部检索及提示词、知识库划分与标签质量；不能仅据文件存在声称论文所有数据已重现|
|RuleArena|§3和实验文本片段，附录未读完|官方代码尚未核实|补查数据标注/参考工具是否使用oracle信息及代码|

PrefRAG入口核验：测试脚本82行读取gold_answer并用于打印/结果记录；125行传给Fixer的是NL_story和program，所查函数签名也未接收gold。**不能根据同一评测脚本读取答案就指控运行时泄漏**。这也不替代完整调用链审计。

GitHub API文件树请求返回共享出口速率限制，改用codeload公开HEAD归档。下载归档不执行其中代码；保存本地SHA256，但上游commit ID尚未确认。部分脚本会执行生成Python，本项目不照搬该执行边界。

矩阵代码：E=有明确实现/方法证据；P=仅部分涉及；U=尚未核实或所读段落未见，**不能解释成不存在**；C=本项目提出但未实现/验证。19列与长期指令一致。尚无足够证据填“全文明确未涉及”类别，保守使用U。


## 2026-12-13 ??????

CLOVER models/prompts/AR-LSAT/verify.txt?176???????????????solution??????Yes/No???????Gold?????PrefRAG utils.py 352?378?RAGFixer???????????/???????union????dspy ChainOfThought??/???????Gold?????????????????Logic-LM self_refinement.py?142????????/??????????????????????????????????????????
