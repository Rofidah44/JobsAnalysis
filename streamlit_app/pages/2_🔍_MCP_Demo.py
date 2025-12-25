import streamlit as st
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Force reload of mcp_client to get latest changes
import importlib
import src.mcp_client
importlib.reload(src.mcp_client)

from src.mcp_client import (
    call_mcp_analyze_resume, 
    call_mcp_fetch_jobs,
    call_mcp_generate_cover_letter,
    format_json_for_display, 
    get_sample_resume_names, 
    get_sample_resume
)
from src.helper import extract_text_from_pdf

# Page configuration
st.set_page_config(
    page_title="Ai Job Analyzer - MCP Demo",
    page_icon="🔍",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .main {
        background-color: #CCCCFF;
    }
    
    .json-box {
        background: #1e1e1e;
        color: #d4d4d4;
        padding: 1.5rem;
        border-radius: 10px;
        font-family: 'Courier New', monospace;
        font-size: 0.9rem;
        overflow-x: auto;
        white-space: pre-wrap;
        word-wrap: break-word;
        margin: 1rem 0;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
    }
    
    .request-box {
        border-left: 5px solid #4a90e2;
    }
    
    .response-box {
        border-left: 5px solid #26de81;
    }
    
    .header-container {
        background: linear-gradient(135deg, #6b7fd7 0%, #8b5fbf 100%);
        padding: 2rem;
        border-radius: 15px;
        text-align: center;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 8px 12px rgba(107, 127, 215, 0.3);
    }
    
    .metric-card {
        background: white;
        padding: 1.2rem;
        border-radius: 12px;
        box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
        text-align: center;
    }
    
    .success-badge {
        background: #26de81;
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
    }
    
    .error-badge {
        background: #e74c3c;
        color: white;
        padding: 0.4rem 1rem;
        border-radius: 20px;
        font-weight: bold;
        display: inline-block;
    }
    
    .stButton > button {
        background: linear-gradient(135deg, #6b7fd7 0%, #8b5fbf 100%);
        color: white;
        font-weight: 600;
        border-radius: 12px;
        padding: 0.75rem 2rem;
        border: none;
        box-shadow: 0 4px 12px rgba(107, 127, 215, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(107, 127, 215, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="header-container">
    <h1 style="margin: 0; font-size: 2.5rem;">🔍 Ai Job Analyzer - MCP Demo</h1>
    <p style="margin-top: 0.5rem; font-size: 1.1rem; opacity: 0.95;">
        See Model Context Protocol (MCP) in Action - Request & Response Viewer
    </p>
</div>
""", unsafe_allow_html=True)

# Introduction
st.markdown("""
### 📖 What is MCP?

**Model Context Protocol (MCP)** is a standardized protocol for AI applications to communicate with external tools and services. 
This page demonstrates how our resume analyzer uses MCP to process requests and return responses.

**How it works:**
1. **Client** sends a request to the **MCP Server** with tool name and parameters
2. **MCP Server** processes the request using the appropriate tool
3. **Server** returns a structured JSON response with the results
4. You can see the **exact JSON communication** below!
""")

st.divider()

# Resume Input Section (Common for Resume Analysis and Cover Letter)
if 'resume_text' not in st.session_state:
    st.session_state.resume_text = ""

with st.expander("📝 Resume Input (Required for Analysis & Cover Letter)", expanded=not bool(st.session_state.resume_text)):
    input_method = st.radio(
        "Choose input method:",
        ["Use Sample Resume", "Upload PDF", "Paste Text"],
        horizontal=True
    )

    if input_method == "Use Sample Resume":
        sample_names = get_sample_resume_names()
        selected_sample = st.selectbox("Select a sample resume:", sample_names)
        if st.button("Load Sample Resume"):
            st.session_state.resume_text = get_sample_resume(selected_sample)
            st.success(f"✅ Loaded sample resume: {selected_sample}")

    elif input_method == "Upload PDF":
        uploaded_file = st.file_uploader("Upload your resume (PDF)", type=["pdf"])
        if uploaded_file:
            with st.spinner("Extracting text from PDF..."):
                st.session_state.resume_text = extract_text_from_pdf(uploaded_file)
                st.success("✅ PDF text extracted successfully!")

    else:  # Paste Text
        pasted_text = st.text_area(
            "Paste your resume text here:",
            height=200,
            value=st.session_state.resume_text,
            placeholder="Enter resume text here..."
        )
        if pasted_text:
            st.session_state.resume_text = pasted_text

    # Display current resume text preview
    if st.session_state.resume_text:
        st.info(f"Resume text loaded ({len(st.session_state.resume_text)} chars)")


st.divider()

# MCP Tools Tabs
st.markdown("### 🚀 Step 2: Choose an MCP Tool to Test")
tab1, tab2, tab3 = st.tabs(["📊 Analyze Resume", "💼 Fetch Jobs", "✉️ Generate Cover Letter"])

# Tab 1: Analyze Resume
with tab1:
    st.markdown("#### Test `analyze_resume` Tool")
    st.markdown("Analyzes the resume to provide summary, skill gaps, roadmap, and ATS score.")
    
    col1, col2 = st.columns([3, 1])
    with col1:
        st.markdown("Click button to send analysis request.")
    with col2:
        test_analyze_btn = st.button("🔬 Analyze Resume", type="primary", use_container_width=True, key="btn_analyze")

    if test_analyze_btn:
        if not st.session_state.resume_text:
            st.error("❌ Please provide resume text above first!")
        else:
            with st.spinner("⏳ Calling MCP Server (analyze_resume)..."):
                mcp_result = call_mcp_analyze_resume(st.session_state.resume_text)
                st.session_state.mcp_result = mcp_result
            st.success("✅ MCP Server responded!")


# Tab 2: Fetch Jobs
with tab2:
    st.markdown("#### Test `fetch_jobs` Tool")
    st.markdown("Searches for jobs using RapidAPI.")
    
    col1, col2 = st.columns(2)
    with col1:
        search_keywords = st.text_input("Keywords", value="Data Scientist", placeholder="e.g. Python Developer")
    with col2:
        search_location = st.text_input("Location", value="Saudi Arabia", placeholder="e.g. Remote, Riyadh")
        
    if st.button("💼 Fetch Jobs", type="primary", key="btn_fetch"):
        with st.spinner("⏳ Calling MCP Server (fetch_jobs)..."):
            mcp_result = call_mcp_fetch_jobs(search_keywords, search_location)
            st.session_state.mcp_result = mcp_result
        st.success("✅ MCP Server responded!")


# Tab 3: Generate Cover Letter
with tab3:
    st.markdown("#### Test `generate_cover_letter` Tool")
    st.markdown("Generates a personalized cover letter based on resume and job details.")
    
    col1, col2 = st.columns(2)
    with col1:
        cl_job_title = st.text_input("Job Title", placeholder="e.g. Senior Software Engineer")
    with col2:
        cl_company = st.text_input("Company Name", placeholder="e.g. Tech Corp")
        
    cl_job_desc = st.text_area("Job Description (Optional)", height=100, placeholder="Paste job description here...")
    
    if st.button("✉️ Generate Cover Letter", type="primary", key="btn_cover"):
        if not st.session_state.resume_text:
            st.error("❌ Please provide resume text above first!")
        elif not cl_job_title or not cl_company:
            st.error("❌ Please provide Job Title and Company Name")
        else:
            with st.spinner("⏳ Calling MCP Server (generate_cover_letter)..."):
                mcp_result = call_mcp_generate_cover_letter(
                    cl_job_title, 
                    cl_company, 
                    st.session_state.resume_text, 
                    cl_job_desc
                )
                st.session_state.mcp_result = mcp_result
            st.success("✅ MCP Server responded!")


# Display MCP Communication (Common Section)
if 'mcp_result' in st.session_state:
    st.divider()
    st.markdown("### 📡 Step 3: View MCP Communication")
    
    mcp_result = st.session_state.mcp_result
    
    # Request Info parsing
    tool_name = mcp_result.get('request', {}).get('params', {}).get('name', 'Unknown')
    
    # Metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Tool Called", tool_name)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        st.metric("Response Time", f"{mcp_result['duration_ms']}ms")
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col3:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        status = "Success ✅" if mcp_result['success'] else "Error ❌"
        st.metric("Status", status)
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col4:
        st.markdown('<div class="metric-card">', unsafe_allow_html=True)
        timestamp = mcp_result['timestamp'].split('T')[1].split('.')[0]
        st.metric("Time", timestamp)
        st.markdown('</div>', unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Request & Response
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("#### 📤 MCP REQUEST (Client → Server)")
        request_json = format_json_for_display(mcp_result['request'])
        st.markdown(f'<div class="json-box request-box">{request_json}</div>', unsafe_allow_html=True)
        
        st.download_button(
            label="📋 Copy Request JSON",
            data=request_json,
            file_name="mcp_request.json",
            mime="application/json",
            key="request_download"
        )
    
    with col2:
        st.markdown("#### 📥 MCP RESPONSE (Server → Client)")
        response_json = format_json_for_display(mcp_result['response'])
        st.markdown(f'<div class="json-box response-box">{response_json}</div>', unsafe_allow_html=True)
        
        st.download_button(
            label="📋 Copy Response JSON",
            data=response_json,
            file_name="mcp_response.json",
            mime="application/json",
            key="response_download"
        )
    
    st.divider()
    
    # Explanation based on tool
    st.markdown("### 💡 Understanding the Communication")
    st.markdown(f"""
    **Request Details:**
    - Method: `{mcp_result['request']['method']}`
    - Tool: `{tool_name}`
    - ID: `{mcp_result['request']['id']}`
    
    **This demonstrates:**
    - ✅ Client-Server communication using MCP
    - ✅ Structured JSON request/response format
    - ✅ Tool invocation (`{tool_name}`) through the MCP protocol
    - ✅ Real-time processing and response
    """)

# Footer
st.divider()
st.markdown("""
<div style="text-align: center; color: #7f8c8d; font-size: 0.9rem;">
</div>
""", unsafe_allow_html=True)
