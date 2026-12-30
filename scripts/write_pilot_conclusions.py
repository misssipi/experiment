"""Answer the user's 13 close-out questions from saved artifacts only."""
from collections import Counter
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results/phase1_pilot_v04';D=ROOT/'docs';RAW=ROOT/'results/phase1_pilot_v04_raw'
def load(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    strict=load(R/'summary.json');content=load(R/'posthoc_content_sensitivity.json');cost=load(R/'cost_by_method.json')
    with sqlite3.connect(RAW/'calls.sqlite3') as db:attempts=db.execute('SELECT id,cachekey,status,reserved,charged FROM calls WHERE phase=?',('phase1_pilot',)).fetchall()
    keys={}
    for i,key,status,reserved,charged in attempts:
        if status=='success':keys[key]=load(RAW/f'attempt-{i}.json')['prompt_version']
    for m in cost:
        selected=[r for r in attempts if keys.get(r[1],'').endswith('-'+m)]
        cost[m].update(network_attempts=len(selected),successful_responses=sum(r[2]=='success' for r in selected),unknown_failed_attempts=sum(r[2]!='success' for r in selected),
                       conservative_cost_including_failed_reservations_cny=str(sum((Decimal(r[4] if r[4] is not None else r[3]) for r in selected),Decimal(0))))
    (R/'cost_by_method.json').write_text(json.dumps(cost,indent=2),encoding='utf-8')
    strict['cost']=cost;(R/'summary.json').write_text(json.dumps(strict,ensure_ascii=False,indent=2),encoding='utf-8')
    baseline=load(ROOT/'results/phase1_v04_audit/shortcuts_pilot_v04.json');prior={r['sample_id']:r['correct'] for r in baseline['first_seed_details']['majority']['per_sample']}
    prior_comparisons={}
    task_pairs={}
    for m in cost:
        scores=load(R/(m+'_posthoc_content_scores.json'))['rows'];ids=[r for r in scores if r['task_type']=='identification']
        cells=Counter((prior[r['sample_id']],r['correct']) for r in ids)
        prior_comparisons[m]=dict(both_correct=cells[True,True],model_only=cells[False,True],majority_only=cells[True,False],both_wrong=cells[False,False])
        single={r['group_id']:r['correct'] for r in scores if r['task_type']=='single'};combined={r['group_id']:r['correct'] for r in scores if r['task_type']=='combined'}
        pairs=Counter((single[g],combined[g]) for g in single)
        task_pairs[m]=dict(both_correct=pairs[True,True],single_only=pairs[True,False],combined_only=pairs[False,True],both_wrong=pairs[False,False],
                           caveat='Same-state pairs, but single component vs multi-participant vector remain confounded in output width and operation count.')
    (R/'majority_paired_sensitivity.json').write_text(json.dumps(prior_comparisons,indent=2),encoding='utf-8')
    (R/'single_combined_pairs_sensitivity.json').write_text(json.dumps(task_pairs,indent=2),encoding='utf-8')
    findings='''# 本轮13项问题的证据化回答

这是单Qwen开发预实验收尾，不是任务书1—4全部完成。重要缺陷：现场只检查外层JSON，未及时发现持续的answer内层标量/对象不一致。已补监测代码和56项测试，但未追加真实调用验证。Strict与事后诊断分开，原数据、Gold和144响应不改。

|问题|当前回答与边界|
|---|---|
|1 All Rules的58.33%来自什么？|集合EM=35/60；复合规则块、固定目标A、平均79.72%候选为正，35题全正。不是58.33% F1；原宏F1=86.39%。|
|2 整改后还有捷径吗？|有。v0.4全选EM0/108，但OOF Majority=58.33%，本轮T1校准先验13/18=72.22%。范围/无条件条目仍可记忆。All Rules失效不足以证明无捷径。|
|3 18模板有多少独立结构？|统一粒度下完整规则AST签名18、未内联记账式17；v0.3条件集合8/v0.4为10；精确数据DAG非同构类12；跨人行动影响图4。函数语义独立类数未证明，不能把18模板叫18种独立经济机制。|
|4 Qwen核心任务真实表现？|Strict Direct：识别5/18、单项6/18、组合4/18、条件0/18；Steps：15/18、0/18、17/18、0/18。零分大部分由Schema导致。事后内容诊断Direct：6/18、13/18、4/18、13/18；Steps：16/18、17/18、17/18、18/18。事后分不替换主分。|
|5 两提示有稳定差异吗？|本次配对差异明显：strict +17/72，模板CI[0.1389,0.3333]；事后内容 +32/72，CI[0.3194,0.5694]。但仅一轮/一个模型/18相关模板且协议失败，不能称跨运行稳定优势。Steps成功响应原价估算约为Direct的3.07倍（非账单）。|
|6 哪些过于简单？|事后Steps条件18/18、单项/组合各17/18，已有天花板迹象；经典静态账目识别易被先验处理。不能据strict条件0分称其困难，也不单因高分删除易例。|
|7 哪些有研究价值？|主体范围与条件适用的区分、输入字段/参数绑定、同文本触发反转、非默认分配/支付和更深但合理的组合。已观察证据支持进一步诊断，不证明CGPR或任一增强算法必要。|
|8 什么复杂度能解释差异？|当前仅描述性分层。深度仅2/3、人数与拍卖绑定，规则数与任务/游戏混杂；尚无独立解释力或因果结论。需要固定输出宽度/数字/语义骨架的控制对。|
|9 真错集中哪里？|Strict97错中69为Schema/协议；事后内容40错：Direct36（12识别、5条件、5单项、14组合），直接数字因果多为K；Steps4中可见主体绑定、P/R数值绑定、bid/value字段绑定及零项背景敏感例。无独立人工裁决。|
|10 还需哪些模板？|费用前/后倍率、资格集分母、有限资金再分配、上限/阶梯、覆盖/互斥优先级、多阶段余额等；先审24—36候选，60—120仅后续质量目标，不制造参数/同图假模板。|
|11 正式集如何划分？|按语义族/简化公式/结构/组合隔离，再到group；同状态各任务/改写同组。当前18模板和72题全属已用开发，不改名为未见OOD。ID可明示共享模板；组合/结构OOD需真正留出族。正式集不立即冻结。|
|12 任务书1—4分别缺什么？|1系统检索及近邻代码/数据深审；2更多结构/控制对/改写与独立审核、正式数据；3通过真实协议门、独立标签复核和正式统计规划；4多家族同协议正式结果、因素/泛化与可靠错误结论。详见TASKBOOK_TRACEABILITY.md。|
|13 下一轮具体怎么做？|先离线修订输出契约与独裁者背景条款，准备12题×2=24次正常、最多28次/1元的独立预算申请（未授权）；通过跨任务真实Schema门后再审候选模板、4家族小规模比较、冻结正式版本及另批完整预算。本轮余量不转用。|

来源：phase1_pilot_results.md、phase1_pilot_error_analysis.md、shortcut_baseline_report.md、template_diversity_audit.md、results/phase1_pilot_v04/及phase1_v04_audit/。账本145尝试含1重试，成功usage原价估计0.0338944元、含失败预留保守0.2257200元，非账单。全部实测图在figures/phase1_pilot_v04/，内容诊断图明确标POST-HOC。
'''
    (D/'phase1_pilot_conclusions.md').write_text(findings,encoding='utf-8')
    (D/'phase1_v04_reproduction.md').write_text('''# 本轮结果复现（离线，不追加模型调用）

Python路径见README。当前授权已completed/disabled；禁止重跑prepare/preflight覆盖已完成计划或申请额度，禁止将余量用于新题。以下从原始响应重新计算，不访问API：

```powershell
$researchPython = 'C:\\Users\\lenovo\\AppData\\Roaming\\uv\\python\\cpython-3.14-windows-x86_64-none\\python.exe'
& $researchPython scripts/analyze_phase1_v04.py
& $researchPython scripts/review_phase1_v04_errors.py
& $researchPython scripts/pilot_content_sensitivity.py
& $researchPython scripts/review_pilot_content_errors.py
& $researchPython scripts/write_pilot_conclusions.py
& $researchPython scripts/plot_phase1_v04.py
& $researchPython scripts/audit_pilot_provenance.py
& $researchPython scripts/run_checks.py
```

报告收尾脚本write_phase1_v04_reports.py用于严格结果原报告；finalize_pilot_sensitivity.py补充监测缺陷和事后限定。若重新生成报告，必须两者按顺序执行，不能遗漏限定。严格评分JSON与原始响应从未被事后分覆盖。

图表Matplotlib/NumPy等额外依赖版本见requirements-figures.lock，隔离安装于.research-libs；MPLCONFIGDIR使用项目.mplconfig。输出SVG、PDF、300dpi PNG；不修改系统Python。所有程序/适配/图均不能被称为新模型响应。Gold仅由离线分析读取，paid runner无Oracle导入。
''',encoding='utf-8')
    print(json.dumps(dict(thirteen_questions_answered=True,per_setting_network_calls={m:c['network_attempts'] for m,c in cost.items()},majority_pairs=prior_comparisons,single_combined_pairs=task_pairs),ensure_ascii=False,indent=2))
if __name__=='__main__':main()
