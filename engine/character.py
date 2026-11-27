"""Shared actor components; numerical values are disposable fixture defaults."""
def character(kind, resources, controller, name):
    return dict(kind=kind,resources=resources,ranks={},identity={'name':name,'controller':controller},health={'current':10,'maximum':10},knowledge=[],relationships={},intent=None)

def validate_character(a, aid, actors, reject):
    i=a['identity']; h=a['health']
    if type(i) is not dict or set(i)!={'name','controller'} or type(i['name']) is not str or not i['name'] or i['controller'] not in ('player','npc'): raise reject('invalid identity')
    if type(h) is not dict or set(h)!={'current','maximum'} or any(type(v) is not int for v in h.values()) or not 0<=h['current']<=h['maximum'] or h['maximum']<=0: raise reject('invalid health')
    k=a['knowledge']
    if type(k) is not list or any(type(v) is not str or not v for v in k) or len(set(k))!=len(k): raise reject('invalid knowledge')
    r=a['relationships']
    if type(r) is not dict or any(target==aid or target not in actors or type(v) is not int or not -100<=v<=100 for target,v in r.items()): raise reject('invalid relationship')
    if a['intent'] not in (None,'fixture_rest','fixture_observe') or (i['controller']=='player' and a['intent'] is not None): raise reject('invalid intent')

def autonomous_step(s):
    """Controlled fixture policy; never chooses for player."""
    changes=[]
    for aid,a in sorted(s['actors'].items()):
        if a['identity']['controller']!='npc' or a['health']['current']==0: continue
        if a['health']['current']<a['health']['maximum']:
            a['intent']='fixture_rest'
            a['health']['current']+=1
            changes.append({'actor':aid,'health_delta':1})
        else:
            a['intent']='fixture_observe'
    return changes

def own_view(a, aid):
    return dict(id=aid,resources=dict(a['resources']),ranks=dict(a['ranks']),name=a['identity']['name'],health=dict(a['health']),knowledge=list(a['knowledge']))
