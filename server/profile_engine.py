"""Writing profile engine — tracks patterns, progress, and personalization.

Manages the WritingProfile table, computes improvement velocity via linear
regression over recent submissions, and provides adaptive suggestion ordering
based on historically weakest criteria.
"""

from __future__ import annotations

from datetime import datetime

import numpy as np

ALL_CRITERIA = [
    "structure", "clarity", "argument", "grammar",
    "cohesion", "originality", "conciseness",
]


def update_writing_profile(session, essay_result: dict) -> None:
    """Update (or create) the single global writing profile after grading."""
    from models import WritingProfile

    profile = session.query(WritingProfile).first()
    if profile is None:
        profile = WritingProfile(
            total_submissions=0,
            avg_structure=0.0, avg_clarity=0.0, avg_argument=0.0, avg_grammar=0.0,
            avg_cohesion=0.0, avg_originality=0.0, avg_conciseness=0.0,
            weakest_criterion="", strongest_criterion="",
        )
        session.add(profile)

    n = profile.total_submissions
    new_n = n + 1

    # Running average update for each criterion
    for criterion in ALL_CRITERIA:
        old_avg = getattr(profile, f"avg_{criterion}", 0.0) or 0.0
        criterion_data = essay_result.get(criterion)
        if isinstance(criterion_data, dict):
            new_val = float(criterion_data.get("score", 0.0))
        else:
            new_val = float(criterion_data or 0.0)
        new_avg = ((old_avg * n) + new_val) / new_n
        setattr(profile, f"avg_{criterion}", round(new_avg, 2))

    profile.total_submissions = new_n
    profile.updated_at = datetime.utcnow()

    # Determine weakest and strongest
    avgs = {c: getattr(profile, f"avg_{c}", 0.0) or 0.0 for c in ALL_CRITERIA}
    profile.weakest_criterion = min(avgs, key=avgs.get)
    profile.strongest_criterion = max(avgs, key=avgs.get)

    session.flush()


def get_writing_profile(session) -> dict:
    """Return the current writing profile as a dict."""
    from models import WritingProfile

    profile = session.query(WritingProfile).first()
    if profile is None:
        return {
            "total_submissions": 0,
            "averages": {c: 0.0 for c in ALL_CRITERIA},
            "weakest_criterion": None,
            "strongest_criterion": None,
        }

    return {
        "total_submissions": profile.total_submissions,
        "averages": {c: getattr(profile, f"avg_{c}", 0.0) for c in ALL_CRITERIA},
        "weakest_criterion": profile.weakest_criterion,
        "strongest_criterion": profile.strongest_criterion,
        "updated_at": profile.updated_at.isoformat() if profile.updated_at else None,
    }


def get_progress_data(session, limit: int = 20) -> list[dict]:
    """Return the last N essays' scores for trend charting."""
    from models import Essay

    essays = (
        session.query(Essay)
        .order_by(Essay.graded_at.asc())
        .limit(limit)
        .all()
    )

    return [
        {
            "id": essay.id,
            "graded_at": essay.graded_at.isoformat() if essay.graded_at else None,
            "structure": essay.structure,
            "clarity": essay.clarity,
            "argument": essay.argument,
            "grammar": essay.grammar,
            "cohesion": getattr(essay, "cohesion", None),
            "originality": getattr(essay, "originality", None),
            "conciseness": getattr(essay, "conciseness", None),
            "overall": essay.overall,
        }
        for essay in essays
    ]


def compute_improvement_velocity(progress_data: list[dict]) -> dict[str, dict]:
    """Compute improvement velocity for each criterion.

    Uses linear regression slope over the last N submissions.
    Returns {criterion: {slope, direction, label}}
    """
    if len(progress_data) < 2:
        return {
            c: {"slope": 0.0, "direction": "stable", "label": "→ Stable"}
            for c in ALL_CRITERIA
        }

    results: dict[str, dict] = {}
    x = np.arange(len(progress_data), dtype=float)

    for criterion in ALL_CRITERIA:
        values = []
        for entry in progress_data:
            val = entry.get(criterion)
            values.append(float(val) if val is not None else 0.0)

        y = np.array(values, dtype=float)

        # Simple linear regression: slope = cov(x,y) / var(x)
        if np.var(x) > 0:
            slope = float(np.cov(x, y)[0][1] / np.var(x))
        else:
            slope = 0.0

        if slope > 0.1:
            direction = "improving"
            label = "↑ Improving"
        elif slope < -0.1:
            direction = "declining"
            label = "↓ Declining"
        else:
            direction = "stable"
            label = "→ Stable"

        results[criterion] = {
            "slope": round(slope, 3),
            "direction": direction,
            "label": label,
        }

    return results


def get_adaptive_suggestion_order(session) -> list[str]:
    """Return criteria sorted by weakness (worst first) for suggestion priority."""
    profile = get_writing_profile(session)
    averages = profile.get("averages", {})

    if not averages or all(v == 0 for v in averages.values()):
        return ALL_CRITERIA[:]

    return sorted(averages.keys(), key=lambda c: averages.get(c, 0.0))
