"""V2 event consolidation and constrained, event-first audit planning."""
from collections import Counter, defaultdict
import math
import numpy as np

FAMILY = {'calib_step':'calibration','moving_only':'time_sync','size_plausible':'size_drift','size_drift':'size_drift','yaw_flip':'yaw_flip','implied_speed':'teleport','acceleration':'teleport','no_support':'ghost','ground_support':'floating'}
CAUSE = {'calibration':'SNS','time_sync':'SNS/PRC','size_drift':'LBL','yaw_flip':'LBL','teleport':'LBL','ghost':'LBL/MDL','floating':'LBL'}
EVENT_FIELDS = 'event_id seq family cam track_id frame_from frame_to raw_flags rules cause_candidate review_state'.split()
PLAN_FIELDS = 'rank seq frame cam track_id reason residual_px event_ids evidence priority'.split()

def group_events(flags):
    groups=defaultdict(list)
    for f in flags:
        key=(f['seq'],FAMILY.get(f['rule'],f['rule']),f.get('cam',''),str(f.get('track_id','')))
        groups[key].append(f)
    events=[]
    for (seq,family,cam,tid), fs in sorted(groups.items()):
        chunks=[]
        for f in sorted(fs,key=lambda r:(int(r['frame_from']),int(r['frame_to']))):
            lo,hi=int(f['frame_from']),int(f['frame_to'])
            if chunks and lo<=chunks[-1][1]+1:
                chunks[-1][1]=max(hi,chunks[-1][1]);chunks[-1][2].append(f)
            else: chunks.append([lo,hi,[f]])
        for lo,hi,rows in chunks:
            status='unreviewed'
            if all(f.get('checked')=='yes' and f.get('correct')=='yes' for f in rows): status='all_flags_confirmed'
            elif all(f.get('checked')=='yes' and f.get('correct')=='no' for f in rows): status='all_flags_rejected'
            elif any(f.get('checked')=='yes' for f in rows): status='partial_review'
            events.append(dict(event_id=f'E{len(events)+1:03d}',seq=seq,family=family,cam=cam,track_id=tid,frame_from=lo,frame_to=hi,raw_flags=len(rows),rules=';'.join(sorted({f['rule'] for f in rows})),cause_candidate=CAUSE.get(family,'unknown'),review_state=status, members=rows))
    return events

def filter_residuals(ctx,events):
    excluded=defaultdict(list)
    for e in events:
        if e['seq']==ctx['seq'] and e['track_id'] and e['family'] not in ('calibration','time_sync') and e['review_state']!='all_flags_rejected':
            excluded[e['track_id']].append((e['frame_from'],e['frame_to']))
    return [r for r in ctx['residuals'] if not any(a<=r['frame']<=b for a,b in excluded[str(r['track_id'])])]

def visible_unmatched(ctx,tid,lo,hi,cam,project_box,velo_to_cam):
    if not project_box or not velo_to_cam or 'calib' not in ctx: return
    c=ctx['calib']; size=c['image_size']
    for key,track in ctx.get('tracks',{}).items():
        if str(key)!=tid: continue
        for row in track:
            frame=row['frame']
            if not lo<=frame<=hi: continue
            for camera,mounts in c['cam_to_velo_by_frame'].items():
                if cam and camera!=cam: continue
                box=project_box(row,c['intrinsic'][camera],velo_to_cam(mounts[frame]),size)
                if box is None: continue
                # Require a visible intersection, not a fabricated detection.
                if min(box[2],size[0])-max(box[0],0)<=0 or min(box[3],size[1])-max(box[1],0)<=0: continue
                yield dict(frame=frame,cam=camera,track_id=key,px=None,moving=False)

def plan_events(events,contexts,audit,reserve=6,project_box=None,velo_to_cam=None):
    if not 0<=reserve<=30: raise ValueError('reserve must be 0..30')
    used={(r['seq'],int(r['frame']),r['cam']) for r in audit}; seq_count=Counter(r['seq'] for r in audit); track_count=Counter((r['seq'],str(r['track_id'])) for r in audit)
    candidates={}; byid={e['event_id']:e for e in events}; no_candidate=[]
    for e in events:
        if e['review_state'] in ('all_flags_rejected','all_flags_confirmed') or e['seq'] not in contexts: continue
        ctx=contexts[e['seq']];lo,hi=e['frame_from'],e['frame_to'];tid,cam=e['track_id'],e['cam']
        rs=[r for r in ctx['residuals'] if lo<=r['frame']<=hi and (not tid or str(r['track_id'])==tid) and (not cam or r['cam']==cam)]
        if tid:
            matched={(r['frame'],r['cam'],str(r['track_id'])) for r in rs}
            rs += [r for r in visible_unmatched(ctx,tid,lo,hi,cam,project_box,velo_to_cam) if (r['frame'],r['cam'],str(r['track_id'])) not in matched]
        if not rs: no_candidate.append(dict(event_id=e['event_id'],seq=e['seq'],track_id=tid,reason='No visible candidate; inspect LiDAR/metadata manually; do not invent an image open'))
        for r in rs:
            k=(e['seq'],int(r['frame']),r['cam'],str(r['track_id']))
            v=candidates.setdefault(k,dict(ids=set(),roles=set(),residual=None))
            v['ids'].add(e['event_id']);v['roles'].add((e['event_id'],'moving' if r.get('moving') else 'parked'))
            if r['px'] is not None: v['residual']=max(v['residual'] or 0.,float(r['px']))
    # Existing image openings may be reused without another budget charge, but are not assumed confirmed.
    existing=[];covered=Counter();roles=set(); member_covered=set();
    for k,v in candidates.items():
        if k[:3] in used: existing.append(dict(seq=k[0],frame=k[1],cam=k[2],track_id=k[3],event_ids=';'.join(sorted(v['ids'])),reason='Previously opened image; review again without new opening'))
    # Track already selected raw flags for rubric sampling (not actual verified counts).
    def members(k,v):
        return {(eid,i) for eid in v['ids'] for i,f in enumerate(byid[eid]['members']) if f.get('checked')!='yes' and int(f['frame_from'])<=k[1]<=int(f['frame_to'])}
    plan=[]; remaining=max(0,30-reserve-len(audit))
    while len(plan)<remaining:
        valid=[(k,v) for k,v in candidates.items() if k[:3] not in used and seq_count[k[0]]<10 and track_count[(k[0],k[3])]<3]
        if not valid: break
        def score(item):
            k,v=item; new=sum(covered[e]==0 for e in v['ids']); fresh=len(members(k,v)-member_covered)
            diversity=sum(1 for r in v['roles']-roles if byid[r[0]]['family'] in ('calibration','time_sync'))
            center=sum(abs(k[1]-(byid[e]['frame_from']+byid[e]['frame_to'])/2) for e in v['ids'])
            return (new,fresh,diversity,sum(1/(1+covered[e]) for e in v['ids']),min((v['residual'] or 0)/10,3),-center,k)
        k,v=max(valid,key=score); new=any(covered[e]==0 for e in v['ids']); fresh=bool(members(k,v)-member_covered); diversity=any(byid[r[0]]['family'] in ('calibration','time_sync') for r in v['roles']-roles)
        # Stop once all possible new events, raw flags and camera witnesses are covered.
        if not (new or fresh or diversity): break
        used.add(k[:3]);seq_count[k[0]]+=1;track_count[(k[0],k[3])]+=1;covered.update(v['ids']);roles.update(v['roles']);member_covered.update(members(k,v))
        plan.append(dict(rank=len(plan)+1,seq=k[0],frame=k[1],cam=k[2],track_id=k[3],reason=';'.join(sorted({rule for e in v['ids'] for rule in byid[e]['rules'].split(';')})),residual_px=None if v['residual'] is None else round(v['residual'],2),event_ids=';'.join(sorted(v['ids'])),evidence='projection_without_matched_detection' if v['residual'] is None else 'matched_residual',priority='event_coverage' if new else 'additional_witness'))
    coverage=[dict(event_id=e['event_id'],seq=e['seq'],family=e['family'],proposed_opens=covered[e['event_id']],previously_opened_candidates=sum(e['event_id'] in r['event_ids'].split(';') for r in existing),review_state=e['review_state']) for e in events]
    return plan,coverage,no_candidate,existing

def benchmark(events,truth):
    """One-to-one event matching for explicitly synthetic ground truth; never course recall."""
    faults=[x for x in truth if x['fault']!='clean']; pairs=[]
    for i,t in enumerate(faults):
        for j,e in enumerate(events):
            if (e['seq'],e['family'],e['cam'],e['track_id'])!=(t['sequence'],t['fault'],t.get('camera',''),t.get('track','')):continue
            a,b=t['frames'];c,d=e['frame_from'],e['frame_to'];intersection=max(0,min(b,d)-max(a,c)+1)
            if intersection: pairs.append((intersection/(max(b,d)-min(a,c)+1),i,j))
    used_t=set();used_e=set();matches=[]
    for iou,i,j in sorted(pairs,reverse=True):
        if i in used_t or j in used_e:continue
        used_t.add(i);used_e.add(j);matches.append(dict(event_id=events[j]['event_id'],fault=faults[i]['fault'],interval_iou=round(iou,4),onset_error_frames=events[j]['frame_from']-faults[i]['frames'][0]))
    tp=len(matches);return dict(synthetic_only=True,matched_events=tp,expected_events=len(faults),predicted_events=len(events),precision=tp/len(events) if events else None,recall=tp/len(faults) if faults else None,matches=matches,missed=[faults[i] for i in range(len(faults)) if i not in used_t],unmatched_events=[events[j]['event_id'] for j in range(len(events)) if j not in used_e],matching='same sequence/family/camera/track and overlapping interval; interval IoU separately reported')
