from __future__ import annotations

from flask import Flask, jsonify, request
from flask_cors import CORS

from grader import grade_essay, model_status
from models import delete_essay_record, get_db_path, init_db, list_essay_history, save_essay_result, SessionLocal
from sample_provider import sample_essay_provider

app = Flask(__name__)
CORS(app)
init_db()


@app.route("/grade", methods=["POST"])
def grade():
    data = request.get_json(silent=True) or {}
    essay = str(data.get("essay", "")).strip()

    if len(essay.split()) < 20:
        return jsonify({"error": "Essay too short"}), 400

    result = grade_essay(essay)
    saved = save_essay_result(essay, result)

    response = {
        **result,
        "id": saved["id"],
        "graded_at": saved["graded_at"],
        "essay_text": essay,
    }
    return jsonify(response)


@app.route("/health", methods=["GET"])
def health():
    status = model_status()
    return jsonify(
        {
            "status": "ok",
            "model_ready": status["ready"],
            "model_mode": status["mode"],
            "model_estimator": status["estimator"],
            "model_path": status["path"],
            "model_exists_on_disk": status["exists_on_disk"],
            "db_path": str(get_db_path()),
        }
    )


@app.route("/sample", methods=["GET"])
def sample():
    return jsonify(sample_essay_provider.get_sample())


@app.route("/history", methods=["GET"])
def history():
    return jsonify(list_essay_history())


@app.route("/history/<int:essay_id>", methods=["DELETE"])
def delete_history_record(essay_id: int):
    deleted = delete_essay_record(essay_id)
    if not deleted:
        return jsonify({"error": "Essay not found"}), 404
    return jsonify({"status": "deleted", "id": essay_id})


@app.route("/profile", methods=["GET"])
def profile():
    """Return the user's writing profile with aggregated averages."""
    try:
        from profile_engine import get_writing_profile
        with SessionLocal() as session:
            data = get_writing_profile(session)
            return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/progress", methods=["GET"])
def progress():
    """Return progress data for trend charting + improvement velocity."""
    try:
        from profile_engine import compute_improvement_velocity, get_progress_data
        with SessionLocal() as session:
            data = get_progress_data(session, limit=20)
            velocity = compute_improvement_velocity(data)
            return jsonify({
                "essays": data,
                "velocity": velocity,
            })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/benchmark", methods=["GET"])
def benchmark():
    """Return benchmarking data (percentile rankings, similar essays)."""
    try:
        from benchmarking import get_benchmark_data
        # For now, return availability info — full benchmarking requires a graded essay
        data = get_benchmark_data({}, None)
        return jsonify(data)
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5050, debug=False)
