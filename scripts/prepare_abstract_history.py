"""Hash previous evidence as bytes, separately from source-example construction."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.abstract_fewshot_common import OUT,read,sha,save
def main():
    OUT.mkdir(exist_ok=True)
    paths=[p for p in (ROOT/'results').rglob('*') if p.is_file() and OUT not in p.parents and p.suffix not in ('.tmp','.lock')]
    paths += [p for folder in ('src','scripts','tests') for p in (ROOT/folder).glob('*.py') if 'abstract' not in p.name]
    hashes={p.relative_to(ROOT).as_posix():sha(p) for p in paths}
    if (OUT/'preservation_before.json').exists():assert read(OUT/'preservation_before.json')==hashes
    else:save('preservation_before.json',hashes)
    print('Historical byte hashes recorded:',len(hashes))
if __name__=='__main__':main()
