# 本轮四模型开发授权已执行

已正式冻结Benchmark v1.0。本轮72开发响应、72网络尝试，严格PC65/72、合法提取70/72；2不可解析，5份触发保守提取。六设置详细结果见cross_model_protocol_validation.md。在线离线全量一致=True；系统性不可解析=0；语义正确率未参与门槛。输入49565、输出13634 tokens，忙时无折扣原价估算0.1829996元，保守账本0.2634416元（非账单）。本轮授权结束后关闭，不能转用余量。

数据规模及原始内容不变：2419/60模板/420状态组/300关系，376Dev/2043heldout，1049固定正式=580核心+469辅助，284完整正式关系/0单侧/16仅Dev。历史144、48和12响应及旧评分不覆盖。当前107项本地工程测试通过。任务书1、2已达范围验收；3发布验收完成。CGPR继续第二阶段。

本轮72已经替代旧20兼容请求；正式剩6294正常（120+6174），最多6924尝试（132+6792），不是重复6314。正式未授权/0调用；建议正式145元帽，本轮最多5元纳入同组150元规划，旧历史批次另列。实测缩放的正式预期20.96845152242913668553693905元、保守情景61.63554389529113507122936297元；5000输入参考情景106.35811元，不是实测均值。Key已通过四模型Stage A，无需新增Key；参数内部实现和别名长期不漂移不能证明。

恢复入口USER_CROSS_MODEL_DIRECTIVE_20261213.md、cross_model_protocol_validation.md、model_compatibility_report.md、BENCHMARK_FREEZE_REPORT.md和NEXT_STEPS。不要重新执行已结束的历史或本轮开发批次。

---

# 本轮授权已执行关闭；正式仍未授权

12次真实确认已执行，输入8158/输出4386、原价估算0.0051404元、保守账本0.0308424元（非实际账单）；未重试、未使用缓存、未越16/1。configs/protocol_confirmation_v31/plan.json现completed/disabled。正式Batch0/1/2均未授权或调用。模型接口核验与Thinking/Schema差异见api_compatibility_audit.md，Token及Batch0独立预算见formal_experiment_budget.md。

---

# 当前实际授权边界

原144请求旧pilot结束；原48请求本轮授权也已结束。新Prompt12次独立确认待审批；正式6314次计划另批。没有可转用的旧余额。

---

# 当前授权状态更新（v0.5）

旧v0.4的144请求/最多160尝试/5元批次已经结束，不能沿用余额。新24题×2复测独立申请见protocol_retest_budget.md；正式四模型预算见formal_experiment_budget.md，二者当前均未获本轮明确授权。

---

# 下一批真实Qwen开发评测：待授权

已冻结计划configs/phase1_pilot_plan.json与144条公开请求configs/phase1_pilot_requests.jsonl。数据哈希4143f40e615e8f4412cbcdd38781a230ff346042893f9daac6fcd70e8b2b04ca；请求哈希2f64d02ec93d3e701316419f95fc1e09d714c12ab7b5194e7d11689282483dbe。

- 模型：qwen3.7-flash-2026-07-15，千问AI平台；沿用已验证Base URL，但本阶段须新授权，不使用旧IR余量。
- 样本：6游戏×3模板×4任务=72题，18组；每模板选1状态，Direct/step_by_step配对。只作开发预实验，不是全开发或正式多模型成绩。
- 正常请求144；含重试硬上限160；建议费用硬上限5元，串行6RPM（约24分钟以上，受延迟影响）。temperature0/max_tokens2048/enable_thinking=false，不启用原生Schema。
- [官方模型页](https://platform.qianwenai.com/docs/models/qwen3-7-flash)于2026-12-13重核：≤32k输入0.2/输出0.8元每百万tokens；最高阶梯1.2/4.8。若每次约1500输入/700输出，144次短上下文原价约0.12384元；这只是规划估计，不是已测Token或账单。
- 按完整公开Prompt UTF8字节代理+8192输入预留、2048最大输出、最高阶梯计算，144次初始保守预留约3.0509688元；重试和未知失败保留占用，不折算为真实支出。
- 当前enabled=false、authorization_status=pending_new_explicit_budget。执行入口已实现并完成授权前阻断测试，无新增调用。不能把历史40次/2元的余量转作本批。

预算只涵盖这批Qwen，不包括其他家族或正式实验。其他模型需要官方接口/功能/价格核验和独立预算；平台列出模型不代表本账户已具备调用权限。

## 最新生效：用户已授权，清单已整改重冻
用户在USER_PILOT_DIRECTIVE_20261213.md正式授权144正常/160含重试/5元，允许整改后重新抽样；不需再确认。本轮实际使用configs/phase1_pilot_v04/plan.json与requests.jsonl，72题36状态组，初始最高价保守预留3.192588元。原本页上方pending、18组及旧hash为历史申请，已由新版清单取代；不覆盖旧文件。模型、两提示与累计双帽保持不变，.env不输出或改写。

## 本轮预算已收尾
当前v0.4授权已completed/disabled。实际145网络尝试/144响应，1次连接层失败重试；Direct72/Steps73次尝试，成功usage原价估计0.0338944元，保守账本含失败预留0.2257200元。无账单，不把估计称实际扣费；未用额度不能启动新题/模型。
