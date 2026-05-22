import requests
import os
from flask import Flask, request, jsonify, Response

app = Flask(__name__)

MAX_CHARACTERS = 300
BASE_URL = "https://ttsmp3.com"
API_ENDPOINT = f"{BASE_URL}/makemp3_ai.php"

GPT_VOICES = [
    "alloy", "ash", "coral", "echo",
    "fable", "onyx", "nova", "sage", "shimmer"
]


def generate_tts(voice: str, text: str, speed: float = 1.0, instruction: str = "") -> bytes:
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    })

    session.get(f"{BASE_URL}/ai")

    response = session.post(API_ENDPOINT, data={
        "msg":         text,
        "instruction": instruction,
        "lang":        voice,
        "speed":       str(speed),
        "source":      "ttsmp3"
    })
    response.raise_for_status()

    result = response.json()

    if result.get("Error") != 0:
        raise Exception(result.get("ErrorText", "Error desconocido de ttsmp3"))

    mp3_url = result.get("URL")
    if not mp3_url:
        raise Exception("ttsmp3 no devolvió URL de audio")

    mp3 = session.get(mp3_url)
    mp3.raise_for_status()
    return mp3.content


@app.route("/gpt-tts", methods=["GET"])
def gpt_tts():
    voice       = request.args.get("voice", "").strip().lower()
    text        = request.args.get("text", "").strip()
    instruction = request.args.get("prompt", "").strip()
    speed       = request.args.get("speed", "1.0").strip()

    if not text:
        return jsonify({"success": False, "error": 'El parámetro "text" es requerido.'}), 400
    if not voice:
        return jsonify({"success": False, "error": 'El parámetro "voice" es requerido.'}), 400
    if len(text) > MAX_CHARACTERS:
        return jsonify({"success": False, "error": f"El texto excede {MAX_CHARACTERS} caracteres.", "detail": f"Recibidos: {len(text)}"}), 400
    if voice not in GPT_VOICES:
        return jsonify({"success": False, "error": f'Voz "{voice}" no válida.', "detail": f'Voces disponibles: {", ".join(GPT_VOICES)}'}), 400

    try:
        speed = float(speed)
    except ValueError:
        speed = 1.0

    try:
        audio = generate_tts(voice=voice, text=text, speed=speed, instruction=instruction)
        return Response(audio, mimetype="audio/mpeg", headers={"Content-Disposition": f'inline; filename="{voice}.mp3"'})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 502


@app.route("/voices", methods=["GET"])
def voices():
    return jsonify({"total": len(GPT_VOICES), "voices": GPT_VOICES})


@app.route("/", methods=["GET"])
def index():
    return jsonify({
        "name":        "TTS API",
        "description": "Text-to-speech via ttsmp3.com/ai, returns MP3",
        "endpoints": {
            "GET /gpt-tts": "Generate MP3 (params: voice, text, prompt, speed)",
            "GET /voices":  "List available voices"
        },
        "limits": {"max_characters": MAX_CHARACTERS}
    })


@app.errorhandler(404)
def not_found(e):
    return jsonify({"success": False, "error": "Endpoint no encontrado."}), 404

@app.errorhandler(500)
def internal_error(e):
    return jsonify({"success": False, "error": "Error interno del servidor."}), 500


if __name__ == "__main__":
    app.run(debug=False, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
