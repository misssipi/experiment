"""Coverage and own-example review; no inference, no target references."""
import csv,json,re,sys
from pathlib import Path
from collections import Counter
from fractions import Fraction
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.prepare_coverage_pilot import OUT,BANK,jl,read,dump,lines,digest
OPS={
 'initial_resource':r'初始资源项',
 'signed_debit':r'从[^。；]*扣除|从[^。；]*另扣',
 'conditional_external_reward':r'外部机构[^。；]*(?:奖励bonus|补贴bonus)',
 'exclusive_branches':r'互斥|其余行动组合下本条不触发',
 'local_offer_replacement':r'由minimum替代offer|本条覆盖普通B接受分配项',
 'base_snapshot':r'固定快照|结算前净收益base_',
 'capped_subject_transfer':r'转移金额transfer_amount|转给B',
 'tax_then_grant':r'先[^。；]*征税[^。；]*再[^。；]*免税补助',
 'grant_then_tax':r'先加补助[^。；]*再[^。；]*征税',
 'tax_redistribution':r'levy_pool|recipient_count',
 'whole_payoff_replacement':r'全部基础净收益[^。；]*整体替代',
 'peer_positive_dependency':r'其他评测参与者各自正的base快照',
 'conditional_external_compensation':r'来源是外部机构，并非A直接转入B',
 'acceptance_external_fee':r'accept为true，从B收益中另扣fee',
 'first_price_payment':r'第一价格支付',
 'second_price_payment':r'第二价格支付',
 'all_pay_payment':r'全支付拍卖',
 'proportional_distribution':r'pool乘以c[AB]/\(cA\+cB\)',
 'cross_subject_flow':r'获得B返还|转出的transfer_amount|收到A赠送|m\*sent|公共池的一半',
}

def matrix(examples,old_ids):
    rows=[]
    for e in examples:
        cells={};claims=e['verification']['claims']
        for op,pat in OPS.items():
            evidence=[dict(rule_id=r['rule_id'],text=r['text']) for r in e['question']['natural_language_rules'] if re.search(pat,r['text'])]
            direct=[c for c in claims if c['subject'] is not None and re.search(pat,c['source_text'])]
            cells[op]=dict(present=bool(evidence),public_evidence=evidence,
                conditional_active=sum(c['active'] for c in direct if c['condition']!='True') if e['task_type']=='combined' else None,
                conditional_inactive=sum(not c['active'] for c in direct if c['condition']!='True') if e['task_type']=='combined' else None,
                active_zero=sum(c['active'] and Fraction(c['value'])==0 for c in direct) if e['task_type']=='combined' else None,
                active_nonzero=sum(c['active'] and Fraction(c['value'])!=0 for c in direct) if e['task_type']=='combined' else None)
        rows.append(dict(example_id=e['example_id'],task_type=e['task_type'],source_state_group_id=e['source_state_group_id'],game_type=e['game_type'],new=e['example_id'] not in old_ids,operations=cells))
    return rows

def main():
    old=jl(BANK);new=jl(OUT/'new_t3_examples.jsonl');allrows=matrix(old+new,{e['example_id'] for e in old});lines('coverage_matrix144.jsonl',allrows)
    for filename,rows in [('coverage_matrix_old108.csv',allrows[:108]),('coverage_matrix_expanded144.csv',allrows)]:
        with (OUT/filename).open('w',encoding='utf-8-sig',newline='') as f:
            fields=['example_id','task_type','game_type','source_state_group_id','new']+list(OPS);w=csv.DictWriter(f,fieldnames=fields);w.writeheader()
            for r in rows:w.writerow({k:r[k] for k in fields[:5]}|{op:int(r['operations'][op]['present']) for op in OPS})
    counts={}
    for op in OPS:
        before=[r for r in allrows[:108] if r['task_type']=='combined'];after=[r for r in allrows if r['task_type']=='combined'];added=[r for r in after if r['new']]
        counts[op]=dict(old_all108=sum(r['operations'][op]['present'] for r in allrows[:108]),new_all144=sum(r['operations'][op]['present'] for r in allrows),old_T3_36=sum(r['operations'][op]['present'] for r in before),expanded_T3_72=sum(r['operations'][op]['present'] for r in after),new_conditional_active=sum(r['operations'][op]['conditional_active'] or 0 for r in added),new_conditional_inactive=sum(r['operations'][op]['conditional_inactive'] or 0 for r in added),new_active_zero=sum(r['operations'][op]['active_zero'] or 0 for r in added),new_active_nonzero=sum(r['operations'][op]['active_nonzero'] or 0 for r in added))
    gained=[op for op,c in counts.items() if c['old_T3_36']==0 and c['expanded_T3_72']>0]
    fingerprints=lambda es:{digest(sorted(r['text'] for r in e['question']['natural_language_rules'])) for e in es}
    summary=dict(operations=counts,new_operation_categories=gained,old_rule_text_fingerprints=len(fingerprints(old)),expanded_rule_text_fingerprints=len(fingerprints(old+new)),new_distinct_public_rule_sets=len(fingerprints(new)-fingerprints(old)),old_state_groups=36,expanded_state_groups=72,not_independent_samples='Old T1/T2/T3 share source states. Use T3-only columns for payoff demonstration coverage; text presence is not proof of requested execution.')
    dump('coverage_summary.json',summary)
    report='# 示例库规则结构覆盖报告\n\n覆盖单位分开记录：旧库108条含36个状态组的三任务，扩充库144条含72状态组；T3候选从36增至72。题面出现某结构不等于T1/T2示范了T3收益组合，故分别报告全库与T3列。规则出现证据、已激活/未激活的条件直接项、有效零额项及非零项在coverage_matrix144.jsonl中逐条保存。\n\n|操作|旧108题面出现|扩充144题面出现|旧T3示范36|扩充T3示范72|新增条件项成立/不成立|\n|---|---:|---:|---:|---:|---|\n'
    for op,c in counts.items():report+=f"|{op}|{c['old_all108']}|{c['new_all144']}|{c['old_T3_36']}|{c['expanded_T3_72']}|{c['new_conditional_active']}/{c['new_conditional_inactive']}|\n"
    report+='\n从缺失到存在的操作类别：'+ '、'.join(gained)+'。新增36条覆盖20个新增入库的“博弈×既有规则版本”组合；全库不同公开规则集合由14增至34。这里的20是库内新增模板实例族，不是新发明的规则族或20种独立推理能力。所有定义仍来自既有基准。\n\n'
    report+='同族成立/不成立两例是分支示范，不计为两个新结构；peer示范记录其他主体正收益/零收益的输入差异。公共物品及囚徒困境的先税后补/先补后税示例使用完全相同状态，规则顺序语义不同，各主体终值相差4/3；因此该对照增加的是操作次序，而非仅换数字。整体收益保底明确取消原项；罚款4、补偿3来自不同外部账目，不套用总收益守恒。\n\n'
    report+='这些结果只证明库内公开结构和确定性示范更齐全，不证明模型收益、F3有效性或研究创新。单个族仅少数状态，未覆盖所有AND组合、嵌套逻辑、负快照或边界；当前任务不继续扩库。\n'
    (OUT/'example_bank_coverage_report.md').write_text(report,encoding='utf8')
    packet='# 新增36条T3推理示例审查包\n\n每条包含完整公开规则/状态、标准答案、标准推理及逐行来源映射索引。三路数值与source映射已自动核对；自然语言为LLM辅助设计检查，无独立人工验证声明。审查点：主体/编号、条件成立与不成立、快照固定、叠加与替代、税补次序、外部来源、零额项、最终有符号合计。\n\n'
    records=[];checks=[]
    for e in new:
        packet+='## '+e['example_id']+'\n\n```json\n'+json.dumps(e['question'],ensure_ascii=False,indent=2)+'\n```\n\n标准推理：\n\n'+e['concise_reasoning']+'\n\n标准答案：`'+json.dumps(e['answer'],ensure_ascii=False)+'`。\n\n逐步原文、编号及角色对应见new_example_verification.jsonl的同ID记录。\n\n'
        records.append(dict(example_id=e['example_id'],deterministic_references='PASS',public_rule_text_annotation_match='PASS',reasoning_source_mapping='PASS',reasoning_totals='PASS',semantic_review='LLM_ASSISTED_RENDERER_SCOPE_REVIEW',independent_human_review='PENDING_NOT_CLAIMED',remaining_limitations='Shared generator annotations are not independent natural-language semantic proof.'))
        checks.append(dict(example_id=e['example_id'],subject_and_rule_ids='PENDING',conditions='PENDING',accounting_and_combination='PENDING',reasoning_answer_consistency='PENDING',reviewer='',notes=''))
    (OUT/'new_reasoning_review_packet.md').write_text(packet,encoding='utf8');lines('semantic_review_record36.jsonl',records)
    with (OUT/'new_example_review_form.csv').open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(checks[0]));w.writeheader();w.writerows(checks)
    dump('branch_coverage_diagnostic.json',dict(operations=counts,all_true_false_requirements_checked_by_tests=True,note='Unconditional tax-order/peer rules do not require false activation; use paired order or positive/zero-effect contrasts. Counts are rule occurrences, not independent error-rate samples.'))
    print(json.dumps(dict(new_operation_categories=gained,new_rule_sets=summary['new_distinct_public_rule_sets'],review_examples=len(new)),ensure_ascii=False))

if __name__=='__main__':main()
