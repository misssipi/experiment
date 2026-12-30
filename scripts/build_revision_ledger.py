"""Version the existing operation ledger with configurable ceilings, offline."""
from pathlib import Path
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=ROOT/'src/parallel_formal_ledger.py';s=p.read_text(encoding='utf-8')
    old=json.loads((ROOT/'configs/formal_v1_provider_v2/parallel_overlay_r2.json').read_text(encoding='utf-8'))
    assert hashlib.sha256(p.read_bytes()).hexdigest()==old['source_hashes']['src/parallel_formal_ledger.py']
    replacements={'D(145)':"D(self.p.get('formal_cumulative_cap_cny',145))",'D(150)':"D(self.p.get('stage_cumulative_cap_cny',150))",'total_attempts>=6772':"total_attempts>=self.p.get('attempt_cap',6772)",">=132:":">=self.p.get('first_batch',{}).get('attempt_cap',132):", "D(5),'first_batch5_money'":"D(self.p.get('first_batch',{}).get('cost_cap_cny',5)),'first_batch5_money'"}
    for a,b in replacements.items():
        assert a in s,a;s=s.replace(a,b)
    s=s.replace("class Stop(RuntimeError):pass\nclass Pressure(RuntimeError):pass\nclass AlreadyDone(RuntimeError):pass", "from src.parallel_formal_ledger import Stop,Pressure,AlreadyDone")
    needle="            limits=[(pc['used']+reserve"
    extra="""            if kind=='model' and provider in self.p.get('model_attempt_caps',{}):
                count=db.execute("select count(*) from attempts where provider=? and kind='model'",(provider,)).fetchone()[0]
                if count>=self.p['model_attempt_caps'][provider]:raise Stop('model_attempt_cap')
            if kind!='model' and 'metadata_attempt_cap' in self.p:
                count=db.execute("select count(*) from attempts where kind!='model'").fetchone()[0]
                if count>=self.p['metadata_attempt_cap']:raise Stop('metadata_attempt_cap')
"""
    assert needle in s;s=s.replace(needle,extra+needle)
    (ROOT/'src/formal_revision_ledger.py').write_text('# Independent operation revision; original source retained.\n'+s,encoding='utf-8')
if __name__=='__main__':main()
