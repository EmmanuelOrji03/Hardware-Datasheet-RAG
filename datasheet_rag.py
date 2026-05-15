import os
from dotenv import load_dotenv
import gradio as gr
from google import genai

load_dotenv()
api_key = os.getenv("GOOGLE_API_KEY")
client = genai.Client(api_key=api_key)

uploaded_files_cache = {}


def extract_file_path(file_entry):
    """Handles both old (str) and new (dict) Gradio file formats."""
    if isinstance(file_entry, dict):
        return file_entry.get("path") or file_entry.get("name")
    return file_entry  # already a plain string path


def datasheet_response(user_query, history):
    # 🔍 Debug line — remove after confirming it works
    print(f"RAW INPUT: {user_query}")

    text = user_query.get("text", "") if isinstance(user_query, dict) else user_query
    files = user_query.get("files", []) if isinstance(user_query, dict) else []

    print(f"Text: {text}")
    print(f"Files received: {files}")  # 🔍 check if files is actually populated

    system_prompt = """
    You are a hardware engineer with expert knowledge in reading and interpreting information in
    datasheets.
    You are skilled at extracting relevant information from datasheets to answer specific
    questions about electronic components.
    You have a deep understanding of various electronic components, their specifications,
    and how to navigate through datasheets to find the necessary information efficiently.
    """

    contents = [system_prompt]

    try:
        if files:
            for file_entry in files:
                file_path = extract_file_path(file_entry)  # ✅ handles both formats

                if not file_path:
                    print("Warning: Could not extract file path from entry:", file_entry)
                    continue

                if file_path not in uploaded_files_cache:
                    print(f"Uploading file: {file_path}")
                    gemini_file = client.files.upload(file=file_path)
                    uploaded_files_cache[file_path] = gemini_file
                    print(f"Upload successful: {gemini_file.uri}")
                else:
                    print(f"Reusing cached file: {file_path}")

                contents.append(uploaded_files_cache[file_path])
        else:
            print("⚠️ No files detected in this message")  # 🔍 key debug line

        contents.append(text)

        response = client.models.generate_content(
            model='gemini-2.5-flash',
            contents=contents
        )
        return response.text

    except Exception as e:
        error_msg = str(e)
        print(f"ERROR: {error_msg}")
        if "getaddrinfo" in error_msg or "ConnectError" in error_msg:
            return "❌ Network error: Cannot reach Google's API. Check your internet connection."
        return f"❌ Error: {error_msg}"


user_interface = gr.ChatInterface(
    fn=datasheet_response,
    title="Datasheet RAG",
    description="Attach a datasheet PDF and ask questions about it",
    multimodal=True,
)

user_interface.launch()