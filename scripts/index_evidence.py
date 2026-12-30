"""Fingerprint downloaded evidence and emit a provisional, explicitly coded matrix."""
import csv
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[1]
DIMENSIONS=['atomic_rules','formalization','dependencies','typed_payoff_interaction','conditions','composition','symbolic_solving','semantic_consistency','counterfactual_generation','metamorphic_relations','error_model_test_generation','counterexample_repair','error_propagation','localization','cross_participant_payoff','transfer_redistribution','interaction_probe_selection','cost_budget','economic_game_benchmark']
# E=explicit evidence, P=partial, U=unverified, C=proposed in this project.
ROWS={
 'Logic-LM': {'E':[1,4,6], 'P':[0,5,11]},
 'Logic-LM++': {'E':[1,6,7], 'P':[11,13]},
 'CLOVER': {'E':[1,2,5,6,7,8], 'P':[0,17]},
 'VERGE': {'E':[0,1,6,7,13], 'P':[11,17]},
 'Hedge': {'E':[2,11,12,17], 'P':[8,13]},
 'PrefRAG': {'E':[1,7], 'P':[10,11,13]},
 'RuleArena': {'E':[4,5], 'P':[1,6]},
 'Metamorphic testing survey': {'E':[9], 'P':[7,10]},
 'Mutation testing survey': {'E':[10], 'P':[17]},
 'DMN decision tables': {'E':[1,4], 'P':[3,7]},
 'GameRule-NS proposed': {'C':[0,1,2,4,5,6,7,11,13]},
 'CGPR proposed': {'C':list(range(19))},
}
if __name__=='__main__':
    items=[]
    for p in sorted((ROOT/'references').glob('*')):
        if p.suffix not in ['.pdf','.zip']: continue
        entry={'file':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'access_date':'2026-12-12'}
        if p.suffix=='.zip':
            with ZipFile(p) as z:
                entry['files']=z.namelist()
                entry['version_note']='HEAD archive; upstream commit unverified; local hash fixes evidence'
        items.append(entry)
    (ROOT/'references/manifest.json').write_text(json.dumps(items,ensure_ascii=False,indent=2),encoding='utf-8')
    with (ROOT/'docs/related_work_matrix.csv').open('w',newline='',encoding='utf-8-sig') as f:
        w=csv.writer(f);w.writerow(['method',*DIMENSIONS,'evidence_index'])
        for name, groups in ROWS.items():
            cells=['U']*len(DIMENSIONS)
            for label,indices in groups.items():
                for i in indices: cells[i]=label
            w.writerow([name,*cells,'docs/literature_review.md; docs/reproducibility_review.md'])
    print(json.dumps({'evidence_files':len(items),'matrix_rows':len(ROWS),'dimensions':len(DIMENSIONS)}))
