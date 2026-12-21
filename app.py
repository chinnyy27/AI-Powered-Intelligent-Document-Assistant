
import streamlit as st
import os
import json
import hashlib
import re
import sqlite3
import secrets
import string

from pypdf import PdfReader
from docx import Document
from google import genai
from dotenv import load_dotenv


from database import (
    create_tables,
    connect_db,
    save_document,
    save_document_chat,
    get_document_names,
    get_document_chat
)

# LOAD ENVIRONMENT VARIABLES
load_dotenv()

# CONNECT SQLITE DATABASE
create_tables()
conn = connect_db()

st.set_page_config(
    page_title="AI-Powered Intelligent Document Assistant",
    layout="wide"
)

# LOAD API KEY
load_dotenv()

HISTORY_FILE = "search_history.json"
USERS_FILE = "users.json"


# HISTORY FUNCTIONS
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return []


def save_history(history):
    conn = connect_db()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM chat_history")

    for item in history:
        cursor.execute("""
            INSERT INTO chat_history (username, question, answer)
            VALUES (?, ?, ?)
        """, (
            st.session_state.get("username", "guest"),
            item.get("question", ""),
            item.get("answer", "")
        ))

    conn.commit()
    conn.close()


# LOGIN FUNCTIONS
def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r", encoding="utf-8") as file:
            return json.load(file)
    return {}


def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


def check_username(username):
    return (
        len(username) >= 4
        and len(username) <= 20
        and bool(re.search(r"[a-z]", username))
        and bool(re.search(r"[0-9]", username))
        and bool(re.search(r"[@_-]", username))
        and bool(re.fullmatch(r"[a-z0-9@_-]+", username))
    )


def check_password(password):
    return (
        len(password) >= 8
        and bool(re.search(r"[A-Z]", password))
        and bool(re.search(r"[a-z]", password))
        and bool(re.search(r"[0-9]", password))
        and bool(re.search(r"[^A-Za-z0-9]", password))
    )


def generate_password():
    chars = string.ascii_letters + string.digits + "!@#$%&*"

    while True:
        password = ''.join(
            secrets.choice(chars) for _ in range(14)
        )

        if check_password(password):
            return password


# PAGE SETTINGS
st.set_page_config(
    page_title="AI Document Assistant",
    page_icon="📚",
    layout="wide"
)


# SESSION STATE
if "chat_history" not in st.session_state:
    st.session_state.chat_history = load_history()

if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "answer_options" not in st.session_state:
    st.session_state.answer_options = []

if "last_question" not in st.session_state:
    st.session_state.last_question = ""


# USER REGISTRATION AND LOGIN SYSTEM
if not st.session_state.logged_in:

    st.title("🔐 AI Document Assistant")
    st.subheader("Welcome! Create your account")

    login_tab, register_tab = st.tabs(
        ["Login", "Create Account"]
    )

    with register_tab:

        st.write("### Create Your Account")

        new_username = st.text_input(
            "Create Username",
            placeholder="your_name123",
            key="new_user"
        )

        st.caption(
            "Username must contain lowercase letters, digits and at least one special character (@, - or _). Uppercase letters are not allowed. (4–20 characters)"
        )

        if new_username and not check_username(new_username):
            st.markdown(
                "<p style='color:red'>❌ Use 4–20 characters with lowercase letters, digits and at least one @, - or _.</p>",
                unsafe_allow_html=True
            )

        new_password = st.text_input(
            "Create Password",
            type="password",
            key="new_pass"
        )

        if st.button("Suggest Strong Password"):
            st.session_state.password_suggestion = generate_password()

        if "password_suggestion" in st.session_state:
            st.code(st.session_state.password_suggestion)
            st.caption(
                "Copy this suggestion and paste it into both password boxes."
            )

        confirm_password = st.text_input(
            "Confirm Password",
            type="password",
            key="confirm_pass"
        )

        if st.button("Create Account"):

            users = load_users()

            if not new_username or not new_password or not confirm_password:
                st.error("Please fill all details.")

            elif not check_username(new_username):
                st.error("Please enter a valid username.")

            elif new_username.lower() in [u.lower() for u in users]:
                st.error("Username already exists.")

            elif not check_password(new_password):
                st.error("Password does not meet all requirements.")

            elif new_password != confirm_password:
                st.error("Passwords do not match.")

            else:
                users[new_username] = hash_password(new_password)

                with open(USERS_FILE, "w", encoding="utf-8") as file:
                    json.dump(users, file, indent=4)

                st.success(
                    "Account created successfully! Please login."
                )

    with login_tab:

        st.write("### Login to Your Account")

        username = st.text_input(
            "Username",
            key="login_user"
        )

        password = st.text_input(
            "Password",
            type="password",
            key="login_pass"
        )

        remember = st.checkbox("Remember me")

        if st.button("Login"):

            users = load_users()

            if (
                username in users
                and users[username] == hash_password(password)
            ):
                st.session_state.logged_in = True
                st.session_state.current_user = username
                st.rerun()

            else:
                st.error("Invalid Username or Password")

    st.stop()


# YOUR HISTORY SIDEBAR
with st.sidebar:

    st.title("📜 Your History")

    if not st.session_state.chat_history:
        st.info("Empty")

    else:
        for i, item in enumerate(
            reversed(st.session_state.chat_history)
        ):

            if item.get("type") == "file":
                st.write("📄 " + item["name"])

            else:
                question = item.get("question", "Previous Search")

                if st.button(
                    "🔍 " + question,
                    key=f"history_{i}",
                    use_container_width=True
                ):
                    st.session_state.selected_history = item

# DISPLAY SELECTED CHAT
if st.session_state.get("selected_history"):

    st.title("📜 Previous Chat")

    st.write("**Your Question:**")
    st.write(st.session_state.selected_history.get("question", ""))

    st.write("**AI Answer:**")
    st.write(st.session_state.selected_history.get("answer", ""))


# WELCOME SCREEN ANIMATION
st.markdown("""
<style>

.block-container {
    max-width: 100%;
    padding-top: 2rem;
}

.welcome {
    background: linear-gradient(135deg, #172554, #2563eb);
    color: white;
    padding: 65px 20px;
    text-align: center;
    border-radius: 20px;
    position: relative;
    overflow: hidden;
}

.welcome h1 {
    color: white;
    font-size: 38px;
}

.welcome p {
    color: #dbeafe;
    font-size: 18px;
}

.paper {
    position: fixed;
    top: -100px;
    width: 25px;
    height: 35px;
    background: white;
    border: 1px solid #93c5fd;
    z-index: 999;
    opacity: 0.8;
    animation: fall 7s linear infinite;
}

.paper:nth-child(1) {
    left: 10%;
    animation-delay: 0s;
}

.paper:nth-child(2) {
    left: 30%;
    animation-delay: 2s;
}

.paper:nth-child(3) {
    left: 50%;
    animation-delay: 1s;
}

.paper:nth-child(4) {
    left: 70%;
    animation-delay: 3s;
}

.paper:nth-child(5) {
    left: 90%;
    animation-delay: 4s;
}

@keyframes fall {
    0% {
        transform: translateY(-100px) rotate(0deg);
    }

    100% {
        transform: translateY(110vh) rotate(360deg);
    }
}

</style>

<div class="paper"></div>
<div class="paper"></div>
<div class="paper"></div>
<div class="paper"></div>
<div class="paper"></div>

<div class="welcome">
    <h1>Welcome to AI Document Assistant</h1>
    <p>Your Smart Partner for Reading, Understanding and Summarizing Documents</p>
    <h2>📚 Upload. Analyze. Understand.</h2>
</div>
""", unsafe_allow_html=True)


st.title("📚 AI-Powered Intelligent Document Assistant")

st.write(
    "Upload your document and understand it easily with AI."
)


# CONNECT GEMINI AI
api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    st.error("Gemini API Key not found. Check your .env file.")
    st.stop()

client = genai.Client(api_key=api_key)


# EXTRACT TEXT FROM DOCUMENT
def extract_text(file):

    if file.name.endswith(".pdf"):

        reader = PdfReader(file)

        return "\n".join(
            page.extract_text() or ""
            for page in reader.pages
        )

    elif file.name.endswith(".docx"):

        doc = Document(file)

        return "\n".join(
            para.text for para in doc.paragraphs
        )

    elif file.name.endswith(".txt"):

        return file.getvalue().decode("utf-8")

    return ""


# UPLOAD DOCUMENT
uploaded_file = st.file_uploader(
    "Upload your PDF, Word or Text file",
    type=["pdf", "docx", "txt"]
)

if uploaded_file:

    text = extract_text(uploaded_file)

    if not text.strip():
        st.error("No readable text found in this document.")
        st.stop()

    username = st.session_state.get("username", "guest")

    save_document(
        username,
        uploaded_file.name,
        text
    )

    st.session_state.document = text
    st.session_state.current_filename = uploaded_file.name

    st.success("Document uploaded successfully!")

    st.subheader("📄 Document Preview")

    st.text_area(
        "Extracted Content",
        text,
        height=200
    )
# PDF HISTORY IN SIDEBAR
username = st.session_state.get("username", "guest")

st.sidebar.title("📜 History")

document_names = get_document_names(username)

for filename in document_names:
    st.sidebar.write(f"📄 {filename}")

    # AI SUMMARY
    if st.button("Generate AI Summary"):

        with st.spinner("AI is analyzing your document..."):

            prompt = f"""
            Read the following document carefully.

            Provide:

            1. Short Summary
            2. Detailed Summary
            3. Simple Explanation
            4. Important Key Points
            5. Conclusion

            Explain in simple English.
            Do not invent facts.

            Document:
            {text[:30000]}
            """

            try:

                response = client.models.generate_content(
                    model="gemini-3.5-flash-lite",
                    contents=prompt
                )

                st.session_state.summary = response.text
                st.session_state.document = text

            except Exception as e:

                st.error(f"AI Error: {e}")


    # DISPLAY RESULT
    if "summary" in st.session_state:

        st.subheader("🤖 AI Generated Summary")

        st.markdown(st.session_state.summary)

        st.download_button(
            "Download Summary",
            st.session_state.summary,
            file_name="summary.txt"
        )

        st.divider()


        # ASK QUESTIONS
        st.subheader("💬 Chat With Your Document")

        question = st.text_input(
            "Ask a question about your document"
        )


        if st.button("Ask AI"):

            if question:

                with st.spinner("Finding your answer..."):

                    try:

                        prompt = f"""
                        Answer the question using only
                        the following document.

                        If the answer is not present,
                        clearly say that.

                        Document:
                        {st.session_state.document[:30000]}

                        Question:
                        {question}
                        """

                        answer = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=prompt
                        )


                        # GENERATE TWO SHORT ANSWER OPTIONS

                        options_response = client.models.generate_content(
                            model="gemini-3.5-flash-lite",
                            contents=f"""
                            Rewrite the following answer in TWO different ways.

                            Both answers must:
                            - Be short and simple.
                            - Have exactly the same meaning.
                            - Use different sentence formations.
                            - Be easy to understand.

                            Answer:
                            {answer.text}

                            Give only:
                            1. First short version
                            2. Second short version
                            """
                        )

                        options = [
                            line.strip()
                            for line in options_response.text.splitlines()
                            if line.strip()
                        ]

                        options = [
                            line.split(".", 1)[-1].strip()
                            for line in options
                            if line.strip().startswith(("1.", "2."))
                        ]

                        if len(options) == 2:
                            st.session_state.answer_options = options
                        else:
                            st.session_state.answer_options = [
                                answer.text,
                                answer.text
                            ]

                        st.session_state.last_question = question

                        st.session_state.chat_history.append({
                            "question": question,
                            "answer": answer.text
                        })
                        save_document_chat(
                             st.session_state.get("username", "guest"),
                             st.session_state.get("current_filename", ""),
                             question,
                             answer.text
                        )

                    except Exception as e:

                        st.error(f"AI Error: {e}")


        # DISPLAY TWO ANSWER OPTIONS
        if st.session_state.answer_options:

            st.write("### Choose your preferred answer")

            choice = st.radio(
                "Select your preferred answer:",
                ["I prefer 1", "I prefer 2"],
                key="answer_preference"
            )

            if choice == "I prefer 1":
                st.write(st.session_state.answer_options[0])

            else:
                st.write(st.session_state.answer_options[1])
