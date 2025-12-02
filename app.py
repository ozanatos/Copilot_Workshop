import streamlit as st
import json
from utils import (
    load_rfp_documents, 
    save_rfp_documents, 
    get_next_rfp_id,
    show_document_summary, 
    show_document_table,
    extract_rfp_info,
    get_client,
    get_completion
)
from models import ChatMessage

# Page configuration
st.set_page_config(
    page_title="RFP Document Processor", 
    page_icon="📄", 
    layout="wide"
)

# Initialize session state
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

if 'documents' not in st.session_state:
    st.session_state.documents = load_rfp_documents()

# Main title
st.title("📄 RFP Document Processor")
st.markdown("Upload RFP documents and chat with them using AI")

# Sidebar
st.sidebar.header("🎛️ Controls")

# Upload section
st.sidebar.subheader("📤 Upload RFP")
uploaded_file = st.sidebar.file_uploader(
    "Choose a text file", 
    type=['txt'],
    help="Upload RFP documents in .txt format"
)

# Control buttons
st.sidebar.subheader("🔄 Actions")
if st.sidebar.button("🗑️ Clear Chat", use_container_width=True):
    st.session_state.chat_history = []
    st.success("Chat history cleared!")
    st.rerun()

if st.sidebar.button("🗂️ Clear Documents", use_container_width=True):
    st.session_state.documents = []
    save_rfp_documents([])
    st.success("All documents cleared!")
    st.rerun()

# Document list in sidebar
st.sidebar.subheader("📋 Loaded Documents")
if st.session_state.documents:
    st.sidebar.info(f"📊 Total: {len(st.session_state.documents)} documents")
    
    for doc in st.session_state.documents:
        with st.sidebar.expander(f"📄 Doc {doc.id}: {doc.title[:25]}..."):
            st.markdown(show_document_summary(doc))
else:
    st.sidebar.info("📁 No documents loaded yet.")

# Main content area
col1, col2 = st.columns([2, 1])

with col1:
    # Document overview
    if st.session_state.documents:
        st.subheader("📊 Document Overview")
        st.markdown(show_document_table(st.session_state.documents))
    else:
        st.info("👆 Upload some RFP documents to get started!")

with col2:
    # Quick stats
    if st.session_state.documents:
        st.subheader("📈 Quick Stats")
        
        # Count documents with deadlines
        docs_with_deadlines = len([d for d in st.session_state.documents if d.deadline])
        docs_with_budgets = len([d for d in st.session_state.documents if d.budget])
        
        st.metric("Total Documents", len(st.session_state.documents))
        st.metric("With Deadlines", docs_with_deadlines)
        st.metric("With Budgets", docs_with_budgets)

# Chat interface placeholder
st.subheader("💬 Chat Interface")

# Chat history display area
chat_container = st.container()
with chat_container:
    if st.session_state.chat_history:
        for message in st.session_state.chat_history:
            with st.chat_message(message.role):
                st.markdown(message.content)
    else:
        st.info("👋 Start a conversation about your RFP documents! Ask questions like:\n"
                "- 'Show me a summary of document 1'\n"
                "- 'Create a table comparing all documents'\n"
                "- 'What are the key requirements in the uploaded RFPs?'")

# Chat input placeholder (will be implemented in step 11)
st.text_input(
    "Ask about your RFP documents...", 
    key="chat_input",
    disabled=True,
    placeholder="Chat functionality will be enabled after file upload is implemented"
)

# Debug section (expandable)
with st.expander("🔍 Debug Information"):
    st.json({
        "documents_count": len(st.session_state.documents),
        "chat_history_length": len(st.session_state.chat_history),
        "session_state_keys": list(st.session_state.keys())
    })
    
    if st.session_state.documents:
        st.subheader("Document Details")
        for doc in st.session_state.documents:
            st.json(doc.model_dump())