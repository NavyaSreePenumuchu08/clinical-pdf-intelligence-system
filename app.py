import streamlit as st
import streamlit.components.v1 as components
from pathlib import Path
import json
import time

from src.pipeline import run_pipeline
from src.utils.html_report import build_html_report

st.set_page_config(page_title="Clinical PDF Agents", layout="wide")

st.title("📄 Multi-Agent Clinical PDF Intelligence System")
st.caption("Upload a clinical PDF → run multi-agent extraction → view structured results")

DATA_PDFS = Path("data/pdfs")
OUT_DIR = Path("data/outputs")
DATA_PDFS.mkdir(parents=True, exist_ok=True)
OUT_DIR.mkdir(parents=True, exist_ok=True)


def load_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return None


# --- Upload section ---
st.subheader("1) Upload PDF")
uploaded = st.file_uploader("Upload a PDF", type=["pdf"])

run_btn = st.button("Run Extraction", type="primary", disabled=(uploaded is None))

if run_btn and uploaded is not None:
    # Save uploaded file
    pdf_path = DATA_PDFS / uploaded.name
    with open(pdf_path, "wb") as f:
        f.write(uploaded.getbuffer())

    st.success(f"Uploaded: {uploaded.name}")

    # Run pipeline
    with st.spinner("Running extraction... this may take a few minutes."):
        start = time.time()
        out_base = run_pipeline(str(pdf_path))
        elapsed = time.time() - start

    st.success(f"Done in {elapsed:.1f}s ")
    st.info(f"Outputs saved to: {out_base}")

    st.session_state["last_out_base"] = str(out_base)

# --- Results section ---
st.subheader("2) Results")

out_base_str = st.session_state.get("last_out_base")
if out_base_str:
    out_base = Path(out_base_str)

    col1, col2 = st.columns([1, 1])

    with col1:
        st.markdown("### Extracted Text Preview")
        full_text = out_base / "full_text.txt"
        if full_text.exists():
            st.text_area(
                "full_text.txt",
                full_text.read_text(encoding="utf-8", errors="ignore")[:8000],
                height=300
            )
        else:
            st.warning("full_text.txt not found.")

    with col2:
        st.markdown("### Agent Outputs (per task)")
        task_files = sorted(out_base.glob("t*_*.txt"))
        if task_files:
            selected = st.selectbox(
                "Select a task output",
                task_files,
                format_func=lambda p: p.name
            )
            st.text_area(
                selected.name,
                selected.read_text(encoding="utf-8", errors="ignore"),
                height=300
            )
        else:
            st.warning("No per-task outputs found. Make sure your pipeline saves t1..t6 files.")

    st.divider()

    # Show key JSON files
    st.markdown("### Structured Results")
    left, right = st.columns(2)

    with left:
        crew_result = out_base / "crew_result.json"
        if crew_result.exists():
            data = load_json(crew_result)
            if data:
                st.markdown("**crew_result.json**")
                st.json(data, expanded=False)
        else:
            st.warning("crew_result.json not found.")

    with right:
        chunks_file = out_base / "chunks.json"
        if chunks_file.exists():
            chunks = load_json(chunks_file)
            if chunks:
                st.markdown("**chunks.json (first 3 chunks)**")
                st.json(chunks[:3], expanded=False)
        else:
            st.warning("chunks.json not found.")

    st.divider()

    # --- HTML Document View ---
    st.markdown("### HTML Document View")

    html_report = build_html_report(out_base)

    view_mode = st.radio(
        "Choose report display mode",
        ["Preview in App", "Download HTML"],
        horizontal=True
    )

    if view_mode == "Preview in App":
        components.html(html_report, height=900, scrolling=True)

    elif view_mode == "Download HTML":
        st.download_button(
            "Download HTML Report",
            data=html_report,
            file_name=f"{out_base.name}_report.html",
            mime="text/html"
        )

    st.divider()

    # Download section
    st.markdown("### Downloads")
    c1, c2, c3 = st.columns(3)

    with c1:
        if (out_base / "crew_result.json").exists():
            st.download_button(
                "Download crew_result.json",
                data=(out_base / "crew_result.json").read_bytes(),
                file_name="crew_result.json",
                mime="application/json"
            )

    with c2:
        if (out_base / "full_text.txt").exists():
            st.download_button(
                "Download full_text.txt",
                data=(out_base / "full_text.txt").read_bytes(),
                file_name="full_text.txt",
                mime="text/plain"
            )

    with c3:
        if (out_base / "chunks.json").exists():
            st.download_button(
                "Download chunks.json",
                data=(out_base / "chunks.json").read_bytes(),
                file_name="chunks.json",
                mime="application/json"
            )

else:
    st.info("Upload and run a PDF to see results here.")