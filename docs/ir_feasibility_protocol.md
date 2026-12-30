# 冻结的IR可行性实验提案

2026-12-13，尚未联网运行。数据data/development_v02/manifest.json固定12组合任务（每博弈4边界状态，3模板）；总切片48题增加了识别、条件、单项和组合。不是12种不同结构；不得用于结构泛化结论。

三模式：A同一协议单次完整生成，无原生格式约束；C同协议＋严格JSON Schema；E在C上加与博弈模板隔离的装置计数格式示例。所有模式temperature0、Thinking关闭、max_tokens2048，同一模型快照，同一原文/状态/合法域。比较格式、SSA/出处、可执行与离线收益，语义等价仍需更广状态验证。

36请求已写configs/ir_feasibility_plan.json，含提示词版本与数据SHA256；runner为scripts/run_ir_feasibility.py。默认prepare-only，--execute还要求本机配置phase=ir_feasibility及授权金额。最多40网络尝试（重试也计），上限2元；缓存复用不算新调用，断点复跑不得重置SQLite账本。

不做A–E全部笛卡尔积。若C/E依旧不可执行，再基于真实错误决定是否做D执行反馈或B分阶段；额外调用须单独预算。当前不能宣布任一方式最优。
