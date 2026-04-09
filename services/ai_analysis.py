"""OpenAI-based news analysis: summary, keywords, sentiment, category, trends."""

from __future__ import annotations

import json
import os
from typing import Any

from openai import AsyncOpenAI

SYSTEM_PROMPT = """당신은 한국 뉴스 분석 전문가입니다. 입력으로 여러 기사의 제목·요약·날짜가 번호가 매겨져 제공됩니다.
다음 JSON 스키마에 맞게만 응답하세요. 한국어로 작성하세요.
- summary: 3~5문장 종합 요약. 중복·편향을 피하고 사실 중심으로 작성.
- keywords: 중요도 순 최대 10개. 각 항목은 keyword(문자열), importance(0~100 정수), reason(한 줄 근거).
- sentiment: label은 positive | negative | neutral 중 하나. score는 -1~1 실수(부정~긍정). rationale은 맥락 근거 2~3문장.
- categories: 주제별 분류. 각 항목은 name(예: 정치, 경제, 사회, 문화, IT, 스포츠, 국제, 과학, 환경, 기타), weight(0~1 합이 1에 가깝게), evidence(한 줄 근거).
- trend_insights: 배열 2~4개 문자열. 현재 이슈의 배경, 다각도 경향, 향후 전망 등 실무적 인사이트.
추가 키나 마크다운 없이 순수 JSON만 출력하세요."""


async def analyze_news_bundle(
    articles_text: str,
    *,
    user_query_context: str = "",
    model: str | None = None,
    api_key: str | None = None,
) -> dict[str, Any]:
    """
    Single LLM call returning structured analysis.
    """
    key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not key:
        raise ValueError("OPENAI_API_KEY must be set")

    m = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
    client = AsyncOpenAI(api_key=key)

    user_parts: list[str] = []
    if user_query_context:
        user_parts.append(f"검색/요청 맥락: {user_query_context}\n")
    user_parts.append("=== 뉴스 기사 목록 ===\n")
    user_parts.append(articles_text)

    response = await client.chat.completions.create(
        model=m,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": "\n".join(user_parts)},
        ],
        response_format={"type": "json_object"},
        temperature=0.4,
        max_tokens=4096,
    )

    raw = response.choices[0].message.content or "{}"
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        raise ValueError(f"Invalid JSON from model: {e}") from e


def normalize_analysis(data: dict[str, Any]) -> dict[str, Any]:
    """Ensure keys exist with safe defaults for API response."""
    return {
        "summary": data.get("summary") or "",
        "keywords": data.get("keywords") or [],
        "sentiment": data.get("sentiment") or {"label": "neutral", "score": 0.0, "rationale": ""},
        "categories": data.get("categories") or [],
        "trend_insights": data.get("trend_insights") or [],
    }
