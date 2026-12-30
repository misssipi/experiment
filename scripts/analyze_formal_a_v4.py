"""Complete-only offline analysis using unchanged frozen scoring/statistics.

Path projection adapts experiment identities/locations, not mathematical code.
Private Gold is read only here, after all model queues have terminated.
"""
from collections import Counter,defaultdict
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import shutil
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.task_answer_protocol import inspect_response
from scripts.analyze_formal_v1_extended import aggregate,safe
from scripts import analyze_formal_experiment as frozen_primary
from scripts import supplement_formal_statistics as supplemental
CORE=('identification','single','combined')
OUT=ROOT/'results/formal_a_v4'
ANALYSIS=OUT/'analysis';SCORED=OUT/'scored';INPUTS=OUT/'analysis_inputs'

def read(path):return json.loads(path.read_text(encoding='utf-8'))
def rows(path):return [json.loads(x)for x in path.read_text(encoding='utf-8').splitlines()if x.strip()]
def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(safe(value),ensure_ascii=False,indent=2),encoding='utf-8')
def mdtable(head,data):return '| '+' | '.join(head)+' |\n| '+' | '.join('---'for _ in head)+' |\n'+''.join('| '+' | '.join(str(x)for x in r)+' |\n'for r in data)
def pct(v):return 'NA'if v is None else f'{v:.2%}'

class Projection:
    def __truediv__(self,fragment):
        fragment=str(fragment).replace('\\','/')
        for prefix,target in [('configs/formal_v05',INPUTS),('results/formal_v05_raw',INPUTS/'raw'),('results/formal_v05',SCORED),('results/formal_v1_analysis',ANALYSIS)]:
            if fragment==prefix:return target
            if fragment.startswith(prefix+'/'):return target/fragment[len(prefix)+1:]
        return ROOT/fragment

def main():
    complete=read(OUT/'completion_audit.json')
    if not complete['complete']:raise SystemExit('Incomplete: no full formal ranking or confirmatory statistics')
    freeze=read(ROOT/'data/benchmark_v1/freeze_manifest.json')
    for field in ('scoring_source_hashes','inference_source_hashes','public_artifact_sha256','private_artifact_sha256'):
        for path,h in freeze[field].items():
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=h:raise ValueError('Frozen artifact changed')
    INPUTS.mkdir(exist_ok=True);(INPUTS/'raw').mkdir(exist_ok=True);ANALYSIS.mkdir(exist_ok=True)
    for file,source in [('samples.jsonl','configs/formal_v05/samples.jsonl'),('requests.jsonl','configs/formal_a_v4/cohort_requests.jsonl'),('model_registry.json','configs/formal_v1_provider_v2/model_registry.json')]:shutil.copy2(ROOT/source,INPUTS/file)
    plan=read(ROOT/'configs/formal_v05/plan.json');plan.update(request_sha256=hashlib.sha256((INPUTS/'requests.jsonl').read_bytes()).hexdigest(),
        experiment_version='formal-A-v4-actual-billing',projection_only=True,
        limitations=plan['limitations']+['DeepSeek official alias replaces Qianwen snapshot; no provider equivalence claim','Account-wide balance loss is a conservative budget floor, not an itemized invoice'])
    write(INPUTS/'plan.json',plan);shutil.copy2(OUT/'primary_predictions.jsonl',INPUTS/'raw/predictions.jsonl')
    write(INPUTS/'raw/cost_report.json',dict(providers=complete['ledger']['providers'],billing_note='Conservative reservation/balance accounting; not invoice'))
    frozen_primary.ROOT=Projection();frozen_primary.main()
    scored=read(SCORED/'scored_rows.json');primary=read(SCORED/'summary.json');contrasts=read(SCORED/'contrasts.json')
    if len(primary['paired_comparisons'])!=8 or any(len(v['rows'])!=284 for v in contrasts.values()):raise ValueError('Frozen comparison/pair denominator changed')
    samples={s['sample_id']:s for s in rows(INPUTS/'samples.jsonl')};gold={r['sample_id']:r for r in rows(ROOT/'data/private_gold/benchmark_v1/answers.jsonl')}
    predictions=rows(OUT/'primary_predictions.jsonl');lookup={(r['model'],r['method'],r['sample_id']):r for r in predictions}
    registry={r['model']:r for r in read(INPUTS/'model_registry.json')};oldraw={}
    for path in (ROOT/'results/formal_v05_raw').glob('attempt-*.json'):
        a=read(path);model=a['request']['model']
        if model=='deepseek-v4.1-flash-1017':continue
        method='step_by_step'if a['prompt_version'].endswith('step_by_step')else 'direct';oldraw[model,method,a['sample_id']]=path
    cells={};records=[];errors=[];labels=Counter();shared=defaultdict(list);joint={};agreement=True;cost=D(0)
    for cell,result in scored.items():
        model,method=cell.split('|');rs=result['rows']
        cells[cell]=dict(planned=1049,received=len(rs),observed_only=aggregate(rs),core=aggregate([r for r in rs if r['task_type']in CORE]),
            auxiliary=aggregate([r for r in rs if r['task_type']not in CORE]),by_task={t:aggregate([r for r in rs if r['task_type']==t])for t in sorted({r['task_type']for r in rs})},
            by_game={t:aggregate([r for r in rs if r['game_type']==t])for t in sorted({r['game_type']for r in rs})},
            by_split={t:aggregate([r for r in rs if r['split']==t])for t in sorted({r['split']for r in rs})})
        for r in rs:
            p=lookup[model,method,r['sample_id']];sample=samples[r['sample_id']];parsed=inspect_response(sample,p['response_text'])
            agreement &= {k:v for k,v in parsed.items()if k!='answer'}==p['monitor']
            path=ROOT/p['source_raw_path']if p.get('source_raw_path')else oldraw[model,method,r['sample_id']]
            raw=read(path);u=p['usage'];price=registry[model];amount=(D(u['prompt_tokens'])*D(price['input_price'])+D(u['completion_tokens'])*D(price['output_price']))/1000000;cost+=amount
            rec=dict(**r,model=model,provider=p['provider'],method=method,response_text=p['response_text'],usage=u,
                actual_returned_model=p['response_model'],raw_response_file=str(path.relative_to(ROOT)).replace('\\','/'),raw_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                latency_seconds=raw['latency_seconds'],estimated_original_busy_no_discount_cny=str(amount),extracted_answer=parsed.get('answer'),normalization=parsed['normalization'])
            records.append(rec)
            if not r['semantic_correct']or not r['protocol_valid']:
                tags=[];evidence=[]
                if not r['protocol_valid']:tags.append('protocol_nonconformance')
                if not r['interpretable']:tags.append('unparseable_abstention')
                elif not r['semantic_correct']:
                    tags.append(dict(identification='rule_identification_mismatch',condition='condition_truth_mismatch',single='single_payoff_mismatch',combined='combined_payoff_mismatch',subject='payoff_subject_mismatch',binding='input_binding_answer_mismatch')[r['task_type']])
                    if r['task_type']=='identification':evidence.append(dict(unsupported_selected_ids=sorted(set(parsed['answer'])-set(gold[r['sample_id']]['answer'])),omitted_reference_ids=sorted(set(gold[r['sample_id']]['answer'])-set(parsed['answer']))))
                labels.update(tags);errors.append(dict(**rec,error_labels=tags,source_rules=sample['natural_language_rules'],game_state=sample['game_state'],question=sample['question'],
                    reference_answer=gold[r['sample_id']]['answer'],observable_evidence=evidence,internal_cause='unknown unless independently source-reviewed',offline_gold_only=True))
            if method=='direct'and not r['semantic_correct']:shared[r['sample_id']].append(dict(cell=cell,interpretable=r['interpretable']))
    if not agreement:raise ValueError('Online/offline monitor disagreement')
    for model in ('qwen3.7-flash-2026-07-15','deepseek-flash'):
        a={r['sample_id']:r for r in scored[model+'|direct']['rows']};b={r['sample_id']:r for r in scored[model+'|step_by_step']['rows']}
        joint[model]=dict(observed_paired=1049,both_correct=sum(a[s]['semantic_correct']and b[s]['semantic_correct']for s in a),
            direct_only=sum(a[s]['semantic_correct']and not b[s]['semantic_correct']for s in a),steps_only=sum(not a[s]['semantic_correct']and b[s]['semantic_correct']for s in a),
            both_wrong=sum(not a[s]['semantic_correct']and not b[s]['semantic_correct']for s in a))
    shared_rows=[dict(sample_id=s,cells=rs,model_count=len(rs))for s,rs in shared.items()if len(rs)>=2]
    extended=dict(complete=True,by_cell=cells,prompt_joint=joint,observed_error_label_counts=dict(labels),cross_model_shared_errors=shared_rows,
        causal_annotation='Observable output phenomena only; internal causes unknown',new_analysis_status='Descriptive; frozen primary SAP unchanged')
    integrity=dict(complete=True,planned=6294,received=len(predictions),all_monitor_fields_agree=agreement,input_tokens=sum(r['usage']['prompt_tokens']for r in records),
        output_tokens=sum(r['usage']['completion_tokens']for r in records),estimated_original_busy_no_discount_cny=str(cost),missing_requests=0,duplicate_predictions=0,
        retained=174,archived_old_deepseek_excluded=70,ledger=complete['ledger'])
    write(ANALYSIS/'extended_analysis.json',extended);write(ANALYSIS/'integrity.json',integrity)
    for name,data in [('response_records',records),('real_error_cases',errors)]:
        (ANALYSIS/(name+'.jsonl')).write_text(''.join(json.dumps(safe(r),ensure_ascii=False)+'\n'for r in data),encoding='utf-8')
    supplemental.ROOT=Projection();supplemental.main()
    from scripts import plot_formal_v1 as plots
    plots.ROOT=Projection();plots.OUT=ANALYSIS;plots.FIG=ROOT/'figures/formal_a_v4';plots.main()
    (plots.FIG/'PROVIDER_NOTE.md').write_text('DeepSeek is official deepseek-flash; other models use Qianwen. Original raw files and API IDs are retained. Mathematical scoring/SAP code is unchanged.\n',encoding='utf-8')
    metrics=mdtable(['模型/提示','核心三任务等权SAA','总体SAA(次指标)','PC','合法提取'],[[k,pct(v['primary_core_task_macro_semantic_accuracy']),pct(v['summary']['semantic_answer_accuracy']),pct(v['summary']['protocol_compliance']),f"{v['summary']['interpretable']}/1049"]for k,v in primary['methods'].items()])
    stats=mdtable(['比较(right-left)','核心宏差值','模板95%CI','家族原始p','Holm p'],[[c['right']+' - '+c['left'],f"{c['observed_difference']:.4f}",str(c['percentile_95_interval']),c['game_family_signflip_p'],c['holm_adjusted_family_signflip_p']]for c in primary['paired_comparisons']])
    report=f'''# 第一阶段完整正式实验报告

完整6294响应，6294/6294覆盖，174份既有正式结果保留、70份旧千问DS排除；新6120已完成。Benchmark v1.0、1049题及284完整对照不变。DeepSeek请求/返回别名deepseek-flash，公开路由标注1017，其他三模型千问；不宣称部署等价。

## 主结果

{metrics}

主指标为核心580题三个任务等权宏平均；辅助469单列，不能用总体微平均替代。分任务、游戏、ID/OOD、结构复杂度、交互类型及284对照完整数据在scored/。差异是关联，非难度或交互的因果效应。GLM/Kimi没有分步实验，不能外推。

## 冻结统计

{stats}

严格复用冻结paired_statistics、2000次模板Bootstrap、seed20261215、六家族符号翻转及8比较Holm。家族分辨率粗、模板共享机制；区间和p值不证明对任意游戏泛化。辅助区间及同状态单项/组合差异另列探索性。

## 真实错误与共同瓶颈

可观察错误标签：{json.dumps(dict(labels),ensure_ascii=False)}。四模型Direct中至少两个模型失败的题{len(shared_rows)}条。完整逐例包含原文、状态、答案、原始响应及证据；内部算术/顺序/依赖原因未由答案差异臆断。不能把协议弃权直接叫规则理解错误；类型/主体/条件/识别的输出差异分别报告。

## 成本、工程及局限

输入{integrity['input_tokens']}、输出{integrity['output_tokens']}tokens。主实验响应按公开忙时无缓存价估算{cost}元，非实际账单；历史归档及未归因账户下降另计，不从项目成本抹去。实际持久账本及余额检查见上级calls.sqlite3、raw/deepseek_official/account-*与completion_audit。在线离线全部一致，无缺失/重复。首批仅按工程和费用门推进，不按准确率调整条件。

ID模板先验、60模板非60经济机制、服务商混杂、有限题型及部分内部因果标签未知均保留为局限。没有CGPR试验或增强结论。

图表：figures/formal_a_v4/，PNG300dpi、PDF/SVG及每图JSON。评分/统计数据：results/formal_a_v4/scored/；逐例及补充分析：analysis/。原始响应未被此分析覆盖；旧报告在覆盖前归档。实际Token价档/缓存/时段账本另见rolling_budget.json，与峰值无缓存描述性估算分列。
'''
    for name in ('PHASE1_FINAL_REPORT.md','formal_experiment_execution_report.md'):
        path=ROOT/'docs'/name
        if path.exists():
            archive=ROOT/'docs/archive/parallel_formal_pre_final'/name;archive.parent.mkdir(parents=True,exist_ok=True)
            if not archive.exists():shutil.copy2(path,archive)
        path.write_text(report,encoding='utf-8')
    (ROOT/'docs/PHASE2_RESEARCH_OPPORTUNITIES.md').write_text('''# 第二阶段研究机会（基于全量结果，未开展增强）

按完整真实错误分布决定方向，不预选CGPR。优先对逐例原文及输出进行独立因果复核，区分协议、主体/字段绑定、条件、规则集合和收益计算。若多规则交互不是主要瓶颈，考虑更小的规则证据定位或答案一致性方法；若有足够可执行语义错误，再研究同预算通用验证与收益交互探测对照。当前只有输出答案实验，尚不能据此断言可执行Rule IR语义错误比例。所有候选须经新开发预实验和独立授权，不修改本次正式数据或挑选有利结果。
''',encoding='utf-8')
    acceptance=dict(task4_complete=True,formal_matrix_complete=True,scoring_and_SAP_complete=True,
        automatic_output_phenomena_taxonomy_complete=True,internal_causal_annotation='Unknown unless source-reviewed; not fabricated',
        phase1_scope_tasks1_to4_complete=True,task5_enhancement_deferred=True,billing_invoice_attribution_still_not_proven=True)
    write(ANALYSIS/'acceptance.json',acceptance)
    (ROOT/'docs/PHASE1_ACCEPTANCE.md').write_text('# 第一阶段任务1—4验收\n\n完整正式矩阵6294、1049固定题、284对照已完成，冻结评分与8项预声明比较、图表、错误输出分型和局限齐备。任务1—3沿用发布验收，任务4达到本阶段完整实证交付条件。内部错误因果未充分证实时保持unknown；精确发票归因另列未核实，不伪称财务对账完成。增强任务5留待第二阶段，毕业设计全部任务尚未宣告结束。证据见PHASE1_FINAL_REPORT及analysis/acceptance.json。\n',encoding='utf-8')
    print(json.dumps(dict(complete=True,primary_cells=6,comparisons=8,contrast_pairs_per_cell=284,figures=str(plots.FIG)),ensure_ascii=False))

if __name__=='__main__':main()
