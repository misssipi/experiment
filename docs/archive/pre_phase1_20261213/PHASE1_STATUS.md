# 第一阶段当前状态

2026-12-13：已落实用户优先级调整。**第一阶段未完成，多模型正式评测未开始。**

- 本轮实际新增：9篇全文归档/提取、17行23列对比；方法中立数据292条记录、60个模板状态组、49种去模板的game+state、18个模板ID、6种博弈；独立公式与流水账、严格JSON评分及模板配对bootstrap；144请求预实验清单和默认禁用的执行入口。
- 答案检查：60开发组收益交叉验证无差异；固定种子1800合法状态两实现一致，测试内检查适用的守恒关系；8个手算期望例。42项工程测试通过。没有独立人工全量审核。
- 数据口径：240规范题+52规则顺序变化题；四类任务各73题；49种去模板状态不是60种不同数值状态；18模板不等于18独立依赖结构。暂无规则改写与正式OOD。
- 本轮新增真实模型调用0、费用0；历史Qwen IR结果保留，不迁移成新题成绩。72题×2提示的下一批已准备，等待独立预算授权。
- CGPR/验证器/反事实探测/修复转为Deferred Research；不删除旧成果，不作为开发数据生成或评分依赖。

证据：data/phase1_development/manifest.json、results/phase1_data_audit/crosscheck.jsonl、results/local_tests.txt、configs/phase1_pilot_plan.json、benchmark_related_work.md。开发数据SHA256：53c098d1b34f8363c0e3d67d7c26a8eb7cf0dcd00f40c59688aed2520255fb62。
