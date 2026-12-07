import sys
import tempfile
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from components import ui  # noqa: E402
from cpi_sa.ingestion.documents import InvalidPdfError, register_upload  # noqa: E402
from cpi_sa.pipeline import process_folder  # noqa: E402
from cpi_sa.utils.config import DATA_RAW  # noqa: E402

ui.setup("Documents", "Upload official ESS CPI bulletins (PDF). Original files are stored unchanged.")

up = st.file_uploader("Upload one or more ESS CPI bulletins", type=["pdf"], accept_multiple_files=True)
c1, c2 = st.columns([1, 3])
run_clicked = c1.button("Process uploaded files", type="primary", disabled=not up)
if run_clicked and up:
    prog = st.progress(0.0, text="Checking files")
    stored = 0
    for i, f in enumerate(up):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
            tmp.write(f.getbuffer())
        tmp_path = Path(tmp.name)
        named = tmp_path.with_name(f.name)
        tmp_path.replace(named)
        try:
            _, is_new = register_upload(named)
            stored += int(is_new)
            if not is_new:
                st.info(f"{f.name}: identical file already stored, reused.")
        except InvalidPdfError as exc:
            st.error(f"Rejected: {exc}")
        prog.progress((i + 1) / len(up), text=f"Checked {f.name}")
    with st.spinner("Extracting tables and running validation checks..."):
        summary = process_folder(DATA_RAW)
    prog.empty()
    st.success(f"Processed {summary['documents']} bulletins, {summary['observations']:,} observations, {summary['issues']} validation messages.")
    for name, err in summary["failed"]:
        st.error(f"{name}: {err}")

c2.caption("The pipeline reads text by position, so scanned PDFs would need OCR. All supplied bulletins have a text layer.")
if st.button("Reprocess every stored bulletin"):
    with st.spinner("Reprocessing..."):
        summary = process_folder(DATA_RAW)
    st.success(f"Done: {summary['documents']} bulletins. Manual review decisions are kept.")

d = ui.load_all()
docs = d["docs"]
st.subheader("Document register")
if docs.empty:
    ui.empty_state("Nothing here yet", "Upload PDFs above, or press <b>Reprocess every stored bulletin</b> to use the files in data/raw/ess_bulletins.")
    st.stop()
show = docs[["file_name", "bulletin_ref_month", "issue_no", "n_pages", "layout_family", "status", "n_observations", "processed_at"]].copy()
show.columns = ["File", "Reporting month", "Issue no.", "Pages", "Layout", "Status", "Values", "Processed"]
st.dataframe(show, hide_index=True, width="stretch")

st.subheader("Document details")
sel = st.selectbox("Choose a bulletin", docs.file_name.tolist())
row = docs[docs.file_name == sel].iloc[0]
a, b, c = st.columns(3)
a.metric("Reporting month (Gregorian name)", str(row.bulletin_ref_month))
b.metric("Pages", int(row.n_pages))
c.metric("Values extracted", int(row.n_observations))
st.write(f"SHA-256: `{row.sha256}`")
iss = d["issues"]
mine = iss[iss.source_file == sel]
if mine.empty:
    ui.banner("ok", "No validation messages for this bulletin.")
else:
    st.dataframe(mine[["severity", "check_id", "table_id", "ref_month", "detail"]], hide_index=True, width="stretch")
if st.button("Remove this bulletin's extracted data"):
    with ui.open_store() as s:
        s.delete_document(sel)
    st.warning("Extracted data removed. The original PDF file in data/raw/ess_bulletins was NOT deleted; reprocess to restore.")
