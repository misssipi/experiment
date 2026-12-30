"""Derive isolated runtime copies from tested prior collection-only runtime.
Never edit or run historical workers. No network or model execution here.
"""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    for old,new in [('run_abstract_top1_worker.py','run_atomic_worker72.py'),('supervise_abstract_top1.py','supervise_atomic72.py')]:
        text=(ROOT/'scripts'/old).read_text(encoding='utf8')
        text=text.replace('abstract_execution_common','atomic_execution_common').replace('run_abstract_top1_worker.py','run_atomic_worker72.py').replace('48','72')
        if old.startswith('run_'):
            text=text.replace("{'J0_ORIGINAL_TOP1','J1_ABSTRACT_BRANCH_TOP1'}","{'B0','B1','M'}").replace("('J0_ORIGINAL_TOP1','J1_ABSTRACT_BRANCH_TOP1')","('B0','B1','M')")
            text=text.replace("assert len(p['messages'])==3 and len(j['example_ids'])==1 and j['seed']==20261216", "assert j['method'] in ('B0','B1','M') and p['options']['seed']==20261216\n            assert len(j['example_ids'])==(2 if j['method']=='B1' else 0)\n            assert len(p['messages'])==(3 if j['method']=='B1' or j['knowledge_ids'] else 2)")
        else:
            text=text.replace('jobs_top1_frozen_disabled72.jsonl','jobs_frozen_disabled72.jsonl')
        p=ROOT/'scripts'/new
        assert not p.exists(),'Refuse to overwrite runtime'
        compile(text,str(p),'exec');p.write_text(text,encoding='utf8')
if __name__=='__main__':main()
