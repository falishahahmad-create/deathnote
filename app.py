import io
import os
from docx import Document
from google import genai
import pypdf
import streamlit as st

st.set_page_config(page_title="Notebook Studio", layout="wide")
st.title("Notebook Studio")

api_key = os.getenv("GEMINI_API_KEY") or st.text_input(
    "Enter Gemini API Key", type="password"
)

uploaded_files = st.file_uploader(
    "Upload source files (PDF, TXT, DOCX, MD)",
    type=["pdf", "txt", "docx", "md"],
    accept_multiple_files=True,
)


def extract_text(files):
    combined = []
    for f in files:
        name = f.name.lower()
        data = f.read()
        if name.endswith(".pdf"):
            reader = pypdf.PdfReader(io.BytesIO(data))
            pages = [p.extract_text() or "" for p in reader.pages]
            combined.append(f"--- {f.name} ---\n" + "\n".join(pages))
        elif name.endswith(".docx"):
            doc = Document(io.BytesIO(data))
            paras = [p.text for p in doc.paragraphs if p.text.strip()]
            combined.append(f"--- {f.name} ---\n" + "\n".join(paras))
        else:
            combined.append(
                f"--- {f.name} ---\n" + data.decode("utf-8", errors="ignore")
            )
    return "\n\n".join(combined)


if api_key and uploaded_files:
    client = genai.Client(api_key=api_key)
    source_text = extract_text(uploaded_files)

    with st.expander("Preview Extracted Source Text", expanded=False):
        st.text_area("Extracted Content", source_text, height=200)

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Chat", "Mind Map", "Flashcards", "Quiz", "Audio"]
    )

    with tab1:
        if "messages" not in st.session_state:
            st.session_state.messages = []
        for msg in st.session_state.messages:
            with st.chat_message(msg["role"]):
                st.markdown(msg["content"])

        prompt = st.chat_input("Ask a question about your uploaded files...")
        if prompt:
            st.session_state.messages.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.markdown(prompt)

            response = client.models.generate_content(
                model="gemini-2.5-flash",
                contents=(
                    "Answer using the provided sources. If something is not in "
                    f"the sources, say so clearly.\n\nSources:\n{source_text[:30000]}\n\n"
                    f"Question: {prompt}"
                ),
            )
            answer = response.text or "No response generated."
            st.session_state.messages.append({"role": "assistant", "content": answer})
            with st.chat_message("assistant"):
                st.markdown(answer)

    with tab2:
        if st.button("Generate Mind Map"):
            with st.spinner("Building mind map..."):
                mm_resp = client.models.generate_content(
                    model="gemini-2.5-flash",
                    contents=(
                        "Create a clean Graphviz DOT mind map (digraph MindMap) "
                        "summarizing the main topics and subtopics from these sources. "
                        "Return ONLY valid DOT code with no markdown fences.\n\n"
                        f"{source_text[:25000]}"
                    ),
                )
                dot_code = (
                    (mm_resp.text or "")
                    .replace("```dot", "")
                    .replace("```graphviz", "")
                    .replace("```", "")
                    .strip()
                )
                st.session_state["mind_map_dot"] = dot_code

        if "mind_map_dot" in st.session_state and st.session_state["mind_map_dot"]:
            st.graphviz_chart(st.session_state["mind_map_dot"])

    with tab3:
        st.info("Flashcards module coming next.")
    with tab4:
        st.info("Quiz module coming next.")
    with tab5:
        st.info("Audio overview module coming next.")
elif api_key and not uploaded_files:
    st.info("Upload at least one PDF, TXT, DOCX, or MD file to get started.")
