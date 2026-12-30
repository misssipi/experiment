"""Offline comparison only. Does not change either provider's dispatch settings."""
from decimal import Decimal as D
import json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
    path=ROOT/'configs/formal_v1_provider_v2/requests.jsonl'
    rr=[json.loads(x)for x in path.read_text(encoding='utf-8').splitlines()]
    counts={p:sum(r['provider']==p for r in rr)for p in ('deepseek_official','qianwen')}
    floors={p:D(n)/360 for p,n in counts.items()}
    serial=sum(floors.values(),D(0));parallel=max(floors.values())
    result=dict(offline_scenario_only=True,formal_schedule_changed=False,formal_authorized=False,
        requests_by_provider=counts,normal_calls=6156,proposed_attempt_caps=dict(deepseek_official=2308,qianwen=4464,total=6772),
        current_authorized_formal_attempts=0,old_qianwen_formal_attempts_spent=209,
        old_authorization_unused_attempts=6715,old_unused_attempts_transferable=False,
        serial_global6rpm_dispatch_floor_hours=str(serial),
        hypothetical_each_provider6rpm_parallel_floor_hours=str(parallel),
        dispatch_floor_speedup=str(serial/parallel),
        serial_with10percent_retry_dispatch_hours=str(serial*D('1.1')),
        parallel_with10percent_retry_dispatch_hours=str(parallel*D('1.1')),
        official_latency_measured=False,
        requirements=['Separate provider quotas do not guarantee shared network/CPU capacity',
            'Per-provider locks and durable global total budgets needed; current global lock intentionally prevents this',
            'Fixed requests/prompts and first-batch gate retained; no accuracy-dependent schedule',
            'Provider-specific retries and unknown reservations must not be reset',
            'Parallel execution requires new reviewed configuration and explicit user approval'],
        limits='Floors omit long responses, network stalls, validation pauses and account contention. No promised completion clock.')
    target=ROOT/'results/provider_runtime_planning_20261214.json'
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
