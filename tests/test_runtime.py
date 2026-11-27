import unittest,tempfile,pathlib
from engine.runtime import *
class RuntimeTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'state.db'; self.db=connect(self.path); create(self.db,'a'); create(self.db,'b')
 def tearDown(self): self.db.close(); self.tmp.cleanup()
 def req(self,**kw): return dict(dict(campaign='a',id='1',revision=0,actor='fixture',action='fixture_effort'),**kw)
 def test_execute(self):
    r=execute(self.db,self.req()); self.assertTrue(1<=r['roll']<=20); self.assertEqual(balance(load(self.db,'a'),'fixture','resource.fixture_energy'),7); self.assertEqual(load(self.db,'a')['clock'],5)
 def test_replay_restore(self):
    r=execute(self.db,self.req()); self.db.close(); self.db=connect(self.path); self.assertEqual(execute(self.db,self.req()),r); self.assertEqual(load(self.db,'a')['revision'],1)
 def test_conflict(self):
    execute(self.db,self.req()); self.assertRaises(Rejected,execute,self.db,self.req(id='2')); self.assertRaises(Rejected,execute,self.db,self.req(action='other'))
 def test_insufficient(self):
    for i in range(3): execute(self.db,self.req(id=str(i),revision=i))
    before=load(self.db,'a'); self.assertRaises(Rejected,execute,self.db,self.req(id='4',revision=3)); self.assertEqual(load(self.db,'a'),before)
 def test_isolation_rng(self):
    a=execute(self.db,self.req()); b=execute(self.db,self.req(campaign='b')); self.assertEqual(a['roll'],b['roll']); self.assertEqual(load(self.db,'b')['revision'],1)
 def test_rollback(self):
    self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON journal BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    before=load(self.db,'a'); self.assertRaises(sqlite3.IntegrityError,execute,self.db,self.req()); self.assertEqual(load(self.db,'a'),before)
 def test_invalid_state(self):
    for key,value in [('schema',1),('schema',2),('schema',3),('schema',4),('schema',5),('schema',6),('canon',999),('draws',-1),('clock',True),('rng','other')]:
        with self.subTest(key=key):
            state=load(self.db,'a'); raw=json.dumps(dict(state,**{key:value}))
            self.db.execute('UPDATE campaigns SET state=? WHERE id=?',(raw,'a'))
            self.assertRaises(Rejected,execute,self.db,self.req())
            self.assertEqual(self.db.execute('SELECT state FROM campaigns WHERE id=?',('a',)).fetchone()[0],raw)
            self.assertEqual(self.db.execute('SELECT count(*) FROM journal').fetchone()[0],0)
            self.db.execute('UPDATE campaigns SET state=? WHERE id=?',(json.dumps(state),'a'))
 def test_invalid_actor(self):
    for resources,ranks in [({'resource.fixture_energy':-1},{}),({}, {'soul':0}),({}, {'arcane':True}),({'resource.dp':1},{}),({'unknown':1},{})]:
        state=load(self.db,'a'); state['actors']['fixture'].update(resources=resources,ranks=ranks)
        self.assertRaises(Rejected,validate_state,state)
 def test_valid_distinct_ranks(self):
    state=load(self.db,'a'); state['actors']['fixture']['ranks']={'arcane':0,'soul':1,'ascension':0}; self.assertEqual(validate_state(state),state)
 def test_dp_conservation(self):
    req=self.req(actor='divine_a',action='fixture_dp_transfer'); r=execute(self.db,req); self.assertEqual(execute(self.db,req),r)
    s=load(self.db,'a'); self.assertEqual([balance(s,a,'resource.dp') for a in ('divine_a','divine_b')],[7,3]); self.assertEqual(s['draws'],0)
 def test_dp_insufficient(self):
    for i in range(3): execute(self.db,self.req(id=str(i),revision=i,actor='divine_a',action='fixture_dp_transfer'))
    before=load(self.db,'a'); self.assertRaises(Rejected,execute,self.db,self.req(id='4',revision=3,actor='divine_a',action='fixture_dp_transfer')); self.assertEqual(load(self.db,'a'),before)
 def test_dp_rollback(self):
    self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON journal BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    before=load(self.db,'a'); self.assertRaises(sqlite3.IntegrityError,execute,self.db,self.req(actor='divine_a',action='fixture_dp_transfer')); self.assertEqual(load(self.db,'a'),before)
 def test_rng_resume(self):
    execute(self.db,self.req()); execute(self.db,self.req(campaign='b')); self.db.close(); self.db=connect(self.path)
    a=execute(self.db,self.req(id='2',revision=1)); b=execute(self.db,self.req(campaign='b',id='2',revision=1)); self.assertEqual(a['roll'],b['roll']); self.assertEqual(load(self.db,'a')['draws'],2)
 def test_corrupt_replay(self):
    execute(self.db,self.req())
    before=load(self.db,'a')
    self.db.execute("UPDATE journal SET result='{}' WHERE campaign='a'")
    self.assertRaises(Rejected,execute,self.db,self.req())
    self.assertEqual(load(self.db,'a'),before)
 def test_replay_after_later_action(self):
    first=execute(self.db,self.req())
    execute(self.db,self.req(id='2',revision=1))
    before=load(self.db,'a')
    self.assertEqual(execute(self.db,self.req()),first)
    self.assertEqual(load(self.db,'a'),before)
 def test_scheduler_restore(self):
    r=execute(self.db,self.req(action='fixture_schedule'))
    self.assertEqual(r['events'],[])
    self.db.close(); self.db=connect(self.path)
    r=execute(self.db,self.req(id='2',revision=1))
    self.assertEqual(r['events'][0]['id'],'1')
    self.assertEqual(balance(load(self.db,'a'),'fixture','resource.fixture_energy'),8)
    self.assertEqual(load(self.db,'a')['events'],[])
    self.assertEqual(execute(self.db,self.req(id='2',revision=1)),r)
 def test_scheduler_rollback(self):
    execute(self.db,self.req(action='fixture_schedule'))
    before=load(self.db,'a')
    self.db.execute("CREATE TRIGGER fail BEFORE INSERT ON journal BEGIN SELECT RAISE(ABORT,'fixture failure'); END")
    self.assertRaises(sqlite3.IntegrityError,execute,self.db,self.req(id='2',revision=1))
    self.assertEqual(load(self.db,'a'),before)
 def test_chat_dispatch(self):
    from engine.chat import dispatch
    before=load(self.db,'a')
    dispatch(self.db,{'kind':'narrative'},'a','fixture')
    dispatch(self.db,{'kind':'known_information'},'a','fixture')
    self.assertEqual(load(self.db,'a'),before)
    turn=dict(kind='mechanical',id='1',revision=0,action='fixture_effort')
    r=dispatch(self.db,turn,'a','fixture')
    self.assertEqual(dispatch(self.db,turn,'a','fixture'),r)
    self.assertEqual(dispatch(self.db,{'kind':'checkpoint'},'a','fixture')['revision'],1)
 def test_journal_missing(self):
    execute(self.db,self.req())
    self.db.execute("DELETE FROM journal WHERE campaign='a'")
    self.assertRaises(Rejected,execute,self.db,self.req(id='2',revision=1))
 def test_state_digest(self):
    execute(self.db,self.req())
    s=load(self.db,'a'); s['actors']['fixture']['resources']['resource.fixture_energy']+=1
    self.db.execute('UPDATE campaigns SET state=? WHERE id=?',(json.dumps(s),'a'))
    self.assertRaises(Rejected,execute,self.db,self.req(id='2',revision=1))
 def test_chat_projection(self):
    from engine.chat import dispatch
    r=dispatch(self.db,{'kind':'known_information'},'a','fixture')
    self.assertEqual(set(r['actor']),{'id','resources','ranks','name','health','knowledge'})
    self.assertNotIn('seed',r)
    self.assertNotIn('actors',r)
 def test_character_knowledge(self):
    execute(self.db,self.req(action='fixture_observe'))
    s=load(self.db,'a')
    self.assertEqual(s['actors']['fixture']['knowledge'],[dict(fact='fixture.observation',source='fixture',clock=0)])
    self.assertIsNone(s['actors']['fixture']['intent'])
    self.assertEqual(s['actors']['divine_a']['intent'],'fixture_observe')
 def test_relationship_replay(self):
    req=self.req(action='fixture_greet')
    r=execute(self.db,req)
    self.assertEqual(execute(self.db,req),r)
    self.assertEqual(load(self.db,'a')['actors']['fixture']['relationships']['divine_a'],1)
 def test_npc_schedule(self):
    r=execute(self.db,self.req())
    self.assertEqual(len(r['agency']),2)
    self.assertEqual(load(self.db,'a')['actors']['divine_a']['next_action'],10)
if __name__=='__main__': unittest.main()
