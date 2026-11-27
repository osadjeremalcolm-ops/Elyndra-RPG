"""Trusted host adapter; no natural language mechanical inference."""
from engine.runtime import execute, load, verify_journal, Rejected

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
        return dict(kind=kind,revision=s['revision'],clock=s['clock'],actor={'id':actor,'resources':dict(s['actors'][actor]['resources']),'ranks':dict(s['actors'][actor]['ranks'])})
    if kind=='mechanical' and set(turn)=={'kind','id','revision','action'}:
        return execute(db,dict(campaign=campaign,actor=actor,id=turn['id'],revision=turn['revision'],action=turn['action']))
    raise Rejected('invalid turn contract')
