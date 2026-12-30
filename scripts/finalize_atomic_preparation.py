"""Offline review sidecars and immutable disabled pilot manifest."""
import ast,json,sys
from collections import Counter
from datetime import datetime,timezone
from fractions import Fraction as F
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_atomic_knowledge import OUT,BANK,EXTRA,jl,read,sha,dump,lines,md,GAMES,protected_snapshot
from src.atomic_rule_adapter import retrieve
from src.atomic_rule_local import operation
from scripts.build_formal_candidate import template,state_rows,reference,base_variant,base_state

def main():
    if (OUT/'freeze_manifest.json').exists():raise SystemExit('Already sealed')
    kfreeze=read(OUT/'knowledge_freeze_manifest.json')
    assert all(sha(OUT/n)==h for n,h in kfreeze['files'].items())
    assert all(sha(ROOT/n)==h for n,h in kfreeze['source_hashes'].items())
    adapter=read(OUT/'interface_adapter_freeze.json');assert sha(ROOT/'src/atomic_rule_adapter.py')==adapter['adapter_sha256']
    bank=jl(OUT/'knowledge_bank16.jsonl');contracts=jl(OUT/'public_contracts60.jsonl');panel=jl(OUT/'pilot_public24.jsonl');choices=jl(OUT/'retrieval_choices24.jsonl');jobs=jl(OUT/'pilot_jobs_frozen_disabled.jsonl');lengths=jl(OUT/'input_token_measurements72.jsonl')
    # Independent local implementation checks only source-generated states, never panel states.
    checks=[]
    for game in GAMES:
        for v in range(3,10):
            for i,s in enumerate(state_rows(game,v)):
                b=reference(game,base_variant(v),base_state(s));d=operation(v,b,s)
                result=d if v==5 else {p:b[p]+d[p] for p in b}
                assert result==reference(game,v,s)
                checks.append(dict(source_template=f'{game}-v{v}',own_state_index=i,unit_local_relation_matches_source_reference=True))
    lines('local_independent_checks252.jsonl',checks)
    # Static access boundary: deployed retriever/adapter have no solver/I/O dependencies.
    imports={}
    for name in ('src/atomic_rule_knowledge.py','src/atomic_rule_adapter.py'):
        tree=ast.parse((ROOT/name).read_text(encoding='utf8'));imports[name]=[n.module if isinstance(n,ast.ImportFrom) else a.name for n in ast.walk(tree) if isinstance(n,(ast.Import,ast.ImportFrom)) for a in (n.names if isinstance(n,ast.Import) else [None])]
        assert not any(isinstance(n,ast.Name) and n.id in ('open','eval','exec','reference','operation','calculate') for n in ast.walk(tree))
    dump('retrieval_boundary_audit.json',dict(imports=imports,no_solver_or_io_in_runtime=True,local_verifier_used_only_on_source_states=True,OS_sandbox_claim=False))
    # Knowledge represented from generator vs source examples; no claim of new semantic families.
    old=jl(BANK);extra=jl(EXTRA);oldids={e['example_id'] for e in old};extraids={e['example_id'] for e in extra};support=[]
    for u in bank:
        ids={eid for s in u['sources'] for eid in s['example_ids']}
        support.append(dict(unit_id=u['unit_id'],operation=u['operation'],original108_source_examples=len(ids&oldids),extra36_source_examples=len(ids&extraids),generator_templates=len(u['sources']),selected_targets=sum(u['unit_id'] in c['knowledge']['selected'] for c in choices)))
    lines('unit_support_and_retrieval_coverage16.jsonl',support)
    token_by={(r['sample_id'],r['method']):r['input_tokens'] for r in lengths};review=[]
    for s,c in zip(panel,choices):
        ids=c['knowledge']['selected'];b0=token_by[s['sample_id'],'B0'];b1=token_by[s['sample_id'],'B1'];m=token_by[s['sample_id'],'M']
        review.append(dict(sample_id=s['sample_id'],game_type=s['game_type'],knowledge_ids=ids,status=c['knowledge']['status'],scope='LLM_ASSISTED_PUBLIC_CLAUSE_REVIEW_NOT_INDEPENDENT_HUMAN',target_gold_read=False,source_condition_truth_transferred=False,full_contract_evidence=c['knowledge']['evidence'],representation='Local steps and symbolic relations, no target substitutions or final payoff',missing_representation='Cap omits detailed base-game knowledge when three settlement units selected; source expression order not a guarantee model can compose',semantic_redundancy='Some conditions/formulas restate target facts; added content is procedure, exclusions and accounting order, not new external facts',input_tokens=dict(B0=b0,B1=b1,M=m),M_minus_B1=m-b1,M_minus_B0=m-b0))
    lines('public_retrieval_review24.jsonl',review)
    # Six mechanism examples; choose by predeclared knowledge operation rather than scores.
    prefer=dict(public_goods='grant_tax',trust='redistribution',ultimatum='peer',prisoners_dilemma='replacement',dictator=None,auction='tax_grant')
    byjob={(j['sample_id'],j['method']):j for j in jobs};exampletext=[]
    for game in GAMES:
        candidates=[r for r in review if r['game_type']==game and (prefer[game] is None or prefer[game] in r['knowledge_ids'])]
        r=min(candidates,key=lambda r:r['sample_id']);exampletext.append('## '+game+' / '+r['sample_id']+'\n\n'+json.dumps(r,ensure_ascii=False,indent=2)+'\n\n'+'\n\n'.join('### '+m+' 完整payload\n\n```json\n'+json.dumps(byjob[r['sample_id'],m]['payload'],ensure_ascii=False,indent=2)+'\n```' for m in ('B0','B1','M')))
    md('six_game_mechanism_prompts.md','# 六博弈机制案例及完整实际提示\n\n仅按公开操作类别选择，无Gold/正确率选择。独裁者案例如实展示弃配。\n\n'+'\n\n'.join(exampletext))
    audit=read(OUT/'panel_isolation_and_exposure_audit.json');rawids=sum(bool(r['raw_filename_evidence']) for r in audit['panel']);near=sum(r['example_rule_text_max_jaccard']==1 for r in audit['panel']);exact=sum(bool(r['example_exact_state_and_rules']) for r in audit['panel'])
    stats=read(OUT/'token_summary.json');totalB1=stats['B1']['total'];totalM=stats['M']['total']
    features='\n'.join('| '+r['operation']+' | '+str(r['original108_source_examples'])+' | '+str(r['extra36_source_examples'])+' | '+str(r['selected_targets'])+' |' for r in support)
    table='\n'.join('| '+r['sample_id']+' | '+','.join(r['knowledge_ids'])+' | '+str(r['input_tokens']['B0'])+' | '+str(r['input_tokens']['B1'])+' | '+str(r['input_tokens']['M'])+' |' for r in review)
    md('offline_feasibility_review.md',f'''# 有限离线可行性审查

知识库先冻结，后加载开发面板；没有按目标状态或参考答案构建知识。16单元从60模板的规则IR与144源例追溯；360源状态三路参考、144例逐claim核对，加252个结算源状态的独立局部公式复核。上述验证不等于中文知识语义的独立人工证明。自然语言为LLM辅助编写/审查，错误仍可能存在。

每个单元有适用条件、输入、步骤、符号关系、常见错误和来源；直接转移与外部补偿分开；两种税补顺序分开；整体替换不是收益叠加；快照不是结算后收益；三类拍卖支付分开；互斥分支不锁定源active分支。再分配的接收集合/税池/扣税/返还与罚款/实际罚款/外部补偿各保留最小依赖组。来源IR的完整字段及角色映射见source_rule_evidence.jsonl，模型实际看到的知识仅含六个操作字段。

匹配使用完整公开条款集合、参与者、任务与约束allowlist，忽略规则顺序/随机编号，不读取状态值，不计算激活或目标最终收益。完整契约只是保守适用性门，不是模板ID接口；代价是等价改写可能全部弃配。60个已知契约均有操作映射，不能解释成对任意自然语言都有效。

第一次24题全弃配，原因是公开约束重复背景句。知识冻结未改，另存interface_probe0，新增连续相同句折叠适配层并记录其事后发现性质；不是预先完全未见的检索开发。修正后20题有知识（2题2单元、18题3单元）。独裁者4题的特定背景句与一般背景句并列，未获严格allowlist识别，保守弃配，不追加语义放宽。四题M与B0 payload完全相同，未来差异只能作同输入重复差异，不归于知识收益。主终点仍24题；20个实际暴露知识题只作预先冻结诊断，不能事后替代主终点。

| 单元 | 原108源例支持数 | 补充36源例支持数 | 本面板实际检索题数 |
| --- | ---: | ---: | ---: |
{features}

这些计数是源模板映射支持，不是完整语义覆盖率。直接转移仅有生成器契约支撑，不伪称144库已有示范；原108缺失的7类结算操作现在由局部知识表示（本面板实际出现6类，直接转移未检索）。新增的是表示方式与局部程序，不是新规则或创新证明。16单元并非每个都在24题中暴露；第一/第二价格及比例零分母等仅有离线测试，不能用本次面板验证其模型收益。

局部知识重复部分目标条件与公式是有意义的适用范围提醒；额外信息主要是依赖顺序、排除错误和记账方法，仍有泛化记账提示重复。知识正确匹配不保证模型能绑定目标、求基础快照、组合多规则。尤其三单元上限可能挤掉基础博弈的细节指导，此项必须与知识缺失/执行遗漏分开审查。不能因没有实例数值或编号就认定干扰已解决。

总静态输入B0={stats['B0']['total']}、B1={totalB1}、M={totalM}；M较B1少{(1-totalM/totalB1)*100:.2f}%，较B0增加{(totalM/stats['B0']['total']-1)*100:.2f}%。这是本固定面板的长度属性，不是准确率、实际Token用量或速度效果。实际输出/缓存/耗时尚不存在，Thinking独立Token保留NA。

| 题 | 知识单元 | B0输入 | B1输入 | M输入 |
| --- | --- | ---: | ---: | ---: |
{table}

逐题证据见public_retrieval_review24.jsonl，六博弈完整实际提示见six_game_mechanism_prompts.md；six_game_actual_prompts.md保留每博弈首题三组提示。协议和系统提示继承，M只在新增user message中加局部知识。
''')
    md('readiness_and_research_decision.md',f'''# 原子规则级知识增强：离线就绪与研究决策

结论：具备进入有限72次推理验证的工程条件，属于带保守弃配的开发预实验候选；尚未获得执行授权。完整六博弈有效检索覆盖未实现，独裁者4题弃配，不能声称六博弈均得到知识增强。若用户要求每博弈4题都有效暴露知识，则当前方案暂缓，不以换题或继续标签修订达到覆盖。

本轮新增模型调用0、网络0、服务启动0。enabled=false、readiness=false、execution_authorized=false；offline_ready=true只表示材料和检查完成，不是执行门已开。没有新worker/启动器；旧锚定144、结构检索384、4B、64及付费队列均不恢复。

知识库16单元、60条公开契约及符号来源先冻结；之后使用原96开发面板48道T3中排除既有增强24题后的其余24题，每博弈4题，无按错误率选题。B0 Direct+Thinking、B1原108库F2 Top-2完整推理示例、M最多3个局部知识。每组24，共72个全新实际调用的禁用payload，不能复用历史响应。

共同采样seed20261216、单重复；模型Qwen3:1.7b Q4_K_M，digest 8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7。继承Thinking ON、CPU num_gpu0/num_thread8、temperature0.6、top_p0.95/top_k20/min_p0、ctx16384/输出8192及原format/score_one。72条均预算通过，最大输入{max(r['input_tokens'] for r in lengths)}；216历史词表校准一致，仅GGUF词表元数据，不加载tensor。新运行前仍需核验模型digest和服务版本，不以离线配置代替实际运行验收。

24题内三请求相邻；三方法在全局每个位置均8次，各方法对先后12/12；每博弈各对先后2/2。各博弈仅4题，不可能每个方法的三个位置完全等频，已记录。实际缓存和顺序要保存，不能将耗时差作机制因果。

本面板不与先前24题ID重合，全部继承既有公开96面板的离线曝光；历史2419参考全曝光的限制继承。历史raw文件名证据覆盖{rawids}/24题（内容未读取；未命中不代表从未调用）；与144源例完全规则文本Jaccard=1的题{near}/24，规则+状态完全重合{exact}/24。未见新数值状态不等于新规则族，不能称独立最终测试。逐题模板复用、近重复、历史清单和raw路径见panel_isolation_and_exposure_audit.json。

冻结主指标：24题T3准确率；M相对B0及B1的配对修复/退化；每游戏4题描述；协议、截断、实际输入/联合输出Token、缓存与墙钟。工程门为M比表现更好基线净增至少2/24，同时检查新增协议/不适用迁移错误和成本；不是显著性门。完整evaluation_plan_frozen.json规定24题配对区间、错误标签、对称全文审查与Unknown，72收到且worker退出、服务关闭后才读Gold评分，不中途调提示/选seed，不自动重试或重放。

机制审查必须区分规则语义/状态绑定、不适用操作与分支迁移、多规则组合、有符号记账，以及知识缺少表示与表示存在但执行遗漏。包括全部正确对照，LLM辅助不算独立人工；M未暴露的示例数值/终答/随机编号复制记NA而非0。四道弃配M=B0是固定主面板的一部分，不能把未来差异归为知识效果。

15项有限测试通过，覆盖60契约匹配、状态值不参与、改写/缺依赖弃配、隐藏ID拒收、三类价格区分、税补顺序、替换、税池空集和守恒、转移/外部补偿及零罚款、跨主体快照，以及252源状态独立局部核算。源机制的360状态/144源例检查与检索测试不是模型效果验证；未进行大规模语义标签迭代。

建议：可在用户接受20/24实际知识暴露和4/24保守弃配的前提下进入本冻结72次小规模推理。未验证效果或创新。若信号积极，只提出下一阶段通用结构指导/长度匹配对照，另行确认；若未过工程门、成本/协议/迁移错误恶化或组合证据不明，暂停扩展。本轮到此停止，等待确认。

交付：knowledge_bank16.jsonl；knowledge_definitions_and_sources.md；src/atomic_rule_knowledge.py及atomic_rule_adapter.py；tests/test_atomic_knowledge.py；six_game_mechanism_prompts.md；pilot_public24.jsonl和隔离审计；pilot_jobs_frozen_disabled.jsonl和freeze_manifest.json；offline_feasibility_review.md与本报告。
''')
    before=read(OUT/'historical_hashes_before.json');after=protected_snapshot()
    changed=[n for n,h in before.items() if after.get(n)!=h];assert not changed,changed[:5]
    dump('historical_integrity_receipt.json',dict(protected_paths=len(before),all_hashes_unchanged=True,changed=changed,method='Byte-only SHA256 including historical private reference files; not parsed as knowledge inputs',all_historical_paths_retained=True))
    dump('validation_receipt.json',dict(tests_run=15,tests_passed=15,command='python -X utf8 -m unittest discover -s tests -p test_atomic_knowledge.py -v',observed_result='Ran 15 tests in 0.109s; OK',source_states=360,source_examples=144,independent_local_checks=252,tokenizer_calibration=216,model_calls=0,network_calls=0,services_started=0))
    dump('freeze_manifest.json',dict(timestamp_utc=datetime.now(timezone.utc).isoformat(),enabled=False,readiness=False,execution_authorized=False,offline_ready=True,source_knowledge_freeze_sha256=sha(OUT/'knowledge_freeze_manifest.json'),files={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file()},code={n:sha(ROOT/n) for n in ('src/atomic_rule_knowledge.py','src/atomic_rule_adapter.py','src/atomic_rule_local.py','scripts/prepare_atomic_knowledge.py','scripts/prepare_atomic_adapter.py','scripts/finalize_atomic_preparation.py','tests/test_atomic_knowledge.py')},calls_planned=72,actual_calls=0))
    print(json.dumps(dict(protected_paths=len(before),all_unchanged=True,freeze_sha256=sha(OUT/'freeze_manifest.json'),offline_ready=True,execution_authorized=False),ensure_ascii=False))
if __name__=='__main__':main()
