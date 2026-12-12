import os
import requests
from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
MODEL = "openai/gpt-oss-120b"

@app.get("/")
def home():
    return jsonify({
        "project": "TECH AI HUB",
        "status": "online"
    })

@app.get("/health")
def health():
    return jsonify({"healthy": True})

def verify_user():
    token = request.headers.get("Authorization", "")
    if not token.startswith("Bearer "):
        return False

    access_token = token[7:]

    try:
        response = requests.get(
            f"{SUPABASE_URL}/auth/v1/user",
            headers={
                "apikey": SUPABASE_KEY,
                "Authorization": f"Bearer {access_token}"
            },
            timeout=15
        )
        return response.status_code == 200
    except requests.RequestException:
        return False

PROMPTS = {
    "chat": "You are TECH AI HUB, a helpful AI assistant.",
    "code": "You are an expert programming assistant. Explain code clearly.",
    "translate": "You are a translator. Translate the user's text accurately.",
    "explain": "Explain topics in simple language with examples.",
    "website": "You are a website developer. Create clean HTML, CSS and JavaScript."
}

@app.post("/api/<tool>")
def ai_tool(tool):
    if tool not in PROMPTS:
        return jsonify({"error": "Unknown tool"}), 404

    if not SUPABASE_URL or not SUPABASE_KEY:
        return jsonify({"error": "Supabase configuration missing"}), 500

    if not verify_user():
        return jsonify({"error": "Please sign in with Google"}), 401

    if not GROQ_API_KEY:
        return jsonify({"error": "AI provider configuration missing"}), 503

    data = request.get_json(silent=True) or {}
    prompt = str(data.get("prompt", "")).strip()

    if not prompt:
        return jsonify({"error": "Please enter a message"}), 400

    if len(prompt) > 8000:
        return jsonify({"error": "Message is too long"}), 413

    if tool == "image":
        return jsonify({
            "error": "Image generation is not connected yet."
        }), 501

    try:
        response = requests.post(
            GROQ_URL,
            headers={
                "Authorization": f"Bearer {GROQ_API_KEY}",
                "Content-Type": "application/json"
            },
            json={
                "model": MODEL,
                "messages": [
                    {"role": "system", "content": PROMPTS[tool]},
                    {"role": "user", "content": prompt}
                ],
                "temperature": 0.7,
                "max_tokens": 2000
            },
            timeout=60
        )

        if response.status_code != 200:
            return jsonify({
                "error": "AI provider request failed",
                "details": response.text[:500]
            }), response.status_code

        result = response.json()
        answer = result["choices"][0]["message"]["content"]

        return jsonify({"response": answer})

    except requests.RequestException:
        return jsonify({"error": "AI service temporarily unavailable"}), 503
    except (KeyError, IndexError, ValueError):
        return jsonify({"error": "Invalid AI response"}), 502

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))
