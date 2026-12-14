#!/usr/bin/env python3
"""Day 27 practice-only analysis and audit planner. Never reads holdout."""
import argparse
import csv
import json
import math
import sys
from pathlib import Path
from collections import Counter, defaultdict
import numpy as np
import yaml
from events import group_events, filter_residuals, plan_events, benchmark, EVENT_FIELDS, PLAN_FIELDS

ROOT = Path(__file__).resolve().parents[3]
PRACTICE = tuple(f'sequence_{i:02}' for i in range(1, 5))
CAMS = ('cam01', 'cam03', 'cam05')
FIELDS = 'seq kind cam track_id frame_from frame_to rule value checked correct'.split()
AUDIT = 'seq frame track_id cam reviewer reason finding'.split()

def read_csv(p):
    if not p.exists(): return []
    with p.open(newline='', encoding='utf-8-sig') as f: return list(csv.DictReader(f))

def write_csv(p, rows, fields):
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open('w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore'); w.writeheader(); w.writerows(rows)

def validate(seq):
    if seq.name not in PRACTICE: raise ValueError('Practice only; holdout is excluded')
    for name in ('labels.json','calib_log.json','detections_2d.json'):
        if not (seq/name).is_file(): raise ValueError(f'{seq.name}: missing {name}')
    if (seq/'coach').exists() or (seq.parent/'coach').exists(): raise ValueError('Coach folder found; stop and notify coach')
    labels=json.loads((seq/'labels.json').read_text())['frames']
    calib=json.loads((seq/'calib_log.json').read_text())
    dets=json.loads((seq/'detections_2d.json').read_text())['frames']
    ids=[f['frame'] for f in labels]
    if ids != list(range(20)): raise ValueError(f'{seq.name}: expected ordered frames 0..19')
    times=[float(f['timestamp']) for f in labels]
    if not np.isfinite(times).all() or any(b<=a for a,b in zip(times,times[1:])): raise ValueError('Invalid timestamps')
    if sorted(f['frame'] for f in dets)!=ids: raise ValueError('Detection frame mismatch')
    for cam in CAMS:
        k=np.asarray(calib['intrinsic'][cam],float); mounts=np.asarray(calib['cam_to_velo_by_frame'][cam],float)
        if k.shape!=(3,3) or mounts.shape!=(20,4,4) or not np.isfinite(k).all() or not np.isfinite(mounts).all() or k[0,0]<=0 or k[1,1]<=0 or np.any(np.abs(np.linalg.det(mounts))<1e-9): raise ValueError(f'Invalid calibration {cam}')
    for f in labels:
        frame=f['frame']; seen=set()
        if not (seq/'lidar'/f'{frame:06d}.pcd').is_file(): raise ValueError(f'Missing PCD {frame}')
        for o in f['objects']:
            tid=o['track_id']
            if tid in seen: raise ValueError(f'Duplicate track {tid} frame {frame}; review before processing')
            seen.add(tid)
            if not np.isfinite([o[k] for k in ('x','y','z','l','w','h','yaw')]).all() or min(o[k] for k in ('l','w','h'))<=0: raise ValueError(f'Invalid cuboid {tid} frame {frame}')
    for f in dets:
        for cam in CAMS:
            for b in (f['cameras'].get(cam) or []):
                if len(b)!=4 or not np.isfinite(b).all() or b[2]<=b[0] or b[3]<=b[1]: raise ValueError('Invalid detection box')

def flag(ctx, rule, track, start, end, value):
    return dict(seq=ctx['seq'],kind='label',cam='',track_id=track,frame_from=start,frame_to=end,rule=rule,value=value,checked='',correct='')

def acceleration(ctx, threshold):
    out=[]
    for tid, rows in ctx['tracks'].items():
        for a,b,c in zip(rows,rows[1:],rows[2:]):
            if b['frame']!=a['frame']+1 or c['frame']!=b['frame']+1: continue
            dt1=b['t']-a['t']; dt2=c['t']-b['t']
            if min(dt1,dt2)<=0: continue
            p=lambda r: np.array([r['x'],r['y']])
            acc=np.linalg.norm((p(c)-p(b))/dt2-(p(b)-p(a))/dt1)/((dt1+dt2)/2)
            if acc>threshold: out.append(flag(ctx,'acceleration',tid,a['frame'],c['frame'],f'{acc:.2f} m/s^2'))
    return out

def ground_support(ctx, threshold, read_pcd):
    # Local annulus around the box, low quantile as ground proxy; reject sparse or rough samples.
    out=[]; cloud_cache={}
    for tid,rows in ctx['tracks'].items():
        for r in rows:
            f=r['frame']
            if f not in cloud_cache: cloud_cache[f]=read_pcd(ctx['dir']/f'lidar/{f:06d}.pcd')
            pts=cloud_cache[f]; d=np.linalg.norm(pts[:,:2]-[r['x'],r['y']],axis=1)
            rad=math.hypot(r['l'],r['w'])/2
            z=pts[(d>rad+.2)&(d<rad+1.8),2]
            if len(z)<20: continue
            q10,q30=np.quantile(z,[.1,.3])
            if q30-q10>.25: continue
            gap=r['z']-r['h']/2-q10
            if gap>threshold: out.append(flag(ctx,'ground_support',tid,f,f,f'{gap:.2f} m above local ground proxy (n={len(z)})'))
    return out

def cusum(frames, vals, baseline=4, drift=2., alarm=12.):
    """One-sided CUSUM; start of excursion, alarm frame, baseline. Missing frames reset."""
    if len(vals)<baseline+2 or any(b!=a+1 for a,b in zip(frames[:baseline],frames[1:baseline])): return None,None,None
    ref=float(np.median(vals[:baseline])); s=0.; start=None; prev=frames[baseline-1]
    for f,v in zip(frames[baseline:],vals[baseline:]):
        if f!=prev+1: s=0.;start=None
        prev=f; s=max(0.,s+float(v)-ref-drift)
        if s==0: start=None
        elif start is None: start=f
        if s>=alarm: return start,f,ref
    return None,None,ref

def regression(rows, speeds):
    # One point per track (median residual) avoids treating frames as independent samples.
    groups=defaultdict(list)
    for r in rows: groups[r['track_id']].append(r['px'])
    x=np.array([speeds[k] for k in groups],float); y=np.array([np.median(v) for v in groups.values()],float)
    if len(x)<3 or np.ptp(x)<1e-6: return len(x),None,None,None
    slope,intercept=np.linalg.lstsq(np.c_[x,np.ones(len(x))],y,rcond=None)[0]
    ss=np.sum((y-y.mean())**2); r2=1-np.sum((y-slope*x-intercept)**2)/ss if ss>0 else None
    return len(x),float(slope),float(intercept),None if r2 is None else float(r2)

def camera_analysis(ctx, drift, alarm, min_parked=1):
    out=[]
    for cam in CAMS:
        rows=[r for r in ctx['residuals'] if r['cam']==cam]
        static=[r['px'] for r in rows if not r['moving']]; moving=[r['px'] for r in rows if r['moving']]
        by=defaultdict(list)
        for r in rows:
            if not r['moving']: by[r['frame']].append(r['px'])
        frames=sorted(f for f in by if len(by[f])>=min_parked); vals=[np.median(by[f]) for f in frames]
        start,detected,base=cusum(frames,vals,drift=drift,alarm=alarm)
        n,slope,intercept,r2=regression(rows,ctx['speeds'])
        parked=float(np.median(static)) if static else None; motion=float(np.median(moving)) if moving else None
        out.append(dict(seq=ctx['seq'],cam=cam,parked_n=len(static),moving_n=len(moving),parked_px=parked,moving_px=motion,gap_px=None if parked is None or motion is None else motion-parked,cusum_start=start,cusum_alarm=detected,baseline_px=base,reg_tracks=n,slope_px_per_ms=slope,intercept_px=intercept,r2=r2))
    return out

def plan_audit(flags, contexts, audit, reserve=6):
    used={(r['seq'],str(r['frame']),r['cam']) for r in audit}; seq_count=Counter(r['seq'] for r in audit); track_count=Counter((r['seq'],str(r['track_id'])) for r in audit)
    # Only candidates with a real projected/matched track; no fabricated camera/track.
    candidates={}
    for f in flags:
        if f.get('checked')=='yes' or f['seq'] not in contexts: continue
        ctx=contexts[f['seq']]; lo=int(f['frame_from']); hi=int(f['frame_to']); tid=str(f['track_id']); cam=f['cam']
        for r in ctx['residuals']:
            if not lo<=r['frame']<=hi or (tid and str(r['track_id'])!=tid) or (cam and r['cam']!=cam): continue
            key=(f['seq'],str(r['frame']),r['cam'],str(r['track_id']))
            entry=candidates.setdefault(key,{'rules':set(),'residual':0.})
            entry['rules'].add(f['rule']); entry['residual']=max(entry['residual'],r['px'])
    plan=[]; coverage=Counter(); remaining=max(0,30-reserve-len(audit))
    while candidates and len(plan)<remaining:
        valid=[(k,v) for k,v in candidates.items() if k[:3] not in used and seq_count[k[0]]<10 and track_count[(k[0],k[3])]<3]
        if not valid: break
        score=lambda item: (sum(4/(1+coverage[r]) for r in item[1]['rules'])+min(item[1]['residual']/10,3),item[0])
        k,v=max(valid,key=score); candidates.pop(k); used.add(k[:3]); seq_count[k[0]]+=1;track_count[(k[0],k[3])]+=1;coverage.update(v['rules'])
        plan.append(dict(rank=len(plan)+1,seq=k[0],frame=k[1],cam=k[2],track_id=k[3],reason=';'.join(sorted(v['rules'])),residual_px=round(v['residual'],2)))
    return plan

def main():
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('mode',choices=['validate','health','analyze','plan']); p.add_argument('--data',type=Path,default=ROOT/'data');p.add_argument('--thresholds',type=Path,default=ROOT/'ket-qua/thresholds.yaml');p.add_argument('--reserve',type=int,default=6);p.add_argument('--acceleration',type=float,default=10.);p.add_argument('--ground-gap',type=float,default=.3);p.add_argument('--cusum-drift',type=float,default=2.);p.add_argument('--cusum-alarm',type=float,default=12.);p.add_argument('--synthetic-expected',type=Path,help='Synthetic-only benchmark truth file');args=p.parse_args()
    if args.synthetic_expected and (args.data.name!='day27_fake_data' or args.synthetic_expected.name!='SYNTHETIC_EXPECTED.json'): p.error('Benchmark only for named synthetic fixture')
    if not 0<=args.reserve<=30 or min(args.acceleration,args.ground_gap,args.cusum_drift,args.cusum_alarm)<=0: p.error('invalid analysis parameters')
    sys.path.insert(0,str(ROOT/'scripts'))
    import fusion_checks_l2 as engine
    from day27_geometry import read_pcd_xyz, project_box, velo_to_cam
    out=ROOT/'ket-qua'; local=ROOT/'local/day27_analysis'; local.mkdir(parents=True,exist_ok=True)
    for s in PRACTICE: validate(args.data/s)
    if args.mode=='validate': print('PASS: practice structure, calibration, labels, detection boxes, PCD presence (not image content)');return
    th={**engine.DEFAULTS,**(yaml.safe_load(args.thresholds.read_text()) or {})} if args.thresholds.exists() else dict(engine.DEFAULTS)
    if th['calib_deg']!=.5: p.error('calib_deg must remain 0.5')
    if args.mode in ('analyze','plan') and not args.thresholds.is_file(): p.error('Create ket-qua/thresholds.yaml and justify thresholds first')
    from review import manifest, signature, flag_id, atomic_text, csv_write, Review, checked
    prov=local/'provenance.json'
    current=manifest(ROOT,args.data,args.thresholds) if args.mode in ('analyze','plan') else None
    previous=json.loads(prov.read_text()) if prov.exists() else None
    if args.mode=='analyze' and Review(ROOT).locked(): p.error('Practice already locked; do not regenerate flags')
    if args.mode=='plan' and (previous is None or previous['inputs']!=current): p.error('Inputs changed or provenance missing; analyze first')
    params={'acceleration':args.acceleration,'ground_gap':args.ground_gap,'cusum_drift':args.cusum_drift,'cusum_alarm':args.cusum_alarm}
    if args.mode=='analyze' and previous and (previous['inputs']!=current or previous.get('parameters')!=params) and (read_csv(out/'audit_log.csv') or Review(ROOT).state.exists()): p.error('Inputs changed after review started; preserve evidence and use separate workspace/coach-approved reset')
    contexts={}; advanced=[]; camera=[]; flags=[]; pending_writes=[]
    for s in PRACTICE:
        ctx=engine.load_context(args.data/s,th); contexts[s]=ctx
        if args.mode=='health': engine.track_health(ctx,out/f'track_health_{s[-2:]}.csv'); continue
        base=out/f'flags_{s[-2:]}.csv'
        if args.mode=='analyze':
            fresh=[f for name in th['rules_on'] for f in engine.RULES[name](ctx)]
            old=read_csv(base)
            if any(checked(f) for f in old):
                if sorted(map(signature,old))!=sorted(map(signature,fresh)):p.error(f'{base.name} changed after review; preserve evidence')
                if previous is None or previous['inputs']!=current:p.error(f'{base.name} reviewed but provenance unavailable; manual reconciliation required')
                prior={signature(f):f for f in old}
                for f in fresh:f.update({k:prior[signature(f)][k] for k in ('checked','correct')})
            pending_writes.append((base,fresh));flags.extend(fresh)
        else:
            if not base.exists(): p.error(f'Missing {base.name}; run analyze first')
            rows=read_csv(base)
            if sorted(flag_id(f) for f in rows)!=previous['official'][base.name]:p.error('Official flags changed; analyze first')
            flags.extend(rows)
        if args.mode=='analyze':
            advanced.extend(acceleration(ctx,args.acceleration));advanced.extend(ground_support(ctx,args.ground_gap,read_pcd_xyz))
    if args.mode=='health': print('Track health CSVs generated in ket-qua/');return
    if args.mode=='analyze':
        old=read_csv(local/'advanced_flags.csv')
        if any(checked(f) for f in old):
            if sorted(map(signature,old))!=sorted(map(signature,advanced)):p.error('Experimental flags changed after review')
            prior={signature(f):f for f in old}
            for f in advanced:f.update({k:prior[signature(f)][k] for k in ('checked','correct')})
        for path,rows in pending_writes:csv_write(path,rows,FIELDS)
        csv_write(local/'advanced_flags.csv',advanced,FIELDS)
        atomic_text(prov,json.dumps(dict(dataset=str(args.data.resolve()),inputs=current,parameters=params,official={path.name:sorted(flag_id(f) for f in rows) for path,rows in pending_writes},advanced=sorted(flag_id(f) for f in advanced)),indent=2))
        # Camera metrics written below after event-based exclusion.
        (local/'analysis_parameters.json').write_text(json.dumps({'acceleration':args.acceleration,'ground_gap':args.ground_gap,'cusum_drift':args.cusum_drift,'cusum_alarm':args.cusum_alarm},indent=2))
    else:
        advanced=read_csv(local/'advanced_flags.csv')
        if sorted(flag_id(f) for f in advanced)!=previous['advanced']:p.error('Experimental flags changed; analyze first')
    events=group_events(flags+advanced)
    write_csv(local/'events.csv',events,EVENT_FIELDS)
    if args.mode=='analyze':
        for ctx in contexts.values():
            raw=camera_analysis(ctx,args.cusum_drift,args.cusum_alarm)
            filtered=filter_residuals(ctx,events)
            clean=camera_analysis({**ctx,'residuals':filtered},args.cusum_drift,args.cusum_alarm,min_parked=2)
            for before,after in zip(raw,clean):
                seq,cam=after['seq'],after['cam']
                related=[e for e in events if e['seq']==seq and e['cam']==cam and e['review_state']!='all_flags_rejected']
                fam={e['family'] for e in related}
                # Hypotheses, not decisions. A camera-level CUSUM alone is not a confirmed calibration fault.
                hypothesis='insufficient_or_no_flag'
                if {'calibration','time_sync'}<=fam: hypothesis='mixed_or_ambiguous'
                elif 'calibration' in fam: hypothesis='calibration_candidate'
                elif 'time_sync' in fam: hypothesis='time_sync_candidate'
                elif after['cusum_start'] is not None: hypothesis='unexplained_change_review'
                camera.append({**after,'raw_cusum_start':before['cusum_start'],'raw_cusum_alarm':before['cusum_alarm'],'excluded_residual_n':sum(r['cam']==cam for r in ctx['residuals'])-sum(r['cam']==cam for r in filtered),'hypothesis':hypothesis})
        write_csv(local/'camera_analysis.csv',camera,list(camera[0]))
    audit=read_csv(out/'audit_log.csv')
    plans,coverage,unrouted,existing=plan_events(events,contexts,audit,args.reserve,project_box,velo_to_cam)
    write_csv(local/'audit_plan.csv',plans,PLAN_FIELDS)
    write_csv(local/'event_coverage.csv',coverage,'event_id seq family proposed_opens previously_opened_candidates review_state'.split())
    write_csv(local/'unrouted_events.csv',unrouted,'event_id seq track_id reason'.split())
    write_csv(local/'reuse_candidates.csv',existing,'seq frame cam track_id event_ids reason'.split())
    if args.synthetic_expected:
        if args.data.name!='day27_fake_data' or args.synthetic_expected.name!='SYNTHETIC_EXPECTED.json': p.error('Benchmark is restricted to the named synthetic fixture, never course data')
        result=benchmark(events,json.loads(args.synthetic_expected.read_text()))
        (local/'synthetic_benchmark.json').write_text(json.dumps(result,indent=2))
        print(f"Synthetic benchmark: {result['matched_events']}/{result['expected_events']} expected events matched; {result['predicted_events']} predicted")
    print(f'{len(flags)} official flags, {len(advanced)} experimental flags, {len(events)} events, {len(plans)} proposed opens. See {local}. No images opened, no verdicts assigned.')

if __name__=='__main__': main()
