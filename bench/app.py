"""Private loopback server for this laptop only."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, secrets, threading, webbrowser
from station import Station, HOME, RUNS

def server(station):
    nonce=secrets.token_hex(24)
    html=(HOME/'console.html').read_text(encoding='utf8').replace('LOCAL_KEY',nonce).encode()
    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args): pass
        def send(self,data,kind='application/json'):
            try:
                if not isinstance(data,bytes): data=json.dumps(data,allow_nan=False).encode()
                self.send_response(200)
                self.send_header('Content-Type',kind+'; charset=utf-8')
                self.send_header('Cache-Control','no-store')
                self.send_header('X-Frame-Options','DENY')
                self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; frame-ancestors 'none'")
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except ConnectionError:
                pass
        def allowed(self):
            return self.headers.get('Host')=='127.0.0.1:'+str(self.server.server_port)
        def do_GET(self):
            if self.path=='/' and self.allowed():
                self.send(html,'text/html')
            else:self.send_error(404)
        def do_POST(self):
            if not self.allowed() or self.path!='/data' or self.headers.get('X-Key')!=nonce:
                self.send_error(403)
                return
            try:
                n=int(self.headers['Content-Length'])
                if n<1 or n>4096: raise ValueError('Invalid message length')
                q=json.loads(self.rfile.read(n))
                if q['cmd']=='state': answer=station.snapshot()
                elif q['cmd']=='folder':
                    if os.name == "nt":
                        os.startfile(str(station.root))
                    else:
                        raise ValueError(f"Open this local directory: {station.root}")
                    answer={}
                elif q['cmd']=='exit':
                    with station.lock:
                        if station.running: raise ValueError('Cancel the active trial first')
                        station.close()
                    answer={}
                    threading.Thread(target=self.server.shutdown,daemon=True).start()
                else: answer=station.command(q)
                self.send(answer)
            except Exception as ex:
                self.send({'error':str(ex)})
    return ThreadingHTTPServer(('127.0.0.1',0),Handler)

def main():
    app=Station()
    s=server(app)
    url='http://127.0.0.1:'+str(s.server_port)+'/'
    print('KAAN FAN1  |  Offline station\n\nOpen in Chrome or Edge:',url,
          '\n\nLeave this window open. Use Exit in the app or Ctrl+C here to stop.\nEvidence:', RUNS,flush=True)
    try:
        webbrowser.open(url)
        s.serve_forever()
    except KeyboardInterrupt: pass
    finally:
        with app.lock:
            if app.running: app.trial.finish('App stopped')
            app.close()
        s.server_close()

if __name__=='__main__': main()
