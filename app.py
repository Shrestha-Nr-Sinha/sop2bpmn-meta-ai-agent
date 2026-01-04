import streamlit as st
import os
import shutil
from dotenv import load_dotenv

# Import your existing agents
from agents.text_extractor import extract_content
from agents.process_agent import ProcessAgent
from agents.bpmn_generator import generate_bpmn_xml

# Load environment variables
load_dotenv()

# --- PAGE CONFIGURATION ---
st.set_page_config(page_title="SOP to BPMN Converter", page_icon="🤖", layout="wide")

# --- CUSTOM CSS FOR BETTER LOOK ---
st.markdown("""
    <style>
    .stButton>button {
        width: 100%;
        background-color: #FF4B4B;
        color: white;
    }
    .success-box {
        padding: 1rem;
        background-color: #d4edda;
        border-radius: 0.5rem;
        color: #155724;
    }
    </style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.title("🤖 AI BPMN Agent")
st.markdown("Upload your **Standard Operating Procedure (SOP)** text or image, and get a Signavio-ready **BPMN 2.0 XML** file with risk & control metadata.")

# --- SIDEBAR (Settings) ---
with st.sidebar:
    st.header("⚙️ Settings")
    api_key_status = "✅ Connected" if os.getenv("GEMINI_API_KEY") else "❌ Missing Key"
    st.write(f"API Status: {api_key_status}")
    st.info("Files are processed securely and not stored permanently.")

# --- MAIN LOGIC ---
uploaded_file = st.file_uploader("Upload SOP (PDF, DOCX, TXT, PNG, JPG)", type=['pdf', 'docx', 'txt', 'png', 'jpg', 'jpeg'])

if uploaded_file is not None:
    # 1. SAVE UPLOADED FILE TO TEMP
    # We need to save it because your 'text_extractor' expects a file path
    os.makedirs("temp", exist_ok=True)
    temp_path = os.path.join("temp", uploaded_file.name)
    
    with open(temp_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    
    st.success(f"File uploaded: {uploaded_file.name}")

    # Display Preview (if image)
    if uploaded_file.type.startswith('image'):
        st.image(uploaded_file, caption="Process Preview", use_column_width=True)
    
    # 2. PROCESS BUTTON
    if st.button("🚀 Generate BPMN Model"):
        with st.spinner("Reading file content..."):
            try:
                # Step A: Extract
                content = extract_content(temp_path)
                
                # Step B: AI Analysis
                with st.spinner("🤖 Analyzing process logic, risks, and controls..."):
                    agent = ProcessAgent()
                    process_json = agent.analyze_process(content)
                
                # Check for errors in JSON
                if "error" in process_json:
                    st.error(f"AI Error: {process_json['error']}")
                else:
                    # Show extracted data validation
                    with st.expander("👀 View Extracted Process Logic (JSON)"):
                        st.json(process_json)
                    
                    # Step C: Generate XML
                    with st.spinner("📝 Constructing BPMN XML with layout..."):
                        bpmn_xml = generate_bpmn_xml(process_json)
                    
                    # 3. DOWNLOAD RESULT
                    st.markdown("---")
                    st.markdown('<div class="success-box">✅ Conversion Complete!</div>', unsafe_allow_html=True)
                    st.write("") # Spacer
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.download_button(
                            label="📥 Download BPMN File",
                            data=bpmn_xml,
                            file_name=f"{os.path.splitext(uploaded_file.name)[0]}.bpmn",
                            mime="application/xml"
                        )
                    with col2:
                        st.info("Import this file directly into SAP Signavio or bpmn.io")
                        
            except Exception as e:
                st.error(f"An error occurred: {e}")
            finally:
                # Cleanup: Remove temp file to keep it clean
                if os.path.exists(temp_path):
                    os.remove(temp_path)

else:
    st.info("👆 Please upload a file to begin.")

    # to run: python -m streamlit run app.py