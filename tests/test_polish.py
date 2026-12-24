"""Tests for what a visitor of the public demo relies on"""

import csv
from unittest.mock import MagicMock

import pytest

from providers.multi_provider import MultiProvider, ProvidersUnavailable


def _use(app, mocker, classifier):
    mocker.patch.dict(app.config, {"CLASSIFIER": classifier})


def test_classify_reports_measured_time(client, headers, app, mocker):
    classifier = MagicMock()
    classifier.classify.return_value = {"category": "Network Issue"}
    _use(app, mocker, classifier)
    response = client.post(
        "/api/v1/classify", json={"ticket": "The VPN is down again"}, headers=headers
    )
    assert response.status_code == 200
    assert response.get_json()["processing_time"] >= 0


def test_classify_explains_when_no_provider_answers(client, headers, app, mocker):
    classifier = MagicMock()
    classifier.classify.side_effect = ProvidersUnavailable("All providers failed")
    _use(app, mocker, classifier)
    response = client.post(
        "/api/v1/classify",
        json={"ticket": "Something odd is going on"},
        headers=headers,
    )
    assert response.status_code == 503
    assert "not available" in response.get_json()["error"]


def test_gemini_result_gets_a_priority(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    provider = MultiProvider()
    provider.gemini_available = True
    provider.gemini_classifier = MagicMock()
    provider.gemini_classifier.classify.return_value = {
        "category": "Network Issue",
        "subcategory": None,
        "confidence": 0.9,
        "provider": "gemini",
    }
    result = provider.classify("The VPN is down again")
    assert result["provider"] == "gemini"
    assert result["priority"]


def test_retired_gemini_model_is_replaced(monkeypatch):
    genai = pytest.importorskip("google.generativeai")
    from google.api_core.exceptions import NotFound
    from providers.gemini_provider import DEFAULT_MODELS, GeminiClassifier

    monkeypatch.setenv("GEMINI_API_KEY", "test")
    monkeypatch.setenv("GEMINI_MODEL", "retired-model")
    used = []

    class FakeModel:
        def __init__(self, name):
            self.name = name

        def generate_content(self, *_args, **_kwargs):
            used.append(self.name)
            if self.name == "retired-model":
                raise NotFound("retired")
            return MagicMock(text='{"category": "Network Issue"}')

    monkeypatch.setattr(genai, "GenerativeModel", FakeModel)
    monkeypatch.setattr(genai, "configure", lambda **_: None)
    assert GeminiClassifier().classify("VPN down")["category"] == "Network Issue"
    assert used == ["retired-model", DEFAULT_MODELS[0]]


def test_evaluation_numbers_match_the_dataset(client):
    data = client.get("/api/v1/evaluation-results").get_json()
    with open("data/test_dataset.csv", encoding="utf-8", newline="") as f:
        expected = [row["expected_category"] for row in csv.DictReader(f)]
    assert [r["expected_category"] for r in data["results"]] == expected
    assert data["correct"] == sum(
        r["predicted_category"] == e for r, e in zip(data["results"], expected)
    )


def test_master_key_is_not_in_the_page(client, monkeypatch):
    monkeypatch.setenv("MASTER_API_KEY", "real-secret")
    assert b"real-secret" not in client.get("/").data
