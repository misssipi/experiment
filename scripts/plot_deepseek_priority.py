"""Publication plots from complete DS-only local score artifacts."""
import sys,json,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    sys.path.insert(0,str(ROOT/'.research-libs'));os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mplconfig'))
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    out=ROOT/'results/deepseek_priority_v1';fig=ROOT/'figures/deepseek_priority_v1';fig.mkdir(parents=True,exist_ok=True)
    def read(p):return json.loads(p.read_text(encoding='utf-8'))
    summary=read(out/'scored/summary.json');analysis=read(out/'analysis/single_model_analysis.json')
    if not summary['complete'] or not analysis['complete']:raise ValueError('No plots from incomplete data')
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none','pdf.fonttype':42})
    def save(f,name,data):
        f.tight_layout()
        for ext in ('png','pdf','svg'):f.savefig(fig/(name+'.'+ext),dpi=300,bbox_inches='tight')
        (fig/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8');plt.close(f)
    for field in ('by_task','by_game','by_split'):
        methods=summary['methods'];cats=sorted({k for v in methods.values() for k in v[field]});f,ax=plt.subplots(figsize=(10,4))
        data={}
        for i,(cell,v) in enumerate(methods.items()):
            vals=[v[field][c]['semantic_answer_accuracy'] for c in cats];data[cell]=vals;ax.bar([j+i*.4 for j in range(len(cats))],vals,width=.4,label=cell.split('|')[1])
        ax.set_xticks([j+.2 for j in range(len(cats))],cats,rotation=25,ha='right');ax.set_ylim(0,1.05);ax.legend();ax.set_ylabel('Semantic accuracy');save(f,field,dict(categories=cats,values=data))
    strata=read(out/'scored/complexity_interaction_strata.json')
    for feature in ('payoff_atom_count','conditional_rule_count','dependency_depth'):
        f,ax=plt.subplots(figsize=(7,4))
        for cell,s in strata.items():
            xs=sorted(map(int,s[feature]));ax.plot(xs,[s[feature][str(x)]['semantic_answer_accuracy'] for x in xs],marker='o',label=cell.split('|')[1])
        ax.legend();ax.set_xlabel(feature);ax.set_ylabel('Semantic accuracy');ax.set_ylim(0,1.05);ax.set_title('Associations, not causal effects');save(f,feature,{k:v[feature] for k,v in strata.items()})
    cis=read(out/'analysis/supplementary_confidence_intervals.json')['cells'];keys=sorted(cis)
    f,ax=plt.subplots(figsize=(6,4));values=[cis[k]['estimate'] for k in keys];lower=[values[i]-cis[k]['interval95'][0] for i,k in enumerate(keys)];upper=[cis[k]['interval95'][1]-values[i] for i,k in enumerate(keys)]
    ax.bar(range(len(keys)),values,color=['#4477AA','#EE7733']);ax.vlines(range(len(keys)),[cis[k]['interval95'][0] for k in keys],[cis[k]['interval95'][1] for k in keys],color='black');ax.set_xticks(range(len(keys)),[k.split('|')[1] for k in keys]);ax.set_ylim(0,1.05);ax.set_ylabel('Core task macro SAA');ax.set_title('Template-cluster bootstrap 95% intervals');save(f,'core_macro_95CI',cis)
    contrast=read(out/'scored/contrasts.json');cats=sorted({c for v in contrast.values() for c in v['summary'] if c!='all_semantic_change_pairs'});f,ax=plt.subplots(figsize=(10,4))
    for i,(k,v) in enumerate(sorted(contrast.items())):ax.bar([j+i*.4 for j in range(len(cats))],[v['summary'][c]['pair_accuracy'] for c in cats],width=.4,label=k.split('|')[1])
    ax.set_xticks([j+.2 for j in range(len(cats))],cats,rotation=25,ha='right');ax.set_ylim(0,1.05);ax.legend();ax.set_ylabel('Both answers correct');save(f,'complete_contrast_pairs',contrast)
    counts=analysis['observed_error_counts'];f,ax=plt.subplots(figsize=(10,4));names=sorted(counts);ax.bar(range(len(names)),[counts[n] for n in names]);ax.set_xticks(range(len(names)),names,rotation=35,ha='right');ax.set_ylabel('Responses (multiple observable labels)');save(f,'error_phenomena',counts)
    joint=analysis['prompt_joint'];f,ax=plt.subplots(figsize=(7,4));names=list(joint);ax.bar(range(len(names)),[joint[n] for n in names]);ax.set_xticks(range(len(names)),names,rotation=15);ax.set_ylabel('Paired questions');save(f,'paired_prompt_outcomes',joint)
    interactions=sorted({v for cell in strata.values() for v in cell['interaction_type']});f,ax=plt.subplots(figsize=(11,4))
    for i,(k,v) in enumerate(sorted(strata.items())):ax.plot(range(len(interactions)),[v['interaction_type'][c]['semantic_answer_accuracy'] for c in interactions],marker='o',label=k.split('|')[1])
    ax.set_xticks(range(len(interactions)),interactions,rotation=35,ha='right');ax.set_ylim(0,1.05);ax.legend();ax.set_ylabel('Semantic accuracy');save(f,'payoff_interactions',{k:v['interaction_type'] for k,v in strata.items()})
    predictions=[json.loads(s) for s in (out/'analysis_inputs/raw/predictions.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()];tokens={m:{field:sum(r['usage'][field] for r in predictions if r['method']==m) for field in ('prompt_tokens','completion_tokens')} for m in ('direct','step_by_step')}
    f,ax=plt.subplots(figsize=(7,4));names=list(tokens);inputs=[tokens[m]['prompt_tokens'] for m in names];outputs=[tokens[m]['completion_tokens'] for m in names];ax.bar(range(2),inputs,label='Input');ax.bar(range(2),outputs,bottom=inputs,label='Output');ax.set_xticks(range(2),names);ax.legend();ax.set_ylabel('Actual tokens');save(f,'actual_tokens',tokens)
if __name__=='__main__':main()
