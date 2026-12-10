from __future__ import annotations
import json, os, threading, time, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from src.config import ExperimentConfig
from src.experiments import run_experiment, demo_json

ROOT = os.path.dirname(os.path.abspath(__file__))
WEB = os.path.join(ROOT, "web")
JOBS = {}

class Handler(BaseHTTPRequestHandler):
    def _send(self, status, payload, content_type="application/json"):
        body = payload if isinstance(payload, bytes) else (json.dumps(payload).encode() if content_type=="application/json" else payload.encode())
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers(); self.wfile.write(body)
    def do_OPTIONS(self): self._send(204, b"")
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            with open(os.path.join(WEB,"index.html"),"rb") as f: self._send(200, f.read(), "text/html; charset=utf-8")
        elif path.startswith("/api/status/"):
            job = JOBS.get(path.rsplit("/",1)[-1])
            self._send(200, job or {"status":"not_found"})
        else: self._send(404, {"error":"not found"})
    def do_POST(self):
        path = urlparse(self.path).path
        if path != "/api/run": self._send(404, {"error":"not found"}); return
        try:
            n = int(self.headers.get("Content-Length",0)); data=json.loads(self.rfile.read(n) or b"{}")
            allowed = {k:v for k,v in data.items() if k in ExperimentConfig.__dataclass_fields__}
            if "scenarios" not in allowed or not allowed["scenarios"]: allowed["scenarios"]=["gradual_drift"]
            cfg=ExperimentConfig(**allowed)
        except Exception as e:
            self._send(400,{"error":str(e)}); return
        job_id = uuid.uuid4().hex[:10]
        JOBS[job_id] = {"status":"queued","progress":0,"message":"queued","created":time.time()}
        def worker():
            out=os.path.join(ROOT,"results","web_"+job_id)
            def progress(p,m): JOBS[job_id].update({"status":"running","progress":p,"message":m})
            try:
                result=run_experiment(cfg, progress=progress, output_dir=out)
                JOBS[job_id].update({"status":"done","progress":1,"message":"completed","result":demo_json(result),"output_dir":out})
            except Exception as e:
                JOBS[job_id].update({"status":"error","progress":1,"message":str(e)})
        threading.Thread(target=worker, daemon=True).start()
        self._send(200,{"job_id":job_id})

if __name__ == "__main__":
    port=int(os.environ.get("PORT","8765"))
    print(f"GA-ANFIS research GUI: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1",port),Handler).serve_forever()
