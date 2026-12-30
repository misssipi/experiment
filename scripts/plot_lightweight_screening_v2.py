"""Offline plots of observed development results; never imputes missing cells."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.research-libs'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
OUT=ROOT/'results/lightweight_screening_v2';DEST=ROOT/'figures/lightweight_screening_v2'
def save(fig,name,data):
    DEST.mkdir(parents=True,exist_ok=True)
    for ext in ('png','pdf','svg'):fig.savefig(DEST/(name+'.'+ext),dpi=300,bbox_inches='tight')
    (DEST/(name+'.json')).write_text(json.dumps(data,indent=2),encoding='utf-8');plt.close(fig)
def main():
    summary=json.loads((OUT/'screening_summary.json').read_text(encoding='utf-8'))
    models=['qwen3_0.6b','qwen3_1.7b','qwen3_4b'];labels=['0.6B','1.7B','4B']
    fig,axes=plt.subplots(1,2,figsize=(10,4),sharey=True)
    for axis,metric,title in zip(axes,['accuracy','core_macro'],['Overall (72 development questions)','Core task macro (36 questions)']):
        for offset,mode,color in [(-.18,'direct','#718096'),(.18,'step_by_step','#3182ce')]:
            axis.bar([i+offset for i in range(3)],[100*summary[m+'/'+mode][metric] for m in models],.34,label=mode,color=color)
        axis.set_xticks(range(3),labels);axis.set_ylim(0,105);axis.set_title(title);axis.set_ylabel('Observed accuracy (%)');axis.legend(fontsize=8)
    fig.suptitle('Qwen3 CPU / Q4_K_M / Native thinking disabled')
    save(fig,'screening_accuracy',summary)
    data=json.loads((OUT/'translation_summary.json').read_text(encoding='utf-8'))
    fig,ax=plt.subplots(figsize=(7,4.5))
    for m,color in zip(models[1:],['#3182ce','#d97706']):
        for mode,marker in [('global','o'),('local','^')]:
            row=data[m][mode];x=row['wall_seconds']/24;y=100*row['semantic_correct']
            ax.scatter(x,y,s=80,c=color,marker=marker);ax.annotate(m.replace('qwen3_','')+' '+mode,(x,y),xytext=(5,6),textcoords='offset points')
    ax.set_xlabel('Mean end-to-end seconds per instance');ax.set_ylabel('Final payoff accuracy (%)');ax.set_ylim(-5,105)
    ax.set_title('Predicted IR + executor: 24 development instances\nEqual output caps; input/call budgets differ')
    save(fig,'translation_accuracy_latency',data)
if __name__=='__main__':main()
