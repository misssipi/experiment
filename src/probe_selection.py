"""Candidate probe selection only. No Gold, reference implementation, or verdicts.

Typed signatures are hand-defined adaptations of PUBLIC template conditions.
Behavior differences are selection features, never semantic error labels.
"""
import ast
import copy
import random
from runtime import execute

def domain(game,s):
    if game=='public_goods':
        return [dict(s,cA=a,cB=b) for a in range(s['endowment']+1) for b in range(s['endowment']+1)]
    if game=='trust':
        return [dict(s,sent=a,returned=b) for a in range(s['endowment']+1) for b in range(s['multiplier']*a+1)]
    return [dict(s,offer=a) for a in range(s['pot']+1)]

def candidates(game,state,seed,limit=64):
    rng=random.Random(seed);values=domain(game,state)
    return rng.sample(values,min(limit,len(values)))

def behavior(program,state):
    try:
        result=execute(state,program)
        return tuple(result.get(k,'MISSING') for k in ['payoff_A','payoff_B'])
    except (ValueError,TypeError,KeyError,ZeroDivisionError,SyntaxError): return ('ERROR',)

def hypotheses(program,limit=8):
    result=[];seen=set()
    replacements={ast.Add:ast.Sub,ast.Sub:ast.Add,ast.Mult:ast.Add,ast.Div:ast.Mult,ast.GtE:ast.Gt,ast.Gt:ast.GtE,ast.Lt:ast.LtE,ast.LtE:ast.Lt}
    for i,rule in enumerate(program):
        tree=ast.parse(rule['expression'],mode='eval');nodes=list(ast.walk(tree))
        for j,node in enumerate(nodes):
            if type(node) not in replacements: continue
            altered=copy.deepcopy(tree);old=list(ast.walk(altered))[j]
            replacement=replacements[type(old)]()
            for parent in ast.walk(altered):
                for field,value in ast.iter_fields(parent):
                    if value is old: setattr(parent,field,replacement)
                    elif isinstance(value,list): setattr(parent,field,[replacement if v is old else v for v in value])
            variant=copy.deepcopy(program);variant[i]['expression']=ast.unparse(altered)
            key=str([(r['target'],r['expression']) for r in variant])
            if key not in seen: result.append(variant);seen.add(key)
            if len(result)>=limit: return result
    return result

def boundary_score(game,s):
    if game=='public_goods': return sum(v in {0,s['endowment'],s['threshold']-1,s['threshold'],s['threshold']+1} for v in [s['cA'],s['cB']])
    if game=='trust': return int(s['sent'] in {0,s['endowment']})+int(s['returned'] in {0,s['multiplier']*s['sent'],s['threshold']-1,s['threshold'],s['threshold']+1})
    return int(s['offer'] in {0,s['pot'],s['minimum']-1,s['minimum'],s['minimum']+1,s['threshold']-1,s['threshold'],s['threshold']+1})

def signature(game,s):
    if game=='public_goods': return (s['cA']+s['cB']>0,s['cA']>=s['threshold'],s['cB']>=s['threshold'])
    if game=='trust': return (s['sent']>0,s['returned']>0,s['returned']>=s['threshold'])
    return (s['offer']>=s['minimum'],s['offer']>=s['threshold'])

def select_all(game,state,program,seed,budget=3):
    pool=candidates(game,state,seed);variants=hypotheses(program)
    base=[behavior(program,s) for s in pool]
    differences=[{j for j,p in enumerate(variants) if behavior(p,s)!=base[i]} for i,s in enumerate(pool)]
    chosen={};size=min(budget,len(pool))
    chosen['random']=random.Random(seed+10000).sample(range(len(pool)),size)
    chosen['boundary']=sorted(range(len(pool)),key=lambda i:(-boundary_score(game,pool[i]),i))[:size]
    for method in ['generic_mutation','typed_coverage','mutation_plus_typed']:
        order=[];covered=set();patterns=set()
        for step in range(size):
            def priority(i):
                gain=len(differences[i]-covered);new=int(signature(game,pool[i]) not in patterns)
                return (new,gain if method!='typed_coverage' else 0,-i) if method=='typed_coverage' else (gain,new if method=='mutation_plus_typed' else 0,-i)
            i=max((i for i in range(len(pool)) if i not in order),key=priority)
            order.append(i);covered|=differences[i];patterns.add(signature(game,pool[i]))
        chosen[method]=order
    return {'pool':pool,'orders':chosen,'search_executions':len(pool)*(1+len(variants)),
      'hypotheses':len(variants),'budget':size,'signature_source':'hand_defined_public_template_conditions_not_gold_graph',
      'note':'All policies share charged fixed candidate/behavior table; this isolates selection, not end-to-end compute efficiency.'}
