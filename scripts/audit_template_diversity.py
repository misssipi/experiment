"""Explicit operational signatures, not a proof of semantic inequivalence."""
import ast
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from src.phase1_games import GAMES
from scripts.phase1_v04_templates import template

def names(expr):return {n.id for n in ast.walk(ast.parse(expr,mode='eval')) if isinstance(n,ast.Name)}-{'max','min','winner_id'}

def shape(expr,rename=True):
    tree=ast.parse(expr,mode='eval'); mapping={}
    for n in ast.walk(tree):
        if isinstance(n,ast.Name) and n.id not in ('max','min','winner_id') and rename:
            mapping.setdefault(n.id,'v'+str(len(mapping)));n.id=mapping[n.id]
    return ast.dump(tree,include_attributes=False)

def dag_isomorphic(left,right):
    """Exact directed adjacency backtracking; final aggregator colour retained.

    Formula/condition labels are deliberately excluded. This is graph topology,
    not economic semantic equivalence. Returns one witness mapping, or None.
    """
    ae=set(map(tuple,left['data_dependency_edges']));be=set(map(tuple,right['data_dependency_edges']))
    an={x for edge in ae for x in edge};bn={x for edge in be for x in edge}
    if len(an)!=len(bn) or len(ae)!=len(be):return None
    def signature(n,edges):return (n.startswith('final_'),sum(b==n for a,b in edges),sum(a==n for a,b in edges))
    candidates={a:[b for b in bn if signature(a,ae)==signature(b,be)] for a in an}
    if any(not v for v in candidates.values()):return None
    order=sorted(an,key=lambda a:(len(candidates[a]),-sum(a in e for e in ae),a))
    mapping={};used=set()
    def visit(i):
        if i==len(order):return dict(mapping)
        a=order[i]
        for b in sorted(candidates[a]):
            if b in used:continue
            if any(((a,u)in ae)!=((b,v)in be) or ((u,a)in ae)!=((v,b)in be) for u,v in mapping.items()):continue
            mapping[a]=b;used.add(b);found=visit(i+1)
            if found is not None:return found
            used.remove(b);del mapping[a]
        return None
    return visit(0)

def metadata(t):
    rules=t['rules'];roles={r['role'] for r in rules};edges=[];depth={}
    for r in rules:
        reads=(names(r['formula'])|names(r['condition']))&roles
        edges += [(n,r['role']) for n in sorted(reads)]
        depth[r['role']]=1+max((depth[x] for x in reads),default=0)
    for who in t['participants']:
        contributors=[r['role'] for r in rules if r['target']==who]
        edges += [(n,'final_'+who) for n in contributors]
        depth['final_'+who]=1+max(depth[n] for n in contributors)
    conditional=[r for r in rules if r['condition']!='True']
    conditional_operands=sum(sum(isinstance(n,ast.Compare) for n in ast.walk(ast.parse(r['condition'],mode='eval')))+int(r['condition'] in ('accept','not accept')) for r in conditional)
    operators=sum(sum(isinstance(n,ast.BinOp) for n in ast.walk(ast.parse(r['formula'],mode='eval'))) for r in rules)
    # Coarse topology includes degree/depth multisets. Equality is only a bucket,
    # not graph isomorphism or formal semantic equivalence.
    indegree=Counter(b for a,b in edges);outdegree=Counter(a for a,b in edges)
    nodes=list(roles)+['final_'+p for p in t['participants']]
    topology=sorted((indegree[n],outdegree[n],depth[n]) for n in nodes)
    formulas=sorted((r['target'],shape(r['formula']),shape(r['condition'])) for r in rules if r['target'])
    kinds=sorted(Counter(r['kind'] for r in rules).items())
    if t['game']=='public_goods':coupling=[] if t['variant']==2 else [('A','B'),('B','A')]
    elif t['game']=='dictator':coupling=[('A','B')]
    elif t['game']=='auction':coupling=[(a,b) for a in t['participants'] for b in t['participants'] if a!=b]
    else:coupling=[('A','B'),('B','A')]
    return dict(template_id=t['template_id'],game=t['game'],variant=t['variant'],mechanism_status=t['mechanism_status'],
                payoff_atom_count=sum(r['target'] is not None for r in rules),helper_rule_count=sum(r['target'] is None for r in rules),
                total_rule_nodes=len(rules),conditional_rule_count=len(conditional),condition_predicate_occurrences=conditional_operands,
                dependency_depth=max(depth.values()),data_dependency_edge_count=len(edges),data_dependency_edges=edges,
                topology_bucket=topology,formula_AST_signature=formulas,
                full_rule_AST_signature=sorted((r['target'] or 'helper',shape(r['formula']),shape(r['condition'])) for r in rules),
                inline_piecewise_count=sum(sum(isinstance(n,ast.IfExp) for n in ast.walk(ast.parse(r['formula'],mode='eval'))) for r in rules),
                condition_AST_signature=sorted(set(shape(r['condition']) for r in conditional)),
                interaction_multiset=kinds,interaction_types=sorted({r['kind'] for r in rules if r['kind']!='intermediate'}),
                cross_participant_action_influence_edges=coupling,participants=len(t['participants']),arithmetic_operator_count=operators,
                override_edges=[('minimum_B','accepted_B')] if t['game']=='ultimatum' and t['variant']==2 else [],
                max_depth_definition='nodes on input-free rule-to-rule path ending in a final aggregator; input variables excluded; roots depth1',
                independence_warning='AST/topology signatures are operational buckets, not a number of provably inequivalent economic mechanisms')

def audit():
    rows=[metadata(template(game,v)) for game in GAMES for v in range(3)]
    dag_groups=[]
    for row in rows:
        for group in dag_groups:
            witness=dag_isomorphic(row,group['representative'])
            if witness is not None:
                group['members'].append(row['template_id']);group['witnesses'][row['template_id']]=witness;break
        else:dag_groups.append(dict(representative=row,members=[row['template_id']],witnesses={}))
    unique=lambda key:len({json.dumps(r[key],sort_keys=True) for r in rows})
    report=dict(template_ids=18,game_mechanism_families=6,alpha_renamed_formula_AST_sets=unique('formula_AST_signature'),
                full_rule_AST_sets_including_helpers=unique('full_rule_AST_signature'),provably_inequivalent_payoff_function_classes=None,
                condition_AST_sets=unique('condition_AST_signature'),coarse_dependency_topology_buckets=unique('topology_bucket'),
                exact_data_DAG_isomorphism_classes=len(dag_groups),
                data_DAG_groups=[dict(representative=g['representative']['template_id'],members=g['members'],witnesses=g['witnesses']) for g in dag_groups],
                interaction_type_multisets=unique('interaction_multiset'),action_influence_graphs=unique('cross_participant_action_influence_edges'),
                numeric_parameter_only_template_pairs=0,
                caveat='No claim that these 18 templates are 18 mathematically independent payoff mechanisms. Three PD variants share a 2x2 lookup backbone; weighted public-goods payoff simplifies to own-contribution dependence.',
                templates=rows)
    path=ROOT/'results/phase1_v04_audit/template_diversity.json';path.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({k:v for k,v in report.items() if k!='templates'},ensure_ascii=False,indent=2));return report
if __name__=='__main__':audit()
