"""OFFLINE source-fixture checks only; never imported by public retrieval.
Independent local calculations corresponding to the seven settlement units.
Returns local adjustments, except replacement returns a replacement subtotal.
"""
from fractions import Fraction as F

def operation(variant,base,s):
    delta={p:F(0) for p in base}
    if variant==3:
        a=min(F(s['transfer_cap']),max(base['A'],0)) if base['A']>=s['settle_threshold'] else F(0)
        delta['A']=-a;delta['B']=a
    elif variant==4:
        receivers=[p for p in base if base[p]<s['settle_threshold']]
        if receivers:
            pool=F(0)
            for p in base:
                tax=max(base[p],0)*F(s['tax_num'],s['tax_den']);delta[p]-=tax;pool+=tax
            for p in receivers:delta[p]+=pool/len(receivers)
    elif variant==5:
        return {p:F(s['settle_minimum']) if x<s['settle_minimum'] else x for p,x in base.items()}
    elif variant in (6,7):
        for p,x in base.items():
            taxbase=x if variant==6 else x+s['settle_grant']
            delta[p]=s['settle_grant']-max(taxbase,0)*F(s['tax_num'],s['tax_den'])
    elif variant==8:
        for p in base:
            assert len(base)>1
            positive=sum((x for q,x in base.items() if q!=p and x>0),F(0))
            delta[p]=positive*F(s['match_num'],s['match_den'])/(len(base)-1)
    elif variant==9:
        a=F(s['settle_fee']) if base['A']<s['settle_threshold'] else F(0)
        delta['A']=-a
        if a>0:delta['B']=min(a,F(s['transfer_cap']))
    else:raise ValueError('No local settlement operation')
    return delta
