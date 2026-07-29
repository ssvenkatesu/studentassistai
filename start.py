import sys
import os
import threading
import time
import uvicorn
import gradio as gr

# Force UTF-8 stdout/stderr for Windows console compatibility
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if hasattr(sys.stderr, "reconfigure"):
    sys.stderr.reconfigure(encoding="utf-8")

from db import init_db
from main import app as fastapi_app
from app import demo as gradio_demo

def run_fastapi():
    """Runs the FastAPI REST API server on port 8000."""
    uvicorn.run(fastapi_app, host="0.0.0.0", port=8000, log_level="warning")

def main():
    print("=" * 70)
    print("STARTING STUDENT STUDY ASSISTANT MULTI-AGENT SYSTEM")
    print("=" * 70)
    
    # 1. Verify MongoDB Connection
    print("\n[1/3] Verifying MongoDB Connection...")
    db, chat_col, quiz_col = init_db()
    if db is not None:
        print("[OK] MongoDB database 'study_assistant_db' verified & collections ready.")
    else:
        print("[WARN] Note: MongoDB is unreachable. Check MONGO_URI in .env or local MongoDB service.")

    # 2. Start FastAPI Server in background thread
    print("\n[2/3] Starting FastAPI REST API server on http://localhost:8000 ...")
    api_thread = threading.Thread(target=run_fastapi, daemon=True)
    api_thread.start()
    time.sleep(1.5)  # Wait briefly for FastAPI to initialize
    print("[OK] FastAPI REST API server is running.")
    print("  -> API Documentation: http://localhost:8000/docs")

    # 3. Launch Gradio UI
    print("\n[3/3] Launching Gradio Web Interface on http://localhost:7860 ...")
    print("  -> Web Interface: http://localhost:7860")
    print("\nPress Ctrl+C in terminal to stop all servers.")
    print("=" * 70 + "\n")
    
    gradio_demo.launch(theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="blue"), server_name="0.0.0.0", server_port=7860, share=False)

if __name__ == "__main__":
    main()
