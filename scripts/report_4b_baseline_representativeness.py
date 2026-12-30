"""Write offline research reports and a disabled baseline proposal; no runner."""
import json, statistics
from collections import Counter,defaultdict
from pathlib import Path
from analyze_4b_baseline_representativeness import ROOT,OUT,read,jl,sha,dg,structural,save,lines
def md(n,s): (OUT/n).write_text(s.strip()+'\n','utf-8')
def tab(h,rows):
    def f(x):return str(x).replace('|','\\|').replace('\n',' ')
    return '\n'.join(['| '+' | '.join(h)+' |','| '+' | '.join(['---']*len(h))+' |']+['| '+' | '.join(map(f,r))+' |' for r in rows])
def fmt(r):return f"{r['correct']}/{r['n_responses']} ({100*r['correct']/r['n_responses']:.2f}%)"
def main():
    assert not (OUT/'analysis_seal.json').exists()
    rs=jl(str((OUT/'inventory.jsonl').relative_to(ROOT))); stats=jl(str((OUT/'stratified_statistics.jsonl').relative_to(ROOT)))
    dist=read(str((OUT/'structure_distributions.json').relative_to(ROOT)))
    pairs=jl(str((OUT/'same_panel_two_runs12.jsonl').relative_to(ROOT)))
    src=read(str((OUT/'sources.json').relative_to(ROOT)))
    games=sorted({r['game'] for r in rs}); panels=sorted({r['panel'] for r in rs})
    duplicate=[dict(cache_identity=k,records=[dict(panel=r['panel'],sample_id=r['sample_id'],raw=r['raw_path']) for r in rs if r['cache_identity']==k]) for k,n in Counter(r['cache_identity'] for r in rs).items() if n>1]
    lines('direct_cache_duplicates6.jsonl',duplicate)
    reportstats=[]
    for s in stats:
        if s['stratum']=='ALL':reportstats.append([s['panel'],s['task'],fmt(s),s['unique_ids'],f"{s['protocol_valid']}/{s['n_responses']}",round(s['wall_mean'],2),round(s['wall_total']/3600,3)])
    game_rows=[]
    for s in stats:
        if s['stratum']=='game':game_rows.append([s['panel'],s['task'],s['value'],fmt(s),f"{s['protocol_valid']}/{s['n_responses']}",round(s['wall_mean'],2)])
    struct_rows=[]
    for s in stats:
        if s['stratum'] not in ['ALL','game']:struct_rows.append([s['panel'],s['task'],s['stratum'],s['value'],fmt(s),round(s['wall_mean'],2)])
    md('historical_baseline_inventory.md',f'''# 全部已完成4B Direct + Thinking：分面板清单

本轮从实际raw payload发现340条4B Thinking逻辑响应（原316加贡献实验24），纳入Direct/direct、E1、B0、D0四类120条逻辑记录；114个缓存身份、102个题ID。T3为60条逻辑记录但仅42个不同题ID，不能称60题或把两次近期12题当24题。六组screening/E1复用同一cache、相同payload/response；另有12题跨运行复测。旧报告提到的14组重复包含非Direct条件，本轮Direct集合中为6组。详见inventory.jsonl及direct_cache_duplicates6.jsonl。

T1=identification，T2=single，T3=combined。额外condition/subject/binding不并入T1/T2。E1确为自然语言Direct而非给IR；E2转换、E4 Oracle、Stepwise及所有增强/Non-Thinking均不并入本报告基线。各面板原end_to_end_correct主评分只读复用，未修改旧成绩；此处各纳入记录semantic_correct与end_to_end_correct一致，协议均有效。

{tab(['面板','任务','正确/响应n','不同题ID','协议有效','请求均秒','合计小时'],reportstats)}

## 六博弈 × 各面板 × 各任务

{tab(['面板','任务','博弈','正确/n','协议有效','均秒'],game_rows)}

## 公开结构与复杂度分层

下表为输入结构分层，非按错误定义难度。families标签可重叠，不可相加；T1/T2以全题背景结构分层，不代表目标规则必要依赖深度。depth为阶段代理，非完整语义DAG证明，定义见structure_and_representativeness.md。

{tab(['面板','任务','分层轴','层','正确/n','均秒'],struct_rows)}

## 身份、配置、缓存和范围

120条实际model_digest均359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7，对应Qwen3-4B-Thinking-2507、Q4_K_M。固定Ollama0.40.22历史身份见旧qwen3_4b_bottleneck_review_v1/evidence_index.md及两批runtime_preflight。自然语言Direct共同think=true、temperature0.6/top_p0.95/top_k20/min_p0/seed20261216，ctx16384、输出8192、CPU8/GPU0。旧screening/E1及新D0显式keep_alive30m，Oracle B0未设置。不同任务schema、题面、提示措辞、运行时段/缓存与负载不能忽略，故不跨面板合成准确率或统一均时。

raw SHA、messages/format/options/keep_alive均逐条保存在inventory.jsonl。120记录全无length截断，协议120/120只是这组Direct的结果，不推广到其他提示。旧成本的缓存复用条目沿用原缓存调用记录耗时，非新增E1运行的实测独立成本。新贡献实验两道数小时采样空档在C1，不在本轮Direct D0，不能将C1的9.209小时当Direct预算。

当前只确认已发现raw覆盖的完成数据，未完成/无响应、付费未运行或标签:model而think=false者不补入分母。扫描用actual payload及完成response，目录或历史摘要不自动增加样本。full415从未有本模型完整覆盖，不能由这些小面板汇总推出总体成绩。''')
    metrics=['rule_count','conditional_clause_count','branch_marker_count','named_intermediate_count','dependency_stage_depth_proxy']
    compare=[]
    for k in metrics:
        compare.append([k]+[f"{dist[p]['metrics'][k]['mean']:.2f} / {dist[p]['metrics'][k]['median']} / {dist[p]['metrics'][k]['min']}—{dist[p]['metrics'][k]['max']}" for p in ['recent12','same_source48','development64','full415']])
    md('structure_and_representativeness.md',f'''# 近期12题与公开总体结构对照

比较对象分开：benchmark_v1全2419题中的415道T3（含开发64、其余不同测试split），原开发376中的64道T3，同来源structure_retrieval扩展面板48道T3，以及近期12题。扩展48和近期12不是benchmark415的同ID子集；新模板ID是srdev编号，不能用12/60直接称覆盖率。只比较同一公开指标/操作家族。读取全415公开题面不读取其私有Gold、未改数据集或heldout划分；本轮报告已接触公开测试结构，需登记曝光。

## 分析前固定的公开指标

仅用规则原文、参与者、状态与可见模板元数据，不读模型答对/错或参考来定义复杂度。feature脚本structural函数为完整可复核定义。

- 规则数量：natural_language_rules条数。
- 条件条款数：含仅当/若/否则/同价/未胜出/当…时/如果之一的规则条数；branch_marker_count为这些词法标记次数。二者是条件负担代理，不是精确互斥分支数；嵌套、等价改写及重复覆盖条件可能多算/漏算，不能称枚举所有真实分支路径。
- 中间量：公开出现的base_A/B/C、winner、pool、recipient_count、levy_pool命名集合数（ASCII边界避免中文相邻漏检）；省略别名的结构可能漏检，不当作所有变量总数。
- 依赖阶段深度代理D=1+I(pool或winner)+I(明确base固定快照定义)+I(再分配/匹配/税补顺序/整体替换)+2I(再分配)。对应基础直接贡献、helper、base及后续依赖阶段，不依据文本排列，不将helper本身记收益；全局替换对原项的回指不制造循环。D不是逐条真实规则DAG最长路径，精确语义依赖深度仍未全量人工验证，记Unknown；不给出伪精确深度结论。
- 跨主体代理：其他主体匹配、税池再分配，或原文跨主体pool/竞价/转入/返还引用。作用主体自身不等于依赖来源主体；该词法投影也非完备语义检测。
- 简单：无后续链/替换且D=1；中等：helper或局部/整体替换、尚不满足复杂；复杂：再分配/税补顺序/其他主体匹配或D≥4。此为结算复杂度分层，不代表实测模型难度，不能用高准确率倒改层级。

{tab(['均值 / 中位 / 范围','近期12','同源48','原开发64','全T3 415'],compare)}

{tab(['面板','n','简单/中等/复杂','跨主体代理','模板ID数','原文契约数'],[(p,d['n'], '/'.join(str(d['tier'].get(t,0)) for t in ['简单','中等','复杂']),f"{d['cross']}/{d['n']}",d['templates'],d['contracts']) for p,d in dist.items()])}

{tab(['公开操作家族（可重叠）','近期12','同源48','原开发64','全415'],[(f,*(dist[p]['families'].get(f,0) for p in ['recent12','same_source48','development64','full415'])) for f in sorted({f for d in dist.values() for f in d['families']})])}

## 代表性判断

近期规则均12.67条、高于全415的10.59条；D代理均3.83高于2.73，中间量均3高于2.06，全部12题落入复杂层。不能据公开结构称这12题相对容易。条件条款均5.25与全415的5.21接近，最大标记18低于总体22，说明也没有覆盖每个轴的极端。六博弈各2的广度合理，但每博弈两个模板及四种结算家族不能代表全60个模板/72种原文契约；近期无简单/中等层、无局部替换家族，其他未选基础/成本/条件组合仍很多。

Oracle资格先排除了快照等于完整答案、无实质调整、全主体常数保底等，再从21道适用题选择12。因此它是适用性筛选样本，既非随机、也非“专选历史错题”。结构更长或更深不保证实际更难；近期数字规模、分支状态、措辞和自纠机会不同，不能单因规则数断言它应低分。

91.67%只描述近期一次Direct运行，不能代表总体415道T3准确率。现有历史T3面板75%—95.83%都不是总体随机估计，不能把区间端点作为置信区间或混合成总体准确率。总体是否更容易/更困难、是否还有足够可修复错误，均需补充覆盖而非仅由当前12题决定。

## 同面板9/12与11/12

12道相同题：旧错新对2（PG-g04、PD-g06），旧对新错0、双对9、双错1（dictator-g02），答案正确性一致10/12=83.33%，差+16.67个百分点，观察范围75%—91.67%。24响应仍只有12道题。messages、format、model digest、seed/options逐题相同，但所有payload均有keep_alive未设置→30m差异；运行日期、缓存/加载与环境不同。因此不是严格同payload受控重复，也不能把差异归给keep_alive或纯采样噪声。

两次单seed各一次无法估计同seed方差、稳定性或波动分布；不能把两点的样本标准差当可靠运行噪声，更不能称模型能力上升16.67pp。描述性24响应合计20/24若提及也只是每题两轮平均83.33%，不是24道独立题，本报告不以此替代主要面板成绩。逐题核对见same_panel_two_runs12.jsonl。''')
    proposal=propose()
    roles(proposal,stats)
    md('README.md','''# Qwen3-4B基线代表性与模型选择：离线完成

入口：[综合报告及五问结论](model_selection_report.md)。

- [所有历史Direct基线、六博弈和结构分层](historical_baseline_inventory.md)
- [近期12题代表性、公开复杂度定义与运行差异](structure_and_representativeness.md)
- [24道分层补充基线方案，仅提案不执行](supplemental_baseline_proposal.md)
- inventory.jsonl、stratified_statistics.jsonl、public_structure_features.jsonl、structure_distributions.json：完整可核查数据。
- direct_cache_duplicates6.jsonl、same_panel_two_runs12.jsonl：缓存与运行重复。
- proposed_selection24.jsonl：公开题ID及来源，不含Gold或可执行payload。
- preservation_before/after.json、analysis_seal.json：旧结果保全及交付核验。

新增模型/服务/网络0；T2及旧队列仍暂停。未重新评分旧响应、未改任何实验结果，未构建新题或启动模型。全部复杂度是公开文本代理、非认知根因；非独立人工语义验证。完成后停止，等待确认。''')
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    state='''# qwen3_4b_baseline_representativeness_v1 OFFLINE COMPLETE / PROPOSAL24 DISABLED / STOP

入口results/qwen3_4b_baseline_representativeness_v1/model_selection_report.md。全Direct Thinking120逻辑记录/114缓存身份/102题ID；T3为42不同ID，不合并面板。T1=8/12、T2=9/12，T3旧筛选10/12、E1=23/24、旧B0=9/12、新D0=11/12；6组Direct缓存复用。近期12非容易随机样本：规则均12.67对全415均10.59，全部复杂结算层但仅4家族；91.67%不代表总体。两轮正确性改变2/12，keep_alive不同，不能估同seed方差。4B保留有条件主要开发候选/强模型参考，1.7B低成本对照；当前优先调整评价覆盖与基线测量，暂停再调贡献提示。提议24道T3六游戏各4、简单/中等/复杂各8，优先未记录响应，部分测试来源需未来执行前明确作为开发曝光；仅题ID方案，无payload/执行器/授权，不立即运行。新增模型/网络/服务0，旧结果hash保全，T2及历史队列仍暂停，等待确认。

---

'''
    for n in ['AGENTS.md','docs/DECISIONS.md','docs/EXPERIMENT_LOG.md','docs/PROJECT_STATE.md']:
        p=ROOT/n;old=p.read_bytes();(archive/p.name).write_bytes(old);p.write_bytes(state.encode()+old)
    protected=read(str((OUT/'preservation_before.json').relative_to(ROOT)))
    changed=[p for p,h in protected.items() if sha(ROOT/p)!=h];assert not changed,changed
    assert len(proposal)==24 and Counter(x['game'] for x in proposal)==Counter({g:4 for g in games})
    assert Counter(x['tier'] for x in proposal)==Counter({'简单':8,'中等':8,'复杂':8})
    save('validation_receipt.json',dict(protected=len(protected),changed=changed,records=120,cache_identities=114,
        unique_questions=102,T3_unique_questions=42,all_direct_raw_mapped=True,
        proposal24=True,proposal_has_no_scores_or_gold=True,model_calls=0,services=0,network=0,T2_paused=True,
        public_feature_limit='stage projection and lexical conditions, not exact semantic DAG/branch enumeration'))
    save('analysis_seal.json',dict(files={p.relative_to(OUT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file()},
        sources={s:sha(ROOT/s) for s in ['scripts/analyze_4b_baseline_representativeness.py','scripts/report_4b_baseline_representativeness.py',
        'AGENTS.md','docs/DECISIONS.md','docs/EXPERIMENT_LOG.md','docs/PROJECT_STATE.md']},execution_authorized=False))
    print(json.dumps(dict(proposal=proposal,validation=read(str((OUT/'validation_receipt.json').relative_to(ROOT)))),ensure_ascii=False,indent=2))

def propose():
    allpub=jl('data/benchmark_v1/samples.jsonl');dev={x['sample_id'] for x in jl('data/benchmark_v1/development.jsonl')}
    exposed_ids=set();exposed_fp=set()
    for p in (ROOT/'results').rglob('*.json'):
        if OUT in p.parents or 'raw' not in p.parts:continue
        try:r=json.loads(p.read_text('utf-8-sig'))
        except (ValueError,UnicodeError):continue
        if not isinstance(r,dict) or not r.get('response'):continue
        sid=r.get('sample_id') or r.get('instance_id')
        if sid: exposed_ids.add(sid);exposed_ids.add(sid.removesuffix('-combined'))
        payload=r.get('payload',r.get('request',{}))
        if not isinstance(payload,dict):continue
        try:x=json.loads(payload['messages'][-1]['content'])
        except (ValueError,KeyError,IndexError,TypeError):continue
        if isinstance(x,dict) and 'natural_language_rules' in x and 'game_state' in x:
            x['game_type']='unused';exposed_fp.add(structural(x)['public_instance_sha256'])
    quotas={'auction':[0,2,2],'public_goods':[0,2,2],'dictator':[2,1,1],
        'prisoners_dilemma':[2,1,1],'trust':[2,1,1],'ultimatum':[2,1,1]}
    chosen=[];usedcontracts=set()
    for g,qs in quotas.items():
        for tier,n in zip(['简单','中等','复杂'],qs):
            cs=[]
            for x in allpub:
                if x['task_type']!='combined' or x['game_type']!=g:continue
                f=structural(x)
                if f['tier']!=tier:continue
                exposed=x['sample_id'] in exposed_ids or x['sample_id'].removesuffix('-combined') in exposed_ids or f['public_instance_sha256'] in exposed_fp
                cs.append((exposed,x['sample_id'] not in dev,dg('baseline-20261227:'+x['sample_id']),x,f))
            for exposed,nondev,rank,x,f in sorted(cs,key=lambda z:z[:3]):
                if n==0:break
                if f['public_contract_sha256'] in usedcontracts:continue
                usedcontracts.add(f['public_contract_sha256']);n-=1
                chosen.append(dict(sample_id=x['sample_id'],game=g,tier=tier,source='data/benchmark_v1/samples.jsonl',
                    original_split=x.get('split'),in_original_development=not nondev,
                    prior_recorded_response_or_exact_public_instance=exposed,public_features=f))
            assert n==0,(g,tier,n)
    lines('proposed_selection24.jsonl',chosen)
    save('proposal_status.json',dict(status='PROPOSAL_ONLY_NOT_EXECUTABLE',execution_authorized=False,enabled=False,
        model='Qwen3-4B-Thinking-2507 Q4_K_M',calls=24,method='Direct + Thinking only',
        T2_authorized=False,has_payloads=False,has_runner=False,has_gold=False,
        selection_reads_scores=False,model_calls=0))
    md('supplemental_baseline_proposal.md',f'''# 一次24道T3分层Direct基线提案（未执行）

建议有必要补充一次基线画像。仅4B Direct + Thinking，24题各一次、一个固定seed，不加增强组、不做旧12重跑；本轮只保存公开题ID提案及禁用状态，没有payload、执行器、服务或运行授权。T2继续暂停。

## 选择规则与来源限制

使用现有benchmark_v1公开415道T3，不新增/改写题目。六游戏各4，简单/中等/复杂各8。auction及public_goods在本公开定义下无简单层，给中等2+复杂2；其余游戏简单2+中等1+复杂1，不强造不存在的游戏×难度单元。以本报告固定结构函数分层；先优先未发现任何模型完成raw或同公开规则+状态响应的实例，再优先原开发64，最后固定SHA256排序（baseline-20261227:sample_id）；逐契约去重以扩大模板范围。全程选题不读Gold、历史正确率或Thinking质量。

候选中已有响应标记{sum(x['prior_recorded_response_or_exact_public_instance'] for x in chosen)}/24，原开发来源{sum(x['in_original_development'] for x in chosen)}/24。未发现响应≠从未作过示例/文档审阅；不保证预训练或全部历史曝光为0。候选之外的其他任务或共享族也可能曝光，不能称全新独立测试。

原开发64没有覆盖每游戏的复杂结算，故部分提案来自原非development split。**若未来批准使用，须明确把这些具体题ID作为开发诊断曝光，未来最终独立测试排除它们及必要同组近重复；本轮只标注原split、不修改原数据或正式清单，也不读取这些题的私有Gold。** 这是请求审阅的明确取舍，不擅自挪用最终测试。若不接受，应保留方案暂停；不能默默以现有已曝光48题替代并称独立。

{tab(['题ID','游戏','层','原split','原开发','发现响应/精确实例'],[(x['sample_id'],x['game'],x['tier'],x['original_split'],x['in_original_development'],x['prior_recorded_response_or_exact_public_instance']) for x in chosen])}

## 统一配置与运行约束（未来另行确认）

沿用最近新D0系统提示、原answer schema/score_one；同digest359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7、Ollama0.40.22、Q4_K_M，think=true、temperature0.6/top_p0.95/top_k20/min_p0、seed20261216、CPU8/GPU0、ctx16384/输出8192、keep_alive30m。最终答案只用原final通道精确映射，不从Thinking修答案。未来就绪步骤才生成并审查payload、校验身份与输入预算、核验封存参考；本轮未冒充已就绪。

每题1次，24次上限，无生成warmup/重试/重放，故障即停；六游戏轮转、每层交错，实际顺序必须未来payload冻结前确定并供审阅，不沿用任何历史队列。完成后关闭服务/执行授权，等待用户反馈及分析指令，不自动追加。采集Token/缓存、墙钟/加载/prompt/decode、done_reason、空终答、协议有效、资源及系统休眠/采样空档；8192到帽单列。此24次不估计运行方差。

## 成本代理与模型选择标准

4B旧E1均303.19秒、旧T3筛选340.88秒、旧B0 547.83秒、新D0 490.10秒：24次约2.02—3.65小时历史面板情景；以最近D0代理3.27小时，1.5—2倍压力约4.90—6.53小时。不是预测区间或完成保证，复杂题/8192预算、缓存、机器负载及休眠均可能延长。API0元，功耗、电费、CPU活跃时长Unknown。不要用C1长空档成本或1.7B的便宜均时承诺新4B时间。

主输出：24题整题精确正确率、六游戏各4、三层各8、正确数/错误数、协议/到帽/空答及实际成本；整体24是人为平衡开发分布，不代表总体415随机样本。可按公开全415分层权重给描述性标准化，但选题有曝光/模板优先且非随机，不能当无偏总体估计或显著性证据。

预先决策区间仅为开发工程筛查：若整体8—20/24且复杂层至少2/8剩余错误、协议/预算可控、主要错误有可干预证据，可继续把4B当主开发候选；≥22/24或复杂层≤1错则该面板天花板明显，4B优先作强模型参考，先检查未覆盖结构而非直接切回1.7B；≤7/24或大量输出失败则先诊断基础/预算地板。21/24等边界或错误集中单模板均记证据不足，不按结果补题。成本按实际测量和用户CPU预算共同决定；不因达到计数区间就断言方法可增强。

1.7B历史同复杂12题0/12，不能自动作为“更有空间”替代。该24题只比较4B结构画像，不能提供这24题新的跨模型配对证据，也不批准1.7B调用。''')
    return chosen

def roles(chosen,stats):
    md('model_selection_report.md','''# 4B基线代表性与模型选择结论

**91.67%不能代表4B总体T3准确率；近期12题也不能按公开结构称为偏容易。建议暂保留4B为有条件的主要增强开发候选，先补基线覆盖再决定是否继续投入增强；1.7B继续作低成本对照。当前优先调整评价覆盖和基线测量，暂停继续微调贡献表提示。**

## 1. 最近91.67%是否有代表性？

没有足够代表性。4B Direct + Thinking历史：旧筛选T1 8/12（66.67%）、T2 9/12（75%）、T3 10/12（83.33%）；旧E1自然语言Direct T3 23/24（95.83%）；近期同一T3面板两轮9/12与11/12。均是小开发面板，不跨面板混合准确率。120条Direct逻辑记录只有114缓存身份/102题ID，其中T3只有42不同题ID，不是60独立T3。E1与旧筛选重用6条相同缓存响应，不能从23/24追加出24独立证据。

公开全数据为2419题、415道T3/60模板；原开发376含64 T3且公共物品/信任各20、其余各6，原开发本身也不是游戏均衡的总体随机样本。最近12题来自另一48题结构扩展面板，六游戏各2、Oracle适用性筛选。其规则均12.67对全T3 10.59，命名中间量均3对2.06、阶段深度代理3.83对2.73；全部为复杂结算层，不支持“太简单才高分”。但近期缺少简单/中等、局部替换及更多分支/模板，条件负担也不覆盖总体极端，不能因此说它充分代表全部复杂规则。

详细[公开结构报告](structure_and_representativeness.md)区分条件词法代理与真实分支枚举、阶段投影与精确语义DAG。后两者未全量独立语义验证，不能伪称完整精确依赖深度已知。高结构复杂度也不等于模型实测难度。

同面板两轮仅2题从错到对、无反向变化，一致10/12；净+16.67pp。messages/format/seed/options/digest相同，但keep_alive与运行时段/缓存不同。两轮各一次不能估计同seed方差或一般波动分布，不能把9→11当能力进步，也不能用24响应当24题构造置信结论。

## 2. 整个数据集上是否仍有足够增强空间？

**总体证据不足；存在残余瓶颈已确认，但足够数量的可干预错误未确认。** 旧筛选T3仅2错，E1仅1错；旧复杂12题3错，新一轮1错。复杂层旧筛选/E1各1/2正确，样本小且有同题重叠，不形成复杂层50%的总体估计；近期复杂层又9/12或11/12，不能把复杂层合并后称统一难度准确率。

规则理解仍有列明资源/净收益口径差异；主体引用/编号绑定、基础/结算快照、helper与实际扣税区分、已表示金额漏汇总均有保存证据。dictator-g02两轮Direct都遗漏B自身税，具有跨运行复现的局部问题；PG-g04税补边界、PD-g06基础奖励入base在第二轮自行正确，说明错误并非稳定固定能力缺口。正确轨迹中也有已自纠的主体/算术偏差，不能全部计为可新增修复题。

贡献表D0 11/12→C1 10/12（修复1、退化2），Oracle B0 9/12→O1 8/12（修复2、退化3），均净−1。可见推理辅助也可能破坏正确能力；错误存在不等于任何增强有效。新C1一份已算对但截断空final，不能把所有失败都归语义根因。T1/T2还有4/12与3/12错误，但这是不同任务，不能补充成T3增强空间。原T2补充24仍暂停。

## 3. 是否建议4B作为主要增强开发模型？

建议**有条件保留，尚不确认为唯一主模型**。优点：同题比较有可运行、可读的正确轨迹，协议稳定且复杂任务未全面地板；缺点：若多数面板已≥90%，少量错误与退化使提示筛查信号弱，CPU每题约5—9分钟，小批迭代代价高。不得只因4B更强而选，也不能仅因新12题91.67%放弃。

先提交[24道分层Direct补充提案](supplemental_baseline_proposal.md)：六游戏各4、简单/中等/复杂各8，已有公开题不造新题，优先未发现任何模型完成响应的实例。部分来自原非开发split，需未来明确作为开发曝光、从独立最终验证排除；当前只提案，不读私有Gold、不改正式清单、不生成执行payload、不运行。估计24次约2.02—3.65小时历史情景，最近D0代理3.27小时，压力4.90—6.53小时，非时间保证。

如果该覆盖下4B仍接近饱和，应将其转为强模型参考，并检查未覆盖规则结构或验证任务设计；不能为制造提升按历史错题定评价集。若仍有分散且可复核的复杂残余错误、无严重输出地板，可继续以4B小规模验证单一针对干预，并严格保留正确题退化指标。

## 4. 1.7B和4B各自承担什么角色？

| 角色 | 建议 | 同题实际依据与限制 |
| --- | --- | --- |
| 主要增强开发模型 | 4B有条件候选，待覆盖诊断 | 旧Direct T3 10/12对1.7B 4/12，旧T2 9/12对6/12；复杂12题4B 9/12对1.7B 0/12，存在可读正确对照；但高基线/CPU成本可能削弱方法筛查 |
| 低成本对照 | 1.7B保留 | 旧T3均337秒对4B340.88秒，旧T2 25.07对197.11秒；复杂面板24次含Oracle总0.596小时对4B3.909小时。便宜不是每个任务都成立，1.7B旧T3长尾明显；不能只看总体均时 |
| 强模型参考基线 | 当前候选内4B | 用于检验1.7B瓶颈是否随基础能力缓解、增强是否保护正确能力；“强”仅相对本地1.7B，不是外部SOTA或独立能力排名 |

1.7B旧自然语言E1为10/24对4B23/24；同复杂B0/O1两侧都0/12，Oracle也未拉出地板。此前多增强路线未稳定提升，不能因其错误更多便认定更适合研究。旧筛选主体识别1.7B12/12反而高于4B10/12，能力并非所有子任务单调。历史同题payload去model精确配对见旧bottleneck_review/cross_model_pairs168.jsonl及cross_model_decoupling_pairs72.jsonl，原分析只读复用；本轮不新增跨模型调用。

4B实际Thinking2507与1.7B原Qwen3修订、训练、原生模板及量化误差同时变化，不能把差异全归参数规模。24题提案只有4B，不能外推该新面板1.7B成绩。

## 5. 当前更需调整模型、任务难度还是增强方法？

优先调整**评价结构覆盖与基线测量**，不是立即换模型或人为加难。具体是保留简单/中等/复杂和正确对照，不再只用Oracle适用12题作普遍筛查；先看每层错误数量、输出失败与CPU成本，再决定4B主开发/强参考角色。难度由公开结构决定，不能用模型答错定义，也不要求复杂层必定低分。

同时暂停继续试贡献表/Oracle本版：两项均净−1，提示加长/复核可能引入输出风险，尚无值得扩大现版的证据。下一种干预若提出，应针对稳定的具体范围/汇总问题并控制退化，不能只是把既有方法再跑一遍。当前没有证据要求马上换回1.7B，亦没有证据支持立即扩大4B增强队列。

## 交付与停止状态

完整分面板/六游戏/层级/协议/时间数据见[历史基线清单](historical_baseline_inventory.md)；raw/配置与缓存身份见inventory.jsonl，所有公开指标逐题表见public_structure_features.jsonl。保护结果/data/configs字节哈希，日志更新前归档，所有旧评分/原结果保持。新报告是离线复核，复用既有逐题证据，不冒充新独立人工或全415份推理全文审查。

新增模型调用0、网络0、服务0；没有重跑、扩数据、恢复T2/旧队列或启动新提案。完成后停止，等待用户确认。''')
if __name__=='__main__':main()
