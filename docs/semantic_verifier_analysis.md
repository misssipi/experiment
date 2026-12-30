# 语义验证器状态

2026-12-13：尚未实现或评估独立语义验证器，无准确率/误报率结论。

本轮source_span检查只确认字面出处；既不能证明约束正确，也不能证明IR忠实。两种候选结果不同只用于选择待检查状态。私有ledger/reference及答案禁止接入运行时反馈。

后续V1同上下文审查、V2隔离提取、V3先证据后约束、V4确定性局部关系检查可逐级比较；不必立刻实现全部V1–V5。每条关系记录constraint_id、source_span、applicability、expression、provenance、verification_status；支持不足则弃权。不假定外部奖励场景全局守恒。


## 2026-12-13 已授权阶段收尾

阶段收尾：仍未开展独立语义验证器可靠性测量。Oracle选择诊断绝不能记作验证器检测率。source_span存在检查仍只是出处，不是正确性判断。
