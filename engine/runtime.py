"""Candidate runtime; fixture actions are not calibrated gameplay."""
import json, sqlite3, hashlib
from engine.canon import CANON_VERSION, rank_name, SchemaError

class Rejected(ValueError): pass
SCHEMA=6
RNG='sha256-counter-v1'
RESOURCES={'resource.fixture_energy','resource.dp'}

from engine.scheduler import validate_schedule, advance
from engine.character import character, validate_character, autonomous_step

def validate_state(s):
    if type(s) is not dict or type(s.get('schema')) is not int or s['schema']!=SCHEMA or type(s.get('canon')) is not int or s['canon']!=CANON_VERSION or s.get('rng')!=RNG:
        raise Rejected('incompatible state version')
    for k in ('revision','clock','draws','seed'):
        if type(s.get(k)) is not int or (k!='seed' and s[k]<0): raise Rejected('invalid counter')
    if type(s.get('actors')) is not dict: raise Rejected('invalid actors')
    for aid,a in s['actors'].items():
        if type(aid) is not str or not aid or type(a) is not dict or set(a)!={'kind','resources','ranks','identity','health','knowledge','relationships','intent'} or a['kind'] not in ('fixture','actor.divine') or type(a['resources']) is not dict or type(a['ranks']) is not dict: raise Rejected('invalid actor')
        validate_character(a,aid,s['actors'],Rejected)
        for resource,balance in a['resources'].items():
            if resource not in RESOURCES or type(balance) is not int or balance<0 or (resource=='resource.dp' and a['kind']!='actor.divine'): raise Rejected('invalid resource')
        for discipline,rank in a['ranks'].items():
            try: rank_name(discipline,rank)
            except SchemaError as exc: raise Rejected('invalid rank') from exc
    if type(s.get('journal_head')) is not str: raise Rejected('invalid journal head')
    validate_schedule(s, Rejected)
    return s

def balance(s,actor,resource):
    try: return s['actors'][actor]['resources'][resource]
    except KeyError as exc: raise Rejected('unknown resource owner') from exc

def transfer(s,source,target,resource,amount):
    if source==target or type(amount) is not int or amount<=0: raise Rejected('invalid transfer')
    x,y=balance(s,source,resource),balance(s,target,resource)
    if x<amount: raise Rejected('insufficient resource')
    s['actors'][source]['resources'][resource]=x-amount
    s['actors'][target]['resources'][resource]=y+amount

def draw(s,sides):
    if type(sides) is not int or not 1<=sides<=2**256: raise Rejected('invalid die')
    limit=2**256-(2**256%sides)
    while True:
        n=int.from_bytes(hashlib.sha256(f"{RNG}:{s['seed']}:{s['draws']}".encode()).digest(),'big')
        s['draws']+=1
        if n<limit: return n%sides+1

def canonical(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'))

def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def verify_journal(db,campaign,s):
    rows=db.execute('SELECT request,payload,result FROM journal WHERE campaign=?',(campaign,)).fetchall()
    if len(rows)!=s['revision']: raise Rejected('journal length mismatch')
    entries=[]
    try:
        for rid,payload,raw in rows:
            req=json.loads(payload); envelope=json.loads(raw)
            result=envelope['result']
            if req['id']!=rid or req['campaign']!=campaign or result['id']!=rid or result['campaign']!=campaign or result['revision']!=req['revision']+1: raise Rejected('journal identity mismatch')
            entries.append((result['revision'],req,envelope))
        previous='genesis'
        for i,(rev,req,e) in enumerate(sorted(entries,key=lambda x:x[0]),1):
            if rev!=i or e['previous']!=previous or e['hash']!=digest([previous,req,e['result'],e['state_hash']]): raise Rejected('journal chain mismatch')
            previous=e['hash']
        if previous!=s['journal_head']: raise Rejected('journal head mismatch')
        if entries and max(entries,key=lambda x:x[0])[2]['state_hash']!=digest({k:v for k,v in s.items() if k!='journal_head'}): raise Rejected('state digest mismatch')
    except (KeyError,TypeError,ValueError) as exc:
        raise Rejected('invalid journal') from exc

def connect(path):
    db=sqlite3.connect(path,isolation_level=None)
    db.execute('CREATE TABLE IF NOT EXISTS campaigns (id TEXT PRIMARY KEY, state TEXT NOT NULL)')
    db.execute('CREATE TABLE IF NOT EXISTS journal (campaign TEXT, request TEXT, payload TEXT, result TEXT, PRIMARY KEY(campaign,request))')
    return db

def create(db,campaign,seed=1):
    if type(campaign) is not str or not campaign: raise Rejected('invalid campaign')
    s=validate_state(dict(schema=SCHEMA,canon=CANON_VERSION,rng=RNG,revision=0,journal_head='genesis',clock=0,events=[],seed=seed,draws=0,actors={'fixture':character('fixture',{'resource.fixture_energy':10},'player','Fixture'),'divine_a':character('actor.divine',{'resource.dp':10},'npc','Divine A'),'divine_b':character('actor.divine',{'resource.dp':0},'npc','Divine B')}))
    db.execute('INSERT INTO campaigns VALUES (?,?)',(campaign,json.dumps(s)))

def load(db,campaign):
    row=db.execute('SELECT state FROM campaigns WHERE id=?',(campaign,)).fetchone()
    if not row: raise Rejected('unknown campaign')
    try: return validate_state(json.loads(row[0]))
    except json.JSONDecodeError as exc: raise Rejected('invalid state encoding') from exc

def resolve_action(s, request):
    actor=request['actor']; action=request['action']
    if actor not in s['actors'] or s['actors'][actor]['health']['current']==0: raise Rejected('incapacitated or unknown actor')
    if action=='fixture_observe' and actor=='fixture':
        a=s['actors'][actor]
        if 'fixture.observation' not in a['knowledge']: a['knowledge'].append('fixture.observation')
        return dict(observation='fixture.observation')
    if action=='fixture_effort':
        resource='resource.fixture_energy'; b=balance(s,actor,resource)
        if b<3: raise Rejected('insufficient resource')
        roll=draw(s,20); s['actors'][actor]['resources'][resource]=b-3
        return dict(roll=roll,success=roll>=10,energy_delta=-3)
    if action=='fixture_dp_transfer' and actor=='divine_a':
        transfer(s,actor,'divine_b','resource.dp',3)
        return dict(dp_delta={actor:-3,'divine_b':3})
    if action=='fixture_schedule' and actor=='fixture':
        s['events'].append(dict(id=request['id'],due=s['clock']+10,actor=actor,kind='fixture_recovery'))
        return dict(scheduled=request['id'])
    raise Rejected('infeasible')

def replay_result(raw, request, state):
    try: result=json.loads(raw)
    except (ValueError,TypeError) as exc: raise Rejected('invalid journal result') from exc
    if type(result) is not dict or result.get('campaign')!=request['campaign'] or result.get('id')!=request['id'] or type(result.get('revision')) is not int or result['revision']!=request['revision']+1 or result['revision']>state['revision']:
        raise Rejected('invalid journal result')
    return result

def execute(db,request):
    keys={'campaign','id','revision','actor','action'}
    if type(request) is not dict or set(request)!=keys or any(type(request[k]) is not str or not request[k] for k in keys-{'revision'}) or type(request['revision']) is not int or request['revision']<0: raise Rejected('invalid request')
    payload=json.dumps(request,sort_keys=True,separators=(',',':'))
    c,r=request['campaign'],request['id']
    db.execute('BEGIN IMMEDIATE')
    try:
        s=load(db,c)
        verify_journal(db,c,s)
        old=db.execute('SELECT payload,result FROM journal WHERE campaign=? AND request=?',(c,r)).fetchone()
        if old:
            if old[0]!=payload: raise Rejected('request ID conflict')
            result=replay_result(canonical(json.loads(old[1])['result']),request,s)
            db.commit(); return result
        if s['revision']!=request['revision']: raise Rejected('revision conflict')
        delta=resolve_action(s,request)
        events=advance(s,5,Rejected)
        autonomous_step(s)
        s['revision']+=1
        result=dict(campaign=c,id=r,revision=s['revision'],elapsed=5,events=events,**delta)
        state_hash=digest({k:v for k,v in s.items() if k!='journal_head'})
        previous=s['journal_head']
        envelope=dict(result=result,previous=previous,state_hash=state_hash,hash=digest([previous,request,result,state_hash]))
        s['journal_head']=envelope['hash']
        validate_state(s)
        db.execute('UPDATE campaigns SET state=? WHERE id=?',(json.dumps(s),c))
        db.execute('INSERT INTO journal VALUES (?,?,?,?)',(c,r,payload,canonical(envelope)))
        db.commit(); return result
    except BaseException:
        db.rollback(); raise
