"""Reproducible OFFLINE construction/audit. Never imports any model client.

Only historical exposed benchmark gold and development references are read.
No sealed independent final set is located or opened.
"""
import ast
import copy
import hashlib
import json
import re
import statistics
import sys
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.build_formal_candidate import template, state_rows, reference, ledger, validate
from scripts.phase1_v04_templates import calculate, annotate
from src.fewshot_retrieval import PUBLIC_KEYS, PATTERNS, public_question, public_features, retrieval_text, grams, jaccard, Retriever, present

OUT = ROOT/'results/fewshot_feasibility_v1'
GAMES = ('public_goods', 'trust', 'ultimatum', 'prisoners_dilemma', 'dictator', 'auction')
TASKS = ('identification', 'single', 'combined')
SEED = 20261222

def read(p): return json.loads((ROOT/p).read_text(encoding='utf8'))
def jl(p): return [json.loads(l) for l in (ROOT/p).read_text(encoding='utf8').splitlines() if l.strip()]
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(d): return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
def dump(n, d): (OUT/n).write_text(json.dumps(d, ensure_ascii=False, indent=2)+'\n', encoding='utf8')
def lines(n, rows): (OUT/n).write_text(''.join(json.dumps(r, ensure_ascii=False)+'\n' for r in rows), encoding='utf8')
def md(n, s): (OUT/n).write_text(s+'\n', encoding='utf8')
def signature(s): return digest({'rules': sorted(r['text'] for r in s['natural_language_rules']), 'state': s['game_state']})
def normalized_rules(s): return sorted(re.sub(r'\d+', '#', r['text']) for r in s['natural_language_rules'])

def computations(sample):
    game = sample['game_type']; v = int(sample['rule_template_id'].rsplit('v', 1)[1])
    t = template(game, v); state = sample['game_state']; validate(game, v, state)
    mapping = {}
    for r in t['rules']:
        matches = [x['rule_id'] for x in sample['natural_language_rules'] if x['text'] == r['text']]
        if len(matches) != 1: raise ValueError('No unambiguous original-text annotation match')
        mapping[r['role']] = matches[0]
    env = {k: Fraction(v) if type(v) is int else v for k, v in state.items()}
    claims = []; totals = {p: Fraction(0) for p in t['participants']}
    for r in t['rules']:
        names = sorted({n.id for n in ast.walk(ast.parse(r['condition']+' or ('+r['formula']+')', mode='eval')) if isinstance(n, ast.Name) and n.id in env})
        enabled = bool(calculate(r['condition'], env))
        value = calculate(r['formula'], env) if enabled else Fraction(0)
        claim = {'rule_id': mapping[r['role']], 'role': r['role'], 'source_text': r['text'], 'subject': r['target'], 'condition': r['condition'], 'expression': r['formula'], 'active': enabled, 'value': str(value), 'bindings': {k: str(env[k]) for k in names}, 'kind': r['kind']}
        claims.append(claim); env[r['role']] = value
        if r['target'] is not None: totals[r['target']] += value
    p1 = reference(game, v, state); p2, events = ledger(game, v, state)
    _, _, p3 = annotate(t, state, 'A')
    assert totals == p1 == p2 == p3
    return t, claims, {p: str(x) for p, x in totals.items()}, events

def expected(sample, claims, totals):
    task = sample['task_type']
    if task == 'combined': return totals
    if task == 'single':
        rid = re.search(r'编号规则(R\d+)', sample['question']).group(1)
        return next(c['value'] for c in claims if c['rule_id'] == rid)
    who = re.search(r'目标参与者为([ABC])', sample['question']).group(1)
    return [c['rule_id'] for c in claims if c['subject'] == who and c['active']]

def reasoning(sample, claims, answer):
    task = sample['task_type']
    # Restrict explanation to needed rules and recursive upstream dependencies.
    if task == 'single': relevant = {re.search(r'编号规则(R\d+)', sample['question']).group(1)}
    elif task == 'identification':
        who = re.search(r'目标参与者为([ABC])', sample['question']).group(1)
        relevant = {c['rule_id'] for c in claims if c['subject'] == who}
    else: relevant = {c['rule_id'] for c in claims}
    for _ in claims:
        roles = {k for c in claims if c['rule_id'] in relevant for k in c['bindings']}
        relevant |= {c['rule_id'] for c in claims if c['role'] in roles}
    parts = []
    for c in claims:
        if c['rule_id'] not in relevant: continue
        bindings = '，'.join(k+'='+v for k, v in c['bindings'].items())
        head = c['rule_id']+'（'+('中间量' if c['subject'] is None else '记入'+c['subject'])+'）'
        if not c['active']:
            parts.append(f'{head}：代入{bindings}，条件{c["condition"]}不成立，本项不生效，金额0。')
        else:
            cond = '无条件生效' if c['condition'] == 'True' else f'条件{c["condition"]}成立'
            parts.append(f'{head}：代入{bindings}，{cond}；{c["expression"]}算得{c["value"]}。')
    if task == 'identification':
        parts.append('只保留目标主体的生效直接收益项；金额为0不删除无条件项，中间量及其他主体项不选。所选编号：'+json.dumps(answer, ensure_ascii=False)+'。')
    elif task == 'single': parts.append('本题只报指定项的有符号金额：'+str(answer)+'。')
    else:
        for p, val in answer.items():
            items = [c for c in claims if c['subject'] == p and c['active']]
            parts.append(p+'仅合计生效直接收益项：'+' + '.join(c['rule_id']+'('+c['value']+')' for c in items)+' = '+val+'；中间量不重复计入。')
    return '\n'.join(parts)

def offline_features(t):
    tags = set(); rules = t['rules']; kinds = {r['kind'] for r in rules}
    if any(r['condition'] != 'True' or ' if ' in r['formula'] for r in rules): tags.add('conditional')
    if any('transfer' in k for k in kinds): tags.add('transfer')
    if any('/' in r['formula'] or '*' in r['formula'] for r in rules): tags.add('ratio')
    if any(r['formula'].startswith('-') for r in rules): tags.add('deduction')
    if any(re.search(r'[<>]|winner_id|max\(|min\(', r['condition']+' '+r['formula']) for r in rules): tags.add('threshold')
    if kinds & {'override', 'mutual_exclusion'}: tags.add('override')
    if any(r['target'] is None for r in rules): tags.add('dependency')
    if any('bonus' in r['role'] or r['role'].startswith(('grant_', 'subsidy_', 'match_')) for r in rules): tags.add('addition')
    tags.add('accounting')
    return sorted(tags)

def skills(task, features):
    tags = ['semantic_understanding', 'subject_rule_alignment', 'state_binding']
    if 'conditional' in features: tags.append('condition_judgment')
    if task in ('identification', 'combined'): tags.append('accounting_scope')
    if task == 'combined': tags.append('composition_dependency')
    if task in ('single', 'combined'): tags.append('exact_arithmetic')
    return tags

def verify(example, sample):
    t, claims, totals, _ = computations(sample)
    required = {'example_id', 'game_type', 'task_type', 'source_template_id', 'source_state_group_id', 'question', 'concise_reasoning', 'answer', 'rule_features', 'skill_tags', 'verification', 'provenance'}
    assert required <= set(example)
    assert isinstance(example['concise_reasoning'], str) and example['concise_reasoning']
    assert example['game_type'] == sample['game_type']
    assert example['task_type'] == sample['task_type']
    assert example['source_template_id'] == sample['rule_template_id']
    assert example['source_state_group_id'] == sample['group_id']
    assert example['rule_features'] == offline_features(t)
    assert example['skill_tags'] == skills(sample['task_type'], example['rule_features'])
    ans = expected(sample, claims, totals)
    assert example['verification']['claims'] == claims, 'claim mismatch'
    assert equivalent(example['answer'], ans), 'answer mismatch'
    assert example['concise_reasoning'] == reasoning(sample, claims, ans), 'reasoning mismatch'
    assert example['question'] == public_question(sample)
    return True

def equivalent(a, b):
    if isinstance(a, list): return set(a) == set(b)
    if isinstance(a, dict): return set(a) == set(b) and all(equivalent(a[k], b[k]) for k in a)
    return Fraction(a) == Fraction(b)

def new_targets(dev):
    out = []; prototypes = {(r['game_type'], r['task_type']): r for r in dev if r['rule_template_id'].endswith('-v1') and r['task_type'] in TASKS and r['wording_id'] == 'canonical' and r['sample_id'] == r['group_id']+'-'+r['task_type']}
    for gi, game in enumerate(GAMES):
        for i in range(2):
            s = copy.deepcopy(state_rows(game, 1)[2+i])
            delta = 101+gi*17+i*7
            if game in ('public_goods', 'trust'): s['eA'] += delta; s['eB'] += delta+2
            elif game == 'ultimatum': s['pot'] += delta
            elif game == 'dictator': s['endowment'] += delta
            elif game == 'prisoners_dilemma':
                for key in ('T', 'R', 'P', 'S'): s[key] += delta
            else:
                for key in ('valueA', 'valueB', 'valueC'): s[key] += delta
            validate(game, 1, s)
            for task in TASKS:
                r = copy.deepcopy(prototypes[(game, task)]); gid = f'fsdev-{game}-g{i:02}'
                r.update(sample_id=gid+'-'+task, group_id=gid, game_state=s, split='development', dataset_version='fewshot-dev-v1', generation_seed=SEED)
                out.append(r)
    return out

def preservation():
    frozen = read('data/benchmark_v1/freeze_manifest.json'); paths = {}
    for key in ('public_artifact_sha256', 'inference_source_hashes', 'scoring_source_hashes', 'private_artifact_sha256'):
        for p, h in frozen.get(key, {}).items():
            # Final independent files are never discovered/read. Old exposed gold was explicitly requested.
            assert sha(ROOT/p) == h, p
            paths[p] = h
    for base in ('configs', 'results/enhancement_phase1_v1', 'results/lightweight_thinking_v1', 'results/thinking_error_analysis_v1'):
        for p in (ROOT/base).rglob('*'):
            if p.is_file() and p.suffix in ('.json', '.jsonl', '.csv', '.md', '.requested'): paths[p.relative_to(ROOT).as_posix()] = sha(p)
    return paths

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    before = preservation(); dump('preservation_before.json', before)
    dev = jl('data/benchmark_v1/development.jsonl')
    # This monolithic OLD gold file is already exposed (2419). Record full load.
    allgold = jl('data/private_gold/benchmark_v1/answers.jsonl'); gold = {r['sample_id']: r for r in allgold}
    historical_v04 = jl('data/private_gold/phase1_development_v04.jsonl')
    epgold = jl('results/enhancement_phase1_v1/offline_reference/gold.jsonl')
    dump('exposure_receipt.json', {'old_monolithic_gold_loaded': len(allgold), 'historical_v04_gold_loaded': len(historical_v04), 'enhancement_dev_gold_loaded': len(epgold), 'new_independent_final_test_opened': False, 'selection_by_model_error_or_score': False, 'policy': 'All loaded gold conservatively exposed; old test rows never selected as bank or new evaluation.'})
    bank = []; rejected = []; sources = []
    for s in dev:
        variant = int(s['rule_template_id'].rsplit('v', 1)[1])
        if variant not in (0, 2, 3) or s['task_type'] not in TASKS or s['sample_id'] != s['group_id']+'-'+s['task_type'] or s['wording_id'] != 'canonical': continue
        try:
            t, claims, totals, events = computations(s); ans = expected(s, claims, totals)
            assert equivalent(ans, gold[s['sample_id']]['answer'])
            fs = offline_features(t)
            e = {'example_id': 'fs-'+s['sample_id'], 'game_type': s['game_type'], 'task_type': s['task_type'], 'source_template_id': s['rule_template_id'], 'source_state_group_id': s['group_id'], 'question': public_question(s), 'concise_reasoning': reasoning(s, claims, ans), 'answer': ans, 'rule_features': fs, 'skill_tags': skills(s['task_type'], fs), 'public_rule_features': public_features(public_question(s)), 'verification': {'status': 'PASS_DETERMINISTIC', 'claims': claims, 'checks': ['original_text_annotation_match', 'closed_formula', 'event_ledger', 'restricted_expression', 'historical_answer', 'deterministic_renderer'], 'human_review': 'PENDING', 'event_trace': events}, 'provenance': {'sample_id': s['sample_id'], 'public_source': 'data/benchmark_v1/development.jsonl', 'gold_source': 'data/private_gold/benchmark_v1/answers.jsonl', 'generator': 'scripts/build_formal_candidate.py', 'annotation': 'scripts/phase1_v04_templates.py', 'exposure': 'historical_development_and_gold_exposed', 'nl_origin': 'deterministic_trace_conversion_v1'}}
            verify(e, s); bank.append(e); sources.append(s)
        except (AssertionError, ValueError, KeyError, StopIteration) as exc: rejected.append({'sample_id': s['sample_id'], 'reason': str(exc)})
    assert bank
    lines('fewshot_example_bank.jsonl', bank); lines('rejected_examples.jsonl', rejected)
    conversion_audit = []
    for s in dev:
        if s['task_type'] not in TASKS: continue
        try:
            _, cs, totals, _ = computations(s)
            a = expected(s, cs, totals)
            assert equivalent(a, gold[s['sample_id']]['answer']), 'task-scope answer mismatch'
            state = 'REFERENCE_RECONSTRUCTIBLE'
            detail = 'Exact source text and numerical crosschecks; not automatically admitted to B.'
        except (AssertionError, ValueError, KeyError, StopIteration, AttributeError) as exc:
            state = 'UNSUPPORTED_CONVERSION'; detail = str(exc)
        conversion_audit.append({'sample_id': s['sample_id'], 'task_type': s['task_type'], 'state': state, 'detail': detail})
    lines('development_conversion_audit.jsonl', conversion_audit)
    targets = new_targets(dev); lines('new_development_public.jsonl', targets)
    # Answer file strictly separate from retrieval cases and public targets.
    tg = []
    for s in targets:
        _, cs, totals, events = computations(s); tg.append({'sample_id': s['sample_id'], 'answer': expected(s, cs, totals), 'rule_calculations': cs, 'trace': events, 'exposure': 'offline_development_only'})
    lines('new_development_reference.jsonl', tg)
    retriever = Retriever(bank); comparisons = []; cases = []
    for gi, game in enumerate(GAMES):
        for i in range(2):
            task = TASKS[(gi+i)%3]
            s = next(s for s in targets if s['game_type'] == game and s['group_id'].endswith(f'g{i:02}') and s['task_type'] == task)
            selections = {m: retriever.retrieve(public_question(s), task, m) for m in ('F1', 'F2', 'F3')}
            cases.append({'sample_id': s['sample_id'], 'game_type': game, 'task_type': task, 'question': public_question(s), 'public_features': public_features(public_question(s)), 'selections': selections})
    for s in targets:
        q = public_question(s); choices = {m: retriever.retrieve(q, s['task_type'], m) for m in ('F1', 'F2', 'F3')}
        comparisons.append({'sample_id': s['sample_id'], 'selections': choices, 'F2_F3_ordered_different': choices['F2'] != choices['F3'], 'F2_F3_set_different': {r['example_id'] for r in choices['F2']} != {r['example_id'] for r in choices['F3']}})
    lines('retrieval_cases.jsonl', cases); lines('retrieval_all36.jsonl', comparisons)
    table = ['# 12个公开目标的Top-2检索对照', '', '仅展示匹配选择，不是模型准确率或正确示范迁移效果。完整问题、规则及状态见retrieval_cases.jsonl；示例正文见示例库。']
    byid = {e['example_id']: e for e in bank}
    for case in cases:
        table += ['', '## '+case['sample_id'], '', '目标：'+json.dumps(case['question'], ensure_ascii=False), '', '公开结构特征：'+', '.join(case['public_features']), '', '| 方法 | 示例ID（按顺序） | 文本余弦 / 结构Jaccard |', '| --- | --- | --- |']
        for m, rows in case['selections'].items():
            table.append('| '+m+' | '+'<br>'.join(r['example_id'] for r in rows)+' | '+'<br>'.join(f'{r["cosine"]:.3f} / {r["jaccard"]:.3f}' for r in rows)+' |')
        f2, f3 = case['selections']['F2'], case['selections']['F3']
        table += ['', '选择观察：'+('F2/F3选择了不同示例集合。' if {r['example_id'] for r in f2} != {r['example_id'] for r in f3} else 'F2/F3的Top-2集合相同。')+'结构标签只反映题面出现的结构，尚不能识别哪条规则是本题关键；人工仍需核对条件、主体及任务范围。']
    md('fewshot_retrieval_case_studies.md', '\n'.join(table))
    # Strict identity checks and nearest-rule overlap on actual bank/development.
    bt = {s['rule_template_id'] for s in sources}; ct = {s['rule_template_id'] for s in targets}
    nearest = []
    for s in targets:
        candidates = [b for b in sources if b['task_type'] == s['task_type']]
        score, b = max(((jaccard(normalized_rules(s), normalized_rules(b)), b) for b in candidates), key=lambda pair: pair[0])
        nearest.append({'sample_id': s['sample_id'], 'bank_sample_id': b['sample_id'], 'normalized_rule_set_jaccard': score})
    # History public inputs only. Do not scan sealed/heldout independent files.
    historical_public = list(dev)
    for folder in ('enhancement_phase1_v1/public', 'lightweight_thinking_v1', 'lightweight_screening_v1', 'lightweight_screening_v2', 'lightweight_screening_v3'):
        for name in ('main.jsonl', 'supplemental.jsonl', 'accounting.jsonl', 'instances_public.jsonl', 'screening_public.jsonl'):
            p = ROOT/'results'/folder/name
            if p.exists(): historical_public.extend(jl(p))
    hist_sigs = {signature(s) for s in historical_public if 'natural_language_rules' in s and 'game_state' in s}
    isolation = {'bank_n': len(bank), 'bank_groups': len({s['group_id'] for s in sources}), 'bank_templates': sorted(bt), 'new_dev_n': len(targets), 'new_dev_groups': len({s['group_id'] for s in targets}), 'new_dev_templates': sorted(ct), 'template_overlap': sorted(bt & ct), 'group_overlap': sorted({s['group_id'] for s in sources} & {s['group_id'] for s in targets}), 'question_hash_overlap': len({digest(public_question(s)) for s in sources} & {digest(public_question(s)) for s in targets}), 'rule_state_signature_overlap': len({signature(s) for s in sources} & {signature(s) for s in targets}), 'new_dev_signatures_in_audited_history': sum(signature(s) in hist_sigs for s in targets), 'audited_public_history_rows': len(historical_public), 'near_duplicate_metric': 'Jaccard on entire rule texts with numbers masked, IDs/order ignored; no semantic equivalence claim', 'nearest_bank_rules': nearest, 'near_duplicate_ge_half': sum(r['normalized_rule_set_jaccard'] >= .5 for r in nearest), 'A_C_template_overlap': 'C v1 templates already used historically: new states, not new-to-researcher templates', 'independent_D': 'NOT_BUILT_NOT_OPENED', 'semantic_family_isolation': False}
    dump('data_isolation_metrics.json', isolation)
    # Evaluate public extractor against annotation-derived STRUCTURAL presence, never activation.
    feature_counts = {}; schema_features = []
    for tag, pattern in PATTERNS.items():
        tp = fp = fn = 0
        for s in sources:
            truth = tag in offline_features(template(s['game_type'], int(s['rule_template_id'].rsplit('v', 1)[1])))
            pred = tag in public_features(public_question(s))
            tp += truth and pred; fp += pred and not truth; fn += truth and not pred
        feature_counts[tag] = {'tp': tp, 'fp': fp, 'fn': fn, 'precision': tp/(tp+fp) if tp+fp else None, 'recall': tp/(tp+fn) if tp+fn else None}
        schema_features.append({'id': tag, 'public_pattern': pattern, 'evidence': 'rule_id + exact span offsets', 'meaning': FEATURE_DEFINITIONS[tag], 'offline_definition': 'annotation kinds/formula presence; see offline_features source', 'target_availability': 'public rule text only; pattern presence, not activated-rule gold'})
    dump('fewshot_rule_feature_schema.json', {'version': 'v1', 'features': schema_features, 'not_claimed': 'dependency graph or reliable semantic parse', 'extractor_audit_on_bank': feature_counts})
    dump('fewshot_skill_tag_schema.json', {'version': 'v1', 'tags': SKILL_SCHEMA, 'scope': 'correct demonstrations, not target error labels or failure probabilities', 'F4_weights': 'design_only_not_fitted'})
    mutation = []
    for field in ('answer', 'claims', 'reasoning'):
        e = copy.deepcopy(bank[0])
        if field == 'answer': e['answer'] = ['INVALID_RULE']
        elif field == 'claims': e['verification']['claims'][0]['value'] = '999999'
        else: e['concise_reasoning'] += '\n虚构结论。'
        try: verify(e, sources[0]); passed = False
        except AssertionError: passed = True
        assert passed; mutation.append({'mutation': field, 'rejected': passed})
    # Hidden metadata must not affect public retrieval.
    q = public_question(targets[0]); poison = dict(targets[0], answer='LEAK', gold_graph={'x': 1}, rule_template_id='hidden', error_label='A4')
    assert public_question(poison) == q
    assert retriever.retrieve(public_question(poison), targets[0]['task_type'], 'F3') == retriever.retrieve(q, targets[0]['task_type'], 'F3')
    for c in comparisons:
        for rows in c['selections'].values():
            assert len(rows) == 2
            assert len({byid[r['example_id']]['source_state_group_id'] for r in rows}) == 2
    lengths = {m: [len(present(e, m == 'reasoning')) for e in bank] for m in ('answer_only', 'reasoning')}
    metrics = {'verified': len(bank), 'rejected': rejected, 'game_task_counts': dict(Counter(e['game_type']+'/'+e['task_type'] for e in bank)), 'rule_feature_coverage': dict(Counter(t for e in bank for t in e['rule_features'])), 'skill_coverage': dict(Counter(t for e in bank for t in e['skill_tags'])), 'character_lengths': {k: {'min': min(v), 'median': statistics.median(v), 'max': max(v)} for k, v in lengths.items()}, 'tokenizer': 'pending exact GGUF tokenize-only measurement', 'F2_F3_set_differences_36': sum(c['F2_F3_set_different'] for c in comparisons), 'negative_control_checks': mutation, 'hidden_metadata_invariance': True, 'model_calls': 0, 'paid_API': 0, 'balance_GET': 0, 'training': 0, 'four_B_calls': 0}
    dump('offline_metrics.json', metrics)
    pilot = []
    for s, c in zip(targets, comparisons):
        ids = [r['example_id'] for r in c['selections']['F2']]
        pilot.append({'sample_id': s['sample_id'], 'task_type': s['task_type'], 'example_ids_in_order': ids, 'P0': [], 'P1': ids, 'P2': ids, 'status': 'PLAN_ONLY_NOT_AUTHORIZED'})
    dump('pilot_plan.json', {'enabled': False, 'calls_proposed': 108, 'retriever_fixed_for_form_comparison': 'F2', 'items': pilot})
    assert all(sha(ROOT/p) == h for p, h in before.items())
    dump('preservation_after.json', {'checked': len(before), 'all_equal': True, 'model_calls': 0})
    dump('source_manifest.json', {str(p.relative_to(ROOT)).replace('\\', '/'): sha(p) for p in [ROOT/'data/benchmark_v1/development.jsonl', ROOT/'data/private_gold/benchmark_v1/answers.jsonl', ROOT/'data/private_gold/phase1_development_v04.jsonl', ROOT/'results/enhancement_phase1_v1/offline_reference/gold.jsonl', ROOT/'scripts/build_formal_candidate.py', ROOT/'scripts/phase1_v04_templates.py', Path(__file__), ROOT/'src/fewshot_retrieval.py']})
    dump('source_inventory.json', {'benchmark': inventory(allgold, 'trace'), 'development_v04': inventory(historical_v04, 'gold_execution_trace'), 'enhancement_dev': inventory(epgold, 'trace'), 'existing_NL_reference': 'No field concise_reasoning/natural_language_reasoning found in these three sources', 'D_opened': False})
    print(json.dumps(metrics, ensure_ascii=False, indent=2))

def inventory(rows, tracekey):
    return {'rows': len(rows), 'tasks': dict(Counter(r.get('task_type', 'not_recorded') for r in rows)), 'nonempty_event_trace': sum(bool(r.get(tracekey)) for r in rows), 'rule_calculations': sum(bool(r.get('rule_calculations')) for r in rows), 'with_NL_reasoning': sum(any(r.get(k) for k in ('concise_reasoning', 'natural_language_reasoning')) for r in rows), 'keys': sorted({k for r in rows for k in r})}

FEATURE_DEFINITIONS = {'conditional': '存在条件分支，不表示当前条件为真', 'transfer': '跨主体资源的发送、接收或返还', 'ratio': '比例、乘法或倍率金额', 'deduction': '负记账、成本或支付', 'threshold': '数值比较、极值选择或平局边界', 'override': '替代或互斥；合并标签避免细分', 'dependency': '中间量或阶段快照的使用', 'addition': '基础项之外的追加金额', 'accounting': '直接收益/中间量以及初始资源的计账范围'}
SKILL_SCHEMA = [
    {'id': 'semantic_understanding', 'definition': '按明示条款解释，不加入经典默认条款', 'applies': 'T1/T2/T3', 'error_mapping': ['A1', 'A2', 'A3']},
    {'id': 'condition_judgment', 'definition': '区分条件真假与零金额，处理边界', 'applies': '题面含条件', 'error_mapping': ['A4', 'A5']},
    {'id': 'subject_rule_alignment', 'definition': '编号与文本对应，区分收支主体及转移方向', 'applies': 'T1/T2/T3', 'error_mapping': ['B1', 'B2', 'B6']},
    {'id': 'state_binding', 'definition': '变量、实际输入值及派生中间量逐一绑定', 'applies': 'T1/T2/T3', 'error_mapping': ['B3', 'B4', 'B5']},
    {'id': 'accounting_scope', 'definition': '识别列明初始资源和有符号直接项；helper不重复计账', 'applies': 'T1/T3', 'error_mapping': ['A6']},
    {'id': 'composition_dependency', 'definition': '按依赖、互斥覆盖和主体合计生效项', 'applies': 'T3', 'error_mapping': ['C1', 'C2', 'C3', 'C4', 'C5', 'C6', 'C7', 'C8']},
    {'id': 'exact_arithmetic', 'definition': '精确有符号整数/分数求值，不舍入', 'applies': 'T2/T3', 'error_mapping': ['D1', 'D2', 'D3', 'D4']},
]

if __name__ == '__main__': main()
