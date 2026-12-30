"""Source-traceable SSA arithmetic IR preparation. Structure is derived, not guessed."""
import ast

SCHEMA={'type':'object','properties':{'program':{'type':'array','items':{
    'type':'object','properties':{k:{'type':'string'} for k in ['id','target','expression','source_span']},
    'required':['id','target','expression','source_span'],'additionalProperties':False}}},
    'required':['program'],'additionalProperties':False}

def prepare(document: dict, state: dict, source_rules: list[str]):
    if not isinstance(document,dict) or set(document)!={'program'}: raise ValueError('IR object schema')
    statements=document['program']
    if not isinstance(statements,list) or not 1<=len(statements)<=100: raise ValueError('IR list schema')
    targets={};ids=set();annotations={}
    for row in statements:
        if not isinstance(row,dict) or set(row)!={'id','target','expression','source_span'} or any(type(v) is not str for v in row.values()): raise ValueError('Statement schema')
        if not row['id'] or row['id'] in ids: raise ValueError('Duplicate rule ID')
        ids.add(row['id']);target=row['target']
        if not target.isidentifier() or target.startswith('_') or target in state or target in targets or target in ('min','max'): raise ValueError('Duplicate/invalid target')
        if not row['source_span'] or not any(row['source_span'] in text for text in source_rules): raise ValueError('Source evidence absent')
        targets[target]=row
        if len(row['expression'])>2048: raise ValueError('Expression length')
        tree=ast.parse(row['expression'],mode='eval')
        reads={n.id for n in ast.walk(tree) if isinstance(n,ast.Name)}-{'min','max'}
        annotations[row['id']]={'reads':sorted(reads),'writes':[target],'source_span':row['source_span']}
    pending=list(statements);ordered=[];available=set(state);edges=[]
    while pending:
        ready=[r for r in pending if set(annotations[r['id']]['reads'])<=available]
        if not ready: raise ValueError('Unknown dependency or cycle')
        for row in ready:
            for name in annotations[row['id']]['reads']:
                if name in targets: edges.append([targets[name]['id'],row['id']])
            ordered.append({k:row[k] for k in ['id','target','expression']})
            available.add(row['target']);pending.remove(row)
    if not {'payoff_A','payoff_B'}<=set(targets): raise ValueError('Final outputs absent')
    return ordered,{'rules':annotations,'dependency_edges':edges,'note':'Source-span presence is provenance, not semantic correctness.'}
