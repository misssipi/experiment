# 2026-12-14 用户暂停恢复；撤回此前余额与充值建议

最新用户要求先暂停正式实验恢复及充值建议。所有执行开关继续关闭，本轮仅离线预算算术核查。此前30.04/31元、51.88元是多重压力情景加运营预留的目标，不是费用期望或最低余额要求，已撤回作为充值建议。同口径费用期望为完整A15.27元、B300约5.35元；原15.33对应更早的剩余清单。高价档与Token压力叠加显著放大Qwen账本，必须重新审查适用性和预留政策，不用更多充值掩盖。详见docs/budget_basis_correction_20261214.md。下方所有恢复授权申请与充值目标均为已暂停的历史提案，不应执行。本次无账户查询、无模型调用，不请求新授权。

---

# 禁用的恢复配置检查

本轮只执行不读Key的dry-run：

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/run_formal_revision_v3.py
```

当前--execute会拒绝。不得手改enabled/readiness绕过批准、余额字段、代码哈希或旧closed记录。新运行器输出results/formal_revision_v3，与旧results/formal_provider_v2_parallel分开；复用清单包含116条已保存响应，4680待执行清单不重发这些题。当前计划与审批SHA见configs/formal_revision_v3/plan.json和approval.json。

新账本暂仅离线fixture检验，不称真实网络端到端已验收。初次试跑首批仍受140尝试/5元子门约束。余额检查的官方新窗口起点必须与批准计划verified_official_baseline_cny精确一致；若变动则停并核对，不吞掉预窗下降。千问需事先登记verified_qianwen_balance_cny≥30.04，否则拒绝。余额上涨不重置预算。
