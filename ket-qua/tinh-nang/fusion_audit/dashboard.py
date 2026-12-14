#!/usr/bin/env python3
"""Loopback-only V4 dashboard. No image endpoints, no automatic verdicts."""
import argparse, json, secrets, subprocess, sys, webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit
from pipeline import ROOT, PRACTICE, CAMS, read_csv
from review import Review, load_flags, coverage, checked, manifest, flag_id, PENDING
from events import group_events

HERE = Path(__file__).resolve().parent

def snapshot(root=ROOT):
    r=Review(root); items=load_flags(root); opens=r.opens(); db=r.db()
    flags=[dict(f,id=k,source='official' if p.parent==r.out else 'experimental') for k,(p,f) in items.items()]
    ev=[{k:v for k,v in e.items() if k!='members'} for e in group_events([f for _,f in items.values()])]
    prov=r.local/'provenance.json'
    return dict(flags=flags,events=ev,opens=[dict(a,id=i) for i,a in enumerate(opens,1)],coverage=coverage([f for f in flags if f['source']=='official' and f['seq'] in PRACTICE]),qc=r.qc(),decisions=db['decisions'],misses=db['misses'],plan=read_csv(r.local/'audit_plan.csv'),camera=read_csv(r.local/'camera_analysis.csv'),health=[a for s in PRACTICE for a in read_csv(r.out/f'track_health_{s[-2:]}.csv')],unrouted=read_csv(r.local/'unrouted_events.csv'),locked=r.locked(),holdout=(r.out/'flags_holdout.csv').exists(),provenance=json.loads(prov.read_text())['dataset'] if prov.exists() else None,thresholds=(r.out/'thresholds.yaml').read_text() if (r.out/'thresholds.yaml').exists() else '',benchmark=json.loads((r.local/'synthetic_benchmark.json').read_text()) if (r.local/'synthetic_benchmark.json').exists() else None,stats={'official':sum(f['source']=='official' for f in flags),'experimental':sum(f['source']=='experimental' for f in flags),'reviewed':sum(checked(f) for f in flags),'pending':sum(a['finding']==PENDING for a in opens),'used':len(opens)})

def action_args(action, p):
    def s(k):
        v=p[k]
        if not isinstance(v,str) or len(v)>4000 or '\x00' in v: raise ValueError('Invalid field: '+k)
        return v
    def n(k):
        v=p[k]
        if isinstance(v,bool) or not isinstance(v,int): raise ValueError('Integer required: '+k)
        return str(v)
    if action=='open':return ['open',s('seq'),n('frame'),s('cam'),s('track'),'--reviewer='+s('reviewer'),'--reason='+s('reason'),'--reserve='+n('reserve')]
    if action=='finish':return ['finish',n('id'),'--finding='+s('finding')]
    if action=='confirm':return ['confirm',s('flag'),n('id'),s('result'),'--note='+s('note')]
    if action=='miss':return ['miss',s('seq'),s('cam'),s('track'),n('lo'),n('hi'),s('family'),n('id'),'--note='+s('note')]
    if action=='decide':
        ids=p.get('opens',[])
        if not isinstance(ids,list) or len(ids)>30 or any(type(i)!=int for i in ids):raise ValueError('Invalid evidence IDs')
        return ['decide',s('seq'),s('cam'),s('verdict'),'--cause='+s('cause'),'--sync='+s('sync'),'--condition='+s('condition'),'--opens',*map(str,ids)]
    if action in ('status','lock-check','export-qc6'):return [action]
    raise ValueError('Unknown action')

def verify_workspace(root,data):
    r=Review(root); prov=r.local/'provenance.json'
    if not prov.exists():raise ValueError('Chạy Analyze trước khi xác minh.')
    m=json.loads(prov.read_text()); cur=manifest(root,data,r.out/'thresholds.yaml')
    if cur!=m['inputs']:raise ValueError('Dữ liệu/ngưỡng/engine đã thay đổi; dừng review và đối chiếu provenance.')
    for name,ids in m['official'].items():
        if sorted(flag_id(f) for f in read_csv(r.out/name))!=ids:raise ValueError('Cờ chính thức thay đổi: '+name)
    if sorted(flag_id(f) for f in read_csv(r.local/'advanced_flags.csv'))!=m['advanced']:raise ValueError('Cờ thử nghiệm thay đổi.')

def make_server(root=ROOT,port=8765,synthetic=False):
    root=Path(root).resolve(); data=root/('day27_fake_data' if synthetic else 'data'); token=secrets.token_urlsafe(32)
    r=Review(root); extension=root/'ket-qua/tinh-nang/fusion_audit'
    if not synthetic and (root/'SYNTHETIC_EXPECTED.json').exists():raise ValueError('Workspace có marker fake; chạy --synthetic hoặc dùng repo thật riêng.')
    prov=r.local/'provenance.json'
    if prov.exists() and Path(json.loads(prov.read_text())['dataset']).resolve()!=data.resolve():raise ValueError('Workspace đã phân tích dataset khác. Dùng checkout riêng; không trộn fake và thật.')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,format,*args):pass
        def send(self,status,body,typ='application/json; charset=utf-8'):
            raw=body if isinstance(body,bytes) else json.dumps(body,ensure_ascii=False).encode()
            self.send_response(status);self.send_header('Content-Type',typ);self.send_header('Content-Length',str(len(raw)));self.send_header('Cache-Control','no-store');self.send_header('X-Content-Type-Options','nosniff');self.send_header('X-Frame-Options','DENY');self.send_header('Referrer-Policy','no-referrer');self.end_headers();self.wfile.write(raw)
        def allowed(self):return self.headers.get('Host') in (f'127.0.0.1:{self.server.server_port}',f'localhost:{self.server.server_port}')
        def do_GET(self):
            if not self.allowed():return self.send(403,{'error':'Localhost only'})
            path=urlsplit(self.path).path
            try:
                if path=='/':return self.send(200,(HERE/'dashboard.html').read_text().replace('__CSRF_TOKEN__',token).encode(),'text/html; charset=utf-8')
                if path=='/api/state':return self.send(200,dict(snapshot(root),synthetic=synthetic,dataset=str(data)))
                return self.send(404,{'error':'Not found'})
            except Exception as e:return self.send(500,{'error':str(e)})
        def do_POST(self):
            if not self.allowed() or self.headers.get('X-Audit-Token')!=token or self.headers.get('Origin')!=f'http://{self.headers.get("Host")}':return self.send(403,{'error':'Invalid local session'})
            if self.path!='/api/action':return self.send(404,{'error':'Not found'})
            try:
                size=int(self.headers.get('Content-Length','0'))
                if not 0<size<=65536:raise ValueError('Invalid request size')
                p=json.loads(self.rfile.read(size)); action=p.pop('action')
                if action in ('validate','health','analyze','plan'):
                    if action=='health' and r.locked():raise ValueError('Practice locked')
                    cmd=[str(extension/'pipeline.py'),action,'--data',str(data)]
                    if action=='analyze' and synthetic:cmd+=['--synthetic-expected',str(root/'SYNTHETIC_EXPECTED.json')]
                    if action in ('analyze','plan'):
                        reserve=p.get('reserve',6)
                        if type(reserve)!=int or not 0<=reserve<=30:raise ValueError('Invalid reserve')
                        cmd+=['--reserve',str(reserve)]
                        if action=='plan':
                            params=json.loads((r.local/'provenance.json').read_text())['parameters']
                            for k,v in params.items():cmd+=['--'+k.replace('_','-'),str(v)]
                else:
                    if synthetic and action in ('lock-check','export-qc6'):raise ValueError('Official action blocked in synthetic workspace')
                    if action!='status':verify_workspace(root,data)
                    cmd=[str(extension/'review.py'),*action_args(action,p)]
                # Single HTTPServer serializes commands. CLI subprocess uses V3 review lock.
                run=subprocess.run([sys.executable,*cmd],cwd=root,capture_output=True,text=True,timeout=180)
                output=(run.stdout+'\n'+run.stderr).strip()
                self.send(200 if run.returncode==0 else 400,{'output':output,'ok':run.returncode==0})
            except (ValueError,KeyError,TypeError,OSError,subprocess.TimeoutExpired) as e:self.send(400,{'error':str(e)})
    return HTTPServer(('127.0.0.1',port),Handler)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port',type=int,default=8765);p.add_argument('--synthetic',action='store_true');p.add_argument('--no-browser',action='store_true');a=p.parse_args()
    server=make_server(ROOT,a.port,a.synthetic); url=f'http://127.0.0.1:{server.server_port}'
    print('Fusion Audit V4:',url,'(synthetic)' if a.synthetic else '(practice)',flush=True)
    if not a.no_browser:webbrowser.open(url)
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
if __name__=='__main__':main()
