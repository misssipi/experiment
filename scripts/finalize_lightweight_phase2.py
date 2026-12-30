"""Record this completed research/audit deliverable without changing frozen artifacts."""
import hashlib
import json
from pathlib import Path
import py_compile

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'results/lightweight_phase2_20261215'
DOCS=['revised_research_direction','lightweight_model_selection','local_hardware_audit',
      'lightweight_reasoning_literature_review','lightweight_bottleneck_analysis_plan',
      'candidate_algorithm_design','accuracy_efficiency_evaluation_plan','revised_phase2_experiment_plan']
TITLE='# 2026-12-15 研究方向调整：轻量模型免训练收益计算增强'
STATUS='''
最新指令：[轻量模型方向修订](USER_LIGHTWEIGHT_PHASE2_DIRECTIVE_20261215.md)，本轮已明确允许免费本地开发研究与离线候选设计，覆盖此前阶段二一律延后的限制。全部付费模型、余额GET、旧正式队列继续关闭，pause及资金停止门保留；本地localhost免费探测不属于恢复旧队列。

已交付八份指定文档，入口[修订研究方向](revised_research_direction.md)及[阶段计划](revised_phase2_experiment_plan.md)。本机i9-13900H、约32GB内存，已验证Ollama CPU推理；仅识别Intel核显，WMI被拒，峰值显存未测。Ollama0.40.21仅标准qwen3:0.6b可直接研究；四个econ-*来源不明，未用于基线。新候选权重未下载。

本轮24次免费真实本地开发调用（12已有开发示例×Direct/Stepwise），0重试、原生Thinking全部关闭；两提示各2/12正确，均12/12 JSON合法、10/12 answer类型有效。该方便样本/新JSON协议不是冻结v4正式比较，不能外推总体性能或声称小模型间区分效度成立。原始响应、digest、配置、逐题评分与资源见results/lightweight_phase2_20261215/。独立离线评分仅使用既有开发说明推导，未读private_gold，推理进程未读答案。

模型选择优先补测Qwen3-1.7B/4B，8B作规模上界，0.6B仅下界诊断；主模型尚未定型。候选“证据局部语义转换＋显式阶段账本”未实现完整增强、未确认创新；2026 PTC-Decoder、PA-Tool等构成重要近邻。必须击败同模型同题同预算B2/B3/B4及固定分块/Schema-only对照。CGPR不预定。

保留官方DS1623及部分分析，旧Stepwise关闭原生Thinking，不称Thinking实验。原正式Gold曝光2419条保守保留，新独立封存集与真正强模型Thinking参照均待准备；当前未获得增强接近/超过强模型的结论。原6294矩阵与任务书第4项最终验收仍未完成。

本轮付费API0、余额GET0、旧队列恢复0；本轮仅公开网页调研及localhost请求。37项公开冻结路径hash一致，2031个既有证据文件前后hash一致，7项私有冻结不在本轮重新读取范围。下一步为较大本地模型来源固定与开发能力筛选、真实错误标注、基线及候选机制实验；正式付费R组仍需未来独立预算授权。
'''

def prepend(path, body):
    p=ROOT/path
    old=p.read_text(encoding='utf-8') if p.exists() else ''
    if old.startswith(TITLE): return
    p.write_text(TITLE+'\n'+body.strip()+'\n\n---\n\n'+old,encoding='utf-8')

def main():
    for name in DOCS:
        p=ROOT/'docs'/f'{name}.md'
        assert p.exists() and p.stat().st_size>1000
    for p in ('scripts/audit_lightweight_local.py','scripts/run_lightweight_dev_smoke.py','scripts/summarize_lightweight_dev_smoke.py','scripts/finalize_lightweight_phase2.py'):
        py_compile.compile(str(ROOT/p),doraise=True)
    prepend('docs/PROJECT_STATE.md',STATUS)
    prepend('docs/EXPERIMENT_LOG.md',STATUS)
    prepend('AGENTS.md',STATUS.replace('(USER_LIGHTWEIGHT_PHASE2_DIRECTIVE_20261215.md)','(docs/USER_LIGHTWEIGHT_PHASE2_DIRECTIVE_20261215.md)').replace('(revised_research_direction.md)','(docs/revised_research_direction.md)').replace('(revised_phase2_experiment_plan.md)','(docs/revised_phase2_experiment_plan.md)'))
    prepend('docs/DECISIONS.md','''
LW-P2-01：本轮明确许可启动轻量模型本地开发研究，不解除付费停止门；原Benchmark及结果原样保留。
LW-P2-02：旧DS Stepwise为原生Thinking关闭；真正Thinking独立待测，不据旧高分否定Benchmark。
LW-P2-03：优先1.7B/4B开发筛选，0.6B不作唯一主要模型；econ-*来源/训练未核实，暂排除。
LW-P2-04：已有正式Gold曝光，不重称未污染最终集；新封存版本与高难扩展是不同决定。
LW-P2-05：候选局部语义接口/阶段账本未定型；统一执行器、Schema与预算，B2/B4为主比较，PAL/PoT为必要对照。
LW-P2-06：本轮24本地真实响应及负面证据保留；新协议不能直接对比旧强模型成绩。完整计划见revised_phase2_experiment_plan.md。
''')
    prepend('docs/NOVELTY_STATUS.md','''
当前转向轻量模型免训练系统，不预定CGPR。PAL/PoT、CLOVER、Logic-LM++、CRITIC已覆盖计算外移/分解/反馈；2026 PTC-Decoder、PA-Tool、Instruction Retrieval及Artifact Distillation进一步限制创新声明。详见lightweight_reasoning_literature_review.md及candidate_algorithm_design.md。
最有依据候选是证据局部语义接口与阶段账本，但小模型增益、同预算机制差异及原创性均未证明。本轮只完成0.6B的24开发调用，未实现完整增强，不宣称首次、领先或超过强模型。旧CGPR负结果及未完成近邻审查全部保留。
''')
    prepend('docs/NEXT_STEPS.md','''
按revised_phase2_experiment_plan.md的G1—G5推进：先固定1.7B/4B权重来源并做免费开发筛选；再比较B1/B2/B3/B4、标注真实小模型错误，最后选择候选。新封存评估集在方法冻结后准备。所有历史--run、余额GET和付费调用继续禁止；不因本轮本地许可恢复旧队列。
''')
    prepend('docs/ISSUES.md','''
当前未解决：1.7B/4B/8B实际能力与速度、标准Ollama权重revision映射、四个econ-*训练来源、峰值内存测量、独立新评估集及第二标注者、候选实现和同预算增益、强模型Thinking新预算。WMI只读访问拒绝，已用注册表和Windows内存接口完成有限替代，不宣称穷尽硬件枚举。
''')
    prepend('docs/CLAIMS_AND_EVIDENCE.md','''
Claim：本机可运行标准名0.6B免费开发推理。Evidence：24真实响应、硬件/ps及dev_smoke_summary。Status：有限实测；不能证明上游权重精确来源或主模型适合。
Claim：v1.0值得继续轻量模型诊断。Evidence：任务覆盖与本轮0.6B存在困难。Contrary/limitations：没有多规模区分度证据，旧正式Gold已曝光；Status：有条件适用，不是新独立最终评估。
Claim：局部语义接口/阶段账本值得检验。Evidence：已有强模型部分分析与0.6B开发错例。Contrary：与PAL/PoT/CLOVER/PTC/PA-Tool重合，增强未实现；Status：候选，不是创新或有效性结论。
''')
    log=ROOT/'docs/search_log.md'
    with log.open('a',encoding='utf-8') as f:
        f.write('\n\n## 2026-12-15 轻量模型方向定向更新\n\n查询、来源、版本差异、方法阅读深度及未核实项见lightweight_reasoning_literature_review.md；含2026 PTC-Decoder/PA-Tool/Artifact Distillation及模型官方卡。无代码复现、无付费模型文献裁判。\n')
    before=json.loads((OUT/'preservation_before.json').read_text(encoding='utf-8'))
    changes=[p for p,h in before['preserved_hashes'].items() if hashlib.sha256((ROOT/p).read_bytes()).hexdigest()!=h]
    assert not changes,changes
    checks={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest()==r['expected'] for p,r in before['frozen_public_checks'].items()}
    assert all(checks.values())
    outputs=[ROOT/'docs'/f'{name}.md' for name in DOCS]
    receipt={'delivered_documents':[p.relative_to(ROOT).as_posix() for p in outputs],
        'hashes':{p.relative_to(ROOT).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in outputs},
        'new_local_model_calls':24,'new_paid_api_calls':0,'new_balance_calls':0,
        'public_frozen_checks':len(checks),'all_public_frozen_match':True,
        'preserved_evidence_files':len(before['preserved_hashes']),'changed_evidence':changes,
        'scripts_compile':4,'private_gold_opened':False,'formal_queue_resumed':False}
    (OUT/'delivery_receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt,indent=2))

if __name__=='__main__':main()
