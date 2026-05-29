import streamlit as st
import streamlit.components.v1 as components
import json
import base64
import mimetypes
import copy
from pathlib import Path

# --- PAGE CONFIG ---
st.set_page_config(
    page_title="MedStudy - MBBS Anatomy",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="auto",
)

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1rem;
            padding-bottom: 0rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

BASE_DIR = Path(__file__).parent

# Maps each mode to the filename prefix used for its illustrations.
# Question index i (0-based) maps to "<prefix><i+1>.png".
IMAGE_PREFIX = {
    "Short_Essays": "short",
    "Long_Essays": "long",
    "Reasoning": "reason",
}


# --- LOAD DATA ---
@st.cache_data
def load_data():
    with open(BASE_DIR / "generated_mbbs_exam.json", "r") as file:
        return json.load(file)


@st.cache_data(show_spinner=False)
def encode_image(path_str: str) -> str:
    """Read a local image and return a base64 data URL (cached)."""
    p = Path(path_str)
    if not p.is_file():
        return ""
    mime, _ = mimetypes.guess_type(p.name)
    if not mime:
        mime = "image/png"
    data = p.read_bytes()
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"


def attach_images(mode: str, questions: list) -> list:
    """Return a copy of `questions` with `image_path` set to a data-URL
    when a matching file exists next to app.py."""
    prefix = IMAGE_PREFIX.get(mode)
    if not prefix:
        return questions

    out = []
    for idx, q in enumerate(questions):
        q_copy = copy.deepcopy(q)
        # Respect any image_path already in JSON.
        if not q_copy.get("image_path"):
            candidate = BASE_DIR / f"{prefix}{idx + 1}.png"
            if candidate.is_file():
                q_copy["image_path"] = encode_image(str(candidate))
        elif q_copy["image_path"] and not q_copy["image_path"].startswith(("http", "data:")):
            local = BASE_DIR / q_copy["image_path"]
            if local.is_file():
                q_copy["image_path"] = encode_image(str(local))
        out.append(q_copy)
    return out


data = load_data()

# --- SIDEBAR ---
st.sidebar.title("🩺 MedStudy")
st.sidebar.markdown("**Anatomy · Upper Limb**")
st.sidebar.divider()

st.sidebar.subheader("Study Mode")
pages = {
    "🎯 MCQs": "MCQs",
    "📝 Short Essays": "Short_Essays",
    "📄 Long Essays": "Long_Essays",
    "🧠 Reasoning": "Reasoning",
}

selection = st.sidebar.radio("Navigate", list(pages.keys()), label_visibility="collapsed")
selected_mode = pages[selection]

total_mcqs = len(data.get("MCQs", []))
total_short = len(data.get("Short_Essays", []))
total_long = len(data.get("Long_Essays", []))
total_reason = len(data.get("Reasoning", []))

st.sidebar.divider()
st.sidebar.markdown(
    f"""
**Module Stats:**
* Total MCQs: {total_mcqs}
* Short Essays: {total_short}
* Long Essays: {total_long}
* Clinical Reasoning: {total_reason}
"""
)


# --- RENDER UI ---
def render_ui(mode: str, json_data: list):
    with open(BASE_DIR / "index (1).html", "r", encoding="utf-8") as f:
        html_template = f.read()

    enriched = attach_images(mode, json_data)

    html_filled = html_template.replace("__INJECT_MODE__", mode)
    html_filled = html_filled.replace("__INJECT_DATA__", json.dumps(enriched))

    components.html(html_filled, height=1500, scrolling=True)


render_ui(selected_mode, data.get(selected_mode, []))
