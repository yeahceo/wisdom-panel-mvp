# Wisdom Panel MVP

1인 사업가의 아이디어를 네 지식 자료와 가상 고객 패널로 검증하는 로컬 MVP입니다.

GitHub: https://github.com/yeahceo/wisdom-panel-mvp

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/yeahceo/wisdom-panel-mvp)

## 실행

```powershell
cd "C:\Users\yejib\OneDrive\2026-1\wisdom-panel-mvp"
python app.py
```

브라우저에서 `http://127.0.0.1:8765` 를 엽니다. 포트가 사용 중이면 앱이 8766부터 순서대로 빈 포트를 찾습니다.

## 지식 소스

기본으로 아래 세 폴더를 읽습니다.

- `C:\Users\yejib\OneDrive\2026-1\04 new brain\김형환 교수님`
- `C:\Users\yejib\OneDrive\2026-1\04 new brain\다른 사람의 지식`
- `C:\Users\yejib\OneDrive\2026-1\04 new brain\책`
- `C:\Users\yejib\OneDrive\2026-1\04 new brain\넥씨오 클럽\01 고객인터뷰`

현재는 `.txt`, `.md`를 바로 읽고, `.pdf`는 `pypdf`가 설치되어 있을 때만 본문을 추출합니다.

## NVIDIA 한국인 페르소나

앱은 Hugging Face의 `nvidia/Nemotron-Personas-Korea` 데이터셋을 자동으로 일부 캐시합니다.
전체 데이터셋은 100만 행이고 약 2GB라서, MVP에서는 기본 300명을 `data/personas.db`에 저장한 뒤 토론에 사용합니다.
더 많이 캐시하려면 실행 전에 환경변수 `WISDOM_PANEL_PERSONA_CACHE_MIN` 값을 키우면 됩니다.

```powershell
$env:WISDOM_PANEL_PERSONA_CACHE_MIN="1000"
python app.py
```

## 다시 인덱싱

```powershell
python app.py --rebuild
```

또는 화면 오른쪽 위 새로고침 버튼을 누릅니다.

## GitHub + Render 배포

이 앱은 Python 백엔드가 필요해서 GitHub Pages만으로는 실행할 수 없습니다.
GitHub에 올린 뒤 Render, Railway, Fly.io 같은 Python 웹앱 호스팅에 연결하면 공개 URL을 만들 수 있습니다.

Render에서는 이 저장소를 연결하면 `render.yaml` 설정을 읽어 자동으로 배포할 수 있습니다.
배포 환경에는 로컬 OneDrive 지식 폴더가 없기 때문에 지식 문서는 비어 있을 수 있고, NVIDIA 페르소나 캐시는 자동으로 일부 생성됩니다.

## 다음 단계

- NVIDIA `Nemotron-Personas-Korea`를 SQLite로 연결해 실제 100만 페르소나 샘플링
- OpenAI/Claude/Gemini API를 붙여 더 자연스러운 다중 토론 생성
- 고객 인터뷰 폴더를 별도 컬렉션으로 분리하고 인터뷰 인사이트 태깅
- 리포트 PDF 저장과 공유 링크 생성
