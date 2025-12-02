import streamlit as st
from utils import load_rfp_documents, save_rfp_documents, show_document_summary, show_document_table

# Page configuration
st.set_page_config(page_title="RFP Document Processor", page_icon="📄", layout="wide")

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'documents' not in st.session_state:
    st.session_state.documents = load_rfp_documents()

# Main title
st.title("📄 RFP Document Processor")

# Sidebar
st.sidebar.header("Controls")

# Upload section
uploaded_file = st.sidebar.file_uploader("Upload RFP Document", type=['txt'])

# Control buttons
if st.sidebar.button("Clear Chat"):
    st.session_state.chat_history = []
    st.rerun()

if st.sidebar.button("Clear Documents"):
    st.session_state.documents = []
    save_rfp_documents([])
    st.rerun()

# Document list in sidebar
st.sidebar.subheader("Loaded Documents")
if st.session_state.documents:
    for doc in st.session_state.documents:
        with st.sidebar.expander(f"Doc {doc.id}: {doc.title[:30]}..."):
            st.markdown(show_document_summary(doc))
else:
    st.sidebar.info("No documents loaded yet.")

# Main content area
if st.session_state.documents:
    st.subheader("Document Overview")
    st.markdown(show_document_table(st.session_state.documents))
else:
    st.info("Upload some RFP documents to get started!")

# Chat placeholder (for now)
st.subheader("Chat Interface")
st.info("Chat functionality will be implemented in the next steps.")

# Display current state for debugging
with st.expander("Debug Information"):
    st.write("Session State:")
    st.json({
        "documents_count": len(st.session_state.documents),
        "chat_history_length": len(st.session_state.chat_history)
    })