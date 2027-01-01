"""ReceiptLens - everyday photo helper powered by QVAC VisionPsy2.

Snap a receipt, medicine label or sign. VisionPsy2 reads it locally,
the app structures the answer, cross-checks receipt maths, flags anything
unclear, and lets a human correct it before saving to history.

Run:  python3 app.py            -> http://127.0.0.1:8765
      python3 app.py --demo     -> same UI, demo answers for bundled samples
CLI:  python3 app.py read samples/receipt_clear.png --kind receipt [--demo]
"""
import argparse
import base64
import json
import os
import sys
import time
from http.server import BaseHTTPRequestHandler, HTTPServer

from visionpsy_engine import (MODEL_ID, PROMPTS, VisionPsyEngine,
                              check_receipt_math, demo_answer,
                              parse_json_answer)

HERE = os.path.dirname(os.path.abspath(__file__))
HISTORY = os.path.join(HERE, "history.json")
ENGINE = VisionPsyEngine()
DEMO = False


def analyse(image_path, kind, question=None):
    """Returns dict: source (model|demo), raw, data, checks, seconds."""
    t0 = time.time()
    if DEMO:
        data, err = demo_answer(image_path)
        raw = json.dumps(data, indent=2) if data else ""
        source = "demo"
        if err:
            return {"source": source, "raw": "", "data": None,
                    "error": err, "seconds": round(time.time() - t0, 2)}
    else:
        prompt = question if kind == "ask" and question else PROMPTS[kind]
        raw = ENGINE.ask(image_path, prompt)
        source = "model"
        data, err = parse_json_answer(raw) if kind != "ask" else (None, None)
        if kind != "ask" and data is None and err:
            return {"source": source, "raw": raw, "data": None, "error": err,
                    "seconds": round(time.time() - t0, 2)}
    result = {"source": source, "raw": raw, "data": data, "error": None,
              "seconds": round(time.time() - t0, 2)}
    if kind == "receipt" and data:
        result["math_check"] = check_receipt_math(data)
    return result


def save_history(entry):
    hist = []
    if os.path.exists(HISTORY):
        try:
            hist = json.load(open(HISTORY))
        except Exception:
            hist = []
    hist.append(entry)
    json.dump(hist, open(HISTORY, "w"), indent=2)


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>ReceiptLens - VisionPsy2 everyday helper</title>
<style>
body{font-family:system-ui,sans-serif;margin:0;background:#0e1626;color:#eef2f8}
main{max-width:760px;margin:0 auto;padding:20px}
h1{font-size:30px;margin:8px 0 2px}.sub{color:#9fb3cc;margin:0 0 18px}
.card{background:#16233a;border:1px solid #26395c;border-radius:16px;padding:16px;margin:14px 0}
button{background:#2f7de1;color:#fff;border:0;border-radius:10px;padding:11px 18px;font-size:16px;cursor:pointer}
button.ghost{background:#22355a}select,input,textarea{background:#0e1626;color:#eef2f8;border:1px solid #33507e;border-radius:10px;padding:10px;font-size:15px;width:100%;box-sizing:border-box}
img.preview{max-width:100%;border-radius:12px;margin-top:10px}
.badge{display:inline-block;padding:2px 10px;border-radius:20px;font-size:13px;background:#22355a}
.warn{background:#4a2b12;border:1px solid #a86a1d;border-radius:10px;padding:10px;margin:8px 0}
.ok{background:#123a24;border:1px solid #1f7a45;border-radius:10px;padding:10px;margin:8px 0}
pre{white-space:pre-wrap;background:#0a1120;padding:12px;border-radius:10px;overflow:auto}
.samples button{margin:4px 4px 4px 0}
</style></head><body><main>
<h1>ReceiptLens</h1>
<p class="sub">Photo of a receipt, medicine label or sign &rarr; QVAC VisionPsy2 reads it on this device &rarr; you check and correct it. <span class="badge" id="mode"></span></p>
<div class="card samples"><b>Try a sample</b><br>
<button class="ghost" onclick="sample('receipt_clear.png','receipt')">Clear receipt</button>
<button class="ghost" onclick="sample('medicine_label.png','label')">Medicine label</button>
<button class="ghost" onclick="sample('receipt_blurry.png','receipt')">Blurry receipt (tricky)</button>
</div>
<div class="card">
<label>Kind</label>
<select id="kind"><option value="receipt">Receipt</option><option value="label">Medicine / product label</option><option value="sign">Sign / notice</option><option value="ask">Ask a question</option></select>
<p><input type="file" id="file" accept="image/*"></p>
<p><input id="question" placeholder="Your question (only for Ask)"></p>
<button onclick="run()">Read photo</button>
<img class="preview" id="preview" hidden>
</div>
<div class="card" id="out" hidden></div>
<div class="card"><b>Saved history</b><div id="history">Loading...</div></div>
<script>
let current=null,lastResult=null;
document.getElementById('mode').textContent = __MODE__;
async function sample(name,kind){document.getElementById('kind').value=kind;current={sample:name};
 const r=await fetch('/samples/'+name);const b=await r.blob();
 showPreview(URL.createObjectURL(b));run();}
function showPreview(src){const p=document.getElementById('preview');p.src=src;p.hidden=false;}
async function run(){
 const kind=document.getElementById('kind').value;
 const f=document.getElementById('file').files[0];
 let payload={kind,question:document.getElementById('question').value};
 if(f){payload.image_b64=await new Promise(res=>{const r=new FileReader();
   r.onload=()=>res(r.result.split(',')[1]);r.readAsDataURL(f);});
   payload.filename=f.name;showPreview(URL.createObjectURL(f));}
 else if(current&&current.sample){payload.sample=current.sample;}
 else{alert('Choose a photo or a sample first');return;}
 const out=document.getElementById('out');out.hidden=false;out.innerHTML='Reading photo...';
 const r=await fetch('/api/read',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(payload)});
 const d=await r.json();lastResult=d;render(d,kind);}
function esc(s){return String(s??'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));}
function render(d,kind){
 const out=document.getElementById('out');let h='';
 h+='<span class="badge">'+(d.source==='demo'?'DEMO answer (not model output)':'VisionPsy2 model answer')+'</span> ';
 h+='<span class="badge">'+d.seconds+'s</span>';
 if(d.error)h+='<div class="warn">'+esc(d.error)+'</div>';
 if(d.math_check){const m=d.math_check;
   h+='<div class="'+(m.status==='match'?'ok':'warn')+'">Receipt check: '+esc(m.detail)+'</div>';}
 if(d.data&&Array.isArray(d.data.unclear)&&d.data.unclear.length)
   h+='<div class="warn"><b>Unclear - please verify:</b><br>'+d.data.unclear.map(esc).join('<br>')+'</div>';
 h+='<h3>Structured result (edit to correct, then save)</h3>';
 h+='<textarea id="corrected" rows="12">'+esc(JSON.stringify(d.data,null,2))+'</textarea>';
 h+='<h3>Original answer</h3><pre>'+esc(d.raw)+'</pre>';
 h+='<button onclick="save()">Save corrected to history</button>';
 out.innerHTML=h;}
async function save(){
 let data;try{data=JSON.parse(document.getElementById('corrected').value);}
 catch(e){alert('Corrected result is not valid JSON');return;}
 await fetch('/api/save',{method:'POST',headers:{'Content-Type':'application/json'},
  body:JSON.stringify({data,source:lastResult.source,raw:lastResult.raw})});
 loadHistory();alert('Saved');}
async function loadHistory(){
 const r=await fetch('/api/history');const h=await r.json();
 document.getElementById('history').innerHTML=h.length?
  h.map(e=>'<pre>'+esc(JSON.stringify(e.data))+'</pre>').join(''):'Nothing saved yet.';}
loadHistory();
</script></main></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)):
            body = json.dumps(body)
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            mode = "'DEMO MODE'" if DEMO else f"'Model: {MODEL_ID}'"
            self._send(200, PAGE.replace("__MODE__", mode), "text/html")
        elif self.path.startswith("/samples/"):
            name = os.path.basename(self.path)
            path = os.path.join(HERE, "samples", name)
            if os.path.isfile(path):
                self._send(200, open(path, "rb").read(), "image/png")
            else:
                self._send(404, {"error": "no such sample"})
        elif self.path == "/api/history":
            hist = json.load(open(HISTORY)) if os.path.exists(HISTORY) else []
            self._send(200, hist)
        else:
            self._send(404, {"error": "not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/read":
            kind = payload.get("kind", "receipt")
            if payload.get("sample"):
                path = os.path.join(HERE, "samples",
                                    os.path.basename(payload["sample"]))
            elif payload.get("image_b64"):
                ext = os.path.splitext(payload.get("filename", "photo.jpg"))[1] or ".jpg"
                path = os.path.join(HERE, "upload" + ext)
                open(path, "wb").write(base64.b64decode(payload["image_b64"]))
            else:
                return self._send(400, {"error": "no image"})
            try:
                self._send(200, analyse(path, kind, payload.get("question")))
            except Exception as exc:  # model load / inference failure, shown plainly
                self._send(200, {"source": "model", "raw": "", "data": None,
                                 "error": f"model failed: {exc}", "seconds": 0})
        elif self.path == "/api/save":
            save_history({"saved_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                          "source": payload.get("source"),
                          "original_answer": payload.get("raw"),
                          "data": payload.get("data")})
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "not found"})


def main():
    global DEMO
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?", default="serve", choices=["serve", "read"])
    ap.add_argument("image", nargs="?")
    ap.add_argument("--kind", default="receipt", choices=list(PROMPTS))
    ap.add_argument("--question")
    ap.add_argument("--demo", action="store_true")
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    DEMO = args.demo
    if args.cmd == "read":
        if not args.image:
            sys.exit("usage: app.py read <image> --kind receipt|label|sign|ask")
        print(json.dumps(analyse(args.image, args.kind, args.question), indent=2))
    else:
        print(f"ReceiptLens on http://127.0.0.1:{args.port} demo={DEMO} model={MODEL_ID}")
        HTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
