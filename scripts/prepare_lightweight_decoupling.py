"""Offline diagnostic preparation. Only development rows; never an inference import."""
import ast,hashlib,json,math,random,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.envelope_prompt import messages,schema
from src.lightweight_ir import execute
from scripts.document_benchmark_v1 import derive
from scripts.build_formal_candidate import template,validate
OUT=ROOT/'results/lightweight_screening_v1'
INSTRUCTION='''将编号收益规则转换为受限JSON IR，只输出rules数组。每个指定编号恰好一条，字段id、subject、condition、expression全为字符串。
subject为直接计入收益的主体标识；只算中间量/helper时为""。condition是原始生效条件，无条件写True。
expression是该规则对主体的有符号金额，或helper的中间数值，条件不满足的规则金额由执行器记0。
每条规则的输出变量固定为r_加原规则ID，例如R123的值用r_R123引用。所有已计算中间量必须用其对应r_R编号引用，不能使用未定义pool/base等别名。
允许输入状态字段、整数、短类别字符串（如'C'、'D'、'A'）、+ - * /、比较、and/or/not、min/max、Python三元表达式；禁止属性/索引/函数定义/import/循环。不支持winner_id等自定义函数；最高报价胜者用比较与三元表达式，遵守同价优先序。
不要把输入数值硬编码成最终答案。收益主体及helper必须区分。多个编号转移扣款/收款分别记账，不重复记helper。
所有主体收益由执行器最后合计subject非空的各条生效金额；无需输出额外最终收益规则。
只翻译target_rule_ids；其余规则只作语义上下文，不输出。中间量快照不能用后续结算后的值。'''

def irschema(ids,participants):
    return {'type':'object','properties':{'rules':{'type':'array','items':{'type':'object','properties':{
        'id':{'type':'string','enum':ids},'subject':{'type':'string','enum':participants+['']},
        'condition':{'type':'string'},'expression':{'type':'string'}},'required':['id','subject','condition','expression'],'additionalProperties':False}}},'required':['rules'],'additionalProperties':False}

def context(sample,targets):
    rules=sample['natural_language_rules'];keep=set(targets)
    # Public lexical helper definitions and conservative foundation closure.
    definitions={}
    for r in rules:
        for name in re.findall(r'(?:中间量|净收益|人数为|转移金额)([A-Za-z_][A-Za-z_0-9]*)',r['text']):definitions[name]=r['rule_id']
    while True:
        text=' '.join(r['text'] for r in rules if r['rule_id'] in keep)
        tokens=set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*',text));before=set(keep)
        if '公共池' in text:tokens.add('pool')
        if '胜者' in text:tokens.add('winner')
        keep.update(definitions[t] for t in tokens if t in definitions)
        if 'base' in tokens or '结算前净收益' in text:
            keep.update(rid for name,rid in definitions.items() if name.startswith('base_'))
        if any('快照' in r['text'] and r['rule_id'] in keep for r in rules):
            keep.update(r['rule_id'] for r in rules if r['text'].startswith('基础阶段'))
        if keep==before:break
    return [r for r in rules if r['rule_id'] in keep]

def job(s,condition,ids,index=0,budget=2048):
    public={k:s[k] for k in ('participants','public_constraints')}
    ctx=s['natural_language_rules'] if condition=='global' else context(s,ids)
    fields=set(re.findall(r'[A-Za-z_][A-Za-z_0-9]*',' '.join(r['text'] for r in ctx)))
    state=s['game_state'] if condition=='global' else {k:v for k,v in s['game_state'].items() if k in fields}
    public.update(game_state=state,natural_language_rules=ctx,target_rule_ids=ids)
    return {'job_id':condition+'__'+s['group_id']+(f'__{index}' if condition=='local' else ''),
        'instance_id':s['sample_id'],'condition':condition,'max_tokens':budget,'schema':irschema(ids,s['participants']),
        'messages':[{'role':'system','content':INSTRUCTION},{'role':'user','content':json.dumps(public,ensure_ascii=False,sort_keys=True)}]}

def main():
    if (OUT/'decoupling_preparation.json').exists():
        if list((OUT/'raw/decoupling').rglob('*.json')) or list((OUT/'raw/oracle').rglob('*.json')):raise SystemExit('Already running/frozen')
        for name in ('decoupling_preparation.json','decoupling_jobs.json'):
            p=OUT/name;archive=OUT/(p.stem+'_preflight_context_v0.json')
            if not archive.exists():archive.write_bytes(p.read_bytes())
    rows=[json.loads(l) for l in (OUT/'instances_public.jsonl').read_text(encoding='utf-8').splitlines()]
    rng=random.Random(20261216);jobs=[];targets={}
    for s in rows:
        ids=[r['rule_id'] for r in s['natural_language_rules']]
        candidates=[r for r in s['natural_language_rules'] if '仅当' in r['text']] or s['natural_language_rules']
        target=rng.choice(candidates)['rule_id'];targets[s['sample_id']]=target
        jobs.append({'job_id':'E1__'+s['group_id'],'sample_id':s['sample_id'],'instance_id':s['sample_id'],
            'condition':'E1','messages':messages(s,'direct'),'schema':schema(s),'max_tokens':1024})
        jobs.append(job(s,'E2',[target],budget=512))
        jobs.append(job(s,'global',ids))
        groups=[ids[i:i+4] for i in range(0,len(ids),4)]
        budgets=[2048//len(groups)]*len(groups);budgets[-1]+=2048-sum(budgets)
        for i,(group,b) in enumerate(zip(groups,budgets)):jobs.append(job(s,'local',group,i,b))
    (OUT/'decoupling_jobs.json').write_text(json.dumps(jobs,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'local_targets.json').write_text(json.dumps(targets,indent=2),encoding='utf-8')
    oracle=[];gold={};checks=[]
    # Only here, after the public job manifest is sealed, build allowed Oracle diagnostics.
    screen=[json.loads(l) for l in (OUT/'screening_public.jsonl').read_text(encoding='utf-8').splitlines()]
    for s in {r['sample_id']:r for r in screen+rows}.values():gold[s['sample_id']]=derive(s)
    for s in rows:
        d=gold[s['sample_id']];t=template(s['game_type'],int(s['rule_template_id'].rsplit('-v',1)[1]))
        rid={r['role']:next(p['rule_id'] for p in s['natural_language_rules'] if p['text']==r['text']) for r in t['rules']}
        def rename(expr):
            class Rename(ast.NodeTransformer):
                def visit_Name(self,node):return ast.copy_location(ast.Name(id='r_'+rid[node.id],ctx=node.ctx),node) if node.id in rid else node
                def visit_Call(self,node):
                    if isinstance(node.func,ast.Name) and node.func.id=='winner_id':
                        a,b,c=[ast.unparse(x) for x in node.args]
                        return self.visit(ast.parse(f"'A' if ({a}>={b} and {a}>={c}) else ('B' if {b}>={c} else 'C')",mode='eval').body)
                    return self.generic_visit(node)
            return ast.unparse(Rename().visit(ast.parse(expr,mode='eval')))
        ir={'rules':[{'id':rid[r['role']],'subject':r['target'] or '', 'condition':rename(r['condition']),'expression':rename(r['formula'])} for r in t['rules']]}
        result=execute(ir,s);assert result['answer']==d['answer'],(s['sample_id'],result,d['answer'])
        probes=[s['game_state']]
        for k,v in s['game_state'].items():
            if type(v) is int:
                for delta in (-1,1):
                    state=dict(s['game_state']);state[k]=v+delta
                    try:validate(s['game_type'],int(s['rule_template_id'].rsplit('-v',1)[1]),state)
                    except (ValueError,AssertionError,KeyError,ZeroDivisionError):continue
                    probes.append(state)
        d.update(oracle_ir=ir,probe_states=probes)
        checks.append({'sample_id':s['sample_id'],'E6':result,'matches_independent_reference':True})
        public={'game_state':s['game_state'],'participants':s['participants'],'rules_ir':ir}
        oracle.append({'job_id':'E4__'+s['group_id'],'instance_id':s['sample_id'],'condition':'E4','max_tokens':1024,
            'schema':schema(s),'messages':[{'role':'system','content':'Oracle诊断：给定的是正确IR。按依赖执行所有规则，r_R编号引用相应规则的金额；condition不满足为0；subject为空的是helper不计收益，其余主体金额相加。自行精确计算最终收益，只返回含answer键的JSON对象，分数写字符串。'},
                {'role':'user','content':json.dumps(public,ensure_ascii=False,sort_keys=True)}]})
    private=OUT/'diagnostic_inputs';private.mkdir(exist_ok=True)
    (private/'oracle_jobs.json').write_text(json.dumps(oracle,ensure_ascii=False,indent=2),encoding='utf-8')
    (private/'evaluation_gold.json').write_text(json.dumps(gold,ensure_ascii=False,indent=2),encoding='utf-8')
    (OUT/'E6_oracle_execution.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
    receipt={'public_job_count':len(jobs),'oracle_model_job_count':len(oracle),'oracle_execution_checks':len(checks),
        'public_jobs_sha256':hashlib.sha256((OUT/'decoupling_jobs.json').read_bytes()).hexdigest(),
        'local_input_context':'public lexical helper closure plus complete foundation clauses for snapshots; target groups <=4; required context inspected before calls',
        'output_budget':'global 2048; sum local group caps exactly2048 per instance; actual repeated context input counted',
        'selection_reads_model_outcomes':False,'oracle_inputs_only_for_E4_E6_and_offline_evaluation':True}
    (OUT/'decoupling_preparation.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    print(json.dumps(receipt))
if __name__=='__main__':main()
