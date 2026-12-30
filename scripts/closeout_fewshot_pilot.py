"""Evidence-limited case review and final integrity check; no model requests."""
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/fewshot_pilot_v21'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def dump(n,d):(OUT/n).write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
def main():
    evidence=[
      {'sample_id':'fsdev-public_goods-g00-combined','wrong_method':'P0','correct_control':'P2','labels':['A6','B5'],'quotes':[
       "So A's final net is 3.75 (public allocation minus cost plus bonus)",
       'B gets bonus 3'],
       'observation':'P0已识别eA=114/eB=118，却在最终净收益中排除列明初始资源，且把B的bonus=2误写为3；输出A=B=3.75。P2最终117.75/120.75与参考一致；不据终答证明其Thinking每句都正确。'},
      {'sample_id':'fsdev-trust-g00-combined','wrong_method':'P2','correct_control':'P0','labels':['E4','U2'],'quotes':[
       'A的净收益是131 -4 +5=132？',
       '因为规则中的某些数值被正确计算'],
       'observation':'P2多次得到目标A=132/B=134的候选，又援引示例A=B=13并将终答写成13/13。可观察到示例与目标上下文混用及正确候选被覆盖，支持E4；变量绑定/状态混用的多个机制不可唯一分开，保留U2，不把它当Few-shot内部因果证明。'},
      {'sample_id':'fsdev-prisoners_dilemma-g01-combined','wrong_method':'P2','correct_control':'P0','labels':['A4','B3','U2'],'quotes':[
       'R118则当aA=D且aB=D时，给B合作奖励bonus',
       'P的话，数值是166，加上bonus 2'],
       'observation':'目标行动D/D，bonus条款实际要求C/C。P2改述成D/D可得bonus，并将P=162混为T=166，于是B=168，A=162。两种明确分歧共存，不能只归为算术或唯一根因；P0的162/162为正确对照。'},
      {'sample_id':'fsdev-auction-g01-combined','wrong_method':'P2','correct_control':'P1','labels':['A3','A4'],'quotes':[
       '最高报价是bidC=7，按A优先B优先C，所以winner应该是A'],
       'observation':'A/B/C报价2/1/7，无最高价平局。P2在识别C最高后仍应用只用于同价的优先级，改选A并输出203/0/0。P1正确选C并按第一价格输出0/0/195。该例显示平局规则适用范围错误，不能证明示例推理总有利。'},
      {'sample_id':'fsdev-auction-g00-identification','wrong_method':'P1','correct_control':None,'labels':['E1'],'quotes':[],
       'observation':'最终JSON为{"answer":["R045","R020","R020"]}。JSON语法可解析，但重复规则ID违反原unique list协议，冻结评分保留失败，不做去重修复；这也是离线CSV中出现可选error字段的样本。'}]
    rs=read(OUT/'scored_rows.json');index={r['job_id']:r for r in rs};lines=['# 代表性错误的LLM辅助证据评阅','','目的性选取五条错误及四条正确对照；该子集不能外推55条错误的根因比例。全量自动评分不改，原scored_rows中的NOT_REVIEWED保留为自动阶段快照；本文件及evidence_review.json提供后续部分评阅。Thinking为可观察文本，不等于内部真实因果。分类沿用既有A/B/E/U定义，无独立人工一致性检验。']
    reviewed=[]
    for item in evidence:
        jid=item['sample_id']+'__'+item['wrong_method'];r=index[jid];assert not r['correct'];raw=read(ROOT/r['raw_path']);text=raw['response']['message'].get('thinking','')
        for quote in item['quotes']:assert quote in text,(jid,quote)
        if item['correct_control']:assert index[item['sample_id']+'__'+item['correct_control']]['correct']
        item.update(raw_path=r['raw_path'],raw_sha256=r['raw_sha256'],final_content=raw['response']['message'].get('content',''),review_type='single-agent LLM-assisted evidence review; no independent human validation')
        reviewed.append(item);lines+=['','## '+jid,'','标签（可重叠）：'+', '.join(item['labels']), '',item['observation'],'','最终原文：`'+item['final_content']+'`。']
        lines+=['- Thinking原文：'+q for q in item['quotes']]
        lines+=['','证据：'+r['raw_path']+'；SHA256 '+r['raw_sha256']+'。']
    dump('evidence_review.json',reviewed)
    (OUT/'fewshot_error_evidence_review.md').write_text('\n'.join(lines)+'\n',encoding='utf8')
    for filename,text in {
      'fewshot_error_analysis_report.md':'\n\n## 补充证据评阅\n\n已对五条目的性错误及四条正确对照做LLM辅助文本评阅，见fewshot_error_evidence_review.md及evidence_review.json，含原文片段与哈希。其余错误根因未逐条评阅；不以部分标签统计全量频率。\n',
      'fewshot_pilot_experiment_report.md':'\n\n## 收尾与工程异常\n\n108调用于北京时间2026-12-22 11:58:34至13:46:16完成，墙钟约1小时47分42秒；0重试，0截断，P1有1条重复规则ID协议失败。推理worker正常退出，独立服务停止。自动分析因CSV首行表头未包含后续可选error字段而中止，现用独立适配器补列恢复，原评分值、冻结代码及108 raw哈希不变；详见offline_recovery/completion.json。这是离线导出错误，不增加模型调用，也不把它计为模型推理失败。五条代表错误的补充证据见fewshot_error_evidence_review.md。\n',
      'fewshot_next_stage_decision.md':'\n\n## 更具体的研究判断\n\nP2相对P0的净增5题由T1多2题、T2多4题、T3少1题构成；P2相对P1的净增6题也集中T1/T2，T3均为5/12。不能宣布综合收益组合能力改善。P2−P0的状态组/模板95%区间均跨0；P2−P1的聚类区间虽为正，只有12状态组/6模板，探索性McNemar及Holm结果不支持强显著性结论。建议保留推理示例作为T1/T2开发候选，先审查示例/目标混用和条件适用范围退化，不据本轮直接扩到检索方法或独立泛化声明。所有后续实验仍待新研究决策，本轮结束停止。\n'
    }.items():
        p=OUT/filename;s=p.read_text(encoding='utf8')
        if text.strip().splitlines()[0] not in s:p.write_text(s+text,encoding='utf8')
    complete=read(OUT/'analysis_completion.json');complete['case_semantic_root_cause_review']={'status':'PARTIAL_LLM_ASSISTED','wrong_responses_reviewed':5,'correct_controls':4,'not_population_frequency':True};dump('analysis_completion.json',complete)
    seal=read(OUT/'final_freeze_manifest.json');assert all(sha(ROOT/p)==h for p,h in seal['all_artifact_hashes'].items())
    assert all(sha(ROOT/p)==h for p,h in complete['all_raw_hashes'].items())
    auth=read(OUT/'execution_authorization.json');assert not auth['enabled'] and auth['model_calls_used']==108
    dump('final_integrity.json',{'raw_records':108,'received':108,'raw_hashes_passed':True,'frozen_artifact_hashes_passed':True,'new_model_calls_in_recovery_or_closeout':0,'collection_seconds':6462.080372,'model_calls_total':108,'answer_retries':0,'runtime_stopped':read(OUT/'runtime_shutdown.json')['stopped'],'execution_enabled':False,'next_stage_started':False,'case_review_wrong':5,'case_review_correct_controls':4,'independent_human_review':False})
    note='''## 2026-12-22 Few-shot离线收尾补充

108调用已完成，采集墙钟约1小时47分42秒，worker正常退出、服务停止。自动报告CSV导出曾因可选error列中止，已由独立scripts/recover_fewshot_pilot_analysis.py补列恢复；原冻结分析/评分代码、108 raw及评分值不改，错误原日志保留，新增模型调用0。P0/P1/P2为17/36、16/36、22/36；T1为3/12、3/12、5/12，T2为8/12、8/12、12/12，T3为6/12、5/12、5/12。P2总体提高不等于T3改善。

P1−P0修复4/退化5，P2−P0修复8/退化3，P2−P1修复8/退化2。五条代表错误及四条正确对照有LLM辅助文本证据，未评阅的全量根因不猜补。原始NOT_REVIEWED是自动阶段快照，补充注释独立保存在evidence_review.json。建议保留推理示例为局部任务候选，当前停止，不自动扩大检索实验。M2负结果和64控制待执行状态保留。
'''
    for name in ('docs/PROJECT_STATE.md','docs/DECISIONS.md','docs/EXPERIMENT_LOG.md','docs/ISSUES.md'):
        p=ROOT/name;s=p.read_text(encoding='utf8')
        if note.splitlines()[0] not in s:p.write_text(s.rstrip()+'\n\n'+note,encoding='utf8')
    manifest={p.relative_to(ROOT).as_posix():sha(p) for p in OUT.rglob('*') if p.is_file() and p.name!='final_result_manifest.json' and 'runtime_tmp' not in p.parts}
    for p in [Path(__file__),ROOT/'scripts/recover_fewshot_pilot_analysis.py']:manifest[p.relative_to(ROOT).as_posix()]=sha(p)
    dump('final_result_manifest.json',manifest)
    print('Closeout complete: 108 raw, frozen hashes passed, five evidence-reviewed errors; no new model calls')
if __name__=='__main__':main()
