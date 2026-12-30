# 当前公开语义契约

共同：两人A/B、单轮确定性；参数为0到1000000整数，bool/float非法；有理数精确计算，不舍入；字段缺失/未知/多余非法。不支持空参与者/任意接收集合，没有除零合法情形。

公共物品：multiplier≥1；贡献各在[0,endowment]；先各扣成本，再增值并固定两人均分；各自贡献≥threshold时另获外部bonus。

信任：A初始endowment、B初始0；0≤sent≤endowment，multiplier≥1，0≤returned≤multiplier×sent；A扣送出额，B收增值资金，再由B返还A。returned≥threshold仅A获外部bonus。sent=0只允许returned=0，threshold=0可触发零返还奖励。

最后通牒：0≤offer,minimum≤pot；offer≥minimum接受；拒绝双方0且奖励不触发。接受且offer≥threshold仅B获bonus。pot=0合法，外部奖励仍依条件定义。

threshold可超过可行动上界，表示奖励永不触发。这是题目自定义扩展，不称经典游戏标准奖励。src/state_validation.py只检域，不算收益；推理可用。reference/ledger属离线评测，禁止运行时访问。


## 2026-12-13 第一阶段v0.3补充

新版本与旧规则独立保存，详见game_selection.md/game_rule_system.md和src/phase1_games.py。第二价格平局包含并列报价，优先级A>B>C；全支付时所有人支付；卖方不评测。最后通牒accept是已给定行动，不再由最低接受阈值推测。公共池按权重时零池分0。净收益允许明确收费造成负值；不默认所有游戏守恒。规则显示倒序不改变经济执行语义。所有标准答案为精确Fraction，禁止浮点近似改变标准答案。
