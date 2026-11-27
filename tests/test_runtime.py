import unittest,tempfile,pathlib
from engine.runtime import *
class RuntimeTests(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory(); self.path=pathlib.Path(self.tmp.name)/'state.db'; self.db=connect(self.path); create(self.db,'a'); create(self.db,'b')
 def tearDown(self): self.db.close(); self.tmp.cleanup()
 def req(self,**kw): return dict(dict(campaign='a',id='1',revision=0,actor='fixture',action='fixture_effort'),**kw)
 def test_execute(self):
    r=execute(self.db,self.req()); self.assertTrue(1<=r['roll']<=20); self.assertEqual(load(self.db,'a')['actors']['fixture']['energy'],7); self.assertEqual(load(self.db,'a')['clock'],5)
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
    for key,value in [('schema',1),('canon',999),('draws',-1),('clock',True)]:
        with self.subTest(key=key):
            state=load(self.db,'a'); bad=dict(state,**{key:value})
            raw=json.dumps(bad)
            self.db.execute('UPDATE campaigns SET state=? WHERE id=?',(raw,'a'))
            self.assertRaises(Rejected,execute,self.db,self.req())
            self.assertEqual(self.db.execute('SELECT state FROM campaigns WHERE id=?',('a',)).fetchone()[0],raw)
            self.assertEqual(self.db.execute('SELECT count(*) FROM journal').fetchone()[0],0)
            self.db.execute('UPDATE campaigns SET state=? WHERE id=?',(json.dumps(state),'a'))
 def test_invalid_actor(self):
    for actor in [{'energy':-1,'ranks':{}},{'energy':10,'ranks':{'soul':0}},{'energy':10,'ranks':{'arcane':True}}]:
        state=load(self.db,'a'); state['actors']['fixture']=actor
        self.assertRaises(Rejected,validate_state,state)
 def test_valid_distinct_ranks(self):
    state=load(self.db,'a')
    state['actors']['fixture']['ranks']={'arcane':0,'soul':1,'ascension':0}
    self.assertEqual(validate_state(state),state)
if __name__=='__main__': unittest.main()
