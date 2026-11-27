"""Trusted host adapter; no natural language mechanical inference."""
from engine.runtime import execute, load, Rejected

def dispatch(db, turn, campaign, actor):
    if type(turn) is not dict: raise Rejected('invalid turn')
    kind=turn.get('kind')
    if kind=='narrative' and set(turn)=={'kind'}:
        return {'kind':kind,'mechanical':False}
    if kind in ('known_information','checkpoint') and set(turn)=={'kind'}:
        s=load(db,campaign)
        if actor not in s['actors']: raise Rejected('unknown actor')
        return dict(kind=kind,revision=s['revision'],clock=s['clock'],actor=s['actors'][actor])
    if kind=='mechanical' and set(turn)=={'kind','id','revision','action'}:
        return execute(db,dict(campaign=campaign,actor=actor,id=turn['id'],revision=turn['revision'],action=turn['action']))
    raise Rejected('invalid turn contract')
