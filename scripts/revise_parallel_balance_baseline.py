"""Offline, audited correction of pre-formal balance occupancy. No API calls.

Preserves all prior responses/attempts. Moves a pre-model balance decrease into
historical occupancy, keeping or increasing cumulative budget consumption.
"""
from contextlib import closing
from decimal import Decimal as D
import hashlib
import json
from pathlib import Path
import sqlite3
import sys
import time
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from scripts.run_provider_migration import execution_lock
OUT=ROOT/'results/formal_provider_v2_parallel'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
    archive=OUT/'baseline_revision_r1';archive.mkdir(exist_ok=True)
    if (archive/'revision_audit.json').exists():raise ValueError('Revision already applied; no repeat budget movement')
    with execution_lock():
        with closing(sqlite3.connect(OUT/'calls.sqlite3'))as db:
            db.row_factory=sqlite3.Row
            if db.execute("select count(*)from attempts where status='pending'").fetchone()[0]:raise ValueError('Pending requests; cannot revise')
            old=json.loads(db.execute("select v from settings where k='policy'").fetchone()[0])
            balance=db.execute("select *from balances where provider='deepseek_official'").fetchone()
            raw=json.loads((OUT/'raw/deepseek_official/account-1.json').read_text(encoding='utf-8'))
            value=D(next(r['total_balance']for r in raw['response']['balance_infos']if r['currency']=='CNY'))
            first_model=db.execute("select min(stamp)from attempts where kind='model'").fetchone()[0]
            if raw['timestamp']>=first_model:raise ValueError('Balance reading is not strictly before formal calls')
            prewindow=D(balance['initial'])-value
            if prewindow<=0 or D(balance['last'])!=value:raise ValueError('Additional within-window balance loss: no baseline-only correction')
            stops=[dict(r)for r in db.execute('select *from stops')]
            if any(r['reason']not in ('persistent_balance_bias_forecast_exceeds_DS40_with_margin','user_requested_pause')for r in stops):raise ValueError('Other frozen engineering stop cannot be cleared')
            backup=sqlite3.connect(archive/'calls_before_revision.sqlite3')
            try:db.backup(backup)
            finally:backup.close()
            new={**old,'version':'formal-provider-v2-parallel-20261214-r2',
                'history_formal_cny':str(D(old['history_formal_cny'])+prewindow),
                'history_stage_cny':str(D(old['history_stage_cny'])+prewindow),
                'previous_overlay_sha256':sha(ROOT/'configs/formal_v1_provider_v2/parallel_overlay.json'),
                'baseline_correction':dict(pre_formal_balance=str(value),prewindow_occupancy_cny=str(prewindow),
                    cause_unverified=True,amount_not_released=True,prior_responses_reused=True),
                'source_hashes':{p:sha(ROOT/p)for p in old['source_hashes']}}
            cfg=ROOT/'configs/formal_v1_provider_v2/parallel_overlay_r2.json'
            cfg.write_text(json.dumps(new,ensure_ascii=False,indent=2),encoding='utf-8')
            with db:
                db.execute('create table if not exists policy_history(epoch real,old_policy text,stops text,reason text)')
                db.execute('insert into policy_history values(?,?,?,?)',(time.time(),json.dumps(old,ensure_ascii=False),json.dumps(stops),
                    'Verified pre-model balance lower than prior compatibility baseline; retain delta in history instead of new-price ratio'))
                db.execute("update settings set v=?where k='policy'",(json.dumps(new,sort_keys=True),))
                db.execute("update balances set initial=?,debit='0'where provider='deepseek_official'",(str(value),))
                db.execute('delete from stops') # Control flags archived above and in consistent backup.
            actual=db.execute("select count(*)from requests where state='success'").fetchone()[0]
        for name in ('closed.json','pause.requested','batch-1-receipt.json','completion_audit.json','primary_predictions.jsonl','supervisor.json','status.json','checkpoint.json'):
            path=OUT/name
            if path.exists():
                dest=archive/name
                if dest.exists():raise ValueError('Archive would overwrite evidence')
                path.rename(dest)
        audit=dict(reason='Correct pre-model baseline, preserve total occupancy',old_initial=str(balance['initial']),
            verified_initial=str(value),prewindow_occupancy=str(prewindow),strictly_before_first_model=True,
            source_balance_raw_sha256=sha(OUT/'raw/deepseek_official/account-1.json'),
            success_responses_preserved=actual,pending=0,old_stops_archived=stops,
            formal_history_before=old['history_formal_cny'],formal_history_after=new['history_formal_cny'],
            stage_history_before=old['history_stage_cny'],stage_history_after=new['history_stage_cny'],
            any_historical_occupancy_released=False,raw_attempts_deleted_or_overwritten=False,
            new_overlay_sha256=sha(cfg),extra_model_calls=0)
        (archive/'revision_audit.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding='utf-8')
        print(json.dumps(audit,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
