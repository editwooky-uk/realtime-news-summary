# 실시간 뉴스 요약 웹 서비스

네이버 뉴스 검색 API와 OpenAI를 사용해 기사를 모아 요약, 키워드(중요도), 맥락 기반 감정, 카테고리, 트렌드 인사이트를 제공합니다.

## 설정

1. `.env.example`을 복사해 `.env`를 만들고 키를 넣습니다. (저장소에 커밋하지 마세요.)
2. Python 3.10+ 권장.

```bash
py -m pip install -r requirements.txt
py -m uvicorn main:app --reload --port 8000
```

브라우저에서 http://127.0.0.1:8000 을 엽니다.

## 보안

API 키가 유출된 적이 있다면 네이버·OpenAI 콘솔에서 즉시 재발급·폐기하세요. `.env`는 `.gitignore`에 포함되어 있습니다.

## Vercel 배포

[Vercel](https://vercel.com)은 루트의 `main.py`에 정의된 FastAPI `app`을 자동으로 서버리스 함수로 배포합니다. ([공식 문서](https://vercel.com/docs/frameworks/backend/fastapi))

1. 이 폴더(`news`)를 Git 저장소로 푸시한 뒤 Vercel에서 **Import** 하거나, 로컬에서 [Vercel CLI](https://vercel.com/docs/cli)로 배포합니다.
2. Vercel 프로젝트 **Settings → Environment Variables**에 다음을 등록합니다.
   - `NAVER_CLIENT_ID`
   - `NAVER_CLIENT_SECRET`
   - `OPENAI_API_KEY`
   - (선택) `OPENAI_MODEL` — 기본값 `gpt-4o-mini`
3. **Production**에 다시 배포(또는 Redeploy)하여 환경 변수를 반영합니다.

```bash
npx vercel@latest login
cd news
npx vercel@latest              # 프리뷰
npx vercel@latest deploy --prod  # 프로덕션
```

배포 시 Vercel이 **`pyproject.toml`의 `dependencies`** 를 설치합니다. 로컬용 `requirements.txt`와 버전을 맞춰 두는 것을 권장합니다.

### 참고

- `vercel.json`에서 기본 **리전**을 `icn1`(서울)로 두었습니다. **최대 실행 시간**은 대시보드 **Settings → Functions → Maximum Duration**에서 조정하세요. **네이버 + OpenAI** 연속 호출이 길면 타임아웃이 날 수 있으니 시간을 넉넉히 두거나 플랜 한도를 확인하세요.
- 네이버 개발자 센터에서 **환경(서버 IP)** 제한을 쓰는 경우 Vercel 출구 IP 정책을 확인하세요.
