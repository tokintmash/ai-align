# app.py
import streamlit as st
import tempfile
from main import read_text_file, get_embedding, align_paragraphs, client

st.title("Text File Aligner")

source_file = st.file_uploader("Upload Source TXT", type=["txt"])
target_file = st.file_uploader("Upload Target TXT", type=["txt"])

source_lang = st.text_input("Source language", value="english")
target_lang = st.text_input("Target language", value="french")
model = st.text_input("OpenAI Embedding Model", value="text-embedding-3-small")
top_n = st.slider("Top-N candidates", 1, 20, 10)

if st.button("Run Alignment"):
    if not source_file or not target_file:
        st.error("Please upload both source and target files.")
    else:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as src_tmp:
            src_tmp.write(source_file.read())
            src_path = src_tmp.name
        with tempfile.NamedTemporaryFile(delete=False, suffix=".txt") as tgt_tmp:
            tgt_tmp.write(target_file.read())
            tgt_path = tgt_tmp.name

        st.info("Reading and tokenizing files...")
        source_paragraphs = read_text_file(src_path, source_lang)
        target_paragraphs = read_text_file(tgt_path, target_lang)

        st.info("Getting target embeddings...")
        target_embeddings = [get_embedding(t, client, model=model) for t in target_paragraphs]

        st.info("Running alignment...")
        aligned_data, unmatched_source, unmatched_target = align_paragraphs(
            source_paragraphs, target_paragraphs, target_embeddings, top_n, model, client
        )

        st.success(f"Found {len(aligned_data)} aligned pairs")

        # Output aligned results to browser
        st.subheader("Aligned Results")
        for src, tgt in aligned_data:
            st.markdown(f"**Source:** {src}")
            st.markdown(f"**Target:** {tgt}")
            st.markdown("---")

        st.subheader("Unmatched Source Paragraphs")
        for s in unmatched_source:
            st.markdown(f"- {s}")

        st.subheader("Unmatched Target Paragraphs")
        for t in unmatched_target:
            st.markdown(f"- {t}")
