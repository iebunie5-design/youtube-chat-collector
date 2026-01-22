import streamlit as st
import gspread
from google.oauth2.service_account import Credentials
from googleapiclient.discovery import build
from datetime import datetime
import time
import json
import re

# 페이지 설정
st.set_page_config(
    page_title="YouTube 실시간 채팅 수집기",
    page_icon="📺",
    layout="wide"
)

st.title("📺 YouTube 실시간 채팅 → 구글 시트 저장")
st.markdown("---")

# 세션 상태 초기화
if 'collecting' not in st.session_state:
    st.session_state.collecting = False
if 'chat_messages' not in st.session_state:
    st.session_state.chat_messages = []
if 'total_collected' not in st.session_state:
    st.session_state.total_collected = 0

def extract_video_id(url):
    """YouTube URL에서 비디오 ID 추출"""
    patterns = [
        r'(?:youtube\.com\/watch\?v=|youtu\.be\/|youtube\.com\/live\/)([^&\n?]+)',
        r'youtube\.com\/embed\/([^&\n?]+)',
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None

def get_live_chat_id(youtube, video_id):
    """비디오 ID로 라이브 채팅 ID 가져오기"""
    try:
        request = youtube.videos().list(
            part="liveStreamingDetails",
            id=video_id
        )
        response = request.execute()
        
        if response['items']:
            live_details = response['items'][0].get('liveStreamingDetails', {})
            return live_details.get('activeLiveChatId')
    except Exception as e:
        st.error(f"라이브 채팅 ID 가져오기 실패: {e}")
    return None

def get_chat_messages(youtube, live_chat_id, page_token=None):
    """실시간 채팅 메시지 가져오기"""
    try:
        request = youtube.liveChatMessages().list(
            liveChatId=live_chat_id,
            part="snippet,authorDetails",
            pageToken=page_token,
            maxResults=200
        )
        response = request.execute()
        return response
    except Exception as e:
        st.error(f"채팅 메시지 가져오기 실패: {e}")
        return None

def setup_google_sheets(credentials_dict, spreadsheet_url):
    """구글 시트 설정"""
    try:
        scopes = [
            'https://www.googleapis.com/auth/spreadsheets',
            'https://www.googleapis.com/auth/drive'
        ]
        credentials = Credentials.from_service_account_info(credentials_dict, scopes=scopes)
        gc = gspread.authorize(credentials)
        
        # URL에서 스프레드시트 ID 추출
        sheet_id_match = re.search(r'/spreadsheets/d/([a-zA-Z0-9-_]+)', spreadsheet_url)
        if sheet_id_match:
            sheet_id = sheet_id_match.group(1)
            spreadsheet = gc.open_by_key(sheet_id)
            return spreadsheet.sheet1
        else:
            st.error("올바른 구글 시트 URL을 입력해주세요.")
            return None
    except Exception as e:
        st.error(f"구글 시트 연결 실패: {e}")
        return None

def save_to_sheet(sheet, messages):
    """채팅 메시지를 구글 시트에 저장"""
    try:
        rows = []
        for msg in messages:
            snippet = msg.get('snippet', {})
            author = msg.get('authorDetails', {})
            
            row = [
                snippet.get('publishedAt', ''),
                author.get('displayName', ''),
                snippet.get('displayMessage', ''),
                author.get('channelId', ''),
                'Yes' if author.get('isChatModerator', False) else 'No',
                'Yes' if author.get('isChatOwner', False) else 'No',
                'Yes' if author.get('isChatSponsor', False) else 'No'
            ]
            rows.append(row)
        
        if rows:
            sheet.append_rows(rows)
            return len(rows)
    except Exception as e:
        st.error(f"시트 저장 실패: {e}")
    return 0

# 사이드바 설정
with st.sidebar:
    st.header("⚙️ 설정")
    
    # API 키 입력
    youtube_api_key = st.text_input(
        "YouTube API 키",
        type="password",
        help="Google Cloud Console에서 발급받은 YouTube Data API v3 키"
    )
    
    # 서비스 계정 JSON 입력
    st.markdown("**서비스 계정 JSON**")
    service_account_json = st.text_area(
        "JSON 내용 붙여넣기",
        height=150,
        help="다운로드받은 JSON 파일의 전체 내용을 복사해서 붙여넣기"
    )
    
    st.markdown("---")
    st.markdown("""
    ### 📋 사용 방법
    1. YouTube API 키 입력
    2. 서비스 계정 JSON 붙여넣기
    3. 구글 시트 URL 입력
    4. YouTube 라이브 URL 입력
    5. '수집 시작' 클릭
    """)

# 메인 영역
col1, col2 = st.columns(2)

with col1:
    st.subheader("📊 구글 시트 설정")
    spreadsheet_url = st.text_input(
        "구글 시트 URL",
        placeholder="https://docs.google.com/spreadsheets/d/..."
    )
    
    if spreadsheet_url:
        st.info("💡 서비스 계정 이메일을 구글 시트에 편집자로 공유해야 합니다!")

with col2:
    st.subheader("📺 YouTube 라이브 설정")
    youtube_url = st.text_input(
        "YouTube 라이브 URL",
        placeholder="https://www.youtube.com/watch?v=... 또는 https://www.youtube.com/live/..."
    )
    
    if youtube_url:
        video_id = extract_video_id(youtube_url)
        if video_id:
            st.success(f"✅ 비디오 ID: {video_id}")
        else:
            st.error("❌ 올바른 YouTube URL을 입력해주세요.")

st.markdown("---")

# 수집 상태 표시
status_container = st.container()
col_btn1, col_btn2 = st.columns(2)

with col_btn1:
    start_btn = st.button("▶️ 수집 시작", type="primary", use_container_width=True)

with col_btn2:
    stop_btn = st.button("⏹️ 수집 중지", use_container_width=True)

# 실시간 현황 표시 영역
st.markdown("---")
st.subheader("📈 수집 현황")

metrics_col1, metrics_col2, metrics_col3 = st.columns(3)
with metrics_col1:
    total_metric = st.empty()
with metrics_col2:
    recent_metric = st.empty()
with metrics_col3:
    status_metric = st.empty()

# 최근 메시지 표시
st.subheader("💬 최근 채팅 메시지")
chat_display = st.empty()

# 수집 로직
if start_btn:
    # 입력값 검증
    if not youtube_api_key:
        st.error("YouTube API 키를 입력해주세요.")
    elif not service_account_json:
        st.error("서비스 계정 JSON을 입력해주세요.")
    elif not spreadsheet_url:
        st.error("구글 시트 URL을 입력해주세요.")
    elif not youtube_url:
        st.error("YouTube 라이브 URL을 입력해주세요.")
    else:
        try:
            # JSON 파싱
            credentials_dict = json.loads(service_account_json)
            
            # YouTube API 연결
            youtube = build('youtube', 'v3', developerKey=youtube_api_key)
            
            # 비디오 ID 추출
            video_id = extract_video_id(youtube_url)
            if not video_id:
                st.error("올바른 YouTube URL을 입력해주세요.")
            else:
                # 라이브 채팅 ID 가져오기
                live_chat_id = get_live_chat_id(youtube, video_id)
                
                if not live_chat_id:
                    st.error("이 영상은 현재 라이브 방송 중이 아니거나 채팅이 비활성화되어 있습니다.")
                else:
                    # 구글 시트 연결
                    sheet = setup_google_sheets(credentials_dict, spreadsheet_url)
                    
                    if sheet:
                        # 헤더 추가 (첫 행이 비어있으면)
                        try:
                            first_row = sheet.row_values(1)
                            if not first_row:
                                sheet.append_row([
                                    '시간', '작성자', '메시지', '채널ID', 
                                    '모더레이터', '방송주', '멤버십'
                                ])
                        except:
                            sheet.append_row([
                                '시간', '작성자', '메시지', '채널ID', 
                                '모더레이터', '방송주', '멤버십'
                            ])
                        
                        st.success("✅ 수집을 시작합니다!")
                        st.session_state.collecting = True
                        
                        page_token = None
                        collected_ids = set()
                        
                        # 수집 루프
                        while st.session_state.collecting:
                            response = get_chat_messages(youtube, live_chat_id, page_token)
                            
                            if response:
                                messages = response.get('items', [])
                                new_messages = []
                                
                                for msg in messages:
                                    msg_id = msg.get('id')
                                    if msg_id not in collected_ids:
                                        collected_ids.add(msg_id)
                                        new_messages.append(msg)
                                        st.session_state.chat_messages.append(msg)
                                
                                if new_messages:
                                    saved = save_to_sheet(sheet, new_messages)
                                    st.session_state.total_collected += saved
                                
                                # 메트릭 업데이트
                                total_metric.metric("총 수집", f"{st.session_state.total_collected}개")
                                recent_metric.metric("최근 수집", f"{len(new_messages)}개")
                                status_metric.metric("상태", "🟢 수집 중")
                                
                                # 최근 메시지 표시
                                recent_msgs = st.session_state.chat_messages[-10:]
                                chat_text = ""
                                for msg in reversed(recent_msgs):
                                    author = msg.get('authorDetails', {}).get('displayName', '')
                                    text = msg.get('snippet', {}).get('displayMessage', '')
                                    chat_text += f"**{author}**: {text}\n\n"
                                chat_display.markdown(chat_text)
                                
                                page_token = response.get('nextPageToken')
                                polling_interval = response.get('pollingIntervalMillis', 5000) / 1000
                                time.sleep(polling_interval)
                            else:
                                time.sleep(5)
                        
        except json.JSONDecodeError:
            st.error("서비스 계정 JSON 형식이 올바르지 않습니다.")
        except Exception as e:
            st.error(f"오류 발생: {e}")

if stop_btn:
    st.session_state.collecting = False
    status_metric.metric("상태", "🔴 중지됨")
    st.info("수집이 중지되었습니다.")

# 현재 상태 표시
total_metric.metric("총 수집", f"{st.session_state.total_collected}개")
recent_metric.metric("최근 수집", "0개")
if not st.session_state.collecting:
    status_metric.metric("상태", "⚪ 대기 중")
