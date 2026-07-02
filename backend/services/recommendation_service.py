from __future__ import annotations

import logging
from typing import Any
from urllib.parse import quote_plus

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from backend.config import settings
from backend.models.course_recommendation import (
    CourseRecommendation,
    CourseSourceEnum,
)


logger = logging.getLogger(__name__)


async def fetch_courses_for_skill(skill_name: str, db: Session) -> list[dict]:
    normalized_skill = skill_name.strip()
    cached = db.scalar(
        select(CourseRecommendation).where(
            CourseRecommendation.skill_name == normalized_skill
        )
    )
    if cached is not None and (
        cached.source == CourseSourceEnum.RAPIDAPI or not _rapidapi_configured()
    ):
        return _single_course(cached.course_data)

    courses: list[dict] = []
    source = CourseSourceEnum.LOCAL
    if _rapidapi_configured():
        try:
            courses = await _fetch_from_rapidapi(normalized_skill)
            source = CourseSourceEnum.RAPIDAPI
        except Exception as exc:
            logger.warning("RapidAPI course lookup failed for %s: %s", normalized_skill, exc)

    if not courses and cached is not None:
        return _single_course(cached.course_data)

    if not courses:
        courses = _default_courses(normalized_skill)

    courses = _single_course(courses)
    recommendation = CourseRecommendation(
        id=_course_id(normalized_skill),
        skill_name=normalized_skill,
        source=source,
        course_data=courses,
    )
    db.merge(recommendation)
    db.commit()
    return courses


def _single_course(courses: Any) -> list[dict]:
    if not isinstance(courses, list):
        return []
    return courses[:1]


def _rapidapi_configured() -> bool:
    return bool(
        settings.rapidapi_key
        and settings.rapidapi_key != "your_rapidapi_key"
        and settings.rapidapi_host
        and settings.rapidapi_host != "your_course_api_host"
    )


async def _fetch_from_rapidapi(skill_name: str) -> list[dict]:
    if not _rapidapi_configured():
        raise RuntimeError("RapidAPI credentials are not configured")

    path = settings.rapidapi_course_path or "/courses"
    if not path.startswith("/"):
        path = f"/{path}"
    url = f"https://{settings.rapidapi_host}{path}"
    headers = {
        "x-rapidapi-key": settings.rapidapi_key,
        "x-rapidapi-host": settings.rapidapi_host,
    }
    query_param = settings.rapidapi_course_query_param or "query"
    async with httpx.AsyncClient(timeout=10) as client:
        response = await client.get(
            url, headers=headers, params={query_param: skill_name}
        )
        response.raise_for_status()
        return _parse_course_response(response.json())


def _parse_course_response(payload: Any) -> list[dict]:
    raw_items: list[Any]
    if isinstance(payload, list):
        raw_items = payload
    elif isinstance(payload, dict):
        raw_items = _extract_items(payload)
    else:
        raw_items = []

    courses = []
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        title = item.get("title") or item.get("name") or item.get("course_title")
        url = (
            item.get("url")
            or item.get("link")
            or item.get("course_url")
            or item.get("clean_url")
            or item.get("coupon")
        )
        if not title or not url:
            continue
        courses.append(
            {
                "title": str(title),
                "url": str(url),
                "platform": str(
                    item.get("platform")
                    or item.get("source")
                    or item.get("provider")
                    or "RapidAPI"
                ),
                "rating": _rating(item.get("rating") or item.get("average_rating")),
            }
        )
        if len(courses) == 1:
            break
    return courses


def _extract_items(payload: dict[str, Any]) -> list[Any]:
    configured_path = settings.rapidapi_course_results_path.strip()
    if configured_path:
        value: Any = payload
        for part in configured_path.split("."):
            if isinstance(value, dict):
                value = value.get(part)
            else:
                value = None
                break
        if isinstance(value, list):
            return value

    for key in ("courses", "results", "items", "data"):
        value = payload.get(key)
        if isinstance(value, list):
            return value
        if isinstance(value, dict):
            nested = _extract_items(value)
            if nested:
                return nested
    return []


def _default_courses(skill_name: str) -> list[dict]:
    query = quote_plus(skill_name)
    return [
        {
            "title": f"Search Udemy courses for {skill_name}",
            "url": f"https://www.udemy.com/courses/search/?q={query}",
            "platform": "Udemy",
            "rating": None,
        },
    ]


def _rating(value: Any) -> float | None:
    if value is None:
        return None
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return None


def _course_id(skill_name: str) -> str:
    import uuid

    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"skill-course:{skill_name.casefold()}"))
