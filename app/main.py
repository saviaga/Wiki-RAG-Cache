from flask import Flask, request, jsonify, render_template, send_from_directory
from pydantic import BaseModel
from typing import List, Optional
from .model import rag_pipeline
from .database import vector_store
from .data_ingestion import wikipedia_ingester
import os
from dotenv import load_dotenv
from pathlib import Path
import time
import traceback

## Author: Claudia Flores-Saviaga
## GitHub: @saviaga

# Set up base directory and load environment variables
BASE_DIR = Path(__file__).parent
load_dotenv(BASE_DIR.parent / ".env")

# Get environment variables for Wikipedia API
WIKIPEDIA_USER_AGENT = os.getenv("WIKIPEDIA_USER_AGENT")
WIKIPEDIA_CLIENT_ID = os.getenv("WIKIPEDIA_CLIENT_ID")
WIKIPEDIA_CLIENT_SECRET = os.getenv("WIKIPEDIA_CLIENT_SECRET")

# Verify required environment variables
if not WIKIPEDIA_USER_AGENT:
    raise ValueError("WIKIPEDIA_USER_AGENT environment variable not set")
if not WIKIPEDIA_CLIENT_ID:
    raise ValueError("WIKIPEDIA_CLIENT_ID environment variable not set")
if not WIKIPEDIA_CLIENT_SECRET:
    raise ValueError("WIKIPEDIA_CLIENT_SECRET environment variable not set")

# Initialize FastAPI app
app = Flask(__name__, static_folder="../static", template_folder="../app/templates")


@app.route("/")
def index():
    return render_template("index.html")

@app.route("/query", methods=["POST"])
def query():
    try:
        data = request.get_json()
        print("Received data:", data)
        query_text = data.get("query", "")
        print("Query text:", query_text)
        k = data.get("k", 4)
        start_time = time.time()
        # Wikipedia search and ingestion
        chunks, metadatas = wikipedia_ingester.search_and_fetch(query_text, max_articles=3)
        if chunks:
            vector_store.add_texts(chunks, metadatas)
        answer = rag_pipeline.get_response(query_text, k=k)
        sources = rag_pipeline.get_sources(query_text, k=k)
        total_time = time.time() - start_time
        response = {
            "answer": answer,
            "sources": sources,
            "processing_time": total_time
        }
        return jsonify(response)
    except Exception as e:
        import traceback
        error_details = {
            "error": str(e),
            "traceback": traceback.format_exc()
        }
        print(error_details)  # Log to terminal
        return jsonify(error_details), 500

@app.route("/ingest", methods=["POST"])
def ingest():
    data = request.get_json()
    search_term = data.get("search_term", "")
    max_articles = data.get("max_articles")
    try:
        chunks, metadatas = wikipedia_ingester.search_and_fetch(search_term, max_articles=max_articles)
        if not chunks:
            return jsonify({"error": "No articles found"}), 404
        vector_store.add_texts(chunks, metadatas)
        return jsonify({"message": f"Successfully ingested {len(chunks)} chunks"})
    except Exception as e:
        error_details = {
            "error": str(e),
            "traceback": traceback.format_exc()
        }
        return jsonify(error_details), 500

@app.route("/clear", methods=["POST"])
def clear():
    try:
        vector_store.clear()
        return jsonify({"message": "Vector store cleared successfully"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/static/<path:filename>')
def serve_static(filename):
    return send_from_directory(app.static_folder, filename)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8006, debug=True) 