# 任务书—交付对应

原件《任务书.docx》；全文提取见 taskbook_extracted.txt；原件/长期指令SHA256见 input_manifest.json。任务周期2026-11-09至2027-05-07。

|任务书原文要求（简写）|对应交付|当前状态|
|---|---|---|
|1 调研规则推理、计算、博弈决策、基准，明确路线|literature_review.md、novelty_audit.md、19维矩阵、method_selection.md|第一轮已做；查重未关闭|
|2 代表性经济博弈，规则识别/单项/组合数据|scripts/build_development.py、data/development/|三博弈60状态180开发记录；仅三个模板，识别任务过于简化|
|3 数据生成、答案校验和输出评判可复现|独立reference、受限runtime、evaluate.py、tests|14测试通过；正式基准与人工复核未完成|
|4 多种代表模型评测与错误因素分析|results/local_smoke/、baseline_error_analysis.md|仅本地0.6B冒烟；不是多模型评测|
|5 基于错误分析增强并对照验证|method_selection.md、未来核心机制预实验|未进入；当前不预设CGPR有效|
|6 统计总结、论文、整理数据代码结果|实验/证据日志、未来统计与论文材料|建立记录；正式统计与论文未做|

未发现任务书与当前免训练方向的实质冲突。Benchmark和实证是必须交付，算法原创是希望探索的目标，不应反客为主。
