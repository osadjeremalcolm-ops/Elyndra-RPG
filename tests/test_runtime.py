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
if __name__=='__main__': unittest.main()
