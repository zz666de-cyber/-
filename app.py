import base64
import io
import time

import streamlit as st
from PIL import Image

from lib import ai_client, storage
from lib.render import RENDERERS
from lib.schemas import TYPE_CONFIG
from lib.styles import inject as inject_css

st.set_page_config(page_title="Design Eye", page_icon="🎨", layout="centered")
inject_css()

# ---------------------------------------------------------------------------
# Session state defaults
# ---------------------------------------------------------------------------
defaults = {
    "page": "home",
    "analysis_type": None,
    "image_bytes": None,
    "image_b64": None,
    "media_type": None,
    "analysis": None,
    "chat_history": [],
    "search_query": "",
    "redesign_open": False,
    "redesign_feedback": None,
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v


def go(page, **kwargs):
    st.session_state.page = page
    for k, v in kwargs.items():
        st.session_state[k] = v


def resize_image(file_bytes: bytes, max_dim: int = 1100) -> tuple:
    img = Image.open(io.BytesIO(file_bytes))
    if img.mode not in ("RGB",):
        img = img.convert("RGB")
    w, h = img.size
    if max(w, h) > max_dim:
        if w >= h:
            new_w, new_h = max_dim, round(h * max_dim / w)
        else:
            new_h, new_w = max_dim, round(w * max_dim / h)
        img = img.resize((new_w, new_h))
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=86)
    data = buf.getvalue()
    return data, base64.b64encode(data).decode("utf-8")


# ---------------------------------------------------------------------------
# Home
# ---------------------------------------------------------------------------
def render_home():
    st.markdown('<div class="de-title">Design Eye</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="de-subtitle">오늘은 어떤 디자인을 읽어볼까요?</div>', unsafe_allow_html=True
    )
    st.session_state.search_query = st.text_input(
        "검색", placeholder="분석 유형 검색 (예: 패션, 로고, UX...)", label_visibility="collapsed"
    )

    cards = [
        ("design", TYPE_CONFIG["design"]["icon"] + "\n\n" + TYPE_CONFIG["design"]["label"]),
        ("fashion", TYPE_CONFIG["fashion"]["icon"] + "\n\n" + TYPE_CONFIG["fashion"]["label"]),
        ("logo", TYPE_CONFIG["logo"]["icon"] + "\n\n" + TYPE_CONFIG["logo"]["label"]),
        ("poster", TYPE_CONFIG["poster"]["icon"] + "\n\n" + TYPE_CONFIG["poster"]["label"]),
        ("uiux", TYPE_CONFIG["uiux"]["icon"] + "\n\n" + TYPE_CONFIG["uiux"]["label"]),
        ("art", TYPE_CONFIG["art"]["icon"] + "\n\n" + TYPE_CONFIG["art"]["label"]),
        ("dictionary", "📖\n\n디자인 사전"),
        ("saved", "💾\n\n저장한 분석"),
    ]
    query = st.session_state.search_query.strip()
    if query:
        cards = [c for c in cards if query in c[1]]

    cols = st.columns(2)
    for i, (key, label) in enumerate(cards):
        with cols[i % 2]:
            if st.button(label, key=f"home_{key}"):
                if key == "dictionary":
                    go("dictionary")
                elif key == "saved":
                    go("saved")
                else:
                    go("upload", analysis_type=key, image_bytes=None, image_b64=None, analysis=None, chat_history=[])
                st.rerun()


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------
def render_upload():
    cfg = TYPE_CONFIG[st.session_state.analysis_type]
    st.markdown(f'<div class="de-title">{cfg["icon"]} {cfg["label"]}</div>', unsafe_allow_html=True)
    if st.button("← 메인으로"):
        go("home")
        st.rerun()

    tab1, tab2 = st.tabs(["📷 카메라 촬영", "🖼️ 갤러리에서 선택"])
    file = None
    with tab1:
        cam = st.camera_input("사진 촬영", label_visibility="collapsed")
        if cam is not None:
            file = cam
    with tab2:
        up = st.file_uploader("이미지 업로드", type=["jpg", "jpeg", "png", "webp"], label_visibility="collapsed")
        if up is not None:
            file = up

    if file is not None:
        raw = file.getvalue()
        data, b64 = resize_image(raw)
        st.session_state.image_bytes = data
        st.session_state.image_b64 = b64
        st.session_state.media_type = "image/jpeg"
        st.image(data, use_container_width=True)
        if st.button("AI 분석 시작", type="primary"):
            go("loading")
            st.rerun()


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------
def render_loading():
    cfg = TYPE_CONFIG[st.session_state.analysis_type]
    img_b64 = base64.b64encode(st.session_state.image_bytes).decode("utf-8")
    st.markdown(
        f"""<div class="de-hero-wrap">
            <img src="data:image/jpeg;base64,{img_b64}" />
            <div class="de-scan-line"></div>
        </div>""",
        unsafe_allow_html=True,
    )
    placeholder = st.empty()
    placeholder.markdown(
        f'<div class="de-badge">{cfg["icon"]} {cfg["label"]}</div><p>AI가 디자인을 분석하고 있습니다.</p>',
        unsafe_allow_html=True,
    )

    try:
        with st.spinner(""):
            result = ai_client.analyze_image(
                st.session_state.image_b64, st.session_state.media_type, st.session_state.analysis_type
            )
        st.session_state.analysis = result
        st.session_state.chat_history = []
        go("result")
        st.rerun()
    except Exception as e:
        st.error(f"분석 중 문제가 발생했습니다: {e}")
        if st.button("다시 시도"):
            go("upload")
            st.rerun()
        if st.button("← 메인으로"):
            go("home")
            st.rerun()


# ---------------------------------------------------------------------------
# Result
# ---------------------------------------------------------------------------
def render_result():
    cfg = TYPE_CONFIG[st.session_state.analysis_type]
    a = st.session_state.analysis

    top_cols = st.columns([1, 1, 1])
    with top_cols[0]:
        if st.button("← 메인으로"):
            go("home")
            st.rerun()
    with top_cols[1]:
        if st.button("🔁 새 분석"):
            go("upload", image_bytes=None, image_b64=None, analysis=None, chat_history=[])
            st.rerun()
    with top_cols[2]:
        if st.button("💾 저장"):
            title = a.get("title") or a.get("overview", {}).get("design_type") or cfg["label"]
            thumb_b64 = base64.b64encode(st.session_state.image_bytes).decode("utf-8")
            storage.save_entry(st.session_state.analysis_type, title, a, thumb_b64)
            st.success("저장했습니다.")

    img_b64 = base64.b64encode(st.session_state.image_bytes).decode("utf-8")
    st.markdown(
        f'<div class="de-hero-wrap"><img src="data:image/jpeg;base64,{img_b64}" /></div>',
        unsafe_allow_html=True,
    )

    renderer = RENDERERS[cfg["schema"]]
    renderer(a)

    st.divider()
    st.subheader("🖌️ 당신이라면 어떻게 다시 디자인하시겠습니까?")
    with st.expander("리디자인 해보기", expanded=st.session_state.redesign_open):
        c1, c2, c3 = st.columns(3)
        color1 = c1.color_picker("색상 1", "#2F6FED")
        color2 = c2.color_picker("색상 2", "#FFFFFF")
        color3 = c3.color_picker("색상 3", "#1A1D23")
        font = st.selectbox("폰트 스타일", ["산세리프 (모던)", "세리프 (클래식)", "손글씨 (감성적)", "고딕 (강렬)"])
        layout_choice = st.radio("레이아웃", ["중앙 정렬", "좌측 정렬", "비대칭 구성", "그리드 기반"], horizontal=True)
        if st.button("AI에게 피드백 받기", key="redesign_btn"):
            changes = {"colors": [color1, color2, color3], "font": font, "layout": layout_choice}
            with st.spinner("AI가 리디자인을 검토하고 있습니다..."):
                st.session_state.redesign_feedback = ai_client.redesign_feedback(a, changes)
            st.session_state.redesign_open = True
    if st.session_state.redesign_feedback:
        st.info(st.session_state.redesign_feedback)

    st.divider()
    st.subheader("💬 AI에게 질문하기")
    for msg in st.session_state.chat_history:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
    question = st.chat_input("예: 왜 이 색을 사용했나요?")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        with st.spinner("생각 중..."):
            answer = ai_client.ask_followup(a, st.session_state.chat_history[:-1], question)
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        st.rerun()


# ---------------------------------------------------------------------------
# Dictionary
# ---------------------------------------------------------------------------
def render_dictionary():
    st.markdown('<div class="de-title">📖 디자인 사전</div>', unsafe_allow_html=True)
    if st.button("← 메인으로"):
        go("home")
        st.rerun()
    if "dict_cache" not in st.session_state:
        st.session_state.dict_cache = {}

    term = st.text_input("궁금한 디자인 용어를 입력하세요", placeholder="예: 게슈탈트, 그리드 시스템, 세리프...")
    if st.button("찾아보기", type="primary") and term.strip():
        with st.spinner("찾는 중..."):
            definition = ai_client.define_term(term.strip())
        st.session_state.dict_cache[term.strip()] = definition

    for t, d in reversed(list(st.session_state.dict_cache.items())):
        with st.container():
            st.markdown(f'<div class="de-card"><div class="de-card-title">{t}</div><p>{d}</p></div>', unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Saved
# ---------------------------------------------------------------------------
def render_saved():
    st.markdown('<div class="de-title">💾 저장한 분석</div>', unsafe_allow_html=True)
    if st.button("← 메인으로"):
        go("home")
        st.rerun()

    entries = storage.load_all()
    if not entries:
        st.caption("아직 저장한 분석이 없습니다.")
        return

    for e in entries:
        cfg = TYPE_CONFIG.get(e["type"], {"icon": "📁", "label": e["type"]})
        cols = st.columns([1, 3])
        with cols[0]:
            if e.get("thumbnail_b64"):
                st.image(base64.b64decode(e["thumbnail_b64"]), use_container_width=True)
        with cols[1]:
            st.markdown(f"**{cfg['icon']} {e['title']}**")
            st.caption(f"{cfg['label']} · {e['created_at']}")
            b1, b2 = st.columns(2)
            if b1.button("보기", key=f"view_{e['id']}"):
                st.session_state.analysis_type = e["type"]
                st.session_state.analysis = e["analysis"]
                st.session_state.image_bytes = base64.b64decode(e["thumbnail_b64"]) if e.get("thumbnail_b64") else None
                st.session_state.chat_history = []
                go("result")
                st.rerun()
            if b2.button("삭제", key=f"del_{e['id']}"):
                storage.delete_entry(e["id"])
                st.rerun()
        st.divider()


# ---------------------------------------------------------------------------
# Router
# ---------------------------------------------------------------------------
PAGES = {
    "home": render_home,
    "upload": render_upload,
    "loading": render_loading,
    "result": render_result,
    "dictionary": render_dictionary,
    "saved": render_saved,
}
PAGES[st.session_state.page]()
