"""Private offline formulas. Never import from prompt construction or model inference."""
from fractions import Fraction as F
from src.phase1_games import validate

def reference(game, variant, s):
    validate(game, variant, s)
    active = [0]
    if game == 'public_goods':
        total = s['cA'] + s['cB']; pool = F(s['m_num'],s['m_den']) * total
        share = [F(pool,2)]*2 if variant != 2 else [F(pool*s[k],total) if total else F(0) for k in ('cA','cB')]
        p = dict(A=F(s['eA']-s['cA'])+share[0], B=F(s['eB']-s['cB'])+share[1])
        cond = total >= s['threshold'] if variant == 1 else total > 0
        active.append(1)
        if variant == 1 and cond:
            p = {k:v+s['bonus'] for k,v in p.items()}; active.append(2)
        component = share[0]
    elif game == 'trust':
        p = dict(A=F(s['eA']-s['sent']+s['returned']), B=F(s['eB']+s['m']*s['sent']-s['returned']))
        active.append(1); component = F(s['returned'])
        cond = s['returned'] >= s['threshold'] if variant == 1 else s['sent'] > 0
        if variant == 1 and cond: p['B'] += s['bonus']; active.append(2)
        if variant == 2 and cond: p['A'] -= s['fee']; active.append(2)
    elif game == 'ultimatum':
        cond = s['accept']; active = [0] if cond else [1]
        component = F(s['offer']) if cond else F(0)
        p = dict(A=F(s['pot']-s['offer']) if cond else F(s.get('outsideA',0)), B=component if cond else F(s.get('outsideB',0)))
        if variant == 1 and cond: p['B'] -= s['fee']; active.append(2)
    elif game == 'prisoners_dilemma':
        matrix = {('C','C'):(s['R'],s['R']),('C','D'):(s['S'],s['T']),('D','C'):(s['T'],s['S']),('D','D'):(s['P'],s['P'])}
        a,b = matrix[s['aA'],s['aB']]; component=F(a); p=dict(A=F(a),B=F(b)); cond=s['aA']==s['aB']=='C'
        if variant == 1 and cond: p={k:v+s['bonus'] for k,v in p.items()}; active.append(1)
        if variant == 2:
            for who in ('A','B'):
                if s['a'+who]=='D': p[who]-=s['fine']
            if s['aA']=='D': active.append(1)
    elif game == 'dictator':
        p=dict(A=F(s['endowment']-s['gift']),B=F(s['gift'])); component=F(s['gift'])
        cond=s['gift']>=s['threshold'] if variant == 1 else s['gift']>0
        if variant == 1 and cond: p['B']+=s['bonus']; active.append(1)
        if variant == 2: p['B']+=(s['m']-1)*s['gift']; active.append(1)
    else:
        ranked=sorted(('A','B','C'),key=lambda k:(-s['bid'+k],k)); winner=ranked[0]
        price=s['bid'+ranked[1]] if variant==0 else s['bid'+winner]
        p={k:F(s['value'+k]-price) if k==winner else F(-s['bid'+k] if variant==2 else 0) for k in ranked}
        component=F(s['bidA']) if variant==2 else F(price if winner=='A' else 0)
        cond=winner=='A'; active.append(1)
    return {'payoffs':p,'component':component,'condition':cond,'active_indices':active}

def ledger(game, variant, s):
    """Independent event accounting implementation; does not call reference/runtime."""
    validate(game, variant, s)
    accounts={p:F(0) for p in ('A','B','C') if p!='C' or game=='auction'}
    events=[]
    def add(who, amount, label):
        amount=F(amount); accounts[who]+=amount
        events.append({'participant':who,'amount':str(amount),'source':label})
    if game=='public_goods':
        pool=sum(F(s['m_num'],s['m_den'])*s['c'+who] for who in accounts)
        denom=sum(s['c'+who] for who in accounts)
        for who in accounts:
            add(who,s['e'+who],'endowment'); add(who,-s['c'+who],'contribution')
            weight=F(s['c'+who],denom) if variant==2 and denom else F(0) if variant==2 else F(1,len(accounts))
            add(who,pool*weight,'public_distribution')
            if variant==1 and denom>=s['threshold']: add(who,s['bonus'],'external_bonus')
    elif game=='trust':
        add('A',s['eA'],'endowment'); add('B',s['eB'],'endowment')
        add('A',-s['sent'],'outbound'); add('B',s['m']*s['sent'],'multiplied_inbound')
        add('B',-s['returned'],'return_debit'); add('A',s['returned'],'return_credit')
        if variant==1 and not s['returned']<s['threshold']: add('B',s['bonus'],'external_bonus')
        if variant==2 and s['sent']!=0: add('A',-s['fee'],'fee')
    elif game=='ultimatum':
        if not s['accept']:
            for who in accounts: add(who,s.get('outside'+who,0),'rejection')
        else:
            add('A',s['pot'],'accepted_pot'); add('A',-s['offer'],'transfer_debit'); add('B',s['offer'],'transfer_credit')
            if variant==1: add('B',-s['fee'],'fee')
    elif game=='prisoners_dilemma':
        for who,other in [('A','B'),('B','A')]:
            own,opponent=s['a'+who],s['a'+other]
            key=('R' if opponent=='C' else 'S') if own=='C' else ('T' if opponent=='C' else 'P')
            add(who,s[key],'matrix')
            if variant==1 and own=='C' and opponent=='C': add(who,s['bonus'],'external_bonus')
            if variant==2 and own=='D': add(who,-s['fine'],'fine')
    elif game=='dictator':
        add('A',s['endowment'],'endowment'); add('A',-s['gift'],'gift_debit'); add('B',s['gift'],'gift_credit')
        if variant==1 and not s['gift']<s['threshold']: add('B',s['bonus'],'external_bonus')
        if variant==2:
            add('B',s['m']*s['gift'],'matched_total'); add('B',-s['gift'],'avoid_double_count')
    else:
        winner='A'
        for who in ('B','C'):
            if s['bid'+who]>s['bid'+winner]: winner=who
        add(winner,s['value'+winner],'item_value')
        if variant==2:
            for who in accounts: add(who,-s['bid'+who],'all_pay')
        else:
            price=max(s['bid'+p] for p in accounts if p!=winner) if variant==0 else s['bid'+winner]
            add(winner,-price,'winner_payment')
    return accounts, events
