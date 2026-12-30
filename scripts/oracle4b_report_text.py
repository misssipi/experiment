"""Chinese report rendering for the completed 4B Oracle diagnostic."""
import json
from fractions import Fraction
from scripts.analyze_oracle4b24 import OUT, ORIGINAL, PLAN, RUN, jl, read, save


def table(headers,rows):
    return '\n'.join(['| '+' | '.join(headers)+' |','|'+'|'.join(['---']*len(headers))+'|']+
        ['| '+' | '.join(str(v).replace('|','\\|').replace('\n',' ') for v in row)+' |' for row in rows])


def answer(v):
    return ', '.join(f'{k}={x}' for k,x in v.items())


def render(write,pairs,reviews,counts,labels,cost,resource,stats,s4,s17):
    old=ORIGINAL/'execution24/analysis'
    names={'auction':'拍卖','dictator':'独裁者','prisoners_dilemma':'囚徒困境','public_goods':'公共物品','trust':'信任','ultimatum':'最后通牒'}
    pairnames={'repair':'修复','regression':'退化','both_correct':'双对','both_wrong':'双错'}
    main_table=table(['模型','B0 Direct + Thinking','O1 Oracle','修复/退化','O1−B0'],[
        ['保存的1.7B','0/12（0%）','0/12（0%）','0 / 0','0题（0 pp）'],
        ['本轮4B','9/12（75.00%）','8/12（66.67%）','2 / 3','−1题（−8.33 pp）']])
    game_rows=[]
    for g in sorted(names):
        xs=[p for p in pairs if p['game_type']==g]
        game_rows.append([names[g],f"{sum(p['B0_correct'] for p in xs)}/2",f"{sum(p['O1_correct'] for p in xs)}/2",
            sum(p['category']=='repair' for p in xs),sum(p['category']=='regression' for p in xs)])
    pair_table=table(['题目','1.7B B0/O1','4B B0','4B O1','配对结果'],[
        [p['sample_id'].removeprefix('srdev-').removesuffix('-combined'),'错 / 错','对' if p['B0_correct'] else '错',
         '对' if p['O1_correct'] else '错',pairnames[p['category']]] for p in pairs])
    overview=f'''# Qwen3-4B分阶段Oracle对照实验报告

本轮24次真实本地调用已完成。建议将4B暂作有CPU预算的小规模主要开发模型；该建议来自本面板Direct基础能力的明显提升。本轮Oracle辅助没有达到预设积极工程门槛，不能据此认定4B比1.7B更善于接受正确中间状态，也不推进真正两阶段方法。

用户反馈“跑完了生成一下报告吧”后才开展本轮离线评分与报告，授权记录见[analysis_authorization.json](analysis_authorization.json)。当前仅新增分析文件；本轮分析新增模型调用、网络请求和服务启动均为0。历史1.7B结果、全部冻结输入及原始响应保持不变。

## 1. 主要结果与三个研究问题

{main_table}

**问题一：4B是否具有明显更强的基础博弈规则推理能力？** 在这12道冻结开发题上，是：B0增加9道正确题，准确率提高75个百分点。4B的12份B0中，10份正确完成题面定义的基础快照；另外2份将结算补助混入base，或将基础合作奖励错误移出base。1.7B保存审查中的12份B0均有基础执行错误。4B还在信任、最后通牒、拍卖等正确对照中完成了主体收益合计、负快照、税补次序和整体替代，并保留精确分数终答。

这个差异足以支持本轮模型选择，但不是普遍能力证明，也不是参数规模的单因素因果估计：实际4B为Thinking-2507修订，训练、架构和原生聊天模板均有差异；Q4_K_M只是同名量化等级，不代表两模型逐tensor量化误差受控。

**问题二：4B是否比1.7B更善于利用正确中间状态？** 本轮没有支持这一总体结论。4B在O1绝对成绩提高8题，但其Direct已经提高9题；4B自身从9/12降为8/12，修复2题、退化3题，Oracle净收益−1，低于1.7B的净收益0。跨模型增益差为−1题，仅作描述。4B有更好的局部后续执行和精确终答表现，却不能把这些全部归为Oracle额外收益。

4B确实修复了3道基线错误中的2道（2/3），而1.7B为0/12；但两者分母、错误难度和基础能力不同，不能据此单独宣称更强增强接受能力。4B的9道基线正确题仅保留6道（6/9），另3道退化。基线天花板使最多净增3题，原工程门恰好要求3题全修复且无退化；本轮仍按原门判断，不事后放宽，也不据小样本负向差异证明Oracle路线普遍无效。

**问题三：是否建议4B作为后续主要开发模型？** 有条件建议，用于小规模、明确预算的开发与机制诊断，保留1.7B作为较低成本对照。理由是4B摆脱本轮1.7B的整题准确率地板，具备可观察的正确执行对照，剩余错误集中于规则作用域、主体绑定和逐条记账，具有进一步研究空间。代价是本CPU环境平均每次约9—10分钟，24次约3.91小时，内存余量在部分采样时已较小。该模型选择建议不构成任何下一轮实验授权；独立验证仍需另行确认。

## 2. 固定设计、实际模型与运行闭合

严格复用staged_reasoning_oracle_v1的12道T3题、B0/O1消息、正确基础快照、原顺序、输出协议与评分。6种博弈各2题，覆盖5类结算结构；这是公开规则结构筛选后的固定开发面板，未按历史效果重新选题，也没有重建数据。没有Few-shot、知识检索或其他增强。O1只给基础阶段固定base向量，不给后续触发结果、调整金额或最终完整答案，后续判断和收益计算由模型完成。

本轮仅24次新4B调用；1.7B的24份保存响应、评分及全文审查只读复用，无重跑、无重新改分。24对跨模型payload除model字段外完全一致，题内两请求相邻；B0先6对、O1先6对，整体平衡不等于每种博弈内部也平衡。seed=20261216、单重复。统计单位是12道配对题，不是24或48道独立题。

实际API核验为Ollama 0.40.22，qwen3:4b、Qwen3-4B-Thinking-2507、Q4_K_M，digest `359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7`。历史1.7B digest为 `8f68893c685c3ddff2aa3fffce2aa60a30bb2da65ca488b61fff134a4d1730e7`。二者实际归档参数量分别约4.022B和2.032B，不能只按标签估算。

共同配置：Thinking开启，temperature=0.6、top_p=0.95、top_k=20、min_p=0、上下文16384、联合输出上限8192、num_gpu=0、num_thread=8，CPU为i9-13900H；其余采样、默认参数语义、输出schema保持原样。两组均未显式设置keep_alive，继承同服务默认。4B原生词表、merges和特殊ID与旧模型核对，但原生聊天模板不同，4B包含独立Thinking标记；实际24份输入计数与冻结计数全部吻合。最大输入1664 Token，加8192输出和256余量仍小于16384。

运行UTC 2026-12-24 07:58:13至11:52:45（北京时间15:58:13至19:52:45），24/24 received、24 attempts、每次attempt=1，无生成warmup、重试、重放或中途Gold评分。worker退出码0，专属服务关闭，执行授权enabled=false，11435端口可绑定。服务关闭回执原值service_returncode=1、taskkill_returncode=1照实保留；服务关闭判断还依据进程及端口检查，不将回执改写为0。

启动前两次元数据核验失败均为0生成调用，分别涉及缓存访问权限和wrapper manifest digest。随后使用工作区同hash资产镜像及原logical manifest注册标签；实际digest、模型层、模板、参数和payload均未放宽。失败与恢复回执完整保留，详见[启动恢复记录](../../startup_recovery_receipt.json)和[manifest兼容记录](../../runtime_manifest_compatibility.json)。这些不构成模型调用重试。

推理进程保持参考答案隔离，评分在24份响应齐全、worker退出、服务关闭后才读取Gold；12份参考重算一致。没有声称OS级安全沙箱。旧采集analysis_hold及预评分文件中的PENDING字段作为阶段历史保留，最终审查状态以本报告、semantic_reviews24.jsonl和analysis_seal.json为准。

## 3. 逐题配对结果

{pair_table}

4B为6双对、1双错、2修复、3退化。逐题实际答案、参考、双方错误机制及原文位置见[case_review_packet.md](case_review_packet.md)；四格结果与来源hash见[cross_model_comparison12.jsonl](cross_model_comparison12.jsonl)。

{table(['博弈','4B B0','4B O1','修复','退化'],game_rows)}

每种博弈仅2题，只作描述，不据此排名博弈难度。

## 4. 正确快照减少了哪些错误，哪些错误仍然存在

两道修复均涉及阶段边界及依赖传播。public_goods-g04的B0把结算补助3放进base一并征税，O1后改为对正确base征税、另加免税补助，A/B各补回1。prisoners_dilemma-g06的B0虽判断合作条件正确，却把基础bonus=2移到结算后，匹配奖励基数从579误成577；O1使用579计算对方奖励，两侧各补回1。这支持前置执行和状态边界是部分题目的可干预瓶颈，但单seed配对不能区分数值旁路、可信状态措辞、额外上下文或单次生成波动。

O1的4道最终错误分别是：public_goods-g05把已含base的公共分配15/4再加一次；dictator-g06为B计算“其他人”时仍复用B自己的0，漏掉来自A=616的匹配奖励308；dictator-g02已经算出B税5/3却不从B最终收益扣除；auction-g02已知接收者为A/C，仍漏掉原题R219并将C收益输出0。前3道中的前2道加拍卖题构成3次退化；独裁者g02两组同错。

12份O1均显式正确读入快照数值，未发现整份快照完全忽略或字面数值/主体抄错。这个保守口径不意味着快照被正确使用：终态基础项重复计账1份，后续“其他人”绑定错1份，扣税或分配漏入账2份。另有ultimatum-g02中途确实重复扣fee=4，后来回查基础阶段纠正，终答正确，另计非致命过程观察；不能算作最终退化。基础项的重新审视本身也不等于重新错误执行。

致命/贡献性多规则组合与记账标签在4B中为B0 3/12、O1 3/12，未见净减少；若包含已纠正的过程观察则O1为4/12。Oracle修复了2份基础/结算组合，同时留下1份原有账本错，并新出现公共分配重复、C分配遗漏；另一退化是主体绑定。因而不能报告“正确快照普遍减少了规则组合错误”。更完整且不互斥的分类见[error_mechanism_report.md](error_mechanism_report.md)。

本轮4B最终错误以规则理解/作用域、变量主体绑定和组合执行遗漏为主，没有把终答错误主要归因于比较运算符或基础加减乘除。拍卖O1中0<10的接收者判断本来正确；独裁者g02的settle_threshold=10也没有被误绑成threshold=3。部分正确或错误响应仍有已纠正算术候选、错误十进制旁注及反复犹豫；本报告保留过程观察，不将终答正确称为整条轨迹无错。没有观察到4B终态分母丢失、数量级扭曲或截断导致的最终保真失败，与旧1.7B这些可见问题减少一致。

审查覆盖本轮全部24份完整Thinking与final，包含17份正确和7份错误响应；再与旧24份已封存全文审查按来源对齐。审查为LLM辅助，非独立人工。标签反映可见行为，允许重叠；不能宣称这些是唯一认知根因，未分离的机制因果保持Unknown。

## 5. CPU推理成本与可靠性

4B实际输入总29823 Token，联合输出102514 Token；24次调用墙钟总{cost['4B_total_wall_seconds']:.2f}秒（{cost['4B_total_wall_seconds']/3600:.3f}小时），相比旧1.7B的{cost['1.7B_total_wall_seconds']/3600:.3f}小时为{cost['total_wall_ratio']:.2f}倍。B0平均{s4['B0']['metrics']['wall_seconds']['mean']:.2f}秒，O1平均{s4['O1']['metrics']['wall_seconds']['mean']:.2f}秒。O1在没有准确率收益时，联合输出增加{100*(cost['4B_O1_to_B0_output_ratio']-1):.2f}%、墙钟增加{100*(cost['4B_O1_to_B0_wall_ratio']-1):.2f}%。独立Thinking Token不可得，记录NA，不从联合输出猜算。

四个模型×条件单元的协议有效率均12/12，截断、到8192帽及空终答均0。4B最大联合输出7882 Token，距8192只余310，不能把本轮0截断推广为长度风险消失。实际缓存元数据完整保留，两模型各自B0/O1缓存计数合计同为8785/8622；缓存、运行时期、后台负载、轨迹长度与架构不同，不把6.56倍耗时全部归因于参数规模。

每5秒采样共{resource['overall']['samples']}点，owned服务进程树RSS采样最大{resource['overall']['owned_sum_rss_bytes']['sampled_max']/2**30:.2f} GiB，private bytes最大{resource['overall']['owned_sum_private_bytes']['sampled_max']/2**30:.2f} GiB；系统可用内存最小{resource['overall']['system_available_ram_bytes']['sampled_min']/2**30:.2f} GiB。所有采样字段均有观察，未观测进程数为0；RSS求和可能重复共享页，不是模型独占增量，也不是保证的真实峰值。旧1.7B无同口径内存采样，比较记NA，不能宣称4B内存为其某倍。

该机器能够闭合本轮24次，但时间成本较高且部分时段内存余量有限。支持有边界的串行开发，不支持据本轮直接承诺交互延迟、并发容量或大网格可行性。API费用为0，电费和整机功耗未测，不能称总体成本0。完整计数、分阶段耗时、逐题缓存与资源定义见[token_time_cache_report.md](token_time_cache_report.md)和[resource_summary.json](resource_summary.json)。

## 6. 工程门与研究决策

冻结门为O1相对B0净增至少3题，且无明显新增协议问题。本轮净增−1，数值门未过；协议门通过，但合取工程门仍未过。它不是统计显著性标准；本轮不调整门、不挑题、不改提示、不加seed或重复。

**模型选择：4B暂作小规模主要开发模型，有CPU预算约束，保留1.7B对照。增强路线：本轮Oracle没有积极工程信号，不直接晋级，不自动准备或启动真正两阶段实验。** Oracle只提供能力诊断，其成绩不是可部署增强算法的最终成绩。剩余错误具备研究空间不等于新方法已被验证。

解释限制包括12道已曝光开发题、共享规则族/模板、只覆盖适合非平凡切分的源结构、单共同seed/单重复、没有同seed波动估计；模型训练/修订/原生模板、架构和量化误差不受单因素控制；跨模型成本来自历史和当前两个时段。没有独立最终测试，没有普遍因果或创新结论。

本轮工作到报告为止。采集服务与执行授权已关闭，历史结果和失败回执保留，没有新增强方法、没有新增实验、没有恢复任何暂停队列，等待用户下一步确认。[机器可读研究决策](research_decision.json)与[最终校验](analysis_validation_receipt.json)另存。
'''
    write('experiment_report.md',overview)

    axis_titles=['规则理解/作用域','条件判断','变量与主体绑定','基础执行/中间状态维护','多规则组合/记账','数值执行','最终答案数值保真']
    axes=read(PLAN/'cross_model_analysis_plan_frozen.json')['errors']
    axis_table=table(['观察轴','1.7B B0','4B B0','1.7B O1','4B O1'],[
        [title,counts['1.7B']['B0'][axis],counts['4B']['B0'][axis],counts['1.7B']['O1'][axis],counts['4B']['O1'][axis]]
        for title,axis in zip(axis_titles,axes)])
    labellist=read(PLAN/'evaluation_plan_frozen.json')['errors']
    label_table=table(['原冻结标签（致命/贡献性）','1.7B B0','4B B0','1.7B O1','4B O1'],[
        [k,labels['1.7B']['fatal_or_contributing']['B0'][k],labels['4B']['fatal_or_contributing']['B0'][k],
         labels['1.7B']['fatal_or_contributing']['O1'][k],labels['4B']['fatal_or_contributing']['O1'][k]] for k in labellist])
    error=f'''# 错误机制与Oracle状态使用

全部24份4B响应完整审查（17对、7错），包括长Thinking和最终JSON。全部24份旧1.7B全文审查按冻结hash链接复用，未修改旧评分、旧笔记或旧报告。复核是LLM辅助，非独立人工。可见行为不是唯一认知根因；机制因果Unknown。原文段落位置见semantic_reviews24.jsonl，源规则与确定性claims也随行保留。

## 对齐口径

以下为“带该观察轴的响应数”，每格分母12，允许重叠，并包含非致命/已纠正过程观察。旧轴是从封存failure_loci确定性映射，未把旧标签重新写回，也未把未编码细节擅自视为无错。旧B0基础标签12份，但细分failure_loci只在其中8份显式命名基础执行轴，二者口径不同。不能把这张表当作互斥致命根因计数或独立人工再审。

{axis_table}

O1基础自生成能力一栏实质为NA_ORACLE_PROVIDED，表中基础轴0表示未编码对应执行错误，不能解释为自行推理正确率100%。1.7B的条件判断轴还含非致命重查，不将参数别名错直接称为比较运算符失败。4B没有已编码的条件判断错误，但反复试探性疑问仍保留在逐题记录，不能推论普遍理解条件。

原冻结标签的致命/贡献性计数如下，非致命标签不在此计入。这里的remaining_rule_trigger_or_dependency包含已表示却未执行的后续条款，不等同于条件判断错误。

{label_table}

## 配对机制

- 修复public_goods-g04：B0将结算补助3含入税基，O1使用1879/4、1875/4，对base征税后另加3，终答1897/6、631/2。阶段边界修复，非普通加法修复。
- 修复prisoners_dilemma-g06：B0合作条件正确，却将基础bonus移出base；O1给579/579后匹配基数正确，1737/2各自保留。基础执行及跨主体状态依赖得到局部修复，但轨迹仍猜测bonus的归属/分摊，不能称语义完全消除。
- 退化public_goods-g05：O1正确读1911/4、1947/4并算税，却将已含公共分配15/4再次入账，终答1297/4、1321/4。规则作用域与重复计账。
- 退化dictator-g06：O1为A算其他人B=0正确，为B却仍用0，未切换到A=616，少308。后续主体绑定失败，不是提供数值抄错。
- 退化auction-g02：O1准确判断A/C两接收者和池587/3，却声称C没有分配条款，漏公开输入R219并扩大R241局部“其余人不分配”，最终C=0。已判断条件但条款未执行；其587/3约293.333旁注是非致命数值错误，主符号计算仍正确。
- 双错dictator-g02：B0/O1基础561/5及接收者B都对，均给374/581/3而非374/192。O1还明确算出B税5/3，却只加返还不扣自身税，显示“表示中间量”和“入账执行”分离，不能仅以少一条规则名猜认知原因。

六道双对为trust-g04/g05、ultimatum-g02/g04、prisoners_dilemma-g05、auction-g03。它们提供基础转移、负税基、先补后税/先税后补、整体替代等正确执行对照。信任分数未丢分母，拍卖整体替代后未再扣bid；这些是比旧模型更好的轨迹证据，但4B Direct已正确，无Oracle额外净收益。

## 快照使用的严格区分

4B O1：12/12显式读对数值，字面快照误读0，整份完全忽略0；这些保守标签不涵盖作用域误解。终态重复基础项1份（公共物品g05），过程重复后纠正另1份（最后通牒g02）。后者实际列过−1+499/3−4，后来识别fee已含base，最终496/3正确。两者不能混为2份最终错误。没有已确认的错误上游重算改变提供状态；许多基础重查只是疑问。

1.7B保存记录也为12/12读对数值，却有3份终态重复基础项、2份非致命错误上游重算，并有主体、范围、后续记账及最终数值保真错误。4B的终态重复计账3→1是描述性机制改善；位置从旧trust/dictator/auction转为public_goods，另有新主体绑定退化和C分配遗漏，故不能由此断言总体Oracle净效益变好。

4B最终错误7份的主问题为B0基础/结算作用域2份、B0/O1持续漏自身税2份、O1公共分配重复1份、O1其他人绑定1份、O1漏C分配1份。这个按响应的描述性分组不替代原重叠标签；同一题两组可重复出现。没有终态错误主要来自比较运算符、普通算术或最终输出分母丢失。B0公共物品g05有已纠正的1911+12错误；正确终答不等于全程无数值错误。

净组合记账错误未降低：4B致命标签B0/O1各3，另有O1非致命过程组合1；2道旧错被修复同时出现其他错误。正确base消除了部分前置负担，仍不能保证规则全部执行、引用正确其他人或每笔款项落入正确主体。它支持研究局部瓶颈，不足以单因果定位。没有使用新模型给错误自动贴标签，没有独立人工复核声明。
'''
    write('error_mechanism_report.md',error)

    packet=['# 逐题配对审查包','\n全部24新响应对称全文审查，含17正确对照；旧24审查只读复用。LLM辅助，非独立人工。证据坐标为完整原始thinking/final Unicode字符的0起始半开区间，压缩查看仅合并逐字连续重复，不省略独有文本。']
    reviewix={(r['sample_id'],r['method']):r for r in reviews}
    for p in pairs:
        sid=p['sample_id'];packet.append(f"\n## {sid}：{pairnames[p['category']]}\n\n参考：{answer(p['expected_answer'])}；Oracle净增：{p['oracle_gain_4b']}。")
        for model in ('17b','4b'):
            packet.append(f"\n### {'旧1.7B（来源审查复用）' if model=='17b' else '本轮4B'}\n")
            for m in ('B0','O1'):
                cell=p[model][m]
                packet.append(f"\n**{m} {'正确' if cell['correct'] else '错误'}**；实际：{answer(cell['answer'])}。\n\n{cell['assessment']}\n")
                if model=='4b':
                    r=reviewix[sid,m]
                    packet.append(f"\n[原始响应](../raw/{r['job_id']}.json)，SHA256 `{r['raw_sha256']}`；快照：`{json.dumps(r['oracle_states'],ensure_ascii=False)}`；标签：`{r['label_severity']}`。\n")
                    for e in r['response_evidence']:
                        packet.append(f"\n- {e['section']}[{e['start']}:{e['end']}]：`{e['quote']}` —— {e['interpretation']}")
        public=reviewix[sid,'B0']['public_target']
        packet.append('\n### 适用公开规则（原文，非新增提示）\n')
        for rule in public['natural_language_rules']:
            packet.append(f"\n- {rule['rule_id']}：{rule['text']}")
    write('case_review_packet.md','\n'.join(packet))

    metrics=['input_tokens','cached_tokens','output_tokens','wall_seconds','prompt_seconds','decode_seconds','total_seconds','load_seconds','thinking_characters','final_characters']
    titles=['输入Token','缓存输入计数','联合输出Token','调用墙钟秒','Prompt处理秒','Decode秒','服务total_duration秒','模型加载秒','Thinking字符','Final字符']
    cells=[('1.7B B0',s17['B0']),('1.7B O1',s17['O1']),('4B B0',s4['B0']),('4B O1',s4['O1'])]
    totals=[]
    for title,key in zip(titles,metrics):
        totals.append([title]+[f"{s['metrics'][key]['total']:.3f}" if isinstance(s['metrics'][key]['total'],float) else s['metrics'][key]['total'] for _,s in cells])
    timings=[]
    for name,s in cells:
        m=s['metrics'];timings.append([name,f"{m['wall_seconds']['mean']:.2f}",f"{m['wall_seconds']['median']:.2f}",
            f"{m['output_tokens']['total']/m['decode_seconds']['total']:.2f}",f"{100*m['cached_tokens']['total']/m['input_tokens']['total']:.2f}%"])
    resource_table=table(['资源字段','采样最大GiB','采样最小GiB','观察/缺失'],[
        [k,f"{resource['overall'][k]['sampled_max']/2**30:.3f}",f"{resource['overall'][k]['sampled_min']/2**30:.3f}",
        f"{resource['overall'][k]['observed']}/{resource['overall'][k]['missing']}"]
        for k in ('owned_sum_rss_bytes','owned_sum_private_bytes','system_used_ram_bytes','system_available_ram_bytes')])
    performance=f'''# Token、耗时、缓存、协议和CPU资源

本轮4B为24次新生成，旧1.7B为保存24次结果，无重跑。全部实际响应与指标按原值保存，不用静态计数替代实际usage，静态输入与实际计数24/24吻合。独立Thinking Token两模型均NA；eval_count是Thinking与final联合输出。Thinking字符只是文本长度，不转写为Token估计。

## 四格总量

{table(['指标总量']+[name for name,_ in cells],totals)}

{table(['模型/条件','均墙钟秒','中位墙钟秒','聚合decode Token/秒','缓存计数/输入'],timings)}

服务total_duration、客户端墙钟、加载/Prompt/Decode为不同计时定义，不要求任意分项相加恰等于客户端墙钟。聚合decode速率是总联合输出/总Decode秒，不是每题速率平均，也不是独立Thinking吞吐。

4B总墙钟{cost['4B_total_wall_seconds']:.3f}秒，{cost['4B_total_wall_seconds']/3600:.3f}小时；1.7B为{cost['1.7B_total_wall_seconds']:.3f}秒、{cost['1.7B_total_wall_seconds']/3600:.3f}小时。总比{cost['total_wall_ratio']:.3f}，B0比{cost['per_method_wall_ratio']['B0']:.3f}、O1比{cost['per_method_wall_ratio']['O1']:.3f}；联合输出比{cost['output_token_ratio']:.3f}。4B O1相对B0输出和墙钟分别增加{100*(cost['4B_O1_to_B0_output_ratio']-1):.2f}%、{100*(cost['4B_O1_to_B0_wall_ratio']-1):.2f}%，准确率却净−1，未见本提示下的成本收益优势。

整体任务完成间隔约3.91小时，包含微小请求间隔；上述调用墙钟为逐次wall_seconds求和。此前历史4B代理情景预计2.273小时、压力3.409—4.545小时，本轮实际落在该压力区间；不据此将代理改写为实测预测保证。两模型非并发评测，背景负载、内存压力、缓存与轨迹长度变化保留。

## 缓存与预算

prompt_eval_cached_count四格均有12/12实际值，总B0=8785、O1=8622，两模型数值相同。只报告服务元数据，不假定cache清空、缓存状态相同或缓存为时间差唯一原因。运行顺序被冻结且整体6/6平衡；相邻题对有复用前缀，不能把缓存Token当额外训练信息或扣除后再称总输入变小。两模型keep_alive均省略，按服务默认执行。

最大输入1664、输出上限8192、固定上下文16384，静态预算还保留256余量；实际最大单请求输入+联合输出为{cost['actual_context_max_input_plus_output']}，未超过预算。最大输出{cost['max_output_tokens']}，剩余{8192-cost['max_output_tokens']} Token。四格协议均12/12、done_reason length=0、达到8192=0、空终答=0；数值合法但值错仍按内容错，不归协议无效。

## 5秒资源采样

{resource_table}

2802点全有指标，samples_with_unobserved_pids=0。RSS峰采样发生于public_goods-g05 B0，private bytes峰与它不必同一时刻。owned进程树包含本轮服务及其子进程；RSS求和可能重复共享页，不是物理独占增量。系统内存包含其他应用，不能用系统峰减起点作为模型用量。采样最大不是连续真实峰值或未来上限；缺失按NA，本轮未发生缺失。旧1.7B没有同口径采样，内存倍数NA。

现CPU能够完成这24次，但平均延迟约9.13/10.41分钟，系统可用内存采样最小约3.35GiB，需要对小规模后续工作限定预算。未测整机功耗、电费、热降频、分页量或其他应用影响，不能从采样反推其因果。API支出0元；电费Unknown。没有据本轮启动新增压力测试或并发实验。

逐题耗时/输入/联合输出/缓存/终止原因见[scored_rows24.csv](scored_rows24.csv)，完整分组metrics见[cost_comparison.json](cost_comparison.json)，逐任务资源峰及缺失数见[resource_summary.json](resource_summary.json)，原始采样见[resource_samples.jsonl](../resource_samples.jsonl)。
'''
    write('token_time_cache_report.md',performance)

    components={}
    for model,rows in (('1.7B',jl(old/'scored_rows24.jsonl')),('4B',jl(OUT/'scored_rows24.jsonl'))):
        components[model]={}
        for m in ('B0','O1'):
            xs=[r for r in rows if r['method']==m]
            total=sum(len(r['expected_answer']) for r in xs)
            correct=sum(Fraction(str(v))==Fraction(str(r['expected_answer'][p])) for r in xs for p,v in r['actual_answer'].items())
            components[model][m]=dict(exact_participants=correct,total_participants=total,accuracy=correct/total,
                secondary_only=True,participants_not_independent_questions=True)
    save('secondary_component_diagnostic.json',components)
    write('secondary_component_diagnostic.md','# 分主体次要诊断\n\n'+table(['模型','B0精确主体数','O1精确主体数'],[
        [model,f"{v['B0']['exact_participants']}/{v['B0']['total_participants']}",f"{v['O1']['exact_participants']}/{v['O1']['total_participants']}"] for model,v in components.items()])+
        '\n\n仅按精确主体数诊断，不替代完整参与者向量和协议均正确的整题指标；28个主体不是28道独立题。旧分值未改。')
