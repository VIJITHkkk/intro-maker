import os, json, uuid
from flask import Flask, request, jsonify, send_from_directory
from renderer import render
from analyzer import analyze, default_plan

app = Flask(__name__, static_folder="static")
OUT = os.path.join(os.path.dirname(__file__), "out"); os.makedirs(OUT, exist_ok=True)

def save(f, ext):
    p = os.path.join(OUT, f"{uuid.uuid4().hex}{ext}"); f.save(p); return p

@app.get("/")
def index(): return send_from_directory("static", "index.html")

@app.get("/out/<n>")
def out(n): return send_from_directory(OUT, n)

@app.post("/api/analyze")
def api_analyze():
    name, ribbon, tag = (request.form.get(k, "") for k in ("name", "ribbon", "tagline"))
    ref = request.files.get("reference")
    try:
        if ref and os.environ.get("ANTHROPIC_API_KEY"):
            return jsonify(analyze(save(ref, ".mp4"), name, ribbon, tag))
    except Exception as e:
        return jsonify({"error": f"Analyze failed ({e}); using default plan", "plan": default_plan(name, ribbon, tag)}), 200
    return jsonify(default_plan(name, ribbon, tag))

@app.post("/api/render")
def api_render():
    plan = json.loads(request.form["plan"]); logo = request.files.get("logo")
    if not logo: return jsonify({"error": "Upload a logo (PNG)"}), 400
    name = f"{uuid.uuid4().hex}.mp4"
    try:
        secs = render(plan, save(logo, ".png"), os.path.join(OUT, name))
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"url": f"/out/{name}", "seconds": round(secs, 1)})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))
