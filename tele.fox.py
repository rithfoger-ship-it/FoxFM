import os
import requests
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "YOUR_BOT_TOKEN")
APP_URL = os.getenv("APP_URL", "https://your-app.onrender.com")
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}"

STATIONS = [
    {"id": "fm1", "name": "FoxFM Chill", "genre": "Lo-Fi / Ambient", "url": "https://stream.example.com/chill.mp3"},
    {"id": "fm2", "name": "FoxFM Hits", "genre": "Pop / Dance", "url": "https://stream.example.com/hits.mp3"},
]

HTML_APP = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    body { font-family: sans-serif; background: #0b1320; color: #f8fafc; margin: 0; padding: 16px 16px 96px; }
    .header { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
    .station { background: #162238; border-radius: 12px; padding: 14px; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: center; }
    .btn { background: #0ea5e9; color: #fff; border: 0; border-radius: 8px; padding: 8px 14px; font-weight: 600; cursor: pointer; }
    .player { position: fixed; left: 0; right: 0; bottom: 0; background: #111c30; border-top: 1px solid #243654; padding: 12px 16px; }
    audio { width: 100%; margin-top: 8px; }
  </style>
</head>
<body>
  <div class="header">
    <h2 style="margin:0;">FoxFM Mini App</h2>
  </div>
  <div id="list"></div>

  <div class="player">
    <div id="now">មិនទាន់បានជ្រើសរើសប៉ុស្តិ៍</div>
    <audio id="audio" controls preload="none"></audio>
  </div>

  <script>
    const tg = window.Telegram.WebApp;
    tg.expand();

    const audio = document.getElementById('audio');
    const nowEl = document.getElementById('now');

    async function loadStations() {
      const res = await fetch('/api/stations');
      const stations = await res.json();
      const list = document.getElementById('list');
      list.innerHTML = '';

      stations.forEach(s => {
        const div = document.createElement('div');
        div.className = 'station';
        div.innerHTML = `
          <div>
            <div style="font-weight:700;">${s.name}</div>
            <div style="font-size:12px;color:#94a3b8;">${s.genre}</div>
          </div>
          <button class="btn">Play</button>
        `;
        div.querySelector('button').onclick = () => {
          nowEl.innerText = `កំពុងស្ដាប់: ${s.name}`;
          audio.src = s.url;
          audio.play().catch(() => {});
        };
        list.appendChild(div);
      });
    }

    loadStations();
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return render_template_string(HTML_APP)

@app.get("/api/stations")
def get_stations():
    return jsonify(STATIONS)

@app.post("/webhook")
def webhook():
    update = request.get_json(silent=True) or {}
    msg = update.get("message") or {}
    chat_id = msg.get("chat", {}).get("id")
    text = msg.get("text", "")

    if chat_id and text == "/start":
        keyboard = {
            "keyboard": [[{"text": "Open FoxFM", "web_app": {"url": APP_URL}}]],
            "resize_keyboard": True
        }
        requests.post(f"{TELEGRAM_API}/sendMessage", json={
            "chat_id": chat_id,
            "text": "ចុចប៊ូតុងខាងក្រោមដើម្បីបើក FoxFM Mini App:",
            "reply_markup": keyboard
        }, timeout=10)

    return jsonify({"ok": True})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", 5000)))