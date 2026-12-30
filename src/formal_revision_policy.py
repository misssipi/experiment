"""Pure offline policy functions for the proposed operation amendment.
These functions do not enable or dispatch API calls.
"""
from decimal import Decimal as D

def engineering_stop(row, history):
    if row.get('unexpected_thinking'):return 'unexpected_thinking'
    if row.get('response_model')!=row['model']:return 'model_identity_change'
    u=row.get('usage') or {}
    if any(type(u.get(k)) is not int or u[k]<0 for k in ('prompt_tokens','completion_tokens')):return 'missing_usage'
    if row.get('finish_reason')!='stop':return 'truncation_or_unexpected_finish'
    recent=[r for r in history if (r['model'],r['method'])==(row['model'],row['method'])][-20:]
    # This triggers diagnosis, never parser repair or error-sample deletion.
    if len(recent)==20 and sum(not r['monitor']['interpretable'] for r in recent)>=10:return 'large_protocol_anomaly_review'
    return None

def financial_floor(token_total, failed_reserves, pending_reserves, risk_holds, balance_debit):
    """Alternative ledgers, never token+debit double counting; no history release."""
    return max(D(token_total)+D(failed_reserves),D(balance_debit))+D(pending_reserves)+D(risk_holds)

def checkpoint_decision(*,token_total,debit,unreconciled_reserves,calls_since_checkpoint,cap,used,forecast):
    if D(used)>D(cap):return 'provider_cap_stop'
    if D(forecast)>D(cap)-1:return 'forecast_review_stop'
    if D(debit)-D(token_total)>1:return 'unattributed_drift_review_stop'
    if calls_since_checkpoint>=5 or D(unreconciled_reserves)>=3:return 'balance_checkpoint_required'
    return None
