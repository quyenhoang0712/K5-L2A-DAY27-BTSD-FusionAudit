import unittest
from collections import Counter
from events import group_events,filter_residuals,plan_events,benchmark
from pipeline import camera_analysis

def flag(rule,tid='',lo=0,hi=4,cam='',seq='sequence_04',**kw):
    return dict(seq=seq,rule=rule,track_id=tid,frame_from=lo,frame_to=hi,cam=cam,checked='',correct='',**kw)

class EventTests(unittest.TestCase):
    def test_merge_and_separate(self):
        fs=[flag('size_drift','A',1,4),flag('size_plausible','A',2,3),flag('size_drift','A',7,9),flag('yaw_flip','A',1,4)]
        es=group_events(fs);self.assertEqual(len(es),3);self.assertEqual(max(e['raw_flags'] for e in es),2)
    def test_filter_only_affected_window(self):
        es=group_events([flag('size_drift','A',2,3)])
        ctx={'seq':'sequence_04','residuals':[dict(track_id=t,frame=f) for t in ('A','B') for f in range(5)]}
        result=filter_residuals(ctx,es);self.assertEqual(len(result),8);self.assertIn(dict(track_id='A',frame=4),result)
    def test_ghost_without_detection(self):
        es=group_events([flag('no_support','G',1,3)])
        ctx={'sequence_04':{'residuals':[],'tracks':{'G':[{'frame':2}]},'calib':{'image_size':[100,100],'intrinsic':{'cam01':[]},'cam_to_velo_by_frame':{'cam01':[0,0,0]}}}}
        plan,cov,missing,_=plan_events(es,ctx,[],6,lambda *a:[1,1,8,8],lambda a:a)
        self.assertEqual(len(plan),1);self.assertEqual(plan[0]['track_id'],'G');self.assertIsNone(plan[0]['residual_px']);self.assertEqual(missing,[])
    def test_offscreen_not_fabricated(self):
        es=group_events([flag('no_support','G')]);plan,_,missing,_=plan_events(es,{'sequence_04':{'residuals':[]}},[],6)
        self.assertEqual(plan,[]);self.assertEqual(len(missing),1)
    def test_event_first_budget(self):
        es=group_events([flag('size_drift','A',0,19),flag('yaw_flip','B',0,19)])
        ctx={'sequence_04':{'residuals':[dict(frame=f,cam='cam01',track_id=t,px=50 if t=='A' else 1) for f in range(20) for t in ('A','B')]}}
        p,c,_,_=plan_events(es,ctx,[],28);self.assertEqual(len(p),2);self.assertEqual({r['track_id'] for r in p},{'A','B'});self.assertEqual(len({(r['seq'],r['frame'],r['cam']) for r in p}),2)
    def test_camera_both_witnesses(self):
        es=group_events([flag('moving_only',cam='cam01',seq='sequence_03')]);ctx={'sequence_03':{'residuals':[dict(frame=f,cam='cam01',track_id=t,px=px,moving=m) for f in range(5) for t,px,m in [('P',1,False),('M',30,True)]]}}
        p,_,_,_=plan_events(es,ctx,[],6);self.assertEqual({r['track_id'] for r in p},{'P','M'})
    def test_benchmark_interval(self):
        es=group_events([flag('acceleration','M',7,11),flag('implied_speed','M',8,10)])
        b=benchmark(es,[dict(sequence='sequence_04',fault='teleport',track='M',frames=[9,9])]);self.assertEqual(b['matched_events'],1);self.assertEqual(b['matches'][0]['interval_iou'],.2)
    def test_filter_cusum_false_alarm(self):
        rows=[dict(frame=f,cam='cam01',track_id=t,px=40 if f>=5 and t=='A' else 1,moving=False) for f in range(10) for t in ('A','B')]
        ctx=dict(seq='sequence_04',residuals=rows,speeds={'A':0,'B':0});es=group_events([flag('size_drift','A',5,9)])
        self.assertIsNotNone(camera_analysis(ctx,2,12)[0]['cusum_start']);self.assertIsNone(camera_analysis({**ctx,'residuals':filter_residuals(ctx,es)},2,12,2)[0]['cusum_start'])
    def test_existing_budget(self):
        es=group_events([flag('size_drift','A',0,19)]);ctx={'sequence_04':{'residuals':[dict(frame=f,cam='cam01',track_id='A',px=10) for f in range(20)]}}
        audit=[dict(seq='sequence_04',frame=f,cam='cam01',track_id='A') for f in range(3)]
        p,_,_,reuse=plan_events(es,ctx,audit,6);self.assertEqual(p,[]);self.assertEqual(len(reuse),3)
if __name__=='__main__':unittest.main()
