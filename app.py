"""Flask API application for the Poster generation system — clean-cover mode."""

from flask import Flask, request, jsonify
from src.contracts.schemas import TextPackage
from src.contracts.responses import success, error
from src.contracts.errors import ErrorCode
from src.orchestrator.pipeline import Pipeline
from src.orchestrator.model_router import ModelRouter

app = Flask(__name__)
pipeline = Pipeline()


# ═══ /api/v1/cover/dry-run ══════════════════════════════════════════════

@app.route("/api/v1/cover/dry-run", methods=["POST"])
def cover_dry_run():
    """Text -> Facts -> Strategy -> VisualPlan -> SelectedScene -> PromptBundle (no image gen)."""
    try:
        data = request.get_json(force=True)
        pkg = TextPackage(**data)
    except Exception as e:
        return jsonify(error(f"Invalid input: {e}")), 400

    model_header = request.headers.get("x-model")
    model_name, err = ModelRouter.resolve(model_header)
    if err:
        return jsonify(error(err)), 400

    job = pipeline.jobs.create()
    job.stage = "dry_run_start"
    job.input_snapshot = pkg

    result = pipeline.dry_run(pkg, job.job_id)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/cover/generate-backgrounds ═════════════════════════════════

@app.route("/api/v1/cover/generate-backgrounds", methods=["POST"])
def cover_generate_backgrounds():
    """Generate background images using ComfyUI."""
    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id", "")
    if not job_id:
        return jsonify(error("job_id required")), 400

    seeds = data.get("seeds")
    result = pipeline.generate_backgrounds(job_id, seeds)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/cover/rank-backgrounds ═════════════════════════════════════

@app.route("/api/v1/cover/rank-backgrounds", methods=["POST"])
def cover_rank_backgrounds():
    """Rank and filter generated background images with quality metrics."""
    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id", "")
    if not job_id:
        return jsonify(error("job_id required")), 400

    result = pipeline.rank_backgrounds(job_id)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/cover/render-title [DEPRECATED in clean-cover mode] ═══════

@app.route("/api/v1/cover/render-title", methods=["POST"])
def cover_render_title():
    """[DEPRECATED] Render title on best background.
    Default clean-cover flow does NOT call this."""
    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id", "")
    if not job_id:
        return jsonify(error("job_id required")), 400

    result = pipeline.render_title(job_id)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/cover/final-qc ════════════════════════════════════════════

@app.route("/api/v1/cover/final-qc", methods=["POST"])
def cover_final_qc():
    """Run final quality check — adapted for clean-cover mode."""
    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id", "")
    if not job_id:
        return jsonify(error("job_id required")), 400

    result = pipeline.final_qc(job_id)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/cover/export ══════════════════════════════════════════════

@app.route("/api/v1/cover/export", methods=["POST"])
def cover_export():
    """Export final clean cover (no title overlay) with metadata."""
    data = request.get_json(silent=True) or {}
    job_id = data.get("job_id", "")
    if not job_id:
        return jsonify(error("job_id required")), 400

    result = pipeline.export(job_id)
    code = 200 if result.get("status") == "success" else 500
    return jsonify(result), code


# ═══ /api/v1/jobs/<job_id> ═════════════════════════════════════════════

@app.route("/api/v1/jobs/<job_id>", methods=["GET"])
def get_job(job_id: str):
    """Get job status and full details."""
    rec, err = pipeline.jobs.get(job_id)
    if err:
        return jsonify(error(err)), 404
    return jsonify(success(rec.model_dump())), 200


# ═══ Health ════════════════════════════════════════════════════════════

@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "poster-v2", "mode": "clean-cover"}), 200


if __name__ == "__main__":
    print(">> poster-v2 API starting on http://127.0.0.1:5000")
    app.run(host="127.0.0.1", port=5000, debug=True)
