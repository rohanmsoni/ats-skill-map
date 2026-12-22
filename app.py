import json
from pathlib import Path
from flask import Flask, jsonify, render_template

app = Flask(__name__)

@app.route("/")
def home():
    return render_template("index.html")

@app.route("/api/jobs")
def api_jobs():
    path = Path("data/jobs.json")
    jobs = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    return jsonify({"count": len(jobs), "jobs": jobs})

if __name__ == "__main__":
    app.run(debug=True, port=5000)