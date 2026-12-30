"""Factual cross-model delivery from completed real logs. Never calls models."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def rows(p):return [json.loads(x) for x in (ROOT/p).read_text(encoding='utf-8').splitlines() if x.strip()]
def sha(p):return hashlib.sha256((ROOT/p).read_bytes()).hexdigest()
def table(head,rs):return '| '+' | '.join(head)+' |\n| '+' | '.join('---' for _ in head)+' |\n'+''.join('| '+' | '.join(str(x) for x in r)+' |\n' for r in rs)
def write(name,text):
    p=ROOT/'docs'/name;a=ROOT/'docs/archive/pre_cross_model_20261213'/name
    if p.exists() and not a.exists():a.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,a)
    p.write_text(text.strip()+'\n',encoding='utf-8')
def prepend(name,title,text):
    p=ROOT/'docs'/name;old=p.read_text(encoding='utf-8') if p.exists() else ''
    if old.startswith(title):old=old.split('\n\n---\n\n',1)[-1]
    write(name,title+'\n\n'+text+'\n\n---\n\n'+old)
def main():
    s=read('results/cross_model_v4/summary.json');budget=read('results/cross_model_v4/formal_cost_scenarios.json');plan=read('configs/cross_model_v4/plan.json');formal=read('configs/formal_v05/plan.json');tests=read('results/formal_candidate_v05/test_report.json');pred=rows('results/cross_model_v4_raw/predictions.jsonl');dev=rows('configs/cross_model_v4/samples.jsonl');gate=s['gate_passed'];frozen=(ROOT/'data/benchmark_v1/freeze_manifest.json').exists()
    assert s['complete'] and len(pred)==72
    n=tests['tests_run'];norm_count=sum(bool(p['monitor']['normalization']) for p in pred);unparse=sum(not p['monitor']['interpretable'] for p in pred);strict=sum(p['monitor']['protocol_valid'] for p in pred)
    results=table(['模型/提示','严格PC','合法提取','无法解析','SAA','E2E'],[[key,f"{round(v['protocol_compliance']*12)}/12",f"{v['interpretable']}/12",12-v['interpretable'],f"{v['semantic_correct']}/12",f"{v['end_to_end_correct']}/12"] for key,v in s['cells'].items()])
    if gate:
        receipt=dict(version='cross-model-v4-engineering-only',engineering_gate_passed=True,request_sha256=plan['request_sha256'],protocol_version=plan['prompt_version'],models={k:dict(interface_valid=v['interface_valid'],response_model=v['response_model']) for k,v in s['stage_a'].items()},valid_extraction_by_cell={k:v['interpretable'] for k,v in s['cells'].items()},monitor_fields_agree=s['all_monitor_fields_agree'],semantic_accuracy_used=False,development_only=True,normal_responses=72,formal_paid_authorization=False)
        dest=ROOT/'results/cross_model_v4/compatibility_receipt.json';encoded=json.dumps(receipt,ensure_ascii=False,indent=2)
        if dest.exists() and frozen:assert dest.read_text(encoding='utf-8')==encoded
        else:dest.write_text(encoded,encoding='utf-8')
    status='已正式冻结Benchmark v1.0' if frozen else '跨模型工程门已通过，等待发布程序完成' if gate else '未冻结：跨模型工程门未通过'
    state=f'''{status}。本轮72开发响应、{s['cost']['network_attempts']}网络尝试，严格PC{strict}/72、合法提取{72-unparse}/72；{unparse}不可解析，{norm_count}份触发保守提取。六设置详细结果见cross_model_protocol_validation.md。在线离线全量一致={s['all_monitor_fields_agree']}；系统性不可解析={len(s['systematic_unparseable'])}；语义正确率未参与门槛。输入{s['input_tokens']}、输出{s['output_tokens']} tokens，忙时无折扣原价估算{s['estimated_original_busy_no_discount_cny']}元，保守账本{s['cost']['upper_estimated_cost_cny']}元（非账单）。本轮授权结束后关闭，不能转用余量。

数据规模及原始内容不变：2419/60模板/420状态组/300关系，376Dev/2043heldout，1049固定正式=580核心+469辅助，284完整正式关系/0单侧/16仅Dev。历史144、48和12响应及旧评分不覆盖。当前{n}项本地工程测试通过。任务书1、2已达范围验收；3{'发布验收完成' if frozen else '等待发布完成' if gate else '仍受工程门阻塞'}。CGPR继续第二阶段。

本轮72已经替代旧20兼容请求；正式剩6294正常（120+6174），最多6924尝试（132+6792），不是重复6314。正式未授权/0调用；建议正式145元帽，本轮最多5元纳入同组150元规划，旧历史批次另列。实测缩放的正式预期{budget['formal_scenario_total_cny']['expected']}元、保守情景{budget['formal_scenario_total_cny']['conservative']}元；5000输入参考情景106.35811元，不是实测均值。Key已通过四模型Stage A，无需新增Key；参数内部实现和别名长期不漂移不能证明。

恢复入口USER_CROSS_MODEL_DIRECTIVE_20261213.md、cross_model_protocol_validation.md、model_compatibility_report.md、BENCHMARK_FREEZE_REPORT.md和NEXT_STEPS。不要重新执行已结束的历史或本轮开发批次。'''
    write('cross_model_protocol_validation.md',f'''# 跨模型统一协议开发验证（2026-12-13）

结论：{'通过' if gate else '未通过'}调用前冻结的工程验收门。{status}。不以语义正确率或严格包装格式成绩决定冻结。

{results}

四模型Stage A权限/模型ID/结构/usage检查均为{s['interface_all_four_valid']}。12题六博弈各2，任务3识别/3单项/3组合/2条件/1主体；包含旧独裁者重复非法JSON题与复杂PG/trust规则。不是总体统计样本，六设置对应同一12题，不能当72独立任务或正式排名。

严格合规{strict}/72，可确定提取{72-unparse}/72，无法解析{unparse}/72；规范化{norm_count}份，类型计数{s['normalization_triggers']}。缺少标记仅当整份JSON值/唯一完整json围栏/恰含answer和可选解释的完整对象满足类型才提取；所有其他情况弃权，不猜补。具体规则和门槛原文位于configs/cross_model_v4/protocol.md，SHA {plan['protocol_sha256']}。

门槛：六设置各≥11/12可提取、四模型接口有效、在线/离线全量一致、无已知评分实质误接受、同模型同任务≥2不同样本不可解析视为系统性；严格PC和SAA不是门。实际系统性项{s['systematic_unparseable']}。异常每份均在原始响应和monitor记录；无人工/LLM修复。

实际{s['cost']['network_attempts']}网络尝试/{s['cost']['successful_responses']}成功响应，缓存复用{sum(r['cache_hit'] for r in pred)}，截断{sum(r['finish_reason']=='length' for r in pred)}。输入{s['input_tokens']}输出{s['output_tokens']}，总{s['input_tokens']+s['output_tokens']}。忙时无折扣原价估算{s['estimated_original_busy_no_discount_cny']}元；最高价保守记账{s['cost']['upper_estimated_cost_cny']}元，未取到平台账单，不称实扣。90/5帽未越。

调用前快照results/cross_model_v4_preflight；原始结果results/cross_model_v4_raw；离线分数、原始SHA、tokens和预算在results/cross_model_v4。旧31/48、10/12及144份成绩原版本保留。preflight记录107测试是调用前状态；当前测试数{n}是后续正式准备工程验证，不回写预注册快照。

独裁者失败详查见同目录preflight/historical_dictator_review.json：Direct第7行2041列未转义换行且尾部另一Answer，分步第7行1574列未转义双引号，后文还有value字段；两份均非length且native_schema=false。原样保留、未用末尾更正覆盖最初答案。编号A扣款与B入款及当前触发口径已核对，未发现已确立的任务缺陷；文本可能诱发混淆不是因果证据，不删题。新协议把解释移到JSON外，变化仅能归于整体协议干预，不能凭本次确定模型内部原因。
''')
    compatibility=[]
    for model in s['stage_a']:
        rs=[r for r in pred if r['model']==model]
        compatibility.append([model,len(rs),'成功' if all(not r['interface_issue'] for r in rs) else '有异常',sorted({r['response_model'] for r in rs}),max(r['usage']['completion_tokens'] for r in rs)])
    write('model_compatibility_report.md','# 四模型真实接入核验\n\n'+table(['请求ID','真实响应','接口/身份/用量','实际返回ID','最大输出tokens'],compatibility)+'''
共同请求：千问AI平台POST https://maas.qianwenaiapi.com/compatible-mode/v1/chat/completions，temperature=0、max_tokens=2048、enable_thinking=false、stream=false、无response_format。所有账户调用均复用已有Key。Stage A四次算在72内，没有另外20次接入检查。HTTP成功和无reasoning_content/reasoning_tokens仅是可观察兼容性，不证明服务内部没有钳制温度、隐藏推理或别名更换权重；没有使用检测不到就宣称绝对关闭的论证。逐份原始完整响应已保留。

Qwen/DeepSeek按命名快照使用，GLM/Kimi为平台别名。未对不同模型增加硬Schema、答案提示或错误反馈。Kimi文档不支持原生结构化输出，故统一Prompt协议。公开限流不是账户有效限额；串行6RPM，本批观测不能证明高并发能力，正式仍按该速率。GLM/Kimi没有分步正式组，不将Qwen/DeepSeek分步效果推广给它们。

官方模型页、Thinking/温度/限流原文及价格条件见api_compatibility_audit.md。本轮重新核实四个ID、忙时价格和兼容端点；DeepSeek旧版目录顶部出现动态限流说明，所选快照段仍列15000RPM/1200000TPM，账户档位需控制台确认，不混为固定账户承诺。无需用户新增Key，但未来权限或余额变化可能使正式运行暂停。
''')
    md=table(['模型','正式正常调用','预期费用元','保守情景元','5000输入参考元'],[[model,v['calls'],v['expected'],v['conservative'],v['legacy']] for model,v in budget['models'].items()])
    token_table=table(['模型/提示','输入均值/中位/P95/最大','输出均值/中位/P95/最大'],[[key,' / '.join(f"{v['input'][k]:.2f}" for k in ('mean','median','p95','maximum')),' / '.join(f"{v['output'][k]:.2f}" for k in ('mean','median','p95','maximum'))] for key,v in s['tokens_by_cell'].items()])
    write('formal_experiment_budget.md',f'''# 更新正式预算（未授权）

{md}

正式合计预期{budget['formal_scenario_total_cny']['expected']}元，保守情景{budget['formal_scenario_total_cny']['conservative']}元，旧5000输入/Direct150输出/Step900参考106.35811元。**建议正式硬帽145元；本轮开发授权帽5元纳入同组整体150元规划**，而非在150之外另加；实际本轮费用只计一次。更早的144、48、12和IR历史独立预算另列api_cost_report，不重复计入本组。未取得服务账单，以上为原价/保守估计。正式仍未授权。

本轮实际忙时无折扣估计{s['estimated_original_busy_no_discount_cny']}元、保守账本{s['cost']['upper_estimated_cost_cny']}元。预计本轮+正式{budget['expected_combined_cny']}元，保守合计{budget['conservative_combined_cny']}元，不等于已花费用或保证完成的上界。

{token_table}

本轮72替代旧20 Batch0。后续6294正常：120首批+6174剩余；按10%尝试余量向上取整为6924，子帽132/6792。金额子帽5/140，总145。两帽同时生效；本轮未用的90/5余量不能转成正式授权。串行6RPM理论派发17.48小时，规划18—36小时，失败/网络可延长。

实测缩放依据：每模型×提示12题的输入tokens/消息正文字节比例，用于1049正式Prompt离线字节数；输入含chat framing仅被比例近似。输出采用每设置实测均值，并对正文更长的正式题向上按长度比缩放、不超过已固定2048输出上限。该长度相关性未被证明，是费用情景，不是准确预测。保守输入用最大观测比×1.25+64 framing；输出max(P95,1.5均值)×长度比×1.25；最高阶梯计费并加10%重试情景。12题针对格式风险，不能当正式总体成本样本。P95采用排序下标floor(.95*(n-1))。每请求最大输出与逐次费用预留仍由客户端硬帽控制。

5000输入是人为保守参考，不是任何模型实测均值或数学上界；Direct150也不是输出上界。真实token全分布和公式可复算于results/cross_model_v4/formal_cost_scenarios.json。首120题结束只看工程/预算和预声明预测，不按准确率调Prompt/题目/评分。若预计成本超剩余预算，暂停报告。

平台原价每百万tokens输入/输出：Qwen≤32k为0.2/0.8，DeepSeek忙时2/8（UTC+8 22—08闲时1/4），GLM≤32k为6/24，Kimi6.5/27；不假设闲时/缓存优惠，最高阶梯用于保守预留。来源：[Qwen](https://platform.qianwenai.com/docs/models/qwen3-7-flash)、[DeepSeek](https://platform.qianwenai.com/docs/models/deepseek-v4-1-flash)、[GLM](https://platform.qianwenai.com/docs/models/glm-5-1)、[Kimi](https://platform.qianwenai.com/docs/models/kimi-k2-6)。价格在本轮执行前重新读取；别名、计费和账户可能变化，正式前核对，不静默更换模型。
''')
    write('formal_experiment_plan.md',f'''# 正式四模型方案：兼容检查已合并，执行未授权

固定1049题：580核心+469辅助，四模型Direct同题；Qwen/DeepSeek额外同题分步，共6294。模型ID为qwen3.7-flash-2026-07-15、deepseek-v4.1-flash-1017、glm-5.1、kimi-k2.6，统一参数及协议见model_compatibility_report，不能把命名快照和别名都称不可变权重。

本轮72开发验证取代旧20接入检查；不重复Batch0。正式仅Batch1原固定顺序前120请求（20题×六设置）及Batch2剩6174；最大132+6792=6924尝试，建议5+140=145元子帽，本轮5元纳入同组150规划。授权文件必须另有真实用户批准、request哈希、batch plan哈希和authorized_batches；当前不存在approval.json。

新协议v4.0，末尾标记<<<ANSWER>>>/<<<END>>>；解释在块外，仅公开类型Schema，native_schema=false。原v3/v3.1负结果保留。正式请求哈希{formal['request_sha256']}，selection1049成员保持，未根据模型正式成绩改题。冻结状态：{status}。

正式停止：身份变动、可观察Thinking、缺usage或length/异常finish立即停；每模型×提示最近20份出现2份不可解析则停，严格标记不合规但保守可提取不会单独停机。HTTP鉴权/不可重试错误停，网络/429/5xx有限退避并计尝试和预留；任一费用/次数帽或未解决pending均停。前批必须完整且工程回执通过才可下一批，不能按正式SAA决定更改。预测成本超总帽时亦暂停。源码/数据/协议哈希失配在读Key前拒绝。

恢复复用同一SQLite缓存、Prompt版本及固定清单，缓存不算新调用；保留早先批预测与所有原始失败，不重复计数。若接口条件必须改变，创建独立实验版本和更正说明，不拼接不同协议/参数为统一主结果。统计方案在首个正式请求前冻结，核心/辅助分开、配对/聚类和284完整关系均固定。正式结果目前为0，不能运行120或6174，须用户独立明确授权。
''')
    # These definitions must remain byte-identical after release, not be rewritten
    # with a new status date after the release hash has been taken.
    if not frozen:
        archived=(ROOT/'docs/evaluation_protocol.md').read_text(encoding='utf-8')
        if not archived.startswith('# 当前规范：payoff-answer-v4.0-terminal'):
            write('evaluation_protocol.md','# 当前规范：payoff-answer-v4.0-terminal\n\n'+(ROOT/'configs/cross_model_v4/protocol.md').read_text(encoding='utf-8')+'\n\n上述规范用于本轮和后续正式v1.0；原v3/v3.1实验依各自评分版本保留，不重评覆盖。以下为历史协议记录。\n\n---\n\n'+archived)
        sap=(ROOT/'docs/statistical_analysis_plan.md').read_text(encoding='utf-8')
        if not sap.startswith('# 当前SAP-v1.1：v4输出协议'):
            write('statistical_analysis_plan.md','''# 当前SAP-v1.1：v4输出协议、正式响应仍为0

本补充替换此前“v3.1尚未确认”的状态，不改变统计估计量。统一v4解析器；语义相等沿用v3 canonical，统计聚合相同。主指标仍三个核心任务SAA等权宏平均，核心580与辅助469分报；总体逐题微平均只作次指标，不能以辅助题高分抬高核心排名。T1集合EM及F1，T2精确Fraction，T3全部参与者EM；PC、合法提取、不可解析、SAA、E2E分别报告。

四模型Direct相同1049题，Qwen/DeepSeek分步也同题配对；没有GLM/Kimi分步结论。8项验证性比较（六模型对及两提示对）、seed20261215、模板聚类Bootstrap2000次95%区间、六游戏家族敏感性符号翻转及Holm校正保持。复杂度/交互、ID/OOD分组是关联描述，OOD仅相对开发分布，非预训练未见证明。

284完整对照关系（different149/equal99/equivariant36）全保留分母；单侧关系0，另外16均Dev，不进正式pair分母。缺失/非法类型/服务失败分别计原因，准确率计0，不能只分析成功两端；正确/错误但一致分开。解释正确而明确答案错误仍错，不推测内部心理原因；多标签错误须原文/轨迹证据，不明归因标unknown。格式误差和可见语义错分报。

本轮72仅开发工程与用量校准，不算正式准确率；旧20接入取消，后续正式6294，所有成本/失败/缓存独立记录。仅按工程和预算决定批次继续，禁止按正式结果调整Prompt、评分或题目。正式后新增分析标exploratory，不改验证性门槛。下方保留原SAP研究问题、聚类与限制细则，历史协议状态句由本补充覆盖。

---

'''+sap)
    acceptance=read('results/formal_candidate_v05/acceptance.json');acceptance.update(frozen=frozen,decision='FROZEN_V1' if frozen else 'READY_FOR_RELEASE_V4' if gate else 'NO_FREEZE_CROSS_MODEL_GATE_FAILED',blocking_criteria=[] if gate else [6])
    for r in acceptance['criteria']:
        if r['id']==5:r['evidence']=f'{n}工程测试；新v4只替换解析，原canonical/聚合不变；逐份在线离线复核'
        if r['id']==6:r.update(status='PASS_V4_WITH_OLD_FAILURES' if gate else 'FAIL_BLOCKER',evidence='results/cross_model_v4/summary.json；工程门不读语义准确率')
        if r['id']==12:r.update(status='PASS' if frozen else 'READY_FOR_RELEASE' if gate else 'READY_NOT_FROZEN')
    (ROOT/'results/formal_candidate_v05/acceptance.json').write_text(json.dumps(acceptance,ensure_ascii=False,indent=2),encoding='utf-8')
    write('formal_benchmark_acceptance.md','# v4最终验收矩阵\n\n'+table(['项','要求','状态','证据/限制'],[[r['id'],r['criterion'],r['status'],r['evidence']] for r in acceptance['criteria']])+'\n其他离线质量结论继续依原真实证据，不重造6000状态/270见证。原31/48及10/12失败不改，新门是用户在本轮调用前明确调整的工程准则。\n')
    release_text='尚未生成正式发布清单。'
    if frozen:
        release=read('data/benchmark_v1/freeze_manifest.json');release_text=f"发布主数据SHA256：{release['dataset_sha256']}。候选cdd06c…原字节保留；发布仅增加版本来源元数据，不改问题/状态/答案或选择。公开/私有分区、代码zip和全SHA均在freeze_manifest。"
    write('BENCHMARK_FREEZE_REPORT.md',f'''# Benchmark冻结审查：{status}

{state}

{release_text}

发布内容：完整2419、Dev376、heldout2043（核心1041/诊断1002）、正式固定1049（580/469）、ID/OOD各划分、300关系与284正式完整关系、私有答案/模板/完整注释/语义见证、Prompt/解析/规范化/评分/SAP、模型配置、种子、代码与依赖环境SHA。对照成员与这些子集重叠，不能再相加；2419不是正式全部运行量。

剩余局限不隐藏：ID模板先验仍可预测；60组合共享六主干非60独立机制；单Agent编写/三路校验可能共错、无独立人工审核；有限改写和无跨游戏OOD；开发结果非正式能力证据，12题兼容不保证总体或持续兼容；最终答案准确率不能独立分解所有规则识别/条件/计算能力；别名可能漂移。正式后发现缺陷用新版本及独立更正报告，不能看成绩改v1.0。
''')
    prepend('dataset_card.md','# 当前发布状态（v4跨模型确认后）',status+'。完整2419、Dev376、heldout2043、正式1049=580核心+469辅助，284完整正式关系/0单侧；规模/内容/选择未改。\n\n'+release_text+'\n\n当前规范v4，PC/合法提取/SAA/E2E分报；公开与private_gold隔离。以下历史卡片中的未冻结状态由本段覆盖，任务/机制局限继续有效。')
    tasks=table(['任务书项','交付','实现代码','验证证据','状态'],[
        ['1 研究现状','phase1_literature_synthesis、literature_review、相关工作矩阵','文献/来源及实际阅读记录','全文/方法/代码核验范围、研究不足及路线','完成（定向综述范围）'],
        ['2 数据构建','dataset_card、语义规范、质量审查','build_formal_candidate、独立reference/ledger','2419/60/420/300；既有6000合法状态/270见证/Gold哈希','完成（数据构建范围）'],
        ['3 可复现基准','v4协议、冻结报告、SAP、复现指南','task_answer_protocol、score_protocol_v4、预算/隔离/批次机制',f'{n}测试及72真实六设置工程验证；不靠正确率过门','完成（发布验收）' if frozen else '工程通过，待发布' if gate else '工程门阻塞'],
        ['4 多模型研究','1049同题×六设置清单/预算','run_formal_experiment、analyze_formal_experiment','正式6294请求已准备，0正式调用','未授权/未执行']])
    for name in ('PHASE1_ACCEPTANCE.md','TASKBOOK_TRACEABILITY.md','phase1_taskbook_delivery_v05.md'):write(name,'# 第一阶段任务书验收\n\n'+tasks+'\n\n'+status+'。第1—3项'+('全部达到当前范围验收条件，结束Benchmark开发' if frozen else '尚不能宣布全部发布验收')+'。第4项及后续统计/论文仍需真实正式结果，第5项CGPR继续延后；不是整个毕业设计完成。\n')
    for name in ('PROJECT_STATE.md','PHASE1_STATUS.md','CLAIMS_AND_EVIDENCE.md','EXPERIMENT_LOG.md'):prepend(name,'# 2026-12-13 四模型统一协议验证与发布',state)
    prepend('DECISIONS.md','# D048—D054：跨模型验证与发布',f'''D048：用户授权72/90/5仅开发，合并原20 Batch0，Stage A四次含在72内；正式仍未授权。

D049：v4标记及保守全响应提取、每设置11/12与系统性定义在调用前固定；PC和SAA不当门，不回评历史。

D050：四模型Stage A成功，同Key、ID一致；服务端内部温度/Thinking不可由200证明，不换模型。

D051：全部72响应工程门结果={gate}，在线离线一致={s['all_monitor_fields_agree']}；真实结果和失败原文保留。

D052：正式只余6294/6924，120+6174，5+140=145元正式建议帽，本轮5元计入同组150规划；不重复20检查或转用余额。

D053：成本以四模型真实usage和全部正式Prompt字节缩放，报告期望/保守/旧5000参考及小样本局限，非发票。

D054：{'工程门通过，按已有离线质量发布并结束开发；不扩题、不碰正式结果' if gate else '工程门仍未过，不冻结，按具体不可解析病例定位最小问题'}。冻结状态={frozen}；第4项预算须单独批准。''')
    write('NEXT_STEPS.md',f'''# 下一步：{'结束Benchmark开发，等待正式授权' if frozen else '完成发布步骤' if gate else '处理真实跨模型工程阻塞'}

1. 本轮72/90/5执行结束后关闭；不再重复20 Batch0或旧12/48批次。不扩数据、不开展CGPR。
2. {'已发布v1.0，第1—3项可验收；不得按正式结果改协议/题目/Gold' if frozen else '工程通过后运行freeze_benchmark并验证所有SHA' if gate else '审查cross_model_protocol_validation具体问题，不放宽语义，不自行换模型；额外调用另批'}。
3. 正式6294正常/6924最多尝试/建议145元，尚未授权。本轮5元计入同组150规划。申请时展示实测缩放预算；现有Key已可访问四模型，无需新增Key。
4. 获明确正式授权后，显式Batch1固定120/132尝试/5元，工程通过再Batch2 6174/6792/140元；每批/总帽、哈希、缓存、真实响应和失败记录完整；不按正确率调整。
5. 离线依SAP评分核心/辅助、ID/OOD、284关系、配对/聚类Bootstrap/Holm及真实错误；Qwen/DeepSeek分步结论不推广到另外两模型。
''')
    prepend('ISSUES.md','# 当前剩余问题（跨模型批次后）',('真实工程门已通过；' if gate else '工程门未过；')+status+'。正式预算未授权是下一阶段边界。参数内部实现、别名漂移、单Agent验证、模板先验和OOD定义等为明确局限，详见数据卡。旧非法JSON负结果不覆盖。')
    for name in ('api_cost_report.md','phase1_pilot_budget.md','api_setup.md'):prepend(name,'# 本轮四模型开发授权已执行',state)
    prepend('protocol_engineering_options.md','# v4统一协议已用于真实跨模型开发验证',f'原B+C提案已经用户明确采用并在调用前定版为{plan["prompt_version"]}，含预声明整份JSON保守提取。工程门通过={gate}，PC{strict}/72、合法提取{72-unparse}/72；不使用原生Schema，不改原v3 canonical，不回评历史。以下为先前提案比较记录，当前规范见evaluation_protocol.md。')
    prepend('reproducibility_guide.md','# 当前v4复现及正式执行边界',f'本轮72真实开发数据已落盘，离线analyze_cross_model_validation.py、estimate_formal_cost_v4.py可复算。原始源码/协议/请求快照在cross_model_v4_preflight。协议/SAP发布后不再改，旧构建/prepare脚本不能覆盖冻结配置。当前{n}工程测试；正式runner默认dry-run，另需独立approval.json和--batch 1/2及已发布SHA；无审批不读Key。已有72取代20兼容，不重复调用。')
    ag=ROOT/'AGENTS.md';ls=[x for x in ag.read_text(encoding='utf-8').splitlines() if not x.startswith('- 最新指令 ')];ls.insert(2,f'- 最新指令 docs/USER_CROSS_MODEL_DIRECTIVE_20261213.md：72/90/5开发批次已执行，工程门={gate}，冻结={frozen}，不能复用余量或重复旧20 Batch0。正式6294/6924/建议145元仍未授权；本轮5元计入150整体规划。不扩题、CGPR延后。');ag.write_text('\n'.join(ls)+'\n',encoding='utf-8')
    rootreadme=ROOT/'README.md';title='# 当前阶段：四模型协议验证与v1.0发布';old=rootreadme.read_text(encoding='utf-8');old=old.split('\n\n---\n\n',1)[-1] if old.startswith(title) else old;rootreadme.write_text(title+'\n\n'+state+'\n\n---\n\n'+old,encoding='utf-8')
    print(json.dumps(dict(real_responses=72,engineering_gate=gate,frozen=frozen,remaining_formal=6294,formal_authorized=False,tests=n),ensure_ascii=False))
if __name__=='__main__':main()
