import sys
import os
import gradio as gr
import uuid

# Ensure Windows PowerShell stdout handles UTF-8 emojis cleanly
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass

from agents import process_student_query, format_code_response
from db import init_db


def get_chat_keyword(query: str) -> str:
    """
    Extracts a clean, short keyword summary from student queries for the sidebar list.
    """
    clean_q = query.strip()
    lower_q = clean_q.lower()
    
    if "dutch" in lower_q or ("sort" in lower_q and "flag" in lower_q):
        return "💻 Dutch Flag Sort"
    elif "3x" in lower_q or "algebra" in lower_q or ("solve" in lower_q and "=" in lower_q):
        return "📐 Algebra Equation"
    elif "photosynthesis" in lower_q or "biology" in lower_q or "plant" in lower_q:
        return "🔬 Photosynthesis Biology"
    elif "essay" in lower_q or "grammar" in lower_q or "review" in lower_q:
        return "📝 Essay Grammar Review"
    elif "war" in lower_q or "history" in lower_q or "timeline" in lower_q:
        return "📜 World War II History"
    elif "quiz" in lower_q or "multiple-choice" in lower_q or "question" in lower_q:
        return "🧩 Practice Quiz"
    elif "fibonacci" in lower_q or "python" in lower_q or "code" in lower_q:
        return "💻 Python Fibonacci"
    else:
        words = clean_q.split()[:4]
        summary = " ".join(words)
        if len(clean_q.split()) > 4:
            summary += "..."
        return f"💬 {summary}"

def load_sidebar_records():
    """
    Fetches chat history and quizzes from MongoDB and formats them into sidebar choices.
    """
    db, chat_col, quiz_col = init_db()
    
    record_store = {}
    history_choices = []
    quiz_choices = []
    
    if db is not None and chat_col is not None:
        chat_records = list(chat_col.find({}).sort("timestamp", -1))
        for r in chat_records:
            sid = r.get("session_id", str(uuid.uuid4())[:8])
            q = r.get("query", "")
            kw = get_chat_keyword(q)
            ts = r.get("timestamp", "").strftime("%H:%M") if hasattr(r.get("timestamp"), "strftime") else ""
            label = f"🗑️ {kw}  ({ts if ts else sid[:6]})"
            
            unique_key = label
            counter = 1
            while unique_key in record_store:
                unique_key = f"{label} #{counter}"
                counter += 1
                
            history_choices.append(unique_key)
            record_store[unique_key] = {
                "session_id": sid,
                "query": q,
                "response": r.get("response", ""),
                "status": r.get("status", "success"),
                "record_id": str(r.get("_id", "")),
                "type": "chat"
            }
            
    if db is not None and quiz_col is not None:
        quiz_records = list(quiz_col.find({}).sort("timestamp", -1))
        for qz in quiz_records:
            sid = qz.get("session_id", str(uuid.uuid4())[:8])
            topic = qz.get("topic_query", "")
            kw = get_chat_keyword(topic)
            ts = qz.get("timestamp", "").strftime("%H:%M") if hasattr(qz.get("timestamp"), "strftime") else ""
            label = f"🗑️ 🧩 Quiz: {kw}  ({ts if ts else sid[:6]})"
            
            unique_key = label
            counter = 1
            while unique_key in record_store:
                unique_key = f"{label} #{counter}"
                counter += 1
                
            quiz_choices.append(unique_key)
            record_store[unique_key] = {
                "session_id": sid,
                "query": topic,
                "response": qz.get("quiz_content", ""),
                "status": "quiz",
                "record_id": str(qz.get("_id", "")),
                "type": "quiz"
            }
            
    if not history_choices:
        history_choices = ["(No chat history found)"]
    if not quiz_choices:
        quiz_choices = ["(No saved quizzes found)"]
        
    return history_choices, quiz_choices, record_store

def handle_query(query_text: str, session_id_state: str, current_store: dict):
    """
    Processes user query and updates sidebar history dynamically without visible session ID box.
    """
    if not query_text or not query_text.strip():
        h_choices, q_choices, new_store = load_sidebar_records()
        return (
            "### 💡 Prompt Required\n\nPlease type your study question, math problem, essay, or quiz topic in the box.",
            session_id_state,
            "**Status:** Idle\n\nNo query submitted.",
            gr.Radio(choices=h_choices),
            gr.Radio(choices=q_choices),
            new_store
        )
    
    session_id = session_id_state if session_id_state and session_id_state.strip() else str(uuid.uuid4())[:8]
    
    result = process_student_query(query=query_text.strip(), session_id=session_id)
    
    formatted_resp = format_code_response(result.get('response', ''))
    
    response_md = f"""<div style="background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.3);">

### ✦ Tutor Response

{formatted_resp}

</div>"""
    
    status_badge = "🟢 Live AI Agent" if result.get('status') == 'success' else "🟡 Local Academic Solver"
    
    breakdown_info = f"""### 🤖 Multi-Agent Execution Status

- **Status:** `{result.get('status', 'N/A').upper()}` ({status_badge})
- **Session ID:** `{result.get('session_id')}`
- **MongoDB Record ID:** `{result.get('record_id', 'N/A')}`
- **Generated Quiz ID:** `{result.get('quiz_id', 'N/A')}`

---

#### 🌐 Active Sub-Agents:
- 📐 **Math Helper Agent** — Algebra, Calculus, Calculations
- 🔬 **Science Expert Agent** — Physics, Chemistry, Biology
- 📝 **Essay Reviewer Agent** — Grammar, Style, Proofreading
- 📜 **History Guide Agent** — Timelines, Events, Figures
- 💻 **Coding Tutor Agent** — Python, HTML, JS, Data Structures
- ❓ **Quiz Generator Agent** — Practice Quizzes & Solutions
"""
    
    h_choices, q_choices, new_store = load_sidebar_records()
    
    return response_md, session_id, breakdown_info, gr.Radio(choices=h_choices), gr.Radio(choices=q_choices), new_store

def load_selected_chat(selected_item: str, record_store: dict):
    """
    Loads a past chat or quiz selected from the sidebar history into the main workspace.
    """
    if not selected_item or selected_item not in record_store:
        return "", "", "<div style='color: #8b949e;'>Select a chat item from the left sidebar to inspect...</div>", "Ready"
        
    item = record_store[selected_item]
    query = item.get("query", "")
    resp = format_code_response(item.get("response", ""))
    sid = item.get("session_id", "")
    item_type = item.get("type", "chat")
    
    response_md = f"""<div style="background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 20px; box-shadow: 0 4px 20px rgba(0,0,0,0.3);">

### ✦ {'Saved Quiz' if item_type == 'quiz' else 'Historical Response'}

{resp}

</div>"""

    breakdown_info = f"""### 📜 Loaded History Item

- **Session ID:** `{sid}`
- **Type:** `{item_type.upper()}`
- **Status:** `{item.get('status', 'N/A').upper()}`
- **MongoDB Record ID:** `{item.get('record_id', 'N/A')}`

---
#### 🌐 Master Coordinator: `Tutor Supervisor Agent`
- 📐 Math Helper Agent &nbsp; 🔬 Science Expert Agent &nbsp; 📝 Essay Reviewer Agent  
- 📜 History Guide Agent &nbsp; 💻 Coding Tutor Agent &nbsp; ❓ Quiz Generator Agent
"""
    return query, sid, response_md, breakdown_info

def open_delete_modal(selected_history: str, selected_quiz: str, store_state: dict):
    """
    Triggers the popup confirmation modal asking the user to confirm deletion.
    """
    target_key = selected_history or selected_quiz
    if not target_key or target_key not in store_state:
        msg = "⚠️ Please select a chat or quiz session from the left sidebar list first."
        return gr.Column(visible=True), msg, ""
        
    item = store_state[target_key]
    sid = item.get("session_id", "")
    query = item.get("query", "")
    
    msg = f"### ⚠️ Confirm Chat Deletion\nAre you sure you want to permanently delete chat session **`{sid}`** (*\"{query[:40]}...\"*) from MongoDB?"
    return gr.Column(visible=True), msg, target_key

def confirm_and_execute_delete(target_key_state: str, store_state: dict):
    """
    Executes deletion upon user clicking 'OK' in the popup confirmation modal.
    """
    if not target_key_state or target_key_state not in store_state:
        h_choices, q_choices, new_store = load_sidebar_records()
        return (
            gr.Column(visible=False),
            "<div style='background: #161b22; border: 1px solid #ef4444; border-radius: 14px; padding: 20px; color: #f87171;'>⚠️ Invalid target session.</div>",
            "Status: Ready",
            gr.Radio(choices=h_choices, value=None),
            gr.Radio(choices=q_choices, value=None),
            new_store
        )
        
    item = store_state[target_key_state]
    sid = item.get("session_id")
    
    # Delete matching documents from MongoDB
    db, chat_col, quiz_col = init_db()
    if chat_col is not None and sid:
        chat_col.delete_many({"session_id": sid})
    if quiz_col is not None and sid:
        quiz_col.delete_many({"session_id": sid})
        
    h_choices, q_choices, new_store = load_sidebar_records()
    
    reset_resp = f"""<div style="background: #161b22; border: 1px solid #10b981; border-radius: 14px; padding: 20px; color: #34d399;">

### 🗑️ Chat Session Deleted

Successfully deleted chat session `"{sid}"` from MongoDB database.

</div>"""
    reset_breakdown = "**Status:** Session Deleted Successfully\n\nSelect another conversation from the sidebar or type a new query."
    
    return gr.Column(visible=False), reset_resp, reset_breakdown, gr.Radio(choices=h_choices, value=None), gr.Radio(choices=q_choices, value=None), new_store

def cancel_delete_modal():
    """
    Hides the popup confirmation modal when 'Cancel' is clicked.
    """
    return gr.Column(visible=False)

def create_new_chat():
    """
    Clears workspace and generates a new session ID state.
    """
    new_sid = str(uuid.uuid4())[:8]
    welcome_resp = "<div style='background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 24px; color: #8b949e;'>✦ New conversation started! Type your question in the bar above...</div>"
    welcome_breakdown = "**Status:** Ready for new query\n\nSubmit a prompt to run multi-agent supervisor."
    return "", new_sid, welcome_resp, welcome_breakdown

def refresh_sidebar_ui():
    """
    Refreshes the sidebar lists directly from MongoDB.
    """
    h_choices, q_choices, new_store = load_sidebar_records()
    return gr.Radio(choices=h_choices), gr.Radio(choices=q_choices), new_store

# Gemini CSS
gemini_css = """
/* Base Theme */
body, .gradio-container {
    background-color: #090d16 !important;
    color: #e6edf3 !important;
    font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
}

/* Gradio Toggleable Sidebar */
.sidebar {
    background-color: #161b22 !important;
    border-right: 1px solid #30363d !important;
    padding: 16px !important;
}

/* Delete Confirmation Modal Popup */
.delete-modal-box {
    background: #161b22 !important;
    border: 2px solid #ef4444 !important;
    border-radius: 16px !important;
    padding: 20px !important;
    box-shadow: 0 10px 30px rgba(239, 68, 68, 0.4) !important;
    margin-bottom: 16px !important;
}

/* Header Banner */
.gemini-header-banner {
    background: linear-gradient(135deg, #161b22 0%, #1e2640 50%, #2d1b4e 100%);
    border: 1px solid rgba(255, 255, 255, 0.1);
    border-radius: 16px;
    padding: 18px 24px;
    margin-bottom: 16px;
    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.4);
}

.gemini-title-text {
    font-size: 24px;
    font-weight: 700;
    background: linear-gradient(90deg, #38bdf8, #c084fc, #fb7185);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    margin: 0;
}

.gemini-subtext {
    color: #94a3b8;
    font-size: 13px;
    margin-top: 4px;
}

/* Gemini Pill Input Bar Row */
.gemini-input-bar-container {
    background: #1e1e24 !important;
    border: 1px solid #3c4043 !important;
    border-radius: 28px !important;
    padding: 6px 12px 6px 18px !important;
    align-items: center !important;
    box-shadow: 0 4px 16px rgba(0, 0, 0, 0.4) !important;
    margin-bottom: 12px !important;
}

.gemini-input-bar-container:focus-within {
    border-color: #4285f4 !important;
    box-shadow: 0 0 0 2px rgba(66, 133, 244, 0.3) !important;
}

.gemini-text-input textarea, .gemini-text-input input {
    background: transparent !important;
    border: none !important;
    color: #e6edf3 !important;
    font-size: 15px !important;
    box-shadow: none !important;
}

.gemini-model-select select, .gemini-model-select div {
    background: #161b22 !important;
    border: 1px solid #30363d !important;
    color: #38bdf8 !important;
    border-radius: 16px !important;
    font-size: 13px !important;
    padding: 4px 8px !important;
}

.gemini-send-btn {
    background: linear-gradient(135deg, #2563eb, #7c3aed) !important;
    border: none !important;
    color: white !important;
    font-size: 20px !important;
    font-weight: bold !important;
    border-radius: 50% !important;
    width: 44px !important;
    height: 44px !important;
    min-width: 44px !important;
    max-width: 44px !important;
    display: flex !important;
    align-items: center !important;
    justify-content: center !important;
    cursor: pointer !important;
    transition: transform 0.2s ease, box-shadow 0.2s ease !important;
}

.gemini-send-btn:hover {
    transform: scale(1.08) !important;
    box-shadow: 0 0 14px rgba(124, 58, 237, 0.7) !important;
}

/* Sidebar Buttons */
.new-chat-btn {
    background: linear-gradient(135deg, #38bdf8 0%, #818cf8 100%) !important;
    border: none !important;
    color: #0f172a !important;
    font-weight: 700 !important;
    border-radius: 12px !important;
    padding: 10px 14px !important;
}

.delete-chat-btn {
    background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%) !important;
    border: none !important;
    color: white !important;
    font-weight: 700 !important;
    border-radius: 12px !important;
    padding: 10px 14px !important;
    box-shadow: 0 4px 12px rgba(239, 68, 68, 0.3) !important;
    transition: all 0.2s ease !important;
}
.delete-chat-btn:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 18px rgba(239, 68, 68, 0.5) !important;
}

/* Sidebar Radio list styling */
.gr-radio label {
    background-color: #0d1117 !important;
    border: 1px solid #21262d !important;
    border-radius: 8px !important;
    margin-bottom: 6px !important;
    padding: 8px 12px !important;
    color: #c9d1d9 !important;
    transition: all 0.2s ease !important;
}
.gr-radio label:hover {
    border-color: #ef4444 !important;
    background-color: #1f293d !important;
    color: #ffffff !important;
}

/* Code block styling */
pre, code {
    font-family: 'Fira Code', 'Cascadia Code', 'Consolas', monospace !important;
    line-height: 1.5 !important;
}
.prose pre {
    background-color: #090d16 !important;
    border: 1px solid #232d3f !important;
    border-radius: 10px !important;
    padding: 16px !important;
}
"""

# Initial state load
init_h_choices, init_q_choices, init_store = load_sidebar_records()

# Build Gradio UI
with gr.Blocks(title="Student Study Assistant — Gemini UI") as demo:
    # Invisible App State Stores
    store_state = gr.State(value=init_store)
    session_id_state = gr.State(value=lambda: str(uuid.uuid4())[:8])
    target_delete_key_state = gr.State(value="")
    
    # TOGGLEABLE SIDEBAR (LEFT PANE)
    with gr.Sidebar(open=True, position="left", width=320):
        gr.Markdown("### ✦ Chats & Quizzes")
        with gr.Row():
            new_chat_btn = gr.Button("➕ New", elem_classes=["new-chat-btn"], scale=1)
            delete_trigger_btn = gr.Button("🗑️ Delete", elem_classes=["delete-chat-btn"], scale=1)
            
        refresh_btn = gr.Button("🔄 Sync History from MongoDB", variant="secondary", size="sm")
        
        gr.Markdown("### 📜 Recent Conversations")
        history_radio = gr.Radio(
            choices=init_h_choices,
            value=init_h_choices[0] if init_h_choices and not init_h_choices[0].startswith("(") else None,
            label="Click item to view or select to",
            interactive=True
        )
        
        gr.Markdown("### 🧩 Saved Practice Quizzes")
        quiz_radio = gr.Radio(
            choices=init_q_choices,
            value=None,
            label="Click item to view or select to delete",
            interactive=True
        )

    # MAIN WORKSPACE PANEL (RIGHT PANE)
    with gr.Column():
        # 1. Header Banner
        gr.HTML(
            """
            <div class="gemini-header-banner">
                <h1 class="gemini-title-text">✦ StuChatAI</h1>
                
            </div>
            """
        )
        
        # POPUP CONFIRMATION MODAL CARD (Hidden by default)
        with gr.Column(visible=False, elem_classes=["delete-modal-box"]) as delete_modal_box:
            modal_msg_markdown = gr.Markdown("### ⚠️ Confirm Chat Deletion\nAre you sure you want to delete this chat?")
            with gr.Row():
                confirm_ok_btn = gr.Button("✅ OK, Delete", variant="stop", scale=1)
                cancel_modal_btn = gr.Button("❌ Cancel", variant="secondary", scale=1)

        # 2. TOP: Gemini Questionnaire Input Bar with Embedded Send Button
        with gr.Row(elem_classes=["gemini-input-bar-container"]):
            query_input = gr.Textbox(
                lines=1,
                placeholder="Ask anything... e.g., 'Solve 3x + 5 = 20' or 'Write a Python function for sorting dutch national flag'",
                label="",
                container=False,
                scale=8,
                elem_classes=["gemini-text-input"]
            )
            model_selector = gr.Dropdown(
                choices=["🔵 Flash (Llama 3.3 70B)", "🟣 Pro (Qwen 2.5 Coder)"],
                value="🔵 Flash (Llama 3.3 70B)",
                container=False,
                scale=2,
                elem_classes=["gemini-model-select"]
            )
            submit_btn = gr.Button("↑", elem_classes=["gemini-send-btn"], scale=1)

        # 3. Quick Suggestion Examples Chips
        gr.Examples(
            examples=[
                ["Write a Python function for sort dutch national flag with clean indentation."],
                ["Solve 3x + 5 = 20 step by step and explain the algebraic steps."],
                ["Explain the key principles of photosynthesis in Biology."],
                ["Review this paragraph for clarity: 'Me and him went to the lab for doing chemistry test.'"],
                ["Generate a 3-question multiple-choice quiz on World War II with answers."]
            ],
            inputs=[query_input]
        )

        # 4. MIDDLE: Tutor Response Box
        response_output = gr.Markdown(
            value="<div style='background: #161b22; border: 1px solid #30363d; border-radius: 14px; padding: 24px; color: #8b949e;'>✦ Welcome! Ask any question in the prompt bar above or select a chat from the sidebar...</div>",
            label="Tutor Response"
        )
        
        # 5. BOTTOM: Agent System Breakdown Panel
        breakdown_output = gr.Markdown(
            value="**Status:** Ready\n\nSubmit a prompt to run multi-agent supervisor.",
            label="Agent System Breakdown"
        )

    # Event Handlers
    
    # 1. Ask Query Button Click
    submit_btn.click(
        fn=handle_query,
        inputs=[query_input, session_id_state, store_state],
        outputs=[response_output, session_id_state, breakdown_output, history_radio, quiz_radio, store_state]
    )
    
    # 2. Select Chat Item from Left Sidebar History
    history_radio.change(
        fn=load_selected_chat,
        inputs=[history_radio, store_state],
        outputs=[query_input, session_id_state, response_output, breakdown_output]
    )
    
    # 3. Select Quiz Item from Left Sidebar
    quiz_radio.change(
        fn=load_selected_chat,
        inputs=[quiz_radio, store_state],
        outputs=[query_input, session_id_state, response_output, breakdown_output]
    )
    
    # 4. Trigger Delete Modal Popup
    delete_trigger_btn.click(
        fn=open_delete_modal,
        inputs=[history_radio, quiz_radio, store_state],
        outputs=[delete_modal_box, modal_msg_markdown, target_delete_key_state]
    )
    
    # 5. Confirm OK in Delete Modal Popup
    confirm_ok_btn.click(
        fn=confirm_and_execute_delete,
        inputs=[target_delete_key_state, store_state],
        outputs=[delete_modal_box, response_output, breakdown_output, history_radio, quiz_radio, store_state]
    )
    
    # 6. Cancel in Delete Modal Popup
    cancel_modal_btn.click(
        fn=cancel_delete_modal,
        inputs=[],
        outputs=[delete_modal_box]
    )
    
    # 7. New Chat Button Click
    new_chat_btn.click(
        fn=create_new_chat,
        inputs=[],
        outputs=[query_input, session_id_state, response_output, breakdown_output]
    )
    
    # 8. Refresh Sync Button Click
    refresh_btn.click(
        fn=refresh_sidebar_ui,
        inputs=[],
        outputs=[history_radio, quiz_radio, store_state]
    )

if __name__ == "__main__":
    demo.launch(css=gemini_css, theme=gr.themes.Soft(primary_hue="purple", secondary_hue="blue"), server_name="0.0.0.0", server_port=7860, share=False)
