"""Final offline checks and reviewable authorization package. No paid requests."""
from pathlib import Path
from decimal import Decimal as D
import json,hashlib,shutil
ROOT=Path(__file__).resolve().parents[1]
CFG=ROOT/'configs/formal_a_v4';OUT=ROOT/'results/formal_a_v4_preflight'
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def save(p,x):(ROOT/p).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def write(p,t):(ROOT/p).write_text(t.strip()+'\n',encoding='utf-8')
def prepend(p,text):
    p=ROOT/p;old=p.read_text(encoding='utf-8') if p.exists() else ''
    marker='# 2026-12-14 完整A恢复准备：实际Token记账，最终执行待批'
    if old.startswith(marker):return
    archive=ROOT/'docs/archive/full_A_v4_preparation'/str(p.relative_to(ROOT));archive.parent.mkdir(parents=True,exist_ok=True)
    if p.exists() and not archive.exists():shutil.copy2(p,archive)
    p.write_text(marker+'\n\n'+text.strip()+'\n\n---\n\n'+old,encoding='utf-8')
def main():
    tests=read(OUT/'tests.json');assert tests['passed']
    freeze=read('data/benchmark_v1/freeze_manifest.json');checked={}
    for g in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for p,h in freeze[g].items():
            if sha(p)!=h:raise ValueError('Frozen hash drift')
            checked[p]=h
    assert len(checked)==44
    p=read(CFG/'plan.json');assert p['normal_calls']==6120 and p['retained']==174 and not p['enabled']
    implementation=['src/formal_a_tariffs.py','src/formal_a_forecast.py','src/formal_a_ledger.py','src/formal_a_funding.py','scripts/run_formal_a_v4.py','scripts/supervise_formal_a_v4.py','scripts/finalize_formal_a_v4.py','scripts/analyze_formal_a_v4.py','scripts/run_parallel_formal.py','src/provider_migration_client.py','src/provider_cohort_merge.py','scripts/supplement_formal_statistics.py','scripts/plot_formal_v1.py','scripts/analyze_formal_v1_extended.py']
    p['implementation_hashes']={path:sha(path) for path in implementation};p['offline_preparation_passed']=True
    p['readiness']=False;p['readiness_blockers']=['final_explicit_paid_execution_authorization','current_qianwen_balance_evidence_and_monitoring_available','startup_official_balance_must_match_verified_baseline']
    save(CFG/'plan.json',p);a=read(CFG/'approval.json');a.update(enabled=False,authorization_status='pending',plan_sha256=sha(CFG/'plan.json'),tests_sha256=sha(OUT/'tests.json'));save(CFG/'approval.json',a)
    budget=read(OUT/'budget.json');integrity=read(OUT/'integrity.json');account=read(OUT/'pre_window_account_audit.json')
    q=budget['remaining']['per_provider']['qianwen'];d=budget['remaining']['per_provider']['deepseek_official']
    margin=min(D(p['formal_cumulative_cap_cny'])-D(p['history_formal_cny']),D(p['stage_cumulative_cap_cny'])-D(p['history_stage_cny']))
    directive='''# 用户完整A恢复准备指令（2026-12-14，本轮不付费）

用户明确要求恢复原定完整A：四家族Direct各1049，Qwen/官方DS分步各1049，总6294；174全复用，剩6120；B300仅历史备选。预算纠正结果认可，撤回30.04/51.88作为必要余额建议。

成功请求根据实际模型ID、实际输入/输出Token、官方价档触发条件、缓存规则计算理论费用；临时预留、未来预计、未归因历史、压力情景与余额变化分别记录。禁止高价档无条件结算、重复计历史、无据释放未知费用。滚动资金、单次预留、1元千问安全余额、余额不足安全暂停；不得自动充值，不因不足全量极端压力余额拒启。

“将100元作为DeepSeek官方新增正式实验候选安全硬帽”，不是预计消费。保留费用差异与双账本，不能推至千问。

“仅真正的工程故障及资金安全风险触发对应停止门”；Kimi裸C/Z是模型协议失败，不修复、不替换、不删除、不重请求。冻结Benchmark/Prompt/Gold/评分/协议/raw与44路径保持；恢复原SAP及284关系。

“我明确授权在正式实验采集完成后，由独立本地离线评分、统计分析及错误诊断程序读取冻结Gold。”允许确定性评分、统计、对照、错误案例与论文图表/第一阶段报告。Gold不得传给模型请求、Prompt生成或外部API，不得用于修改模型输出或正式条件。该权限已授予，不再重复索取。

“本轮暂不新增付费模型调用。”当前只完成实现、配置、核验、测试及最终恢复授权包；最终授权后首批工程通过自动完成余量并离线分析验收任务4。CGPR/增强继续不做。
'''
    write('docs/USER_FULL_A_PREPARATION_DIRECTIVE_20261214.md',directive)
    latest=f'''当前主实验恢复完整A，B300保留为历史备选；用户原文约束见USER_FULL_A_PREPARATION_DIRECTIVE_20261214.md。本轮付费模型调用0，执行开关disabled/pending。

174全部复用（Qwen80/官方DS14/GLM40/Kimi40），旧平台DS70独立归档；剩6120正常=千问4036+官方2084。44冻结路径、214旧文件、39新raw与174在线离线监测核验通过，pending0，不重发已保存题。1049共同题、284完整关系、6294总目标与原冻结SAP保持。

成功费用已改实际输入Token选价档（官方K=1000）、缓存hit/miss与请求时段；低价档不再按最高价持续累记。预留仅在途，完成按实际用量结算；失败未知预留及旧占款不释放。新政策仅工程/资金故障停止，纯格式失败计主分，不设格式失败数量停止门。

当前完整A费用期望：千问{D(q['expected']):.2f}元、官方DS{D(d['expected']):.2f}元（高峰无缓存未来情景）；合理保守分别{D(q['reasonable_conservative']):.2f}/{D(d['reasonable_conservative']):.2f}元，不是余额要求。候选新帽千问35/官方100，累计正式145/阶段150同时约束，不等于可独立花满两帽。

官方余额北京时间20:07:58核实256.35元；对比上次340.01下降83.66，早于任何本轮模型请求、原因未查明。作为真实未解释历史占款保留，不称新增模型费用：原正式/阶段占款3.2811931/4.6178535不改，另加83.66保守占款后为{p['history_formal_cny']}/{p['history_stage_cny']}；累计帽下新增共同占款空间{margin:.8f}元。账户资金从当前256.35起，不再从余额重复扣历史占款。千问当前可用余额待用户控制台记录，未找到已核验的模型Key余额API，不猜测接口。

HTTP候选上限7233=6733模型尝试（千问4440/官方2293）+官方余额GET最多500；首批120正常/160全部HTTP/5元内含于总帽，各服务商6RPM。首批通过自动继续；资金不足可停对应队列并在原授权范围内按新余额证据续跑，不重复审批。千问单请求预留+1元可覆盖即可准入；每25响应滚动费用，每50千问尝试要求刷新真实余额记录；无自动余额接口时保守扣减估算明确标记，并安全等待用户记录，不伪称实时余额。

{tests['tests']}项离线fixture检查通过，涵盖实际价档/缓存、预留结算、并发额度、失效余额、未知费用不释放、重复结算拒绝、真实适配器两次调用只一次传输、完整A清单及未完成拒绝Gold。未重做开发模型验证。独立离线Gold权限已获授，先前权限阻塞解除；采集完整且worker退出后自动调用冻结评分/统计、案例库与PNG300dpi/PDF/SVG，未完整不评分排名、不验收任务4。

最终包docs/full_A_final_authorization_package.md，命令入口scripts/supervise_formal_a_v4.py。当前准备已完成，恢复仍待最终付费执行授权与千问余额记录、启动余额门；不开展CGPR。
'''
    for name in ['AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/NEXT_STEPS.md','docs/DECISIONS.md','docs/EXPERIMENT_LOG.md','docs/CLAIMS_AND_EVIDENCE.md','docs/ISSUES.md','docs/provider_migration_budget.md','docs/formal_experiment_resume_plan.md','docs/budget_optimization_report.md','docs/protocol_stop_gate_revision.md']:
        prepend(name,latest)
    package=f'''# 完整A最终恢复授权包（待用户最终确认）

{latest}

## 请求确认的完整范围

1. 批准formal-A-v4-actual-billing-20261214完整A剩余6120正常请求，模型尝试6733/所有HTTP7233，逐题最多3尝试，禁止重复保存成功响应或语义重试；旧70不混入。
2. 官方新增100元、千问新增35元安全硬帽；累计正式145/阶段150、首批5元/160HTTP均生效。资金只要足够下一请求预留与千问1元安全额即可，不要求预充35、100或压力费用。不自动充值。
3. 确认历史真实但未归因83.66元单列、保守保留占款、非本次Token费用，不编造原因；因此累计帽下新增占款空间约{margin:.2f}元，官方100与千问35只是各自上限，受共同空间更紧约束。若真实偏差重现并威胁此空间，仍停止，不为了完成实验越帽。
4. 采用实际价档/缓存/时段理论账本与实际余额双账本；费用max(成功理论+未知失败预留,新窗账户下降)+pending+risk holds，历史再加一次；充值不重置累计费用或尝试。旧账本原封保存。
5. 纯协议失败计分失败不自动停，不修复输出/冻结评分，不用Gold调参。原预定停止结果保留；此为启动后的操作修订。
6. 各6RPM独立队列，首批120过工程门自动继续余6000。资金门暂停可在新余额记录后按原授权续跑；工程异常不盲目重启。千问真实余额来源为用户控制台记录，最新观察后按理论费与未知失败保守扣减，50尝试强制复核；没有自动余额API就不宣称无人工参与完成所有阶段。
7. 完整6294、零pending、worker结束后自动独立离线读冻结Gold、统计8项Holm/模板Bootstrap/284关系、错误案例、图表与任务4范围验收；该离线Gold权限已授权。CGPR与额外付费标注不在本授权内。

## 余额及启动门

官方：256.35 CNY，2026-12-14 20:07:58 +08:00的单次成功GET；另一次沙箱连接被拒绝，预检共2元数据尝试、0模型，记录在results/formal_a_v4_preflight/official_balance_*.json。恢复前GET必须和批准窗口起点一致，否则先核对新旧窗，不吞掉预窗下降。

千问：当前未知。官方文档仅核验到控制台可用额度/账单路径，未核验可用模型Key安全查询的API；不得猜endpoint传Key。需提供控制台当前可用人民币额度与查询时间。模板configs/formal_a_v4/qianwen_observation.template.json；实际记录保存results/formal_a_v4/funding/qianwen_observation.json。最多15分钟内的新记录可导入，旧记录重放不重置占款；退款/充值需显式标记confirmed_topup_or_adjustment后才接受增长。

最大单请求预留（不是已发生费用）：Qwen0.0043656、GLM0.130194、Kimi0.1431045元；DS峰值无缓存基础预留0.043652元，当前风险预留倍率13单列为临时hold，上述每次成功按理论实际结算，成功风险hold只在余额检查后释放，失败未知不释放。所有剩余文本UTF8保守输入包络≤13636，低于32000触发边界，未采用虚假的高价档。极端输入包络是工程假设，不冒充实际分词保证，若实测超过预留则raw保存并停。

## 留存与验证

新目录configs/formal_a_v4、results/formal_a_v4，不修改formal_revision_v3的B300清单/样本/批准或旧parallel闭锁。原Prompt逐条相同，新身份区分操作版本但完整provider/model/method/sample复用身份检查拒绝重复。原字段/答案/原始响应未改。

真实模型权限不重做24/72开发验证；身份和usage等在未来正式请求中监测。离线{tests['tests']}测试不是新的真实API端到端验收。初期工程问题（预测空集合分母、测试fixture遗漏日期）均在本轮离线发现修正，没有因此发出模型请求。

## 命令（当前关闭）

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/run_formal_a_v4.py
# 仅在最终授权写入并核验余额后，由后台隐藏窗口运行：
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/supervise_formal_a_v4.py --run
```

当前dry-run不读Key，--execute因批准/readiness缺失拒绝。本轮不运行付费命令。正式运行和离线分析进程分离；新推理进程仍安装既有private_gold读取防护，不导入评分/私有执行器。监督器等待模型子进程退出且确认完整后才启动新离线进程。

计划SHA256：{sha(CFG/'plan.json')}。审批文件绑定计划、源码清单与测试SHA；实际最终批准记录必须引用本包范围，不能借用B300或旧阶段许可。余额更新/预窗变化也保留记录，不静默重置。
'''
    write('docs/full_A_final_authorization_package.md',package)
    billing='''# 实际Token账本修订技术记录

K=1000而非1024；按总输入选择单档，整条请求输入和输出均用该档单价。Qwen边界32000/256000、GLM32000。输入缓存不从触发价档的总输入中扣除。隐式命中单价按模型/档位公开hit价；显式创建未在冻结payload中启用，若异常返回创建计费字段则暂停核对。缺缓存字段时仅保留无折扣上界、明确标未知，不能假称精确账单。DS按实际请求时间窗口与缓存hit/miss计，跨价时段采用较高适用价并标明上界；2026年12月非假日依据国务院安排核验。实际账单始终另列。

src/formal_a_tariffs.py负责纯计费；src/formal_a_ledger.py负责BEGIN IMMEDIATE并发占款和资金门；src/formal_a_forecast.py只接受请求/usage/费用，不接受语义正确率；scripts/run_formal_a_v4.py复用原调度/安全transport但覆盖model结算，避免继承最高价结算错误。

成功理论、失败未知预留、在途预留、成功风险hold、账户下降与保守总占款在report中各有字段。旧兼容settled字段表示成功理论+未知失败预留，已明确不是实际账单。未来预测与合理保守情景独立列，不注入已发生费用。历史174费用重算仅审计memo，不释放旧3.2811931/4.6178535；新增前账户下降83.66单列且保守占款不丢失，当前余额不再重复减这笔历史金额。

价格来源configs/formal_a_v4/tariff_sources.json；旧所有账本、原始响应、停止记录保持。仅最终授权后新目录使用新账本；不会就地修改旧SQLite charged列。
'''
    write('docs/full_A_billing_revision.md',billing)
    save(OUT/'final_readiness.json',dict(offline_preparation_passed=True,frozen44=True,existing174_verified=True,pending=0,
        paid_model_calls=0,official_actual_balance_cny='256.35',official_balance_observed_beijing='2026-12-14T20:07:58+08:00',qianwen_balance='unknown',
        new_global_occupancy_room_cny=str(margin),all_resume_conditions_met=False,final_authorization_required=True,post_collection_Gold_permission_granted=True,
        tests=tests['tests'],plan_sha256=sha(CFG/'plan.json')))
    paths=[path for folder in (CFG,OUT) for path in folder.glob('*') if path.is_file() and path.name!='delivery_manifest.json']
    paths +=[ROOT/k for k in implementation]+[ROOT/'docs/full_A_final_authorization_package.md',ROOT/'docs/full_A_billing_revision.md',ROOT/'docs/USER_FULL_A_PREPARATION_DIRECTIVE_20261214.md']
    save(OUT/'delivery_manifest.json',{str(path.relative_to(ROOT)).replace('\\','/'):sha(path) for path in paths})
    print(json.dumps(dict(offline_preparation_passed=True,tests=tests['tests'],normal_calls=6120,all_HTTP_cap=7233,global_new_occupancy_room=str(margin),authorization='pending',qianwen_balance='unknown'),ensure_ascii=False))
if __name__=='__main__':main()
