"""Produce finite public-evidence review and a disabled candidate seal."""
import json,sys,re,statistics,subprocess
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_structure_v11 import OUT,V1,BANK,jl,read,sha,dump,lines
from scripts.structure_v11_semantic_audit import POLICIES,policies,focus
def md(n,t):(OUT/n).write_text(t+'\n',encoding='utf8')
LABEL={'improved':'改善','tie':'持平','regressed':'退化','Unknown':'Unknown'}
def row_counts(c):return [c.get(k,0) for k in ('improved','tie','regressed','Unknown')]

def main():
    rows=jl(OUT/'semantic_review_all132.jsonl');summary=read(OUT/'review_summary.json');bank=jl(BANK)
    inventory=[]
    for name,pattern in POLICIES.items():
        hits=[dict(example_id=e['example_id'],task_type=e['task_type'],evidence=policies(e['question'])[name]) for e in bank if name in policies(e['question'])]
        targets=[dict(sample_id=r['sample_id'],evidence=r['coverage']['missing_essential_operations'][name]) for r in rows if name in r['coverage']['missing_essential_operations']]
        inventory.append(dict(operation=name,public_pattern=pattern,library_hits=hits,missing_for_targets=targets))
    lines('library_operation_coverage.jsonl',inventory)
    misses={m:sum(r['coverage']['retrieval_miss'][m] for r in rows) for m in ('F2','F3_V1','F3_V11')}
    orders={comparison:sum(not r[comparison]['set_changed'] and r[comparison]['order_changed'] for r in rows) for comparison in ('V1_vs_F2','V11_vs_F2','V11_vs_V1')}
    lines('order_audit_all132.jsonl',[dict(sample_id=r['sample_id'],selected=r['selected'],order_only={name:not r[name]['set_changed'] and r[name]['order_changed'] for name in ('V1_vs_F2','V11_vs_F2','V11_vs_V1')},order_effect='Unknown; no inference') for r in rows])
    dump('coverage_and_order_summary.json',dict(exact_certificate_retrieval_misses=misses,order_only=orders,by_task={t:dict(Counter(r['coverage']['status'] for r in rows if r['task_type']==t)) for t in ('identification','single','combined')},feature_scope_mismatch_cases=sum(r['feature_issue'].startswith('Observed') for r in rows)))
    rubric='''# 公开条款审查标准与修订边界

本轮仅复核既有132题：优先集合是V1中12+41=53道集合变化题，另完整检查79道未变化题（不是新增面板）；60道T3全部纳入。没有读取目标参考答案、历史模型正确率、隐藏模板或生成器。审查程序仅用question字段及示例ID；F3自身features/Jaccard/score均不进入判定。

评价为LLM制定和复核的有限公开条款标准，再由程序逐条应用、保存证据。它不等于逐题独立人工语义验证，也不是完全独立语义判别器。全量有隐藏算法/得分、甚至示例ID的公开审查包；实际作者已知方法，不能称本轮盲评。独立人工状态全部PENDING。

T2优先核对题目明确询问的编号条款：保留触发词、符号方向、主体、零值语义及运算文本，只删除明确的“基础阶段：”标题及空白。两条示例中准确示范该条款的数量增加记改善，减少记退化；无准确示范且不能裁定类比关系则Unknown。不同编号但相同公开条款可给正匹配证据。该标准比仅比较整题相似更贴近T2；字面不匹配不证明语义一定不等价。

T1依据题面明确指定的主体，筛选显式记账主体及辅助定义，不计算是否激活；复杂传递依赖仍可能多纳入，范围不确定必须保留限制。T3核对全部主体。将基础条款与显式结算条款分开，对照“目标已有条款覆盖”“引入题面没有的条款”四个维度；仅在各维无损且至少一维改善时记改善，反向记退化；有得有失记Unknown，不加权汇总。这是保守静态契约匹配标准：字面归一化仅作确定的同条款证据，对未识别释义和跨博弈类比没有完备性保证。“额外条款”不自动等于语义冲突，相关方向标签只在本受限标准下成立。

相同集合的语义集合匹配记持平，顺序与不同示例状态产生的提示效应一律Unknown。静态条款相近不等于当前触发分支相同，更不等于模型准确率改善。

结构覆盖分三类并保留共存：①库内有相同公开程序的强正证据，但选例未选到（检索遗漏）；②题面明确需要的关键操作在整个同任务库中没有示范（缺例）；③特征/标签把条件方向、顺序、条款作用域等混为一类，或选择到错误范围。第三类的词法碰撞可由fixture证实；真实题的选错仍可能由排序/全题相似/库覆盖共同造成，不能唯一归因。没有正证据且无明确缺失关键操作时，库覆盖记Unknown，不能强行说不存在合适类比示例。

V1.1仅增加条件比较方向ge/le/gt/lt、AND/OR/否定/布尔标记、快照/胜者/公开状态来源、税前后补助次序、替代/互斥/追加、局部条件—收益操作及显式主体绑定；修复“初始资源项，成本另扣”被误作本条扣款。单项题增加所问条款focus特征。不求条件真值、不算中间值/收益、不构建完整执行图。

F2原算法、候选池108条、F1随机种子、同任务过滤、两条示例、TF-IDF/Jaccard固定0.5融合与ID破平局均不变。无能力权重、复杂覆盖选择、多轮修复或权重搜索。修改依据公开句义和对照fixture，不依据历史准确率；本轮一次有限候选修订及静态复核结束后停止，不按审查收益再优化。

仍不能可靠处理任意嵌套逻辑、否定量词、多层跨条款依赖和细粒度主体重命名；AND/OR标签不是布尔语法树。保留旧通用标签可能稀释细节特征，检索收益不能从fixture正确性推出。上述限制与库缺例是当前正式No-Go原因。
'''
    md('revision_and_review_method.md',rubric)
    report='# F3 V1.1逐项复核结果\n\n标签仅表示上述公开条款标准下的匹配结果，不是独立人工或模型效果。\n\n|范围|版本对比|改善|持平|退化|Unknown|\n|---|---|---:|---:|---:|---:|\n'
    for name in ('original_changed53','unchanged79','T3_all60','all132'):
        for comp in ('V1_vs_F2','V11_vs_F2','V11_vs_V1'):
            report+='|'+name+'|'+comp+'|'+'|'.join(map(str,row_counts(summary[name][comp])))+'|\n'
    report+=f'\n原集合未变但顺序不同：V1相对F2 {orders["V1_vs_F2"]}题，V1.1相对F2 {orders["V11_vs_F2"]}题。逐题顺序完整保存在order_audit_all132.jsonl，不猜测顺序的准确率效应。V1.1与F2集合不同{summary["new_F2_F3_set_differences"]}/132，与原F3集合不同{summary["V1_F3_V11_F3_set_differences"]}/132。\n\n'
    report+='改善集中于T2，且9条对F2的改善在原F3中已存在；修订不能据此领取新增收益。53重点题中相对原F3的10改善并未带来相对F2的T3优势，79对照中新增6条标准下退化，说明只复核原53题会漏掉修订风险。\n\n'
    report+='公开证据示例：信任单项问“B的初始资源项为eB”，F2两个示例分别问A初始资源和A转出扣减；F3选入B初始资源示范，为明确局部改善。信任T3目标returned阈值且sent>0向B奖励，F3仍偏向sent>0向A收费的示例，引入额外不属于目标的费用且没有奖励示范，V1.1未修复此问题。独裁者T3目标gift阈值触发外部补贴，V1.1改选无条件(m-1)*gift配捐示例；条件与金额结构不同，受限标准判为退化。复杂结算题缺少税收再分配/税补次序等示范，部分跨博弈选择有快照匹配与基础机制损失并存，保留Unknown。\n'
    md('paired_semantic_review_report.md',report)
    detail='# 原53道变化题逐项证据\n\n每条的完整目标与全部候选公开题面见priority53_review.jsonl；以下给出直接条款证据。LLM辅助、程序应用，无独立人工通过声明。\n\n'
    for r in rows:
        if not r['priority_original_changed53']:continue
        detail+=f"## {r['sample_id']}\n\n原F3对F2：{LABEL[r['V1_vs_F2']['verdict']]}；V1.1对F2：{LABEL[r['V11_vs_F2']['verdict']]}；V1.1对原F3：{LABEL[r['V11_vs_V1']['verdict']]}。\n\n"
        for name,ids in r['selected'].items():detail+=f'- {name}顺序：{", ".join(ids)}。\n'
        detail+=f"\n库覆盖：{r['coverage']['status']}；相同公开程序候选：{r['coverage']['exact_candidates']}；遗漏标记：{r['coverage']['retrieval_miss']}。\n\n"
        a=r['V11_vs_F2']
        if r['task_type']=='single':
            detail+='目标题面所问：'+str(focus(r['target_public']))+'\n\n'
            for side in ('F2','F3'):
                for e in a[side]['matches']+a[side]['unmatched']:detail+=f"- {side} {e['example_id']}实际询问：{e['example_clause']}\n"
        else:
            for side in ('F2','F3'):
                detail+=f"{side}四维核对：{a[side]['axes']}。\n\n"
                for field in ('target_missing_base','example_unrelated_base','target_missing_settlement','example_unrelated_settlement'):
                    for span in a[side][field][:2]:detail+=f"- {side}/{field} [{span['rule_id']}]：{span['text']}\n"
        for key,spans in r['coverage']['missing_essential_operations'].items():
            detail+=f'\n库缺少关键操作 {key}，目标证据：'+ '；'.join(x['text'] for x in spans[:2])+'\n'
        detail+='\n判定依据：'+a['reason']+' 内部模型机制和未来准确率效应：Unknown。\n\n'
    md('priority53_evidence_review.md',detail)
    cov=f'''# 108条示例库覆盖复核

库仍为原108条；题面、推理、答案、ID与顺序不变，只新增独立V1.1检索元数据。完整公开程序正匹配证据27/132；明确关键操作缺例90/132；其余15/132类比适合性Unknown。它们不是三类错误频率：库覆盖、检索遗漏和编码错误可以共存，判据也不完备。

存在强正匹配候选却完全未选入的题目：F2={misses['F2']}，原F3={misses['F3_V1']}，V1.1={misses['F3_V11']}。逐题列出了候选ID和所问原文。例如公共物品单项问B初始资源，库内存在相同条款，但检索会被全题/其他规则相似度带偏。不能把这些归为库中无例。

60道T3中54道存在明确关键操作缺例，只有6道有完整公开契约同例；前者不是54道最终必错，也不能证明部分示例完全无用。但当前固定库难以支持结构检索的主要比较价值。原36的奖励和第一价/接受费机制、以及新96多种税/补/整体覆盖机制都暴露这一限制。不能只修检索而假定示范结构已经覆盖。

条件方向、AND/OR、税补次序在V1通用标签中缺少区分，fixture已确认；另外初始资源条款中的“成本另扣”指另一条规则，不能当成本条扣款。V1.1增加局部类型和范围，但实际题的未选中正例仍存在，不将其唯一归因于提取器。9条原F3单项选择有“存在同条款正例但未选中”的直接范围问题证据；因果不能只由最后排序推断。

下面按完整同任务库逐项检索关键操作。没有命中只针对列明操作及已审公开文本，不把不同自然语言的所有可能类比一概排除。主体范围或嵌套依赖不明确时保留Unknown。

|关键操作|库内命中示例数|缺此操作的目标题数（可重叠）|
|---|---:|---:|
'''
    for x in inventory:cov+=f"|{x['operation']}|{len(x['library_hits'])}|{len(x['missing_for_targets'])}|\n"
    cov+='\n原库仍覆盖基础初始资源/扣减、公共池/比例分配、矩阵分支、接受/拒绝、offer局部替代、外部配捐、第二价/全支付、部分基础快照与有帽转移；这些不能代替表中缺失的外部奖励、第一价、接受费、税补次序、整体保底和条件补偿。library_operation_coverage.jsonl包含全部目标原文证据及候选命中。未增加任何示例。\n'
    md('library_coverage_and_failure_separation.md',cov)
    measured=jl(OUT/'exact_input_token_measurements.jsonl');lengths={}
    for m in ('F0','F1','F2','F3'):
        nums=[x['input_tokens'] for x in measured if x['method']==m];lengths[m]=dict(min=min(nums),median=statistics.median(nums),max=max(nums),total=sum(nums))
    oldtok={r['job_id']:r['input_tokens'] for r in jl(V1/'exact_input_token_measurements.jsonl')};delta=[r['input_tokens']-oldtok[r['job_id']] for r in measured if r['method']=='F3']
    budget=dict(by_method=lengths,F3_V11_minus_V1=dict(min=min(delta),median=statistics.median(delta),max=max(delta)),max_input=summary['max_input_tokens'],all_384_fit=True,output_cap=8192,margin=256,context=16384,paid_api_cny=0,hours_proxy=read(V1/'budget_and_time.json')['total_hours'],historical_cost_proxy_not_prediction=True,services_started=0,model_calls=0)
    dump('budget_audit.json',budget)
    ready=f'''# V1.1候选实验就绪报告

结论：工程候选已封存，正式No-Go。建议暂缓当前固定库下的规则结构感知检索路线；既不直接沿用原F3进入384推理，也不以V1.1替代后立即开跑。修订代码保留用于复核，下一步等待用户决定是否接受覆盖限制或另立有限示例覆盖任务，本轮不自动扩大库、不继续调参。

依据是：关键T3中54/60缺少必要操作示范；V1.1对F2未出现T3改善，条款标准下12退化/47持平/1 Unknown；全132题仅9改善而22退化，原79未变化对照出现6退化。该受限审查不证明路线普遍无效，也不预言模型准确率；足以说明当前没有可靠的正向进入依据。20项工程/词法/范围检查通过不能替代语义验收。

原96题逐字保留，不新增样本，F0—F3框架、原评价指标/统计/决策门与调用数量384保持。题目和方法顺序不变，F0/F1/F2的288份任务完全一致，仅31份F3任务payload更新；剩余F3未变。模型digest、Thinking、原采样与输出协议/score_one不变，示例数2、同任务筛选及输入帽一致，未按历史正确率调权重。

分词仅加载原GGUF词表元数据，108示例+108历史请求计数216/216再次校准一致，无模型权重/tensor读取、无服务。384份静态输入最大{summary['max_input_tokens']} Token，全部加8192输出与256余量通过16384。分组输入统计：{lengths}。F3相对V1输入差：{budget['F3_V11_minus_V1']}。新执行实际Token尚不存在。

API预计0元；旧分任务耗时代理仍约6.92小时，压力10.38—13.84小时，未因Token减少就宣称耗时会同比减少。新复杂题与示例变化使时间不确定，电费Unknown。

数据隔离：V1.1公共96题与V1 SHA256相同；参考仍封存在V1/offline_reference/gold.jsonl，当前只通过整体V1保全hash读取字节，不解析其答案。公共检索和复核程序没有目标Gold、历史正确率或隐藏模板接口，payload最终题面仅六个公开键。推理worker未启动，未声称OS级隔离。原面板的模板复用/近重复/历史2419曝光限制全部继承，不称新独立测试。

V1目录全部文件与其封存源代码等45条路径hash一致；V1.1另行封存。enabled=false/readiness=false。模型调用0、网络0、服务启动0；384推理、4B、64记账控制和旧付费队列均未运行。等待用户明确确认。
'''
    md('readiness_and_research_decision.md',ready)
    md('README.md','入口：[V1.1候选就绪及研究决策](readiness_and_research_decision.md)。\n\n审查方法见revision_and_review_method.md；53题逐项证据见priority53_evidence_review.md；全132题和三版本比较见semantic_review_all132.jsonl、paired_semantic_review_report.md；库覆盖见library_coverage_and_failure_separation.md。复现：Python3.14运行scripts/prepare_structure_v11.py，再运行tests/test_structure_v11.py，最后scripts/report_structure_v11.py。封存后prepare拒绝覆盖，应在隔离工作区复现；本轮没有模型运行器。')
    # Test results are saved before the seal. No model process is launched.
    result=subprocess.run([sys.executable,'-X','utf8','-m','unittest','discover','-s','tests','-p','test_structure_v11.py','-v'],cwd=ROOT,capture_output=True,text=True,encoding='utf8')
    (OUT/'test_results.txt').write_text(result.stdout+result.stderr,encoding='utf8');assert result.returncode==0
    dump('test_receipt.json',dict(tests=20,exit_code=result.returncode,model_calls=0,command='python -m unittest discover -s tests -p test_structure_v11.py -v'))
    before=read(OUT/'preservation_before.json');assert all(sha(ROOT/p)==h for p,h in before.items())
    files={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='freeze_manifest.json'}
    for name in ('src/structure_retrieval_v11.py','scripts/prepare_structure_v11.py','scripts/structure_v11_semantic_audit.py','scripts/report_structure_v11.py','tests/test_structure_v11.py','docs/USER_STRUCTURE_RETRIEVAL_V11_DIRECTIVE_20261222.md'):
        files[name]=sha(ROOT/name)
    dump('freeze_manifest.json',dict(version='1.1',status='OFFLINE_CANDIDATE_SEALED_EXECUTION_DISABLED',enabled=False,recommendation='PAUSE_STRUCTURE_RETRIEVAL_WITH_CURRENT_BANK',parent_V1_freeze_sha256=sha(V1/'freeze_manifest.json'),files=files,V1_preservation_paths=len(before),new_model_calls=0))
    print(ready)

if __name__=='__main__':main()
