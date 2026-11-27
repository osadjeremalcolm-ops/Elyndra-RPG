"""Disposable runtime vertical slice; not calibrated gameplay."""
import json, sqlite3, hashlib, random

from engine.canon import CANON_VERSION, rank_name, SchemaError

class Rejected(ValueError): pass

def validate_state(s):
    if type(s) is not dict or s.get('schema') != 2 or type(s.get('schema')) is not int or s.get('canon') != CANON_VERSION or type(s.get('canon')) is not int:
        raise Rejected('incompatible state version')
    for k in ('revision','clock','draws','seed'):
        if type(s.get(k)) is not int or (k != 'seed' and s[k] < 0):
            raise Rejected('invalid state counter')
    if type(s.get('actors')) is not dict:
        raise Rejected('invalid actors')
    for aid,a in s['actors'].items():
        if not aid or type(a) is not dict or type(a.get('energy')) is not int or a['energy'] < 0 or type(a.get('ranks')) is not dict:
            raise Rejected('invalid actor')
        for discipline,rank in a['ranks'].items():
            try: rank_name(discipline,rank)
            except SchemaError as exc: raise Rejected('invalid actor rank') from exc
    return s


def connect(path):
    db=sqlite3.connect(path, isolation_level=None)
    db.execute('CREATE TABLE IF NOT EXISTS campaigns (id TEXT PRIMARY KEY, state TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS journal (campaign TEXT, request TEXT, payload TEXT, result TEXT, PRIMARY KEY(campaign,request))')
    return db

def create(db, campaign, seed=1):
    state=validate_state(dict(schema=2,canon=CANON_VERSION,revision=0,clock=0,seed=seed,draws=0,actors={'fixture':{'energy':10,'ranks':{}}}))
    db.execute('INSERT INTO campaigns VALUES (?,?)',(campaign,json.dumps(state)))

def load(db,campaign):
    row=db.execute('SELECT state FROM campaigns WHERE id=?',(campaign,)).fetchone()
    if not row: raise Rejected('unknown campaign')
    try: return validate_state(json.loads(row[0]))
    except json.JSONDecodeError as exc: raise Rejected('invalid state encoding') from exc

def execute(db, request):
    keys={'campaign','id','revision','actor','action'}
    if set(request)!=keys or any(type(request[k]) is not str or not request[k] for k in keys-{'revision'}) or type(request['revision']) is not int: raise Rejected('invalid request')
    payload=json.dumps(request,sort_keys=True,separators=(',',':'))
    c,r=request['campaign'],request['id']
    db.execute('BEGIN IMMEDIATE')
    try:
        s=load(db,c)
        old=db.execute('SELECT payload,result FROM journal WHERE campaign=? AND request=?',(c,r)).fetchone()
        if old:
            if old[0]!=payload: raise Rejected('request ID conflict')
            db.commit(); return json.loads(old[1])
        if s['revision']!=request['revision']: raise Rejected('revision conflict')
        a=s['actors'].get(request['actor'])
        if request['action']!='fixture_effort' or a is None or a['energy']<3: raise Rejected('infeasible')
        # Counter-based deterministic fixture RNG, versioned by schema.
        seed=int.from_bytes(hashlib.sha256(f"{s['seed']}:{s['draws']}".encode()).digest(),'big')
        roll=random.Random(seed).randint(1,20)
        s['draws']+=1; a['energy']-=3; s['clock']+=5; s['revision']+=1
        result=dict(campaign=c,id=r,revision=s['revision'],roll=roll,success=roll>=10,energy_delta=-3,elapsed=5)
        validate_state(s)
        db.execute('UPDATE campaigns SET state=? WHERE id=?',(json.dumps(s),c))
        db.execute('INSERT INTO journal VALUES (?,?,?,?)',(c,r,payload,json.dumps(result)))
        db.commit(); return result
    except BaseException:
        db.rollback(); raise
