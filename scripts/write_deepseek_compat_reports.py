"""Generate reports from real saved outputs only; makes no network requests."""
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
MARK='2026-12-14 官方24次兼容性完成：工程通过，正式仍暂停'

def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def write(path,text):
    p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
    if p.exists()and p.read_text(encoding='utf-8')!=text:
        h=hashlib.sha256(p.read_bytes()).hexdigest()[:12]
        archive=ROOT/'docs/archive/deepseek_compat_20261214'/f'{p.stem}-{h}{p.suffix}'
        archive.parent.mkdir(parents=True,exist_ok=True)
        if not archive.exists():shutil.copy2(p,archive)
    p.write_text(text,encoding='utf-8')
def prepend(path,text):
    p=ROOT/path;old=p.read_text(encoding='utf-8')if p.exists()else ''
    if old.startswith('# '+MARK):return
    write(path,'# '+MARK+'\n\n'+text.strip()+'\n\n---\n\n'+old)

def main():
    r=read('results/deepseek_official_compat_v1/deployment_comparison.json')
    gate=r['gate'];b=r['budget'];runtime=read('results/deepseek_official_compat_v1/runtime_update.json')
    integrity=read('results/deepseek_official_compat_v1/integrity_receipt.json')
    if not gate['complete']or len(r['usage'])<4:raise ValueError('No complete real batch to report')
    delta=D(r['post_account']['observed_balance_decrease_by_currency']['CNY'])
    nominal=D(b['official_compatibility_cache_adjusted_peak_estimate_cny']);gap=delta-nominal
    ratio=delta/nominal;stress=D(b['official_remaining_estimates_cny']['expected_peak_no_cache_cny'])*ratio
    billing=dict(status='unreconciled',observed_account_balance_decrease_cny=str(delta),
        batch_token_cache_adjusted_peak_estimate_cny=str(nominal),difference_cny=str(gap),
        observed_to_estimate_ratio=str(ratio),no_causal_attribution_to_batch=True,
        ordinary_cent_rounding_cannot_explain_entire_difference=True,
        alternative_causes_not_verified=['Other account activity','Delayed prior charges','Billing basis differs from documented model tariff'],
        no_extra_api_requests_for_reconciliation=True,official_billing_endpoint_not_verified=True,
        requires_control_panel_itemized_usage_for_same_key_and_time_interval=True,
        stress_only_official_formal_cny_if_entire_decrease_attributed_and_linear=str(stress),
        stress_is_not_revised_tariff_or_expected_cost=True,formal_budget_ready=False)
    write('results/deepseek_official_compat_v1/billing_reconciliation.json',json.dumps(billing,ensure_ascii=False,indent=2)+'\n')
    current={**b,'billing_reconciliation':billing,'official_remaining_balance_cny':r['post_account']['balance_infos'][0]['total_balance'],
        'authorization_ready':False,'nominal_cost_estimates_are_conditional_until_billing_reconciled':True}
    write('configs/formal_v1_provider_v2/budget_current.json',json.dumps(current,ensure_ascii=False,indent=2)+'\n')
    readiness=dict(engineering_compatibility_passed=gate['gate_passed'],account_available=True,currency='CNY',
        balance_sufficient_for_nominal_official_cap=True,billing_reconciled=False,formal_explicitly_authorized=False,
        all_resume_conditions_met=False,current_dispatch='serial global6RPM',parallel_dispatch_authorized=False,
        frozen_benchmark_unchanged=True,remaining_formal_normal_calls=6156,
        evidence='results/deepseek_official_compat_v1/integrity_receipt.json')
    write('configs/formal_v1_provider_v2/restore_readiness.json',json.dumps(readiness,ensure_ascii=False,indent=2)+'\n')
    cells=r['cells']
    table=['|部署与提示|PC|合法提取|SAA|E2E|输入/输出tokens|平均/中位/最大延迟秒|',
           '|---|---:|---:|---:|---:|---:|---|']
    for method in ('direct','step_by_step'):
        for provider in ('qianwen','official'):
            c=cells[method][provider];m=c['metrics'];lat=c['latency_seconds'];u=c['usage'];n=m['n']
            table.append(f"|{'千问平台'if provider=='qianwen'else 'DeepSeek官方'} {method}|{round(m['protocol_compliance']*n)}/{n}|{m['interpretable']}/{n}|{m['semantic_correct']}/{n}|{m['end_to_end_correct']}/{n}|{u['prompt_tokens']}/{u['completion_tokens']}|{lat['mean']:.3f}/{lat['median']:.3f}/{lat['maximum']:.3f}|")
    report=f'''# DeepSeek官方API开发兼容性验证报告

2026-12-14，真实调用已完成并关闭许可。**预定工程验收通过；正式实验没有恢复。计费归因仍待核对。**

## 授权、账户与冻结条件

用户授权24正常模型请求、最多30网络尝试、1元人民币等值，仅开发验证。实际24次模型HTTP、0重试、0缓存重放，加余额前查/模型列表/余额后查3次只读HTTP，共27/30；无pending。剩余3次及未用金额已关闭，不转正式预算。正式新组0调用。

本机最初将独立DEEPSEEK_API_KEY填在原.env，已安全复制至.env.deepseek，原.env和千问密钥未改。两文件被忽略；未记录密钥值、请求鉴权头或把密钥放入Prompt。当前本机变量匹配，文件最后修改早于账户查询。账户可用、币种CNY，余额前343.15元、后342.55元。余额覆盖本轮1元及官方正式40元名义建议帽；不等于正式预算已获批准。

请求ID与24份返回ID均为deepseek-flash；账户GET /models显示DeepSeek-V4.1-Flash，未附1017后缀，公开价格/接入文档标注当前路由DeepSeek-V4.1-Flash-1017。不能据别名或fingerprint证明不可变权重。账户元数据context_window=1048576，max_output_tokens=393216；原平台该命名快照文档context=1000000，两者均远高于本实验实际长度。

官方wire为thinking.type=disabled、temperature=0、max_tokens=2048、stream=false；无tools、无response_format。分步提示是可见文本指令，不开启隐藏Thinking。未观察到reasoning_content或reasoning_tokens；200响应与空reasoning不构成服务内部控制的形式化证明。

完全复用此前12开发题×两提示，Prompt消息逐字一致；没有正式题、Gold或标准收益进入模型。答案协议payoff-answer-v4.0-terminal，解析/精确规范化/评分/SAP不改。种子20261215为数据/统计记录，不发送未经核实的API seed。44个原冻结路径及214个历史实验文件哈希均通过，138有效正式响应与70旧DS归档保留。

## 结果及同题描述比较

{chr(10).join(table)}

官方Direct提取11/12、分步12/12，达到调用前每设置至少11/12门；全部24份在线monitor与独立离线判定一致。没有同任务两个不同样本的系统性不可提取，规范化触发0，无截断、接口身份变化或可观察Thinking，原始响应24/24完整。

唯一不可提取为Direct的ret3-prisoners_dilemma-v1-s5-single：题目要求A基础收益的单一精确数，模型在合法终止标记内返回了整个收益矩阵对象。JSON与标记有效，但任务答案类型错误；冻结评分器正确拒绝，没有猜测/补全答案或改变主成绩。未发现已知语义评分错误，已有标准答案验证与哈希证据保持；不声称评分器获得形式化证明。

SAA分别6/12、12/12，仅描述结果，完全未用作工程门。原平台对应7/12、12/12；同题小样本及共同模板相关性不支持部署等价、稳定能力差异或新的提示优越性结论。输入tokens恰好逐设置同为8161/8413，也不能证明后端等价。配对四格表保存在deployment_comparison.json，不开展事后显著性筛选。

官方总输入16574、输出1645、合计18219 tokens；缓存命中384、未命中16190。平均请求延迟2.747秒、中位0.863秒、最大40.483秒；较慢样本为同一单项题的分步请求，完成成功且无超时。24模型请求阶段实际墙钟约262.949秒；串行限速等待不计入单请求latency字段。每种提示仅12次，尾延迟估计很不稳定。

## 费用与未解差异

按2026-12-14官方高峰价、实际cache hit/miss计算本批0.04555536元；若闲时则0.02277768元；预算账本使用高峰无缓存上界0.046308元。实际运行时间为北京时间10:32:34–10:36:57，常规工作日高峰。以上均是Token价算，不是逐请求账单。

账户余额343.15→342.55，观测减少0.60元。与高峰cache调整估算差0.55444464元，约13.17倍；分币舍入不能单独解释全部差额。尚不能判断是否有其他Key/程序消费、此前延迟结算或计费口径差异；已向用户核实同期活动，不能擅自归因为这些原因，也不能将0.60直接算作这24次请求费用。

观测减少仍低于本轮1元帽；模型与网络尝试均停止，没有为排查追加付费请求或重复余额轮询。不能以估计费用代替实际账单，尚未核实可用的逐请求账单API。最小后续工作是查看官方控制台同期、同Key、同模型明细，核对Token和其他活动；对账前不建议按原费用预测启动大批。

## 正式恢复准备

剩余Qwen2028、官方DS2098、GLM1015、Kimi1015，共6156；新官方组不混旧千问DS。按本轮实际Token重新缩放全部正式Prompt：官方名义预期{D(b['official_remaining_estimates_cny']['expected_peak_no_cache_cny']):.5f}元、保守{D(b['official_remaining_estimates_cny']['conservative_cny']):.5f}元；千问剩余预期15.32685、保守50.91366元，合计{D(b['formal_total_expected_cny']):.5f}/{D(b['formal_total_conservative_cny']):.5f}元。名义建议帽仍官方40+千问105=145元，**待对账及用户明确授权**。旧budget.json代理估计不覆盖，当前预算另存budget_current.json。

串行全局6RPM调度下限17.10小时；按观测成功延迟与限速合并情景约{runtime['serial_observed_service_scenario_hours']:.2f}小时。假设两服务商分别6RPM独立运行，下限11.27小时、观测情景约{runtime['hypothetical_parallel_observed_service_hours']:.2f}小时；只是离线评估，没有改变当前调度。长等待、重试、账户争用和首批审查会延长，均非承诺上界。

已具备模型访问、资金和有限开发工程兼容条件，**不具备全部恢复条件**：正式预算未授权，费用差异尚未归因；并行调度也未授权。保持全部执行许可关闭。不得重新执行本轮或将余下3次转作新实验。

## 可复现证据

- configs/deepseek_official_compat_v1/plan.json 与approval授权快照，configs下Prompt/样本哈希保持。
- results/deepseek_official_compat_v1_raw/：24原始响应、SQLite、预测、配置与completion。
- results/deepseek_official_compat_v1_account/：三次账户GET原始响应与持久HTTP计数，不含鉴权头。
- results/deepseek_official_compat_v1/：scores、compatibility_receipt、deployment_comparison、integrity_receipt、billing_reconciliation、formal_budget_update、runtime_update。
- 原模型输出不重写；仅离线派生结果与报告。

官方来源：[当前版本/价格](https://api-docs.deepseek.com/zh-cn/quick_start/pricing/)、[Thinking](https://api-docs.deepseek.com/guides/thinking_mode/)、[账户余额字段](https://api-docs.deepseek.com/api/get-user-balance/)、[账户模型元数据](https://api-docs.deepseek.com/api/list-models/)、[官方并发规则](https://api-docs.deepseek.com/quick_start/rate_limit/)。本轮实际核验日期2026-12-14；FAQ跳转页没有提供足以解释0.60差异的可读证据，不作已核实结论。
'''
    write('docs/deepseek_official_compatibility_report.md',report)
    state=f'''本轮官方开发验证实际完成24模型请求、3元数据GET，共27/30，0重试/0缓存重放/0pending，阶段许可已completed/disabled，剩余3次与费用不转用。预定工程门通过：Direct提取11/12、分步12/12，在线离线24/24一致，系统性不可解析0，规范化0；SAA6/12、12/12，未作验收门。输入16574/输出1645tokens，平均延迟2.747秒、中位0.863、最大40.483秒。

官方账户CNY可用，余额343.15→342.55元。Token价算0.04555536元（账本0.046308），但余额降0.60元，差0.55444464尚未归因，**不得将余额差直接当作本批账单或隐去差异**。已询问同期其他活动；需控制台同期同Key账单核对。仍无正式授权，全部正式运行暂停。

6156剩余正式量未变：Qwen2028/DS官方2098/GLM1015/Kimi1015，保留其他138，旧DS70归档。44冻结路径和214历史文件哈希一致；Benchmark/Prompt/Gold/协议/评分/SAP无改。任务1—3验收保持，4未完成，CGPR不开展。

官方真实Token校准预期5.28744元，千问剩余15.32685，合计20.61429元；保守合计60.29921，均以公开费率成立且差异可解释为前提。145元正式建议帽未批准且待对账。串行观测情景约17.91小时，假设双服务商各6RPM约11.34小时，仅离线评估，调度未改。证据入口deepseek_official_compatibility_report.md、results/deepseek_official_compat_v1/；新恢复就绪文件configs/formal_v1_provider_v2/restore_readiness.json标记false。'''
    for path in ('docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/formal_experiment_execution_report.md','docs/deepseek_provider_migration.md','docs/model_compatibility_report.md'):
        prepend(path,state)
    prepend('AGENTS.md','''本轮24开发兼容性已完成，27次鉴权HTTP（24模型+3元数据），授权现已关闭，禁止重用余下3次或再次请求同批预算。正式6156仍未授权。工程门通过，但余额下降0.60元与Token价算0.04555536元差异待控制台明细核对，不将差额擅自归因。先读docs/deepseek_official_compatibility_report.md和最新PROJECT_STATE；不改冻结、不扩题、不做CGPR、不擅自并行。''')
    prepend('docs/provider_migration_budget.md',f'''本轮官方24模型+3元数据已完成，27/30，无重试；授权关闭、未用额度不转移。实际Token16574入/1645出；缓存调整高峰价算0.04555536元，账本0.046308元。**账户观测减少0.60元，归因未明**，不是已确认的本批账单。当前CNY余额342.55元。

新正式剩余6156正常/建议6772尝试，官方2098真实Token校准预期5.28744、保守9.38554元；千问4058预期15.32685、保守50.91366元；合计20.61429/60.29921元。名义帽40+105=145元仍待对账与正式授权；旧预算原样保存，当前见configs/formal_v1_provider_v2/budget_current.json。

累计范围明确为“原已完成正式208响应+本轮官方兼容性”：公开高峰价算0.52024786元，保守账本0.7140719元；两列是替代口径，不能相加。原正式保守账本0.6677639中成功响应最高价估算0.6446855、失败预留0.0230784均保留。实际千问账单未知，不能声称累计实际收费已核验。0.60账户变化单列，不与本批价算叠加。

仅作压力情景：若把0.60全部视为本批成本、且相同比例线性外推，官方正式约{stress:.2f}元；这两个假设均未证实，**不是新费率或成本预测**，只说明对账前不能确认40元官方帽是否适当。旧6715未用正式尝试和本轮3未用HTTP均不转移、失败预留不释放。

串行下限17.10小时、观测成功延迟情景17.91；双服务商各6RPM假设下限11.27、观测11.34；均不含重试/长故障上界，未改变正式调度。详细真实表与证据deepseek_official_compatibility_report.md。''')
    prepend('docs/provider_migration_resume.md','''官方24次验证已完成并通过，不得重跑下方历史兼容性命令或复用余下3次。当前全部批准关闭。

恢复前尚需两项：核对官方余额降0.60元与本批Token价算0.04555536元的差异（控制台同期同Key明细/其他活动）；用户明确批准更新后的正式预算。工程通过不等于已授权正式运行。restore_readiness.json目前false，formal-provider-v2仍维持原串行全局6RPM；双服务商并行只是离线情景，需另行确认配置。

冻结数据、两Prompt、协议、解析/评分、SAP和6156正式请求完全不动；138保留、DS70归档。下方正式batch1/2命令仅在完成对账、授权和预检后使用，当前会拒绝调用。旧supervisor不用于迁移版本。''')
    prepend('docs/api_cost_report.md',state)
    prepend('docs/EXPERIMENT_LOG.md',state+'\n\n本轮真实model24、metadata3，无模拟数据冒充真实输出。新增账户检查3项fixture测试通过；已知唯一类型错误保存原样。审计报告integrity_receipt.json；公开文档/账户数据均实际核验。')
    prepend('docs/DECISIONS.md','''D060：用户明确授权24/30/1元仅官方开发；全部HTTP保守计数为24模型+3账户元数据=27，模型子帽27，正式仍未授权。

D061：严格沿用冻结门，11/12与12/12、在线离线一致、无系统性故障，故工程通过；SAA6/12和12/12不用于验收，不因单项题返回矩阵改变解析/评分。

D062：阶段完成后立即关闭，0重试、0pending；未用尝试/金额不转正式，不覆盖旧70DS或其他138正式。

D063：公开费率价算0.04555536而账户降0.60，两种证据并列；无同Key明细不得擅自归因、调整费率或宣称实际累计费用核实。对账与新正式授权是恢复前待办。

D064：双服务商各6RPM只作离线情景，保持原全局串行；同12题描述差异不能证明部署等价或稳定能力结论。''')
    prepend('docs/ISSUES.md','''新增真实阻塞：本轮公开费率Token价算0.04555536元与账户降0.60元不一致，差0.55444464，普通分币舍入不足解释。其他活动、此前结算或计费口径均未证实；等待用户/控制台同期同Key账单。不得盲目增加余额查询或付费试验。

工程兼容性已过，不再以缺Key或未验证阻塞。正式仍缺明确授权。官方分步一次成功请求40.483秒，尾延迟样本很少，完成时间非保证。''')
    prepend('docs/NEXT_STEPS.md','''1. 核对官方控制台10:32–10:37（北京时间）同期同Key消费，确认其他Key/程序或此前结算，解释0.60与0.04555536差异；不额外付费探测。
2. 依据可归因账单确认实际计费与预算预留，保留公开价算、保守账本和账户差额各自口径；必要时新建操作配置版本，不改Benchmark。
3. 用户明确授权更新后的6156正式预算后，才启用formal-provider-v2；保留138、旧DS70归档。第一批120工程通过再续6036，全部按固定清单。
4. 默认仍全局6RPM串行；并行方案需要独立评审/授权，当前不实现或运行。
5. 本轮24开发授权关闭，无重跑；全量正式前不验收任务4、不做排名或CGPR。''')
    prepend('docs/CLAIMS_AND_EVIDENCE.md',state+'\n\n工程通过证据为真实24响应与原冻结门；单项题矩阵被拒符合题面，未发现已知评分错误。账单精确费用主张证据不足：账户变化大于公开费率估算，不宣称费用核验完成。')
    prepend('docs/TASKBOOK_TRACEABILITY.md','''任务1—3原冻结验收维持；新增官方兼容性工程通过只是服务迁移证据。任务4仍暂停、未完成，6156新正式请求未授权；费用归因待核对。任务5/CGPR继续延后，不以本批Direct/Steps差异形成增强结论。任务6待完整正式数据按原SAP分析。''')
    print(json.dumps(dict(engineering_gate_passed=gate['gate_passed'],billing_reconciled=False,formal_started=False,documents_updated=True),ensure_ascii=False))

if __name__=='__main__':main()
