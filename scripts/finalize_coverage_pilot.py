"""Finalize disabled 96-job coverage pilot, reports and hashes. No inference."""
import json,sys,statistics,subprocess
from pathlib import Path
from collections import Counter
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_coverage_pilot import OUT,OLD,BANK,jl,read,sha,dump,lines
def md(n,t):(OUT/n).write_text(t+'\n',encoding='utf8')

def main():
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Already sealed; do not overwrite')
    summary=read(OUT/'preparation_summary.json');coverage=read(OUT/'coverage_summary.json');isolation=read(OUT/'data_isolation_audit.json')
    plan=read(OUT/'preselection_plan.json');panel=jl(OUT/'pilot_public24.jsonl');selection=jl(OUT/'panel_selection_audit48.jsonl');measure=jl(OUT/'input_token_measurements96.jsonl')
    # Timing-only postprocessing after the example design and subset are fixed.
    # No correctness field is accessed or fed back to construction/selection.
    historical=json.loads((ROOT/'results/fewshot_pilot_v21/scored_rows.json').read_text(encoding='utf8'))
    cost={m:[r['wall_seconds'] for r in historical if r['method']==m and r['task_type']=='combined'] for m in ('P0','P2')}
    timing={g:24*statistics.mean(cost['P0' if g=='G0' else 'P2']) for g in ('G0','G1','G2','G3')};hours=sum(timing.values())/3600
    lengths={g:dict(min=min(r['input_tokens'] for r in measure if r['method']==g),median=statistics.median(r['input_tokens'] for r in measure if r['method']==g),max=max(r['input_tokens'] for r in measure if r['method']==g),total=sum(r['input_tokens'] for r in measure if r['method']==g)) for g in ('G0','G1','G2','G3')}
    bysample={}
    for r in measure:bysample.setdefault(r['sample_id'],{})[r['method']]=r['input_tokens']
    deltas={name:dict(min=min(v[a]-v[b] for v in bysample.values()),median=statistics.median(v[a]-v[b] for v in bysample.values()),max=max(v[a]-v[b] for v in bysample.values())) for name,a,b in [('G2_minus_G1','G2','G1'),('G3_minus_G2','G3','G2')]}
    budget=dict(input_tokens=lengths,paired_deltas=deltas,max_input=summary['max_input_tokens'],all_fit=True,context=16384,output_cap=8192,margin=256,output_token_theoretical_cap=96*8192,timing_seconds=timing,timing_proxy_hours=hours,stress_hours=[hours*1.5,hours*2],paid_api_cny=0,electricity_cny=None,timing_source='Historical 12 T3 per P0/P2, only wall_seconds; no correctness used; new richer-example prefill/decoding not measured',actual_model_calls=0)
    dump('budget_and_time.json',budget)
    newids={e['example_id'] for e in jl(OUT/'new_t3_examples.jsonl')};choices=jl(OUT/'retrieval_choices24.jsonl');supports=jl(OUT/'panel_structural_support_before_after.jsonl')
    utilization={g:dict(targets_with_new_example=sum(any(e['example_id'] in newids for e in r['selections'][g]) for r in choices),new_example_slots=sum(e['example_id'] in newids for r in choices for e in r['selections'][g]),total_slots=48,targets_selected_exact_contract=sum(bool(r['expanded']['selected_exact'].get(g)) for r in supports)) for g in ('G1','G2','G3')}
    dump('retrieval_utilization24.json',utilization)
    selection_report='# 24道T3客观分层选题记录\n\n选题方案先于公共96题读取保存为preselection_plan.json。先固定六博弈顺序，按公开规则文字划分基础机制、再分配/同伴依赖、税补次序、整体替代/条件传播四层；后三层按博弈索引奇偶交替，以保证两类各有代表。基础层的多个候选取seed=2026122203和完整公开题面hash最小者。未读取目标答案、参考轨迹、历史正确率或检索结果选题，也未用新库命中情况重选。\n\n每种博弈原8道T3中取4道，共24；保留原题ID、组、模板及完整题面。未覆盖的24道不被视为错误或删掉，原96题文件不改。分层有意覆盖机制，属于开发方便子集，不代表原48道T3的无偏随机总体，也不称最终测试。\n\n|博弈|题目|公开机制层|规则数|含条件/分支条款数|\n|---|---|---|---:|---:|\n'
    for r in selection:
        if r['selected']:selection_report+=f"|{r['game_type']}|{r['sample_id']}|{r['public_family']}|{r['rule_count']}|{r['conditional_rule_count']}|\n"
    selection_report+='\n所有48题的候选层、hash、复杂度与是否入选均保存在panel_selection_audit48.jsonl。复杂度是公开条款计数而非隐藏推理深度；不保证覆盖每个条件真值。\n'
    md('panel_selection_report.md',selection_report)
    md('retrieval_utilization_report.md',f'# 实际选例利用情况\n\n固定24题的候选选择统计：{utilization}。\n\n每组48个示例槽位；新例命中与完整同契约命中分开记录。G1使用旧库，扩充支持审计只用于离线诊断，不反馈改变选题或选择。实际示例ID/顺序/分数见retrieval_choices24.jsonl；上述数字均不是模型准确率。\n')
    near=[r['target_rule_text_jaccard'] for r in isolation['details']]
    md('data_isolation_report.md',f'''# 示例与评估面板隔离审计

36新增示例由独立build_coverage_examples进程生成，audit hook拒绝data/private_gold、structure_retrieval_v1/v11及fewshot_pilot_v21下的目标/评分文件。构建从既有规则族和固定状态方案出发；阈值只依该新示例自己的基础收益确定，以形成预定分支。没有为96题逐题配套示例，没有目标ID/答案/轨迹输入。完整构建输入记录见builder_input_receipt.json。

之后单独prepare进程才读取96题的公开面板并选24题，检索器仅接收example_id/task_type/question，完全不使用目标参考和历史正确率。新增示例自己的答案/验证允许用于示例构造与离线审查，目标答案始终与选题/检索隔离。整体历史保全会读取既有文件字节计算hash，但不把它们解析为构建参考。

ID、状态组和规则文本+状态签名与所列历史公开清单无重合，新增36条均唯一。新库前108条JSON对象及原始源文件保持不变。原96题不改，24题都是原题的逐字子集。审计源路径和hash见data_isolation_audit.json；未证明每个未登记的外部运行都无曝光。

必须披露：{sum(r['target_template_id_reuse'] for r in isolation['details'])}/36新增示例复用96题中已有的源模板ID；与96题规则文本集合的最大Jaccard均为{min(near):.2f}—{max(near):.2f}。即相应模板的规则语义近重复为1.0。新状态来自独立构造，不等于新语义家族。此实验正是在共享规则族上检验开发阶段的示例覆盖收益，不支持未见模板泛化或独立最终测试结论。

三路参考计算、事件账本与限制表达式核对共享既有生成器语义，不能替代独立自然语言证明；新增推理逐行绑定公开规则，另有LLM辅助审查包与待填人工表。历史2419条Gold曝光保留，本轮不打开新的最终测试集。
''')
    md('pilot_experiment_plan.md','''# G0—G3的96次开发预实验冻结方案（执行关闭）

用户已接受V1.1 No-Go，原384次实验继续不执行。本轮只构造覆盖库及准备新的96次任务，不继承历史调用余量或授权。

|组|配置|T3候选池|每题示例|
|---|---|---:|---:|
|G0|原Direct + Thinking|0|0|
|G1|原108库 + 原F2|36|2|
|G2|扩充144库 + 原F2|72|2|
|G3|扩充144库 + F3 V1.1|72|2|

F2算法公式不改；G3固定alpha=0.5，不引入能力权重、覆盖优化或迭代修正。共同同任务过滤、不同示例ID、确定排序/破平局、同一示例JSON渲染外壳和上下文上限。原108条题面/推理/答案不变；新36条采用支持新增结算操作的透明中文渲染，均为带标准推理示例。新旧推理长度/具体风格不同，不能把全部效果单因果归于结构覆盖。F2的IDF按各自完整库拟合，库容量和文本分布变化也属于G2−G1的库增强因素。

共享qwen3:1.7b Q4_K_M原digest、Ollama0.40.22/原GGUF与模板、Thinking ON、temperature0.6/top_p0.95/top_k20/min_p0、seed20261216、num_ctx16384/num_predict8192、CPU num_gpu0/num_thread8。未来启动前核验这些固定hash/digest；本轮不探测或启动服务。完整静态输入上限7936，另保留8192输出及256余量。实际长度不同，逐题公开输入差，不称等Token。seed2026122203只用于新示例/选题/平衡顺序，不改变模型采样种子。

24共同题×4组=96次正常调用。按固定种子打乱题序，每题四组采用四行平衡顺序，全部清单/payload预先冻结。每题先写pending，完整响应保存received；无答案修复、格式修复或自动重放。失败/未决停止并保留，不能假定未执行已完成。未来原始响应应保存payload、Thinking、终答、Token/耗时、截断及配置hash。仅96齐全、零pending且worker退出后，独立离线评分进程读取原24题参考；采集中不读Gold、不调整示例或检索。

主要终点是24道T3的原score_one端到端全主体精确匹配率，不报告T1/T2/Core Macro。主要方法比较G2−G1（库增强）；关键次要比较G3−G2（结构检索额外收益）。G1−G0和G2−G0为辅助比较。报告分游戏、成对修复/退化、四格表、协议率、输入/联合输出Token、Thinking字符及耗时；Thinking独立Token仍NA。返回但无效协议计错，不做内容猜修。

按六博弈分层、每博弈4状态组重采样10000次，seed2026122203，计算配对准确率差95%区间；本子集每题各一模板/状态组，不能把模板与状态Bootstrap当两份独立证据。补充六博弈家族的64种符号翻转双侧检验；两项主要/关键比较作Holm探索性校正。每种博弈仅4题、总24题，功效有限，不将逐题McNemar独立假设替代聚类主报告，不据小样本显著性宣称创新。

预先固定开发决策：G2相对G1净修复至少2/24（8.33pp）、协议率不下降、平均耗时不超过G1两倍，才作为继续较大覆盖验证的探索性信号；净增1题为不确定，<=0则覆盖收益未证明并暂停扩张。G3相对G2也至少净增2/24、协议率不下降、平均耗时不超过G2两倍，才考虑重新开启F3验证；否则保留F3暂缓。所有区间、退化与代价同时公开；过工程门不等于确认性成功。不得观察结果后修改这些门槛或改主要指标。

启动条件为用户审阅本次新增推理示例与明确批准这96次本地预实验，再绑定独立执行适配器及冻结文件；当前没有启动worker，enabled=false。示例审查的LLM辅助结果不是独立人工通过，也不把其他阶段的独立人工控制门移植成已完成。4B、训练、原384次、64记账控制和旧付费队列均维持关闭。
''')
    md('token_budget_and_time_report.md',f'''# 预算与时间情景

原GGUF词表元数据离线分词，不加载权重/张量，不启动服务。108示例与108历史请求216/216计数再次精确校准。96份完整静态输入最大{summary['max_input_tokens']} Token，全部满足16384上下文（输出8192、余量256）。各组min/median/max/total：{lengths}。G2−G1和G3−G2逐题Token差：{deltas}。原始逐题值另存，不把字符数当Token，也不把额外长度忽略。

按旧P0/P2各12道T3的请求墙钟均值，G0用P0、其他三组用P2，96调用任务匹配代理约{hours:.2f}小时；1.5—2倍压力情景{hours*1.5:.2f}—{hours*2:.2f}小时。新示例更长、推理结构改变，均为情景而非可靠预测或完成承诺；未按历史正确率调整任何构造或选题。API预计0元，CPU电费Unknown。联合输出理论帽为786432 Token，Thinking独立Token仍NA。

本轮新增模型调用0，分词服务0，付费API0，余额GET0。真正执行时仍需逐请求记录实际prompt_eval_count、联合输出及耗时；当前只有静态输入测量。
''')
    report=f'''# 规则结构覆盖Few-shot：离线交付与下一步

已接受structure_retrieval_v11的No-Go，原384次保持不执行。本轮交付36条新T3示例，原108条完整保留，扩充库144条；增加9类原T3库缺失的操作，新增入库规则文本集合20组，均来自既有规则族，不主张创新。既有互斥/局部替代与基础记账另列矩阵，不把它们混成新结构。

新例覆盖预定条件成立/不成立、零接收者、整体覆盖、税补次序和跨主体正/零收益。三路参考及逐条规则/数值/来源检查通过；17项离线检查通过。推理审查为LLM辅助、非独立人工。审查包：new_reasoning_review_packet.md，逐行证据：new_example_verification.jsonl。

从原48道T3以固定公开结构分层选24题，每游戏4题。新库构建进程禁止打开目标面板/参考，之后单独进程选题和检索，没有按正确率或预期收益挑题。所列历史公开清单的规则+状态、ID及组重合0；但36/36示例共享面板源模板且规则集合近重复1.0，必须保留开发集/共享规则族解释。

按V1.1同一保守条款标准，所选24题中完整同契约候选由3题增至15题，原21题明确缺操作的标记被消除，仍有9题完整同契约匹配Unknown。跨博弈某操作出现不等于每题都有完备示范，也不说明检索实际选中或模型会改善；完整记录见panel_structural_support_before_after.jsonl。

G0无示例，G1原库F2，G2扩充库F2，G3扩充库F3 V1.1；每题2例（G0为0）、同模型同采样同输出协议。96份payload/选择/平衡顺序已冻结为禁用候选。静态输入最大{summary['max_input_tokens']} Token，全通过预算；API预计0元，耗时代理{hours:.2f}小时，压力{hours*1.5:.2f}—{hours*2:.2f}小时。

下一步只等待用户审阅新增示例与确认96次预实验。覆盖增加是已验证的库属性，模型效果和结构检索额外收益均未知，示例长度、库容量及IDF变化均是解释限制。当前enabled=false，不启动任何推理，不恢复384、4B或64记账控制。
'''
    md('research_decision_and_readiness.md',report)
    md('README.md','入口：[本轮研究决策及就绪报告](research_decision_and_readiness.md)。\n\n[覆盖报告](example_bank_coverage_report.md) · [新增示例审查包](new_reasoning_review_packet.md) · [隔离审计](data_isolation_report.md) · [选题依据](panel_selection_report.md) · [96次冻结方案](pilot_experiment_plan.md) · [预算](token_budget_and_time_report.md)。所有执行关闭。')
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_coverage_fewshot.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    (OUT/'test_results.txt').write_text(result.stdout+result.stderr,encoding='utf8');assert result.returncode==0
    dump('test_receipt.json',dict(tests=17,exit_code=0,model_calls=0,command='python -m unittest discover -s tests -p test_coverage_fewshot.py -v'))
    before=read(OUT/'history_preservation_before.json');assert all(sha(ROOT/p)==h for p,h in before.items())
    dump('history_preservation_after.json',dict(paths=len(before),all_match=True,new_model_calls=0,services_started=0))
    sources=['src/coverage_example_reasoning.py','scripts/build_coverage_examples.py','scripts/prepare_coverage_pilot.py','scripts/audit_coverage_examples.py','scripts/finalize_coverage_pilot.py','tests/test_coverage_fewshot.py','src/structure_retrieval_v11.py','src/fewshot_retrieval.py','src/envelope_prompt.py','src/answer_protocol.py','scripts/tokenize_structure_offline.py','scripts/build_formal_candidate.py','scripts/phase1_v04_templates.py','scripts/audit_fewshot_feasibility.py','scripts/structure_v11_semantic_audit.py','docs/USER_COVERAGE_BANK_OFFLINE_DIRECTIVE_20261222.md','results/fewshot_pilot_v21/final_freeze_manifest.json','results/fewshot_feasibility_v2/locked_ollama_template.txt','results/structure_retrieval_v11/freeze_manifest.json']
    files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='freeze_manifest.json'}
    files.update({p:sha(ROOT/p) for p in sources})
    dump('freeze_manifest.json',dict(version='coverage-fewshot-v1',status='OFFLINE_CANDIDATE_EXECUTION_DISABLED',enabled=False,model_calls=0,files=files,original_bank_sha256=sha(BANK),source_public96_sha256=sha(OLD/'development_public.jsonl'),history_unchanged=len(before)))
    print(report)

if __name__=='__main__':main()
