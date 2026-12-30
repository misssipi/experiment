"""Append dated evidence/status without overwriting historical research claims."""
import csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
MARK='## 2026-12-13 本轮更新'
updates={
'PROJECT_STATE.md':'''已恢复上下文，用户改用Qwen3.7-Flash并授权≤5次初测。千问平台官方接入核实，.env本机配置且忽略。累计5次网络尝试：3次沙箱URLError、2次成功。简单原生Schema通过；1份真实信任IR因重复target及非原文source_span未通过本地校验，不能计可执行语义错。已知用量247输入/409输出，短上下文估价0.0003766元；含未知失败的保守预留0.0627360元，不等于账单。额度次数已用尽，禁止继续云调用直到下一阶段金额授权。

全量数据审查：180记录、3模板、57种不同博弈状态、9条去ID问题重复，独立ledger零不一致。补合法域与执行器/评分校验、带出处SSA预处理和依赖推导、持久API预算/缓存。26项工程测试通过；不是模型能力结果。原数据未覆盖。查重补充见novelty_followup_20261213.md，原创新性结论仍未成立。当前未完成：基准v0.2、12–20样本IR比较、基础评测、真实语义错集、机制实验及最终方法选择。''',
'DECISIONS.md':'''D008：本轮授权取代默认云调用关闭约束，但仅限用户确认的千问平台初测≤5次及本机0.1元上限。已用5次，不因费用低自动扩大。
D009：保留v0.1历史数据与负结果。新增合法域但不重算包装旧成绩；180记录不能算180独立结构，57种状态是实际统计。
D010：将激活/感染/传播测试归已有技术，不作原创。增加通用传播变异与组合覆盖对照，最终方法暂不定型。''',
'EXPERIMENT_LOG.md':'''AUDIT-004：scripts/audit_benchmark.py全量180记录，57不同状态、9数值问题重复，ledger与标准答案0差异；结果results/benchmark_audit/v0.1.json。
ENG-005：新增测试第一次SQLite未关闭导致Windows清理失败，修复连接生命周期后26测试通过，results/local_tests.json exit0。新短路缺陷修复有回归，不归为模型错误。
API-001：官方qwen3.7-flash-2026-07-15，temperature0、enable_thinking=false、max_tokens2048，原生json_schema。尝试1–3沙箱URLError，4简单JSON成功（20/9tokens），5信任IR成功返回（227/400tokens）但本地出处/SSA校验失败。原始脱敏响应和SQLite保存，API费用为估算而非账单。无更多调用。''',
'NOVELTY_STATUS.md':'''新增NIST组合测试、Fraser/Zeller传播变异测试、银行/众筹蜕变测试以及IBM业务规则测试证据，见novelty_followup_20261213.md。CGPR算法差异证据仍不足，完整开发No-Go；当前允许修复可靠基线及不使用Gold的工程准备。''',
'CLAIMS_AND_EVIDENCE.md':'''新主张：180记录包含57种不同状态、9条数值问题重复；支持为全量脚本与源哈希，状态已核验。新主张：千问原生Schema已可用；支持1次简单Schema与1次字段合法IR；限制后者未通过SSA/出处，不能称语义正确。CGPR额外收益仍无证据。''',
'NEXT_STEPS.md':'''先完善v0.2公开规则/任务，保持规模并去重复，建立原子与依赖标注规范。冻结12–20样本及A–E最小比较，再申请下一阶段金额。当前5次初测已耗尽；不再次执行未缓存云调用。继续补完近邻源码及金融MR正文证据，不能提前关闭查重。''',
'ISSUES.md':'''API密钥/服务商问题已解决，密钥不输出。初测5次额度用尽，后续金额尚未批准。Schema合法不能限制重复target或保证source_span来自原文，下一轮需协议/格式示例/反馈比较。尚无真实可执行语义错，后续机制及验证器实验仍受阶段门约束。''',
'literature_review.md':'''新增跨领域定向方法阅读与八问回答见novelty_followup_20261213.md。Fraser/Zeller ISSTA2010覆盖激活、感染、传播和区分断言；CIT与银行/众筹MR都有先例。当前不得把这些通用机制宣称原创。''',
'search_log.md':'''实际检索：site.platform.qianwenai.com Qwen3.7-Flash base_url；官方llms.txt→模型/Thinking/结构化输出/Chat；NIST combinatorial testing；Fraser Zeller mutation driven generation；metamorphic testing financial software payoff functions；metamorphic testing smart contracts token transfer；rule interaction testing business rules。一手来源与阅读深度见api_setup.md和novelty_followup_20261213.md。首次百炼structured-output旧URL返回404，改用用户指定千问官方新文档；没有沿用猜测URL。''',
'novelty_audit.md':'''本轮八问的证据与反证见novelty_followup_20261213.md。新增Fraser/Zeller使“激活＋传播的行为区分测试”进一步明确属于已有方法；金融MR已有应用先例。候选贡献仍须在真实错/未见算子和同预算通用变异基线上检验，当前不宣称查重完成。''',
'research_gap.md':'''进一步排除“激活/感染/传播测试”为新点。真正待检验的是原文支持的收益交互语义，能否在相同信息和执行预算下改善错误假设排序及有效探测；若通用变异传播已覆盖则退回领域适配/基准实证。''',
'method_selection.md':'''初次Qwen功能IR未达到本地可执行性；先完成Schema/SSA/出处协议基线，不由1份失败确定增强算法。传播变异与t-way覆盖加入必要对照，暂无最终方法/Go结论。'''}
if __name__=='__main__':
    for name,text in updates.items():
        p=ROOT/'docs'/name
        old=p.read_text(encoding='utf-8')
        if MARK not in old: p.write_text(old+'\n\n'+MARK+'\n\n'+text+'\n',encoding='utf-8')
    p=ROOT/'docs/related_work_matrix.csv'
    with p.open(encoding='utf-8-sig',newline='') as f: rows=list(csv.reader(f))
    names={r[0] for r in rows}
    mappings={'NIST SP800-142':{},'Fraser Zeller ISSTA2010':{'error_model_test_generation':'E','error_propagation':'E','cost_budget':'P'},'Banking MR 2023':{'metamorphic_relations':'E','transfer_redistribution':'P'},'Contrapuntal Languages':{'formalization':'E','semantic_consistency':'E'}}
    for name,values in mappings.items():
        if name not in names:
            rows.append([name,*[values.get(d,'U') for d in rows[0][1:-1]],'docs/novelty_followup_20261213.md'])
    with p.open('w',encoding='utf-8-sig',newline='') as f: csv.writer(f).writerows(rows)
    print('Updated dated records and evidence matrix; no model calls.')
