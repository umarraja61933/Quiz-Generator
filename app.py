import csv
import io
import json
import os
import re
import time
import urllib.request
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from fpdf import FPDF
from groq import Groq

# -----------------------------------------------------------------------------
# Page Configuration
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="AI Quiz Generator",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# -----------------------------------------------------------------------------
# Constants & Defaults
# -----------------------------------------------------------------------------
FALLBACK_MODELS = [
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
    "qwen/qwen3.8-27b",
]

CLASS_LEVELS = [
    "Primary School (Grades 1–5)",
    "Middle School (Grades 6–8)",
    "High School / Matric (Grades 9–10)",
    "Intermediate / FSc / A-Level (Grades 11–12)",
    "Undergraduate / University",
    "Competitive Exams (MDCAT / ECAT / CSS / SAT / GRE)",
    "Professional / Certification",
]

DIFFICULTY_LEVELS = [
    "Easy (Foundational)",
    "Medium (Conceptual)",
    "Hard (Analytical)",
    "Olympiad / Expert",
]

STRICTNESS_LEVELS = {
    "Practice (Friendly)": "Supportive tone, straightforward distractors, helpful explanations.",
    "Standard Classroom": "Balanced academic rigor, clear wording, fair distractors.",
    "Strict Exam Mode": "Strict grading mindset, subtle/challenging distractors, no hints, tests deep precision.",
}

QUIZ_TYPES = [
    "MCQs Only",
    "Short Q&A Only",
    "True / False Only",
    "Mixed (MCQs + Short Q&A)",
]


# -----------------------------------------------------------------------------
# Session State Initialization
# -----------------------------------------------------------------------------
def init_session_state():
    defaults = {
        "theme": "light",
        "quiz_data": None,
        "user_answers": {},
        "short_qa_checks": {},
        "graded_results": None,
        "quiz_history": [],
        "show_answer_key": False,
        "instant_feedback": True,
        "quiz_start_time": None,
        "available_models": FALLBACK_MODELS.copy(),
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


init_session_state()


# -----------------------------------------------------------------------------
# Theme & Educational Animations CSS
# -----------------------------------------------------------------------------
def inject_custom_css(theme: str):
    if theme == "dark":
        bg_primary = "#0f172a"
        bg_secondary = "#1e293b"
        card_bg = "#1e293b"
        text_primary = "#f8fafc"
        text_secondary = "#cbd5e1"
        border_color = "#334155"
        accent = "#38bdf8"
        accent_2 = "#818cf8"
        hero_grad = "linear-gradient(135deg, #1e1b4b 0%, #0f172a 50%, #0c4a6e 100%)"
        badge_bg = "rgba(56, 189, 248, 0.15)"
    else:
        bg_primary = "#f8fafc"
        bg_secondary = "#ffffff"
        card_bg = "#ffffff"
        text_primary = "#0f172a"
        text_secondary = "#475569"
        border_color = "#e2e8f0"
        accent = "#2563eb"
        accent_2 = "#7c3aed"
        hero_grad = "linear-gradient(135deg, #2563eb 0%, #4f46e5 50%, #7c3aed 100%)"
        badge_bg = "rgba(37, 99, 235, 0.1)"

    st.markdown(
        f"""
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

        :root {{
            --bg-primary: {bg_primary};
            --bg-secondary: {bg_secondary};
            --card-bg: {card_bg};
            --text-primary: {text_primary};
            --text-secondary: {text_secondary};
            --border-color: {border_color};
            --accent: {accent};
            --accent-2: {accent_2};
        }}

        html, body, [data-testid="stAppViewContainer"] {{
            background-color: var(--bg-primary) !important;
            color: var(--text-primary) !important;
            font-family: 'Inter', sans-serif !important;
        }}

        [data-testid="stSidebar"] {{
            background-color: var(--bg-secondary) !important;
            border-right: 1px solid var(--border-color) !important;
        }}

        [data-testid="stSidebar"] * {{
            color: var(--text-primary) !important;
        }}

        @keyframes fadeInUp {{
            from {{ opacity: 0; transform: translateY(14px); }}
            to {{ opacity: 1; transform: translateY(0); }}
        }}

        @keyframes floatIcon {{
            0%, 100% {{ transform: translateY(0px); }}
            50% {{ transform: translateY(-6px); }}
        }}

        @keyframes gradientShift {{
            0% {{ background-position: 0% 50%; }}
            50% {{ background-position: 100% 50%; }}
            100% {{ background-position: 0% 50%; }}
        }}

        .hero-banner {{
            background: {hero_grad};
            background-size: 200% 200%;
            animation: gradientShift 8s ease infinite, fadeInUp 0.6s ease-out;
            padding: 1.8rem 2.2rem;
            border-radius: 18px;
            color: #ffffff !important;
            margin-bottom: 1.4rem;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.15);
        }}

        .hero-banner h1 {{
            color: #ffffff !important;
            font-size: 2.1rem;
            font-weight: 800;
            margin: 0 0 0.35rem 0;
            letter-spacing: -0.5px;
        }}

        .hero-banner p {{
            color: rgba(255, 255, 255, 0.92) !important;
            font-size: 1rem;
            margin: 0;
        }}

        .floating-cap {{
            display: inline-block;
            animation: floatIcon 3s ease-in-out infinite;
            font-size: 2.1rem;
            margin-right: 0.4rem;
        }}

        .feature-card {{
            background-color: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 14px;
            padding: 1.3rem 1.4rem;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.04);
            animation: fadeInUp 0.45s ease-out both;
            height: 100%;
        }}

        .edu-badge {{
            display: inline-block;
            background: {badge_bg};
            color: var(--accent);
            font-weight: 600;
            font-size: 0.78rem;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            border: 1px solid var(--accent);
            margin-right: 0.4rem;
            margin-bottom: 0.4rem;
        }}

        .stat-box {{
            background: var(--card-bg);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 1rem;
            text-align: center;
            animation: fadeInUp 0.5s ease-out;
        }}

        .stat-value {{
            font-size: 1.7rem;
            font-weight: 800;
            color: var(--accent);
        }}

        .stat-label {{
            font-size: 0.85rem;
            color: var(--text-secondary);
        }}

        div.stButton > button[kind="primary"] {{
            background: linear-gradient(90deg, var(--accent), var(--accent-2)) !important;
            color: #ffffff !important;
            border: none !important;
            border-radius: 10px !important;
            font-weight: 600 !important;
            padding: 0.6rem 1.2rem !important;
            transition: transform 0.15s ease, box-shadow 0.15s ease !important;
        }}

        div.stButton > button[kind="primary"]:hover {{
            transform: scale(1.02);
            box-shadow: 0 6px 18px rgba(37, 99, 235, 0.3);
        }}

        .stTextInput label, .stTextArea label, .stSelectbox label,
        .stNumberInput label, .stRadio label, .stCheckbox label {{
            color: var(--text-primary) !important;
            font-weight: 600 !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )


def inject_keyboard_shortcuts():
    """Enable full laptop keyboard control: Ctrl+Enter to generate/grade, Delete to reset, Alt+D theme, Alt+K answer key."""
    components.html(
        """
        <script>
        (function() {
            const doc = window.parent.document;
            if (doc._quizKbAttached) return;
            doc._quizKbAttached = true;

            doc.addEventListener('keydown', function(e) {
                const tag = (e.target && e.target.tagName) ? e.target.tagName.toLowerCase() : '';
                const isTyping = (tag === 'input' || tag === 'textarea' || e.target.isContentEditable);

                // Ctrl + Enter -> Click Generate Quiz or Check & Grade My Answers
                if (e.ctrlKey && e.key === 'Enter') {
                    e.preventDefault();
                    const buttons = Array.from(doc.querySelectorAll('button'));
                    const gradeBtn = buttons.find(b => b.innerText.includes('Check & Grade My Answers'));
                    const genBtn = buttons.find(b => b.innerText.includes('Generate Quiz'));
                    if (gradeBtn) gradeBtn.click();
                    else if (genBtn) genBtn.click();
                }

                // Delete key (when not typing inside a text field) -> Reset Answers
                if (e.key === 'Delete' && !isTyping) {
                    const buttons = Array.from(doc.querySelectorAll('button'));
                    const resetBtn = buttons.find(b => b.innerText.includes('Reset Answers'));
                    if (resetBtn) {
                        e.preventDefault();
                        resetBtn.click();
                    }
                }

                // Alt + D -> Toggle Dark Mode
                if (e.altKey && (e.key === 'd' || e.key === 'D')) {
                    e.preventDefault();
                    const labels = Array.from(doc.querySelectorAll('label'));
                    const themeLbl = labels.find(l => l.innerText.includes('Dark Mode'));
                    if (themeLbl) themeLbl.click();
                }

                // Alt + K -> Toggle Peek Answer Key
                if (e.altKey && (e.key === 'k' || e.key === 'K')) {
                    e.preventDefault();
                    const labels = Array.from(doc.querySelectorAll('label'));
                    const keyLbl = labels.find(l => l.innerText.includes('Peek Answer Key'));
                    if (keyLbl) keyLbl.click();
                }
            });
        })();
        </script>
        """,
        height=0,
        width=0,
    )


# -----------------------------------------------------------------------------
# Groq API Helpers
# -----------------------------------------------------------------------------
def get_groq_api_key(manual_key: str = "") -> str:
    if manual_key and manual_key.strip():
        return manual_key.strip()
    try:
        if "GROQ_API_KEY" in st.secrets:
            return str(st.secrets["GROQ_API_KEY"]).strip()
    except Exception:
        pass
    return os.environ.get("GROQ_API_KEY", "").strip()


@st.cache_data(ttl=600, show_spinner=False)
def fetch_groq_chat_models(api_key: str) -> list[str]:
    if not api_key:
        return FALLBACK_MODELS
    try:
        client = Groq(api_key=api_key)
        models_resp = client.models.list()
        excluded = ("whisper", "guard", "orpheus", "tts", "safeguard")
        chat_models = [
            m.id
            for m in models_resp.data
            if getattr(m, "active", True)
            and not any(x in m.id.lower() for x in excluded)
        ]
        if not chat_models:
            return FALLBACK_MODELS
        prioritized = [m for m in FALLBACK_MODELS if m in chat_models]
        others = sorted([m for m in chat_models if m not in prioritized])
        return prioritized + others
    except Exception:
        return FALLBACK_MODELS


def extract_json_from_response(text: str) -> dict:
    text = text.strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise ValueError("Model returned invalid JSON format. Please try again.")


def generate_quiz_with_groq(
    api_key: str,
    model: str,
    topic: str,
    class_level: str,
    difficulty: str,
    strictness: str,
    quiz_type: str,
    num_questions: int,
    language: str,
    custom_notes: str,
) -> dict:
    client = Groq(api_key=api_key)

    strictness_desc = STRICTNESS_LEVELS.get(strictness, "")
    notes_block = (
        f"\nBase the questions primarily on these study notes:\n{custom_notes.strip()}\n"
        if custom_notes.strip()
        else ""
    )

    prompt = f"""
You are an expert educator and exam designer. Generate a structured, accurate, and engaging quiz.

Configuration:
- Topic: {topic}
- Class / Grade Level: {class_level}
- Difficulty: {difficulty}
- Strictness Style: {strictness} ({strictness_desc})
- Quiz Type: {quiz_type}
- Total Questions: {num_questions}
- Output Language: {language}
{notes_block}

Return ONLY a valid JSON object matching this exact schema:
{{
  "title": "Descriptive Quiz Title",
  "topic": "{topic}",
  "class_level": "{class_level}",
  "difficulty": "{difficulty}",
  "strictness": "{strictness}",
  "questions": [
    {{
      "id": 1,
      "type": "mcq" | "short_qa" | "true_false",
      "question": "Clear question text",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_answer": "Exact matching option text for mcq/true_false, or ideal concise answer for short_qa",
      "explanation": "Clear educational explanation of why the answer is correct",
      "points": 1
    }}
  ]
}}

Rules:
1. For "mcq", provide exactly 4 options in "options", and "correct_answer" MUST match one of the options verbatim.
2. For "true_false", provide ["True", "False"] in "options", and "correct_answer" MUST be "True" or "False".
3. For "short_qa", set "options" to [] and provide a clear, complete model answer in "correct_answer". Set "points" to 2.
4. For "Mixed (MCQs + Short Q&A)", include a balanced mix of "mcq" and "short_qa" questions totaling {num_questions}.
5. Tailor vocabulary, depth, and reasoning strictly to "{class_level}" and "{difficulty}".
"""

    response = client.chat.completions.create(
        model=model,
        messages=[
            {
                "role": "system",
                "content": "You output strictly valid JSON for educational quizzes. No markdown prose outside JSON.",
            },
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
        max_tokens=4096,
    )
    raw_content = response.choices[0].message.content
    quiz_json = extract_json_from_response(raw_content)
    if "questions" not in quiz_json or not isinstance(quiz_json["questions"], list):
        raise ValueError("Generated quiz is missing the 'questions' list.")
    return quiz_json


def grade_short_answers_with_groq(
    api_key: str,
    model: str,
    strictness: str,
    qa_items: list[dict],
) -> dict[int, dict]:
    if not qa_items:
        return {}

    client = Groq(api_key=api_key)
    prompt = f"""
You are an academic grader in "{strictness}" mode.
Grade each student answer against the model answer.
Return ONLY valid JSON:
{{
  "grades": [
    {{
      "id": 1,
      "earned_points": 2,
      "max_points": 2,
      "is_correct": true,
      "feedback": "Short constructive feedback explaining what was right or missing."
    }}
  ]
}}

Items to grade:
{json.dumps(qa_items, ensure_ascii=False)}
"""
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": "You are a fair, accurate academic grader outputting valid JSON only."},
                {"role": "user", "content": prompt},
            ],
            temperature=0.2,
            max_tokens=2048,
        )
        parsed = extract_json_from_response(response.choices[0].message.content)
        return {int(g["id"]): g for g in parsed.get("grades", [])}
    except Exception:
        fallback = {}
        for item in qa_items:
            ans = item["student_answer"].strip()
            fallback[int(item["id"])] = {
                "id": item["id"],
                "earned_points": 1 if ans else 0,
                "max_points": item["max_points"],
                "is_correct": bool(ans),
                "feedback": "Self-check against the model answer (AI grader unavailable).",
            }
        return fallback


# -----------------------------------------------------------------------------
# Export / Download Formatters
# -----------------------------------------------------------------------------
def sanitize_latin1(text: str) -> str:
    replacements = {
        "\u2013": "-",
        "\u2014": "--",
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2022": "*",
        "\u2026": "...",
    }
    text = str(text or "")
    for k, v in replacements.items():
        text = text.replace(k, v)
    # Break ultra-long unbroken tokens so FPDF never runs out of horizontal space
    text = re.sub(r"(\S{55})", r"\1 ", text)
    return text.encode("latin-1", "replace").decode("latin-1")


def build_txt_export(quiz: dict, include_answers: bool = True) -> str:
    lines = [
        f"=== {quiz.get('title', 'AI Quiz')} ===",
        f"Topic: {quiz.get('topic', '')} | Class: {quiz.get('class_level', '')}",
        f"Difficulty: {quiz.get('difficulty', '')} | Mode: {quiz.get('strictness', '')}",
        "=" * 50,
        "",
    ]
    for q in quiz["questions"]:
        lines.append(f"Q{q['id']}. {q['question']} ({q.get('points', 1)} pt)")
        if q.get("options"):
            labels = ["A", "B", "C", "D"]
            for idx, opt in enumerate(q["options"]):
                lbl = labels[idx] if idx < len(labels) else str(idx + 1)
                lines.append(f"   {lbl}) {opt}")
        else:
            lines.append("   Answer: ________________________________________")
        if include_answers:
            lines.append(f"   [Correct Answer]: {q.get('correct_answer', '')}")
            lines.append(f"   [Explanation]: {q.get('explanation', '')}")
        lines.append("")
    return "\n".join(lines)


def build_markdown_export(quiz: dict) -> str:
    lines = [
        f"# {quiz.get('title', 'AI Quiz')}",
        f"- **Topic:** {quiz.get('topic', '')}",
        f"- **Class Level:** {quiz.get('class_level', '')}",
        f"- **Difficulty:** {quiz.get('difficulty', '')} | **Strictness:** {quiz.get('strictness', '')}",
        "",
        "## Questions",
        "",
    ]
    for q in quiz["questions"]:
        lines.append(f"### Q{q['id']}. {q['question']}")
        if q.get("options"):
            for opt in q["options"]:
                lines.append(f"- [ ] {opt}")
        lines.append("")
    lines.extend(["## Answer Key", ""])
    for q in quiz["questions"]:
        lines.append(f"**Q{q['id']}:** {q.get('correct_answer', '')}  ")
        lines.append(f"*Explanation:* {q.get('explanation', '')}")
        lines.append("")
    return "\n".join(lines)


def build_csv_export(quiz: dict) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Type", "Question", "Options", "Correct Answer", "Explanation", "Points"])
    for q in quiz["questions"]:
        writer.writerow([
            q.get("id", ""),
            q.get("type", ""),
            q.get("question", ""),
            " | ".join(q.get("options", [])),
            q.get("correct_answer", ""),
            q.get("explanation", ""),
            q.get("points", 1),
        ])
    return output.getvalue()


def build_html_export(quiz: dict) -> str:
    cards_html = ""
    for q in quiz["questions"]:
        opts_html = ""
        if q.get("options"):
            opts_html = "<ul>" + "".join(f"<li>{o}</li>" for o in q["options"]) + "</ul>"
        cards_html += f"""
        <div class="card">
            <h3>Q{q['id']}. {q['question']}</h3>
            {opts_html}
            <details>
                <summary>Show Answer & Explanation</summary>
                <p><strong>Answer:</strong> {q.get('correct_answer', '')}</p>
                <p><em>{q.get('explanation', '')}</em></p>
            </details>
        </div>
        """
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>{quiz.get('title', 'AI Quiz')}</title>
<style>
body {{ font-family: Arial, sans-serif; max-width: 820px; margin: 2rem auto; padding: 0 1rem; background: #f8fafc; color: #0f172a; }}
.header {{ background: linear-gradient(135deg, #2563eb, #7c3aed); color: white; padding: 1.5rem; border-radius: 12px; }}
.card {{ background: white; padding: 1.2rem; border-radius: 10px; margin-top: 1rem; border: 1px solid #e2e8f0; }}
details {{ margin-top: 0.6rem; color: #334155; }}
</style>
</head>
<body>
<div class="header">
    <h1>{quiz.get('title', 'AI Quiz')}</h1>
    <p>{quiz.get('class_level', '')} | {quiz.get('difficulty', '')} | {quiz.get('strictness', '')}</p>
</div>
{cards_html}
</body>
</html>"""


@st.cache_resource(show_spinner=False)
def get_unicode_font_path() -> str | None:
    """Locate or download a Unicode TTF font supporting Arabic, Urdu, and Latin."""
    candidates = [
        "/tmp/Amiri-Regular.ttf",
        "/usr/share/fonts/truetype/amiri/Amiri-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoNaskhArabic-Regular.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return path
    try:
        dest = "/tmp/Amiri-Regular.ttf"
        urllib.request.urlretrieve(
            "https://raw.githubusercontent.com/google/fonts/main/ofl/amiri/Amiri-Regular.ttf",
            dest,
        )
        if os.path.exists(dest):
            return dest
    except Exception:
        pass
    return None


def format_pdf_text(text: str, unicode_enabled: bool) -> str:
    text = str(text or "")
    text = re.sub(r"(\S{55})", r"\1 ", text)
    if not unicode_enabled:
        return sanitize_latin1(text)
    if re.search(r"[\u0600-\u06FF]", text):
        try:
            import arabic_reshaper
            from bidi.algorithm import get_display
            reshaped = arabic_reshaper.reshape(text)
            return get_display(reshaped)
        except Exception:
            return text
    return text


def build_pdf_export(quiz: dict, include_answers: bool = True) -> bytes:
    pdf = FPDF()
    pdf.set_margins(15, 15, 15)
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    usable_w = pdf.epw

    font_path = get_unicode_font_path()
    unicode_ok = False
    font_family = "Helvetica"
    if font_path:
        try:
            pdf.add_font("UniFont", "", font_path)
            pdf.add_font("UniFont", "B", font_path)
            pdf.add_font("UniFont", "I", font_path)
            font_family = "UniFont"
            unicode_ok = True
        except Exception:
            font_family = "Helvetica"
            unicode_ok = False

    pdf.set_x(pdf.l_margin)
    pdf.set_font(font_family, "B", 16)
    pdf.multi_cell(usable_w, 8, format_pdf_text(quiz.get("title", "AI Quiz"), unicode_ok))

    pdf.set_x(pdf.l_margin)
    pdf.set_font(font_family, "", 10)
    meta = f"Topic: {quiz.get('topic', '')}  |  Class: {quiz.get('class_level', '')}  |  Difficulty: {quiz.get('difficulty', '')}"
    pdf.multi_cell(usable_w, 6, format_pdf_text(meta, unicode_ok))
    pdf.ln(4)

    for q in quiz["questions"]:
        pdf.set_x(pdf.l_margin)
        pdf.set_font(font_family, "B", 11)
        pdf.multi_cell(usable_w, 6, format_pdf_text(f"Q{q['id']}. {q['question']} ({q.get('points', 1)} pt)", unicode_ok))
        pdf.set_font(font_family, "", 10)
        if q.get("options"):
            labels = ["A", "B", "C", "D"]
            for idx, opt in enumerate(q["options"]):
                lbl = labels[idx] if idx < len(labels) else str(idx + 1)
                pdf.set_x(pdf.l_margin)
                pdf.multi_cell(usable_w, 5.5, format_pdf_text(f"    {lbl}) {opt}", unicode_ok))
        else:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(usable_w, 6, "    Answer: ______________________________________________")
        pdf.ln(3)

    if include_answers:
        pdf.add_page()
        pdf.set_x(pdf.l_margin)
        pdf.set_font(font_family, "B", 14)
        pdf.multi_cell(usable_w, 8, "Answer Key & Explanations")
        pdf.ln(2)
        for q in quiz["questions"]:
            pdf.set_x(pdf.l_margin)
            pdf.set_font(font_family, "B", 10)
            pdf.multi_cell(usable_w, 5.5, format_pdf_text(f"Q{q['id']}: {q.get('correct_answer', '')}", unicode_ok))
            pdf.set_x(pdf.l_margin)
            pdf.set_font(font_family, "I", 9.5)
            pdf.multi_cell(usable_w, 5, format_pdf_text(f"Explanation: {q.get('explanation', '')}", unicode_ok))
            pdf.ln(2)

    return bytes(pdf.output())


# -----------------------------------------------------------------------------
# Sidebar Controls
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## ⚙️ Quiz Studio Settings")

    theme_choice = st.toggle(
        "🌙 Dark Mode",
        value=(st.session_state.theme == "dark"),
        help="Shortcut: Alt + D",
    )
    st.session_state.theme = "dark" if theme_choice else "light"

    manual_api_key = ""
    detected_secret = get_groq_api_key()
    if not detected_secret:
        st.warning("🔑 Add `GROQ_API_KEY` in Streamlit Secrets or enter below for local testing.")
        manual_api_key = st.text_input("Groq API Key", type="password", placeholder="gsk_...")

    active_api_key = get_groq_api_key(manual_api_key)

    if active_api_key:
        st.session_state.available_models = fetch_groq_chat_models(active_api_key)

    selected_model = st.selectbox(
        "🤖 Free Groq Model",
        options=st.session_state.available_models,
        index=0,
    )

    st.divider()

    class_level = st.selectbox("🏫 Class / Grade Level", CLASS_LEVELS, index=2)
    topic = st.text_input("📚 Subject / Topic", placeholder="e.g., Photosynthesis, Python Lists")
    difficulty = st.selectbox("🔥 Difficulty Level", options=DIFFICULTY_LEVELS, index=1)
    strictness = st.selectbox("⚖️ Quiz Strictness", list(STRICTNESS_LEVELS.keys()), index=1)
    quiz_type = st.selectbox("📝 Question Format", QUIZ_TYPES, index=0)
    num_questions = st.number_input(
        "🔢 Number of Questions",
        min_value=3,
        max_value=20,
        value=5,
        step=1,
        help="Use + / - buttons or type directly.",
    )
    language = st.selectbox(
        "🌐 Quiz Language",
        ["English", "Urdu", "Bilingual (English + Urdu)", "Arabic", "Spanish", "French"],
    )

    negative_marking = st.checkbox(
        "➖ Enable Negative Marking (-0.25 per wrong MCQ)",
        value=False,
    )

    with st.expander("📄 Optional: Paste Study Notes / Syllabus"):
        custom_notes = st.text_area(
            "Paste text to generate questions from:",
            height=100,
            placeholder="Paste a paragraph, chapter summary, or lecture notes...",
        )

    generate_btn = st.button("✨ Generate Quiz", type="primary", use_container_width=True)

    with st.expander("⌨️ Laptop Keyboard Shortcuts"):
        st.markdown(
            """
            - **`Ctrl + Enter`**: Generate Quiz / Grade Quiz
            - **`Delete`**: Reset Answers
            - **`Tab` / `Arrow Keys`**: Navigate & choose options
            - **`Alt + D`**: Toggle Dark / Light Mode
            - **`Alt + K`**: Toggle Peek Answer Key
            """
        )


inject_custom_css(st.session_state.theme)
inject_keyboard_shortcuts()


# -----------------------------------------------------------------------------
# Hero Header
# -----------------------------------------------------------------------------
st.markdown(
    """
    <div class="hero-banner">
        <h1><span class="floating-cap">🎓</span> AI Quiz Generator</h1>
        <p>Create tailored classroom quizzes, practice tests, and strict competitive exams powered by Groq AI — with instant answer feedback, keyboard control & multi-format downloads.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# -----------------------------------------------------------------------------
# Quiz Generation Action
# -----------------------------------------------------------------------------
if generate_btn:
    if not active_api_key:
        st.error("Please configure `GROQ_API_KEY` in Streamlit Secrets (Advanced Settings) or enter it in the sidebar.")
    elif not topic.strip() and not custom_notes.strip():
        st.warning("Please enter a **Subject / Topic** or paste **Study Notes** in the sidebar.")
    else:
        effective_topic = topic.strip() if topic.strip() else "Provided Study Notes"
        with st.spinner(f"🧠 Crafting your {difficulty} quiz on '{effective_topic}'..."):
            try:
                quiz = generate_quiz_with_groq(
                    api_key=active_api_key,
                    model=selected_model,
                    topic=effective_topic,
                    class_level=class_level,
                    difficulty=difficulty,
                    strictness=strictness,
                    quiz_type=quiz_type,
                    num_questions=int(num_questions),
                    language=language,
                    custom_notes=custom_notes,
                )
                st.session_state.quiz_data = quiz
                st.session_state.user_answers = {}
                st.session_state.short_qa_checks = {}
                st.session_state.graded_results = None
                st.session_state.show_answer_key = False
                st.session_state.quiz_start_time = time.time()
                st.toast("Quiz generated successfully!", icon="🎉")
            except Exception as e:
                st.error(f"Could not generate quiz: {e}")


# -----------------------------------------------------------------------------
# Main Workspace: Interactive Quiz, Grading & Downloads
# -----------------------------------------------------------------------------
quiz = st.session_state.quiz_data

if quiz is None:
    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            """
            <div class="feature-card">
                <h3>🏫 Multi-Level</h3>
                <p>Adapts vocabulary and reasoning from Primary School to University & Competitive Exams.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            """
            <div class="feature-card">
                <h3>⚡ Instant Answer Check</h3>
                <p>See green/red feedback immediately as you answer each question, plus a full AI scorecard at the end.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            """
            <div class="feature-card">
                <h3>📥 6 Export Formats</h3>
                <p>Download printable PDFs (with or without answer keys), TXT, Markdown, CSV, JSON, or HTML.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )
else:
    st.markdown(f"## 📝 {quiz.get('title', 'Generated Quiz')}")
    st.markdown(
        f"""
        <span class="edu-badge">🏫 {quiz.get('class_level', '')}</span>
        <span class="edu-badge">🔥 {quiz.get('difficulty', '')}</span>
        <span class="edu-badge">⚖️ {quiz.get('strictness', '')}</span>
        <span class="edu-badge">❓ {len(quiz['questions'])} Questions</span>
        """,
        unsafe_allow_html=True,
    )

    tab_take, tab_download, tab_history = st.tabs(["🎯 Take & Check Quiz", "📥 Download Quiz", "📊 Session History"])

    with tab_take:
        col_top1, col_top2 = st.columns([2, 2])
        with col_top1:
            st.session_state.instant_feedback = st.toggle(
                "⚡ Instant Feedback (Green/Red on each answer)",
                value=st.session_state.instant_feedback,
            )
        with col_top2:
            st.session_state.show_answer_key = st.toggle(
                "👁️ Peek Answer Key",
                value=st.session_state.show_answer_key,
                help="Shortcut: Alt + K",
            )

        answered_count = sum(
            1 for q in quiz["questions"]
            if str(st.session_state.user_answers.get(q["id"], "")).strip() != ""
        )
        st.progress(
            answered_count / max(len(quiz["questions"]), 1),
            text=f"Progress: {answered_count}/{len(quiz['questions'])} answered",
        )

        for q in quiz["questions"]:
            qid = q["id"]
            qtype = q.get("type", "mcq")
            pts = q.get("points", 1)

            with st.container(border=True):
                st.markdown(f"**Q{qid}. {q['question']}** *(Points: {pts})*")

                if qtype in ("mcq", "true_false") and q.get("options"):
                    current_val = st.session_state.user_answers.get(qid, None)
                    idx = q["options"].index(current_val) if current_val in q["options"] else None
                    choice = st.radio(
                        f"Select answer for Q{qid}",
                        options=q["options"],
                        index=idx,
                        key=f"q_input_{qid}",
                        label_visibility="collapsed",
                    )
                    if choice is not None:
                        st.session_state.user_answers[qid] = choice

                    # Instant Green/Red feedback for MCQs & True/False
                    if st.session_state.instant_feedback and choice is not None and not st.session_state.graded_results:
                        is_right = str(choice).strip() == str(q.get("correct_answer", "")).strip()
                        if is_right:
                            st.success(f"✅ Correct! — {q.get('explanation', '')}")
                        else:
                            st.error(
                                f"❌ Wrong! Correct Answer: **{q.get('correct_answer', '')}**\n\n"
                                f"{q.get('explanation', '')}"
                            )
                else:
                    ans_text = st.text_area(
                        f"Write your answer for Q{qid}",
                        value=st.session_state.user_answers.get(qid, ""),
                        key=f"q_input_{qid}",
                        height=90,
                        placeholder="Type your answer here...",
                        label_visibility="collapsed",
                    )
                    st.session_state.user_answers[qid] = ans_text

                    if st.session_state.instant_feedback and not st.session_state.graded_results:
                        if st.button(f"⚡ Check Q{qid} Now", key=f"check_qa_{qid}"):
                            if not ans_text.strip():
                                st.warning("Please type an answer first.")
                            else:
                                with st.spinner("Checking answer..."):
                                    single_grade = grade_short_answers_with_groq(
                                        api_key=active_api_key,
                                        model=selected_model,
                                        strictness=strictness,
                                        qa_items=[{
                                            "id": qid,
                                            "question": q["question"],
                                            "model_answer": q.get("correct_answer", ""),
                                            "student_answer": ans_text.strip(),
                                            "max_points": float(pts),
                                        }],
                                    )
                                    st.session_state.short_qa_checks[qid] = single_grade.get(int(qid))

                        if qid in st.session_state.short_qa_checks and st.session_state.short_qa_checks[qid]:
                            sc = st.session_state.short_qa_checks[qid]
                            if sc.get("is_correct"):
                                st.success(f"✅ Correct! (+{sc.get('earned_points')}/{sc.get('max_points')} pts) — {sc.get('feedback')}")
                            elif float(sc.get("earned_points", 0)) > 0:
                                st.warning(f"🟡 Partial Credit ({sc.get('earned_points')}/{sc.get('max_points')} pts) — {sc.get('feedback')}")
                            else:
                                st.error(f"❌ Incorrect | Model Answer: **{q.get('correct_answer', '')}**\n\n{sc.get('feedback')}")

                if st.session_state.show_answer_key:
                    st.info(f"**Answer:** {q.get('correct_answer', '')}\n\n*Explanation:* {q.get('explanation', '')}")

                # Full scorecard feedback when bottom button is clicked
                if st.session_state.graded_results and qid in st.session_state.graded_results["details"]:
                    res = st.session_state.graded_results["details"][qid]
                    if res["is_correct"]:
                        st.success(f"✅ Correct! (+{res['earned']}/{res['max']} pts) — {res['feedback']}")
                    elif res["earned"] > 0:
                        st.warning(f"🟡 Partial Credit ({res['earned']}/{res['max']} pts) — {res['feedback']}")
                    else:
                        st.error(f"❌ Incorrect ({res['earned']}/{res['max']} pts) | Correct Answer: **{q.get('correct_answer', '')}**\n\n{res['feedback']}")

        col_btn1, col_btn2 = st.columns([2, 1])
        with col_btn1:
            check_btn = st.button("✅ Check & Grade My Answers", type="primary", use_container_width=True)
        with col_btn2:
            if st.button("🔄 Reset Answers", use_container_width=True):
                st.session_state.user_answers = {}
                st.session_state.short_qa_checks = {}
                st.session_state.graded_results = None
                st.rerun()

        if check_btn:
            details = {}
            total_earned = 0.0
            total_max = 0.0
            correct_count = 0
            qa_to_grade = []

            for q in quiz["questions"]:
                qid = q["id"]
                qtype = q.get("type", "mcq")
                max_pts = float(q.get("points", 1))
                total_max += max_pts
                user_ans = str(st.session_state.user_answers.get(qid, "")).strip()

                if qtype in ("mcq", "true_false"):
                    is_right = user_ans == str(q.get("correct_answer", "")).strip()
                    if is_right:
                        earned = max_pts
                        correct_count += 1
                    elif user_ans and negative_marking and qtype == "mcq":
                        earned = -0.25
                    else:
                        earned = 0.0
                    total_earned += earned
                    details[qid] = {
                        "is_correct": is_right,
                        "earned": earned,
                        "max": max_pts,
                        "feedback": q.get("explanation", ""),
                    }
                else:
                    qa_to_grade.append({
                        "id": qid,
                        "question": q["question"],
                        "model_answer": q.get("correct_answer", ""),
                        "student_answer": user_ans,
                        "max_points": max_pts,
                    })

            if qa_to_grade:
                with st.spinner("🤖 AI is grading your written answers..."):
                    ai_grades = grade_short_answers_with_groq(
                        api_key=active_api_key,
                        model=selected_model,
                        strictness=strictness,
                        qa_items=qa_to_grade,
                    )
                for qid, g in ai_grades.items():
                    earned = float(g.get("earned_points", 0))
                    max_p = float(g.get("max_points", 2))
                    is_corr = bool(g.get("is_correct", False))
                    if is_corr:
                        correct_count += 1
                    total_earned += earned
                    details[qid] = {
                        "is_correct": is_corr,
                        "earned": earned,
                        "max": max_p,
                        "feedback": g.get("feedback", ""),
                    }

            pct = max(0.0, round((total_earned / max(total_max, 1.0)) * 100, 1))
            elapsed_sec = int(time.time() - st.session_state.quiz_start_time) if st.session_state.quiz_start_time else 0

            st.session_state.graded_results = {
                "earned": total_earned,
                "max": total_max,
                "percentage": pct,
                "correct_count": correct_count,
                "total_questions": len(quiz["questions"]),
                "elapsed_sec": elapsed_sec,
                "details": details,
            }

            st.session_state.quiz_history.insert(0, {
                "Timestamp": datetime.now().strftime("%H:%M:%S"),
                "Topic": quiz.get("topic", ""),
                "Class": quiz.get("class_level", ""),
                "Difficulty": quiz.get("difficulty", ""),
                "Score": f"{total_earned}/{total_max} ({pct}%)",
            })

            if pct >= 70:
                st.balloons()
            st.rerun()

        if st.session_state.graded_results:
            gr = st.session_state.graded_results
            st.markdown("### 🏆 Your Quiz Results")
            m1, m2, m3, m4 = st.columns(4)
            with m1:
                st.markdown(f'<div class="stat-box"><div class="stat-value">{gr["earned"]}/{gr["max"]}</div><div class="stat-label">Total Score</div></div>', unsafe_allow_html=True)
            with m2:
                st.markdown(f'<div class="stat-box"><div class="stat-value">{gr["percentage"]}%</div><div class="stat-label">Percentage</div></div>', unsafe_allow_html=True)
            with m3:
                st.markdown(f'<div class="stat-box"><div class="stat-value">{gr["correct_count"]}/{gr["total_questions"]}</div><div class="stat-label">Correct Answers</div></div>', unsafe_allow_html=True)
            with m4:
                st.markdown(f'<div class="stat-box"><div class="stat-value">{gr["elapsed_sec"]}s</div><div class="stat-label">Time Taken</div></div>', unsafe_allow_html=True)

    with tab_download:
        st.markdown("### 📥 Export Quiz in Your Preferred Format")
        safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", quiz.get("topic", "quiz")).strip("_").lower() or "quiz"

        d1, d2, d3 = st.columns(3)
        with d1:
            st.download_button(
                "📄 PDF (Questions + Key)",
                data=build_pdf_export(quiz, include_answers=True),
                file_name=f"{safe_name}_with_answers.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
            st.download_button(
                "📝 PDF (Student Test Only)",
                data=build_pdf_export(quiz, include_answers=False),
                file_name=f"{safe_name}_test_only.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        with d2:
            st.download_button(
                "📃 TXT File",
                data=build_txt_export(quiz, include_answers=True),
                file_name=f"{safe_name}_quiz.txt",
                mime="text/plain",
                use_container_width=True,
            )
            st.download_button(
                "📑 Markdown (.md)",
                data=build_markdown_export(quiz),
                file_name=f"{safe_name}_quiz.md",
                mime="text/markdown",
                use_container_width=True,
            )
        with d3:
            st.download_button(
                "📊 CSV (Excel / Sheets)",
                data=build_csv_export(quiz),
                file_name=f"{safe_name}_quiz.csv",
                mime="text/csv",
                use_container_width=True,
            )
            st.download_button(
                "🌐 Interactive HTML",
                data=build_html_export(quiz),
                file_name=f"{safe_name}_quiz.html",
                mime="text/html",
                use_container_width=True,
            )

        st.download_button(
            "🧩 Download Raw JSON",
            data=json.dumps(quiz, indent=2, ensure_ascii=False),
            file_name=f"{safe_name}_quiz.json",
            mime="application/json",
        )

    with tab_history:
        st.markdown("### 📊 Attempted Quizzes in This Session")
        if st.session_state.quiz_history:
            st.dataframe(pd.DataFrame(st.session_state.quiz_history), use_container_width=True, hide_index=True)
        else:
            st.info("Complete and grade a quiz to see your score history here.")