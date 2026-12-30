"""Freeze cross-model comparison plan and offline readiness; never launch."""
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.prepare_staged_oracle_4b import OUT,PARENT,BASELINE,read,jl,save,lines,stamp,sha


def md(name,text):
    path=OUT/name;assert not path.exists();path.write_text(text+'\n',encoding='utf8')


def main():
    assert not (OUT/'freeze_manifest.json').exists(), 'Already sealed'
    assert read(OUT/'test_receipt.json')['exit_code']==0
    cfg=read(OUT/'experiment_config_disabled.json')
    identity=read(OUT/'model_identity_receipt.json')
    tokenizer=read(OUT/'tokenizer_calibration_historical4b.json')
    timing=read(OUT/'time_and_cpu_feasibility.json')
    hardware=read(OUT/'hardware_snapshot.json')
    tokens=read(OUT/'token_summary.json')
    source_plan=read(PARENT/'evaluation_plan_frozen.json')
    info17=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_1.7b.json')
    info4b=read(ROOT/'results/lightweight_thinking_v1/models/qwen3_4b.json')
    normalize=lambda text:sorted(' '.join(line.split()) for line in text.splitlines() if line.strip())
    defaults_equal=normalize(info17['show']['parameters'])==normalize(info4b['show']['parameters'])
    assert defaults_equal
    comparison=dict(primary_new_experiment='Same12 questions,4B B0/O1,24 new calls only',
        immutable_17b_baseline=dict(run=str(BASELINE.relative_to(ROOT)),new_calls=0,outcomes='Existing finalized exact outcomes, not rescored or replaced',
            paired_baseline_B0_correct=0,paired_baseline_O1_correct=0,repaired=0,regressed=0,
            raw_bindings='baseline17b_binding24.jsonl',prior_analysis_sha256=sha(BASELINE/'analysis/analysis_seal.json')),
        contrasts=['B0_4B - saved_B0_17B: baseline-model comparison',
            'Within each model O1-B0, paired repairs/regressions and net correct',
            '(O1_4B-B0_4B) - (saved_O1_17B-saved_B0_17B): descriptive gain difference, not size causality',
            'O1_4B vs O1_17B alone cannot establish better Oracle uptake'],
        primary_metric=source_plan['primary_metric'],gate=source_plan['positive_signal'],
        ceiling='Report12 - 4B_B0_correct as maximum possible positive net gain. If below3, original gate is mechanically unattainable; do not relax it or claim this disproves Oracle utility.',
        all48_response_review='24 new4B full Thinking/final plus24 existing1.7B exact source-linked reviews. Align rubric with read-only sidecars; any extra prior-response review remains separate, never edits original scores/notes.',
        correct_controls='Include all correct and incorrect responses symmetrically.1.7B has0 whole-question correct controls; partial components/math candidates do not become primary successes.',
        errors=['rule_scope_or_interpretation','condition_judgment','variable_and_subject_binding',
            'base_execution_and_intermediate_state_maintenance','multi_rule_combination_and_ledger',
            'numeric_execution','final_answer_numeric_fidelity'],
        error_evidence='Exact spans/locations, applicable public rule/state and supplied cut; fatal/contributing vs nonfatal; overlapping tags; causal Unknown. Wrong parameter binding is not automatically a comparison-operator error.',
        oracle_use='Literal snapshot read vs scope respected vs included item re-counted vs wrong recomputation vs remaining-stage omission. Supplied stage is NA for self-generated-base competence; unchanged final component not entire-task success.',
        usage=source_plan['usage'],no_interim_gold=True,no_retries=True,no_replays=True,no_generation_warmup=True,
        recommendation='After approved run only: judge4B Direct gain, reliability, actionable remaining errors, Oracle-specific gain and CPU latency/memory/cost together. Do not equate better baseline with enhancement uptake or invent an unrequested promotion accuracy threshold.',
        recommendation_outcomes=['Recommend as a provisional primary small-development model, subject to independent validation',
            'Retain as an auxiliary diagnostic model because benefit/cost is unclear',
            'Do not recommend as primary under observed capability/reliability/cost'],
        no_recommendation_now=True,automatic_expansion=False,other_methods_developed=False,
        limits=['12 exposed development questions','single common seed and one repetition','no same-seed repeat variance estimate',
            'different model training/revision (4B Thinking2507 vs earlier1.7B)','native chat templates differ',
            'both nominal Q4_K_M, but different weights/mixed-tensor quantization errors are not controlled',
            'same requested context/output/CPU options, different architecture/native context/memory/compute',
            'historical1.7B and future4B runs are not concurrent; background load/cache/order influence timing',
            'Oracle is a capability intervention, not a deployable two-stage algorithm'],
        waiting_user_confirmation=True)
    save('cross_model_analysis_plan_frozen.json',comparison)
    save('runtime_preflight_plan.json',dict(enabled=False,execution_authorized=False,model=cfg['model'],
        model_store=identity['model_store'],logical_digest=identity['logical_model_digest'],
        tag_wrapper_sha256=identity['actual_tag_manifest_sha256'],logical_manifest_blob_sha256=identity['logical_model_digest'],
        quantization='Q4_K_M',native_revision='Thinking-2507',runtime_executable=identity['runtime_executable'],
        runtime_executable_sha256=identity['runtime_executable_sha256'],required_api_version='0.40.22',
        before_any_authorized_chat='Fresh live /api/version,/api/tags,/api/show must match pinned executable,logical digest,template,parameters and quantization; no generation warmup',
        options=cfg['options'],thinking=True,keep_alive='Frozen payloads omit it; inherit same server default, no per-method flush',
        future_input_guard='Before reading run inputs: allow only separate execution24 frozen jobs/public/tokens/config/seal/auth and own raw/progress writes. Deny final references, Oracle proofs, historical outcomes and all old queues. Only owned pinned localhost transport.',
        target_gold='Remain in original offline_reference, never copied to worker input; separate analysis only after24 received,worker exit,service shutdown and authorization closure',
        stop='Exactly24 attempts. Pending before send, received only complete. Infrastructure failure stops without retry/replay. Do not run1.7B.',
        future_separate_authorization_receipt_required=True,service_started_this_round=False))
    save('model_related_differences.json',dict(
        payload_changed_fields=['model'],all_non_model_payload_fields_identical=True,
        model17b=dict(tag='qwen3:1.7b',digest='8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7',
            archived_parameter_count=2031739904,nominal_quantization='Q4_K_M',native_context=40960,layers=28,embedding_length=2048,
            template='Original native template with last-user /think specialization; saved results reused'),
        model4b=dict(tag='qwen3:4b',digest=identity['logical_model_digest'],
            actual_parameter_count=identity['gguf_general']['general.parameter_count'],nominal_quantization='Q4_K_M',
            native_revision='Thinking-2507',native_context=identity['gguf_native_context'],layers=identity['gguf_layer_count'],
            embedding_length=identity['gguf_embedding_length'],template='Native2507 assistant <think> prefix; payload.messages unchanged'),
        same_config=cfg['options'],same_protocol_and_gate=True,
        native_default_parameters_semantically_equal=defaults_equal,
        native_default_parameter_text_17b=info17['show']['parameters'],native_default_parameter_text_4b=info4b['show']['parameters'],
        supported_thinking_modes_17b=info17['show']['thinking'],supported_thinking_modes_4b=info4b['show']['thinking'],
        actual_vocab_merges_ids_equal=True,serialization_templates_equal=False,
        cannot_attribute_all_differences_to_parameter_count=True,
        quantization_limit='Same named Q4_K_M does not match per-tensor error distributions across different weights/architectures; tensor bodies not deserialized.'))
    memory_gib=hardware.get('available_physical_bytes',0)/2**30
    total_gib=hardware.get('total_physical_bytes',0)/2**30
    model_bytes=next(a['bytes'] for a in identity['assets'] if a['media_type']=='application/vnd.ollama.image.model')
    # Conditional memory scenario, explicitly not a measured runtime peak.
    kv_bytes=16384*36*8*(128+128)*2
    save('conditional_memory_scenario.json',dict(current_total_physical_bytes=hardware.get('total_physical_bytes'),
        current_available_physical_bytes=hardware.get('available_physical_bytes'),weight_file_bytes=model_bytes,
        assumed_context=16384,assumed_slots=1,assumed_kv_dtype='FP16 for bothK andV; scenario only, not a newly set option',
        architecture=dict(layers=36,kv_heads=8,key_dim=128,value_dim=128),conditional_kv_bytes=kv_bytes,
        weight_plus_conditional_kv_bytes=model_bytes+kv_bytes,actual4b_peak_ram_this_panel=None,
        historical_direct_peak_ram=timing['direct_combined_only']['sampled_process_peak_bytes_max'],
        excludes='Compute/workspace buffers, mapped/resident-page effects, allocator overhead, other processes and OS. Not an upper bound or RAM guarantee.'))
    md('prompt_consistency_review.md','# 提示与数据逐字一致性\n\n24份payload只改变model：qwen3:1.7b→qwen3:4b。messages字符串、format、Thinking、stream和全部options完全一致；未补入keep_alive或任何额外知识/提示。source_job_id逐条绑定原24任务，sequence和题内顺序不变，B0先6/O1先6。\n\n'
        '原12题、快照、选题/Oracle冻结记录、顺序及主要评价门以原始字节复制；没有重选、改数据或重新计算Oracle。对照见payload_model_only_diff24.jsonl和frozen_data_identity.json。\n\n'
        '聊天模板属于模型自身序列化差异：4B是Thinking2507模板、assistant前缀含原生<think>控制Token；1.7B为原模板。用户/系统消息原文仍相同。不能把同样的消息字符串或同样Token总数称为两个模型序列化后的全部输入相同。\n\n'
        '1.7B只绑定已有raw/评分/审查的hash，不重跑、不覆写、不用新参考重算旧分数。原提示审查全文入口仍是../staged_reasoning_oracle_v1/prompt_review_packet.md；新完整请求为jobs_frozen_disabled24.jsonl。')
    t=timing
    md('runtime_and_cpu_budget.md',f'''# 时间和CPU可行性：历史代理，非本批实测

当前CPU：{hardware.get('processor_name','NA')}，逻辑处理器{hardware.get('logical_processors','NA')}；固定num_thread=8、num_gpu=0。当前物理内存约{total_gib:.2f}GiB、可用约{memory_gib:.2f}GiB，只是准备时快照。

成本来源为同digest4B历史完整响应的usage/耗时元数据，不读取正确率挑样。292条计数校准记录、278个去重存储响应身份；成本先筛Direct再在该来源内去重，保留72条Direct，其中12条combined。不能让decoupling/E1的同响应别名挤掉Direct记录。主时间代理使用12条综合收益计算，历史均时{t['direct_combined_only']['wall_mean']:.2f}秒、中位{t['direct_combined_only']['wall_median']:.2f}秒，中位解码{t['direct_combined_only']['decode_tokens_per_second_median']:.2f}Token/秒。其他任务的72条Direct均时{t['direct_all_tasks']['wall_mean']:.2f}秒仅作较弱参照，不能代替本轮复杂T3。

| 情景 | 24次预计小时 | 含义 |
|---|---:|---|
| 历史Direct-combined均时×24 | {t['primary_proxy_hours']:.2f} | 主代理，历史题型/输出轨迹不同 |
| 主代理×1.5 | {t['primary_stress_hours']['x1.5']:.2f} | 压力情景 |
| 主代理×2 | {t['primary_stress_hours']['x2']:.2f} | 压力情景 |
| 输出与旧1.7B同为41568 Token | {t['same_joint_output_as_saved17b']['hours']:.2f} | 假定相同输出长度，不能作为4B预测 |
| 全24份均走满8192输出 | {t['all24_reach8192_scenario']['hours']:.2f} | 以历史中位吞吐外推，非保证上界 |

推荐为本次确认预留约{t['primary_stress_hours']['x1.5']:.1f}—{t['primary_stress_hours']['x2']:.1f}小时的CPU时间情景，实际可能更长。4B模型修订、复杂规则和Thinking轨迹可能改变输出长度；后台负载、热降频、KV缓存、首次加载与默认keep_alive均影响实际时长，没有本轮4B测速或生成warmup。历史4B Direct协议/题型不同，不能把它的正确率当本轮效果。

4B权重文件约{model_bytes/2**30:.2f}GiB。若单槽16k、K/V均FP16，按36层、8个KV头及K/V头维各128的条件估算KV约{kv_bytes/2**30:.2f}GiB，两者合计约{(model_bytes+kv_bytes)/2**30:.2f}GiB，尚不含compute缓冲等，非实测峰值或上界，也没有据此修改KV选项。历史成本源的进程峰值字段缺失，记NA而非0。本轮实际峰值须确认后执行时采集。

现有本地文件和历史8线程CPU运行证明具备启动这24次的工程基础；成本预计为小时级。是否适合高频主开发，须看本批4B Direct准确率、剩余错误、输出长度/截断和实际吞吐，当前不预先推荐为主要模型。API费用预计0，本地电费Unknown。
''')
    md('readiness_report.md',f'''# Qwen3-4B Oracle诊断：离线就绪，24次推理待确认

已冻结24份4B禁用请求；原12道T3、B0/O1消息、正确快照、运行顺序、输出协议、评分和Oracle工程门全部复用。新模型调用0、1.7B重跑0、服务启动0、网络0。offline_ready=true；enabled/readiness/execution_authorized=false。没有恢复任何历史队列，也没有开发其他增强方法。

## 模型与配置

实际本地模型为Qwen3-4B-Thinking-2507，Q4_K_M；逻辑模型digest为`{identity['logical_model_digest']}`。6个本地配置/权重/模板/参数/许可/逻辑manifest文件均重新校验大小和SHA256通过，权重文件2497280480字节；GGUF实际参数4022468096、36层、原生上下文262144。GGUF只解析词表等元数据，tensor值未反序列化；整权重blob仅做流式哈希，没有加载模型。

服务二进制固定为原0.40.22便携版本，当前SHA256与已完成1.7B运行的0.40.22实际启动凭据相符，4B历史版本记录也为0.40.22。本轮服务未启动，不能声称做过新的实时/api/version探测；确认执行后，任何生成前须再验证/version、/tags和/show的实际版本、digest、量化、模板和参数。

4B本地tag包装manifest哈希与逻辑API digest不同：包装文件SHA为`{identity['actual_tag_manifest_sha256']}`，逻辑manifest blob SHA为上列模型digest，两者均与历史身份一致。后续不能错误使用“tag文件SHA必须等于模型digest”的1.7B断言。

保持Thinking=true、seed20261216、temperature0.6、top_p0.95、top_k20、min_p0、num_ctx16384、num_predict8192、num_gpu0、num_thread8。24份payload仅替换model字段，messages/format/options/stream等逐项一致，未加入keep_alive或其他增强。两套原生默认参数内容也相同（含repeat_penalty=1及停止标记）；1.7B支持Thinking开/关，4B仅支持Thinking，但本轮两者均为true。

## 跨模型差异

| 项目 | 已完成1.7B | 本轮4B候选 |
|---|---|---|
| 模型标签 | qwen3:1.7b | qwen3:4b |
| GGUF参数数 | 2031739904 | 4022468096 |
| 名义量化 | Q4_K_M | Q4_K_M |
| 修订 | 原模型 | Thinking-2507 |
| 原生上下文 | 40960 | 262144 |
| 本轮请求上下文/输出帽 | 16384/8192 | 16384/8192 |
| 原生聊天序列化 | 原模板含最后user的/think处理 | 2507模板含assistant的<think>前缀 |

实际GGUF的词表、merges、token_type及BOS/EOS等对应字段相等，原生模板不同。相同Q4_K_M名称不控制两套权重的逐tensor量化误差。修订/训练、模板、架构、权重和跨时运行缓存/负载均不同，不能把比较结果全部归因参数规模。

## 数据、提示、Tokenizer与预算

12题和快照按原文件字节复用，不重选、不改状态、不重新生成Oracle。24对任务恢复model后payload与原1.7B请求完全相同，顺序逐条一致；B0先6题/O1先6题。详见prompt_consistency_review.md、frozen_data_identity.json和payload_model_only_diff24.jsonl。

使用4B实际GGUF词表、merges及控制/用户定义Token，正确将<think>识别为151667、</think>为151668；不能沿用只识别<|...|>的旧前缀实现。按已校验4B模板原生序列化，292/292份历史实际prompt_eval_count校准精确一致，未启动Tokenizer服务或生成。本批B0总静态输入{tokens['B0']['total']}、O1 {tokens['O1']['total']}，最大1664；最大输入+8192输出+256余量=10112，24/24通过16384预算。Token总数恰与旧1.7B相同是重测结果，不是直接套用旧计数，也不代表序列化字符串相同。

## 对照、隔离和分析

1.7B仅绑定已有24份raw及最终评分/审查hash，现有B0/O1均0/12、修复/退化0；不重跑、不覆写、不重算旧成绩。新4B结果未知。未来比较4B/1.7B的B0基线差、各自O1−B0及两者增益差；O1的绝对成绩更高不能单独证明更善于接受Oracle信息。

原暂定门不变：O1相对B0净增至少3题且无明显新增协议问题。若4B B0已达10题以上，剩余可修复题不足3，原门将机械不可达，须报告天花板而不放宽门或据此否定Oracle价值。部分主体正确或Thinking正确候选不能替代精确整题终答。

逐题统一复核规则范围/理解、条件判断、变量/主体绑定、基础执行与状态维护、组合记账、数值执行和终答保真；快照“读到正确值”与“正确维护作用域/不重复计账/完成后续规则”分开。已有1.7B审查按原文和hash复用，4B新增24份全部阅读全文，含所有正确/错误对照；旧1.7B整题正确对照为0，不能虚称存在。LLM辅助审查非独立人工，证据不足保留Unknown，不将O1提供阶段误记为模型自己已经会算。

准备过程禁止网络、进程启动和Gold解析；历史4B仅用于公开payload分词及用量/耗时元数据，1.7B仅复用既有结果。参考留在原offline_reference，未加入24份payload；未来运行进程只读独立execution24必要输入，禁读参考/核验轨迹/历史结果，采集齐全、worker退出、服务停止、授权关闭后再单独分析。当前没有推理worker或服务。

## 时间与CPU可行性

本机CPU为{hardware.get('processor_name','NA')}，固定8线程、CPU推理。以12条同配置历史4B Direct-combined均时{timing['direct_combined_only']['wall_mean']:.2f}秒推算，24次主代理约{timing['primary_proxy_hours']:.2f}小时；×1.5/×2压力情景约{timing['primary_stress_hours']['x1.5']:.2f}/{timing['primary_stress_hours']['x2']:.2f}小时。按全24份输出走满8192的中位吞吐情景约{timing['all24_reach8192_scenario']['hours']:.2f}小时，仍不是保证上界。

当前可用RAM约{memory_gib:.2f}GiB；实际4B峰值和本批耗时仍NA，不能把权重大小当峰值内存。详细历史来源、去重、条件内存估算和不确定性见runtime_and_cpu_budget.md。当前仅判断具备小批24次运行基础，是否作为后续主要开发模型须结合本批能力/可靠性/错误可增强空间与实际小时成本，再给探索性建议。

## 验证与下一步

8项离线测试通过，涵盖model唯一差异、字节复用、特殊Token、实际历史分词、无额外消息/Thinking变化、预算/禁用授权、成本来源去重和禁止网络/Gold/进程启动。模型与候选文件核验记录均封存；历史文件保全见preservation_after.json，AGENTS原文另存，仅增加本轮状态入口。

当前停止，等待用户确认这24次4B新调用。确认前不启动模型或服务，不增加其他模型/方法/样本，不恢复历史暂停队列。最终仍是12道已曝光开发题、单seed、单重复的探索性模型选择与Oracle诊断，无独立最终验证或普遍因果结论。即使完成后4B基线更高，也不自动扩大实验或开发真实两阶段方法。
''')
    agents=ROOT/'AGENTS.md';before=(OUT/'state_history_before/AGENTS.md').read_bytes()
    assert agents.read_bytes()==before
    entry=('# staged_reasoning_oracle_4b_v1 OFFLINE READY /24 INFERENCE DISABLED\n\n'
        '最新指令docs/USER_STAGED_ORACLE_4B_OFFLINE_DIRECTIVE_20261224.md；入口results/staged_reasoning_oracle_4b_v1/readiness_report.md。'
        '原Oracle12题/快照/B0O1消息/顺序/协议/评分/净增>=3门逐字复用，24请求只换model。1.7B已有0/12与0/12仅读对照，不重跑。'
        '实际4B为Thinking2507、Q4_K_M、digest359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7；6资产hash与固定0.40.22二进制核验。'
        '原seed/采样/16384/8192/CPU8不变，修订与原生模板差异不得全归参数规模。292历史输入校准、8离线测试通过，输入14148/15675最大1664。'
        +f'24次历史时间主代理{timing["primary_proxy_hours"]:.2f}小时，压力{timing["primary_stress_hours"]["x1.5"]:.2f}—{timing["primary_stress_hours"]["x2"]:.2f}小时，非实测保证。'
        '基线与Oracle额外增益分开，保留天花板/量化/单seed/曝光限制。新增模型/网络/服务0，offline_ready=true，enabled/readiness/execution_authorized=false。'
        '等待用户确认；不扩展方法/样本、不恢复历史暂停队列。\n\n---\n\n')
    agents.write_bytes(entry.encode('utf8')+before)
    protected=read(OUT/'preservation_before.json')
    changed=[p for p,h in protected.items() if sha(ROOT/p)!=h]
    assert changed==['AGENTS.md'],changed
    save('preservation_after.json',dict(historical_paths=len(protected),unchanged_paths=len(protected)-1,
        changed=changed,old_agents_exactly_preserved=sha(OUT/'state_history_before/AGENTS.md')==protected['AGENTS.md'],
        original_oracle_candidate_and_execution_and_analysis_unchanged=True,all_historical_results_and_code_unchanged=True))
    code=['src/staged_4b_offline.py','scripts/prepare_staged_oracle_4b.py','scripts/finalize_staged_oracle_4b.py',
        'tests/test_staged_oracle_4b.py','docs/USER_STAGED_ORACLE_4B_OFFLINE_DIRECTIVE_20261224.md',
        'src/answer_protocol.py','src/envelope_prompt.py','scripts/tokenize_structure_offline.py']
    save('freeze_manifest.json',dict(version='staged-reasoning-oracle4b-v1',created_at=stamp(),
        status='OFFLINE_READY_WAIT_USER_CONFIRMATION',offline_ready=True,enabled=False,readiness=False,execution_authorized=False,
        planned_new4b_calls=24,planned_new17b_calls=0,model_generations=0,service_starts=0,network=0,
        parent_candidate_sha256=sha(PARENT/'freeze_manifest.json'),parent_analysis_sha256=sha(BASELINE/'analysis/analysis_seal.json'),
        files={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file()},
        code={p:sha(ROOT/p) for p in code},model_assets=identity['assets'],runtime_executable_sha256=identity['runtime_executable_sha256'],
        future_generation_gate='Explicit user confirmation then separate execution authorization; live version/digest/template/quantization must re-match; do not mutate frozen candidate',
        automatic_expansion=False,other_queues_enabled=False))
    print(json.dumps(dict(sealed=True,planned_new4b_calls=24,new17b_calls=0,history_unchanged=len(protected)-1,
        time_proxy_hours=timing['primary_proxy_hours'],execution_authorized=False),ensure_ascii=False))


if __name__=='__main__':main()
