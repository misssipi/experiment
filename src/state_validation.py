"""Public, deterministic legal-state contract; no payoff oracle."""
FIELDS={
 'public_goods':{'endowment','cA','cB','multiplier','threshold','bonus'},
 'trust':{'endowment','sent','multiplier','returned','threshold','bonus'},
 'ultimatum':{'pot','offer','minimum','threshold','bonus'}}

def validate_state(game: str, state: dict) -> None:
    if game not in FIELDS or not isinstance(state,dict) or set(state)!=FIELDS[game]: raise ValueError('State fields')
    if any(type(v) is not int or not 0<=v<=10**6 for v in state.values()): raise ValueError('Bounded nonnegative integers required')
    if game=='public_goods' and (state['multiplier']<1 or max(state['cA'],state['cB'])>state['endowment']): raise ValueError('Contribution range')
    if game=='trust' and (state['multiplier']<1 or state['sent']>state['endowment'] or state['returned']>state['multiplier']*state['sent']): raise ValueError('Transfer range')
    if game=='ultimatum' and (state['offer']>state['pot'] or state['minimum']>state['pot']): raise ValueError('Offer range')
