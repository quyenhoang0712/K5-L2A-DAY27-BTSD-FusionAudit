import unittest
from pathlib import Path
import tempfile
import numpy as np
from pipeline import acceleration, ground_support, cusum, regression, plan_audit, validate

class Tests(unittest.TestCase):
    def test_cusum(self):
        self.assertEqual(cusum(list(range(10)),[1]*5+[10]*5)[:2],(5,6))
    def test_cusum_clean(self):
        self.assertEqual(cusum(list(range(10)),[1]*10)[:2],(None,None))
    def test_regression(self):
        rows=[dict(track_id=i,px=2+3*i) for i in range(4)]
        n,s,b,r=regression(rows,{i:i for i in range(4)})
        self.assertEqual(n,4);self.assertAlmostEqual(s,3);self.assertAlmostEqual(b,2);self.assertAlmostEqual(r,1)
    def test_acceleration(self):
        rows=[dict(frame=i,t=i*.1,x=x,y=0) for i,x in enumerate([0,.1,.2,2.])]
        self.assertEqual(len(acceleration(dict(seq='sequence_01',tracks={'1':rows}),10)),1)
    def test_ground(self):
        angles=np.linspace(0,2*np.pi,40,endpoint=False);points=np.c_[3*np.cos(angles),3*np.sin(angles),np.zeros(40)]
        r=dict(frame=0,x=0,y=0,z=1.5,l=4,w=2,h=1.5)
        self.assertEqual(len(ground_support(dict(seq='sequence_01',dir=Path('.'),tracks={'1':[r]}),.3,lambda p:points)),1)
    def test_budget(self):
        seq='sequence_01'; ctx={seq:{'residuals':[dict(frame=i,cam='cam01',track_id='a',px=10.) for i in range(20)]}}
        flags=[dict(seq=seq,frame_from=0,frame_to=19,track_id='a',cam='cam01',rule='x',checked='')]
        result=plan_audit(flags,ctx,[],6);self.assertEqual(len(result),3)
        existing=[dict(seq=seq,frame='0',cam='cam01',track_id='a')];self.assertEqual(len(plan_audit(flags,ctx,existing,6)),2)
    def test_holdout_block(self):
        with self.assertRaises(ValueError):validate(Path('sequence_05'))
    def test_regression_undersampled(self):
        self.assertEqual(regression([dict(track_id=1,px=2)],{1:0}),(1,None,None,None))

if __name__=='__main__':unittest.main()
