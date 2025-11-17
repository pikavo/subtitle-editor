import streamlit as st
import re
import io

# 페이지 설정
st.set_page_config(page_title="SRT 자막 편집기", layout="wide")

# 제목
st.markdown("# SRT 자막 편집기")

# 세션 상태 초기화
if 'korean_subtitles' not in st.session_state:
    st.session_state.korean_subtitles = []
if 'english_subtitles' not in st.session_state:
    st.session_state.english_subtitles = []
if 'edited_subtitles' not in st.session_state:
    st.session_state.edited_subtitles = {}

def detect_language_from_content(content):
    """파일 내용으로 언어 감지"""
    korean_chars = len([c for c in content if '\uAC00' <= c <= '\uD7A3'])
    english_chars = len([c for c in content if 'a' <= c.lower() <= 'z'])
    
    if korean_chars > english_chars * 0.3:
        return 'korean'
    elif english_chars > 0:
        return 'english'
    return 'unknown'

def extract_episode_info(filename):
    """파일명에서 에피소드 번호 추출"""
    match = re.search(r'[Ss](\d+)[Ee](\d+)', filename)
    if match:
        return f"S{match.group(1)}E{match.group(2)}"
    return None

def parse_srt(content):
    """SRT 파일 파싱"""
    if content.startswith('\ufeff'):
        content = content[1:]
    
    blocks = re.split(r'\n\s*\n', content.strip())
    subtitles = []
    
    for block in blocks:
        lines = block.strip().split('\n')
        if len(lines) >= 3:
            subtitles.append({
                'index': lines[0].strip(),
                'timecode': lines[1].strip(),
                'text': '\n'.join(lines[2:]).strip()
            })
    
    return subtitles

def generate_srt_content(subtitles):
    """편집된 자막을 SRT 형식으로 변환"""
    content = []
    for sub in subtitles:
        content.append(f"{sub['index']}")
        content.append(f"{sub['timecode']}")
        content.append(f"{sub['text']}")
        content.append("")  # 빈 줄
    
    return '\n'.join(content)

# 파일 업로드 섹션
col1, col2 = st.columns(2)

with col1:
    korean_file = st.file_uploader("한글 자막 파일 선택", type=['srt'], key='korean')

with col2:
    english_file = st.file_uploader("영어 자막 파일 선택", type=['srt'], key='english')

# 파일이 업로드되면 처리
if korean_file and english_file:
    # 한글 파일 처리
    korean_content = korean_file.read().decode('utf-8')
    korean_lang = detect_language_from_content(korean_content)
    
    if korean_lang == 'english':
        st.error("❌ 한글 자막 파일에 영어 자막이 선택되었습니다. 다시 선택해주세요.")
        st.stop()
    
    # 영어 파일 처리
    english_content = english_file.read().decode('utf-8')
    english_lang = detect_language_from_content(english_content)
    
    if english_lang == 'korean':
        st.error("❌ 영어 자막 파일에 한글 자막이 선택되었습니다. 다시 선택해주세요.")
        st.stop()
    
    # 에피소드 번호 확인
    korean_episode = extract_episode_info(korean_file.name)
    english_episode = extract_episode_info(english_file.name)
    
    if korean_episode and english_episode and korean_episode != english_episode:
        st.warning(f"⚠️ 회차 불일치: 한글({korean_episode}) vs 영어({english_episode})")
    
    # 자막 파싱
    st.session_state.korean_subtitles = parse_srt(korean_content)
    st.session_state.english_subtitles = parse_srt(english_content)
    
    st.success(f"✅ 자막 {len(st.session_state.korean_subtitles)}개를 불러왔습니다!")
    
    # 자막 편집 영역
    st.markdown("---")
    st.markdown("### 자막 편집")
    
    max_len = max(len(st.session_state.korean_subtitles), len(st.session_state.english_subtitles))
    
    for i in range(max_len):
        korean = st.session_state.korean_subtitles[i] if i < len(st.session_state.korean_subtitles) else {'index': '', 'timecode': '', 'text': ''}
        english = st.session_state.english_subtitles[i] if i < len(st.session_state.english_subtitles) else {'index': '', 'timecode': '', 'text': ''}
        
        # 구분선
        if i > 0:
            st.markdown("---")
        
        # 번호와 타임코드 표시
        st.markdown(f"**#{korean['index']}** | `{korean['timecode']}`")
        
        # 두 컬럼으로 한글/영어 자막 표시
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("**한글 자막**")
            st.text_area(
                "한글",
                value=korean['text'],
                height=80,
                disabled=True,
                key=f"kor_{i}",
                label_visibility="collapsed"
            )
        
        with col2:
            st.markdown("**영어 자막 (편집 가능)**")
            edited_text = st.text_area(
                "영어",
                value=english['text'],
                height=80,
                key=f"eng_{i}",
                label_visibility="collapsed"
            )
            
            # 편집된 내용 저장
            st.session_state.edited_subtitles[i] = {
                'index': english['index'],
                'timecode': english['timecode'],
                'text': edited_text
            }
    
    # 저장 버튼
    st.markdown("---")
    if st.button("💾 영어 자막 저장", type="primary"):
        # 편집된 자막을 SRT 형식으로 변환
        edited_subs = [st.session_state.edited_subtitles[i] for i in sorted(st.session_state.edited_subtitles.keys())]
        srt_content = generate_srt_content(edited_subs)
        
        # 다운로드 버튼 생성
        st.download_button(
            label="📥 SRT 파일 다운로드",
            data=srt_content,
            file_name="edited_subtitles.srt",
            mime="text/plain"
        )
        st.success("✅ 저장 완료! 위 버튼을 클릭하여 다운로드하세요.")

else:
    st.info("👆 한글 자막과 영어 자막 파일을 모두 업로드해주세요.")
