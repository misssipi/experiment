"""Real-result publication plots. Partial runs get engineering plots only."""
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'.research-libs'))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
FIG=ROOT/'figures/formal_v1';OUT=ROOT/'results/formal_v1_analysis'
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def label(key):return key.split('|')[0].split('-')[0].upper()+(' Steps' if key.endswith('step_by_step') else ' Direct')
def save(fig,name,data):
    fig.tight_layout()
    for ext in ('png','pdf','svg'):fig.savefig(FIG/(name+'.'+ext),dpi=300,bbox_inches='tight')
    (FIG/(name+'.json')).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8');plt.close(fig)
def bars(name,title,labels,values,ylabel='Accuracy'):
    fig,ax=plt.subplots(figsize=(max(6,len(labels)*.9),3.7));ax.bar(range(len(labels)),values,color='#4477AA');ax.set_xticks(range(len(labels)),labels,rotation=25,ha='right');ax.set_ylabel(ylabel);ax.set_title(title)
    if ylabel=='Accuracy':ax.set_ylim(0,1.05)
    save(fig,name,dict(labels=labels,values=values,title=title))
def heat(name,title,groups,field):
    keys=sorted(groups);cols=sorted({t for k in keys for t in groups[k][field]});matrix=[[groups[k][field].get(t,{}).get('semantic_accuracy',float('nan')) for t in cols] for k in keys]
    fig,ax=plt.subplots(figsize=(max(7,len(cols)*1.3),4));im=ax.imshow(matrix,vmin=0,vmax=1,cmap='Blues',aspect='auto');ax.set_xticks(range(len(cols)),cols,rotation=25,ha='right');ax.set_yticks(range(len(keys)),[label(k) for k in keys]);ax.set_title(title);fig.colorbar(im,ax=ax,label='Semantic accuracy')
    for i in range(len(keys)):
        for j in range(len(cols)):
            if np.isfinite(matrix[i][j]):ax.text(j,i,f'{matrix[i][j]:.2f}',ha='center',va='center',fontsize=8)
    save(fig,name,dict(cells=keys,categories=cols,matrix=matrix,title=title))
def main():
    FIG.mkdir(parents=True,exist_ok=True);plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
    report=read(OUT/'extended_analysis.json');integrity=read(OUT/'integrity.json');groups=report['by_cell'];keys=sorted(groups)
    bars('00_execution_coverage','Formal execution coverage'+(' (INCOMPLETE)' if not report['complete'] else ''),[label(k) for k in keys],[groups[k]['received'] for k in keys],ylabel='Received / 1049 planned')
    bars('01_protocol_vs_extraction','Observed protocol extraction'+(' (partial engineering data)' if not report['complete'] else ''),[label(k) for k in keys],[groups[k]['observed_only']['valid_extraction'] or 0 for k in keys])
    if not report['complete']:
        (FIG/'README.md').write_text('Incomplete engineering-stopped run. Only coverage and extraction figures are generated; no full-benchmark rankings, complexity or generalization plots. JSON source data and PNG300dpi/PDF/SVG saved.\n',encoding='utf-8');print('Partial engineering plots only');return
    primary=read(ROOT/'results/formal_v05/summary.json');direct=[k for k in keys if k.endswith('|direct')]
    bars('02_core_comparison','Core task macro semantic accuracy',[label(k) for k in direct],[primary['methods'][k]['primary_core_task_macro_semantic_accuracy'] for k in direct])
    bars('03_overall_comparison','All-task micro accuracy (secondary)',[label(k) for k in direct],[groups[k]['observed_only']['semantic_accuracy'] for k in direct])
    heat('04_task_heatmap','Task results; core and auxiliary reported separately',groups,'by_task');heat('05_game_heatmap','Economic game results',groups,'by_game');heat('06_generalization','Project-defined ID/OOD and controlled variations',groups,'by_split')
    fig,ax=plt.subplots(figsize=(7,3.8));x=np.arange(len(direct));w=.35
    for offset,t,color in [(-w/2,'single','#4477AA'),(w/2,'combined','#EE7733')]:ax.bar(x+offset,[groups[k]['by_task'][t]['semantic_accuracy'] for k in direct],w,label=t,color=color)
    ax.set_xticks(x,[label(k) for k in direct],rotation=20);ax.set_ylim(0,1.05);ax.set_title('Single versus combined: task mixtures differ');ax.legend(frameon=False);save(fig,'07_single_combined',dict(groups={k:groups[k]['by_task'] for k in direct}))
    strata=read(ROOT/'results/formal_v05/complexity_interaction_strata.json')
    for feature in ('payoff_atom_count','dependency_depth','conditional_rule_count'):
        fig,ax=plt.subplots(figsize=(7,3.8))
        for k in direct:
            data=strata[k][feature];xs=sorted(map(int,data));ax.plot(xs,[data[str(v)]['semantic_answer_accuracy'] for v in xs],marker='o',label=label(k))
        ax.set_ylim(0,1.05);ax.set_xlabel(feature);ax.set_ylabel('Semantic accuracy');ax.set_title('Associations, not causal effects');ax.legend(frameon=False,fontsize=7);save(fig,'08_'+feature,{k:strata[k][feature] for k in direct})
    contrast=read(ROOT/'results/formal_v05/contrasts.json');kinds=sorted({t for k in direct for t in contrast[k]['summary'] if t!='all_semantic_change_pairs'});matrix=[[contrast[k]['summary'].get(t,{}).get('pair_accuracy',float('nan')) for t in kinds] for k in direct]
    fig,ax=plt.subplots(figsize=(9,3.8));im=ax.imshow(matrix,vmin=0,vmax=1,cmap='Blues',aspect='auto');ax.set_xticks(range(len(kinds)),kinds,rotation=25,ha='right');ax.set_yticks(range(len(direct)),[label(k) for k in direct]);ax.set_title('284 complete contrast relations: both answers correct');fig.colorbar(im,ax=ax);save(fig,'09_contrast_pairs',dict(cells=direct,kinds=kinds,matrix=matrix))
    for model,data in report['prompt_joint'].items():bars('10_prompt_'+model.split('-')[0],model+' paired prompt outcomes',['Both correct','Direct only','Steps only','Both wrong'],[data[x] for x in ('both_correct','direct_only','steps_only','both_wrong')],ylabel='Questions')
    counts=report['observed_error_label_counts'];bars('11_error_phenomena','Observed errors; internal causes often unknown',list(counts),list(counts.values()),ylabel='Cases (multiple labels)')
    common=report['cross_model_shared_errors'];hist={n:sum(x['model_count']==n for x in common) for n in (2,3,4)};bars('12_shared_errors','Cross-model shared failures (including abstentions)',[str(n)+' models' for n in hist],list(hist.values()),ylabel='Questions')
    records=[json.loads(x) for x in (OUT/'response_records.jsonl').read_text(encoding='utf-8').splitlines()];cost={k:sum(float(r['estimated_original_busy_no_discount_cny']) for r in records if r['model']+'|'+r['method']==k) for k in keys};bars('13_cost','Estimated original-price cost; not provider invoice',[label(k) for k in keys],[cost[k] for k in keys],ylabel='CNY estimate')
    interactions={k:{'by_interaction':{t:{'semantic_accuracy':v['semantic_answer_accuracy']} for t,v in strata[k]['interaction_type'].items()}} for k in direct};heat('14_interactions','Overlapping payoff-interaction categories',interactions,'by_interaction')
    fig,ax=plt.subplots(figsize=(8,3.8));x=np.arange(len(keys));inputs=[sum(r['usage']['prompt_tokens'] for r in records if r['model']+'|'+r['method']==k) for k in keys];outputs=[sum(r['usage']['completion_tokens'] for r in records if r['model']+'|'+r['method']==k) for k in keys];ax.bar(x,inputs,label='Input',color='#4477AA');ax.bar(x,outputs,bottom=inputs,label='Output',color='#EE7733');ax.set_xticks(x,[label(k) for k in keys],rotation=25,ha='right');ax.set_ylabel('Actual tokens');ax.set_title('Token consumption by setting');ax.legend(frameon=False);save(fig,'15_tokens',dict(cells=keys,input_tokens=inputs,output_tokens=outputs))
    (FIG/'README.md').write_text('Real frozen v1.0 formal results only. PNG300dpi, vector PDF/SVG, per-figure JSON data. Error labels describe observable phenomena, not inferred internal causes. Shared templates/contrasts are dependent; refer to clustered confidence intervals in the statistical report.\n',encoding='utf-8');print('Generated full formal publication plots')
if __name__=='__main__':main()
