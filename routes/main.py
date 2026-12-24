import csv
import os
import time
from flask import Blueprint, render_template, jsonify

from utils.rule_engine import RuleEngine

main_bp = Blueprint("main", __name__)

DATASET = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "data", "test_dataset.csv"
)


@main_bp.route("/")
def index():
    """Render the main page."""
    # The page source is public, so MASTER_API_KEY must never be rendered here
    return render_template("index.html", demo_api_key="local-master-key")


@main_bp.route("/about")
def about():
    """Render the about page."""
    return render_template("about.html")


@main_bp.route("/evaluation")
def evaluation():
    """Render the evaluation page."""
    return render_template("evaluation.html")


@main_bp.route("/dashboard")
def dashboard():
    """Dashboard page"""
    return render_template("dashboard.html")


@main_bp.route("/billing")
def billing():
    """Billing page"""
    return render_template("billing.html")


@main_bp.route("/login")
def login():
    """Login page"""
    return render_template("login.html")


@main_bp.route("/register")
def register():
    """Register page"""
    return render_template("register.html")


@main_bp.route("/contact")
def contact():
    """Contact page"""
    return render_template("contact.html")


@main_bp.route("/privacy")
def privacy():
    """Privacy Policy page"""
    return render_template("privacy.html")


@main_bp.route("/terms")
def terms():
    """Terms of Service page"""
    return render_template("terms.html")


@main_bp.route("/cookies")
def cookies():
    """Cookie Policy page"""
    return render_template("cookies.html")


def _evaluate_rules():
    """Classify the bundled dataset with the rule engine and time each ticket."""
    engine = RuleEngine()
    results = []
    with open(DATASET, encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            started = time.perf_counter()
            match = engine.classify(row["text"]) or {}
            latency = time.perf_counter() - started
            predicted = match.get("category")
            results.append(
                {
                    "ticket": row["text"],
                    "expected_category": row["expected_category"],
                    "predicted_category": predicted or "No match",
                    "confidence": match.get("confidence", 0),
                    "latency": latency,
                    "correct": predicted == row["expected_category"],
                }
            )

    total = len(results)
    correct = sum(r["correct"] for r in results)
    return {
        "provider": "rule_engine",
        "accuracy": 100 * correct / total,
        "total": total,
        "correct": correct,
        "avg_latency": sum(r["latency"] for r in results) / total,
        "results": results,
    }


@main_bp.route("/api/v1/evaluation-results", methods=["GET"])
@main_bp.route("/api/evaluation/results", methods=["GET"])
@main_bp.route("/api/evaluation/run", methods=["POST", "GET"])
def run_evaluation():
    """Run the rule engine over the test dataset and return measured results."""
    return jsonify(_evaluate_rules()), 200
