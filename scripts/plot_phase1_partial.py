"""Publication artifacts from the real observed-only partial analysis."""
from pathlib import Path
from collections import Counter
import sys,os,json
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/phase1_partial_analysis_v1';FIG=ROOT/'figures/phase1_partial_analysis_v1'
sys.path.insert(0,str(ROOT));sys.path.insert(0,str(ROOT/'.research-libs'))
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def main():
    os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mplconfig'));import matplotlib
    matplotlib.use('Agg');import matplotlib.pyplot as plt;import numpy as np
    from scripts.partial_analysis_stats import aggregate
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'svg.fonttype':'none','pdf.fonttype':42,'axes.spines.top':False,'axes.spines.right':False})
    FIG.mkdir(parents=True,exist_ok=True);performance=read(OUT/'performance.json');strata=read(OUT/'strata.json');coverage=read(OUT/'coverage.json');pairs=read(OUT/'paired_comparison.json');contrast=read(OUT/'contrasts.json')
    only=next((arg.split('=',1)[1] for arg in sys.argv if arg.startswith('--only=')),None)
    ds='deepseek_official|deepseek-flash|';cells=[ds+'direct',ds+'step_by_step'];labels=['Direct','Stepwise'];colors=['#4477AA','#EE7733'];manifest=[]
    def save(f,name,data,caption):
        if only and name!=only:plt.close(f);return
        f.text(.01,.005,'Observed partial responses only; intervals condition on received coverage.',fontsize=7,color='#555555')
        if not getattr(f,'_partial_manual_layout',False):f.tight_layout(rect=[0,.035,1,1])
        for ext in ['png','pdf','svg']:f.savefig(FIG/(name+'.'+ext),dpi=300,bbox_inches='tight',facecolor='white')
        (FIG/(name+'.json')).write_text(json.dumps(dict(caption=caption,data=data),ensure_ascii=False,indent=2),encoding='utf-8');plt.close(f);manifest.append(dict(name=name,caption=caption))
    def bars(name,cats,data,title,ylabel='Semantic answer accuracy',limit=True):
        f,ax=plt.subplots(figsize=(max(7,len(cats)*.8),4.9));xx=np.arange(len(cats))
        for i,method in enumerate(labels):
            for j,row in enumerate(data[method]):
                val=row.get('rate');pos=j+(i-.5)*.36
                if val is None:ax.text(pos,.02,'NA\nn=0',ha='center',fontsize=7,rotation=90);continue
                ax.bar(pos,val,width=.34,color=colors[i],label=method if j==0 else None)
                ci=row.get('ci95')
                if ci:ax.vlines(pos,ci[0],ci[1],color='black',linewidth=1)
                ax.text(pos,min((ci[1] if ci else val)+.025,1.025) if limit else val+.02,f'n={row["n"]}',ha='center',fontsize=6,rotation=90)
        ax.set_xticks(xx,cats,rotation=25,ha='right');ax.set_ylabel(ylabel);ax.set_title(title)
        if limit:ax.set_ylim(0,1.12)
        from matplotlib.patches import Patch
        ax.legend(handles=[Patch(color=c,label=l) for c,l in zip(colors,labels)])
        save(f,name,dict(categories=cats,series=data),title+'; n labels are received responses/pairs; 95% template-cluster intervals where estimable')
    games=['auction','dictator','prisoners_dilemma','public_goods','trust','ultimatum']
    cov={label:[dict(rate=next(x['coverage'] for x in coverage if x['cell']==cell and x['dimension']=='game_type' and x['value']==g),n=next(x['received'] for x in coverage if x['cell']==cell and x['dimension']=='game_type' and x['value']==g)) for g in games] for label,cell in zip(labels,cells)}
    bars('01_completion_by_game',games,cov,'Formal response coverage by game','Received / planned')
    metrics=['Overall micro','Core task macro','Auxiliary micro'];data={}
    for label,cell in zip(labels,cells):
        p=performance[cell];data[label]=[dict(rate=p['overall']['rates']['semantic_correct'],ci95=p['overall']['ci95']['semantic_correct'],n=p['overall']['n']),dict(rate=p['core_task_macro']['estimate'],ci95=p['core_task_macro']['ci95'],n=p['core']['n']),dict(rate=p['auxiliary']['rates']['semantic_correct'],ci95=p['auxiliary']['ci95']['semantic_correct'],n=p['auxiliary']['n'])]
    bars('02_overall_performance',metrics,data,'DeepSeek observed performance: different estimands shown explicitly')
    for num,dim,name in [(3,'task_type','task'),(4,'game_type','game'),(7,'difficulty','difficulty'),(8,'dependency_depth','dependency_depth'),(9,'payoff_atoms','payoff_atoms'),(10,'interaction_type','interaction'),(11,'split','ID_OOD'),(18,'helpers','helpers'),(19,'conditional_rules','conditional_rules'),(20,'total_rules','total_rules')]:
        cats=sorted({x['value'] for x in strata if x['dimension']==dim},key=lambda x:(isinstance(x,str),x))
        data={label:[dict(rate=x['rates']['semantic_correct'],ci95=x['ci95']['semantic_correct'],n=x['n'],templates=x['templates']) for cat in cats for x in strata if x['cell']==cell and x['dimension']==dim and x['value']==cat] for label,cell in zip(labels,cells)}
        bars(f'{num:02}_{name}',list(map(str,cats)),data,'Observed accuracy by '+name+' (associations, not causal effects)')
    raw=[json.loads(s) for s in (OUT/'scored_rows.jsonl').read_text(encoding='utf-8').splitlines()];rr=[r for r in raw if r['provider']=='deepseek_official'];tasks=['identification','single','combined','condition','subject','binding']
    f,axes=plt.subplots(1,2,figsize=(14,5.8));hm={};f._partial_manual_layout=True
    f.subplots_adjust(left=.14,right=.9,bottom=.23,top=.91,wspace=.43)
    heatmap_cmap=plt.get_cmap('YlGnBu').copy();heatmap_cmap.set_bad('#eeeeee')
    for ax,label,cell in zip(axes,labels,cells):
        arr=np.full((6,6),np.nan);grid=[]
        for i,g in enumerate(games):
            for j,t in enumerate(tasks):
                r=aggregate([r for r in rr if r['cell']==cell and r['game_type']==g and r['task_type']==t]);grid.append(dict(game=g,task=t,**r));v=r['rates']['semantic_correct']
                if v is not None:arr[i,j]=v
                ax.text(j,i,'NA\nn=0' if v is None else f'{v:.0%}\nn={r["n"]}',ha='center',va='center',fontsize=7,color='white' if v is not None and v>.6 else 'black')
        im=ax.imshow(arr,vmin=0,vmax=1,cmap=heatmap_cmap,aspect='auto');ax.set_xticks(range(6),tasks,rotation=40,ha='right');ax.set_yticks(range(6),games);ax.set_title(label);hm[label]=grid
    f.colorbar(im,cax=f.add_axes([.93,.25,.012,.56]),label='Semantic accuracy');save(f,'05_game_task_heatmap',hm,'Game x task accuracy; gray/NA means no received data, not zero ability. Detailed cluster intervals in JSON.')
    data={label:[dict(rate=performance[cell][family]['rates']['semantic_correct'],ci95=performance[cell][family]['ci95']['semantic_correct'],n=performance[cell][family]['n']) for family in ['core','auxiliary']] for label,cell in zip(labels,cells)}
    bars('06_core_auxiliary',['Core micro','Auxiliary micro'],data,'Core and auxiliary task micro averages')
    joint=pairs['micro']['joint'];f,ax=plt.subplots(figsize=(6,4.7));mat=np.array([[joint['both_wrong'],joint['stepwise_only']],[joint['direct_only'],joint['both_correct']]])
    ax.imshow(mat,cmap='Blues')
    for i in range(2):
        for j in range(2):ax.text(j,i,str(mat[i,j]),ha='center',va='center',fontsize=16)
    ax.set_xticks([0,1],['Stepwise wrong','Stepwise correct']);ax.set_yticks([0,1],['Direct wrong','Direct correct']);ax.set_title(f'Paired outcomes on {pairs["micro"]["n"]} common questions');save(f,'12_paired_outcomes',dict(joint=joint,n=pairs['micro']['n']),'Exact common sample IDs; semantic correctness transition counts, not independent observations')
    cats=[x['kind'] for x in contrast[cells[0]] if x['kind']!='all'];f,axes=plt.subplots(2,1,figsize=(11,8));data={}
    for ax,metric in zip(axes,['pair_correct','relation_correct']):
        for i,(label,cell) in enumerate(zip(labels,cells)):
            values=[next(x for x in contrast[cell] if x['kind']==cat) for cat in cats];data[label+'_'+metric]=values
            for j,v in enumerate(values):
                rate=v['rates'][metric]
                if rate is None:continue
                pos=j+(i-.5)*.36;ax.bar(pos,rate,width=.34,color=colors[i],label=label if j==0 else None)
                ci=v['ci95'][metric]
                if ci:ax.vlines(pos,*ci,color='black',linewidth=1)
                ax.text(pos,1.035,f'n={v["n"]}',rotation=90,fontsize=6,ha='center')
        shown={'query_scope_change':'Query scope','rename_equivariance':'Rename equivariance','rule_order_semantic_change':'Tax / grant order','state_semantic_change':'State: answer changes','state_semantic_invariance':'State: invariant','text_invariance':'Text invariant'}
        ax.set_xticks(range(len(cats)),[shown[c] for c in cats],rotation=20,ha='right');ax.set_ylim(0,1.14);ax.set_ylabel('Both answers correct' if metric=='pair_correct' else 'Relation satisfied');ax.legend(loc='upper right',bbox_to_anchor=(1,1.18),ncol=2,frameon=False)
    save(f,'13_semantic_contrasts',data,'Only complete observed pair endpoints; two-answer correctness differs from relation consistency. Linked template components clustered jointly.')
    categories=['Protocol failure','Rule-set mismatch','Single numeric mismatch','Combined map mismatch','Condition mismatch'];data={}
    for label,cell in zip(labels,cells):
        rs=[r for r in rr if r['cell']==cell]
        counts=[sum(not r['protocol_valid'] for r in rs)]+[sum(r['task_type']==t and r['interpretable'] and not r['semantic_correct'] for r in rs) for t in ['identification','single','combined','condition']]
        data[label]=[dict(rate=v,n=len(rs)) for v in counts]
    bars('14_observed_error_phenomena',categories,data,'Observable error counts; internal causes usually unidentifiable','Responses (overlapping labels)',False)
    errorcases=[json.loads(s) for s in (OUT/'error_cases.jsonl').read_text(encoding='utf-8').splitlines() if s.strip()]
    types=['Protocol','Rule set','Single value','Combined map','Condition','Subject','Binding','Visible arithmetic']
    def matches(r,i):
        if i==0:return not r['protocol_valid']
        if i==7:return any(c['cell']==r['cell'] and c['sample_id']==r['sample_id'] and c['internal_cause']=='E7_visible_equation_error' for c in errorcases)
        return r['task_type']==['identification','single','combined','condition','subject','binding'][i-1] and r['interpretable'] and not r['semantic_correct']
    f,ax=plt.subplots(figsize=(9,6));errmat=np.array([[sum(r['task_type']==t and matches(r,i) for r in rr) for t in tasks] for i in range(len(types))]);ax.imshow(errmat,cmap='Reds',aspect='auto')
    for i,kind in enumerate(types):
        for j,t in enumerate(tasks):
            n=sum(r['task_type']==t for r in rr);ax.text(j,i,f'{errmat[i,j]}\nn={n}',ha='center',va='center',fontsize=7,color='white' if errmat[i,j]>.55*errmat.max() else 'black')
    ax.set_xticks(range(6),tasks,rotation=20,ha='right');ax.set_yticks(range(len(types)),types);save(f,'15_error_types_by_task',dict(tasks=tasks,error_types=types,counts=errmat.tolist()),'Observable error types x task across 1623 received DS responses; labels overlap; visible arithmetic is local evidence, not sole cause. No unexecuted outcomes.')
    sen=read(OUT/'sensitivity.json');f,ax=plt.subplots(figsize=(7,4.7));dat={}
    for i,(label,cell) in enumerate(zip(labels,cells)):
        v=next(v for v in sen['rows'] if v['cell']==cell and v['dimension']=='all');lo=v['worst_all_missing_wrong'];hi=v['best_all_missing_correct'];ax.plot([lo,hi],[i,i],linewidth=10,color=colors[i],alpha=.45);ax.scatter([v['observed_accuracy']],[i],color=colors[i],zorder=5);dat[label]=v
        ax.text(hi+.01,i,f'observed n={v["observed"]}',fontsize=8,va='center')
    ax.set_yticks([0,1],labels);ax.set_xlim(0,1.1);ax.set_xlabel('Accuracy');ax.set_title('Completion bounds are not confidence intervals');save(f,'16_missingness_bounds',dat,'Segments: all missing wrong to all missing correct on 1049 planned; dots: observed-only accuracy. No imputation.')
    pp=[r for r in pairs['strata'] if r['dimension']=='task_type'];f,ax=plt.subplots(figsize=(8,4.7))
    for i,r in enumerate(pp):
        ax.scatter(r['difference'],i,color='#228833')
        if r['ci95']:ax.hlines(i,*r['ci95'],color='black')
        ax.text(.85,i,f'n={r["n"]}',fontsize=8,va='center')
    ax.axvline(0,color='gray',linestyle='--');ax.set_yticks(range(len(pp)),[r['value'] for r in pp]);ax.set_xlabel('Stepwise - Direct semantic accuracy');save(f,'17_paired_task_effects',pp,'Paired task effects, 95% template bootstrap; observed common IDs. Not the full-A Holm8 family.')
    if only:
        previous={r['name']:r for r in read(FIG/'figure_manifest.json')};previous.update({r['name']:r for r in manifest});manifest=sorted(previous.values(),key=lambda r:r['name'])
    (FIG/'figure_manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    (FIG/'captions.md').write_text('# Partial-analysis figure captions\n\n'+''.join('## '+r['name']+'\n\n'+r['caption']+'\n\n' for r in manifest),encoding='utf-8')
    print('Generated',len(manifest),'figures x SVG/PDF/PNG300dpi + JSON',flush=True)
if __name__=='__main__':main()
