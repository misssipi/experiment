# 当前v4复现及正式执行边界

本轮72真实开发数据已落盘，离线analyze_cross_model_validation.py、estimate_formal_cost_v4.py可复算。原始源码/协议/请求快照在cross_model_v4_preflight。协议/SAP发布后不再改，旧构建/prepare脚本不能覆盖冻结配置。当前107工程测试；正式runner默认dry-run，另需独立approval.json和--batch 1/2及已发布SHA；无审批不读Key。已有72取代20兼容，不重复调用。

---

# 本轮复现状态补充

本轮12次完成且已关闭，勿再--execute。离线analyze_protocol_confirmation.py仍可用原v3评分复算；audit_confirmation_and_formal_inputs.py涉及调用时文件一致性检查，文档后续添加状态导致当前文档哈希变化时应对照preflight/source_snapshot，不能误判调用时漂移。源码快照、12原始SHA与评分齐全。正式runner新增--batch及外部批次审批门；缺审批/冻结不会读Key。新task_answer_protocol只作PROPOSAL的手写fixture测试，未用于真实评分。101项测试通过，不代表发布门通过。

---

# 可复现运行指南（2026-12-13）

Python解释器：C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe；核心构建、HTTP、评分、统计仅用标准库，制图可选依赖锁在requirements-figures.lock。无可用Git commit时使用source_sha256与快照，不伪造提交。已执行101项工程测试。

离线检查：scripts/validate_formal_candidate.py；scripts/final_benchmark_audit.py；scripts/audit_formal_baselines.py；scripts/record_candidate_tests.py。它们可用私有答案，不能导入模型推理进程。当前数据SHA256 cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b。

48次原协议已完成并关闭，勿再次--execute；离线可运行analyze_protocol_retest.py与audit_retest_results.py复算，但后者关于当前源代码的比较应对照调用时source_snapshot。新确认默认只运行run_protocol_confirmation.py dry-run；只有新明确授权后才加--execute，结果用analyze_protocol_confirmation.py。未授权时不得沿用旧剩余重试额度。

新确认通过后，freeze_benchmark.py生成真正v1.0发布和私有源代码快照；未通过或不存在证据则拒绝，不造freeze文件。发布后不要重新运行prepare或build覆盖实验配置。

正式多模型另批：独立approval.json绑定请求哈希与金额/尝试帽；默认run_formal_experiment.py只校验清单。--execute还需发布清单及协议门通过；用共享检查器记录每份输出，独立进程拒绝Gold读取。完成后analyze_formal_experiment.py离线评分，缺真实响应不会生成假成绩；部分结果必须显式标诊断。

冻结后发现缺陷用新版本+更正报告，禁止看正式结果更改题目、答案、Prompt或评分。2419是总库，不是正式运行题数；正式固定选择1049，具体分区见冻结报告。
