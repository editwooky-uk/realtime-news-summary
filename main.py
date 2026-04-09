"""FastAPI app: Naver news search + OpenAI analysis."""

from __future__ import annotations

from pathlib import Path

import httpx
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from services.ai_analysis import analyze_news_bundle, normalize_analysis
from services.naver import Preset, format_articles_for_llm, search_news

load_dotenv()

STATIC_DIR = Path(__file__).resolve().parent / "static"


class NewsRequest(BaseModel):
    query: str = ""
    preset: str = Field(default="none", pattern="^(none|today|week)$")


app = FastAPI(title="실시간 뉴스 요약", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def index() -> FileResponse:
    index_path = STATIC_DIR / "index.html"
    if not index_path.is_file():
        raise HTTPException(status_code=404, detail="index.html not found")
    return FileResponse(index_path)


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


@app.post("/api/news")
async def news_and_analyze(body: NewsRequest) -> dict:
    preset: Preset = body.preset  # type: ignore[assignment]
    try:
        articles = await search_news(body.query, preset=preset)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"네이버 API HTTP 오류: {e.response.status_code}",
        ) from e
    except httpx.RequestError as e:
        raise HTTPException(status_code=502, detail=f"네이버 API 연결 오류: {e!s}") from e

    if not articles:
        return {
            "articles": [],
            "analysis": normalize_analysis({}),
            "meta": {
                "message": "조건에 맞는 뉴스가 없습니다. 검색어를 바꾸거나 프리셋을 조정해 보세요.",
            },
        }

    bundle = format_articles_for_llm(articles)
    context = f"검색어: '{body.query or '(없음)'}', 프리셋: {body.preset}"

    try:
        raw_analysis = await analyze_news_bundle(bundle, user_query_context=context)
    except ValueError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"OpenAI 오류: {e!s}") from e

    analysis = normalize_analysis(raw_analysis)
    return {
        "articles": articles,
        "analysis": analysis,
        "meta": {"count": len(articles), "preset": body.preset, "query": body.query},
    }
