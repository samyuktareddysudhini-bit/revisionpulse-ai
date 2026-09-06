import streamlit as st
import google.generativeai as genai
from PIL import Image
import pypdf
import io

# Page Configuration
st.set_page_config(
    page_title="RevisionPulse AI",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Styling
st.markdown("""
    <style>
    .main-title {
        font-size: 3.2rem !important;
        font-weight: 800 !important;
        background: linear-gradient(90deg, #4F46E5, #9333EA, #EC4899);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0px;
    }
    .sub-title {
        text-align: center;
        color: #6B7280;
        font-size: 1.2rem;
        margin-bottom: 30px;
    }
    .stButton>button {
        width: 100%;
        background: linear-gradient(90deg, #4F46E5, #7C3AED);
        color: white;
        font-weight: bold;
        padding: 12px;
        border-radius: 10px;
        border: none;
        font-size: 1.1rem;
    }
    .stButton>button:hover {
        background: linear-gradient(90deg, #4338CA, #6D28D9);
        color: white;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize Session State History
if 'history' not in st.session_state:
    st.session_state['history'] = []

# Application Header
st.markdown("<h1 class='main-title'>⚡ REVISIONPULSE AI</h1>", unsafe_allow_html=True)
st.markdown("<p class='sub-title'>Transform raw syllabus, PDFs & notes into instant revision flashcards, summaries, and self-quizzes.</p>", unsafe_allow_html=True)

# Insert your actual Gemini API key between the quotes below
DEFAULT_API_KEY = " "

# Sidebar - Configuration & History
with st.sidebar:
    st.header("🔑 Configuration")
    api_key = st.text_input("Enter Gemini API Key:", value=DEFAULT_API_KEY, type="password")
    
    st.markdown("---")
    st.header("📜 Revision History")
    
    if st.session_state['history']:
        history_labels = [f"{i+1}. {item['name']}" for i, item in enumerate(st.session_state['history'])]
        chosen_label = st.selectbox("Select past search:", history_labels)
        
        chosen_index = history_labels.index(chosen_label)
        if st.button("📂 Load Selected Session"):
            st.session_state['output'] = st.session_state['history'][chosen_index]['output']
            st.session_state['current_title'] = st.session_state['history'][chosen_index]['name']
            st.rerun()
            
        if st.button("🗑️ Clear History"):
            st.session_state['history'] = []
            if 'output' in st.session_state:
                del st.session_state['output']
            st.rerun()
    else:
        st.info("No saved revisions yet. Generated study tools will appear here.")
        
    st.markdown("---")
    st.markdown("### 🎓 About")
    st.info("RevisionPulse AI uses LLMs to convert unstructured syllabus and lecture notes into active-learning flashcards and self-evaluating tests.")

# Helper Function: Extract Text from PDF
def extract_pdf_text(uploaded_file):
    pdf_reader = pypdf.PdfReader(uploaded_file)
    text = ""
    for page in pdf_reader.pages:
        extracted = page.extract_text()
        if extracted:
            text += extracted + "\n"
    return text

# Input Study Material Section
st.subheader("📥 Input Study Material")

input_type = st.radio("Choose Input Method:", ["Text / Syllabus", "Upload File (PDF / Image)"])

study_content = ""
image_data = None
session_title = "Untitled Revision"

if input_type == "Text / Syllabus":
    study_content = st.text_area(
        "Paste your notes, syllabus, or lecture transcript here:",
        height=220,
        placeholder="Paste syllabus modules, text chapters, or exam notes..."
    )
    if study_content.strip():
        session_title = study_content.strip()[:25] + "..."
else:
    uploaded_file = st.file_uploader(
        "Upload your study file (PDF, PNG, JPG):",
        type=["pdf", "png", "jpg", "jpeg"]
    )
    if uploaded_file is not None:
        session_title = uploaded_file.name
        if uploaded_file.type == "application/pdf":
            with st.spinner("Extracting text from PDF..."):
                study_content = extract_pdf_text(uploaded_file)
                st.success(f"Successfully extracted content from {uploaded_file.name}")
        else:
            image_data = Image.open(uploaded_file)
            st.image(image_data, caption="Uploaded Image Preview", width=350)
            study_content = "Please analyze the provided image containing study/syllabus material."

generate_btn = st.button("⚡ Generate Revision Pulse")

st.markdown("---")

# Interactive Output Section
st.subheader("🎯 Interactive Output")

if generate_btn:
    if not api_key:
        st.error("Please enter your Gemini API Key in the sidebar to proceed.")
    elif not study_content and image_data is None:
        st.warning("Please enter text or upload a document/image first.")
    else:
        try:
            genai.configure(api_key=api_key)
            model = genai.GenerativeModel('gemini-3.6-flash')
            
            with st.spinner("Analyzing material and generating study tools..."):
                prompt = """
                You are an expert AI tutor. Analyze the provided study material and generate a structured response formatted in Markdown using EXACTLY three section headers:

                ===SUMMARY===
                Provide a clear, high-impact summary of key concepts in bullet points. Highlight key formulas, definitions, or critical algorithms.

                ===FLASHCARDS===
                Create 5 revision flashcards formatted like this:
                *Flashcard 1: [Concept/Question]*
                > *Answer:* [Concise Answer]

                ===QUIZ===
                Create 3 Multiple Choice Questions (MCQs) and 1 conceptual question.
                At the bottom, wrap the answers in this HTML drop-down element so they are hidden until clicked:
                <details>
                <summary><b>Click to Reveal Answer Key</b></summary>

                1. Correct Option: [Explanation]
                2. Correct Option: [Explanation]
                3. Correct Option: [Explanation]
                </details>
                """

                if image_data:
                    response = model.generate_content([prompt, image_data])
                else:
                    response = model.generate_content(f"{prompt}\n\nSTUDY MATERIAL:\n{study_content}")

                output_text = response.text
                
                st.session_state['output'] = output_text
                st.session_state['current_title'] = session_title
                
                # Append to history list
                st.session_state['history'].append({
                    "name": session_title,
                    "output": output_text
                })
                st.rerun()

        except Exception as e:
            st.error(f"Error generating output: {str(e)}")

if 'output' in st.session_state:
    if 'current_title' in st.session_state:
        st.caption(f"Currently viewing revision for: *{st.session_state['current_title']}*")
        
    raw_text = st.session_state['output']
    
    summary_content = ""
    flashcard_content = ""
    quiz_content = ""

    if "===SUMMARY===" in raw_text and "===FLASHCARDS===" in raw_text:
        parts = raw_text.split("===FLASHCARDS===")
        summary_content = parts[0].replace("===SUMMARY===", "").strip()
        
        if "===QUIZ===" in parts[1]:
            subparts = parts[1].split("===QUIZ===")
            flashcard_content = subparts[0].strip()
            quiz_content = subparts[1].strip()
        else:
            flashcard_content = parts[1].strip()
    else:
        summary_content = raw_text
        flashcard_content = raw_text
        quiz_content = raw_text

    tab1, tab2, tab3 = st.tabs(["📌 Smart Summary", "🃏 Flashcards", "📝 Self-Quiz"])
    
    with tab1:
        st.markdown(summary_content)
    
    with tab2:
        st.info("💡 Read each card question, then review the hidden answer block underneath.")
        st.markdown(flashcard_content)

    with tab3:
        st.info("💡 Complete the quiz questions below, then expand the Answer Key at the bottom to verify your answers.")
        st.markdown(quiz_content, unsafe_allow_html=True)
else:
    st.info("Your generated summaries, flashcards, and quizzes will appear here after clicking Generate.")