"""Display complete response text for post-shutdown symmetric semantic review."""
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from scripts.analyze_staged24 import OUT, jl
from scripts.view_atomic_review import compress


def main():
    packets=jl(OUT/'full24_symmetric_evidence.jsonl')
    game=sys.argv[1]
    for packet in sorted([p for p in packets if p['game_type']==game],key=lambda p:(p['sample_id'],('B0','O1').index(p['method']))):
        print('\nJOB',packet['job_id'],'CORRECT',packet['correct'],'ACTUAL',packet['actual_answer'],'EXPECTED',packet['expected_answer'],
              'STATE',packet['public_target']['game_state'],'ORACLE',packet['oracle_states'])
        print('THINKING\n'+compress(packet['thinking'])+'\nFINAL\n'+packet['final'])


if __name__=='__main__':main()
