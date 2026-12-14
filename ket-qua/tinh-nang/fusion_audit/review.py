#!/usr/bin/env python3
"""V3: single-operator, evidence-linked manual review and conservative QC6 drafts."""
import argparse, csv, hashlib, json, os, subprocess, sys, tempfile
from collections import Counter
from pathlib import Path
from pipeline import ROOT, PRACTICE, CAMS, FIELDS, AUDIT, read_csv
from events import FAMILY, CAUSE, group_events

RULES=('calib_step','moving_only','size_plausible','size_drift','implied_speed','no_support')
QC='seq cam calib_step_frame sync_signature flags_confirmed flags_false main_root_cause verdict condition'.split()
PENDING='PENDING: image review not completed'

def atomic_text(path,text):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False,encoding='utf-8',newline='') as h:
        h.write(text); name=h.name
    os.replace(name,path)

def csv_write(path,rows,fields):
    import io
    s=io.StringIO(newline=''); w=csv.DictWriter(s,fieldnames=fields,extrasaction='ignore');w.writeheader();w.writerows(rows);atomic_text(path,s.getvalue())

def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def signature(row): return tuple(str(row.get(k,'')) for k in FIELDS[:-2])
def flag_id(row): return 'F'+hashlib.sha256(json.dumps(signature(row),ensure_ascii=False).encode()).hexdigest()[:16]
def rule_key(rule): return 'size_drift' if rule=='yaw_flip' else rule

def data_fingerprint(data):
    # Numeric inputs only; never read camera images or sequence 05 here.
    files=[]
    for seq in PRACTICE:
        p=data/seq
        files.extend(p/n for n in ('labels.json','calib_log.json','detections_2d.json'))
        files.extend(p/'lidar'/f'{i:06d}.pcd' for i in range(20))
    return {str(p.relative_to(data)):digest(p) for p in files}

def manifest(root,data,thresholds):
    return dict(dataset=str(data.resolve()),inputs=data_fingerprint(data),thresholds=digest(thresholds),engine={n:digest(root/'scripts'/n) for n in ('fusion_checks_l2.py','day27_geometry.py')})

def checked(row): return row.get('checked')=='yes' and row.get('correct') in ('yes','no')
def coverage(flags):
    groups={r:[] for r in RULES}
    for f in flags: groups.setdefault(rule_key(f['rule']),[]).append(f)
    result=[]
    for r,fs in groups.items():
        n=sum(checked(f) for f in fs); yes=sum(checked(f) and f['correct']=='yes' for f in fs); needed=min(3,len(fs))
        result.append(dict(rule=r,flags=len(fs),reviewed=n,correct=yes,false=n-yes,required=needed,remaining=max(0,needed-n),precision=f'{yes}/{n}' if n else 'N/A'))
    return result

def scope_match(flag,a):
    return (flag['seq']==a['seq'] and int(flag['frame_from'])<=int(a['frame'])<=int(flag['frame_to']) and (not flag['cam'] or flag['cam']==a['cam']) and (not flag['track_id'] or flag['track_id']==a['track_id']))

def validate_open(rows,seq,frame,cam,tid,reserve=6):
    if not 0<=reserve<=30 or seq not in (*PRACTICE,'sequence_05') or cam not in CAMS or not 0<=int(frame)<20 or not tid.strip(): raise ValueError('Invalid sequence/frame/camera/track')
    key=(seq,int(frame),cam)
    if any((r['seq'],int(r['frame']),r['cam'])==key for r in rows): raise ValueError('Image already logged; reuse its open ID without another charge')
    if len(rows)>=30 or sum(r['seq']==seq for r in rows)>=10 or sum((r['seq'],r['track_id'])==(seq,tid) for r in rows)>=3: raise ValueError('Audit budget exhausted')
    if seq in PRACTICE and len(rows)>=30-reserve: raise ValueError('Practice reserve reached; change reserve explicitly if authorized')

def load_flags(root,advanced=True):
    paths=[root/'ket-qua'/f'flags_{i:02}.csv' for i in range(1,5)]
    hold=root/'ket-qua/flags_holdout.csv'
    if hold.exists(): paths.append(hold)
    if advanced: paths.append(root/'local/day27_analysis/advanced_flags.csv')
    out={}
    for p in paths:
        for row in read_csv(p):
            fid=flag_id(row)
            if fid in out: raise ValueError(f'Duplicate flag identity: {fid}')
            out[fid]=(p,row)
    return out

class Review:
    def __init__(self,root=ROOT):
        self.root=Path(root);self.out=self.root/'ket-qua';self.local=self.root/'local/day27_analysis'; self.audit=self.out/'audit_log.csv';self.state=self.local/'review_state.json'
    def db(self): return json.loads(self.state.read_text()) if self.state.exists() else {'links':{},'decisions':{},'misses':{}}
    def save(self,d): atomic_text(self.state,json.dumps(d,ensure_ascii=False,indent=2)+'\n')
    def opens(self): return read_csv(self.audit)
    def add_open(self,seq,frame,cam,tid,reviewer,reason,reserve=6):
        if not reviewer.strip() or not reason.strip(): raise ValueError('Reviewer and reason required')
        if seq=='sequence_05' and not (self.out/'flags_holdout.csv').is_file(): raise ValueError('Holdout not run')
        if seq in PRACTICE and self.locked(): raise ValueError('Practice locked; do not change its audit')
        rows=self.opens();validate_open(rows,seq,frame,cam,tid,reserve)
        rows.append(dict(seq=seq,frame=str(frame),cam=cam,track_id=tid,reviewer=reviewer,reason=reason,finding=PENDING));csv_write(self.audit,rows,AUDIT);return len(rows)
    def locked(self):
        return subprocess.run(['git','rev-parse','--verify','refs/tags/lock-d27'],cwd=self.root,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL).returncode==0
    def finish(self,index,finding):
        rows=self.opens();a=get_open(rows,index)
        if a['seq'] in PRACTICE and self.locked(): raise ValueError('Practice locked')
        if not finding.strip() or finding==PENDING: raise ValueError('Actual finding required')
        if a['finding']!=PENDING: raise ValueError('Open already completed; do not silently overwrite evidence')
        a['finding']=finding;csv_write(self.audit,rows,AUDIT)
    def confirm(self,fid,index,result,note):
        items=load_flags(self.root)
        if fid not in items: raise ValueError('Unknown flag ID; run flags')
        p,f=items[fid];a=get_open(self.opens(),index)
        if f['seq'] in PRACTICE and self.locked(): raise ValueError('Practice locked')
        if not scope_match(f,a): raise ValueError('Evidence does not match flag scope/interval')
        if a['finding']==PENDING or not a['finding'].strip() or not note.strip() or result not in ('yes','no'): raise ValueError('Finish actual image review first; explicit result and note required')
        if checked(f): raise ValueError('Flag already reviewed; do not silently overwrite')
        db=self.db();db['links'][fid]=dict(open_id=index,result=result,note=note,audit=dict(a),flag=list(signature(f)))
        # Save evidence first; a failure writing CSV leaves flag unconfirmed, never falsely confirmed.
        self.save(db);rows=read_csv(p)
        for r in rows:
            if flag_id(r)==fid:r.update(checked='yes',correct=result)
        csv_write(p,rows,FIELDS)
    def miss(self,seq,cam,tid,lo,hi,family,index,note):
        if seq not in PRACTICE or self.locked(): raise ValueError('Record practice misses before lock only')
        if family not in CAUSE:raise ValueError('Unknown fault family')
        a=get_open(self.opens(),index)
        if not (0<=lo<=hi<20 and a['seq']==seq and a['cam']==cam and a['track_id']==tid and lo<=int(a['frame'])<=hi and a['finding']!=PENDING and note.strip()): raise ValueError('Missing matching completed evidence')
        for _,f in load_flags(self.root).values():
            if f['seq']==seq and FAMILY.get(f['rule'],f['rule'])==family and (not f['cam'] or f['cam']==cam) and (not f['track_id'] or f['track_id']==tid) and max(lo,int(f['frame_from']))<=min(hi,int(f['frame_to'])): raise ValueError('Overlapping existing flag; review that flag instead of counting a miss')
        db=self.db()
        for m in db['misses'].values():
            if (seq,cam,tid,family)==(m['seq'],m['cam'],m['track_id'],m['family']) and max(lo,m['lo'])<=min(hi,m['hi']): raise ValueError('Overlapping miss already recorded')
        key=f'M{len(db["misses"])+1:03}';db['misses'][key]=dict(seq=seq,cam=cam,track_id=tid,lo=lo,hi=hi,family=family,open_id=index,note=note);self.save(db)
    def decision(self,seq,cam,verdict,cause,sync,indices,condition):
        if seq not in (*PRACTICE,'sequence_05') or cam not in CAMS: raise ValueError('Invalid scope')
        if seq=='sequence_05' and not (self.out/'flags_holdout.csv').exists(): raise ValueError('Holdout not run')
        if verdict not in ('Release','Hold','Rework') or sync not in ('co','khong','chua_kiem'): raise ValueError('Invalid decision')
        if verdict!='Release' and not condition.strip(): raise ValueError('Hold/Rework needs condition')
        if verdict=='Rework' or (verdict=='Hold' and sync!='chua_kiem'):
            if cause not in ('LBL','MDL','SNS','PRC'):raise ValueError('Explicit root cause required')
        elif cause not in ('','chua_kiem','LBL','MDL','SNS','PRC'):raise ValueError('Invalid cause')
        rows=self.opens(); refs=[get_open(rows,i) for i in indices]
        if any(a['seq']!=seq or a['cam']!=cam or a['finding']==PENDING or not a['finding'].strip() for a in refs):raise ValueError('Decision evidence must be completed and match camera')
        related=[f for _,f in load_flags(self.root).values() if f['seq']==seq and f['cam'] in ('',cam)]
        if verdict=='Release' and any(m['seq']==seq and m['cam']==cam for m in self.db()['misses'].values()):raise ValueError('Confirmed missed fault; cannot Release')
        if verdict=='Release' and (not refs or sync!='khong' or any(not checked(f) or f['correct']=='yes' for f in related)):raise ValueError('Release requires completed camera evidence, no sync signature and all potentially relevant flags rejected; otherwise Hold')
        if verdict=='Rework' and (not refs or not (any(checked(f) and f['correct']=='yes' and any(scope_match(f,a) for a in refs) for f in related) or any(m['seq']==seq and m['cam']==cam and m['open_id'] in indices for m in self.db()['misses'].values()))):raise ValueError('Rework requires a confirmed relevant flag plus camera evidence')
        db=self.db();db['decisions'][seq+'/'+cam]=dict(verdict=verdict,main_root_cause=cause,sync_signature=sync,condition=condition,open_ids=indices);self.save(db)
    def qc(self):
        db=self.db();items=load_flags(self.root); rows=[]
        for s in (*PRACTICE,'sequence_05'):
            for cam in CAMS:
                # Counts use camera-specific flags only; camera-less track flags must not be triplicated.
                fs=[f for _,f in items.values() if f['seq']==s and f['cam']==cam]
                d=db['decisions'].get(s+'/'+cam,dict(verdict='Hold',main_root_cause='',sync_signature='chua_kiem',condition='Chưa có quyết định xác minh của người kiểm định; kiểm tra bằng chứng và các cờ liên quan.'))
                # Recheck release if new unresolved flags were added since decision.
                if d['verdict']=='Release' and (any(f['seq']==s and f['cam'] in ('',cam) and (not checked(f) or f['correct']=='yes') for _,f in items.values()) or any(m['seq']==s and m['cam']==cam for m in db['misses'].values())):d=dict(verdict='Hold',main_root_cause='',sync_signature='chua_kiem',condition='Có cờ liên quan chưa được giải quyết; xác minh lại.')
                cal=[int(f['frame_from']) for f in fs if f['rule']=='calib_step' and checked(f) and f['correct']=='yes']
                rows.append(dict(seq=s,cam=cam,calib_step_frame=min(cal) if cal else '',flags_confirmed=sum(checked(f) and f['correct']=='yes' for f in fs),flags_false=sum(checked(f) and f['correct']=='no' for f in fs),**{k:d[k] for k in ('verdict','main_root_cause','sync_signature','condition')}))
        return rows
    def report(self):
        items=load_flags(self.root); base=[f for p,f in items.values() if p.parent==self.out and f['seq'] in PRACTICE]; cov=coverage(base);db=self.db()
        confirmed=sum(any(checked(f) and f['correct']=='yes' for f in e['members']) for e in group_events([f for _,f in items.values() if f['seq'] in PRACTICE]))
        miss=len(db['misses']); total=confirmed+miss
        lines=['# V3 review draft (human evidence only)','','| Rule | Flags | Reviewed | Correct | False | Required | Remaining | Precision |','|---|---:|---:|---:|---:|---:|---:|---|']
        lines += [f"| {r['rule']} | {r['flags']} | {r['reviewed']} | {r['correct']} | {r['false']} | {r['required']} | {r['remaining']} | {r['precision']} |" for r in cov]
        lines += ['',f'Actual logged opens: {len(self.opens())}/30; pending: {sum(a["finding"]==PENDING for a in self.opens())}.',f'Observed confirmed event recall estimate: {confirmed}/{total}' if total else 'Observed recall: N/A (no confirmed event denominator).','Not dataset recall: misses outside reviewed samples are unknown. Yaw_flip counted under registered size_drift rule.','Camera-less track flags are not counted three times in QC6; document their scope separately.','Manually complete clean-sequence reasoning, parked/moving evidence, root-cause and conditions in official report.']
        atomic_text(self.local/'review_report.md','\n'.join(lines)+'\n');csv_write(self.local/'rule_coverage.csv',cov,list(cov[0]));csv_write(self.local/'qc6_draft.csv',self.qc(),QC)
        return cov

def get_open(rows,index):
    if not 1<=index<=len(rows):raise ValueError('Unknown open ID')
    return rows[index-1]

def gate(root,require_tag=False):
    r=Review(root);out=r.out;local=r.local
    m=json.loads((local/'provenance.json').read_text());data=Path(m['dataset']);th=out/'thresholds.yaml'
    if data.resolve()!=(root/'data').resolve():raise ValueError('Official lock/holdout requires real data/ directory, never synthetic workspace')
    if (root/'SYNTHETIC_EXPECTED.json').exists():raise ValueError('Synthetic fixture marker present')
    if manifest(root,data,th)!=m['inputs']:raise ValueError('Data, thresholds or engine changed; rerun analyze before review')
    import yaml
    cfg=yaml.safe_load(th.read_text())
    if cfg.get('calib_deg')!=0.5 or not set(RULES)<=set(cfg.get('rules_on',RULES)):raise ValueError('Keep all six official rules and calib_deg=0.5')
    for i in range(1,5):
        name=f'flags_{i:02}.csv';rows=read_csv(out/name)
        if sorted(flag_id(f) for f in rows)!=m['official'][name]:raise ValueError(f'Flag identity changed: {name}')
    flags=[f for p,f in load_flags(root,False).values() if f['seq'] in PRACTICE]
    if any(x['remaining'] for x in coverage(flags)):raise ValueError('Rubric review minimum not met; see status')
    opens=r.opens()
    if any(a['finding']==PENDING or not a['finding'].strip() for a in opens):raise ValueError('Incomplete audit findings')
    # Every checked practice flag needs an explicit matching linked completed opening.
    db=r.db()
    for f in flags:
        if checked(f):
            link=db['links'].get(flag_id(f));
            if not link or link['result']!=f['correct'] or link['audit']!=get_open(opens,link['open_id']) or not scope_match(f,link['audit']):raise ValueError('Unlinked or changed review evidence: '+flag_id(f))
    subprocess.run([sys.executable,'-m','labkit','--checkpoint','flags'],cwd=root,check=True)
    if require_tag:
        for name in ['TEAM.md','ket-qua/thresholds.yaml','ket-qua/check_report.md',*(f'ket-qua/flags_{i:02}.csv' for i in range(1,5)),*(f'ket-qua/track_health_{i:02}.csv' for i in range(1,5))]:
            b=subprocess.check_output(['git','show',f'lock-d27:{name}'],cwd=root)
            if b!=(root/name).read_bytes():raise ValueError('Working file differs from lock-d27: '+name)
        old=subprocess.check_output(['git','show','lock-d27:ket-qua/audit_log.csv'],cwd=root).decode('utf-8-sig')
        import io
        locked_rows=list(csv.DictReader(io.StringIO(old)))
        if opens[:len(locked_rows)]!=locked_rows:raise ValueError('Locked practice audit changed')
    return m

def holdout(root):
    gate(root,True);r=Review(root);p=r.out/'flags_holdout.csv'; marker=root/'local/day27_holdout_attempt.json'
    if p.exists() or marker.exists():raise ValueError('Holdout already attempted; stop and ask coach if recovery is needed')
    seq=root/'data/sequence_05'
    if not seq.is_dir() or (root/'data/coach').exists() or (seq/'coach').exists():raise ValueError('Holdout missing or coach folder found')
    marker.parent.mkdir(parents=True,exist_ok=True)
    with marker.open('x') as h:json.dump({'state':'attempted','tag':subprocess.check_output(['git','rev-parse','lock-d27'],cwd=root,text=True).strip()},h)
    subprocess.run([sys.executable,str(root/'scripts/fusion_checks_l2.py'),'--seq',str(seq),'--thresholds',str(r.out/'thresholds.yaml'),'--out',str(p)],cwd=root,check=True)
    subprocess.run([sys.executable,'-m','labkit','--checkpoint','holdout'],cwd=root,check=True)
    print('Official holdout executed once; verify flags manually with remaining budget.')

def main():
    parser=argparse.ArgumentParser(description=__doc__);s=parser.add_subparsers(dest='cmd',required=True)
    for c in ('flags','opens','status','lock-check','holdout','export-qc6'):s.add_parser(c)
    p=s.add_parser('open');p.add_argument('seq');p.add_argument('frame',type=int);p.add_argument('cam');p.add_argument('track');p.add_argument('--reviewer',required=True);p.add_argument('--reason',required=True);p.add_argument('--reserve',type=int,default=6)
    p=s.add_parser('finish');p.add_argument('open_id',type=int);p.add_argument('--finding',required=True)
    p=s.add_parser('confirm');p.add_argument('flag_id');p.add_argument('open_id',type=int);p.add_argument('result',choices=['yes','no']);p.add_argument('--note',required=True)
    p=s.add_parser('miss');p.add_argument('seq');p.add_argument('cam');p.add_argument('track');p.add_argument('lo',type=int);p.add_argument('hi',type=int);p.add_argument('family');p.add_argument('open_id',type=int);p.add_argument('--note',required=True)
    p=s.add_parser('decide');p.add_argument('seq');p.add_argument('cam');p.add_argument('verdict',choices=['Release','Hold','Rework']);p.add_argument('--cause',default='');p.add_argument('--sync',choices=['co','khong','chua_kiem'],default='chua_kiem');p.add_argument('--opens',type=int,nargs='*',default=[]);p.add_argument('--condition',default='')
    a=parser.parse_args();r=Review();r.local.mkdir(parents=True,exist_ok=True)
    import fcntl
    with (r.local/'review.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:
            if a.cmd=='flags':
                for fid,(p,f) in load_flags(ROOT).items():print(fid,p.name,f['seq'],f['rule'],f['cam'] or '-',f['track_id'] or '-',f['frame_from']+'..'+f['frame_to'],f['correct'] or 'unreviewed')
            elif a.cmd=='opens':
                for i,row in enumerate(r.opens(),1):print(i,json.dumps(row,ensure_ascii=False))
            elif a.cmd=='open':
                if not 0<=a.reserve<=30:raise ValueError('reserve must be 0..30')
                print('Logged open ID:',r.add_open(a.seq,a.frame,a.cam,a.track,a.reviewer,a.reason,a.reserve),'; now inspect actual CVAT image and finish')
            elif a.cmd=='finish':r.finish(a.open_id,a.finding)
            elif a.cmd=='confirm':r.confirm(a.flag_id,a.open_id,a.result,a.note)
            elif a.cmd=='miss':r.miss(a.seq,a.cam,a.track,a.lo,a.hi,a.family,a.open_id,a.note)
            elif a.cmd=='decide':r.decision(a.seq,a.cam,a.verdict,a.cause,a.sync,a.opens,a.condition)
            elif a.cmd=='status':
                for row in r.report():print(row['rule'],f"reviewed {row['reviewed']}/{row['flags']}; required {row['required']}; remaining {row['remaining']}; precision {row['precision']}")
                print(f'Actual logged opens: {len(r.opens())}/30. Draft QC6 and report: {r.local}')
            elif a.cmd=='lock-check':gate(ROOT);print('Local gate passed; inspect report, then commit/tag/push using official instructions. No tag created.')
            elif a.cmd=='holdout':holdout(ROOT)
            elif a.cmd=='export-qc6':
                if not (r.out/'flags_holdout.csv').exists():raise ValueError('Finish official holdout before exporting QC6')
                if len(r.db()['decisions'])!=15:raise ValueError('Human must explicitly decide all 15 camera × sequence rows; Hold allowed')
                gate(ROOT,True)
                p=r.out/'qc6.csv'
                if p.exists():raise ValueError('qc6.csv exists; preserve it, use draft or back up manually')
                csv_write(p,r.qc(),QC);print('QC6 exported; review camera-less flags and smallest affected scope in decision.md')
        except (ValueError,OSError,KeyError,subprocess.CalledProcessError) as e:parser.exit(1,f'ERROR: {e}\n')
if __name__=='__main__':main()
