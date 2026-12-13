import json, socket, threading
import time as timer
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .service import *
counts=Counter(); lock=threading.Lock(); plan_seconds=0.0
class Handler(BaseHTTPRequestHandler):
    def send(self,code,body,ctype='application/json'):
        raw=(json.dumps(body,ensure_ascii=False,default=str) if ctype=='application/json' else body).encode()
        self.send_response(code); self.send_header('Content-Type',ctype+'; charset=utf-8'); self.send_header('Content-Length',str(len(raw))); self.end_headers(); self.wfile.write(raw)
    def do_GET(self):
        global plan_seconds
        path=self.path.split('?')[0]
        with lock: counts[('GET','/requests/:id' if path.startswith('/requests/') else path if path in ('/health','/plan','/metrics') else 'other')]+=1
        try:
            if path=='/health':
                with connect() as c: c.execute('SELECT 1')
                self.send(200,{'status':'ok','host':socket.gethostname()})
            elif path=='/plan':
                start=timer.perf_counter(); result=plan_json(plan_for(load(),clock()))
                with lock: plan_seconds+=timer.perf_counter()-start
                self.send(200,result)
            elif path=='/metrics':
                with lock: text='\n'.join(f'tenantdesk_requests_total{{method="{m}",path="{p}"}} {n}' for (m,p),n in counts.items())+f'\ntenantdesk_plan_seconds_total {plan_seconds}\n'
                self.send(200,text,'text/plain')
            elif path.startswith('/requests/'): self.send(200,status(int(path.split('/')[-1])))
            else: self.send(404,{'error':'not found'})
        except (KeyError,ValueError): self.send(404,{'error':'not found'})
        except Exception: self.send(503,{'error':'service unavailable'})
    def do_POST(self):
        if self.path!='/requests': return self.send(404,{'error':'not found'})
        with lock: counts[('POST','/requests')]+=1
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<size<=16384: raise ValueError('недопустимый размер запроса')
            self.send(201,register(json.loads(self.rfile.read(size))))
        except (ValueError,TypeError) as e: self.send(400,{'error':str(e)})
        except Exception: self.send(503,{'error':'service unavailable'})
def serve(port): ThreadingHTTPServer(('0.0.0.0',port),Handler).serve_forever()
