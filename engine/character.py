"""Shared actor components; numerical values are disposable fixture defaults."""
def character(kind, resources, controller, name):
    return dict(kind=kind,resources=resources,ranks={},identity={'name':name,'controller':controller},health={'current':10,'maximum':10},knowledge=[],relationships={},intent=None,personality={'caution':50},motivation='preserve_health',next_action=5)

def validate_character(a, aid, actors, reject):
    i=a['identity']; h=a['health']
    if type(i) is not dict or set(i)!={'name','controller'} or type(i['name']) is not str or not i['name'] or i['controller'] not in ('player','npc'): raise reject('invalid identity')
    if type(h) is not dict or set(h)!={'current','maximum'} or any(type(v) is not int for v in h.values()) or not 0<=h['current']<=h['maximum'] or h['maximum']<=0: raise reject('invalid health')
    if type(a['personality']) is not dict or set(a['personality'])!={'caution'} or type(a['personality']['caution']) is not int or not 0<=a['personality']['caution']<=100 or a['motivation'] not in ('preserve_health','observe') or type(a['next_action']) is not int or a['next_action']<0: raise reject('invalid agency')
    k=a['knowledge']
    if type(k) is not list or any(type(v) is not dict or set(v)!={'fact','source','clock'} or type(v['fact']) is not str or not v['fact'] or type(v['source']) is not str or not v['source'] or type(v['clock']) is not int or v['clock']<0 for v in k) or len({v['fact'] for v in k})!=len(k): raise reject('invalid knowledge')
    r=a['relationships']
    if type(r) is not dict or any(target==aid or target not in actors or type(v) is not int or not -100<=v<=100 for target,v in r.items()): raise reject('invalid relationship')
    if a['intent'] not in (None,'fixture_rest','fixture_observe') or (i['controller']=='player' and a['intent'] is not None): raise reject('invalid intent')

def learn(a, fact, source, clock):
    if not any(v['fact']==fact for v in a['knowledge']):
        a['knowledge'].append(dict(fact=fact,source=source,clock=clock))

def resolve_character_action(s, aid, action, reject):
    a=s['actors'][aid]
    if a['health']['current']==0: raise reject('incapacitated')
    if action=='fixture_rest':
        delta=min(1,a['health']['maximum']-a['health']['current'])
        a['health']['current']+=delta
        return dict(health_delta=delta)
    if action=='fixture_observe':
        learn(a,'fixture.observation',aid,s['clock'])
        return dict(observation='fixture.observation')
    if action=='fixture_greet' and aid=='fixture':
        target='divine_a'
        if s['actors'][target]['health']['current']==0: raise reject('target unavailable')
        old=a['relationships'].get(target,0)
        a['relationships'][target]=min(100,old+1)
        return dict(relationship_delta=a['relationships'][target]-old,target=target)
    raise reject('unknown character action')

def autonomous_step(s, reject):
    """Controlled fixture policy; never chooses for player."""
    changes=[]
    for aid,a in sorted(s['actors'].items()):
        if a['identity']['controller']!='npc' or a['health']['current']==0 or a['next_action']>s['clock']: continue
        if a['health']['current']<a['health']['maximum'] and (a['motivation']=='preserve_health' or a['personality']['caution']>=70):
            a['intent']='fixture_rest'

        else:
            a['intent']='fixture_observe'
        changes.append(dict(actor=aid,action=a['intent'],**resolve_character_action(s,aid,a['intent'],reject)))
        a['next_action']=s['clock']+5
    return changes

def own_view(a, aid):
    return dict(id=aid,resources=dict(a['resources']),ranks=dict(a['ranks']),name=a['identity']['name'],health=dict(a['health']),knowledge=[dict(v) for v in a['knowledge']])
