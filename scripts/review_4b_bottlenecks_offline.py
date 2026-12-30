"""Read saved evidence only. No model, network, executor, or runner imports.

This script creates sidecars; it never rescores or rewrites source experiments.
Semantic assessments are authored in this review, not inferred from string counts.
"""
import csv
import hashlib
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'results/qwen3_4b_bottleneck_review_v1'
OLD = 'results/lightweight_thinking_v1'
ANN = 'results/thinking_error_analysis_v1'
NEW = 'results/staged_reasoning_oracle_4b_v1/execution24'


def read(p):
    return json.loads((ROOT / p).read_text(encoding='utf-8-sig'))


def jl(p):
    return [json.loads(s) for s in (ROOT / p).read_text(encoding='utf-8-sig').splitlines() if s.strip()]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def digest(x):
    return hashlib.sha256(json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()).hexdigest()


def write(n, x):
    (OUT / n).write_text(json.dumps(x, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def lines(n, xs):
    (OUT / n).write_text(''.join(json.dumps(x, ensure_ascii=False) + '\n' for x in xs), encoding='utf-8')


def md(n, s):
    (OUT / n).write_text(s + '\n', encoding='utf-8')


def table(head, rows):
    def cell(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')
    return '\n'.join(['| ' + ' | '.join(head) + ' |', '| ' + ' | '.join(['---'] * len(head)) + ' |'] +
                     ['| ' + ' | '.join(cell(x) for x in row) + ' |' for row in rows])


def summary(xs, key='semantic_correct'):
    return dict(n=len(xs), correct=sum(bool(x[key]) for x in xs), errors=sum(not bool(x[key]) for x in xs))


def message(x):
    return x.get('response', {}).get('message', {})


def excerpt(t, needle, radius=120):
    i = t.find(needle)
    assert i >= 0, needle
    start, end = max(0, i - radius), min(len(t), i + len(needle) + radius)
    return dict(section='thinking', start=start, end=end, quote=t[start:end])


def main():
    OUT.mkdir(exist_ok=True)
    # Before/after protection includes all pre-existing result evidence and datasets.
    # Historical service logs/binaries/weights are not read; all JSON/JSONL/CSV/MD/TXT are protected.
    before_path = OUT / 'preservation_before.json'
    if not before_path.exists():
        protected = {}
        for dirname in ['results', 'data', 'configs']:
            for p in (ROOT / dirname).rglob('*'):
                if p.is_file() and OUT not in p.parents and p.suffix.lower() in ['.json', '.jsonl', '.csv', '.md', '.txt']:
                    protected[p.relative_to(ROOT).as_posix()] = sha(p)
        write('preservation_before.json', protected)
        state = OUT / 'state_history_before'
        state.mkdir(exist_ok=True)
        for n in ['AGENTS.md', 'docs/DECISIONS.md', 'docs/EXPERIMENT_LOG.md']:
            (state / Path(n).name).write_bytes((ROOT / n).read_bytes())

    # Discover actual raw request/response envelopes across result directories.
    inventory, excluded = [], []
    for p in (ROOT / 'results').rglob('*.json'):
        if OUT in p.parents:
            continue
        if 'raw' not in str(p.relative_to(ROOT)).lower():
            continue
        try:
            x = json.loads(p.read_text(encoding='utf-8-sig'))
        except (ValueError, UnicodeError):
            continue
        if not isinstance(x, dict):
            continue
        payload = x.get('payload', x.get('request', {}))
        if not isinstance(payload, dict) or '4b' not in str(payload.get('model', '')).lower():
            continue
        r = dict(path=p.relative_to(ROOT).as_posix(), file_sha256=sha(p),
                 model_digest=x.get('model_digest'), condition=x.get('condition', x.get('method')),
                 sample_id=x.get('sample_id') or x.get('instance_id'),
                 payload_sha256=digest(payload), messages_sha256=digest(payload.get('messages')),
                 response_sha256=digest(x.get('response')), cache_key=x.get('cache_key'),
                 think=payload.get('think'), options=payload.get('options'),
                 format_sha256=digest(payload.get('format')), keep_alive=payload.get('keep_alive', 'UNSET'),
                 received=bool(x.get('response')), thinking_characters=len(message(x).get('thinking', '')),
                 final_characters=len(message(x).get('content', '')))
        (inventory if r['think'] is True and r['received'] else excluded).append(r)
    lines('response_inventory.jsonl', inventory)
    lines('excluded_non_thinking_or_incomplete.jsonl', excluded)
    groups = defaultdict(list)
    for r in inventory:
        groups[r['cache_key'] or (r['model_digest'], r['payload_sha256'])].append(r)
    duplicates = [dict(cache_identity=str(k), paths=[x['path'] for x in v],
                       response_equal=len({x['response_sha256'] for x in v}) == 1,
                       payload_equal=len({x['payload_sha256'] for x in v}) == 1)
                  for k, v in groups.items() if len(v) > 1]
    write('duplicate_records.json', duplicates)

    annotations = jl(ANN + '/thinking_error_attribution.jsonl')
    scores = read(OLD + '/screening_scores.json')
    old4 = [x for x in annotations if x['model'] == 'qwen3_4b']
    reviews = jl(NEW + '/analysis/semantic_reviews24.jsonl')
    nscores = jl(NEW + '/analysis/scored_rows24.jsonl')
    newscore = {x['job_id']: x for x in nscores}
    ds = read(OLD + '/decoupling_scores.json')
    ir = [x for x in read(ANN + '/ir_failure_evidence.json') if x['model'] == 'qwen3_4b']
    jobmap = {x['job_id']: x for x in read(OLD + '/decoupling_jobs.json')}

    stats = []
    for model in ['qwen3_1.7b', 'qwen3_4b']:
        for method in ['direct', 'step_by_step']:
            for task in ['identification', 'single', 'combined', 'condition', 'subject', 'binding', 'ALL']:
                rs = [x for x in scores if x['model'] == model and x['method'] == method and (task == 'ALL' or x['task'] == task)]
                stats.append(dict(panel='legacy_screening72', model=model, method=method, task=task,
                                  **summary(rs), protocol_valid=sum(x['protocol_valid'] for x in rs),
                                  truncated=sum(x['truncated'] for x in rs),
                                  mean_wall_seconds=statistics.mean(x['wall_seconds'] for x in rs)))
        for cond in ['E1', 'E2', 'E4', 'E5_global', 'E5_local']:
            rs = [x for x in ds if x['model'] == model and x['condition'] == cond]
            stats.append(dict(panel='legacy_decoupling24', model=model, method=cond, task='IR_checks' if cond == 'E2' else 'combined', **summary(rs)))
    for method in ['B0', 'O1']:
        rs = [x for x in nscores if x['method'] == method]
        stats.append(dict(panel='staged_oracle12', model='qwen3_4b', method=method, task='combined', **summary(rs, 'correct'),
                          mean_wall_seconds=statistics.mean(x['wall_seconds'] for x in rs)))
    write('stratified_statistics.json', stats)
    md('stratified_statistics.md', '# 分面板、任务与提示统计\n\nE2是单规则IR六项检查，E5为保存IR的既有执行成绩；不是额外响应或T2自然语言正确率。ALL仅限同面板同提示，不跨面板汇总。\n\n' + table(
        ['面板', '模型', '提示', '任务', '正确/n', '均秒（如有）'],
        [(x['panel'], x['model'], x['method'], x['task'], f"{x['correct']}/{x['n']}", round(x.get('mean_wall_seconds', 0), 2) if 'mean_wall_seconds' in x else 'NA') for x in stats]))

    # Human-readable taxonomy remapping is conservative and preserves original labels.
    mapping = {'A6': ('规则理解', '列明初始资源与净收益口径'), 'A3': ('规则理解', '规则含义/自身金额符号'),
               'A4': ('规则理解', '给无条件条款添加触发条件'), 'B1': ('变量与主体绑定', '直接记账主体错配'),
               'B6': ('变量与主体绑定', '编号与原文错配'), 'E4': ('数值执行与输出', '正确结果未保留到终答'),
               'E3': ('Unknown', '输出预算截断；语义首错不可确定')}
    cases = []
    for x in old4:
        if x['semantic_correct']:
            continue
        category, subtype = mapping.get(x['primary_error'], ('Unknown', '证据不足'))
        raw = read(x['raw_path'])
        ev = x['thinking_evidence']
        field = ev.get('field')
        section = 'thinking' if field == 'thinking' else 'final'
        text = message(raw).get('thinking' if section == 'thinking' else 'content', '')
        # Old notes may use a final-content excerpt; preserve its actual field.
        assert ev['text'] in text or not ev['text'], (x['question_id'], field)
        start = text.find(ev['text']) if ev['text'] else None
        evidence = [dict(section=section, start=start, end=start + len(ev['text']) if start is not None else None, quote=ev['text'])]
        cases.append(dict(case_id=f"S-{x['prompting_method']}-{x['question_id']}", panel='legacy_screening72',
                          sample_id=x['question_id'], task=x['task_type'], method=x['prompting_method'],
                          primary_category=category, subtype=subtype, original_primary=x['primary_error'],
                          original_secondary=x['secondary_errors'], earliest_supported_error=x['earliest_observable_error'],
                          earliest_status='earliest supported by reused evidence; earlier tentative alternatives may exist',
                          propagation=('被排除/错绑的贡献进入规则选择或有符号金额，继而传播到终答；不另计独立根因'
                                       if category in ['规则理解', '变量与主体绑定'] else '见终答差异；截断不作语义归因'),
                          causal_root='Unknown', expected_answer=x['gold_answer'], actual_answer=x['model_final_answer'],
                          evidence=evidence, public_rules=x['public_rules'], game_state=x['game_state'],
                          reference_steps=x['reference_calculation'], reference_final=x['reference_final_payoffs'],
                          raw_path=x['raw_path'], raw_sha256=sha(ROOT / x['raw_path']),
                          reference_path=x['reference_path'], review_source=ANN + '/thinking_error_attribution.jsonl',
                          review_scope='prior per-case semantic evidence reused; current raw/hash/quote/reference alignment'))

    newlabels = {
        ('public_goods-g04', 'B0'): ('规则理解', '基础/结算作用域混淆', '将结算补助加入base再征税', '错误税基导致两侧各少1；依赖与税补顺序为传播/共现'),
        ('prisoners_dilemma-g06', 'B0'): ('规则理解', '基础奖励被移出base', '合作触发判断正确但排除基础bonus=2', '对方base由579变577，匹配奖励少1'),
        ('dictator-g02', 'B0'): ('多规则组合与状态维护', '遗漏已可确定的自身税款', '给B加分配却未扣其自身税5/3', 'B终答581/3而非192'),
        ('dictator-g02', 'O1'): ('多规则组合与状态维护', '已表示税额未入账', '已算B税5/3，汇总时未扣除', 'B终答581/3而非192'),
        ('public_goods-g05', 'O1'): ('多规则组合与状态维护', '基础收益重复入账', '把已含base的公共分配15/4再加入', '两侧各多15/4；作用域与重复记账无法单因果分离'),
        ('dictator-g06', 'O1'): ('变量与主体绑定', '其他人未随目标主体切换', '为B计算其他人时仍引用B=0而非A=616', '漏匹配奖励308'),
        ('auction-g02', 'O1'): ('规则理解', '局部排除语句越出所属条款', '将R241其余人不分配扩成C无分配，漏读/漏执行R219', '接收者A/C判断正确，C仍输出0；组合漏项为共同解释'),
    }
    for x in reviews:
        if x['correct']:
            continue
        key = (x['sample_id'].removeprefix('srdev-').removesuffix('-combined'), x['method'])
        cat, sub, first, prop = newlabels[key]
        s = newscore[x['job_id']]
        raw = read(x['raw_path'])
        for ev in x['response_evidence']:
            t = message(raw).get('thinking' if ev['section'] == 'thinking' else 'content', '')
            assert t[ev['start']:ev['end']] == ev['quote'], (x['job_id'], ev)
        cases.append(dict(case_id='N-' + x['job_id'], panel='staged_oracle12', sample_id=x['sample_id'], task='combined',
                          method=x['method'], primary_category=cat, subtype=sub, earliest_supported_error=first,
                          earliest_status='earliest substantive divergence supported by sealed full-text review; not a latent causal trace',
                          propagation=prop, causal_root='Unknown', expected_answer=s['expected_answer'], actual_answer=s['actual_answer'],
                          evidence=x['response_evidence'], public_target=x['public_target'],
                          reference_steps=x['reference_claims'], oracle_states=x['oracle_states'],
                          raw_path=x['raw_path'], raw_sha256=sha(ROOT / x['raw_path']),
                          reference_path=NEW + '/analysis/scored_rows24.jsonl', review_source=NEW + '/analysis/semantic_reviews24.jsonl',
                          review_scope='sealed full-text review reused; current quote/reference alignment'))

    gold = read(OLD + '/diagnostic_inputs/evaluation_gold.json')
    for cond, sid, cat, sub, first, prop, needle in [
        ('E1', 'v05-trust-v4-s2-combined', '变量与主体绑定', '编号原文错配并漏基础转入',
         '开头将R030（m*sent）误述为eB；R050才是eB。随后base_B漏12',
         'base_B由14错为2，错误触发再分配；另在汇总遗漏B自身税2/3；参考14/14，实际28/3、22/3', '规则R030：基础阶段：B的初始资源项为eB'),
        ('E4', 'v05-trust-v1-s1-combined', '多规则组合与状态维护', '正确IR贡献枚举漏一条',
         '复述输入IR时漏掉R102（A收到returned=4），之后仅枚举6条而原输入7条',
         'A从13变9，B=13正确；Thinking另有输出总和22的犹疑，实际final仍为A/B对象，不能标成实际聚合输出错误', '规则有7个'),
    ]:
        job = cond + '__' + sid.removesuffix('-combined')
        rawpath = next(p for p in (ROOT / OLD / 'raw').rglob(job + '.json') if 'qwen3_4b' in p.parts)
        raw = json.loads(rawpath.read_text('utf-8'))
        ev = excerpt(message(raw).get('thinking', ''), needle, 250)
        cases.append(dict(case_id='D-' + job, panel='legacy_decoupling24', sample_id=sid, task='combined', method=cond,
                          primary_category=cat, subtype=sub, earliest_supported_error=first,
                          earliest_status='current supplemental full saved text review; earliest supported enumeration/misbinding',
                          propagation=prop, causal_root='Unknown', expected_answer=gold[sid]['answer'] if 'answer' in gold[sid] else gold[sid],
                          actual_answer=json.loads(message(raw)['content'])['answer'], evidence=[ev],
                          raw_path=rawpath.relative_to(ROOT).as_posix(), raw_sha256=sha(rawpath),
                          reference_path=OLD + '/diagnostic_inputs/evaluation_gold.json#/' + sid,
                          reference_steps=gold[sid].get('rule_calculations', []), reference_explanation=gold[sid].get('explanation'),
                          input_messages=raw['payload']['messages'],
                          review_source='current offline supplemental review', review_scope='full saved Thinking and final, plus actual input rules'))

    lines('error_evidence31.jsonl', cases)
    with (OUT / 'error_evidence31.csv').open('w', encoding='utf-8-sig', newline='') as f:
        fields = ['case_id', 'panel', 'sample_id', 'task', 'method', 'primary_category', 'subtype', 'earliest_supported_error',
                  'propagation', 'causal_root', 'expected_answer', 'actual_answer', 'raw_path', 'raw_sha256', 'review_scope']
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(cases)
    md('error_evidence_table.md', '# 4B自然语言/Oracle错误逐题表\n\n31条响应记录，按面板分隔；不是31道独立题。22条旧筛选、7条新Oracle及2条旧解耦。原评分不改，Unknown保留；截断单列。逐字证据、位置、参考步骤、hash在同名JSONL，CSV用于筛选。\n\n' + table(
        ['ID/面板', '任务/提示', '主分类', '最早有证据的实质性错误', '传播', '参考 → 实际'],
        [(x['case_id'], x['task'] + '/' + x['method'], x['primary_category'], x['earliest_supported_error'], x['propagation'],
          str(x['expected_answer']) + ' → ' + str(x['actual_answer'])) for x in cases]))

    # Keep original detailed IR audits intact; no new executor or finite-probe runs.
    lines('ir_conversion_evidence48.jsonl', ir)
    ir_findings = []
    for x in ir:
        if x['semantic_correct']:
            continue
        predicted = {z.get('id'): z for z in x['predicted_rules']}
        expected = {z['id']: z for z in x['expected_ir']['rules']}
        subject_bad = [z['id'] for z in x['rule_checks'] if z.get('subject_correct') is False]
        cond_bad = [z['id'] for z in x['rule_checks'] if z.get('condition_behavior_pass') is False]
        expr_bad = [z['id'] for z in x['rule_checks'] if z.get('expression_behavior_pass') is False]
        defects = []
        for rid in subject_bad:
            defects.append(dict(category='变量与主体绑定', rule_id=rid, observed=predicted.get(rid), expected=expected.get(rid),
                                statement='保存输出的直接主体与参考主体不同；非内部根因证明'))
        for rid in cond_bad:
            defects.append(dict(category='规则理解/依赖/接口未分离', rule_id=rid, observed=predicted.get(rid), expected=expected.get(rid),
                                statement='原有限条件探针未通过，需保留变量环境及接口混杂'))
        for rid in expr_bad:
            defects.append(dict(category='数值表达式/规则金额/接口未分离', rule_id=rid, observed=predicted.get(rid), expected=expected.get(rid),
                                statement='原有限表达式探针未通过；不得一概称纯算术'))
        raw_evidence = []
        for path in x['raw_paths']:
            raw = read(path)
            final = message(raw).get('content', '')
            raw_evidence.append(dict(path=path, raw_sha256=sha(ROOT / path),
                                    output_cap=raw['payload']['options']['num_predict'],
                                    output_tokens=raw['response'].get('eval_count'), final_content=final))
        ir_findings.append(dict(sample_id=x['sample_id'], condition=x['condition'], output_error=x['error'],
            missing_rule_ids=x['missing_rule_ids'], raw_cap_count=x['raw_cap_count'], raw_evidence=raw_evidence,
            observable_defects=defects, causal_root='Unknown',
            earliest_error_status='output-level defects from reused audit; earliest substantive Thinking divergence not established',
            propagation='保存的执行结果错误或不可执行；不以缺失/空终答推断完整语义错误',
            reference_path=x['reference_path'], review_scope='reused finite-probe/interface audit, not a new full-text semantic annotation'))
    lines('ir_error_findings38.jsonl', ir_findings)
    e2 = []
    for s in ds:
        if s['model'] != 'qwen3_4b' or s['condition'] != 'E2':
            continue
        job = 'E2__' + s['sample_id'].removesuffix('-combined')
        p = ROOT / OLD / 'raw/decoupling/qwen3_4b' / (job + '.json')
        raw = json.loads(p.read_text('utf-8'))
        e2.append(dict(**s, raw_path=p.relative_to(ROOT).as_posix(), raw_sha256=sha(p),
                       final_content=message(raw).get('content'), target_job=jobmap[job],
                       semantic_root='Unknown; retain finite-probe/interface/budget distinction',
                       source=OLD + '/decoupling_scores.json'))
    lines('ir_local_target_checks24.jsonl', e2)
    ir_budget = []
    for cond in ['E1', 'E4', 'E2', 'global', 'local', 'direct', 'step_by_step']:
        rs = []
        for rec in inventory:
            if rec['path'].startswith(OLD + '/') and rec['condition'] == cond:
                raw = read(rec['path'])
                cap = raw['payload']['options']['num_predict']
                rs.append(dict(path=rec['path'], output_cap=cap, output_tokens=raw['response'].get('eval_count'),
                               cap_reached=raw['response'].get('eval_count', 0) >= cap,
                               empty_final=not bool(message(raw).get('content'))))
        ir_budget.append(dict(condition=cond, raw_records=len(rs), cap_distribution=dict(Counter(x['output_cap'] for x in rs)),
                              cap_reached=sum(x['cap_reached'] for x in rs), empty_final=sum(x['empty_final'] for x in rs), rows=rs))
    write('output_budget_audit.json', ir_budget)
    ir_rows = []
    for x in ir:
        checks = x.get('rule_checks', [])
        ir_rows.append((x['sample_id'], x['condition'], x['semantic_correct'], x['structure_success'], x['execution_success'],
                        x['raw_cap_count'], x['error'], ','.join(x['missing_rule_ids']),
                        sum(y.get('subject_correct') is False for y in checks),
                        sum(y.get('expression_behavior_pass') is False for y in checks), ', '.join(x['raw_paths'])))
    md('ir_conversion_table.md', '# 旧4B IR转换逐实例审计\n\n仅对齐已保存的48条转换/执行诊断，不执行IR或探针。有限表达式探针失败混有接口/变量环境差异；不等同纯语义错误。截断次数单位是raw子调用；总体正确率单位是24实例，不能相除混用。\n\n' + table(
        ['实例', '转换', '收益对', '结构合法', '可执行', '到帽子调用', '原执行错误', '缺编号', '主体检查失败数', '表达式有限检查失败数', 'raw来源'], ir_rows))

    # Correct controls: complete latest 17 correct records + existing old 4B controls.
    controls = [dict(source=ANN + '/correct_response_controls.json', **x)
                for x in read(ANN + '/correct_response_controls.json') if x['model'] == 'qwen3_4b']
    controls += [dict(source=NEW + '/analysis/semantic_reviews24.jsonl', **x) for x in reviews if x['correct']]
    write('correct_controls.json', controls)

    # Pair exact non-model payloads; preserve model/template caveat separately.
    cross = []
    byold = {(x['model'], x['prompting_method'], x['question_id']): x for x in annotations}
    for x in old4:
        small = byold[('qwen3_1.7b', x['prompting_method'], x['question_id'])]
        a, b = read(small['raw_path'])['payload'], read(x['raw_path'])['payload']
        a.pop('model', None); b.pop('model', None)
        assert a == b
        cross.append(dict(panel='legacy_screening72', method=x['prompting_method'], task=x['task_type'], sample_id=x['question_id'],
                          same_non_model_payload=True, small_correct=small['semantic_correct'], large_correct=x['semantic_correct'],
                          small_primary=small['primary_error'], large_primary=x['primary_error'], small_raw=small['raw_path'], large_raw=x['raw_path']))
    oldnew = jl('results/staged_reasoning_oracle_v1/execution24/analysis/scored_rows24.jsonl')
    smallmap = {(x['sample_id'], x['method']): x for x in oldnew}
    for x in nscores:
        sm = smallmap[(x['sample_id'], x['method'])]
        a, b = read(sm['raw_path'])['payload'], read(x['raw_path'])['payload']
        a.pop('model', None); b.pop('model', None)
        assert a == b
        cross.append(dict(panel='staged_oracle12', method=x['method'], task='combined', sample_id=x['sample_id'], same_non_model_payload=True,
                          small_correct=sm['correct'], large_correct=x['correct'], small_raw=sm['raw_path'], large_raw=x['raw_path']))
    lines('cross_model_pairs168.jsonl', cross)
    dec_pairs = []
    for cond in ['E1', 'E4', 'E2']:
        for s in [z for z in ds if z['model'] == 'qwen3_4b' and z['condition'] == cond]:
            sid = s['sample_id']; job = cond + '__' + sid.removesuffix('-combined')
            subdir = 'oracle' if cond == 'E4' else 'decoupling'
            paths = [f'{OLD}/raw/{subdir}/{model}/{job}.json' for model in ['qwen3_1.7b', 'qwen3_4b']]
            a, b = [read(p)['payload'] for p in paths]
            a.pop('model', None); b.pop('model', None)
            assert a == b
            sm = next(z for z in ds if z['model'] == 'qwen3_1.7b' and z['condition'] == cond and z['sample_id'] == sid)
            dec_pairs.append(dict(panel='legacy_decoupling24', method=cond, sample_id=sid, same_non_model_payload=True,
                                  small_correct=sm['semantic_correct'], large_correct=s['semantic_correct'],
                                  small_raw=paths[0], large_raw=paths[1]))
    lines('cross_model_decoupling_pairs72.jsonl', dec_pairs)
    ps = []
    for key in sorted({(x['panel'], x['method'], x['task']) for x in cross}):
        rs = [x for x in cross if (x['panel'], x['method'], x['task']) == key]
        ps.append(dict(panel=key[0], method=key[1], task=key[2], n=len(rs),
                       small_correct=sum(x['small_correct'] for x in rs), large_correct=sum(x['large_correct'] for x in rs),
                       small_wrong_large_right=sum(not x['small_correct'] and x['large_correct'] for x in rs),
                       small_right_large_wrong=sum(x['small_correct'] and not x['large_correct'] for x in rs),
                       both_wrong=sum(not x['small_correct'] and not x['large_correct'] for x in rs)))
    write('cross_model_strata.json', ps)

    # Matching controls for every T2/T3 screening error: exact same question / other prompt when correct.
    matches = []
    for x in cases:
        if x['panel'] != 'legacy_screening72' or x['task'] not in ['single', 'combined']:
            continue
        for y in old4:
            if y['question_id'] == x['sample_id'] and y['semantic_correct']:
                matches.append(dict(error_case=x['case_id'], correct_id=y['question_id'], method=y['prompting_method'],
                                    match='exact public question/state/rules; changed prompt', raw=y['raw_path'],
                                    answer=y['model_final_answer'], reference=y['gold_answer']))
    write('matched_correct_controls.json', matches)

    for n in ['models/qwen3_4b.json', 'models/qwen3_1.7b.json']:
        x = read(OLD + '/' + n)
        write(Path(n).stem + '_metadata_summary.json', dict(source=OLD + '/' + n, source_sha256=sha(ROOT / OLD / n),
              digest=x['tag']['digest'], model_info=x['show']['model_info'],
              template_sha256=digest(x['show']['template']), parameters=x['show']['parameters']))

    counts = Counter((x['panel'], x['method'], x['task'], x['primary_category']) for x in cases)
    write('error_category_strata.json', [dict(panel=k[0], method=k[1], task=k[2], primary_category=k[3], count=v) for k, v in sorted(counts.items())])
    write('audit_summary.json', dict(included_logical_thinking_responses=len(inventory), unique_cache_identities=len(groups),
        duplicate_groups=len(duplicates), duplicate_extra_records=sum(len(x['paths']) - 1 for x in duplicates),
        all_duplicate_payload_response_equal=all(x['payload_equal'] and x['response_equal'] for x in duplicates),
        excluded_records=len(excluded), included_by_cohort=dict(Counter(x['path'].split('/')[1] for x in inventory)),
        digests=sorted({str(x['model_digest']) for x in inventory}), errors_natural_language_or_oracle=len(cases),
        old_correct_controls=len(controls) - 17, latest_correct_controls=17,
        ir_conversion_records=len(ir), ir_conversion_error_findings=len(ir_findings), ir_target_check_records=len(e2),
        verified_cross_model_pairs=len(cross), additional_verified_decoupling_pairs=len(dec_pairs),
        new_model_calls=0, network_requests=0, services_started=0, datasets_rebuilt=0, old_results_modified=0,
        review_type='LLM-assisted author, not independent human; no new experimental/model-generation calls',
        execution_authorized=False, enabled=False))
    before = read('results/qwen3_4b_bottleneck_review_v1/preservation_before.json')
    changed = [n for n, h in before.items() if not (ROOT / n).is_file() or sha(ROOT / n) != h]
    write('preservation_after.json', dict(protected_paths=len(before), changed_paths=changed, all_unchanged=not changed))
    assert not changed
    print(json.dumps(read('results/qwen3_4b_bottleneck_review_v1/audit_summary.json'), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
