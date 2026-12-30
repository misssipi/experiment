"""Report, verify history, and seal the revised candidate without authorization."""
import collections,json,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import BANK,read,jl,sha
from scripts.review_abstract_branches_v11 import OUT,OLD,save,md
from scripts.prepare_abstract_top1_v11 import METHODS

def main():
    assert not (OUT/'candidate_manifest.json').exists(),'Already sealed; preserve bytes'
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_abstract_fewshot_v11.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    (OUT/'offline_fixture_results.txt').write_text(result.stdout+result.stderr,encoding='utf-8');assert result.returncode==0,result.stderr
    r=read(OUT/'source_branch_review_receipt.json');tok=read(OUT/'offline_token_budget_receipt.json')
    assert r['source_path_different_pairs']==13 and r['identical_pairs']==11 and r['probe_count']==436
    assert tok['all_fit'] and tok['all216_calibration_match']
    audits=jl(OUT/'pair_branch_audit24.jsonl');catalog=jl(OUT/'selected_source_renderings24.jsonl')
    count=[]
    for g in sorted({a['game_type'] for a in audits}):
        aa=[a for a in audits if a['game_type']==g]
        count.append('| '+g+' | 4 | '+str(sum(not a['abstract_identical'] for a in aa))+' | '+str(sum(a['abstract_identical'] for a in aa))+' |')
    unique=len({c['rendered_sha256'] for c in catalog})
    md('branch_revision_report.md',f'''# 抽象示例V1.1有限核查结论

建议将下一次候选改为原始Top-1与对应抽象Top-1的48次配对验证，两组均只用1例。本轮未执行；旧两例48次方案完整保留并继续禁用。

原24题的Top-2中，13题确有源实例执行路径差异，修订后全部保留；11题（45.83%）仍完全同文。不能把后者强行改写成不同分支。这24对复用12组不同源例对：7组有路径差异、5组相同，不是24组独立结构。

| 目标博弈 | 题数 | 源路径不同 | 修订后两例同文 |
|---|---:|---:|---:|
{chr(10).join(count)}

## 查明的差异

8题外层规则激活集合不同：四道囚徒困境、四道最后通牒。其中最后通牒2题涉及B接受保底替代是否生效，是8题的子集。1题公共物品存在内部条件表达式变化：贡献和不为正时不作比例除法，贡献和为正时按贡献比例分配。4题拍卖存在最高报价并列范围差异；两例获胜者均为A，不能称为更换获胜者。二价模板同时保留价格极值的选择路径。

这些判断来自原示例公开规则、源状态和确定性重算，不依赖目标答案或历史正确率。完整24题表见[pair_branch_review24.md](pair_branch_review24.md)，每题两例原题面/原推理及修订抽象全文见[pair_comparison_packet.md](pair_comparison_packet.md)。

## 有限修订

V1保留了通用全分支规则，却删除了源实例落在哪一分支的信息。本次保留原完整语义规则，新增源实例的符号条件模式，并将推演改为该模式下的激活、排除、内部条件和极值选择过程。没有将某一源分支概括为普遍规则。条件不成立的条款明确排除，收益归属和依赖顺序保留，结算前快照不反馈。

例：囚徒困境保留`aA=C,aB=C`与`aA=C,aB=D`的差异；最后通牒保留`not accept`与`accept 且 offer<minimum`，后者B采用minimum替代offer，A仍为pot-offer。公共物品保留`not(cA+cB>0)`与`cA+cB>0`，仅正分支使用比例公式。拍卖保留`bidA=bidB=bidC`与`bidA=bidB>bidC`及同价优先次序。上述是符号关系，不含原状态数值。

信任v3和公共物品v3的两例都满足`base_A>=settle_threshold`、`base_A>0`且`transfer_cap<max(base_A,0)`；只改变参数值与无条件金额，抽象相同是正确结果。独裁者gift由零变正、信任sent/returned由零变正，本身不改变无条件记账规则，不凭金额是否为零编造新分支。全支付拍卖中，不影响获胜者的败者报价次序也不单独编码。

删除源R编号、game_state赋值、数值代入、中间计算结果和具体最终收益。保留的数字仅为语义常量0/1/2：如零边界、单位增量和两人均分；分支公式中来自规则的0并非代入计算出的终答。最终结果关系只以语义项组合表示，即使零收益分支也不输出数值终答映射。C/D、主体和布尔条件是必要类别信息，保留。原编号与源状态仅在审查sidecar出现，不进入抽象payload。

本次仅编译实际选中的24条T3源示例，得到{unique}种修订抽象文本。其余84条未扩展到新渲染；原108条库和V1的108条渲染全部原样保留。没有修改F2、增加示例库、增添账本/反思/锚定或全局检查指令。

## 验证与限制

24条源例的条件和各规则数值与原claims重算一致；源收益与独立闭式实现一致。436个源规则状态检查通过，218个满足对应符号区域并保持渲染不变，另外218个不在区域内，禁止套用该实例路径。测试覆盖内部零分母分支、覆盖替代、拍卖并列、无条件零金额不造分支、跨分支拒绝和缓存答案/轨迹污染不影响渲染。10项离线单元测试通过。

这不等于穷举证明，测试使用已有规则族和有限状态；自然语言审阅为LLM辅助，非独立人工验证。未运行模型，不能认为条件/收益推理已改善，也不能宣称解决示例串用或获得创新。原库结构覆盖不足和开发题共享规则族的限制继续保留。
''')
    md('top1_pilot_readiness.md',f'''# Top-1对照候选：48次，禁用，等待确认

11/24题的原Top-2在忠实保留分支后仍同文。因此建议按用户给定的控制方式，采用原F2 Top-1与其对应的抽象Top-1，两个方法均只使用1例。已准备唯一一套新的48份禁用payload：[jobs_top1_frozen_disabled48.jsonl](jobs_top1_frozen_disabled48.jsonl)。未额外准备新的两例实验。

| 方法 | 每题示例 | 内容 | 调用数 |
|---|---:|---|---:|
| J0_ORIGINAL_TOP1 | 1 | 原F2第一条，原题面、数值推理和答案 | 24 |
| J1_ABSTRACT_BRANCH_TOP1 | 1 | 同一条源例，V1.1符号条件及分支推演 | 24 |

仍为原24道T3、每博弈4题。F2排序不重算、不调权重、不补取示例；仅截取原冻结排名第一条，两组源ID逐题一致。Top-2完整选择保留于审查文件，Top-1选择在[top1_selection24.jsonl](top1_selection24.jsonl)。原108库、目标题面、系统提示、输出协议和score_one均不变。

模型Qwen3:1.7b Q4_K_M，Thinking ON，原digest和Ollama配置不变；CPU num_gpu=0、num_thread=8，temperature=.6、top_p=.95、top_k=20、min_p=0，num_ctx=16384、num_predict=8192。共同seed=20261216，仅1次重复，不挑seed。沿用order_seed=2026122304和原配对块顺序；两方法相邻，先后总体12/12，每博弈2/2。两侧示例消息同用“一条示例”表头；其余payload字段逐项核对相同。

这是一条新的一例基线，不能称为历史两例G1的完全复现。未来需要48次新鲜响应；不复用历史G1作为当前对照，也不与锚定阶段响应混并。Top-1可能丢掉原Top-2提供的另一分支，这个损失两组共同承担；本轮不比较示例数量收益。修订包已覆盖所有24题，不能只挑13题或预期受益题作为主要终点。

主口径沿用全部24题端到端准确率、按题修复/退化/双对/双错及准确率差；报告六博弈与分层题目bootstrap（10000次、seed2026122302），明确开发探索性质。协议有效率、截断、逐题输入/输出Token和耗时同时报告。两种表示的调度、keep_alive与缓存策略一致，实际缓存计数仅在服务暴露时记录，否则NA；不将prompt_eval_count冒充缓存量。所有原始请求、响应、Thinking、终答、执行顺序、哈希和pending/received均须保存。

对48条完整Thinking及终答作对称审查，包含正确对照，保留Unknown。共同机制指标为目标不适用操作、变量/主体绑定、条件触发、覆盖和结算顺序、新增独立推理错误，并特别检查“把源例符号条件当前提，跳过目标条件判断”。合法迁移目标同样支持的公式不算干扰。具体答案/状态/编号在抽象侧未暴露，相应复制检测记NA_NOT_EXPOSED_NOT_ZERO；终答相等本身不是复制证据。不能据删除答案后检测不到完全相等就声称干扰减少。

沿用预实验探索门槛：至少净修复2/24、协议有效数不下降、对称审查中的可比目标不适用操作错误不增加，才支持进一步研究；净增1题不确定，非正差异不支持。Unknown不当作无干扰，任何结果均不自动开下一轮。一个seed、一次重复不能控制或估计全部运行波动，更不能证明稳定因果收益。

216条既有计数在本轮词表分词中再次精确校准。新48份输入最大{tok['max_input']} Token，加8192输出帽和256余量均通过16384。J0总输入47167，J1总输入47268，相差+101（约+0.21%）；逐题差−131至+310，中位−56。抽象不保证更短，不据此预言耗时或效果。仅读取5,932,818字节GGUF词表元数据，tensor/权重读取0，服务启动0。

本轮新增模型调用0。旧V1两例48次继续禁用；锚定剩余144、原384、4B及64控制继续暂停。候选enabled=false、readiness=false、execution_authorized=false，完成本轮后等待用户确认，不启动推理。
''')
    md('data_isolation_and_preservation.md','''# 数据隔离与历史保全

源编译/分支复核进程只读原108库、旧F2示例ID清单及源解释器。运行时文件审计禁止打开目标面板、目标参考、历史评分与生成模板模块，禁止socket连接。源阶段未出现被拦截访问；零违规尝试不等于OS级安全隔离证明。源目录的题目ID只是把源例对映射回24个固定目标，不用于选择条件路径。

分支由源公开game_state和原claims中的符号条件/公式重新计算；渲染不使用缓存active/value/bindings、源答案或目标答案。源答案只由原始对照present函数呈现，并在离线验证中用于已有源参考，不用于抽象生成。源状态与数值细节在审查包可见，以便检查；抽象payload不含这些细节。

源编译完成后，独立准备进程读取已冻结目标payload，替换示例消息并检查其余字段。没有打开目标Gold、历史正确率或原始Thinking；分词校准只读旧payload和已封存的216计数，不再读取历史响应。目标Gold仅承接旧manifest的哈希绑定，不解析答案。原结构覆盖缺失未补齐，没有新增源模板、目标题目或参考生成。

preservation_before.json在修改前记录7226条历史结果及已有Python代码路径。closeout逐项核验并保存preservation_after.json。整体保全哈希包含对既有参考文件字节的读取，不解析答案，也不把哈希过程作为抽象生成输入；不声称本轮从未读取参考文件字节。旧V1 manifest内49个路径另行重验，V1候选和代码不覆盖。全局研究状态更新前另存原文件字节，更新日志不删除历史。原108库、旧V1冻结清单、旧响应和当前144暂停任务完整保留。

这是工程可复核和LLM辅助语义审查，不是独立人工验证。所有执行开关为false，不沿用过期授权，不恢复其他队列。
''')
    md('README.md','''# abstract_fewshot_v11

本轮仅有限核查与修订，模型调用0，全部候选禁用。

- [核查结论与必要修订](branch_revision_report.md)
- [24题分支核查表](pair_branch_review24.md)
- [每题原始与抽象全文审查包](pair_comparison_packet.md)
- [唯一的新Top-1配对48次候选方案](top1_pilot_readiness.md)
- [数据隔离与历史保全](data_isolation_and_preservation.md)

复现离线构建次序：review_abstract_branches_v11.py → prepare_abstract_top1_v11.py → tokenize_abstract_top1_v11.py → closeout_abstract_branch_v11.py。代码封存后请在新目录复核，不覆盖本目录；已有构建脚本拒绝覆盖封存版本。没有启动推理的脚本或授权。
''')
    oldmanifest=read(OLD/'candidate_manifest.json')
    mismatches=[p for p,h in oldmanifest['files'].items() if sha(ROOT/p)!=h];assert not mismatches,mismatches
    before=read(OUT/'preservation_before.json');after={p:sha(ROOT/p) for p in before};assert before==after,'Historical bytes changed'
    save('preservation_after.json',dict(paths=len(before),all_identical=True,hashes=after,old_V1_manifest_paths_verified=len(oldmanifest['files'])))
    anchor=ROOT/'results/target_anchor_pilot_v1/execution192'
    assert not read(anchor/'execution_authorization.json')['enabled']
    assert len(jl(anchor/'remaining_jobs_frozen.jsonl'))==144
    save('offline_validation.json',dict(unit_tests=10,unit_test_exit_code=0,source_examples=24,source_pairs=12,target_pairs=24,
         source_region_checks=436,in_region=218,out_region=218,all_checks_pass=True,token_calibration=216,all48_within_context=True,
         original_F2_ranking_unchanged=True,both_arms_one_example=True,only_example_rendering_between_arms=True,
         source_branch_differences_preserved=13,same_path_identical=11,original_bank_unchanged=True,
         historical_paths_unchanged=len(before),old_V1_sealed_paths_unchanged=len(oldmanifest['files']),
         remaining_anchor144_disabled=True,model_calls=0,network_calls=0,services_started=0))
    save('research_decision.json',dict(decision='RECOMMEND_TOP1_VS_BRANCH_ABSTRACT_TOP1_REVIEW_CANDIDATE',
         enabled=False,execution_authorized=False,readiness=False,planned_calls=48,examples_per_arm=1,
         old_two_example48_enabled=False,remaining_anchor144_enabled=False,other384_4B_64_enabled=False,
         source_branch_difference_pairs=13,remaining_identical_pairs=11,model_effectiveness='UNKNOWN_NOT_TESTED',
         independent_human_validation=False,innovation='NOT_ESTABLISHED',new_model_calls=0))
    # Preserve state documents before recording the new limited decision.
    paths=[ROOT/'AGENTS.md']+[ROOT/'docs'/p for p in ('PROJECT_STATE.md','EXPERIMENT_LOG.md','DECISIONS.md','NOVELTY_STATUS.md')]
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    header='# abstract_fewshot_v11 BRANCH REVIEW / TOP1-48 DISABLED'
    block=header+'''\n\n最新有限核查指令docs/USER_ABSTRACT_BRANCH_REVIEW_DIRECTIVE_20261223.md。旧V1两例48次不启动，锚定剩余144仍暂停。入口results/abstract_fewshot_v11/branch_revision_report.md；24题表pair_branch_review24.md、逐例原文与修订渲染pair_comparison_packet.md。\n\n原F2 Top-2中13/24有源路径差异：8外层条件（含2覆盖替代）、1内部贡献零分支、4拍卖并列/极值；全部保留。拍卖获胜者均A，不称赢家改变。其余11/24同分支、数值变体，允许抽象同文；24对实际复用12组源例对（7不同/5相同）。V1通用规则仍保留，V1.1加入源实例适用的符号条件和分支推演；去状态数值、编号、代入与最终数值，保留语义常量0/1/2、公式、归属、依赖和结算顺序。只修订实际24条T3源例，不改原108库或其余84条渲染。\n\n建议新Top-1原始/对应分支抽象两组各1例，共48禁用payload；沿用原F2第一名不重排、原24题、seed20261216与原平衡顺序12/12（每博弈2/2）、原模型/采样/输出/评分。新鲜一例基线不等同历史两例G1，不复用旧响应；不另加新的两例实验。\n\n436源状态检查（218适用/218不适用）、10单元测试与216分词校准通过；新48最大输入2728，预算全过，J0/J1总输入47167/47268，不主张更短。7226旧路径与V1封存49路径hash一致。LLM辅助源语义审查非独立人工，模型效果与创新未知，覆盖不增加。对称全文审查保留Unknown，未暴露的复制检测记NA非0，并检查源符号条件被误当目标事实。新增模型调用/网络/服务0。\n\ncandidate enabled=false/readiness=false/execution_authorized=false，等待用户确认；旧48、锚定144、384、4B、64及付费队列均不启动。\n'''
    for p in paths:
        original=p.read_bytes();dest=archive/p.name
        if not dest.exists():dest.write_bytes(original)
        text=original.decode('utf-8')
        if header not in text:p.write_text(block+'\n---\n\n'+text if p.name in ('AGENTS.md','PROJECT_STATE.md') else text.rstrip()+'\n\n---\n\n'+block,encoding='utf-8')
    save('state_update_receipt.json',dict(before={p.relative_to(ROOT).as_posix():sha(archive/p.name) for p in paths},
          after={p.relative_to(ROOT).as_posix():sha(p) for p in paths},historical_text_preserved=True))
    code=[ROOT/'src/abstract_fewshot_v11.py',ROOT/'tests/test_abstract_fewshot_v11.py']+[ROOT/'scripts'/p for p in ('review_abstract_branches_v11.py','prepare_abstract_top1_v11.py','tokenize_abstract_top1_v11.py','closeout_abstract_branch_v11.py')]
    files=[p for p in OUT.rglob('*') if p.is_file()]+code+[ROOT/'docs/USER_ABSTRACT_BRANCH_REVIEW_DIRECTIVE_20261223.md']
    cfg=read(OUT/'experiment_config_disabled.json')
    save('candidate_manifest.json',dict(status='OFFLINE_TOP1_REPLACEMENT_CANDIDATE_NOT_EXECUTION',enabled=False,readiness=False,execution_authorized=False,
         created_at=datetime.now(timezone.utc).isoformat(),calls=48,methods=METHODS,examples_per_arm=1,sampling_seed=20261216,order_seed=2026122304,
         parent_V1_manifest_sha256=sha(OLD/'candidate_manifest.json'),old_two_example48_enabled=False,original_bank_sha256=sha(BANK),
         original_public24_sha256=sha(OUT/'public_targets24_unchanged.jsonl'),scoring_sha256=sha(ROOT/'src/answer_protocol.py'),
         target_reference_binding=oldmanifest['target_reference_binding'],model_digest=cfg['model_digest'],
         files={p.relative_to(ROOT).as_posix():sha(p) for p in files},historical_files_preserved=len(before),
         model_calls=0,network_calls=0,services_started=0,remaining_anchor144_enabled=False,other384_4B_64_enabled=False))
    print(json.dumps(dict(sealed_files=len(files),prior_paths=len(before),old_V1_paths=len(oldmanifest['files']),tests=10,
                         source_probes=436,planned_calls=48,examples_per_arm=1,enabled=False,model_calls=0)))
if __name__=='__main__':main()
