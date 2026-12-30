"""Read-only review of unchanged public target texts and historical retrieval.

Retains the earlier human-review preparation request alongside V2 rendering.
Counterfactual feature removal is an inspection calculation, never an update to F3.
"""
import json
import re
import sys
from pathlib import Path
from collections import Counter

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.fewshot_retrieval import Retriever, public_question, public_features, grams, retrieval_text, jaccard
from scripts.build_fewshot_v2 import question
OLD=ROOT/'results/fewshot_feasibility_v1';OUT=ROOT/'results/fewshot_feasibility_v2'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def jl(p):return [json.loads(l) for l in p.read_text(encoding='utf8').splitlines() if l.strip()]
def md(n,s):(OUT/n).write_text(s+'\n',encoding='utf8')
def normalized(q):return {re.sub(r'\d+','#',r['text']) for r in q['natural_language_rules']}

def main():
    bank=jl(OLD/'fewshot_example_bank.jsonl');byid={e['example_id']:e for e in bank};dev=jl(OLD/'new_development_public.jsonl');targets={s['sample_id']:s for s in dev}
    choices={r['sample_id']:r for r in jl(OLD/'retrieval_all36.jsonl')};nearest=read(OLD/'data_isolation_metrics.json')['nearest_bank_rules']
    rows=[]
    for n in nearest:
        s=targets[n['sample_id']];picked=choices[s['sample_id']]['selections']['F2']
        rows.append(dict(n,game_type=s['game_type'],task_type=s['task_type'],group_id=s['group_id'],stratum='high_rule_overlap' if n['normalized_rule_set_jaccard']>=.5 else 'lower_rule_overlap',actual_F2=[{'example_id':x['example_id'],'rule_text_jaccard':jaccard(normalized(s),normalized(byid[x['example_id']]['question']))} for x in picked]))
    (OUT/'near_duplicate_groups.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    out=['# 规则近重复人工审查（保持36题原面板）','','采用历史既定指标：对整条规则文本的数字归一化、忽略规则编号和顺序，取集合Jaccard=交集条数/并集条数。不是TF-IDF余弦或F3粗标签Jaccard，也不等于语义等价证明。以库内最近同任务题的J≥0.5分组，高近重复30题、较低6题；阈值是已有审计描述口径。后续只作探索性分层，低组6题全部在auction，任务/博弈混杂严重，不能称严格独立测试。','','| 目标 | 状态组 | 近重复组 | 最近规则J | 实际F2 Top-2规则J |','| --- | --- | --- | --- | --- |']
    for r in rows:out.append('| '+r['sample_id']+' | '+r['group_id']+' | '+r['stratum']+' | '+f'{r["normalized_rule_set_jaccard"]:.3f}'+' | '+', '.join(f'{x["rule_text_jaccard"]:.3f}' for x in r['actual_F2'])+' |')
    focus=[f'fsdev-{g}-g00-combined' for g in ['public_goods','trust','ultimatum','prisoners_dilemma','dictator']]+['fsdev-public_goods-g01-identification']
    for sid in focus:
        s=targets[sid];out+=['','## '+sid,'','### 目标完整题面','',question(public_question(s))]
        for picked in choices[sid]['selections']['F2']:
            e=byid[picked['example_id']];a,b=normalized(s),normalized(e['question']);intersection=a&b
            out+=['','### F2示例 '+e['example_id'],'',question(e['question']),'','规则J计算：'+str(len(intersection))+'/'+str(len(a|b))+'='+f'{jaccard(a,b):.6f}'+'。','', '目标独有规则文本：']+['- '+t for t in sorted(a-b)]+['','示例独有规则文本：']+['- '+t for t in sorted(b-a)]
            changes={k:{'target':s['game_state'].get(k),'example':e['question']['game_state'].get(k)} for k in sorted(set(s['game_state'])|set(e['question']['game_state'])) if s['game_state'].get(k)!=e['question']['game_state'].get(k)}
            out+=['','参与者：目标'+str(s['participants'])+'；示例'+str(e['question']['participants'])+'。状态差异：`'+json.dumps(changes,ensure_ascii=False)+'`。','', '公开语义判断：归一化后仍有上述条款增删，因此并非仅数值替换或规则编号重命名。当前目标v1在基础主干上增加了条件奖励/费用或改变支付机制，新增条款改变条件、收支主体或金额定义；大量基础条款仍相同，不应据新增条款就宣称结构独立。该判断只依据公开原文；未读取目标Gold或推理轨迹。','人工近重复结论：□主要主干复用 □存在实质扩展 □需进一步核对；理由：________。']
    md('fewshot_near_duplicate_review.md','\n'.join(out))
    retriever=Retriever(bank);case_rows=jl(OLD/'retrieval_cases.jsonl');review=['# 12组检索案例人工审查','','保留历史F1/F2/F3与0.5/0.5混合权重，不为本轮108调用采用F3。目标仅用公开题面；候选池为同任务36条，原始得分完整列出。下列假性“覆盖/追加”诊断只移除B侧已有离线审计明确误报标签以查看排序敏感性，不改目标特征、不用目标Gold、不写回F3或选择清单，不提出新权重。','','已知误报来自基础快照“生效收益项相加”“不应用任何…整体保底覆盖限制”等范围说明。前者不是外部追加奖励，后者是排除说明，不是当前模板实际覆盖规则。bank中36条存在override误报、36条存在addition误报，均在public_goods/trust-v3。']
    diagnostics=[]
    for case in case_rows:
        sid=case['sample_id'];s=targets[sid];q=public_question(s);qv=retriever.vector(grams(retrieval_text(q)));qf=public_features(q);pool=[]
        for i,e in enumerate(bank):
            if e['task_type']!=s['task_type']:continue
            cos=sum(v*retriever.vectors[i].get(k,0) for k,v in qv.items());fs=set(retriever.features[i]);fp={t for t in ('override','addition') if t in fs and t not in e['rule_features']};jac=jaccard(qf,fs);shadow=jaccard(qf,fs-fp)
            pool.append({'example_id':e['example_id'],'cosine':cos,'jaccard':jac,'F3':.5*cos+.5*jac,'known_bank_false_positives':sorted(fp),'inspection_only_F3_without_known_bank_FP':.5*cos+.5*shadow})
        original=sorted(pool,key=lambda r:(-r['F3'],r['example_id']));shadow=sorted(pool,key=lambda r:(-r['inspection_only_F3_without_known_bank_FP'],r['example_id']))
        ranks={r['example_id']:i+1 for i,r in enumerate(original)};shadow_ranks={r['example_id']:i+1 for i,r in enumerate(shadow)}
        for row in pool:row.update(original_rank=ranks[row['example_id']],inspection_only_rank=shadow_ranks[row['example_id']])
        top_before=[r['example_id'] for r in original[:2]];top_after=[r['example_id'] for r in shadow[:2]]
        assert top_before==[r['example_id'] for r in choices[sid]['selections']['F3']]
        diagnostics.append({'sample_id':sid,'ranking_changed_candidates':sum(r['original_rank']!=r['inspection_only_rank'] for r in pool),'F3_top2_changed_in_inspection':top_before!=top_after,'original_top2':top_before,'inspection_only_top2':top_after,'candidates':pool})
        review+=['','## '+sid,'',question(q),'','目标公开特征证据：`'+json.dumps(qf,ensure_ascii=False)+'`','', '### 原始选择','', '| 方法 | 最终Top-2（有序） |','| --- | --- |']
        for method,rs in choices[sid]['selections'].items():review.append('| '+method+' | '+'；'.join(x['example_id'] for x in rs)+' |')
        review+=['','### 同任务候选池与误报敏感性','', '| 示例ID | 余弦 | 结构J | F3得分 | 已知B误报 | 原排序→诊断排序 |','| --- | --- | --- | --- | --- | --- |']
        for r in original:review.append('| '+r['example_id']+' | '+f'{r["cosine"]:.4f} | {r["jaccard"]:.4f} | {r["F3"]:.4f}'+' | '+(','.join(r['known_bank_false_positives']) or '无已确认项')+' | '+str(r['original_rank'])+'→'+str(r['inspection_only_rank'])+' |')
        review+=['','仅审查计算：候选排序变化'+str(diagnostics[-1]['ranking_changed_candidates'])+'条；Top-2有序列表'+('变化' if top_before!=top_after else '不变')+'。这只定位误报的排序影响，不是改进算法效果证据；原F3、F2及正式选择均保持。']
        selected=sorted({x['example_id'] for rs in choices[sid]['selections'].values() for x in rs})
        for eid in selected:
            e=byid[eid];review+=['','### 被选示例完整题面 '+eid,'',question(e['question']),'','公开结构特征及原文span：`'+json.dumps(e['public_rule_features'],ensure_ascii=False)+'`']
    (OUT/'retrieval_review_diagnostics.json').write_text(json.dumps(diagnostics,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    review.insert(4,'12案例中，误报诊断移除使候选排序变化的目标数：'+str(sum(d['ranking_changed_candidates']>0 for d in diagnostics))+'；使Top-2有序列表变化的目标数：'+str(sum(d['F3_top2_changed_in_inspection'] for d in diagnostics))+'。如Top-2不变，也不能说误报对所有候选排序无影响。')
    md('fewshot_retrieval_review.md','\n'.join(review))
    packet=(OUT/'fewshot_pilot_selected_examples_review.md').read_text(encoding='utf8')
    md('fewshot_human_review_packet.md','# 人工审查总包（V2）\n\n实际入提示36条覆盖六博弈×三任务，每层2条，满足至少18条分层展示；另附九个较复杂的重点渲染例。全部逐条人工结论待填写，不自动放行。\n\n'+packet+'\n\n'+(OUT/'representative_semantic_review.md').read_text(encoding='utf8'))
    print(json.dumps({'near_duplicate_cases':len(focus),'near_duplicate_rows':len(rows),'retrieval_review_cases':len(diagnostics),'shadow_top2_changes':sum(d['F3_top2_changed_in_inspection'] for d in diagnostics),'target_Gold_read':False,'retriever_changed':False},ensure_ascii=False))

if __name__=='__main__':main()
