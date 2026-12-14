import json, tempfile, threading, unittest, urllib.request, urllib.error
from pathlib import Path
from dashboard import action_args, snapshot, make_server
from review import csv_write, FIELDS

class DashboardTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.root=Path(self.tmp.name);self.addCleanup(self.tmp.cleanup)
        self.server=make_server(self.root,0,True);self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start();self.url=f'http://127.0.0.1:{self.server.server_port}';self.addCleanup(self.stop)
    def stop(self):self.server.shutdown();self.server.server_close();self.thread.join()
    def get(self,path):return urllib.request.urlopen(self.url+path).read()
    def post(self,p,token=None):
        headers={'Content-Type':'application/json','Origin':self.url}
        if token:headers['X-Audit-Token']=token
        req=urllib.request.Request(self.url+'/api/action',data=json.dumps(p).encode(),headers=headers)
        return urllib.request.urlopen(req)
    def token(self):return self.get('/').decode().split("const token='")[1].split("'")[0]
    def test_empty_state_safe(self):
        s=json.loads(self.get('/api/state')); self.assertTrue(s['synthetic']);self.assertEqual(s['stats']['used'],0);self.assertEqual(len(s['qc']),15);self.assertTrue(all(r['verdict']=='Hold' for r in s['qc']))
    def test_page(self):self.assertIn(b'Fusion Audit Console',self.get('/'));self.assertNotIn(b'__CSRF_TOKEN__',self.get('/'))
    def test_no_file_endpoint(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.get('/data/sequence_01/cameras/cam03/000000.jpg')
        self.assertEqual(e.exception.code,404)
    def test_mutation_requires_token(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post({'action':'status'})
        self.assertEqual(e.exception.code,403)
    def test_synthetic_official_block(self):
        with self.assertRaises(urllib.error.HTTPError) as e:self.post({'action':'lock-check'},self.token())
        self.assertIn(b'blocked',e.exception.read())
    def test_unknown_command(self):
        with self.assertRaises(ValueError):action_args('shell',{})
    def test_review_args_no_shell(self):self.assertEqual(action_args('finish',{'id':1,'finding':'--help; echo test'}),['finish','1','--finding=--help; echo test'])
    def test_state_flags(self):
        f=dict(seq='sequence_02',kind='calib',cam='cam03',track_id='',frame_from='8',frame_to='19',rule='calib_step',value='1 deg',checked='',correct='');csv_write(self.root/'ket-qua/flags_02.csv',[f],FIELDS)
        s=snapshot(self.root);self.assertEqual(s['stats']['official'],1);self.assertEqual(len(s['events']),1);self.assertEqual(s['coverage'][0]['remaining'],1)
if __name__=='__main__':unittest.main()
