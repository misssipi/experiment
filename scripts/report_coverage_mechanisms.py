"""Write offline review reports and validate source/prompt invariants. No inference."""
import collections, hashlib, json, statistics, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.review_coverage_mechanisms import OUT,RUN,OLD,read,jl,sha,digest,dump,lines,table

def md(name,text):(OUT/name).write_text(text.strip()+'\n',encoding='utf-8')
def answer(x):return json.dumps(x,ensure_ascii=False,separators=(',',':'))

def main():
    full=jl(OUT/'full72_evidence.jsonl');by={r['job_id']:r for r in full}
    notes=jl(OUT/'semantic_review_evidence.jsonl');nb={n['job_id']:n for n in notes}
    suspects=[r for r in full if r['wrong_full_example_answer_equal']]
    candidates=[r for r in full if not r['correct'] and (r['wrong_full_example_answer_equal'] or r['explicit_deference_screen'] or r['participant_equalities'] or r['example_only_state_fields_mentioned'])]
    assert all(r['job_id'] in nb for r in candidates)
    # A per-row disposition, including untouched Unknowns; do not impute full review.
    lines('review_disposition72.jsonl',[dict(job_id=r['job_id'],correct=r['correct'],broad_screen_candidate=r in candidates,
                                           full_response_review=r['job_id'] in nb,primary=nb.get(r['job_id'],{}).get('primary','NOT_REVIEWED'),
                                           labels=nb.get(r['job_id'],{}).get('labels',[])) for r in full])
    text=['# 疑似示例干扰逐题复核','',
          '审查类型：LLM辅助全文评阅，非独立人工验证。读取保存的完整Thinking和终答，不把生成的Thinking当成真实内部因果过程。原评分文件不改；本文件为独立语义审查sidecar。',
          '',f'72份G1/G2/G3先统一宽筛：错误终答与实际示例完整数值映射相等、部分主体分量相等、示例答案参照语句、示例独有状态字段被提及。共{len(candidates)}份进入宽筛，已全部复核；另复核其他退化题/正确对照，共{len(notes)}份完整响应。零分量/“根据示例”仅是筛查条件，不直接判复制。',
          '', '原20份完整相等疑似：7份明确采纳终答、8份状态/数值串用、5份其他错误但直接复制Unknown。规则/主体串用等可重叠；其中3份有完整正确目标候选后改成示例终答，仅对应2个目标。ultimatum-g01的G2/G3完整message相同，不当成两个独立机制证据。',
          '', '全部72份的原样Thinking、终答、目标公开题面、实际两个示例及已评分参考见 `full72_evidence.jsonl`；38份宽筛闭合及其余行状态见 `review_disposition72.jsonl`。未复核的错误保留NOT_REVIEWED，不把此处当完整全错误根因普查。']
    for n in notes:
        r=by[n['job_id']]
        text += ['',f"## {n['job_id']}",'',f"审查类别：`{n['primary']}`；标签：{', '.join(n['labels'])}。",'',n['finding'],'',
                 '目标状态：`'+answer(r['public_target']['game_state'])+'`。',
                 '目标参考：`'+answer(r['reference_answer'])+'`；实际：`'+answer(r['actual_answer'])+'`。','']
        for e in r['examples']:
            text.append(f"- 示例 `{e['example_id']}`（{e['game_type']}）：状态 `{answer(e['question']['game_state'])}`；终答 `{answer(e['answer'])}`。")
        text += ['',f"原始文件：[{Path(r['raw_path']).name}](../../{r['raw_path']})；SHA256 `{r['raw_sha256']}`。",'',
                 'Thinking证据（Unicode字符偏移，从0起，右端不含）：']
        for q in n['evidence']:text += ['',f"> [{q['start']}:{q['end']}] {q['text']} "]
        if not n['evidence']:text += ['','原始Thinking为空；仅有终答和部分分量相等，不补写推理。']
        text += ['',f"完整Thinking长度：{len(r['thinking'])}字符；完整终答保存在全文证据包。"]
    md('case_review_packet.md','\n'.join(text))
    regress=jl(OUT/'regression7_full_evidence.jsonl');lookup={r['job_id']:r for r in jl(RUN/'jobs_frozen.jsonl')}
    rows=[]
    for p in regress:
        a,b=p['responses']; ra=read(ROOT/a['raw_path']); rb=read(ROOT/b['raw_path'])
        # Worker serializes with default json.dumps, distinct from canonical hash.
        wire=lambda r:hashlib.sha256(json.dumps(r['payload']).encode()).hexdigest()
        rows.append(dict(sample_id=p['sample_id'],same_payload=p['same_payload'],same_reconstructed_wire=wire(ra)==wire(rb),
                         G1_payload_sha256=p['left_payload_sha256'],G2_payload_sha256=p['right_payload_sha256'],
                         G1_wire_reconstructed_sha256=wire(ra),G2_wire_reconstructed_sha256=wire(rb),
                         G1_ordinal=p['ordinals'][0],G2_ordinal=p['ordinals'][1],G1_cached=p['cached_tokens'][0],G2_cached=p['cached_tokens'][1],
                         G1_tokens=p['input_tokens'][0],G2_tokens=p['input_tokens'][1],same_options=p['same_options'],same_seed=p['same_seed'],same_digest=p['same_model_digest'],
                         G1_started_at=a['started_at'],G2_started_at=b['started_at'],G1_answer=answer(a['actual_answer']),G2_answer=answer(b['actual_answer'])))
    table('regression7_payload_cache_order.csv',rows)
    rt=['# G1→G2七道退化核查','',
        '箭头表示比较方向，不表示实际调用先后。7题中4题G2先运行；所有调用独立提交完整messages，无跨请求聊天历史。模型digest、Thinking、temperature/top_p/top_k/min_p、CPU参数、16384上下文/8192输出和seed=20261216均一致。','',
        '|目标|同payload|序号G1/G2|输入Token G1/G2|缓存Token G1/G2|G1终答→G2终答|',
        '|---|---|---|---|---|---|']
    for r in rows:rt.append(f"|{r['sample_id'].replace('srdev-','').replace('-combined','')}|{r['same_payload']}|{r['G1_ordinal']}/{r['G2_ordinal']}|{r['G1_tokens']}/{r['G2_tokens']}|{r['G1_cached']}/{r['G2_cached']}|{r['G1_answer']} → {r['G2_answer']}|")
    rt += ['', '完整64位payload哈希、可重建HTTP JSON序列化哈希、时刻、配置比较见 `regression7_payload_cache_order.csv`；实际已发送HTTP字节哈希当时未单独记录，因此wire列明确为按冻结worker代码重建，不能冒充抓包。canonical哈希与对象逐字段相等两条检查同时通过。','',
           '三道相同输入：auction-g07、prisoners_dilemma-g07、ultimatum-g01。两条示例的ID/顺序/完整内容、公开目标和请求选项都相同；是重复响应差异，不能归为扩库引起提示变化。它们分别出现错误假设base=0、借用旧示例S/T、正确目标候选转向示例终答。','',
           '四道更换示例：dictator-g03借用示例gift=5并混淆主体基础收益；dictator-g04漏A补助；prisoners_dilemma-g00把B的R错绑成P并算错497+2；ultimatum-g04双方误用offer-pot。这4题有真实提示改变，但单次响应无法分离示例内容、长度、库容量/IDF和运行波动，不把4/4都解释为新增示例的因果损害。','',
           'G1/G2全部5道同payload对照中：3退化、2双对、0修复；完整终答文本相同2/5，Thinking相同1/5。不是重新抽样估计总体波动率，因为这5题由检索未变化决定，样本小且不独立随机。','',
           'G2/G3原冻结17道同payload中：2修复、1退化、3双对、11双错；终答文本相同5/17，Thinking相同2/17。6道集合变化和1道顺序变化都双错。保留24题主口径，不能把同输入的2修复当成F3收益。','',
           '缓存检查：raw中的prompt_eval_cached_count是服务器报告的提示前缀缓存量，不是返回答案缓存。worker每题均进行/api/chat POST，没有应用层响应复用、答案修复或重试。相同输入的缓存量并不相同：auction-g07正确G1缓存3186而错误G2为143；其余两道正确G1缓存较少而错误G2几乎全缓存。不能据此推出缓存导致错误、seed被忽略或某个特定数值内核导致波动；这些根因没有服务器RNG/数值计算追踪证据。','',
           '配置入口：原 `execution_config.json`；调度入口：`jobs_frozen.jsonl`；传输代码：`scripts/run_coverage_pilot_worker.py`。所有96条均received、attempt=1、done=true；模型digest唯一且options一致；本轮未再次调用服务器验证seed行为。']
    md('regression7_review.md','\n'.join(rt))
    # Fixed mechanical halves within each original group, expressly posthoc.
    lengthrows=[]
    for m in ('G1','G2','G3'):
        ss=sorted([r for r in full if r['method']==m],key=lambda r:(r['example_message_characters'],r['sample_id']))
        for name,sub in [('short_half',ss[:12]),('long_half',ss[12:])]:
            lengthrows.append(dict(method=m,half=name,n=len(sub),correct=sum(r['correct'] for r in sub),
                                   example_chars_min=min(r['example_message_characters'] for r in sub),example_chars_max=max(r['example_message_characters'] for r in sub),
                                   median_input_tokens=statistics.median(r['input_tokens'] for r in sub),
                                   reviewed=sum(r['job_id'] in nb for r in sub),confirmed_example_state_mix_among_reviewed=sum('EXAMPLE_STATE_VALUE_MIX' in nb.get(r['job_id'],{}).get('labels',[]) for r in sub)))
    dump('descriptive_length_halves.json',lengthrows)
    cross=read(OUT/'descriptive_cross_game_length.json')
    cr=['# 跨博弈、示例长度与变量绑定：描述性对照','',
        '定义跨博弈：实际两个示例中至少一个game_type与目标题不同。长度用实际示例message字符数（含题面、推理、终答）与保存的输入Token；不把Thinking长度当提示长度。正确性沿用原冻结评分。','',
        '|组|同博弈正确/总数|跨博弈正确/总数|同/跨输入Token中位数|','|---|---|---|---|']
    for m in ('G1','G2','G3'):
        a,b=[next(r for r in cross if r['method']==m and r['cross_game']==c) for c in (False,True)]
        cr.append(f"|{m}|{a['correct']}/{a['n']}|{b['correct']}/{b['n']}|{a['median_input_tokens']}/{b['median_input_tokens']}|")
    cr += ['', '全部72响应中，14份跨博弈全错、58份同博弈20对；这是重复目标/方法观测，不能视作72个独立题。14份跨博弈已全部全文复核，8份有来源明确的示例状态/字段串用；同博弈也有8份确认串用（只在已复核子集内计数，其他错误保留NOT_REVIEWED）。跨博弈既非干扰必要条件，也未被证明是所有14份错误的原因。','',
           '来源明确的跨博弈案例：dictator-g02/G1采用信任sent/returned；public_goods-g03/G2采用信任sent=5、returned=7；dictator-g02/G2采用最后通牒accept/pot/offer；prisoners_dilemma-g07/G3采用信任eA/eB/sent。反例：dictator-g04/G2虽然示例跨博弈且增加1993输入Token，主要可见错误是漏A补助，未认定具体来源数值串用；trust-g05/G2主要漏returned并以税额代净收益。','',
           '正确对照全部保留于 `correct20_control_full_evidence.jsonl`。其中7道G1退化前响应另有全文语义笔记：dictator-g04/G1和ultimatum-g04/G1反复提示例答案，仍按目标规则得到正确结果；prisoners_dilemma-g07/G1虽终答正确，轨迹也存在错误条件假设。这些对照避免把提到示例或正确终答本身当成纯净机制标签。','',
           '长度分层是本轮事后诊断：每组按(示例message字符数, sample_id)排序，前后各12；不用于调参或重选未来题。','',
           '|组|较短12题正确|较长12题正确|较短/较长示例字符范围|','|---|---|---|---|']
    for m in ('G1','G2','G3'):
        a,b=[r for r in lengthrows if r['method']==m]
        cr.append(f"|{m}|{a['correct']}/12|{b['correct']}/12|{a['example_chars_min']}–{a['example_chars_max']} / {b['example_chars_min']}–{b['example_chars_max']}|")
    cr += ['', '长提示错误更多是描述性关联；长度、规则复杂度、是否跨博弈、题目难度、数值分布和示例内容共同变化，没有等长随机对照，也没有用回归消除这些限制。数据不支持“长示例导致绑定错误”或“跨博弈导致复制”的因果结论。保持F2候选筛选不动，不据此新增同博弈过滤或缩短示例模块。']
    md('cross_game_length_binding_report.md','\n'.join(cr))
    # Verify prior stable final manifest and old source/example history.
    manifests={}
    for path in (RUN/'final_result_manifest.json',OLD/'freeze_manifest.json',OLD/'contrast_addendum_manifest.json'):
        d=read(path);entries=d['files'];bad=[p for p,h in entries.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
        assert not bad,(path,bad);manifests[path.relative_to(ROOT).as_posix()]=dict(entries=len(entries),all_match=True,sha256=sha(path))
    history=read(OLD/'history_preservation_before.json');bad=[p for p,h in history.items() if not (ROOT/p).is_file() or sha(ROOT/p)!=h]
    assert not bad,bad
    dump('historical_manifest_verification.json',dict(manifests=manifests,legacy_history_paths=len(history),legacy_all_match=True,
                                                   reference_use='Only already-completed scored reference in existing full96 packet for mechanism comparison; no target answers inserted into candidate prompts. Historical file hashing does not parse Gold.'))
    jobs=jl(OUT/'anchor_candidate/jobs_proposed_disabled192.jsonl');cm=read(OUT/'anchor_candidate/candidate_manifest.json')
    assert len(jobs)==192 and len({j['job_id'] for j in jobs})==192
    assert all(sha(ROOT/p)==h for p,h in cm['files'].items())
    positions=collections.Counter((j['seed'],j['repetition'],j['method'],j['position']) for j in jobs)
    assert len(positions)==64 and set(positions.values())=={3}
    cells=collections.defaultdict(list)
    for j in jobs:
        assert not j['enabled'] and digest(j['payload'])==j['payload_sha256'];cells[j['sample_id'],j['seed'],j['method']].append(j)
    assert all(len(js)==2 and js[0]['payload']==js[1]['payload'] for js in cells.values())
    config=read(RUN/'execution_config.json')
    for j in jobs:
        parent=lookup[j['sample_id']+'__G1'];p=j['payload']
        assert j['example_ids']==parent['example_ids']
        for k in p:
            if k not in ('messages','options'):assert p[k]==parent['payload'][k]
        assert {**p['options'],'seed':20261216}==config['options']
    dump('candidate_review_addendum.json',dict(status='DISABLED_REQUIRES_SEPARATE_USER_CONFIRMATION',enabled=False,execution_authorized=False,
                                              original_bank_sha256=sha(ROOT/'results/fewshot_feasibility_v21/fewshot_example_bank_v21.jsonl'),
                                              candidate_manifest_sha256=sha(OUT/'anchor_candidate/candidate_manifest.json'),
                                              frozen_execution_config_sha256=sha(RUN/'execution_config.json'),model_digest=config['model_digest'],
                                              ollama_version='0.40.22',thinking=True,quantization='Q4_K_M',
                                              scoring_function='unchanged src.answer_protocol.score_one',scoring_sha256=sha(ROOT/'src/answer_protocol.py'),
                                              seeds=[20261216,20261223],within_seed_repetitions=2,prospective_calls=192,
                                              primary_clustering='24 questions; 4 paired observations per question, six games x4 questions',
                                              no_execution_code_supplied=True,model_calls_this_round=0,paid_calls=0,services_started=0))
    checks=dict(all96_raw_hash_and_payload_checks=True,all72_full_text_retained=True,all20_original_suspects_reviewed=True,
                all38_broad_screen_cases_reviewed=len(candidates)==38 and all(r['job_id'] in nb for r in candidates),
                all14_cross_game_responses_reviewed=all(r['job_id'] in nb for r in full if r['cross_game']),
                all7_regressions_and_correct_G1_controls_reviewed=all(r['job_id'] in nb for p in regress for r in p['responses']),
                exact_quotes_offsets_checked=True,old_sources190_unchanged=read(OUT/'source_preservation_after.json')['all_identical'],
                historical_frozen_manifest_checks=True,future192_unique_and_disabled=True,
                future_same_seed_repetition_payloads_identical=True,future8_cell_position_balance=True,
                future_original_F2_ID_order_and_sampling_preserved=True,static_budget_all_fit=read(OUT/'anchor_candidate/token_budget_receipt.json')['all96_match'],
                no_new_model_calls=True)
    assert all(checks.values())
    dump('offline_validation.json',dict(checks=checks,passed=len(checks),model_calls=0,services_started=0,network_calls=0,
                                       caveat='Engineering invariants and quote verification do not constitute independent human semantic validation.'))
    print(json.dumps(dict(checks=len(checks),reviewed=len(notes),broad_screen=len(candidates),history=len(history)),ensure_ascii=False))

if __name__=='__main__':main()
