# Coupang Shopping Shorts Automation

쿠팡 파트너스 상품 링크 및 이미지 URL을 입력하면 9:16 비율 세로 쇼핑 숏츠 슬라이드쇼 영상과 공정위 대가성 고지 문구가 포함된 유튜브 고정 댓글 메타데이터를 자동 렌더링하는 GitHub Actions 시스템입니다.

## 파일 구성
- `.github/workflows/generate_shorts.yml`: GitHub Actions 자동화 설정 (윈도우/맥 숨김폴더)
- `github_workflows/generate_shorts.yml`: 숨김폴더 표시가 안 될 때 확인용 일반 폴더 복사본
- `shorts_template.html`: 9:16 세로 숏츠전용 HTML/CSS 레이아웃 (Noto Sans KR 폰트 연결)
- `render_shorts.py`: gTTS 음성합성 & Playwright 캡처 & MoviePy 다중 슬라이드 줌인 렌더링 스크립트
- `requirements.txt`: 필요 파이썬 라이브러리

## 사용 방법
1. 파일 전체를 GitHub 저장소에 업로드합니다.
2. GitHub 저장소의 Actions 탭으로 이동합니다.
3. Generate Coupang Shopping Shorts 선택 후 Run workflow 클릭.
4. 쿠팡 단축 링크, 상품명, 가격, 상품 이미지 URL(여러 장은 쉼표 , 구분) 입력 후 실행.
5. 1~2분 뒤 완료되면 Artifacts에서 coupang-shorts-video ZIP 파일을 다운로드하여 shorts_result.mp4 영상과 youtube_metadata.txt 문구를 사용합니다.
