"""Run local tests and retain a machine-readable exit status without PS stderr issues."""
import json
from pathlib import Path
import subprocess
import sys
ROOT=Path(__file__).resolve().parents[1]
if __name__=='__main__':
    r=subprocess.run([sys.executable,'-m','unittest','discover','-s','tests','-v'],cwd=ROOT,capture_output=True,text=True)
    (ROOT/'results/local_tests.txt').write_text(r.stdout+r.stderr,encoding='utf-8')
    report={'command':'python -m unittest discover -s tests -v','exit_code':r.returncode,'python':sys.version,'log':'results/local_tests.txt'}
    (ROOT/'results/local_tests.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(r.stdout+r.stderr);print(json.dumps(report));sys.exit(r.returncode)
