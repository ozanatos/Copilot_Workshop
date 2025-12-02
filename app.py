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

if 'processed_files' not in st.session_state:
    st.session_state.processed_files = set()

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

# Process uploaded file
if uploaded_file is not None:
    # Create unique file identifier
    file_id = f"{uploaded_file.name}_{uploaded_file.size}"
    
    # Check if file has already been processed
    if file_id not in st.session_state.processed_files:
        try:
            # Read the text content
            text_content = uploaded_file.read().decode('utf-8')
            
            # Get Azure OpenAI client
            client = get_client()
            
            # Extract RFP information using AI
            with st.spinner("🤖 Processing document with AI..."):
                extracted_rfp = extract_rfp_info(text_content, client)
            
            # Assign next available ID
            extracted_rfp.id = get_next_rfp_id(st.session_state.documents)
            
            # Append to documents list
            st.session_state.documents.append(extracted_rfp)
            
            # Persist to JSON file
            save_rfp_documents(st.session_state.documents)
            
            # Mark file as processed
            st.session_state.processed_files.add(file_id)
            
            # Show success message
            st.success(f"✅ Successfully processed and saved: **{extracted_rfp.title}** from **{extracted_rfp.company}** (ID: {extracted_rfp.id})")
            
            # Force rerun to update the sidebar
            st.rerun()
            
        except Exception as e:
            st.error(f"❌ Error processing file: {str(e)}")
    else:
        # File already processed, show info
        st.info(f"📄 File '{uploaded_file.name}' has already been processed.")

# Control buttons
st.sidebar.subheader("🔄 Actions")
if st.sidebar.button("🗑️ Clear Chat", use_container_width=True):
    st.session_state.chat_history = []
    st.success("Chat history cleared!")
    st.rerun()

if st.sidebar.button("🗂️ Clear Documents", use_container_width=True):
    import os
    from utils import RFP_DOCUMENTS_FILE
    
    # Clear session state
    st.session_state.documents = []
    st.session_state.processed_files = set()
    
    # Delete JSON file if it exists
    if os.path.exists(RFP_DOCUMENTS_FILE):
        os.remove(RFP_DOCUMENTS_FILE)
    
    # Reload empty list (this will create empty file or leave it non-existent)
    st.session_state.documents = load_rfp_documents()
    
    st.success("All documents cleared and JSON file deleted!")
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

# Chat input
chat_input_disabled = len(st.session_state.documents) == 0
user_query = st.chat_input(
    "Ask about your RFP documents..." if not chat_input_disabled else "Upload some documents first to enable chat",
    disabled=chat_input_disabled
)

# Process user query
if user_query and not chat_input_disabled:
    # Append user message to chat history
    user_message = ChatMessage(role="user", content=user_query)
    st.session_state.chat_history.append(user_message)
    
    # Build document context as JSON
    docs_context = json.dumps([doc.model_dump() for doc in st.session_state.documents], indent=2)
    
    # Prepare messages for completion
    chat_messages = [{"role": msg.role, "content": msg.content} for msg in st.session_state.chat_history]
    
    try:
        # Get Azure OpenAI client and call completion
        client = get_client()
        
        with st.spinner("🤖 Thinking..."):
            assistant_response = get_completion(chat_messages, docs_context, client)
        
        # Append assistant reply to chat history
        assistant_message = ChatMessage(role="assistant", content=assistant_response)
        st.session_state.chat_history.append(assistant_message)
        
        # Rerun to display updated conversation
        st.rerun()
        
    except Exception as e:
        st.error(f"❌ Error getting response: {str(e)}")
        
        # Add error message to chat history
        error_message = ChatMessage(role="assistant", content=f"Sorry, I encountered an error: {str(e)}")
        st.session_state.chat_history.append(error_message)
        st.rerun()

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