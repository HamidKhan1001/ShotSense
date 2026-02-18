import json
import streamlit as st
from shotsense.core import ShotSenseLLM, load_profile, save_profile, build_prompt

st.set_page_config(page_title="ShotSense", page_icon="🎬", layout="wide")

# ---------- Helpers ----------
def lines(txt: str):
    return [x.strip() for x in (txt or "").splitlines() if x.strip()]

def pretty_header(title, subtitle=None):
    st.markdown(f"## {title}")
    if subtitle:
        st.caption(subtitle)

# ---------- Sidebar: Model + Project ----------
with st.sidebar:
    st.header("Model")
    model_path = st.text_input("GGUF model path", "models/model.gguf", key="model_path")
    n_ctx = st.slider("Context (n_ctx)", 2048, 8192, 4096, 512, key="n_ctx")
    n_threads = st.slider("CPU threads", 2, 16, 8, 1, key="n_threads")

@st.cache_resource
def load_llm(path, n_ctx, n_threads):
    return ShotSenseLLM(path, n_ctx=n_ctx, n_threads=n_threads)

llm = load_llm(model_path, n_ctx, n_threads)

# Load profile (memory)
profile = load_profile()

with st.sidebar:
    st.divider()
    st.header("Profile")
    profile.name = st.text_input("Name", profile.name, key="profile_name")
    profile.style = st.text_input("Default style", profile.style, key="profile_style")
    platforms = st.text_input(
        "Platforms",
        ",".join(profile.platforms or ["Instagram"]),
        key="profile_platforms",
        help="Comma separated: Instagram, TikTok, YouTube…",
    )
    profile.platforms = [p.strip() for p in platforms.split(",") if p.strip()]

    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("Save profile", use_container_width=True, key="save_profile"):
            save_profile(profile)
            st.success("Saved.")
    with col_b:
        if st.button("Reset", use_container_width=True, key="reset_profile"):
            profile = load_profile()
            st.info("Reloaded profile from disk.")

with st.sidebar:
    st.divider()
    st.header("Project setup")
    st.caption("Fill this once — every tab uses the same project details.")

    event_type = st.text_input("Event type", "Wedding", key="event_type")
    venue = st.text_input("Venue", "Indoor hall", key="venue")
    time_of_day = st.selectbox(
        "Time of day",
        ["Morning", "Afternoon", "Golden hour", "Evening", "Night", "Mixed"],
        index=3,
        key="time_of_day",
    )

    style = st.text_input("Style", profile.style, key="style")

    deliverables_txt = st.text_area(
        "Deliverables",
        "30s reel\n3-min highlight",
        height=90,
        key="deliverables",
        help="One per line.",
    )

    gear_txt = st.text_area(
        "Gear",
        "camera: Sony A7SIII\nlens: 24-70 f/2.8\nlens: 70-200 f/2.8\nstabilizer: gimbal\naudio: wireless mic\nlight: 1x LED",
        height=140,
        key="gear",
        help="One per line. Keep it simple.",
    )

    constraints = st.text_area(
        "Constraints",
        "No flash. Crowded. Low light. Tight timeline.",
        height=90,
        key="constraints",
    )

    st.divider()
    st.header("Output style")
    detail = st.select_slider(
        "Detail level",
        options=["Quick", "Normal", "Director-level"],
        value="Normal",
        key="detail",
    )
    tone = st.selectbox(
        "Tone",
        ["Practical", "Cinematic", "Client-friendly"],
        index=0,
        key="tone",
    )
    st.caption("Tip: “Director-level + Practical” gives the most useful on-set guidance.")

# Build shared event dict (used by all tabs)
event = {
    "event_type": event_type,
    "venue": venue,
    "time_of_day": time_of_day,
    "style": style,
    "deliverables": lines(deliverables_txt),
    "gear_notes": lines(gear_txt),
    "constraints": constraints.strip(),
    "detail_level": detail,
    "tone": tone,
}

# ---------- Main UI ----------
st.markdown("# 🎬 ShotSense")
st.caption("Angles • Coverage • Editing — local & free. Built for real event work.")

tab1, tab2, tab3 = st.tabs(["🎥 Angles Plan", "✂️ Editing Blueprint", "⚡ What to Shoot Next"])

def run_mode(mode: str, max_tokens=1100, temperature=0.5):
    prompt = build_prompt(mode, event, profile)
    with st.spinner("Working…"):
        data = llm.run(prompt, max_tokens=max_tokens, temperature=temperature)
    return data

def show_json_nicely(data):
    # friendly view: key sections expand/collapse, not just a wall of JSON
    if "coverage_strategy" in data:
        st.markdown("### Coverage strategy")
        st.write(data["coverage_strategy"])

    if "timeline" in data:
        st.markdown("### Timeline")
        for block in data["timeline"]:
            with st.expander(f"{block.get('time_block','Block')} — {block.get('priority','')}".strip()):
                for s in block.get("shots", []):
                    st.write(f"• {s}")

    if "angles" in data:
        st.markdown("### Angles")
        for a in data["angles"]:
            moment = a.get("moment", "Moment")
            with st.expander(moment):
                st.write(f"**Wide:** {a.get('wide','')}")
                st.write(f"**Medium:** {a.get('medium','')}")
                st.write(f"**Close:** {a.get('close','')}")

    # show the rest as structured JSON at the bottom (for power users)
    with st.expander("Raw JSON"):
        st.json(data)

with tab1:
    pretty_header("Angles & coverage plan", "A shoot-ready plan: coverage, angles, lens + movement + lighting.")
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Generate angles plan", use_container_width=True, key="gen_angles"):
            data = run_mode("angles", max_tokens=1400, temperature=0.45)
            st.session_state["angles_out"] = data
    with c2:
        if st.button("Clear", use_container_width=True, key="clear_angles"):
            st.session_state.pop("angles_out", None)

    if "angles_out" in st.session_state:
        data = st.session_state["angles_out"]
        show_json_nicely(data)

with tab2:
    pretty_header("Editing blueprint", "Structure your reel/highlight: selects, pacing, transitions, color + audio.")
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Generate editing plan", use_container_width=True, key="gen_edit"):
            data = run_mode("edit", max_tokens=1500, temperature=0.5)
            st.session_state["edit_out"] = data
    with c2:
        if st.button("Clear", use_container_width=True, key="clear_edit"):
            st.session_state.pop("edit_out", None)

    if "edit_out" in st.session_state:
        st.json(st.session_state["edit_out"])

with tab3:
    pretty_header("What to shoot next", "On-set prompts you can follow when you’re under pressure.")
    c1, c2 = st.columns([1, 1])
    with c1:
        if st.button("Generate next prompts", use_container_width=True, key="gen_next"):
            data = run_mode("next", max_tokens=900, temperature=0.6)
            st.session_state["next_out"] = data
    with c2:
        if st.button("Clear", use_container_width=True, key="clear_next"):
            st.session_state.pop("next_out", None)

    if "next_out" in st.session_state:
        data = st.session_state["next_out"]
        for i, item in enumerate(data.get("next_10_prompts", []), 1):
            with st.expander(f"{i}. {item.get('prompt','Prompt')}"):
                st.write(item.get("why", ""))
                st.write(item.get("how", ""))
        with st.expander("Raw JSON"):
            st.json(data)
