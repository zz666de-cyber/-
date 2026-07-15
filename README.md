# Design Eye 🎨

이미지 속 디자인 요소를 AI가 분석해, 디자인 전공자가 아니어도 디자인을 읽는 능력(Design Literacy)을
기를 수 있도록 돕는 Streamlit 앱입니다.

기능: 디자인 분석 · 패션 분석 · 로고 분석 · 포스터 분석 · UI·UX 분석 · 미술 작품 분석 ·
디자인 사전 · 저장한 분석 · AI에게 질문하기 · 리디자인 피드백.

## 1. 로컬에서 실행하기

```bash
git clone <이 저장소 주소>
cd design-eye
python -m venv venv
source venv/bin/activate   # Windows는 venv\Scripts\activate
pip install -r requirements.txt

cp .streamlit/secrets.toml.example .streamlit/secrets.toml
# secrets.toml을 열어 ANTHROPIC_API_KEY 값을 본인의 키로 교체하세요.
# 키는 https://console.anthropic.com/settings/keys 에서 발급받을 수 있습니다.

streamlit run app.py
```

## 2. GitHub에 올리기

```bash
git init
git add .
git commit -m "Initial commit: Design Eye"
git branch -M main
git remote add origin <본인의 GitHub 저장소 주소>
git push -u origin main
```

`.streamlit/secrets.toml`은 `.gitignore`에 포함되어 있어 절대 GitHub에 올라가지 않습니다.
API 키가 실수로 올라가지 않았는지 커밋 전에 한 번 확인해주세요.

## 3. Streamlit Community Cloud로 배포하기

1. [share.streamlit.io](https://share.streamlit.io) 접속 후 GitHub 계정으로 로그인
2. "New app" → 방금 올린 저장소 선택 → Main file path에 `app.py` 입력 → Deploy
3. 배포된 앱의 **Settings → Secrets**로 들어가서 아래 내용을 붙여넣기:

   ```toml
   ANTHROPIC_API_KEY = "sk-ant-본인의-키"
   ```

4. 저장하면 앱이 자동으로 재시작되며 바로 사용할 수 있습니다.

## 프로젝트 구조

```
design-eye/
├── app.py                 # 메인 Streamlit 앱 (화면 라우팅)
├── lib/
│   ├── ai_client.py        # Anthropic API 호출 (이미지 분석, 질문, 리디자인, 사전)
│   ├── schemas.py          # 분석 유형별 JSON 스키마 & 프롬프트
│   ├── render.py           # 분석 결과 카드 렌더링
│   └── storage.py          # 저장한 분석 로컬 JSON 저장/불러오기
├── data/                   # 저장된 분석이 쌓이는 폴더 (로컬 실행 시)
├── .streamlit/
│   ├── config.toml         # 테마 (흰색/연회색 배경 + 파란색 포인트)
│   └── secrets.toml.example
└── requirements.txt
```

## 참고 사항

- 이미지 분석과 질문 답변은 Claude(claude-sonnet-4-6)의 비전 기능을 사용합니다.
- **저장한 분석**은 `data/saved_analyses.json` 파일에 저장됩니다. Streamlit Community Cloud는
  파일 시스템이 재배포 시 초기화되므로, 장기 보관이 꼭 필요하다면 데이터베이스(예: Supabase,
  Firebase) 연동으로 교체하는 것을 권장합니다.
- API 키는 사용자 본인의 Anthropic 계정 키이며, 사용량에 따라 비용이 발생합니다.
