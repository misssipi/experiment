"""Disclose protocol-monitoring failure and integrate secondary diagnostics.

Run after strict reports. Never rewrites primary scores or real responses.
"""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import sqlite3

ROOT=Path(__file__).resolve().parents[1];D=ROOT/'docs';R=ROOT/'results/phase1_pilot_v04'
def load(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def prepend(name,addition):
    p=D/name;s=p.read_text(encoding='utf-8') if p.exists() else ''
    if addition not in s:p.write_text(addition.strip()+'\n\n'+s,encoding='utf-8')
def append(name,addition):
    p=D/name;s=p.read_text(encoding='utf-8') if p.exists() else ''
    if addition not in s:p.write_text(s+'\n\n'+addition.strip()+'\n',encoding='utf-8')

def main():
    strict=load('results/phase1_pilot_v04/summary.json');s=load('results/phase1_pilot_v04/posthoc_content_sensitivity.json')
    cost=load('results/phase1_pilot_v04_raw/cost_report.json')
    rows=[json.loads(x) for x in (R/'reviewed_content_errors.jsonl').read_text(encoding='utf-8').splitlines()]
    table=['|任务|Direct严格|Steps严格|Direct事后内容诊断|Steps事后内容诊断|','|---|---|---|---|---|']
    for task in ('identification','condition','single','combined'):
        table.append('|'+task+'|'+'|'.join(str(x['by_task'][m][task]['correct'])+'/18' for x in (strict,s) for m in ('direct','step_by_step'))+'|')
    monitor='''# 重要限定：本轮输出协议可用性未通过

真实144响应/145网络尝试已完成，但在线监测只覆盖外层JSON，漏掉按题answer结构检查，未及时停止持续的标量/对象不一致。该遗漏属于本轮监测实现缺陷，不能仅归责为模型规则理解不足。原始响应与严格分数全部保留，不追加付费调用或改分。现已补齐只用公开answer_format的结构监测并通过回归测试，但尚未进行新一轮真实协议验证。

严格主分：Direct 15/72、Structured Steps 32/72；JSON合法率72/72与68/72，答案Schema合法40/72与35/72。两个设置条件题都0/18 **因为没有合格对象形状，不能据此判定不会判断条件**；Steps单项0/18同理。另有4份explanation未转义引号导致外层JSON无效，均非截断。

事后内容敏感性仅用类型/固定包装转换（bool→active对象、标量→value对象、列表→rule_ids，以及唯一answer_format包装解除；无Gold参与转换）。外层JSON损坏时仅另行解析最后answer值。不猜布尔字符串、不改数值、不做规则修正、不反馈模型。该适配是在看到失败后制定，**不是预注册主成绩，也不替代严格评分**。

'''+'\n'.join(table)+'''

事后内容合计Direct36/72（50%）、Steps68/72（94.44%）。配对两者都对36、只Steps对32、只Direct对0、都错4；模板Bootstrap差区间[0.3194,0.5694]是对这一事后诊断的描述，不证明跨模型/多次运行稳定提升。严格主分配对表仍原样保留。单模型、单次、相关模板、两提示解释长度/Token差异及协议缺陷共同限制推断。

内容诊断中Steps条件18/18，单项17/18、组合17/18，已有天花板迹象；不能把严格格式零分当任务地板。Direct识别6/18，低于Majority13/18；Steps识别16/18，相比Majority只多3个正确例（13都对、3仅模型对、0仅先验对、2都错），不能单靠高F1确认广泛规则理解。原先严格表格仍是输出协议兼容性实测。

读者应将本轮作为开发协议/题目区分能力诊断，正式实验No-Go；下一阶段先明确更简洁的共享答案契约、逐题结构监测和真实少量协议门，再开展新预算内实验。本轮未用额度不能转用。
'''
    prepend('phase1_pilot_results.md',monitor)
    errors='''# 补充：严格输出错误与事后内容错误分开

严格错误97份，包含69份答案Schema/协议问题；事后内容诊断仍错40份（Direct36、Steps4）。这些不是新增响应，两套计数不可相加。完整内容案例及原文见phase1_content_error_casebook.md与reviewed_content_errors.jsonl。

Steps四例：

- PD合作规则识别将A规则K01当作B规则：可见主体绑定错误；条件CC判断本身正确。
- PD单项明确选对P公式，却写“已知P=8”；输入P=3、R=8：新增L_input_value_binding类别，不能标作纯算术错。
- 拍卖全零报价时写bidC=6，而实际bidC=0、valueC=6：L_input_field_binding及其后果——错误把物品给C；不是已证实的平局优先级理解错。
- 独裁者识别选入含“B初始0且不额外记项”背景句的A初始资源规则：严格Gold不选；但原子规则文本夹带B背景会影响零项边界理解，列为需独立复核的任务定义敏感例，不作为已确认的普遍语义失败。

Direct可见：12份规则识别集合错误均含跨主体假阳性，5份命题真假错，5份单项数值错、14份组合数值错；直接数值输出没有过程证据，公式/输入绑定/纯算术的底层归因保持K。不从“答错8恰等于R”推断Direct也发生了同一种内部错误。

这次监测缺陷与零项规则文本混合均为Benchmark自身问题，已写入ISSUES/DECISIONS；没有删错、悄悄改Gold或把敏感性成绩改称主结果。CGPR必要性不能由这些样例确认，仍只推进第一阶段。
'''
    prepend('phase1_pilot_error_analysis.md',errors)
    update='''# 当前优先整改：输出契约与现场监测

本轮API已完成，但Protocol gate failed：外层JSON检查未覆盖答案对象结构，导致未及时发现scalar/object不一致。代码已加公开输入的逐题shape监测和回归测试；无新付费验证，不称运行时问题已由真实实验解决。下一次先少量真实格式验证，通过后才能扩批。不能把strict条件0/18当能力地板；事后内容诊断Steps条件18/18已有天花板。

v0.5应把“参与者背景”与“一条记账规则”分开，尤其独裁者A资源规则夹带B初始0描述；明确零金额项适用与未设记账项的区别。当前v0.4原数据、Gold、请求和响应全部不修改。这是质量整改候选，不是CGPR增强。
'''
    prepend('benchmark_revision_plan.md',update);prepend('formal_benchmark_design.md',update)
    current=f'''# 当前状态补充：调用完成，协议验收未通过

本轮145次网络尝试含1次连接错误重试，获得144份响应；成功响应原价估算0.0338944元，未知失败保守预留0.0223536元，合计最高价保守记账{cost['upper_estimated_cost_cny']}元，非账单，未越160/5。执行授权现已completed/disabled，不追加调用。

必须同时保留：严格主分Direct15/72、Steps32/72；事后无Gold格式适配的内容敏感性36/72、68/72，不替换主分。在线缺少逐题answer Schema监测是本轮实现遗漏，已修正代码并通过56项测试，但还没有新真实协议回归。正式测试集/多模型正式实验不能据本轮直接启动。

Stages仍为任务书1—4开发研究；CGPR延后。数据v0.4=432题/108组，旧292保留；T1多数先验高分和一处零项规则任务边界敏感样本均保留。主要入口phase1_pilot_results.md、phase1_pilot_error_analysis.md、phase1_pilot_conclusions.md；全部真实响应/评分/事后诊断/成本/图表齐备。没有正式模型能力总排名或因果难度结论。
'''
    prepend('PROJECT_STATE.md',current);prepend('PHASE1_STATUS.md',current)
    prepend('PHASE1_ACCEPTANCE.md','''# 当前门禁结论

调用与证据整理完成；本轮**输出协议可用性验收未通过**，任务书1—4仍未整体验收。预调用50测试通过不等于真实模型输出符合协议，事后56测试通过也不等于完成新的真实协议验证。正式集保持未冻结，先按benchmark_revision_plan.md修订协议和原子文本边界。
''')
    append('DECISIONS.md','''D025：本轮在线监测只覆盖外层JSON而未覆盖按题answer Schema，未及时止损；公开记录这一实现遗漏。后续shape monitor仅看公开answer_format，无Gold；真实协议回归尚未做。严格主分不改。

D026：bool/标量/唯一包装的事后格式适配仅作内容敏感性，转换不读Gold；36/72对68/72不能冒充预注册主成绩。97严格错误与40事后内容错误是同一批响应的不同口径。

D027：Steps错误中观察到输入字段/数值绑定，而非足够的纯算术或交互瓶颈证据；独裁者零项背景混入原子规则列质量疑点，正式集不冻结。
''')
    append('EXPERIMENT_LOG.md','''PROTO-P1-FAIL：发现条件题36份均输出bare bool、不符合规定对象；步骤单项18份均bare scalar。原监测只查outer JSON，未提前停止，按协议失败记录，非认定数学能力0。新增公开shape检查及两项回归后总56测试通过，无追加API。

SENSITIVITY-P1-001：事后类型包装不读Gold；Direct36/72、Steps68/72；相同72题配对36同对、32仅Steps对、0仅Direct对、4同错。该诊断不是主分；strict15/72及32/72保留。按题内容错Direct36/Steps4，四份Steps已逐条源文审查。
''')
    append('ISSUES.md','''## 本轮确认的问题与修复边界

- 现场answer Schema监测遗漏：已补公共shape校验与56测试，无新真实格式验证；本轮未及时停止的事实保留。
- 输出协议层级表达不足：大量bool/数值被放在answer标量位置；严格成绩主要受格式影响。下一版精简契约后先小批真实回归。
- 独裁者规则同时含A资源后果与B初始0背景，影响T1零项边界。原v0.4不追改，候选v0.5剥离背景并独立审核。
- 仅同一Agent标注，不能称独立人工审核；四个Steps内容错误不足以判断CGPR或稳定共同瓶颈。
- 第134网络尝试仅保存error_URLError与时间/预留，未保存更详细连接异常原因；不得编造HTTP码或失败账单。已导出可追踪失败索引。
''')
    append('CLAIMS_AND_EVIDENCE.md','''## 协议遗漏与内容敏感性限定

严格成绩15/72与32/72不能当作纯收益理解能力：69份Schema问题包含大量标量/对象不一致，现场监测遗漏已承认。事后Gold独立适配仅诊断，36/72与68/72不替代主分。Steps四例具体可见证据支持主体/输入绑定；零额规则混合背景例需独立复核。新56测试通过是代码校验，不是新的模型验证。科学结论以phase1_pilot_conclusions.md限定为准。
''')
    prepend('NEXT_STEPS.md','''# 立即下一步：先协议回归，后扩展研究

优先修订输出契约与独裁者背景/记账项边界；公开shape monitor已修复，仍需下一阶段少量真实验证。建议先12个跨任务格式检查×两提示=24正常请求、含重试最多28次/1元作为**待另批申请**，不使用本轮剩余额度。先把请求和格式检查做成可审查版本，再申请/执行。之后才离线审查24—36新候选模板、提交4家族小规模比较与正式集预算。当前正式冻结No-Go；CGPR继续延后。
''')
    append('dataset_quality_report.md','''## 真实试验后发现的质量限制

在线监测未检查每题answer内层对象，未及时停下持续标量/对象错误，已承认并补齐代码；真实格式回归待新预算。独裁者A资源原子文本混入B初始0背景造成零项边界敏感，需v0.5拆出背景，不改本轮Gold与响应。结构化步骤经事后格式适配后条件18/18、单项与组合各17/18，任务已显天花板；不是strict零分代表条件困难。上述问题禁止直接冻结正式集。
''')
    # Export the actually recorded network failure without inventing unavailable cause detail.
    raw=ROOT/'results/phase1_pilot_v04_raw'
    with sqlite3.connect(raw/'calls.sqlite3') as db:attempts=db.execute('SELECT id,cachekey,status,stamp,reserved,charged FROM calls WHERE phase=?',('phase1_pilot',)).fetchall()
    success_by_key={}
    for i,key,status,stamp,reserved,charged in attempts:
        if status=='success':
            obj=json.loads((raw/f'attempt-{i}.json').read_text(encoding='utf-8'));success_by_key[key]=obj
    failures=[]
    for i,key,status,stamp,reserved,charged in attempts:
        if status!='success':
            later=success_by_key.get(key,{})
            failures.append(dict(attempt_id=i,status=status,timestamp=stamp,reservation_cny=reserved,known_charge_cny=charged,
                                 sample_id=later.get('sample_id'),prompt_version=later.get('prompt_version'),later_success_attempt=later.get('attempt_id'),
                                 exception_detail='not persisted by original client; no raw HTTP response available; do not infer billing'))
    (R/'failure_log.json').write_text(json.dumps(failures,ensure_ascii=False,indent=2),encoding='utf-8')
    append('api_cost_report.md','''费用口径补充：0.0338944元仅为144份已知usage响应的原价估计，失败尝试计费未知；按保守记账另保留0.0223536元，账本总上界估计0.2257200元。145次尝试中1次error_URLError随后同请求成功；失败索引见results/phase1_pilot_v04/failure_log.json，没有重跑新题或用余量修复格式。
''')
    print('Disclosed monitoring failure; strict grades/raw responses unchanged; secondary results and failure log recorded.')

if __name__=='__main__':main()
