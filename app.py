import streamlit as st
import pymupdf as fitz
import re
import json
import time
from collections import OrderedDict

# Gemini
from google import genai
from google.genai import types


# =========================================================
# 기본 설정
# =========================================================

st.set_page_config(
    page_title="PDF 주석 영단어 추출기",
    page_icon="O",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# AI 관련 설정
AI_MODEL = "gemini-2.5-flash"
AI_BATCH_SIZE = 40
AI_DELAY_SECONDS = 6


# =========================================================
# UI
# =========================================================

st.html("""
<style>

:root {
    --bg: #080b11;
    --surface: #0d1119;
    --line: rgba(255,255,255,0.075);
    --line-strong: rgba(255,255,255,0.13);
    --text: #f3f6fb;
    --text-soft: #b4bdca;
    --text-muted: #737e8d;
    --accent: #8cbcff;
    --success: #81d8bc;
}

.stApp {
    background:
        radial-gradient(
            circle at 50% -15%,
            rgba(74,132,214,0.10),
            transparent 35%
        ),
        #080b11;
}

.block-container {
    max-width: 1180px;
    padding-top: 42px;
    padding-bottom: 70px;
}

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

.input-card {
    background: rgba(13,17,25,0.92);
    border: 1px solid var(--line);
    border-radius: 16px;
    padding: 24px;
}

.section-label {
    color: #6f7c8d;
    font-size: 10px;
    font-weight: 750;
    letter-spacing: 0.16em;
    margin-bottom: 10px;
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

[data-testid="stFileUploader"] {
    background: #0b0f16;
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 14px;
}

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
}

.stButton > button:hover {
    border-color: rgba(145,200,255,0.58);
}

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

[data-testid="stExpander"] {
    background: #0d1119 !important;
    border: 1px solid var(--line) !important;
    border-radius: 11px !important;
}

[data-baseweb="select"] > div {
    background: #0d121b !important;
    border-color: var(--line-strong) !important;
    border-radius: 10px !important;
}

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
    box-shadow: 0 0 10px rgba(129,216,188,0.45);
}

.status-text {
    color: #c4ceda;
    font-size: 12px;
    font-weight: 600;
}

.status-code {
    color: #667486;
    font-family: Consolas, monospace;
    font-size: 10px;
}

hr {
    border-color: var(--line) !important;
}

.footer {
    margin-top: 60px;
    padding-top: 18px;
    border-top: 1px solid var(--line);
    color: #465260;
    text-align: center;
    font-size: 9px;
    letter-spacing: 0.16em;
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
# 색상
# =========================================================

def normalize_color(color):
    if not color:
        return None

    try:
        values = tuple(float(x) for x in color[:3])

        if len(values) != 3:
            return None

        if max(values) > 1:
            values = tuple(x / 255 for x in values)

        return values

    except Exception:
        return None


def color_distance(c1, c2):
    if c1 is None or c2 is None:
        return 999.0

    return (
        sum(
            (a - b) ** 2
            for a, b in zip(c1, c2)
        )
        ** 0.5
    )


def get_annotation_color(annotation):
    try:
        colors = annotation.colors

        if not colors:
            return None

        return normalize_color(
            colors.get("stroke")
        )

    except Exception:
        return None


def color_name_from_rgb(color):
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
                or annotation.type[1].lower() != "highlight"
            ):
                continue

            color = get_annotation_color(annotation)

            if color is None:
                continue

            rgb = tuple(
                round(x, 2)
                for x in color
            )

            key = str(rgb)

            if key not in colors:
                colors[key] = {
                    "rgb": rgb,
                    "name": color_name_from_rgb(rgb),
                    "count": 0,
                }

            colors[key]["count"] += 1

    doc.close()

    return colors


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
        key=lambda x: (
            x[5],
            x[6],
            x[7]
        )
    )


def word_center_inside(word, rect):
    cx = (word[0] + word[2]) / 2
    cy = (word[1] + word[3]) / 2

    return (
        rect.x0 - 1 <= cx <= rect.x1 + 1
        and
        rect.y0 - 1 <= cy <= rect.y1 + 1
    )


def get_highlighted_words(page, annotation):
    rect = annotation.rect
    words = get_page_words(page)

    return [
        word
        for word in words
        if word_center_inside(word, rect)
    ]


def reconstruct_words(words):
    if not words:
        return ""

    words = sorted(
        words,
        key=lambda x: (x[1], x[0])
    )

    return normalize_text(
        " ".join(
            x[4]
            for x in words
        )
    )


def extract_highlight_text(page, annotation):
    words = get_highlighted_words(
        page,
        annotation
    )

    if not words:
        return ""

    return reconstruct_words(words)


def get_annotation_content(annotation):
    try:
        return normalize_text(
            annotation.info.get(
                "content",
                ""
            )
        )
    except Exception:
        return ""


# =========================================================
# 문장
# =========================================================

def split_sentences(text):
    text = normalize_text(text)

    if not text:
        return []

    parts = re.split(
        r'(?<=[.!?])\s+(?=[A-Z"\'])',
        text
    )

    return [
        normalize_text(x)
        for x in parts
        if normalize_text(x)
    ]


def looks_like_sentence(text):
    text = normalize_text(text)

    if not text:
        return False

    words = text.split()

    if len(words) < 4:
        return False

    if re.match(
        r"^(?:"
        r"[A-Ea-e][.)]"
        r"|[\(\[]?[1-9][.)\]]?"
        r"|[①②③④⑤]"
        r")\s*",
        text
    ):
        return False

    if re.search(
        r"[.!?][\"']?$",
        text
    ):
        return True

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
    }

    cleaned = [
        x.lower().strip(".,!?;:")
        for x in words
    ]

    return (
        len(words) >= 7
        and any(
            verb in cleaned
            for verb in verbs
        )
    )


def find_context_sentence(page, annotation):
    highlighted_words = get_highlighted_words(
        page,
        annotation
    )

    if not highlighted_words:
        return ""

    all_words = get_page_words(page)

    block = highlighted_words[0][5]
    line = highlighted_words[0][6]

    line_words = [
        word
        for word in all_words
        if word[5] == block
        and word[6] == line
    ]

    if not line_words:
        return ""

    line_text = reconstruct_words(
        line_words
    )

    highlighted_text = reconstruct_words(
        highlighted_words
    )

    if not line_text:
        return ""

    sentences = split_sentences(
        line_text
    )

    if len(sentences) == 1:

        candidate = sentences[0]

        if looks_like_sentence(candidate):
            return candidate

        return ""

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
        and looks_like_sentence(
            best_sentence
        )
    ):
        return best_sentence

    return ""


# =========================================================
# PDF 분석
# =========================================================

def extract_highlights(
    pdf_bytes,
    selected_rgb
):

    doc = fitz.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    results = []

    total_highlights = 0
    selected_count = 0

    annotation_counts = {}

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

            if not annotation.type:
                continue

            type_name = annotation.type[1]

            annotation_counts[type_name] = (
                annotation_counts.get(
                    type_name,
                    0
                ) + 1
            )

            if type_name.lower() != "highlight":
                continue

            total_highlights += 1

            annotation_rgb = get_annotation_color(
                annotation
            )

            if annotation_rgb is None:
                continue

            if color_distance(
                annotation_rgb,
                selected_rgb
            ) > 0.45:
                continue

            selected_count += 1

            expression = extract_highlight_text(
                page,
                annotation
            )

            if not expression:
                expression = get_annotation_content(
                    annotation
                )

            expression = normalize_text(
                expression
            )

            if not expression:
                continue

            sentence = find_context_sentence(
                page,
                annotation
            )

            results.append(
                {
                    "page": page_number,
                    "highlight": expression,
                    "sentence": sentence,
                    "annotation_index": annotation_index,
                }
            )

    doc.close()

    return (
        results,
        annotation_counts,
        total_highlights,
        selected_count,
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

    return list(unique.values())


# =========================================================
# AI
# =========================================================

def get_gemini_client():
    try:
        api_key = st.secrets["GEMINI_API_KEY"]
    except Exception:
        return None

    if not api_key:
        return None

    return genai.Client(
        api_key=api_key
    )


def build_ai_prompt(batch):
    """
    AI 요청을 짧게 유지한다.
    """

    lines = []

    lines.append(
        "수능 영어 어휘 분석을 수행하라."
    )

    lines.append(
        "각 입력 항목의 Highlight만 분석 대상으로 사용하라."
    )

    lines.append(
        "문장이 있으면 그 문맥에서 사용된 의미를 최우선으로 선택하라."
    )

    lines.append(
        "구문·숙어·동사구·전치사 결합 표현은 전체 표현의 의미를 우선하라."
    )

    lines.append(
        "사전의 모든 의미를 나열하지 말고 수능에서 유용한 대표 의미를 1~3개만 제시하라."
    )

    lines.append(
        "서로 비슷한 의미는 하나로 합쳐라."
    )

    lines.append(
        "입력에 없는 영어 표현을 추가하지 마라."
    )

    lines.append(
        "설명 없이 JSON 배열만 반환하라."
    )

    lines.append(
        '각 객체 형식: {"id": "...", "expression": "...", "meaning": "..."}'
    )

    lines.append("")
    lines.append("INPUT")
    lines.append("-----")

    for item in batch:

        lines.append(
            f"ID: {item['id']}"
        )

        lines.append(
            f"Highlight: {item['highlight']}"
        )

        if item["sentence"]:
            lines.append(
                f"Sentence: {item['sentence']}"
            )
        else:
            lines.append(
                "Sentence: 없음"
            )

        lines.append("")

    return "\n".join(lines)


def parse_ai_response(text):
    """
    Gemini가 반환한 JSON을 안전하게 읽는다.
    """

    text = text.strip()

    # 혹시 ```json ... ``` 형태로 반환하면 제거
    if text.startswith("```"):
        text = re.sub(
            r"^```(?:json)?",
            "",
            text
        )
        text = re.sub(
            r"```$",
            "",
            text
        ).strip()

    try:
        data = json.loads(text)

        if isinstance(data, list):
            return data

    except Exception:
        pass

    return []


def analyze_with_gemini(
    results,
    progress_callback=None,
):
    """
    중복 제거된 결과를 작은 batch로 묶어 Gemini에 보낸다.
    """

    client = get_gemini_client()

    if client is None:
        raise RuntimeError(
            "Gemini API 키가 없습니다. "
            "Streamlit Secrets에 GEMINI_API_KEY를 추가하세요."
        )

    if not results:
        return []

    prepared = []

    for index, item in enumerate(
        results
    ):

        prepared.append(
            {
                "id": str(index + 1),
                "highlight": item["highlight"],
                "sentence": item["sentence"],
            }
        )

    final_results = []

    total_batches = (
        len(prepared)
        + AI_BATCH_SIZE
        - 1
    ) // AI_BATCH_SIZE

    for batch_number, start in enumerate(
        range(
            0,
            len(prepared),
            AI_BATCH_SIZE
        ),
        start=1
    ):

        batch = prepared[
            start:start + AI_BATCH_SIZE
        ]

        if progress_callback:
            progress_callback(
                batch_number,
                total_batches
            )

        prompt = build_ai_prompt(
            batch
        )

        response = client.models.generate_content(
            model=AI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                temperature=0.1,
                response_mime_type="application/json",
            ),
        )

        parsed = parse_ai_response(
            response.text or ""
        )

        # 입력 ID 검증
        expected = {
            item["id"]: item
            for item in batch
        }

        parsed_map = {}

        for item in parsed:

            if not isinstance(item, dict):
                continue

            item_id = str(
                item.get("id", "")
            )

            if item_id not in expected:
                continue

            meaning = normalize_text(
                item.get(
                    "meaning",
                    ""
                )
            )

            if not meaning:
                continue

            parsed_map[item_id] = {
                "expression":
                    expected[item_id]["highlight"],
                "meaning":
                    meaning,
            }

        # 입력 순서를 그대로 유지
        for item in batch:

            item_id = item["id"]

            if item_id in parsed_map:

                final_results.append(
                    parsed_map[item_id]
                )

        # 다음 요청 전에 속도 제한 완화
        if (
            batch_number < total_batches
            and AI_DELAY_SECONDS > 0
        ):
            time.sleep(
                AI_DELAY_SECONDS
            )

    return final_results


# =========================================================
# EXPORT
# =========================================================

def create_file_only_txt(results):

    lines = []

    for item in results:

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

    return "\n".join(lines)


def create_ai_source_txt(results):

    lines = []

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

        lines.append(
            "-" * 60
        )

        lines.append("")

    return "\n".join(lines)


def create_quizlet_template(results):

    return "\n".join(
        item["highlight"] + "\t"
        for item in results
    )


def create_ai_quizlet(results):

    return "\n".join(
        item["expression"]
        + "\t"
        + item["meaning"]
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
    Highlight Extraction · Context Detection · Vocabulary Analysis
</div>
""")


# =========================================================
# UPLOAD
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
        PDF 내부의 Highlight annotation을 분석합니다.
    </div>

</div>
""")


uploaded_file = st.file_uploader(
    "PDF 파일",
    type=["pdf"],
    label_visibility="collapsed",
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
# PDF 정보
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
# 색상 선택
# =========================================================

with st.spinner(
    "PDF의 Highlight 색상을 확인하는 중..."
):

    discovered_colors = discover_pdf_colors(
        pdf_bytes
    )


if not discovered_colors:

    st.error(
        "PDF에서 색상 정보를 읽을 수 있는 Highlight를 찾지 못했습니다."
    )

    st.stop()


color_options = []

for key, info in discovered_colors.items():

    label = (
        f"{info['name']}  ·  "
        f"RGB {info['rgb']}  ·  "
        f"{info['count']:,}개"
    )

    color_options.append(
        (label, info["rgb"])
    )


st.markdown(
    "#### 추출할 Highlight 색상"
)

st.caption(
    "선택한 색상의 Highlight만 추출됩니다."
)

selected_label = st.selectbox(
    "Highlight 색상",
    options=[
        item[0]
        for item in color_options
    ],
    label_visibility="collapsed",
)

selected_rgb = next(
    item[1]
    for item in color_options
    if item[0] == selected_label
)


# =========================================================
# 분석 방식
# =========================================================

st.markdown(
    "#### 분석 방식"
)

mode = st.radio(
    "분석 방식",
    options=[
        "파일만 추출",
        "AI로 뜻까지 분석",
    ],
    horizontal=True,
)

if mode == "AI로 뜻까지 분석":

    st.caption(
        "Highlight를 중복 제거한 뒤 여러 항목을 묶어 Gemini로 분석합니다. "
        "입력 PDF 전체는 Gemini에 보내지 않습니다."
    )

else:

    st.caption(
        "AI를 호출하지 않고 Highlight와 문맥만 파일로 저장합니다."
    )


# =========================================================
# 문서 통계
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
        selected_label.split("·")[0].strip()
    )


# =========================================================
# 분석 버튼
# =========================================================

st.markdown("")

if st.button(
    "분석 시작",
    type="primary",
    use_container_width=True,
):

    progress = st.progress(
        0,
        text="PDF 분석을 시작합니다..."
    )

    try:

        progress.progress(
            20,
            text="Highlight annotation을 찾는 중..."
        )

        (
            raw_results,
            annotation_counts,
            total_highlights,
            selected_count,
        ) = extract_highlights(
            pdf_bytes,
            selected_rgb
        )

        progress.progress(
            60,
            text="중복 표현을 정리하는 중..."
        )

        unique_results = remove_duplicates(
            raw_results
        )

        st.session_state["raw_results"] = (
            raw_results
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

        st.session_state["selected_count"] = (
            selected_count
        )

        st.session_state["mode"] = mode

        progress.progress(
            100,
            text="분석 완료"
        )

    except Exception as error:

        st.error(
            f"분석 중 오류가 발생했습니다:\n\n{error}"
        )

        st.stop()


# =========================================================
# 추출 결과
# =========================================================

if "results" in st.session_state:

    results = st.session_state["results"]

    raw_results = st.session_state["raw_results"]

    total_highlights = st.session_state[
        "total_highlights"
    ]

    selected_count = st.session_state[
        "selected_count"
    ]

    annotation_counts = st.session_state[
        "annotation_counts"
    ]

    active_mode = st.session_state[
        "mode"
    ]


    sentence_count = sum(
        1
        for item in results
        if item["sentence"]
    )

    st.divider()

    st.html("""
    <div class="result-header">

        <div class="result-title">
            추출 결과
        </div>

        <div class="result-subtitle">
            선택한 색상의 Highlight만 처리했습니다.
        </div>

    </div>
    """)


    c1, c2, c3, c4 = st.columns(4)

    with c1:

        st.metric(
            "전체 Highlight",
            f"{total_highlights:,}"
        )

    with c2:

        st.metric(
            "선택 색상",
            f"{selected_count:,}"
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


    # =====================================================
    # 파일만 추출
    # =====================================================

    if active_mode == "파일만 추출":

        st.markdown(
            "#### 파일로 저장"
        )

        file_only_txt = create_file_only_txt(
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
                "추출 자료 TXT",
                data=file_only_txt.encode(
                    "utf-8"
                ),
                file_name="ORBIT_추출자료.txt",
                mime="text/plain",
                use_container_width=True,
            )

        with d2:

            st.download_button(
                "Quizlet 템플릿",
                data=quizlet_template.encode(
                    "utf-8"
                ),
                file_name="ORBIT_Quizlet_템플릿.txt",
                mime="text/plain",
                use_container_width=True,
            )


    # =====================================================
    # AI 분석
    # =====================================================

    if active_mode == "AI로 뜻까지 분석":

        st.markdown(
            "#### AI 어휘 분석"
        )

        st.caption(
            f"{len(results):,}개 표현을 최대 "
            f"{AI_BATCH_SIZE}개씩 묶어서 분석합니다."
        )

        if "ai_results" not in st.session_state:
            st.session_state.ai_results = None

        if st.button(
            "AI 분석 시작",
            type="primary",
            use_container_width=True,
        ):

            client = get_gemini_client()

            if client is None:

                st.error(
                    "Gemini API 키가 설정되어 있지 않습니다."
                )

                st.info(
                    "Streamlit Cloud의 앱 설정 → Secrets에 "
                    "GEMINI_API_KEY를 추가하세요."
                )

            else:

                ai_progress = st.progress(
                    0,
                    text="Gemini 분석을 준비하는 중..."
                )

                try:

                    total_batches = (
                        len(results)
                        + AI_BATCH_SIZE
                        - 1
                    ) // AI_BATCH_SIZE

                    def update_ai_progress(
                        current,
                        total
                    ):

                        ratio = (
                            current
                            / total
                        )

                        ai_progress.progress(
                            ratio,
                            text=(
                                f"AI 분석 중... "
                                f"{current} / {total} 묶음"
                            )
                        )

                    ai_results = analyze_with_gemini(
                        results,
                        progress_callback=(
                            update_ai_progress
                        )
                    )

                    st.session_state.ai_results = (
                        ai_results
                    )

                    ai_progress.progress(
                        1.0,
                        text="AI 분석 완료"
                    )

                except Exception as error:

                    st.error(
                        "AI 분석이 중단되었습니다."
                    )

                    st.code(
                        str(error)
                    )

                    st.info(
                        "완료된 결과는 현재 세션에 남아 있을 수 있습니다. "
                        "무료 한도나 요청 제한에 걸렸다면 나중에 다시 실행하세요."
                    )


        # -------------------------------------------------
        # AI 결과
        # -------------------------------------------------

        if st.session_state.ai_results:

            ai_results = (
                st.session_state.ai_results
            )

            st.markdown(
                "##### 분석 완료"
            )

            st.metric(
                "AI 분석 완료",
                f"{len(ai_results):,}개"
            )

            quizlet_result = (
                create_ai_quizlet(
                    ai_results
                )
            )

            st.download_button(
                "Quizlet Import 파일 다운로드",
                data=quizlet_result.encode(
                    "utf-8"
                ),
                file_name="ORBIT_Quizlet_AI_결과.txt",
                mime="text/plain",
                use_container_width=True,
            )

            with st.expander(
                "AI 분석 결과 미리보기"
            ):

                for item in ai_results:

                    st.write(
                        f"**{item['expression']}**"
                        f" → "
                        f"{item['meaning']}"
                    )

        elif st.session_state.ai_results == []:

            st.warning(
                "AI 분석 결과가 없습니다."
            )


    # =====================================================
    # 추출 목록
    # =====================================================

    with st.expander(
        "추출된 Highlight 목록 보기"
    ):

        for index, item in enumerate(
            results,
            start=1
        ):

            with st.expander(
                f"{index:04d} · "
                f"p.{item['page']} · "
                f"{item['highlight']}"
            ):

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
    # 진단
    # =====================================================

    with st.expander(
        "PDF 주석 진단 정보"
    ):

        st.caption(
            "Highlight 이외의 주석은 분석 대상에서 제외됩니다."
        )

        for name, count in annotation_counts.items():

            st.write(
                f"{name} · {count:,}개"
            )


    # =====================================================
    # AI 원자료
    # =====================================================

    if active_mode == "AI로 뜻까지 분석":

        with st.expander(
            "AI에 전달되는 원자료 미리보기"
        ):

            source_text = (
                create_ai_source_txt(
                    results
                )
            )

            st.text_area(
                "AI 원자료",
                source_text,
                height=400,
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
