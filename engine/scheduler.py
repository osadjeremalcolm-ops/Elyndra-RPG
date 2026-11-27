"""Shared clock and deterministic pending event queue. Fixture effects only."""
PRIORITY={'fixture_recovery':30}

def validate_schedule(s, reject):
    events=s.get('events')
    if type(events) is not list: raise reject('invalid schedule')
    seen=set()
    for e in events:
        if type(e) is not dict or set(e)!={'id','due','actor','kind'} or type(e['id']) is not str or not e['id'] or e['id'] in seen or type(e['due']) is not int or e['due']<=s['clock'] or e['kind']!='fixture_recovery' or type(e['actor']) is not str or e['actor'] not in s['actors'] or 'resource.fixture_energy' not in s['actors'][e['actor']]['resources']:
            raise reject('invalid scheduled event')
        seen.add(e['id'])

def advance(s, elapsed, reject):
    if type(elapsed) is not int or elapsed<0: raise reject('invalid elapsed time')
    target=s['clock']+elapsed
    completed=[]
    for e in sorted(s['events'],key=lambda e:(e['due'],PRIORITY[e['kind']],e['id'])):
        if e['due']>target: break
        s['clock']=e['due']
        resources=s['actors'][e['actor']]['resources']
        resources['resource.fixture_energy']+=1
        completed.append(dict(id=e['id'],due=e['due'],actor=e['actor'],energy_delta=1))
    s['events']=[e for e in s['events'] if e['due']>target]
    s['clock']=target
    return completed
