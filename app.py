import streamlit as st
import pymupdf
import re
import io
import csv


# =========================================================
# 기본 설정
# =========================================================

st.set_page_config(
    page_title="수능 영어 어휘 추출기",
    page_icon="📚",
    layout="wide"
)

st.title("📚 수능 영어 어휘 추출기")
st.caption(
    "Highlight된 단어·구문과 필요한 경우 해당 문장을 추출합니다."
)


# =========================================================
# 텍스트 정리
# =========================================================

def normalize_text(text):
    if not text:
        return ""

    text = text.replace("\n", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


# =========================================================
# 문장 분리
# =========================================================

def split_sentences(text):

    text = normalize_text(text)

    if not text:
        return []

    # 영어 문장 종결부호를 기준으로 분리
    sentences = re.split(
        r'(?<=[.!?])\s+(?=[A-Z"\'])',
        text
    )

    return [
        normalize_text(x)
        for x in sentences
        if normalize_text(x)
    ]


# =========================================================
# Highlight 텍스트 추출
# =========================================================

def extract_highlight_text(page, annot):

    rect = annot.rect

    words = page.get_text(
        "words",
        sort=True
    )

    selected = []

    for word in words:

        word_rect = pymupdf.Rect(
            word[0],
            word[1],
            word[2],
            word[3]
        )

        if word_rect.is_empty:
            continue

        intersection = rect & word_rect

        if intersection.is_empty:
            continue

        word_area = (
            word_rect.width *
            word_rect.height
        )

        if word_area <= 0:
            continue

        overlap_area = (
            intersection.width *
            intersection.height
        )

        overlap_ratio = (
            overlap_area /
            word_area
        )

        # Highlight가 단어의 일정 부분 이상을 덮으면 포함
        if overlap_ratio >= 0.15:

            selected.append(word)

    if not selected:
        return ""

    # 위 → 아래 → 왼쪽 → 오른쪽
    selected.sort(
        key=lambda x: (
            round(x[1], 1),
            round(x[0], 1)
        )
    )

    # 중복 제거
    result = []
    seen = set()

    for word in selected:

        key = (
            round(word[0], 2),
            round(word[1], 2),
            round(word[2], 2),
            round(word[3], 2),
            word[4]
        )

        if key in seen:
            continue

        seen.add(key)
        result.append(word)

    # Highlight가 여러 줄이어도 하나의 표현으로 연결
    text = " ".join(
        word[4]
        for word in result
    )

    return normalize_text(text)


# =========================================================
# Annotation 자체의 텍스트
# =========================================================

def get_annotation_content(annot):

    try:
        return normalize_text(
            annot.info.get(
                "content",
                ""
            )
        )
    except:
        return ""


# =========================================================
# Highlight가 들어있는 텍스트 블록 찾기
# =========================================================

def get_text_block_for_highlight(page, annot):

    rect = annot.rect

    blocks = page.get_text(
        "blocks"
    )

    candidates = []

    for block in blocks:

        if len(block) < 5:
            continue

        x0, y0, x1, y1, text = block[:5]

        block_rect = pymupdf.Rect(
            x0,
            y0,
            x1,
            y1
        )

        intersection = (
            rect & block_rect
        )

        if intersection.is_empty:
            continue

        area = (
            block_rect.width *
            block_rect.height
        )

        if area <= 0:
            continue

        overlap = (
            intersection.width *
            intersection.height
        )

        ratio = overlap / area

        candidates.append(
            (
                ratio,
                normalize_text(text)
            )
        )

    if not candidates:
        return ""

    # Highlight와 가장 관련이 높은 블록
    candidates.sort(
        reverse=True
    )

    return candidates[0][1]


# =========================================================
# 실제 문장인지 판단
# =========================================================

def find_sentence_in_block(
    block_text,
    expression
):

    block_text = normalize_text(
        block_text
    )

    expression = normalize_text(
        expression
    )

    if not block_text or not expression:
        return ""

    sentences = split_sentences(
        block_text
    )

    if not sentences:
        return ""

    expression_lower = (
        expression.lower()
    )

    # Highlight 전체가 들어간 문장
    for sentence in sentences:

        if (
            expression_lower
            in sentence.lower()
        ):

            return sentence

    # 단일 단어인 경우
    # 단어 경계를 고려해서 검색
    if len(expression.split()) == 1:

        pattern = (
            r'\b'
            + re.escape(expression_lower)
            + r'\b'
        )

        for sentence in sentences:

            if re.search(
                pattern,
                sentence.lower()
            ):

                return sentence

    return ""


# =========================================================
# 문장 여부 추가 판단
# =========================================================

def looks_like_sentence(text):

    text = normalize_text(text)

    if not text:
        return False

    words = text.split()

    # 너무 짧은 경우
    if len(words) < 4:
        return False

    # 문장 종결 부호
    if re.search(
        r'[.!?]["\']?$',
        text
    ):
        return True

    # 주어 + 동사처럼 보이는 경우를 일부 허용
    common_verbs = {
        "is", "are", "was", "were",
        "be", "been", "being",
        "has", "have", "had",
        "do", "does", "did",
        "can", "could",
        "will", "would",
        "may", "might",
        "must", "should",
        "shows", "show",
        "means", "mean",
        "makes", "make",
        "causes", "cause",
        "allows", "allow",
        "requires", "require"
    }

    lower_words = [
        w.lower().strip(
            ".,!?;:"
        )
        for w in words
    ]

    for verb in common_verbs:

        if verb in lower_words:
            return True

    return False


# =========================================================
# PDF 분석
# =========================================================

def analyze_pdf(pdf_bytes):

    doc = pymupdf.open(
        stream=pdf_bytes,
        filetype="pdf"
    )

    results = []

    total_highlights = 0

    for page_number, page in enumerate(
        doc,
        start=1
    ):

        annotations = page.annots()

        if annotations is None:
            continue

        for annotation_index, annot in enumerate(
            annotations
        ):

            # Highlight만 사용
            if (
                annot.type[1].lower()
                != "highlight"
            ):
                continue

            total_highlights += 1

            # -------------------------------------------------
            # Highlight 텍스트
            # -------------------------------------------------

            expression = (
                extract_highlight_text(
                    page,
                    annot
                )
            )

            # 실패하면 annotation content
            if not expression:

                expression = (
                    get_annotation_content(
                        annot
                    )
                )

            expression = normalize_text(
                expression
            )

            # -------------------------------------------------
            # Highlight가 속한 텍스트 블록
            # -------------------------------------------------

            block_text = (
                get_text_block_for_highlight(
                    page,
                    annot
                )
            )

            # -------------------------------------------------
            # 해당 Highlight가 들어간 문장
            # -------------------------------------------------

            sentence = (
                find_sentence_in_block(
                    block_text,
                    expression
                )
            )

            # 문장이라고 보기 어려우면
            # 문맥을 억지로 넣지 않는다.
            if sentence and not looks_like_sentence(
                sentence
            ):
                sentence = ""

            # -------------------------------------------------
            # 결과 저장
            # -------------------------------------------------

            results.append({

                "page":
                    page_number,

                "highlight":
                    expression,

                "sentence":
                    sentence,

                "block":
                    block_text,

                "annotation_index":
                    annotation_index
            })

    doc.close()

    return (
        results,
        total_highlights
    )


# =========================================================
# 중복 제거
# =========================================================

def remove_duplicates(results):

    seen = set()

    unique = []

    for item in results:

        expression = normalize_text(
            item["highlight"]
        )

        if not expression:
            continue

        key = expression.lower()

        if key in seen:
            continue

        seen.add(key)

        unique.append(item)

    return unique


# =========================================================
# AI 분석용 TXT
# =========================================================

def create_ai_text(results):

    output = []

    output.append(
        "수능 영어 어휘·구문 AI 분석 자료"
    )

    output.append(
        "=" * 60
    )

    output.append("")

    output.append(
        "Highlight된 항목만 분석할 것."
    )

    output.append(
        "문장이 제공된 경우 문맥상의 의미를 우선할 것."
    )

    output.append(
        "문장이 제공되지 않은 경우 Highlight 자체의 "
        "대표적인 수능 의미를 제시할 것."
    )

    output.append("")

    for i, item in enumerate(
        results,
        start=1
    ):

        output.append(
            f"[{i}]"
        )

        output.append(
            f"페이지: {item['page']}"
        )

        output.append(
            f"Highlight: {item['highlight']}"
        )

        if item["sentence"]:

            output.append(
                f"해당 문장: {item['sentence']}"
            )

        else:

            output.append(
                "해당 문장: 없음"
            )

        output.append("")

        output.append(
            "-" * 60
        )

        output.append("")

    return "\n".join(output)


# =========================================================
# Quizlet 후보
# =========================================================

def create_quizlet_candidate(
    results
):

    output = []

    seen = set()

    for item in results:

        expression = normalize_text(
            item["highlight"]
        )

        if not expression:
            continue

        key = expression.lower()

        if key in seen:
            continue

        seen.add(key)

        output.append(
            expression + "\t"
        )

    return "\n".join(
        output
    )


# =========================================================
# CSV
# =========================================================

def create_csv(results):

    output = io.StringIO()

    writer = csv.writer(
        output,
        lineterminator="\n"
    )

    writer.writerow([
        "번호",
        "페이지",
        "Highlight",
        "해당 문장"
    ])

    for i, item in enumerate(
        results,
        start=1
    ):

        writer.writerow([
            i,
            item["page"],
            item["highlight"],
            item["sentence"]
        ])

    return output.getvalue()


# =========================================================
# Streamlit UI
# =========================================================

uploaded_file = st.file_uploader(
    "PDF 파일을 업로드하세요.",
    type=["pdf"]
)


if uploaded_file is not None:

    pdf_bytes = (
        uploaded_file.getvalue()
    )

    size_mb = (
        len(pdf_bytes)
        / 1024
        / 1024
    )

    st.info(
        f"파일: {uploaded_file.name} "
        f"| 크기: {size_mb:.2f} MB"
    )

    if st.button(
        "🚀 Highlight 전체 분석",
        type="primary"
    ):

        try:

            with st.spinner(
                "PDF 전체를 분석하는 중입니다..."
            ):

                results, total = (
                    analyze_pdf(
                        pdf_bytes
                    )
                )

                unique = (
                    remove_duplicates(
                        results
                    )
                )

                st.session_state.results = (
                    unique
                )

                st.session_state.total = (
                    total
                )

        except Exception as e:

            st.error(
                f"분석 중 오류가 발생했습니다:\n\n{e}"
            )

            st.stop()


# =========================================================
# 결과 출력
# =========================================================

if "results" in st.session_state:

    results = (
        st.session_state.results
    )

    total = (
        st.session_state.total
    )

    st.divider()

    st.subheader(
        "📊 분석 결과"
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.metric(
            "전체 Highlight",
            total
        )

    with col2:

        st.metric(
            "중복 제거 후",
            len(results)
        )

    with col3:

        st.metric(
            "문장 없음",
            sum(
                1
                for x in results
                if not x["sentence"]
            )
        )

    st.divider()

    st.subheader(
        "🔍 추출 결과"
    )

    for i, item in enumerate(
        results,
        start=1
    ):

        title = (
            f"{i}. "
            f"{item['highlight']} "
            f"(p.{item['page']})"
        )

        with st.expander(title):

            st.write(
                f"**Highlight:** "
                f"{item['highlight']}"
            )

            if item["sentence"]:

                st.write(
                    f"**해당 문장:** "
                    f"{item['sentence']}"
                )

            else:

                st.info(
                    "문장이 아닌 Highlight로 "
                    "판단되어 Highlight만 저장했습니다."
                )

    # =====================================================
    # 다운로드
    # =====================================================

    st.divider()

    st.subheader(
        "📥 결과 다운로드"
    )

    ai_text = create_ai_text(
        results
    )

    quizlet_text = (
        create_quizlet_candidate(
            results
        )
    )

    csv_text = create_csv(
        results
    )

    col1, col2, col3 = st.columns(3)

    with col1:

        st.download_button(
            "🤖 AI 분석용 TXT",
            ai_text,
            "AI_분석용_어휘자료.txt",
            "text/plain"
        )

    with col2:

        st.download_button(
            "📚 Quizlet 후보 TXT",
            quizlet_text,
            "Quizlet_후보.txt",
            "text/plain"
        )

    with col3:

        st.download_button(
            "📊 CSV",
            csv_text,
            "어휘_분석결과.csv",
            "text/csv"
        )