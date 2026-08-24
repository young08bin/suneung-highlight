import streamlit as st
import pymupdf as fitz
import re
from collections import OrderedDict


# =========================================================
# 페이지 설정
# =========================================================

st.set_page_config(
    page_title="PDF 주석 영단어 추출기",
    page_icon="O",
    layout="wide",
    initial_sidebar_state="collapsed",
)


# =========================================================
# UI 디자인
# =========================================================

st.html("""
<style>

:root {
    --bg: #080b11;
    --surface: #0d1119;
    --surface-2: #111722;
    --line: rgba(255,255,255,0.075);
    --line-strong: rgba(255,255,255,0.13);

    --text: #f3f6fb;
    --text-soft: #b4bdca;
    --text-muted: #737e8d;

    --accent: #8cbcff;
    --accent-2: #55b7ff;
    --success: #81d8bc;
}


/* 전체 화면 */

.stApp {
    background:
        radial-gradient(
            circle at 50% -15%,
            rgba(74, 132, 214, 0.10),
            transparent 35%
        ),
        #080b11;
}

.block-container {
    max-width: 1180px;
    padding-top: 42px;
    padding-bottom: 70px;
}


/* 글꼴 */

html,
body,
[class*="css"] {
    font-family:
        Inter,
        "Pretendard",
        "Noto Sans KR",
        -apple-system,
        BlinkMacSystemFont,
        "Segoe UI",
        sans-serif;
}

p,
label,
span {
    color: var(--text-soft);
}


/* =========================================================
   HEADER
   ========================================================= */

.orbit-brand {
    color: #9ab5d8;
    font-size: 10px;
    font-weight: 700;
    letter-spacing: 0.20em;
    margin-bottom: 5px;
}

.orbit-title {
    color: var(--text);
    font-size: 30px;
    line-height: 1.15;
    font-weight: 750;
    letter-spacing: -0.045em;
}

.orbit-description {
    color: var(--text-muted);
    font-size: 13px;
    margin-top: 9px;
    margin-bottom: 38px;
}


/* =========================================================
   SECTION
   ========================================================= */

.section-label {
    color: #6f7c8d;
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 0.16em;
    margin-bottom: 10px;
}


/* =========================================================
   INPUT CARD
   ========================================================= */

.input-card {
    background: rgba(13,17,25,0.92);

    border: 1px solid var(--line);
    border-radius: 16px;

    padding: 24px;

    box-shadow:
        0 14px 40px rgba(0,0,0,0.16);
}

.input-title {
    color: var(--text);
    font-size: 16px;
    font-weight: 650;
    margin-bottom: 5px;
}

.input-description {
    color: var(--text-muted);
    font-size: 12px;
    margin-bottom: 18px;
}


/* =========================================================
   FILE UPLOADER
   ========================================================= */

[data-testid="stFileUploader"] {
    background: #0b0f16;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 14px;
}


/* =========================================================
   BUTTON
   ========================================================= */

.stButton > button {
    width: 100%;
    min-height: 50px;

    border-radius: 11px;

    border: 1px solid rgba(135,188,255,0.35);

    background:
        linear-gradient(
            180deg,
            rgba(80,140,210,0.24),
            rgba(55,100,158,0.20)
        );

    color: #edf5ff !important;

    font-size: 13px;
    font-weight: 700;

    transition:
        background 0.18s ease,
        border 0.18s ease,
        transform 0.18s ease;
}

.stButton > button:hover {
    background:
        linear-gradient(
            180deg,
            rgba(98,162,236,0.32),
            rgba(62,109,168,0.28)
        );

    border-color:
        rgba(145,200,255,0.58);

    transform: translateY(-1px);
}


/* =========================================================
   DOWNLOAD BUTTON
   ========================================================= */

.stDownloadButton > button {
    width: 100%;
    min-height: 46px;

    background: #0d121b;

    border: 1px solid var(--line);

    border-radius: 10px;

    color: #d9e1eb !important;

    font-size: 12px;
    font-weight: 650;
}

.stDownloadButton > button:hover {
    background: #121924;
    border-color: var(--line-strong);
}


/* =========================================================
   METRIC
   ========================================================= */

[data-testid="stMetric"] {
    background: #0d1119;
    border: 1px solid var(--line);
    border-radius: 13px;
    padding: 15px;
}

[data-testid="stMetricLabel"] {
    color: var(--text-muted) !important;
}

[data-testid="stMetricValue"] {
    color: var(--text) !important;
}


/* =========================================================
   SELECTBOX
   ========================================================= */

[data-baseweb="select"] > div {
    background: #0d121b !important;
    border-color: var(--line-strong) !important;
    border-radius: 10px !important;
    color: var(--text) !important;
}


/* =========================================================
   EXPANDER
   ========================================================= */

[data-testid="stExpander"] {
    background: #0d1119 !important;
    border: 1px solid var(--line) !important;
    border-radius: 11px !important;
    margin-bottom: 7px;
}


/* =========================================================
   CODE
   ========================================================= */

code {
    background: #111824 !important;
    color: #9bc9ff !important;
    border: 1px solid rgba(140,188,255,0.10);
    border-radius: 5px;
}


/* =========================================================
   STATUS
   ========================================================= */

.status-box {
    display: flex;
    align-items: center;
    justify-content: space-between;

    background: #0d1119;

    border: 1px solid var(--line);

    border-radius: 13px;

    padding: 16px 18px;

    margin: 20px 0 24px 0;
}

.status-left {
    display: flex;
    align-items: center;
    gap: 10px;
}

.status-dot {
    width: 7px;
    height: 7px;

    border-radius: 50%;

    background: var(--success);

    box-shadow:
        0 0 10px rgba(129,216,188,0.45);
}

.status-text {
    color: #c4ceda;
    font-size: 12px;
    font-weight: 600;
}

.status-code {
    color: #667486;

    font-family:
        "SFMono-Regular",
        Consolas,
        monospace;

    font-size: 10px;
    letter-spacing: 0.06em;
}


/* =========================================================
   RESULT HEADER
   ========================================================= */

.result-header {
    margin-top: 40px;
    margin-bottom: 18px;
}

.result-title {
    color: var(--text);
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.025em;
}

.result-subtitle {
    color: var(--text-muted);
    font-size: 11px;
    margin-top: 4px;
}


/* =========================================================
   FOOTER
   ========================================================= */

.footer {
    margin-top: 60px;
    padding-top: 18px;

    border-top: 1px solid var(--line);

    color: #465260;

    text-align: center;

    font-size: 9px;
    letter-spacing: 0.16em;
}


/* =========================================================
   DIVIDER
   ========================================================= */

hr {
    border-color: var(--line) !important;
}


/* =========================================================
   SCROLLBAR
   ========================================================= */

::-webkit-scrollbar {
    width: 7px;
}

::-webkit-scrollbar-track {
    background: #080b11;
}

::-webkit-scrollbar-thumb {
    background: #293341;
    border-radius: 10px;
}

</style>
""")


# =========================================================
# 텍스트 유틸리티
# =========================================================

def normalize_text(text):
    if not text:
        return ""

    text = text.replace("\u00a0", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def normalize_key(text):
    text = normalize_text(text).lower()
    text = re.sub(r"[^\w\s'-]", "", text)

    return text


# =========================================================
# 색상 처리
# =========================================================

def normalize_color(color):
    """
    PDF의 색상값을 0~1 범위 RGB로 변환.
    """
    if not color:
        return None

    try:
        values = tuple(
            float(x)
            for x in color[:3]
        )

        if len(values) != 3:
            return None

        if max(values) > 1:
            values = tuple(
                value / 255
                for value in values
            )

        return values

    except Exception:
        return None


def color_distance(color1, color2):
    """
    두 RGB 색상의 거리.
    """
    if color1 is None or color2 is None:
        return 999.0

    return (
        sum(
            (a - b) ** 2
            for a, b in zip(
                color1,
                color2
            )
        )
        ** 0.5
    )


def get_annotation_color(annotation):
    """
    Highlight annotation의 stroke 색상.
    """
    try:
        colors = annotation.colors

        if not colors:
            return None

        color = colors.get("stroke")

        return normalize_color(color)

    except Exception:
        return None


def color_name_from_rgb(color):
    """
    RGB를 사람이 알아보기 쉬운 색상명으로 변환.
    정확한 색상명보다는 UI 표시용.
    """

    if color is None:
        return "색상 정보 없음"

    r, g, b = color

    if r > 0.75 and g > 0.75 and b < 0.55:
        return "노란색"

    if r < 0.55 and g > 0.70 and b < 0.65:
        return "초록색"

    if r < 0.55 and g > 0.65 and b > 0.70:
        return "청록색"

    if r < 0.55 and g < 0.70 and b > 0.70:
        return "파란색"

    if r > 0.75 and g < 0.65 and b > 0.70:
        return "분홍색"

    if r > 0.80 and g > 0.45 and b < 0.40:
        return "주황색"

    if r > 0.60 and g < 0.60 and b > 0.60:
        return "보라색"

    return "기타"


# =========================================================
# PDF 텍스트
# =========================================================

def get_page_words(page):

    words = page.get_text(
        "words",
        sort=True
    )

    return sorted(
        words,
        key=lambda word: (
            word[5],
            word[6],
            word[7]
        )
    )


def word_center_inside(word, rect):
    """
    단어 중심점이 Highlight 영역 안에 있는지.
    """

    center_x = (
        word[0] + word[2]
    ) / 2

    center_y = (
        word[1] + word[3]
    ) / 2

    return (
        rect.x0 - 1 <= center_x <= rect.x1 + 1
        and
        rect.y0 - 1 <= center_y <= rect.y1 + 1
    )


def get_highlighted_words(page, annotation):

    rect = annotation.rect

    words = get_page_words(page)

    selected = [
        word
        for word in words
        if word_center_inside(
            word,
            rect
        )
    ]

    return selected


def reconstruct_words(words):

    if not words:
        return ""

    words = sorted(
        words,
        key=lambda word: (
            word[1],
            word[0]
        )
    )

    return normalize_text(
        " ".join(
            word[4]
            for word in words
        )
    )


def extract_highlight_text(
    page,
    annotation
):

    words = get_highlighted_words(
        page,
        annotation
    )

    if not words:
        return ""

    return reconstruct_words(
        words
    )


def get_annotation_content(annotation):

    try:

        content = annotation.info.get(
            "content",
            ""
        )

        return normalize_text(
            content
        )

    except Exception:

        return ""


# =========================================================
# 문장 판단
# =========================================================

def split_sentences(text):

    text = normalize_text(text)

    if not text:
        return []

    return [
        normalize_text(part)
        for part in re.split(
            r'(?<=[.!?])\s+(?=[A-Z"\'])',
            text
        )
        if normalize_text(part)
    ]


def looks_like_sentence(text):

    text = normalize_text(text)

    if not text:
        return False

    words = text.split()

    # 너무 짧으면 문장 아님
    if len(words) < 4:
        return False

    # 선지 번호나 선택지 표시
    if re.match(
        r"^(?:"
        r"[A-Ea-e][.)]"
        r"|[\(\[]?[1-9][.)\]]?"
        r"|[①②③④⑤]"
        r")\s*",
        text
    ):
        return False

    # 문장 종결부호
    if re.search(
        r"[.!?][\"']?$",
        text
    ):
        return True

    # 긴 문장에서 동사 포함 여부
    verbs = {
        "is", "are", "was", "were",
        "be", "been", "being",
        "has", "have", "had",
        "does", "do", "did",
        "can", "could",
        "will", "would",
        "may", "might",
        "must", "should",
        "shows", "show",
        "means", "mean",
        "makes", "make",
        "allows", "allow",
        "requires", "require",
        "provides", "provide",
        "increases", "increase",
        "decreases", "decrease"
    }

    cleaned = [
        word.lower().strip(
            ".,!?;:"
        )
        for word in words
    ]

    return (
        len(words) >= 7
        and
        any(
            verb in cleaned
            for verb in verbs
        )
    )


def find_context_sentence(
    page,
    annotation
):

    highlighted_words = (
        get_highlighted_words(
            page,
            annotation
        )
    )

    if not highlighted_words:
        return ""

    all_words = get_page_words(page)

    target_block = highlighted_words[0][5]
    target_line = highlighted_words[0][6]

    line_words = [
        word
        for word in all_words
        if word[5] == target_block
        and word[6] == target_line
    ]

    if not line_words:
        return ""

    line_text = reconstruct_words(
        line_words
    )

    if not line_text:
        return ""

    highlighted_text = reconstruct_words(
        highlighted_words
    )

    sentences = split_sentences(
        line_text
    )

    # 줄 전체가 하나의 문장
    if len(sentences) == 1:

        candidate = sentences[0]

        if looks_like_sentence(
            candidate
        ):
            return candidate

        return ""

    # 여러 문장이 한 줄에 있는 경우
    target_tokens = set(
        normalize_key(
            highlighted_text
        ).split()
    )

    best_sentence = ""
    best_score = 0

    for sentence in sentences:

        sentence_tokens = set(
            normalize_key(
                sentence
            ).split()
        )

        score = len(
            target_tokens
            &
            sentence_tokens
        )

        if score > best_score:
            best_score = score
            best_sentence = sentence

    if (
        best_sentence
        and
        looks_like_sentence(
            best_sentence
        )
    ):
        return best_sentence

    return ""


# =========================================================
# PDF 분석
# =========================================================

def analyze_pdf(
    pdf_bytes,
    selected_color
):

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    results = []

    annotation_counts = {}

    discovered_colors = {}

    total_highlights = 0
    color_matched_highlights = 0

    for page_number, page in enumerate(
        doc,
        start=1
    ):

        annotations = page.annots()

        if annotations is None:
            continue

        for annotation_index, annotation in enumerate(
            annotations
        ):

            annotation_type = (
                annotation.type
            )

            if not annotation_type:
                continue

            type_name = annotation_type[1]

            annotation_counts[type_name] = (
                annotation_counts.get(
                    type_name,
                    0
                ) + 1
            )

            # Highlight만 대상으로 한다.
            if type_name.lower() != "highlight":
                continue

            total_highlights += 1

            annotation_color = (
                get_annotation_color(
                    annotation
                )
            )

            color_label = (
                color_name_from_rgb(
                    annotation_color
                )
            )

            if annotation_color is not None:

                discovered_colors[
                    color_label
                ] = (
                    discovered_colors.get(
                        color_label,
                        0
                    ) + 1
                )

            # -------------------------------------------------
            # 선택한 색상만 통과
            # -------------------------------------------------

            if annotation_color is None:
                continue

            # 선택 색상과의 RGB 거리
            if color_distance(
                annotation_color,
                selected_color
            ) > 0.45:
                continue

            color_matched_highlights += 1

            # -------------------------------------------------
            # Highlight 텍스트
            # -------------------------------------------------

            expression = (
                extract_highlight_text(
                    page,
                    annotation
                )
            )

            if not expression:

                expression = (
                    get_annotation_content(
                        annotation
                    )
                )

            expression = normalize_text(
                expression
            )

            if not expression:
                continue

            # -------------------------------------------------
            # 해당 문장
            # -------------------------------------------------

            sentence = (
                find_context_sentence(
                    page,
                    annotation
                )
            )

            results.append(
                {
                    "page": page_number,
                    "highlight": expression,
                    "sentence": sentence,
                    "annotation_index": annotation_index,
                    "color": annotation_color,
                    "color_name": color_label,
                }
            )

    doc.close()

    return (
        results,
        annotation_counts,
        discovered_colors,
        total_highlights,
        color_matched_highlights,
    )


def remove_duplicates(results):

    unique = OrderedDict()

    for item in results:

        key = normalize_key(
            item["highlight"]
        )

        if not key:
            continue

        if key not in unique:
            unique[key] = item

    return list(
        unique.values()
    )


# =========================================================
# 색상 탐색
# =========================================================

def discover_pdf_colors(pdf_bytes):

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    colors = {}

    for page in doc:

        annotations = page.annots()

        if annotations is None:
            continue

        for annotation in annotations:

            if (
                not annotation.type
                or
                annotation.type[1].lower()
                != "highlight"
            ):
                continue

            color = get_annotation_color(
                annotation
            )

            if color is None:
                continue

            # 소수점 차이로 같은 색상이
            # 여러 개로 표시되는 것을 방지
            normalized = tuple(
                round(value, 2)
                for value in color
            )

            label = color_name_from_rgb(
                normalized
            )

            if label not in colors:
                colors[label] = {
                    "rgb": normalized,
                    "count": 0
                }

            colors[label]["count"] += 1

    doc.close()

    return colors


# =========================================================
# AI / QUIZLET EXPORT
# =========================================================

def create_ai_text(results):

    lines = []

    lines.append(
        "수능 영어 어휘·구문 AI 분석 자료"
    )

    lines.append("=" * 60)
    lines.append("")

    lines.append(
        "분석 규칙:"
    )

    lines.append(
        "1. Highlight된 항목만 분석한다."
    )

    lines.append(
        "2. 해당 문장이 제공된 경우 문맥상의 의미를 우선한다."
    )

    lines.append(
        "3. 구문·숙어·동사구는 전체 표현을 우선한다."
    )

    lines.append(
        "4. 문장이 없으면 Highlight 자체의 의미를 분석한다."
    )

    lines.append("")

    for index, item in enumerate(
        results,
        start=1
    ):

        lines.append(
            f"[{index}]"
        )

        lines.append(
            f"Highlight: {item['highlight']}"
        )

        lines.append(
            f"페이지: {item['page']}"
        )

        if item["sentence"]:

            lines.append(
                f"해당 문장: {item['sentence']}"
            )

        else:

            lines.append(
                "해당 문장: 없음"
            )

        lines.append("")

        lines.append("-" * 60)

        lines.append("")

    return "\n".join(
        lines
    )


def create_quizlet_template(results):

    return "\n".join(
        item["highlight"] + "\t"
        for item in results
    )


# =========================================================
# HEADER
# =========================================================

st.html("""
<div>

    <div class="orbit-brand">
        ORBIT / INTELLIGENCE
    </div>

    <div class="orbit-title">
        PDF 주석 영단어 추출기
    </div>

</div>

<div class="orbit-description">
    PDF Highlight Extraction · Context Detection · Vocabulary Preparation
</div>
""")


# =========================================================
# 업로드
# =========================================================

st.html("""
<div class="input-card">

    <div class="section-label">
        DOCUMENT INPUT
    </div>

    <div class="input-title">
        영어 지문 PDF를 업로드하세요
    </div>

    <div class="input-description">
        PDF 내부의 Highlight annotation을 분석하여
        표시된 단어와 필요한 문장을 추출합니다.
    </div>

</div>
""")


uploaded_file = st.file_uploader(
    "PDF 파일",
    type=["pdf"],
    label_visibility="collapsed"
)


if uploaded_file is None:

    st.html("""
    <div class="status-box">

        <div class="status-left">

            <div class="status-dot"></div>

            <div class="status-text">
                분석 시스템 준비 완료
            </div>

        </div>

        <div class="status-code">
            WAITING FOR INPUT
        </div>

    </div>
    """)

    st.stop()


# =========================================================
# 파일 정보
# =========================================================

pdf_bytes = uploaded_file.getvalue()

file_size_mb = (
    len(pdf_bytes)
    / 1024
    / 1024
)

try:

    temp_doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    page_count = len(temp_doc)

    temp_doc.close()

except Exception as error:

    st.error(
        f"PDF를 열 수 없습니다: {error}"
    )

    st.stop()


st.html(f"""
<div class="status-box">

    <div class="status-left">

        <div class="status-dot"></div>

        <div class="status-text">
            {uploaded_file.name}
        </div>

    </div>

    <div class="status-code">
        {page_count:,} PAGES · {file_size_mb:.2f} MB
    </div>

</div>
""")


# =========================================================
# 색상 자동 탐색
# =========================================================

with st.spinner(
    "PDF에서 Highlight 색상을 확인하는 중..."
):

    discovered_colors = (
        discover_pdf_colors(
            pdf_bytes
        )
    )


st.markdown(
    "#### 추출할 Highlight 색상"
)

st.caption(
    "PDF에서 실제로 발견된 Highlight 색상만 표시합니다."
)


if discovered_colors:

    color_options = list(
        discovered_colors.keys()
    )

    # 첫 번째 색상을 기본값
    default_color_index = 0

    selected_color_name = st.selectbox(
        "Highlight 색상",
        color_options,
        index=default_color_index,
        label_visibility="collapsed"
    )

    selected_color = (
        discovered_colors[
            selected_color_name
        ]["rgb"]
    )

    selected_count = (
        discovered_colors[
            selected_color_name
        ]["count"]
    )

    st.caption(
        f"선택한 색상: "
        f"**{selected_color_name}** "
        f"· 발견된 Highlight "
        f"**{selected_count:,}개**"
    )

else:

    st.warning(
        "PDF에서 색상 정보를 읽을 수 있는 Highlight를 찾지 못했습니다."
    )

    st.stop()


# =========================================================
# 기본 문서 정보
# =========================================================

c1, c2, c3 = st.columns(3)

with c1:

    st.metric(
        "페이지",
        f"{page_count:,}"
    )

with c2:

    st.metric(
        "파일 크기",
        f"{file_size_mb:.2f} MB"
    )

with c3:

    st.metric(
        "선택 색상",
        selected_color_name
    )


# =========================================================
# 분석 시작
# =========================================================

st.markdown("")

if st.button(
    "분석 시작",
    type="primary",
    use_container_width=True
):

    progress = st.progress(
        0,
        text="문서 구조를 확인하는 중..."
    )

    try:

        progress.progress(
            25,
            text="Highlight annotation을 찾는 중..."
        )

        (
            results,
            annotation_counts,
            discovered_colors_after,
            total_highlights,
            color_matched_highlights,
        ) = analyze_pdf(
            pdf_bytes,
            selected_color
        )

        progress.progress(
            70,
            text="표시된 단어와 문장을 정리하는 중..."
        )

        unique_results = (
            remove_duplicates(
                results
            )
        )

        progress.progress(
            100,
            text="분석 완료"
        )

        st.session_state["results"] = (
            unique_results
        )

        st.session_state["annotation_counts"] = (
            annotation_counts
        )

        st.session_state["total_highlights"] = (
            total_highlights
        )

        st.session_state["color_matched_highlights"] = (
            color_matched_highlights
        )

        st.session_state["selected_color_name"] = (
            selected_color_name
        )

    except Exception as error:

        st.error(
            f"분석 중 오류가 발생했습니다.\n\n{error}"
        )

        st.stop()


# =========================================================
# 결과
# =========================================================

if "results" in st.session_state:

    results = st.session_state["results"]

    annotation_counts = (
        st.session_state["annotation_counts"]
    )

    total_highlights = (
        st.session_state["total_highlights"]
    )

    color_matched_highlights = (
        st.session_state[
            "color_matched_highlights"
        ]
    )

    selected_color_name = (
        st.session_state[
            "selected_color_name"
        ]
    )

    sentence_count = sum(
        1
        for item in results
        if item["sentence"]
    )

    highlight_only_count = (
        len(results)
        - sentence_count
    )


    st.html("""
    <div class="result-header">

        <div class="result-title">
            추출 결과
        </div>

        <div class="result-subtitle">
            선택한 색상의 Highlight만 분석되었습니다.
        </div>

    </div>
    """)


    # =====================================================
    # 통계
    # =====================================================

    c1, c2, c3, c4 = st.columns(4)

    with c1:

        st.metric(
            "전체 Highlight",
            f"{total_highlights:,}"
        )

    with c2:

        st.metric(
            "선택 색상",
            f"{color_matched_highlights:,}"
        )

    with c3:

        st.metric(
            "중복 제거 후",
            f"{len(results):,}"
        )

    with c4:

        st.metric(
            "문장 연결",
            f"{sentence_count:,}"
        )


    st.markdown("")


    # =====================================================
    # 결과 목록
    # =====================================================

    for index, item in enumerate(
        results,
        start=1
    ):

        title = (
            f"{index:04d}   "
            f"p.{item['page']}   "
            f"{item['highlight']}"
        )

        with st.expander(title):

            st.markdown(
                "**표시된 단어 / 구문**"
            )

            st.code(
                item["highlight"],
                language=None
            )

            if item["sentence"]:

                st.markdown(
                    "**해당 문장**"
                )

                st.write(
                    item["sentence"]
                )

            else:

                st.caption(
                    "문장으로 확정하지 않고 "
                    "표시된 단어/구문만 보존했습니다."
                )


    # =====================================================
    # 다운로드
    # =====================================================

    st.markdown(
        "#### 데이터 내보내기"
    )

    st.caption(
        "추출된 자료를 AI 분석용 파일로 저장합니다."
    )

    ai_text = create_ai_text(
        results
    )

    quizlet_template = (
        create_quizlet_template(
            results
        )
    )

    d1, d2 = st.columns(2)

    with d1:

        st.download_button(
            label="AI 분석용 TXT",
            data=ai_text.encode(
                "utf-8"
            ),
            file_name="ORBIT_AI_분석자료.txt",
            mime="text/plain",
            use_container_width=True
        )

    with d2:

        st.download_button(
            label="Quizlet 템플릿",
            data=quizlet_template.encode(
                "utf-8"
            ),
            file_name="ORBIT_Quizlet_템플릿.txt",
            mime="text/plain",
            use_container_width=True
        )


    # =====================================================
    # 진단
    # =====================================================

    with st.expander(
        "PDF 주석 진단 정보"
    ):

        st.caption(
            "Highlight 이외의 주석은 실제 추출 대상에서 제외됩니다."
        )

        for name, count in annotation_counts.items():

            st.write(
                f"{name}  ·  {count:,}개"
            )


    # =====================================================
    # AI 미리보기
    # =====================================================

    with st.expander(
        "AI 분석용 데이터 미리보기"
    ):

        st.text_area(
            "AI 분석 자료",
            value=ai_text,
            height=420,
            label_visibility="collapsed"
        )


# =========================================================
# FOOTER
# =========================================================

st.html("""
<div class="footer">
    ORBIT / INTELLIGENCE · PDF ANNOTATION EXTRACTION SYSTEM
</div>
""")
