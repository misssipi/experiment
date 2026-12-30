"""Read-only full-response review display; lossless collapse of exact repeats."""
import json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'results/atomic_rule_knowledge_v11/execution72/analysis'
def compress(s):
    chunks=[];pos=0
    for m in re.finditer(r'(.{12,200}?)\1{2,}',s,re.S):
        chunks.append(s[pos:m.start()]);chunks.append(dict(exact_repeat=m.group(1),count=len(m.group())//len(m.group(1)),original_start=m.start(),original_end=m.end()));pos=m.end()
    chunks.append(s[pos:]);assert ''.join(c if isinstance(c,str) else c['exact_repeat']*c['count'] for c in chunks)==s
    return ''.join(c if isinstance(c,str) else '\n[LOSSLESS EXACT REPETITION '+str(c['count'])+' TIMES: '+c['exact_repeat']+']\n' for c in chunks)
def main():
    packets=[json.loads(s) for s in (OUT/'full72_symmetric_evidence.jsonl').read_text(encoding='utf8').splitlines()]
    game=sys.argv[1];start=int(sys.argv[2]);num=int(sys.argv[3]) if len(sys.argv)>3 else 3
    pp=sorted([r for r in packets if r['game_type']==game],key=lambda r:(r['sample_id'],('B0','B1','M').index(r['method'])))
    for r in pp[start:start+num]:
        print('\n',r['job_id'],'CORRECT',r['correct'],'ACTUAL',r['actual_answer'],'GOLD',r['expected_answer'],'STATE',r['public_target']['game_state'],'KNOWLEDGE',r['knowledge_ids'],'SOURCES',r['example_ids'])
        print('THINKING\n'+compress(r['thinking'])+'\nFINAL\n'+r['final'])
if __name__=='__main__':main()
