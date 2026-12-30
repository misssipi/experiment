"""Show complete response text for one or more selected post-run cases."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.analyze_oracle4b24 import OUT,jl
from scripts.view_atomic_review import compress


def main():
    game=sys.argv[1];start=int(sys.argv[2]) if len(sys.argv)>2 else 0
    count=int(sys.argv[3]) if len(sys.argv)>3 else 1
    packets=sorted([p for p in jl(OUT/'full24_symmetric_evidence.jsonl') if p['game_type']==game],key=lambda p:(p['sample_id'],('B0','O1').index(p['method'])))
    for p in packets[start:start+count]:
        print('\nJOB',p['job_id'],'CORRECT',p['correct'],'ACTUAL',p['actual_answer'],'EXPECTED',p['expected_answer'],
              'STATE',p['public_target']['game_state'],'ORACLE',p['oracle_states'])
        print('THINKING\n'+compress(p['thinking'])+'\nFINAL\n'+p['final'])


if __name__=='__main__':main()
