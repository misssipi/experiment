"""Publication artifacts from saved real scores/non-LLM audit, never mock values."""
import importlib.metadata
import json
import os
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.research-libs'))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'.mplconfig'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

RESULTS=ROOT/'results/phase1_pilot_v04';FIG=ROOT/'figures/phase1_pilot_v04'
METHODS=('direct','step_by_step');LABELS=('Direct','Structured steps');COLORS=('#4477AA','#EE7733')
def load(path):return json.loads(path.read_text(encoding='utf-8'))
def save(fig,name):
    fig.tight_layout()
    for ext in ('svg','pdf','png'):fig.savefig(FIG/(name+'.'+ext),dpi=300,bbox_inches='tight')
    plt.close(fig)

def grouped(labels,left,right,title,name,ylabel='Accuracy',counts=None):
    fig,ax=plt.subplots(figsize=(max(5.5,len(labels)*1.0),3.6));x=np.arange(len(labels));w=.35
    ax.bar(x-w/2,left,w,label=LABELS[0],color=COLORS[0]);ax.bar(x+w/2,right,w,label=LABELS[1],color=COLORS[1])
    ax.set_xticks(x,labels,rotation=20 if len(labels)>4 else 0,ha='right' if len(labels)>4 else 'center')
    ax.set_ylim(0,1.12);ax.set_ylabel(ylabel);ax.set_title(title);ax.legend(frameon=False)
    if counts:
        for i,count in enumerate(counts):ax.text(i,.02,f'n={count}',ha='center',fontsize=8)
    save(fig,name)

def main():
    FIG.mkdir(parents=True,exist_ok=True)
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','pdf.fonttype':42})
    s=load(RESULTS/'summary.json');scores={m:load(RESULTS/(m+'_scores.json')) for m in METHODS}
    baseline=load(ROOT/'results/phase1_v04_audit/shortcuts_pilot_v04.json')
    names=list(baseline['summaries'])+list(METHODS)
    values=[baseline['summaries'][m]['mean']['end_to_end_accuracy'] for m in baseline['summaries']]+[scores[m]['by_task']['identification']['end_to_end_accuracy'] for m in METHODS]
    fig,ax=plt.subplots(figsize=(8.5,3.7));ax.bar(range(len(names)),values,color=['#999999']*6+list(COLORS))
    for i,v in enumerate(values):ax.text(i,v+.02,f'{v:.2f}',ha='center',fontsize=8)
    random_i=names.index('random');ax.errorbar(random_i,values[random_i],yerr=baseline['summaries']['random']['sd']['end_to_end_accuracy'],fmt='none',color='black',capsize=3)
    ax.set_xticks(range(len(names)),[n.replace('_',' ') for n in names],rotation=25,ha='right');ax.set_ylim(0,1.15);ax.set_ylabel('Rule-set exact match');ax.set_title('18 identification questions; random error bar = seed SD, not a CI')
    save(fig,'shortcut_comparison')
    grouped(['End-to-end','Protocol valid','Answer schema valid'],
            [scores['direct']['summary'][k]/72 if k!='end_to_end_accuracy' else scores['direct']['summary'][k] for k in ('end_to_end_accuracy','protocol_valid','answer_schema_valid')],
            [scores['step_by_step']['summary'][k]/72 if k!='end_to_end_accuracy' else scores['step_by_step']['summary'][k] for k in ('end_to_end_accuracy','protocol_valid','answer_schema_valid')],
            'Developer pilot: 72 paired questions / 36 states / 18 templates','overall')
    tasks=['identification','condition','single','combined']
    grouped(tasks,*[[scores[m]['by_task'][t]['end_to_end_accuracy'] for t in tasks] for m in METHODS],
            'Strict task EM: answer-shape failures remain (n=18/task)','tasks',counts=[18]*4)
    games=sorted(scores['direct']['by_game'])
    grouped([g.replace('_',' ') for g in games],*[[scores[m]['by_game'][g]['end_to_end_accuracy'] for g in games] for m in METHODS],
            'Game exact match (12 questions per game)','games',counts=[12]*6)
    complexity=load(RESULTS/'complexity_groups.json')
    fig,axes=plt.subplots(1,3,figsize=(11,3.4))
    for ax,feature,label in zip(axes,('payoff_atom_count','conditional_rule_count','dependency_depth'),('Payoff atoms','Conditional atoms','DAG depth (nodes)')):
        for m,color,method_label in zip(METHODS,COLORS,LABELS):
            cells=complexity[m][feature];x=sorted(map(int,cells));y=[cells[str(v)]['accuracy'] for v in x]
            ax.plot(x,y,'o-',color=color,label=method_label)
        ax.set_xlabel(label);ax.set_ylim(0,1.08);ax.set_ylabel('Exact match');ax.set_xticks(x)
        for value in x:ax.text(value,.02,'n='+str(cells[str(value)]['total']),ha='center',fontsize=7)
    axes[0].legend(frameon=False,fontsize=8);fig.suptitle('Strict EM: game/template/protocol confounded (not causal)')
    save(fig,'complexity')
    pair=s['paired'];labels=['Both correct','Direct only','Steps only','Both wrong'];vals=[pair['both_correct'],pair['correct_to_incorrect'],pair['incorrect_to_correct'],pair['both_incorrect']]
    fig,ax=plt.subplots(figsize=(5.6,3.5));bars=ax.bar(labels,vals,color=['#228833','#4477AA','#EE7733','#BB5566'])
    ax.bar_label(bars);ax.set_ylabel('Paired questions');ax.set_ylim(0,max(vals)+8);ax.set_title('Paired outcomes; 72 questions share 18 templates')
    save(fig,'paired_outcomes')
    sensitivity=load(RESULTS/'posthoc_content_sensitivity.json')
    grouped(['Strict protocol EM','Post-hoc content check'],
            [scores['direct']['summary']['end_to_end_accuracy'],sensitivity['methods']['direct']['end_to_end_accuracy']],
            [scores['step_by_step']['summary']['end_to_end_accuracy'],sensitivity['methods']['step_by_step']['end_to_end_accuracy']],
            'Protocol/answer-shape failure: sensitivity is NOT primary','protocol_sensitivity')
    grouped(tasks,*[[sensitivity['by_task'][m][t]['end_to_end_accuracy'] for t in tasks] for m in METHODS],
            'POST-HOC content check: not primary / n=18 per task','content_tasks',counts=[18]*4)
    content_file=RESULTS/'reviewed_content_errors.jsonl'
    if content_file.exists():
        content_rows=[json.loads(x) for x in content_file.read_text(encoding='utf-8').splitlines() if x.strip()]
        cats=sorted({c for r in content_rows for c in r['error_types']});x=np.arange(len(cats));w=.35
        fig,ax=plt.subplots(figsize=(8.8,3.8))
        for j,(m,color,lab) in enumerate(zip(METHODS,COLORS,LABELS)):
            vals=[sum(r['method']==m and c in r['error_types'] for r in content_rows) for c in cats]
            ax.bar(x+(j-.5)*w,vals,w,color=color,label=lab)
        ax.set_xticks(x,[c.replace('_',' ') for c in cats],rotation=25,ha='right');ax.set_ylabel('Responses (multiple labels)');ax.legend(frameon=False)
        ax.set_title('POST-HOC content errors; visible evidence only / K = uncertain cause');save(fig,'content_errors')
    reviewed=RESULTS/'reviewed_errors.jsonl'
    if reviewed.exists():
        rows=[json.loads(x) for x in reviewed.read_text(encoding='utf-8').splitlines() if x.strip()]
        categories=sorted({c for r in rows for c in r['error_types']})
        fig,ax=plt.subplots(figsize=(max(7,len(categories)*1.1),3.8));x=np.arange(len(categories));w=.35
        for j,(m,color,lab) in enumerate(zip(METHODS,COLORS,LABELS)):
            vals=[sum(r['method']==m and c in r['error_types'] for r in rows) for c in categories]
            ax.bar(x+(j-.5)*w,vals,w,label=lab,color=color)
        ax.set_xticks(x,[c.split('_',1)[0] for c in categories]);ax.set_ylabel('Annotated wrong responses');ax.legend(frameon=False)
        ax.set_title('Observable error labels; multiple labels / no independent human adjudication');save(fig,'errors')
    lock=sorted(f'{d.metadata["Name"]}=={d.version}' for d in importlib.metadata.distributions(path=[str(ROOT/'.research-libs')]))
    (ROOT/'requirements-figures.lock').write_text('\n'.join(lock)+'\n',encoding='utf-8')
    manifest={'matplotlib':matplotlib.__version__,'numpy':np.__version__,'input_summary_sha256':__import__('hashlib').sha256((RESULTS/'summary.json').read_bytes()).hexdigest(),
              'artifacts':[p.name for p in sorted(FIG.iterdir()) if p.suffix in ('.pdf','.svg','.png')],
              'note':'Only real pilot scores and explicitly non-LLM baselines. These are developer pilot figures, not formal multi-model results.'}
    (FIG/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps(manifest,indent=2))
if __name__=='__main__':main()
