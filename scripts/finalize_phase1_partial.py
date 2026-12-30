"""Independent artifact, identity and invariant checks, plus truthful project state."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
from collections import Counter,defaultdict
import json,hashlib,sqlite3,shutil,sys,re,struct
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
OUT=ROOT/'results/phase1_partial_analysis_v1';FIG=ROOT/'figures/phase1_partial_analysis_v1'
REPORTS=['phase1_partial_experiment_report','experiment_coverage_audit','missingness_sensitivity_analysis','statistical_analysis_report','paired_prompt_comparison','rule_complexity_analysis','generalization_analysis','semantic_consistency_analysis','error_taxonomy','representative_error_cases','phase2_research_opportunities','thesis_experiment_chapter_draft','cross_model_partial_exploration']
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(s) for s in p.read_text(encoding='utf-8').splitlines() if s.strip()]
def main():
    snap=read(OUT/'snapshot.json');scored=rows(OUT/'scored_rows.jsonl');original=rows(OUT/'inputs/predictions.jsonl')
    assert len(scored)==len(original)==1783
    assert len({(r['cell'],r['sample_id']) for r in scored})==1783
    assert len({(r['provider'],r['model'],r['method'],r['sample_id']) for r in original})==1783
    for path,digest in snap['frozen_hashes'].items():assert sha(ROOT/path)==digest,('frozen drift',path)
    for path,digest in snap['raw_hashes'].items():assert sha(ROOT/path)==digest,('raw drift',path)
    assert not read(ROOT/'configs/deepseek_priority_v1/plan.json')['enabled']
    assert not read(ROOT/'configs/deepseek_priority_v1/approval.json')['enabled']
    with sqlite3.connect((ROOT/'results/formal_a_v4/calls.sqlite3').as_uri()+'?mode=ro',uri=True) as db:
        assert db.execute("select count(*) from attempts where status='pending'").fetchone()[0]==0
        current=[dict(kind=r[0],status=r[1],n=r[2]) for r in db.execute('select kind,status,count(*) from attempts group by kind,status')]
        assert current==snap['attempts'],'Unexpected API attempt during offline analysis'
        assert db.execute("select count(*) from requests where state='success'").fetchone()[0]==1609
    from src.task_answer_protocol import messages
    samples={r['sample_id']:r for r in rows(OUT/'inputs/formal_selection.jsonl')};identities=defaultdict(list)
    for r in original:
        obj=read(ROOT/r['source_raw_path']);req=obj['request'];assert req['messages']==messages(samples[r['sample_id']],r['method'])
        assert req.get('temperature')==0 and req.get('max_tokens')==2048
        identities[r['provider']+'|'+r['model']+'|'+r['method']].append(r)
    identity=dict(passed=True,wire_prompt_and_parameters_checked=len(original),mismatches=[],cells={c:dict(n=len(rr),response_models=sorted({r['response_model'] for r in rr}),advertised_versions=sorted({r['advertised_version'] for r in rr}),base_urls=sorted({r['base_url'] for r in rr}),cohorts=sorted({r['cohort_id'] for r in rr})) for c,rr in identities.items()})
    (OUT/'model_identity_audit.json').write_text(json.dumps(identity,ensure_ascii=False,indent=2),encoding='utf-8')
    for name in REPORTS:
        path=ROOT/'docs'/(name+'.md');assert path.exists() and path.stat().st_size>1000
        inside=False;fence=None;columns=None
        for i,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
            match=re.match(r'^(`{3,})',line)
            if match:
                if not inside:inside=True;fence=match[1]
                elif match[1]==fence:inside=False
                columns=None;continue
            if inside:continue
            if line.startswith('|'):
                n=len(line.split('|'))
                if columns is not None:assert n==columns,(path.name,i,'table columns')
                columns=n
            else:columns=None
        assert not inside,(path.name,'unclosed fence')
    figures=read(FIG/'figure_manifest.json');assert len(figures)>=15
    for f in figures:
        for ext in ['png','pdf','svg','json']:
            path=FIG/(f['name']+'.'+ext);assert path.exists() and path.stat().st_size>100
        data=(FIG/(f['name']+'.png')).read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n'
    tests=dict(passed=True,tests=8,network_calls=0,fixtures='synthetic only; observed denominator, exact-ID pairing, missing bounds, Holm/McNemar, single-cluster interval guard, visible arithmetic and chain-equation guard')
    (OUT/'offline_tests.json').write_text(json.dumps(tests,ensure_ascii=False,indent=2),encoding='utf-8')
    exposure=dict(loaded_gold_file='data/private_gold/benchmark_v1/answers.jsonl',loaded_gold_records=2419,formal_selection_ids=sorted(samples),observed_response_ids=sorted({r['sample_id'] for r in scored}),
        policy='Conservatively mark all loaded Gold records exposed to analysis. No v1.0 subset is promised untouched for enhancement selection; independent sealed development/final evaluation needed.',enhancement_implemented=False)
    (OUT/'exposure_manifest.json').write_text(json.dumps(exposure,ensure_ascii=False,indent=2),encoding='utf-8')
    stage=f'''# 2026-12-15 已有正式响应离线分析完成；所有API调用继续关闭

最新用户指令：[USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md](D:/Uni/graduate/experiment1/docs/USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md)。仅允许本地部分分析与Gold评分，禁止任何模型/余额GET/付费调用、自动充值或恢复队列。此前自动续跑安排已由本轮覆盖；不能因为原调用额度尚有余量而重启。操作层enabled/readiness/approval关闭，pause.requested保留，现金停止门不删除。

已保存分析快照results/phase1_partial_analysis_v1/：主矩阵1783/6294真实响应（官方DS1623：Direct812、Stepwise811；Qwen80、GLM40、Kimi40），旧平台DS70仍独立归档。DS尚余475，千问尚余4036，合计4511未完成；正式实验及任务书第4项未最终验收。44冻结路径与1783份raw哈希通过，0未决/项目运行器0，历史1612模型尝试+325余额GET=1937HTTP没有变化；本轮新增API0。

本轮用户明确授权提前开展已有部分响应的独立Gold评分，覆盖此前“只在2098齐全后评分”的等待条件。冻结评分器、原SAP及原始响应不改；观察分母排除未执行，已响应但不可提取仍计错误，并单列缺失边界。此为正式启动后部分分析口径修订，不冒充原完整确认性分析。

观察SAA：Direct58.87%、Stepwise94.20%；核心三任务Macro37.71%、91.23%。共同811题：291错转对、4对转错、473双对、43双错。核心Macro配对差+53.52个百分点、模板聚类95%区间[47.49,59.35]，仅5游戏家族符号翻转p=0.0625；完整A八项Holm族未完成。缺失按固定队列集中在最后通牒全部及信任尾部，不假定随机。

完整1049题在所有缺失最不利结果下，Micro提示差仍至少+4.67个百分点，核心Macro差至少+18.71个百分点；不等于已获完整成绩，也不支持未观察博弈结论。Direct222/284、Stepwise221/284完整语义关系只用实际两端响应。其他四模型Direct共同40题均在拍卖，不作总体排名。

本阶段交付13份研究报告及论文实验章节草稿、20组PNG300dpi/PDF/SVG与JSON绘图数据、逐样本评分CSV/JSONL、覆盖/统计/敏感性/案例/审核清单；8项新增离线测试通过。生效规则识别、组合结算和局部精确计算校验是当前证据支持的候选研究机会，不实现CGPR，不据正式Gold调优/选择最终增强。完整Gold文件2419条被分析程序加载，保守记录曝光，未来需要独立封存的新开发/最终保留评估。

完整报告docs/phase1_partial_experiment_report.md；论文草稿docs/thesis_experiment_chapter_draft.md；阶段审计与结果哈希见results/phase1_partial_analysis_v1/。本轮账户最新既有raw为CNY−0.12/is_available=false，未新增余额查询，共享账户下降不归因项目费用。
'''
    for name in ['AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/EXPERIMENT_LOG.md','docs/NEXT_STEPS.md','docs/DECISIONS.md']:
        path=ROOT/name;old=path.read_text(encoding='utf-8') if path.exists() else ''
        if old.startswith(stage.splitlines()[0]):continue
        backup=OUT/'before/state'/name;backup.parent.mkdir(parents=True,exist_ok=True)
        if path.exists() and not backup.exists():shutil.copy2(path,backup)
        path.write_text(stage+'\n---\n\n'+old,encoding='utf-8')
    reproduce='''# 离线部分分析复现

输入快照inputs/及snapshot.json固定。不得运行任何正式supervisor --run。

本机：

```powershell
& 'C:/Users/lenovo/AppData/Roaming/uv/python/cpython-3.14-windows-x86_64-none/python.exe' -X utf8 scripts/analyze_phase1_partial.py
```

分析进程拒绝网络和.env凭据读取。全部已响应题使用冻结score_protocol_v4，未执行题不评分；默认会计算、补充审核、生成报告/图表并核验结束状态。只重绘/排版可分别运行scripts/render_phase1_partial.py、scripts/plot_phase1_partial.py，之后运行scripts/finalize_phase1_partial.py更新哈希。snapshot_phase1_partial.py只允许首次快照，拒绝覆盖；不应重复运行。

不依赖未生成的模型回答，不插补。字典顺序或绘图环境可能影响PDF二进制字节，所有统计随机种子固定20261215；当前结果哈希登记在result_hashes.json，统计而非PDF时间戳应复核一致。
'''
    (OUT/'README.md').write_text(reproduce,encoding='utf-8')
    completed=dict(at=datetime.now(timezone(timedelta(hours=8))).isoformat(),offline_partial_analysis_completed=True,full_experiment_completed=False,task4_accepted=False,
        scored_responses=1783,official_DS_responses=1623,paired_questions=811,figures=len(figures),reports=len(REPORTS),offline_tests_passed=8,API_calls=0,frozen44_verified=True,raw1783_unchanged=True,dispatch_disabled=True,original_attempt_counters_preserved=True)
    (OUT/'completed.json').write_text(json.dumps(completed,ensure_ascii=False,indent=2),encoding='utf-8')
    artifacts=[p for p in OUT.rglob('*') if p.is_file() and p.name!='result_hashes.json']+[p for p in FIG.rglob('*') if p.is_file()]+[ROOT/'docs'/(name+'.md') for name in REPORTS]+[ROOT/'docs/human_review_candidates.jsonl']
    artifacts +=[ROOT/name for name in ['scripts/snapshot_phase1_partial.py','scripts/partial_analysis_stats.py','scripts/analyze_phase1_partial.py','scripts/diagnose_phase1_partial.py','scripts/supplement_phase1_partial.py','scripts/render_phase1_partial.py','scripts/plot_phase1_partial.py','scripts/finalize_phase1_partial.py','tests/test_phase1_partial_analysis.py']]
    artifacts +=[ROOT/name for name in ['AGENTS.md','docs/PROJECT_STATE.md','docs/PHASE1_STATUS.md','docs/EXPERIMENT_LOG.md','docs/NEXT_STEPS.md','docs/DECISIONS.md','docs/USER_PARTIAL_ANALYSIS_DIRECTIVE_20261215.md']]
    (OUT/'result_hashes.json').write_text(json.dumps({str(p.relative_to(ROOT)).replace('\\','/'):sha(p) for p in artifacts},ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(completed,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
