"""Download public primary sources only. No API credentials, model calls or code execution."""
import concurrent.futures
import hashlib
import json
from pathlib import Path
import subprocess
import urllib.request
ROOT=Path(__file__).resolve().parents[1]
SOURCES={
 'logicgame':'https://aclanthology.org/2025.findings-acl.77.pdf',
 'glee':'https://arxiv.org/pdf/2410.05254v2',
 'ruletrek':'https://arxiv.org/pdf/2610.19698v1',
 'ruleweaver':'https://arxiv.org/pdf/2608.26832v1',
 'gtbench':'https://papers.neurips.cc/paper_files/paper/2024/file/3191170938b6102e5c203b036b7c16dd-Paper-Conference.pdf',
 'gamebot':'https://aclanthology.org/2025.acl-long.378.pdf',
 'govsim':'https://proceedings.neurips.cc/paper_files/paper/2024/file/ca9567d8ef6b2ea2da0d7eed57b933ee-Paper-Conference.pdf',
 'finqa':'https://aclanthology.org/2021.emnlp-main.300.pdf',
 'tatqa':'https://aclanthology.org/2021.acl-long.254.pdf',
 'game_rule_ood':'https://ojs.aaai.org/index.php/AIIDE/article/download/36804/38942/40881',
}
def fetch(item):
    name,url=item; path=ROOT/'references'/f'{name}.pdf'
    try:
        if not path.exists():
            with urllib.request.urlopen(url,timeout=25) as response: data=response.read(25000000)
            if not data.startswith(b'%PDF'): raise ValueError('Not a PDF')
            path.write_bytes(data)
        subprocess.run(['pdftotext','-layout',str(path),str(path.with_suffix('.txt'))],check=True,capture_output=True,timeout=25)
        return {'id':name,'url':url,'status':'downloaded_and_text_extracted','sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'bytes':path.stat().st_size,
                'retrieval_date':'2026-12-13','read_depth':'download is not evidence of reading; see benchmark_related_work.md'}
    except Exception as exc:
        return {'id':name,'url':url,'status':'failed','error_type':type(exc).__name__,'retrieval_date':'2026-12-13'}
if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool: rows=list(pool.map(fetch,SOURCES.items()))
    (ROOT/'references/phase1_manifest.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(rows,ensure_ascii=False,indent=2))
