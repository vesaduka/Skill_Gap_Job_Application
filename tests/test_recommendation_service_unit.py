from __future__ import annotations

from dataclasses import replace

from backend.services import recommendation_service
from backend.services.recommendation_service import (
    _course_id,
    _default_courses,
    _extract_items,
    _parse_course_response,
    _rating,
    _single_course,
)


def test_single_course_keeps_only_first_valid_list_item():
    courses = [{"title": "First"}, {"title": "Second"}]

    assert _single_course(courses) == [{"title": "First"}]
    assert _single_course({"title": "Not a list"}) == []


def test_rating_is_rounded_or_none():
    assert _rating("4.567") == 4.57
    assert _rating(5) == 5.0
    assert _rating("not-a-number") is None
    assert _rating(None) is None


def test_default_course_uses_udemy_search_with_encoded_skill_name():
    course = _default_courses("React Native")[0]

    assert course["title"] == "Search Udemy courses for React Native"
    assert course["url"].endswith("?q=React+Native")
    assert course["platform"] == "Udemy"
    assert course["rating"] is None


def test_extract_items_finds_nested_course_lists(monkeypatch):
    monkeypatch.setattr(
        recommendation_service,
        "settings",
        replace(recommendation_service.settings, rapidapi_course_results_path=""),
    )

    payload = {"data": {"items": [{"title": "Nested course"}]}}

    assert _extract_items(payload) == [{"title": "Nested course"}]


def test_extract_items_uses_configured_results_path(monkeypatch):
    monkeypatch.setattr(
        recommendation_service,
        "settings",
        replace(
            recommendation_service.settings,
            rapidapi_course_results_path="response.courses",
        ),
    )

    payload = {"response": {"courses": [{"title": "Configured path"}]}}

    assert _extract_items(payload) == [{"title": "Configured path"}]


def test_parse_course_response_accepts_multiple_api_field_names():
    parsed = _parse_course_response(
        {
            "results": [
                {
                    "name": "Docker for Developers",
                    "clean_url": "https://example.com/docker",
                    "provider": "Example Academy",
                    "average_rating": "4.8",
                },
                {
                    "name": "Ignored because only one course is used",
                    "clean_url": "https://example.com/ignored",
                },
            ]
        }
    )

    assert parsed == [
        {
            "title": "Docker for Developers",
            "url": "https://example.com/docker",
            "platform": "Example Academy",
            "rating": 4.8,
        }
    ]


def test_parse_course_response_skips_items_without_title_or_url():
    parsed = _parse_course_response(
        [
            {"title": "Missing URL"},
            {"url": "https://example.com/missing-title"},
            {"title": "Valid", "url": "https://example.com/valid"},
        ]
    )

    assert parsed == [
        {
            "title": "Valid",
            "url": "https://example.com/valid",
            "platform": "RapidAPI",
            "rating": None,
        }
    ]


def test_course_id_is_stable_and_case_insensitive():
    assert _course_id("Python") == _course_id("python")
    assert _course_id("Python") != _course_id("Docker")
