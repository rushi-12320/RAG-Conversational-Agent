#!/usr/bin/env python3
"""
Streamlit app for RAG Conversational Agent
Live demo interface for querying PDF documents
"""

import os
import streamlit as st
from pathlib import Path
from rag.pipeline import RAGPipeline
from rag.chat import ChatSession
from rag.llm import get_llm


st.set_page_config(
    page_title="RAG PDF Chatbot",
    page_icon="📄",
    layout="wide"
)

st.title("📄 RAG PDF Conversational Agent")
st.markdown("""
Query and chat with your PDF documents using **Retrieval-Augmented Generation**.
- 🔍 Search and retrieve relevant content from PDFs
- 🤖 Optional AI-powered natural language responses
- 📍 Get exact page citations for all answers
""")

# Sidebar configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Choose LLM mode
    use_ai = st.checkbox("Enable AI Mode (Claude/OpenAI/Gemini)", value=False)
    
    if use_ai:
        llm_model = st.selectbox(
            "Choose LLM",
            ["claude", "openai", "gemini"],
            help="Requires corresponding API key"
        )
        
        # API key validation
        if llm_model == "claude" and not os.environ.get("ANTHROPIC_API_KEY"):
            st.warning("⚠️ Set ANTHROPIC_API_KEY environment variable")
        elif llm_model == "openai" and not os.environ.get("OPENAI_API_KEY"):
            st.warning("⚠️ Set OPENAI_API_KEY environment variable")
        elif llm_model == "gemini" and not os.environ.get("GOOGLE_API_KEY"):
            st.warning("⚠️ Set GOOGLE_API_KEY environment variable")
    else:
        llm_model = None
    
    # Advanced options
    with st.expander("Advanced Options"):
        top_k = st.slider("Number of chunks to retrieve", 1, 10, 6)
        show_debug = st.checkbox("Show debug info")
    else:
        top_k = 6
        show_debug = False

# Main content
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📤 Upload or Select PDF")
    
    # Sample PDFs available in repo
    sample_dir = Path(".")
    pdf_files = list(sample_dir.glob("*.pdf"))
    
    pdf_choice = None
    if pdf_files:
        pdf_names = [f.name for f in pdf_files]
        selected_pdf = st.selectbox("Select a sample PDF", pdf_names)
        pdf_choice = Path(selected_pdf)
    
    uploaded_file = st.file_uploader("Or upload your own PDF", type="pdf")
    if uploaded_file:
        pdf_path = Path(f"/tmp/{uploaded_file.name}")
        pdf_path.write_bytes(uploaded_file.getbuffer())
        pdf_choice = pdf_path

with col2:
    st.subheader("📖 Document Info")
    if pdf_choice and pdf_choice.exists():
        st.info(f"**File**: {pdf_choice.name}\n\n**Size**: {pdf_choice.stat().st_size / 1024:.1f} KB")
    else:
        st.info("Select or upload a PDF to get started")

# Initialize RAG pipeline if PDF is selected
if pdf_choice and pdf_choice.exists():
    try:
        with st.spinner("🔄 Processing PDF..."):
            pipeline = RAGPipeline.from_pdf(
                pdf_path=str(pdf_choice),
                chunk_size=512,
            )
        
        st.success("✅ PDF loaded successfully!")
        
        # Query interface
        st.subheader("❓ Ask a Question")
        
        if use_ai and llm_model:
            # Chat mode with AI
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = []
            
            # Display chat history
            for message in st.session_state.chat_history:
                with st.chat_message(message["role"]):
                    st.write(message["content"])
            
            # Chat input
            user_question = st.chat_input("Type your question here...")
            
            if user_question:
                # Add user message to history
                st.session_state.chat_history.append({
                    "role": "user",
                    "content": user_question
                })
                
                with st.chat_message("user"):
                    st.write(user_question)
                
                with st.spinner("🤔 Thinking..."):
                    try:
                        # Retrieve relevant chunks
                        chunks = pipeline.retrieve(user_question, top_k=top_k)
                        
                        # Format context
                        context = "\n\n".join([
                            f"**Page {chunk.metadata.get('page', '?')}**: {chunk.text}"
                            for chunk in chunks
                        ])
                        
                        # Get AI response
                        llm = get_llm(llm_model)
                        system_prompt = f"""You are a helpful assistant answering questions about a PDF document.
Use the provided context to answer accurately. Always cite the page number when referencing information.

Context:
{context}"""
                        
                        response = llm.generate(
                            messages=[{"role": "user", "content": user_question}],
                            system=system_prompt
                        )
                        
                        # Add assistant message to history
                        st.session_state.chat_history.append({
                            "role": "assistant",
                            "content": response
                        })
                        
                        with st.chat_message("assistant"):
                            st.write(response)
                            
                            if show_debug:
                                with st.expander("📋 Source Chunks"):
                                    for i, chunk in enumerate(chunks, 1):
                                        st.caption(f"**Chunk {i}** (Page {chunk.metadata.get('page', '?')})")
                                        st.text(chunk.text[:200] + "...")
                        
                    except Exception as e:
                        st.error(f"Error generating response: {str(e)}")
        
        else:
            # Simple search mode (no AI)
            user_question = st.text_input("Enter your question:")
            
            if user_question:
                with st.spinner("🔍 Searching..."):
                    try:
                        chunks = pipeline.retrieve(user_question, top_k=top_k)
                        
                        if chunks:
                            st.success(f"Found {len(chunks)} relevant chunks")
                            
                            for i, chunk in enumerate(chunks, 1):
                                with st.expander(f"📄 Result {i} - Page {chunk.metadata.get('page', '?')}"):
                                    st.write(chunk.text)
                                    st.caption(f"Relevance: {chunk.metadata.get('score', 'N/A')}")
                        else:
                            st.warning("No relevant content found")
                    
                    except Exception as e:
                        st.error(f"Error searching: {str(e)}")
    
    except Exception as e:
        st.error(f"Error loading PDF: {str(e)}")

else:
    st.info("👆 Please select or upload a PDF to begin")

# Footer
st.markdown("---")
st.markdown("""
**RAG Conversational Agent** | [GitHub](https://github.com/rushi-12320/RAG-Conversational-Agent) | [Issues](https://github.com/rushi-12320/RAG-Conversational-Agent/issues)

💡 Tip: Upload your own PDF or select from sample documents to start exploring!
""")
