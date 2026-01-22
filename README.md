# 📺 YouTube 실시간 채팅 → 구글 시트 저장 앱

YouTube 라이브 방송의 실시간 채팅을 자동으로 구글 시트에 저장하는 Streamlit 앱입니다.

## 🚀 Streamlit Cloud 배포 방법

### Step 1: GitHub 저장소 생성

1. [GitHub](https://github.com)에 로그인
2. 우측 상단 `+` → `New repository` 클릭
3. Repository name: `youtube-chat-collector`
4. Public 선택 → `Create repository` 클릭

### Step 2: 파일 업로드

1. 생성된 저장소에서 `Add file` → `Upload files` 클릭
2. `app.py`와 `requirements.txt` 파일 업로드
3. `Commit changes` 클릭

### Step 3: Streamlit Cloud 배포

1. [Streamlit Cloud](https://share.streamlit.io) 접속
2. GitHub 계정으로 로그인
3. `New app` 클릭
4. 저장소 선택: `youtube-chat-collector`
5. Branch: `main`
6. Main file path: `app.py`
7. `Deploy!` 클릭

## ⚙️ 사용 방법

### 1. 구글 시트 준비

1. [Google Sheets](https://sheets.google.com)에서 새 스프레드시트 생성
2. 서비스 계정 이메일을 편집자로 공유:
   - 시트 우측 상단 `공유` 클릭
   - 서비스 계정 이메일 입력: `youtube-chat-sheets@gen-lang-client-0305043194.iam.gserviceaccount.com`
   - 권한: `편집자` 선택
   - `보내기` 클릭

### 2. 앱에서 설정

1. **YouTube API 키**: Google Cloud Console에서 발급받은 키 입력
2. **서비스 계정 JSON**: 다운로드받은 JSON 파일 내용 전체 붙여넣기
3. **구글 시트 URL**: 공유 설정한 스프레드시트 URL 입력
4. **YouTube 라이브 URL**: 수집할 라이브 방송 URL 입력

### 3. 수집 시작

`수집 시작` 버튼 클릭 → 실시간으로 채팅이 구글 시트에 저장됩니다!

## 📊 저장되는 데이터

| 컬럼 | 설명 |
|------|------|
| 시간 | 메시지 작성 시간 |
| 작성자 | 채팅 작성자 닉네임 |
| 메시지 | 채팅 내용 |
| 채널ID | 작성자의 YouTube 채널 ID |
| 모더레이터 | 모더레이터 여부 |
| 방송주 | 방송 주인 여부 |
| 멤버십 | 채널 멤버십 여부 |

## ⚠️ 주의사항

- YouTube Data API는 일일 할당량이 있습니다 (기본 10,000 units)
- 라이브 방송 중인 영상만 채팅 수집이 가능합니다
- 서비스 계정 JSON은 절대 공개하지 마세요!

## 🔧 로컬 실행 방법

```bash
# 의존성 설치
pip install -r requirements.txt

# 앱 실행
streamlit run app.py
```
