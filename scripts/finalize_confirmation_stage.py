"""Publish factual reports after the authorized 12-call confirmation. Offline."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def sha(path):return hashlib.sha256((ROOT/path).read_bytes()).hexdigest()
def table(head, rows):return '| '+' | '.join(head)+' |\n| '+' | '.join('---' for _ in head)+' |\n'+''.join('| '+' | '.join(str(x) for x in r)+' |\n' for r in rows)
def write(name, text):
    p=ROOT/'docs'/name;archive=ROOT/'docs/archive/pre_confirmation_review_20261213'/name
    if p.exists() and not archive.exists():archive.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,archive)
    text=text.replace('100项',str(read('results/formal_candidate_v05/test_report.json')['tests_run'])+'项').replace('100工程',str(read('results/formal_candidate_v05/test_report.json')['tests_run'])+'工程')
    p.write_text(text.strip()+'\n',encoding='utf-8')
def prepend(name, title, text):
    p=ROOT/'docs'/name;old=p.read_text(encoding='utf-8') if p.exists() else ''
    if title in old:old=old.split('\n\n---\n\n',1)[-1]
    write(name,title+'\n\n'+text+'\n\n---\n\n'+old)
def main():
    c=read('results/protocol_confirmation_v31/summary.json');a=read('results/protocol_confirmation_v31/engineering_audit.json');p=read('configs/formal_v05/plan.json');t=read('results/formal_candidate_v05/test_report.json')
    assert c['complete'] and not c['gate_passed'] and c['compliant_by_method']=={'direct':5,'step_by_step':5}
    assert not (ROOT/'data/benchmark_v1/freeze_manifest.json').exists()
    assert not (ROOT/'configs/formal_v05/approval.json').exists()
    results=table(['设置','协议合规','语义答案准确','端到端准确','可解释响应','规范化触发'],[[m,f"{c['compliant_by_method'][m]}/6",f"{v['semantic_correct']}/6",f"{v['end_to_end_correct']}/6",v['interpretable'],0] for m,v in c['methods'].items()])
    failure_table=table(['样本','提示','错误','位置'],[[f['sample_id'],f['method'],f['error_type'],f['detail']] for f in a['format_failures']])
    write('protocol_confirmation_results.md',f'''# 12次真实协议确认结果（2026-12-13）

**未通过前瞻工程门，不能冻结Benchmark v1.0。** 原31/48成绩不变，本轮10/12也不经事后适配重评。

{results}

冻结门为总合规≥11/12、每提示≥5/6、缺answer外层0、格式类别不重复、在线离线一致、无截断。实际10/12；两提示各5/6达到单组门，但同一独裁者识别题出现两次invalid_JSON，总数及重复类别两项失败。缺外层0，不代表剩余JSON问题已经解决。

{failure_table}

Direct解释含未转义换行，分步解释存在字符串分隔/引号错误；两份finish_reason都是stop，故不归为输出截断。本次Schema写在Prompt中，native_schema=false，不是原生受约束解码。原始答案没有被补字段、改JSON或由LLM重生成。

12次正常响应、12次网络尝试，0重试、0缓存复用，输入8158、输出4386、总12544 tokens；原价估算{c['estimated_original_price_cny']}元，保守最高阶梯账本{c['cost']['upper_estimated_cost_cny']}元，非服务商实扣账单。没有越16尝试/1元；阶段已completed/disabled，未用余量不得转用。

在线与离线全量monitor字段一致12/12，规范化触发0；2份不可解释JSON弃权，4份可解释语义错误，6份正确。囚徒困境两提示都把公开P=3错误绑定为8；拍卖两提示answer=false但解释推得winner=A、命题为真。后者记录答案/解释不一致，不把原因猜为算术错误。非法独裁者输出不根据末尾意向答案补判。

调用前样本、Prompt、Schema、配置、原评分源码/协议及门槛已存results/protocol_confirmation_v31_preflight/source_snapshot；实际12请求与清单一致。48份旧复测及144份历史响应不覆盖。逐题分数、完整响应、原始SHA与审计见results/protocol_confirmation_v31及同名_raw。

6道有针对性的开发题不是总体性能估计，两种提示也不是独立12道题。即使通过也只能支持有限可行性；本次没有通过。接下来采用不同的最简终止答案协议提案，见protocol_engineering_options.md；只做了工程实现与测试，新增真实调用必须另行授权，不继续重复同一JSON解释实验。
''')
    state=f'''本轮明确授权12正常/16尝试/1元已执行并关闭：12真实响应、12网络尝试、0重试、0缓存；Direct与Steps均PC5/6、SAA3/6、E2E3/6。总PC10/12未达11/12，独裁者识别同题两提示重复非法JSON。缺answer外层0，在线离线全量一致12/12，规范化0、截断0；4可判语义错、2结构弃权。输入8158、输出4386 tokens，原价估算0.0051404元、保守账本0.0308424元，非发票。原48次31/48及历史144份成绩保留。

**v1.0仍未冻结；任务书1、2可验收，3协议门未过，1—3整体未验收；4正式多模型未授权/未调用。** 100项本地测试通过仅是工程证据。CGPR继续第二阶段。数据不扩不改：2419题/60模板/420状态组/300关系；376Dev/2043heldout；固定1049题=580核心+469辅助。候选SHA256 cdd06cb25ea4a5c331b522de10f97e0d78db72d2500f7e447e1ae7f75a37821b。

正式选择完整284关系：132状态扰动、44查询范围、36顺序改变、36文本不变、36主体置换；期望变化149/相等99/等变36，单侧关系0，另16关系全在Dev。不能把300全算正式配对。5000输入tokens是保守规划，不是实测平均/严格上界；正式正文平均3288字节，Qwen缩放粗估931tokens/次，仅是代理。预算仍6314正常/6946尝试/106.77046元规划、建议150元，0授权。Batch0建议独立20正常/24尝试/2元，其中原规划费用0.41235元，计入150总帽，当前也未授权。

新方案比较A原生Schema（Kimi不支持）、B最简按任务类型、C明确终止答案块；优先B+C，src/task_answer_protocol.py为离线PROPOSAL，不替换旧评分或正式Prompt，没有新增真实证据。三批执行门已实现：20/120/6174正常；必须有独立正式批准、冻结和上一批工程通过回执。不能按正式准确率调整Prompt/评分/题目，也不能自动把新协议接入正式清单。

恢复入口：USER_PROTOCOL_CONFIRMATION_DIRECTIVE_20261213.md、protocol_confirmation_results.md、protocol_engineering_options.md、formal_experiment_budget.md、statistical_analysis_plan.md。勿重新执行已关闭的12或48批次。'''
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','CLAIMS_AND_EVIDENCE.md','EXPERIMENT_LOG.md'):
        prepend(name,'# 2026-12-13 本轮12次确认完成：未过门',state)
    acceptance=read('results/formal_candidate_v05/acceptance.json');acceptance.update(frozen=False,decision='NO_FREEZE_V31_CONFIRMATION_FAILED',blocking_criteria=[6])
    for r in acceptance['criteria']:
        if r['id']==5:r['evidence']=str(t['tests_run'])+'项测试、原24复测Gold核验、12确认逐题评分；不以工程测试替代真实协议门'
        if r['id']==6:r.update(status='FAIL_BLOCKER',evidence='原v3=31/48，新v3.1=10/12；同题重复invalid_JSON，未达11/12')
        if r['id']==10:r['evidence']='300总关系；1049正式选择含完整284关系、单侧0；另16全在Dev'
    (ROOT/'results/formal_candidate_v05/acceptance.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2),encoding='utf-8')
    write('formal_benchmark_acceptance.md','# 最终质量验收矩阵（12次确认后）\n\n'+table(['项','要求','状态','证据'],[[r['id'],r['criterion'],r['status'],r['evidence']] for r in acceptance['criteria']])+'\n唯一当前发布阻塞为协议。新10/12不满足原前瞻门，不回溯放宽，不通过人为更改评分完成冻结。\n')
    prepend('BENCHMARK_FREEZE_REPORT.md','# 本轮冻结结论：仍不冻结',state+'\n已实际运行freeze_benchmark.py，拒绝原因：Approved prospective confirmation gate not passed. NOT frozen. 这不是未执行发布步骤，而是验收阻塞下的正确拒绝。')
    prepend('dataset_card.md','# 当前发布状态与正式对照关系', '仍是v0.5候选，未发布v1.0；本轮无数据修改。正式1049题包含284完整关系、0单侧关系；另外16开发关系排除正式配对统计。\n\n'+table(['关系类别','完整正式组数'],a['complete_contrast_types'].items())+'\n其中different149、equal99、equivariant36。组数不是独立机制数。已知局限包括ID模板先验、共享游戏主干、仅开发验证、单模型协议确认，以及最终答案无法完整分解规则理解。')
    prepend('evaluation_protocol.md','# 新确认失败与候选协议边界','本轮v3.1 Prompt确认10/12，当前v3评分器、语义与确定性规范化完全未改；不能以终止块提案重评历史成绩。该提案VERSION=payoff-answer-v4-terminal-PROPOSAL，尚未正式采纳或真实确认。完整整对象Schema缺answer已在本批消失，但重复解释转义失败仍阻塞发布。新协议必须在正式测试前独立定版，不得按正式结果选择格式。')
    budget=ROOT/'docs/formal_experiment_budget.md';text=budget.read_text(encoding='utf-8').replace('2026-12-13已核实；本轮DeepSeek页面工具重取失败，保留同日此前官方快照证据，正式调用前必须再确认。','2026-12-13本轮四页重新核实，DeepSeek快照价格段已成功读取；仍在未来执行前检查价格是否变化。')
    write('formal_experiment_budget.md',text)
    lengths=a['formal_input_lengths']['formal'];actual=a['by_method_actual_tokens']
    prepend('formal_experiment_budget.md','# 本轮预算依据审查（未授权）',f'''总设计维持6314正常（6294正式+20开发兼容）/6946最多尝试，按原规划参数估算106.77046元、建议150元硬帽。金额是情景规划，既非实际均值预测也非最大输出下全部完成的保证；协议尚未定版。正式预算与本轮已结束1元授权完全隔离。

**5000输入tokens的原依据是人为保守规划，不是由实际Prompt均值拟合。** 已补全全部请求正文长度：正式6294请求平均{lengths['content_characters']['mean']:.2f}字符/{lengths['content_utf8_bytes']['mean']:.2f}UTF-8字节，P95为{lengths['content_utf8_bytes']['p95']}字节，最大{lengths['content_utf8_bytes']['maximum']}字节。按本轮12份Qwen用量/正文字节中位比缩放，粗估均值{lengths['qwen_proxy_tokens']['mean']:.1f}、P95 {lengths['qwen_proxy_tokens']['p95']:.1f}、最大{lengths['qwen_proxy_tokens']['maximum']:.1f}输入tokens；这不是精确分词，不适用于直接宣称其他三模型用量。5000为保守输入情景而非严格上界，运行安全还依赖逐请求字节保守预留及累计硬帽。

上一轮27440/48=571.67输入tokens/次；本轮8158/12=679.83。新Prompt增加完整对象Schema，正式规则也更长，故不把旧572直接外推。其他模型精确tokenizer未取得，Batch0必须记录实测usage。Direct150/Step900输出也只是规划；本轮实际均值Direct{actual['direct']['output_tokens']['mean']:.2f}、Step{actual['step_by_step']['output_tokens']['mean']:.2f}，最高1289/1563，Direct长尾来自不按指令的解释。输出150并不是保守上界。若Batch0/1显示后续总费用预测超剩余预算，暂停并报告，不按便宜价格无意义重跑或先超支后审批。

Batch0独立建议帽：20正常/24尝试/2元，原5000/150情景0.41235元；所有20请求按2048最大输出与字节最高阶梯预留共1.6407625元，失败仍保留预留并受2元帽约束，不能保证任何失败组合都完成。此2元是未来150元总帽的子帽，不是另外加收，也没有授权。

三批建议子帽：Batch0 20/24/2元；Batch1 固定首120正式请求/132尝试/5元；Batch2 6174请求/6790尝试/143元。合计6314/6946/150；每批及全局两帽生效。剩余重试余量不能自动转用于新Prompt/模型。完整字节与费用可复算证据：results/protocol_confirmation_v31/engineering_audit.json。
''')
    prepend('formal_experiment_plan.md','# 本轮三批执行机制与协议阻塞', '''四家族和1049同题设计保持，不启动正式实验。新确认10/12未过；当前正式请求仍绑定失败的v3.1 Prompt，必须在新的开发协议确认及版本记录后整体冻结一致的新清单，不能直接运行。新增终止答案提案尚未自动替换请求。

已固定configs/formal_v05/batch_plan.json：Batch0为原清单20道开发兼容请求（每模型5题，覆盖数组/数值/映射/布尔/主体字符串）；Batch1为原正式清单顺序前120请求，即前20题的六个模型/提示设置；Batch2为剩余6174。选择只按公开顺序，无模型结果、无Gold。三批不会在一次命令中连续自动执行；runner --batch要求显式选择，审批文件需绑定request和batch plan哈希、authorized_batches及预算。

Batch0要求账户/模型/协议均正常，任一格式异常、模型身份变化、Thinking内容、缺失usage或截断立即停。Batch1/2同样对模型/Thinking/usage/截断停；每模型×提示最近20份出现两份协议失败即停。网络超时/429/5xx按持久预算有限重试，鉴权或非重试错误停。前一批必须有完整且工程通过的回执才能进入下一批；恢复复用缓存且不新增计数，先前批预测记录不会被后批覆盖。

预算按子帽和全局同时封顶；用实际消耗预测剩余成本，若不足以覆盖保守剩余预留就暂停。阶段门绝不读取语义正确率；正式首批的任何准确率结果都保留，不能用来改Prompt/评分/样本。若确需接口/参数/协议变更，创建独立版本，保留已发生结果，不将不同条件拼成统一主比较。

接口文档、Kimi原生Schema不支持、Thinking/温度可观察性与账户未实测边界见api_compatibility_audit.md。只给支持模型开启原生Schema会改变公平条件，当前不采用。GLM/Kimi没有分步组，不能推广Qwen/DeepSeek分步结论。''')
    sap_add='''预声明补充（正式响应仍为0）：1049选择完整对照284组、单侧0；300总关系中的16开发关系不计正式pair指标。284组分different149、equal99、equivariant36；正式结果中即使一侧缺失也保留该关系分母，缺失对应准确率为0，另报完整响应覆盖率，不能只报成功两端。核心580与辅助469分开；总体题目微平均只作次指标，主排序仍为三个核心任务等权宏平均。分步结论限定Qwen/DeepSeek，GLM/Kimi不外推。

本轮已见两类真实语义错误：P=3被绑定为8；答案false但解释推得true。归因分别记录可见字段绑定及答案/解释不一致，内部心理原因unknown。格式弃权不得直接叫规则理解错误；任何额外原因标签须有原文/轨迹证据。当前v3.1协议未通过，不把新的候选解析器混入旧评分；下一协议版本须在首份正式响应前明确冻结。Bootstrap/配对/八比较Holm及失败分母定义保持不变。'''
    prepend('statistical_analysis_plan.md','# 正式前补充：配对完整性与归因边界',sap_add)
    task_table=table(['任务书项','交付文件','实现','实际证据','验收状态'],[
        ['1 国内外现状','phase1_literature_synthesis.md、literature_review.md、相关工作矩阵','来源/全文/方法/源码阅读记录','定向综述、研究不足与路线，核验深度明确','完成（定向综述范围）'],
        ['2 规则及数据','dataset_card.md、dataset_quality_report.md、rule_semantics_specification.md','build_formal_candidate.py、reference/ledger、私有Gold','2419/60/420/300，6000状态和270模板对见证','完成（数据构建范围）'],
        ['3 可复现基准','evaluation_protocol.md、reproducibility_guide.md、确认报告','answer_protocol.py、score_protocol_v3.py、预算/隔离/分批runner','100工程测试；真实48→31合规、12→10合规','未验收：系统性JSON失败'],
        ['4 多模型实验','formal_experiment_plan.md、budget、SAP','固定1049×6设置、批次门及离线分析','6314请求草案；真实正式响应0','准备完成，未授权/未执行']])
    for name in ('PHASE1_ACCEPTANCE.md','TASKBOOK_TRACEABILITY.md','phase1_taskbook_delivery_v05.md'):
        write(name,'# 本轮任务书验收对应\n\n'+task_table+'\n第1—3项未整体完成，原因是第3项的真实协议阻塞；不因100项测试或文档齐全宣布验收。任务1、2保留已认可完成状态及范围局限；5增强继续延后。\n')
    write('NEXT_STEPS.md','''# 下一步（本轮12次已结束）

1. 原144、48和本轮12批次均结束且禁止复用余量；所有原始输出和严格成绩保持。
2. 不继续重复完整对象Schema实验。审查protocol_engineering_options.md的B+C终止答案提案；已实现的解析器仍是PROPOSAL，不接正式清单。下一次真实调用必须有新明确授权，样本/Prompt/解析/门槛先固定；可讨论并入未来开发兼容检查，须明确新版本和范围。
3. 新协议经真实开发确认后，按当前验收矩阵发布v1.0，不扩数据。当前不冻结；不要绕过发布程序的拒绝门。
4. 正式设计维持6314/6946/106.77元规划/建议150元，尚未授权。Batch0候选20/24/2元亦未授权。获批并满足协议/发布门后，显式分批运行20/120/6174，按工程回执和预算决定继续，绝不按正式准确率调参。
5. 按SAP进行固定1049题同题配对、284完整关系、聚类统计和错误分析。5000输入为保守规划，Batch0/1以实际usage校准费用预测。CGPR继续第二阶段。
''')
    prepend('DECISIONS.md','# D041—D047：12次确认负结果与最小替代','''D041：本轮用户明确授权12/16/1，按原冻结请求实际执行12次，无额外调用，阶段完成后关闭。

D042：实际10/12，既未达11又同题重复invalid_JSON，保留失败，不放宽门/评分，不冻结v1.0。

D043：完整封装Prompt改善了本批缺外层现象，但解释字符串仍损坏；不将此事实外推总体可靠性，不无限重复同格式。

D044：A原生Schema不适合四家族统一，因为Kimi文档不支持；优先准备B最简类型+C终止答案块，独立PROPOSAL，不重评旧响应，无新模型证据。

D045：正式选择284完整关系/0单侧/16仅Dev，分不同149、相等99、等变36；固定分母。

D046：5000输入是人为保守情景，已补字节统计及Qwen缩放但不伪称精确分词；Direct150不是输出上界。预算106.77046/150仍仅草案。

D047：三批固定20/120/6174，子尝试24/132/6790及子帽2/5/143，保持总6314/6946/150。按工程和成本门、显式审批和前批回执运行；正式多模型仍0调用。''')
    prepend('ISSUES.md','# 本轮唯一发布阻塞及未完成核验','重复非法JSON见protocol_confirmation_results.md，本轮10/12未通过；最小整改见protocol_engineering_options.md，无需扩大数据。正式预算未授权、三新增模型账户及实际参数兼容性未实测；Kimi明确不支持原生Schema。不能以候选新解析器工程通过作为真实协议通过。')
    for name in ('api_cost_report.md','phase1_pilot_budget.md','api_setup.md'):
        prepend(name,'# 本轮授权已执行关闭；正式仍未授权','12次真实确认已执行，输入8158/输出4386、原价估算0.0051404元、保守账本0.0308424元（非实际账单）；未重试、未使用缓存、未越16/1。configs/protocol_confirmation_v31/plan.json现completed/disabled。正式Batch0/1/2均未授权或调用。模型接口核验与Thinking/Schema差异见api_compatibility_audit.md，Token及Batch0独立预算见formal_experiment_budget.md。')
    prepend('reproducibility_guide.md','# 本轮复现状态补充','本轮12次完成且已关闭，勿再--execute。离线analyze_protocol_confirmation.py仍可用原v3评分复算；audit_confirmation_and_formal_inputs.py涉及调用时文件一致性检查，文档后续添加状态导致当前文档哈希变化时应对照preflight/source_snapshot，不能误判调用时漂移。源码快照、12原始SHA与评分齐全。正式runner新增--batch及外部批次审批门；缺审批/冻结不会读Key。新task_answer_protocol只作PROPOSAL的手写fixture测试，未用于真实评分。100项测试通过，不代表发布门通过。')
    prepend('protocol_failure_analysis.md','# 本轮新增12次：重复解释字符串非法JSON',results+'\n\n'+failure_table+'\n缺外层0，仍有同题重复invalid_JSON；没有根据末尾Answer片段修复后评分。')
    ag=ROOT/'AGENTS.md';old=ag.read_text(encoding='utf-8');lines=old.splitlines();lines=[x for x in lines if not x.startswith('- 最新指令 ')]
    lines.insert(2,'- 最新指令 docs/USER_PROTOCOL_CONFIRMATION_DIRECTIVE_20261213.md：本轮12正常/16尝试/1元已执行关闭，10/12未过门，不能复用余额或冻结；新最简终止答案方案仅PROPOSAL。正式6314/6946/150及Batch0 20/24/2元均未授权；不扩数据，CGPR延后。')
    ag.write_text('\n'.join(lines)+'\n',encoding='utf-8')
    prepend('../README.md','# 最新状态：12次确认未过发布门','本轮12次真实Qwen响应PC10/12，原48次31/48失败保留；尚未冻结v1.0。数据仍2419/60/420/300，正式选择1049含284完整关系；100项本地测试通过。任务书1、2完成范围不变，第3项待协议修复真实确认。正式多模型未授权。详见docs/protocol_confirmation_results.md、protocol_engineering_options.md和BENCHMARK_FREEZE_REPORT.md。')
    print(json.dumps(dict(real_calls=12,gate_passed=False,frozen=False,complete_formal_contrasts=284,tests=t['tests_run'],formal_authorized=False,formal_calls=0),ensure_ascii=False))
if __name__=='__main__':main()
