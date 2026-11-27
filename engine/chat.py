"""Trusted host adapter; no natural language mechanical inference."""
from engine.runtime import execute, load, verify_journal, Rejected

from engine.character import own_view

def dispatch(db, turn, campaign, actor):
    if type(turn) is not dict: raise Rejected('invalid turn')
    kind=turn.get('kind')
    if kind=='narrative' and set(turn)=={'kind'}:
        return {'kind':kind,'mechanical':False}
    if kind in ('known_information','checkpoint') and set(turn)=={'kind'}:
        db.execute('BEGIN')
        try:
            s=load(db,campaign)
            verify_journal(db,campaign,s)
        finally:
            db.rollback()
        if actor not in s['actors']: raise Rejected('unknown actor')
        return dict(kind=kind,revision=s['revision'],clock=s['clock'],actor=own_view(s['actors'][actor],actor))
    if kind=='mechanical' and set(turn)=={'kind','id','revision','action'}:
        return execute(db,dict(campaign=campaign,actor=actor,id=turn['id'],revision=turn['revision'],action=turn['action']))
    raise Rejected('invalid turn contract')
