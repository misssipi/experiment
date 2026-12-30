"""Finalize only after full paired scoring and evidence-checked symmetric review."""
import collections,json,socket,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_execution_common import OUT as RUN,PLAN,METHODS,read,jl,sha,stamp,save as runsave,analysis_gate,progress
from scripts.analyze_abstract_top1_execution import OUT,save,lines,csvout
def md(n,text):(OUT/n).write_text(text.strip()+'\n',encoding='utf-8')
def main():
    analysis_gate();assert not (OUT/'analysis_seal.json').exists()
    packets=jl(OUT/'full48_symmetric_evidence.jsonl');notes=jl(OUT/'manual_semantic_review48.jsonl')
    assert len(notes)==48 and {n['job_id'] for n in notes}=={p['job_id'] for p in packets}
    ix={p['job_id']:p for p in packets};full=[]
    for n in notes:
        p=ix[n['job_id']];evidence=[]
        assert n['review_type']=='LLM_ASSISTED_NOT_INDEPENDENT_HUMAN'
        assert n['categories'] and all(v in ('Observed','Not_observed_in_visible_trace','Unknown') for v in n['categories'].values())
        for e in n['evidence']:
            assert e['field'] in ('thinking','final');text=p[e['field']];quote=e['quote'];assert quote and quote in text,(n['job_id'],quote)
            start=text.index(quote);evidence.append(dict(e,start_char=start,end_char=start+len(quote),zero_based_end_exclusive=True))
        assert evidence,'Every response, including correct controls, needs visible evidence or documented final-only limitation'
        full.append(dict(p,review=n|dict(evidence=evidence,full_thinking_and_final_reviewed=True),semantic_review_status='LLM_ASSISTED_REVIEW_COMPLETE'))
    lines('reviewed_full48_evidence.jsonl',full)
    perf=read(OUT/'performance.json');stats=read(OUT/'paired_statistics.json');rows=jl(OUT/'scored_rows.jsonl');cat=sorted({k for n in notes for k in n['categories']})
    assert all(set(n['categories'])==set(cat) for n in notes),'Symmetric category set'
    counts={m:{k:dict(collections.Counter(n['categories'][k] for n in notes if ix[n['job_id']]['method']==m)) for k in cat} for m in METHODS}
    byjob={n['job_id']:n for n in notes};pairedcats={}
    for k in cat:
        tally=collections.Counter()
        for p in stats['pairs']:
            a,b=[byjob[p[key]]['categories'][k] for key in ('original_job_id','abstract_job_id')]
            if 'Unknown' in (a,b):tally['at_least_one_Unknown']+=1
            elif a=='Observed' and b!='Observed':tally['visible_error_removed']+=1
            elif a!='Observed' and b=='Observed':tally['visible_error_introduced']+=1
            elif a==b=='Observed':tally['both_observed']+=1
            else:tally['neither_observed_in_visible_trace']+=1
        pairedcats[k]=dict(tally)
    save('mechanism_summary.json',dict(counts=counts,paired_by_question=pairedcats,
         attribution_counts={m:dict(collections.Counter(n['source_attribution'] for n in notes if ix[n['job_id']]['method']==m)) for m in METHODS},
         knowledge_loss_counts={m:dict(collections.Counter(n['knowledge_loss'] for n in notes if ix[n['job_id']]['method']==m)) for m in METHODS},
         observed_categories_nonexclusive=True,unknown_not_zero=True,review_type='LLM-assisted full Thinking/final review, NOT independent human validation'))
    packet=['# 48条响应对称语义证据\n\n全部完整Thinking与终答已复核，含正确对照。精确引文及0起始、右端不含的字符偏移可回查reviewed_full48_evidence.jsonl。LLM辅助，不是独立人工验证。\n']
    for r in full:
        n=r['review'];packet.append('\n## '+r['job_id']+'\n\n'+n['summary']+'\n\n类别：`'+json.dumps(n['categories'],ensure_ascii=False)+'`\n\n源归因：'+n['source_attribution']+'；知识损失：'+n['knowledge_loss']+'\n\n目标/源依据：'+n['public_evidence']+'\n')
        for e in n['evidence']:
            packet.append('\n'+e['field']+'['+str(e['start_char'])+':'+str(e['end_char'])+']：\n\n```\n'+e['quote']+'\n```\n\n'+e['interpretation']+'\n')
    md('case_review_packet.md','\n'.join(packet))
    pairnotes=[]
    for p in stats['pairs']:
        if p['delta']:
            a,b=[byjob[p[key]] for key in ('original_job_id','abstract_job_id')]
            pairnotes.append('### '+p['sample_id']+'（'+('修复' if p['delta']>0 else '退化')+'）\n\n原始：'+a['summary']+'\n\n抽象：'+b['summary']+'\n\n归因限制：'+b.get('paired_caveat','单seed单重复，不能隔离格式、长度和数值示范的各自作用。'))
    md('repair_regression_review.md','# 按题修复与退化\n\n'+'\n\n'.join(pairnotes))
    # The frozen accuracy/protocol gate is evaluated without changing the24 denominator.
    net=stats['repaired']-stats['regressed'];protocol_ok=perf[METHODS[1]]['protocol_valid']>=perf[METHODS[0]]['protocol_valid']
    op='target_inapplicable_source_operation';op_counts={m:counts[m].get(op,{}) for m in METHODS}
    comparable_known=all(not op_counts[m].get('Unknown',0) for m in METHODS)
    mechanism_ok=comparable_known and op_counts[METHODS[1]].get('Observed',0)<=op_counts[METHODS[0]].get('Observed',0)
    decision='EXPLORATORY_SUPPORT_FURTHER_REVIEW_NOT_CONFIRMED_EFFECT' if net>=2 and protocol_ok and mechanism_ok else 'NOT_SUPPORT_CURRENT_CANDIDATE' if net<=0 or not protocol_ok else 'INCONCLUSIVE_MECHANISM_OR_SMALL_GAIN'
    save('research_decision.json',dict(decision=decision,net_repaired=net,frozen_accuracy_gate=net>=2,protocol_not_lower=protocol_ok,
         comparable_mechanism_gate_known=comparable_known,comparable_mechanism_not_higher=mechanism_ok,
         causal_effect='Unknown; one seed/repetition, bundled representation change, reused development families',
         innovation='NOT_ESTABLISHED',automatic_next_stage=False,remaining_anchor144_enabled=False,other_experiments_enabled=False,new_model_calls=48))
    # Main prose is supplied after inspecting all evidence; never fabricate an interpretation.
    prose=OUT/'report_interpretation.md';assert prose.exists(),'Full-review interpretation must be written before final report'
    game=[]
    for g in sorted(perf[METHODS[0]]['per_game']):
        a,b=[perf[m]['per_game'][g] for m in METHODS];game.append(f"| {g} | {a['correct']}/4 | {b['correct']}/4 | {b['correct']-a['correct']:+d} |")
    efficiency=[]
    for key,label in [('static_input_tokens','完整静态输入Token'),('input_tokens','运行时prompt_eval_count'),('cached_tokens','运行时缓存Token'),('output_tokens','联合输出Token'),('wall_seconds','总请求耗时（秒）')]:
        a,b=[perf[m]['efficiency'][key] for m in METHODS];efficiency.append('| '+label+' | '+str(a['total'])+' | '+str(b['total'])+' |')
    a,b=[perf[m] for m in METHODS];ci=stats['bootstrap_CI95']
    head=f'''# 抽象Few-shot V1.1 Top-1配对实验报告

本轮48/48真实本地模型调用完成，24道T3、六博弈各4题，原始与抽象各1例，seed20261216，冻结payload与执行顺序不变，无重试/重放/额外生成。worker已退出，专属服务已停止，执行授权已关闭。其他暂缓实验未启动。

原始Top-1：{a['correct']}/24（{a['accuracy']*100:.2f}%）；抽象Top-1：{b['correct']}/24（{b['accuracy']*100:.2f}%）。按题修复{stats['repaired']}、退化{stats['regressed']}、双对{stats['both_correct']}、双错{stats['both_wrong']}；差值{stats['accuracy_delta']*100:+.2f}个百分点。10000次按博弈分层、题目为单位的探索bootstrap区间为[{ci[0]*100:.2f}, {ci[1]*100:.2f}]个百分点，仍有共享规则族依赖，不能当作独立最终测试或稳定效果证明。

| 博弈 | 原始Top-1 | 抽象Top-1 | 正确题数差 |
|---|---:|---:|---:|
{chr(10).join(game)}

协议有效数：{a['protocol_valid']}/24 vs {b['protocol_valid']}/24；截断：{a['truncated']} vs {b['truncated']}。所有已响应协议失败均计主要准确率错误，未做格式修复。

{prose.read_text(encoding='utf-8')}

## 推理效率与缓存

| 指标 | 原始Top-1 | 抽象Top-1 |
|---|---:|---:|
{chr(10).join(efficiency)}

原始/抽象平均请求耗时{a['efficiency']['wall_seconds']['mean']:.2f}/{b['efficiency']['wall_seconds']['mean']:.2f}秒，中位{a['efficiency']['wall_seconds']['median']:.2f}/{b['efficiency']['wall_seconds']['median']:.2f}秒。逐题差和首/次序诊断保存在paired24.csv及order_cache_diagnostics.json。两侧沿用同一串行调度、30m keep_alive，无方法特定缓存清除或历史响应复用。实际缓存仅按响应暴露字段记录，缺失为NA；不由耗时或prompt_eval_count推断。Thinking独立Token不可得，eval_count为联合输出计数，Thinking字符数只是代理，不能冒称独立Thinking Token。

## 解释范围与证据

这是24题开发预实验，不是48道独立题；两组新鲜一例响应也不等同历史两例G1。一个seed、一次重复无法估计跨seed或同seed重复波动。示例数值、表示格式、长度、全分支规则与实例条件路径共同改变，没有分离单一机制因果。原108库的目标操作覆盖缺失仍在，抽象未创造新规则知识，不主张研究创新已获验证。

所有48条完整Thinking和终答均对称复核，含正确对照；为LLM辅助、非独立人工验证。证据见[case_review_packet.md](case_review_packet.md)，原始和参考全文见full48_symmetric_evidence.jsonl，逐题评分见scored_rows.csv，修复退化见[repair_regression_review.md](repair_regression_review.md)。Unknown保留；具体源状态/编号/答案在抽象侧未暴露，对应复制指标NA而非零。仅删除信息或检测不到完全相等，不构成干扰已解决的证据。

本轮API费用0元，余额查询0，训练/4B/旧48/剩余锚定144/384/64控制均未启动。仅本轮48次，完成后停止并等待用户下一步确认，不自动扩大或续跑。
'''
    md('experiment_report.md',head)
    protected=read(RUN/'history_preservation_before.json');assert all(sha(ROOT/p)==h for p,h in protected.items()),'Historical drift'
    save('history_preservation_after.json',dict(paths=len(protected),all_identical=True))
    with socket.socket() as sock:sock.bind(('127.0.0.1',11435))
    save('completion_audit.json',dict(completed_at=stamp(),real_model_calls=48,attempts=48,responses=48,retries=0,replays=0,warmup_generations=0,
        unchanged_frozen_payloads=True,full_symmetric_reviews=48,original_candidate_unchanged=True,historical_paths_unchanged=len(protected),
        service_process_stopped=True,port11435_free=True,execution_authorization_enabled=False,other_queues_started=False))
    progress(status='complete_report_ready',received=48,model_attempts=48,service_stopped=True,current_job=None,estimated_remaining_seconds=0,
         note='48/48完成，评分及完整Thinking对称审查完成。报告analysis/experiment_report.md；执行授权关闭，等待下一步确认。')
    header='# abstract_fewshot_v11 TOP1 EXECUTION COMPLETE48/48'
    block=header+f'\n\n完成UTC {stamp()}。原始Top-1 {a["correct"]}/24，抽象Top-1 {b["correct"]}/24；修复{stats["repaired"]}/退化{stats["regressed"]}，单seed20261216/单重复、24T3共享规则族开发比较，不是48独立题，不是历史两例G1复现。报告results/abstract_fewshot_v11/execution48/analysis/experiment_report.md，逐题评分/对称全文证据/机制Unknown/缓存与Token/耗时/研究决策同目录。48真实本地调用，无重试重放及生成warmup；专属服务停止、执行授权关闭。LLM辅助审查非独立人工，未暴露复制指标NA非0；不因删除数值编号判干扰已解决，知识表示缺失与执行遗漏分开。未验证创新。其余旧48、锚定144、384、4B、64及付费队列均未启动，等待用户确认。\n'
    archive=OUT/'state_history_before';archive.mkdir(exist_ok=True)
    for name,pre in [('AGENTS.md',True),('docs/PROJECT_STATE.md',True),('docs/EXPERIMENT_LOG.md',False),('docs/DECISIONS.md',False)]:
        p=ROOT/name;original=p.read_bytes();(archive/p.name).write_bytes(original);text=original.decode('utf-8')
        p.write_text(block+'\n---\n\n'+text if pre else text+'\n\n---\n\n'+block,encoding='utf-8')
    excluded={'runtime_tmp','supervisor_stdout.log','supervisor_stderr.log','analysis_watcher_stdout.log','analysis_watcher_stderr.log','analysis_stdout.log','analysis_stderr.log','analysis_seal.json'}
    files=[p for p in RUN.rglob('*') if p.is_file() and not any(part in excluded for part in p.parts) and p.suffix not in ('.tmp','.lock')]
    files += [ROOT/'scripts'/p for p in ('analyze_abstract_top1_execution.py','report_abstract_top1_execution.py','abstract_top1_review_notes.py','prepare_abstract_top1_interpretation.py')]
    save('analysis_seal.json',dict(at=stamp(),files={p.relative_to(ROOT).as_posix():sha(p) for p in files},real_model_calls=48,service_stopped=True))
    print(json.dumps(dict(correct={m:perf[m]['correct'] for m in METHODS},repaired=stats['repaired'],regressed=stats['regressed'],decision=decision,report=(OUT/'experiment_report.md').as_posix())))
if __name__=='__main__':main()
