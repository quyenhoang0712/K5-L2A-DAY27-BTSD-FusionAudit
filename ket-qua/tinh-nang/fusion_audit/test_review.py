import tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from review import Review, coverage, flag_id, scope_match, validate_open, csv_write, read_csv, FIELDS, PENDING, gate, holdout


def f(rule='calib_step',cam='cam03',tid='',lo=8,hi=19,seq='sequence_02'):
    return dict(seq=seq,kind='calib',cam=cam,track_id=tid,frame_from=str(lo),frame_to=str(hi),rule=rule,value='test',checked='',correct='')

class ReviewTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.r=Review(self.root)
        self.lock=patch.object(Review,'locked',return_value=False);self.lock.start();self.addCleanup(self.lock.stop);self.addCleanup(self.tmp.cleanup)
        self.flag=f();self.file=self.r.out/'flags_02.csv';csv_write(self.file,[self.flag],FIELDS)
    def open(self,frame=9,cam='cam03',tid='P01'):
        return self.r.add_open('sequence_02',frame,cam,tid,'P1','synthetic test')
    def complete(self,frame=9,cam='cam03',tid='P01'):
        i=self.open(frame,cam,tid);self.r.finish(i,'synthetic test evidence');return i
    def test_id_ignores_review(self):self.assertEqual(flag_id(self.flag),flag_id({**self.flag,'checked':'yes','correct':'no'}))
    def test_scope(self):
        self.assertTrue(scope_match(self.flag,dict(seq='sequence_02',frame=9,cam='cam03',track_id='P01')))
        self.assertFalse(scope_match(self.flag,dict(seq='sequence_02',frame=7,cam='cam03',track_id='P01')))
    def test_duplicate_open(self):
        self.open()
        with self.assertRaises(ValueError):self.open(tid='P02')
    def test_track_limit(self):
        for i in range(3):self.open(frame=i)
        with self.assertRaises(ValueError):self.open(frame=3)
    def test_sequence_limit(self):
        for i in range(10):self.open(frame=i,tid=str(i))
        with self.assertRaises(ValueError):self.open(frame=10,tid='10')
    def test_global_reserve(self):
        rows=[dict(seq='sequence_01',frame=i%20,cam='cam01',track_id=str(i)) for i in range(24)]
        with self.assertRaises(ValueError):validate_open(rows,'sequence_02',1,'cam02' if False else 'cam03','X')
    def test_pending_blocks_confirmation(self):
        i=self.open()
        with self.assertRaises(ValueError):self.r.confirm(flag_id(self.flag),i,'yes','note')
    def test_wrong_camera_blocks(self):
        i=self.complete(cam='cam01')
        with self.assertRaises(ValueError):self.r.confirm(flag_id(self.flag),i,'yes','note')
    def test_confirmation_keeps_evidence(self):
        i=self.complete();self.r.confirm(flag_id(self.flag),i,'yes','note');row=read_csv(self.file)[0]
        self.assertEqual((row['checked'],row['correct']),('yes','yes'));self.assertEqual(self.r.db()['links'][flag_id(self.flag)]['open_id'],i)
        with self.assertRaises(ValueError):self.r.confirm(flag_id(self.flag),i,'no','note')
    def test_coverage_yaw(self):
        fs=[f('yaw_flip'),f('size_drift'),f('size_drift'),f('size_drift')];fs[0].update(checked='yes',correct='no')
        row=next(r for r in coverage(fs) if r['rule']=='size_drift');self.assertEqual((row['required'],row['remaining'],row['precision']),(3,2,'0/1'))
    def test_draft_defaults_hold(self):
        rows=self.r.qc();self.assertEqual(len(rows),15);self.assertTrue(all(r['verdict']=='Hold' for r in rows));self.assertFalse((self.r.out/'qc6.csv').exists())
    def test_release_blocks_unreviewed(self):
        i=self.complete()
        with self.assertRaises(ValueError):self.r.decision('sequence_02','cam03','Release','','khong',[i],'')
    def test_release_after_rejection(self):
        i=self.complete();self.r.confirm(flag_id(self.flag),i,'no','synthetic rejection');self.r.decision('sequence_02','cam03','Release','','khong',[i],'')
        row=next(r for r in self.r.qc() if r['seq']=='sequence_02' and r['cam']=='cam03');self.assertEqual(row['verdict'],'Release')
    def test_rework_requires_confirmed(self):
        i=self.complete()
        with self.assertRaises(ValueError):self.r.decision('sequence_02','cam03','Rework','SNS','khong',[i],'retest')
        self.r.confirm(flag_id(self.flag),i,'yes','confirmed in fixture');self.r.decision('sequence_02','cam03','Rework','SNS','khong',[i],'retest')
    def test_miss_no_duplicate(self):
        i=self.complete()
        with self.assertRaises(ValueError):self.r.miss('sequence_02','cam03','P01',8,10,'calibration',i,'overlap')
        self.r.miss('sequence_02','cam03','P01',8,10,'ghost',i,'test miss')
        with self.assertRaises(ValueError):self.r.miss('sequence_02','cam03','P01',9,10,'ghost',i,'duplicate')
    def test_holdout_open_block(self):
        with self.assertRaises(ValueError):self.r.add_open('sequence_05',0,'cam03','P01','P1','test')
    def test_holdout_attempt_block(self):
        marker=self.root/'local/day27_holdout_attempt.json';marker.parent.mkdir();marker.write_text('{}')
        with patch('review.gate'):
            with self.assertRaises(ValueError):holdout(self.root)
    def test_synthetic_gate_block(self):
        self.r.local.mkdir(parents=True);(self.r.local/'provenance.json').write_text('{"dataset":"/tmp/day27_fake_data"}')
        with self.assertRaisesRegex(ValueError,'never synthetic'):gate(self.root)
    def test_report_no_invented_recall(self):
        self.r.report();self.assertIn('Observed recall: N/A',(self.r.local/'review_report.md').read_text())

if __name__=='__main__':unittest.main()
