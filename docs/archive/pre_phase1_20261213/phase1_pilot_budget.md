# 下一批真实Qwen开发评测：待授权

已冻结计划configs/phase1_pilot_plan.json与144条公开请求configs/phase1_pilot_requests.jsonl。数据哈希53c098d1b34f8363c0e3d67d7c26a8eb7cf0dcd00f40c59688aed2520255fb62；请求哈希d3319788152dea3e7afe651af6b5fae9534141a7748ceefde0d6c062f7d8ec12。

- 模型：qwen3.7-flash-2026-07-15，千问AI平台；沿用已验证Base URL，但本阶段须新授权，不使用旧IR余量。
- 样本：6游戏×3模板×4任务=72题，18组；每模板选1状态，Direct/step_by_step配对。只作开发预实验，不是全开发或正式多模型成绩。
- 正常请求144；含重试硬上限160；建议费用硬上限5元，串行6RPM（约24分钟以上，受延迟影响）。temperature0/max_tokens2048/enable_thinking=false，不启用原生Schema。
- [官方模型页](https://platform.qianwenai.com/docs/models/qwen3-7-flash)于2026-12-13重核：≤32k输入0.2/输出0.8元每百万tokens；最高阶梯1.2/4.8。若每次约1500输入/700输出，144次短上下文原价约0.12384元；这只是规划估计，不是已测Token或账单。
- 按完整公开Prompt UTF8字节代理+8192输入预留、2048最大输出、最高阶梯计算，144次初始保守预留约3.0326520元；重试和未知失败保留占用，不折算为真实支出。
- 当前enabled=false、authorization_status=pending_new_explicit_budget。执行入口已实现并完成授权前阻断测试，无新增调用。不能把历史40次/2元的余量转作本批。

预算只涵盖这批Qwen，不包括其他家族或正式实验。其他模型需要官方接口/功能/价格核验和独立预算；平台列出模型不代表本账户已具备调用权限。
