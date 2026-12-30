"""Create a distinct operation ledger; preserve every historical ledger file."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    s=(ROOT/'src/formal_revision_ledger.py').read_text(encoding='utf-8')
    s=s.replace('class Ledger:','class CoreLedger:')
    s=s.replace('first_batch132_attempt_limit','first_batch_attempt_limit').replace('first_batch5_money','first_batch_money_limit')
    needle="            if pc['attempts']>=pl['attempt_cap']"
    assert needle in s
    s=s.replace(needle,"            if kind=='model' and self.p.get('rolling_funding'):\n                self._funding_check(db,provider,pc,reserve)\n"+needle)
    extra=(ROOT/'src/formal_a_funding.py').read_text(encoding='utf-8')
    s+='\n\n'+extra.split('# APPEND_TO_LEDGER\n',1)[1]
    (ROOT/'src/formal_a_ledger.py').write_text(s,encoding='utf-8')
if __name__=='__main__':main()
