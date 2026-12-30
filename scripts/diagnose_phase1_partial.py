"""Deterministic answer differences and visible-evidence diagnostics, not mind reading."""
from pathlib import Path
from collections import Counter,defaultdict
from fractions import Fraction as F
import json,re,ast,operator,hashlib
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/phase1_partial_analysis_v1'
TAXONOMY={
 'E1':'输出格式错误','E2':'收益规则遗漏或错误识别','E3':'条件判断错误','E4':'收益主体识别错误','E5':'输入变量绑定错误',
 'E6':'公式构建错误','E7':'纯算术计算错误','E8':'规则依赖传播错误','E9':'执行顺序错误','E10':'覆盖或互斥处理错误',
 'E11':'跨主体收益转移错误','E12':'收益聚合错误','E13':'快照/中间状态使用错误','E14':'查询范围理解错误','E15':'证据不足无法确定内部原因'}

def visible_arithmetic(text):
    prefix=text.split('<<<ANSWER>>>')[0] if '<<<ANSWER>>>' in text else text
    num=r'[+-]?\d+(?:\.\d+)?(?:/\d+)?'
    pattern=re.compile(r'(?<![\d.+*/×÷−\-(])('+num+r'(?:\s*[+*/×÷−-]\s*'+num+r'){1,5})\s*[=＝]\s*('+num+r')(?![\d./])(?!(?:\s*[+*/×÷−-]))')
    def exact(expr):
        def walk(node):
            if isinstance(node,ast.Constant) and type(node.value) in (int,float):return F(str(node.value))
            if isinstance(node,ast.UnaryOp) and isinstance(node.op,(ast.UAdd,ast.USub)):return walk(node.operand)*(1 if isinstance(node.op,ast.UAdd) else -1)
            if isinstance(node,ast.BinOp) and type(node.op) in (ast.Add,ast.Sub,ast.Mult,ast.Div):return {ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv}[type(node.op)](walk(node.left),walk(node.right))
            raise ValueError('Unreviewed arithmetic syntax')
        if len(expr)>120:raise ValueError('Unbounded equation')
        return walk(ast.parse(expr.replace('×','*').replace('÷','/').replace('−','-'),mode='eval').body)
    found=[]
    for m in pattern.finditer(prefix):
        previous=prefix[:m.start()].rstrip()
        if previous and previous[-1] in '0123456789.+*/×÷−-(':continue
        try:
            left,right=exact(m[1]),exact(m[2])
            if left!=right:found.append(dict(quote=m[0],start=m.start(),end=m.end(),correct_lhs=str(left),stated_rhs=str(right),evidence='explicit visible equation is arithmetically false; not a complete causal account'))
        except (ValueError,TypeError,ZeroDivisionError,SyntaxError,OverflowError):pass
    return found

def diagnose(samples,scored,predmap,gold,signatures,paired):
    from src.task_answer_protocol import inspect_response
    from src.answer_protocol import canonical
    from scripts.diagnose_deepseek_answers import differences
    from scripts.phase1_v04_templates import calculate
    from scripts.build_formal_candidate import reference
    templates={t['template_id']:t for t in json.loads((ROOT/'data/private_gold/benchmark_v1/templates.json').read_text(encoding='utf-8'))}
    sm={s['sample_id']:s for s in samples};bygroup=defaultdict(list)
    for cell,rr in scored.items():
        for r in rr:bygroup[cell,r['group_id']].append(r)
    ds='deepseek_official|deepseek-flash|';a={r['sample_id']:r for r in scored[ds+'direct']};b={r['sample_id']:r for r in scored[ds+'step_by_step']}
    cases=[];counts=Counter();candidates=Counter();local=Counter();refusals=[]
    for cell,rr in scored.items():
        for r in rr:
            sid=r['sample_id'];s=sm[sid];p=predmap[cell,sid];g=gold[sid];bad=visible_arithmetic(p['response_text']) if r['method']=='step_by_step' else []
            if not r['interpretable'] and re.search(r'无法(?:给出|回答|判断|计算)|不能确定|信息不足',p['response_text']):refusals.append(dict(cell=cell,sample_id=sid,text=p['response_text'],status='explicit abstention phrase flag; needs source review'))
            if r['semantic_correct'] and r['protocol_valid'] and not bad:continue
            detail=differences(s,p['response_text'],g['answer']);parsed=inspect_response(s,p['response_text']);codes=[];cand=[];evidence=[]
            if not r['protocol_valid']:codes.append('E1')
            if not r['semantic_correct'] and r['interpretable']:codes.append({'identification':'E2','condition':'E3','subject':'E4','binding':'E5','combined':'E12'}.get(r['task_type'],'E15'))
            if not r['semantic_correct'] and not r['interpretable'] and 'E15' not in codes:codes.append('E15')
            if bad:local['E7']+=1;evidence.extend(bad)
            internal='E7_visible_equation_error' if bad else 'E15'
            t=templates[s['rule_template_id']];env={};amounts={};program_payoffs=None
            if s['wording_id']=='canonical':
                env={k:F(x) if type(x) is int else x for k,x in s['game_state'].items()}
                for rule in t['rules']:
                    active=bool(calculate(rule['condition'],env));value=calculate(rule['formula'],env) if active else F(0);env[rule['role']]=value;amounts[t['role_to_id'][rule['role']]]=value
                program_payoffs={q:sum((env[x['role']] for x in t['rules'] if x['target']==q),F(0)) for q in t['participants']}
                assert program_payoffs=={q:F(v) for q,v in g['gold_payoffs'].items()}
            if parsed['interpretable'] and not r['semantic_correct']:
                answer=parsed['answer'];expected=canonical(s,g['answer'])
                if r['task_type']=='identification':
                    extra=detail['evidence'].get('extra_rule_ids',[])
                    lookup={t['role_to_id'][x['role']]:x for x in t['rules']}
                    evidence.append(dict(extra_selected_rule_roles=[dict(rule_id=x,role=lookup[x]['role'],target=lookup[x]['target'],condition=lookup[x]['condition']) for x in extra],omitted_active_zero_rules=[x for x in detail['evidence'].get('missing_rule_ids',[]) if x in amounts and amounts[x]==0]))
                    if extra:cand.append(dict(code='E14',pattern='Extra selected rule(s): inspect whether target/scope misunderstood; answer alone does not establish cause'))
                if r['task_type']=='single':
                    matches=[rid for rid,val in amounts.items() if val==answer]
                    if matches:cand.append(dict(code='E14',pattern='Wrong numeric answer coincides with other reference ledger item(s)',matching_rule_ids=matches))
                    if answer in [F(v) for v in g['gold_payoffs'].values()]:cand.append(dict(code='E14',pattern='Wrong single-item answer equals a final payoff; candidate scope substitution only'))
                if r['task_type']=='combined':
                    if sorted(answer.values())==sorted(expected.values()):cand.append(dict(code='E11',pattern='Payoff multiset preserved but participant assignment differs; candidate binding/transfer error'))
                    variant=t['variant']
                    if variant>=3 and env:
                        base={q:env['base_'+q] for q in t['participants']}
                        if answer==base:cand.append(dict(code='E13',pattern='Entire wrong answer equals fixed pre-settlement snapshot; omitted extension is a candidate, not proven cause'))
                        if variant==5:
                            wrongfloor={q:v+(F(s['game_state']['settle_minimum']) if v<s['game_state']['settle_minimum'] else 0) for q,v in base.items()}
                            if answer==wrongfloor:cand.append(dict(code='E10',pattern='Wrong map equals adding floor instead of replacement; diagnostic numerical match only'))
                    if variant in (6,7) and s['wording_id']=='canonical':
                        swapped=reference(s['game_type'],13-variant,s['game_state'])
                        if answer==swapped:cand.append(dict(code='E9',pattern='Wrong map exactly equals counterpart tax/grant ordering; numerical candidate explanation only'))
            group=bygroup[cell,r['group_id']];single=[x for x in group if x['task_type']=='single'];single_ok=bool(single and all(x['semantic_correct'] for x in single))
            bothwrong=sid in a and sid in b and not a[sid]['semantic_correct'] and not b[sid]['semantic_correct']
            introduced=r['method']=='step_by_step' and sid in a and a[sid]['semantic_correct'] and not r['semantic_correct']
            record=dict(**r,question=s['question'],rules=s['natural_language_rules'],game_state=s['game_state'],participants=s['participants'],reference_answer=g['answer'],reference_payoffs=g['gold_payoffs'],reference_trace=g['trace'],reference_component=g['selected_component'],reference_binding_field=g['binding_field'],raw_response=p['response_text'],observable_codes=list(dict.fromkeys(codes)),primary_observable=codes[0] if codes else 'visible_trace_only',secondary_observable=codes[1:],internal_cause=internal,internal_cause_scope='Only visible statement verified; overall internal reasoning unknown' if bad else 'Unknown; final-answer mismatch cannot establish formula/arithmetic/dependency cause',answer_difference=detail['evidence'],local_evidence=evidence,candidate_explanations=cand,confidence='high for answer/format mismatch and explicit arithmetic contradiction; candidate explanations unconfirmed',same_group_evidence=[dict(sample_id=x['sample_id'],task=x['task_type'],correct=x['semantic_correct']) for x in group],measured_single_correct_combined_wrong=r['task_type']=='combined' and not r['semantic_correct'] and single_ok,both_prompts_wrong=bothwrong,stepwise_introduced_error=introduced)
            cases.append(record);counts.update(codes)
            for code in {x['code'] for x in cand}:candidates[code]+=1
    cases.sort(key=lambda c:(c['sample_id'],c['cell']))
    selected={}
    selectors={
        'output_protocol':lambda c:'E1' in c['observable_codes'],
        'rule_identification':lambda c:'E2' in c['observable_codes'],
        'single_correct_combined_wrong':lambda c:c['measured_single_correct_combined_wrong'],
        'condition_or_propagation':lambda c:not c['semantic_correct'] and ('E3' in c['observable_codes'] or 'conditional_propagation' in c['interaction_type']),
        'subject_or_binding':lambda c:any(x in c['observable_codes'] for x in ['E4','E5']),
        'tax_redistribution':lambda c:not c['semantic_correct'] and int(c['rule_template_id'].rsplit('-v',1)[1])==4,
        'order_sensitive':lambda c:not c['semantic_correct'] and 'order_sensitive' in c['interaction_type'],
        'snapshot':lambda c:not c['semantic_correct'] and 'snapshot' in c['interaction_type'],
        'both_prompts_wrong':lambda c:c['both_prompts_wrong'],
        'stepwise_introduced':lambda c:c['stepwise_introduced_error'],
        'explicit_arithmetic_contradiction':lambda c:c['internal_cause']=='E7_visible_equation_error'}
    for name,test in selectors.items():
        matches=[c for c in cases if c['provider']=='deepseek_official' and test(c)]
        selected[name]=dict(available=len(matches),selection='lexicographic first sample_id and cell, no method-support optimization',case=matches[0] if matches else None)
    for name,rr in [('error_cases.jsonl',cases),('human_review_candidates.jsonl',[dict(sample_id=c['sample_id'],cell=c['cell'],source_raw_path=c['source_raw_path'],reference_answer=c['reference_answer'],candidate_explanations=c['candidate_explanations'],local_evidence=c['local_evidence'],review_reason='Confirm or reject numerical candidate explanation; distinguish cause from observable result',proposed_internal_cause=c['internal_cause']) for c in cases if not c['semantic_correct']]),('explicit_abstention_review.jsonl',refusals)]:
        (OUT/name).write_text(''.join(json.dumps(r,ensure_ascii=False,default=str)+'\n' for r in rr),encoding='utf-8')
    (OUT/'representative_cases.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2,default=str),encoding='utf-8')
    summary=dict(taxonomy=TAXONOMY,observed_counts=dict(counts),visible_local_error_counts=dict(local),candidate_match_counts=dict(candidates),case_responses=len(cases),explicit_abstention_phrase_flags=len(refusals),
        observable_counts_by_cell={cell:dict(Counter(code for c in cases if c['cell']==cell for code in c['observable_codes'])) for cell in scored},
        observed_counts_by_task={task:dict(Counter(code for c in cases if c['task_type']==task for code in c['observable_codes'])) for task in sorted({s['task_type'] for s in samples})},
        rules='Multi-label phenomena; E12 combined-result mismatch is not confirmed aggregation cause. E6/E8/E9/E10/E11/E13/E14 not diagnosed from final numbers alone; pattern matches remain candidates; E15 is uncertainty, not a discovered mechanism.',
        measured_single_correct_combined_wrong=sum(c['measured_single_correct_combined_wrong'] for c in cases if c['provider']=='deepseek_official'),both_prompts_wrong_distinct=len({c['sample_id'] for c in cases if c['provider']=='deepseek_official' and c['both_prompts_wrong']}))
    (OUT/'error_summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
