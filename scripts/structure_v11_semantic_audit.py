"""LLM-authored public-clause audit rubric, separate from retrieval features.

Never imports a retriever or reads similarity scores. Exact clause evidence is
a sufficient match certificate, not a complete natural-language equivalence
decision. Mixed differences and unmatched analogies remain Unknown.
"""
import re

POLICIES={
 'acceptance_external_fee':r'accept为true，从B收益中另扣fee',
 'threshold_external_reward':r'外部机构[^。；]*(?:奖励bonus|补贴bonus)',
 'first_price_payment':r'第一价格支付',
 'tax_redistribution':r'levy_pool|recipient_count',
 'whole_payoff_floor':r'全部基础净收益[^。；]*整体替代',
 'tax_before_grant':r'先[^。；]*征税[^。；]*再[^。；]*免税补助',
 'grant_before_tax':r'先加补助[^。；]*再[^。；]*征税',
 'peer_positive_matching':r'其他评测参与者各自正的base快照',
 'conditional_external_compensation':r'来源是外部机构，并非A直接转入B',
}

def normalized(text):
    # Only the explicitly declared base-stage heading is ignored. Conditions,
    # signs, subject names, zero semantics and all numeric literals are retained.
    return re.sub(r'\s+','',text.removeprefix('基础阶段：'))

def evidence(q):return [dict(rule_id=r['rule_id'],text=r['text']) for r in q['natural_language_rules']]

def focus(q):
    m=re.search(r'编号规则(R\d+)',q['question'])
    return next((r['text'] for r in q['natural_language_rules'] if m and r['rule_id']==m.group(1)),None)

def task_scope(q,task):
    if task!='identification':return q
    target=re.search(r'目标参与者为([^。]+)',q['question'])
    if not target:return q  # Unknown scope, retain rather than infer an answer.
    who=target.group(1);rules=[]
    for r in q['natural_language_rules']:
        text=r['text'].removeprefix('基础阶段：')
        # Identify the stated recipient/cost owner, never the active branch.
        direct=text.split('，',1)[1] if re.search(r'仅当|只有|如果|若',text) and '，' in text else text
        owners=[p for p in q['participants'] if re.search(r'从'+re.escape(p)+r'|(?:给|另给)'+re.escape(p)+r'|^'+re.escape(p)+r'(?:的|获得|收到|无条件|向|结算)',direct)]
        helper=bool(re.search(r'只计算|只定义中间量|只定胜者|只算金额|不计收益|本条只算',text))
        if who in owners or helper or not owners:rules.append(r)
    return dict(q,natural_language_rules=rules)

def policies(q):
    return {name:[r for r in evidence(q) if re.search(pat,r['text'])] for name,pat in POLICIES.items() if any(re.search(pat,r['text']) for r in q['natural_language_rules'])}

def contracts(q):
    base={};settlement={}
    for r in evidence(q):
        t=r['text'];key=normalized(t)
        # Explicit public settlement terms, not a hidden variant/template ID.
        if re.search(r'结算前净收益|结算顺序|base_[ABC]|recipient_count|levy_pool|penalty_amount|settle_grant|其他评测参与者各自正的base',t) and not t.startswith('基础阶段：'):
            settlement[key]=r
        else:
            # A base item can carry an explicit floor override suffix.
            parts=t.split(' 但当',1)
            base[normalized(parts[0])]=dict(r,text=parts[0])
            if len(parts)==2:settlement[normalized('但当'+parts[1])]=dict(r,text='但当'+parts[1])
    return base,settlement

def pair_assessment(q,task,examples):
    if task=='single':
        f=focus(q);matched=[];notmatched=[]
        for e in examples:
            other=focus(e['question']);row=dict(example_id=e['example_id'],target_clause=f,example_clause=other)
            (matched if f and other and normalized(f)==normalized(other) else notmatched).append(row)
        return dict(axes={'exact_asked_clause_matches':len(matched)},matches=matched,unmatched=notmatched,
                    clause_equivalence='Exact positive certificate only; other semantic analogies Unknown')
    tb,ts=contracts(task_scope(q,task));eb={};es={}
    for e in examples:
        b,s=contracts(task_scope(e['question'],task));eb.update(b);es.update(s)
    return dict(axes=dict(base_covered=len(set(tb)&set(eb)),base_unrelated=-len(set(eb)-set(tb)),settlement_covered=len(set(ts)&set(es)),settlement_unrelated=-len(set(es)-set(ts))),
                target_missing_base=[tb[k] for k in sorted(set(tb)-set(eb))],example_unrelated_base=[eb[k] for k in sorted(set(eb)-set(tb))],target_missing_settlement=[ts[k] for k in sorted(set(ts)-set(es))],example_unrelated_settlement=[es[k] for k in sorted(set(es)-set(ts))],
                clause_equivalence='LLM-assisted literal contract review; unrelated means absent from target, not necessarily conflicting')

def compare(q,task,left,right):
    a=pair_assessment(q,task,left);b=pair_assessment(q,task,right)
    aid=[e['example_id'] for e in left];bid=[e['example_id'] for e in right]
    if aid==bid:verdict='tie';reason='Same examples and order.'
    elif set(aid)==set(bid):verdict='tie';reason='Same examples; order changes. Semantic set match equal, order effect Unknown.'
    elif task=='single':
        ac=a['axes']['exact_asked_clause_matches'];bc=b['axes']['exact_asked_clause_matches']
        if bc>ac:verdict='improved';reason='More demonstrations ask the same public numbered-clause procedure; no claim about final accuracy.'
        elif ac>bc:verdict='regressed';reason='Lost demonstrations of the exact public requested clause.'
        elif ac==bc==2:verdict='tie';reason='Both pairs demonstrate the same requested clause.'
        else:verdict='Unknown';reason='Neither pair has a decisive exact-clause advantage; analogies not resolved.'
    else:
        ds=[b['axes'][k]-a['axes'][k] for k in a['axes']]
        if all(d==0 for d in ds):verdict='tie';reason='Equal normalized public contract coverage and unrelated clauses; state-specific branch suitability not adjudicated.'
        elif all(d>=0 for d in ds):verdict='improved';reason='At least one public contract dimension improves with no dimension worsening.'
        elif all(d<=0 for d in ds):verdict='regressed';reason='At least one public contract dimension worsens with no dimension improving.'
        else:verdict='Unknown';reason='Gains and losses across base/settlement contract dimensions; no scalar score resolves the tradeoff.'
    return dict(verdict=verdict,reason=reason,F2=a,F3=b,order_changed=aid!=bid,set_changed=set(aid)!=set(bid),
                review_type='LLM_ASSISTED_PUBLIC_CLAUSE_RUBRIC_DETERMINISTIC_APPLICATION',independent_human_validation=False,
                limitation='Exact text normalization is conservative and incomplete; not a blinded human or independent semantic model. No retrieval scores used.')

def coverage(q,task,bank,selected):
    pool=[e for e in bank if e['task_type']==task]
    exact=[];missing={}
    if task=='single':
        f=focus(q)
        exact=[e['example_id'] for e in pool if f and focus(e['question']) and normalized(f)==normalized(focus(e['question']))]
        # Only mark an operation absent when it is explicitly required by the
        # asked clause; full-context absence is not a T2 scope failure.
        fq=dict(q,natural_language_rules=[dict(rule_id='FOCUS',text=f)]) if f else q
        needed=policies(fq)
    else:
        scoped=task_scope(q,task);needed=policies(scoped);qb,qs=contracts(scoped)
        # Compare normalized keys, not shuffled IDs embedded in evidence values.
        exact=[e['example_id'] for e in pool if tuple(set(x) for x in contracts(task_scope(e['question'],task)))==tuple(set(x) for x in (qb,qs))]
    for name,spans in needed.items():
        if not any(name in policies(e['question']) for e in pool):missing[name]=spans
    if exact:status='SUITABLE_EXACT_PUBLIC_PROCEDURE_EXISTS'
    elif missing:status='LIBRARY_MISSING_EXPLICIT_REQUIRED_OPERATION'
    else:status='Unknown_NO_EXACT_CERTIFICATE_ANALOGIES_UNRESOLVED'
    return dict(status=status,exact_candidates=exact,missing_essential_operations=missing,
                selected_exact={m:[i for i in ids if i in exact] for m,ids in selected.items()},
                retrieval_miss={m:bool(exact) and not any(i in exact for i in ids) for m,ids in selected.items()},
                distinction='Library gap and retriever miss may coexist for partial scopes; no adequacy inferred from F3 score.')
