import os
import sqlite3
from flask import Flask, request, jsonify, render_template_string, Response
import requests

app = Flask(__name__)

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
APP_URL = os.getenv("APP_URL", "https://your-render-service.onrender.com")
DB_PATH = os.getenv("DB_PATH", "foxfm5s.db")
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else ""


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS tracks (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                artist TEXT NOT NULL DEFAULT 'FoxFM5S',
                duration TEXT NOT NULL DEFAULT '00:00',
                source_type TEXT NOT NULL DEFAULT 'url',
                source_ref TEXT NOT NULL,
                favorite INTEGER NOT NULL DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        count = conn.execute("SELECT COUNT(*) AS c FROM tracks").fetchone()["c"]
        if count == 0:
            seeds = [
                (
                    "seed-1",
                    "នឹកអូនពេលភ្លៀងធ្លាក់ [Live Band Cover]",
                    "Khmer Live",
                    "05:13",
                    "url",
                    "https://example.com/track1.mp3",
                    1,
                ),
                (
                    "seed-2",
                    "Tena - 72 ម៉ោង Feat Narik",
                    "Tena",
                    "04:24",
                    "url",
                    "https://example.com/track2.mp3",
                    1,
                ),
            ]
            conn.executemany(
                """
                INSERT INTO tracks (id, title, artist, duration, source_type, source_ref, favorite)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                seeds,
            )


init_db()

HTML_APP = """
<!doctype html>
<html>
<head>
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <script src="https://telegram.org/js/telegram-web-app.js"></script>
  <style>
    :root { --bg:#162032; --card:#1f2d46; --accent:#4f6ef7; --muted:#9fb0cc; }
    body { margin:0; font-family:system-ui,sans-serif; background:var(--bg); color:#fff; padding-bottom:100px; }
    .topbar { display:flex; align-items:center; justify-content:space-between; padding:12px 14px; background:#121b2b; position:sticky; top:0; z-index:10; }
    .search { margin:10px 14px; }
    .search input { width:100%; box-sizing:border-box; padding:10px 12px; border-radius:10px; border:0; background:#263652; color:#fff; }
    .actions { display:flex; gap:10px; padding:0 14px 12px; }
    .btn { flex:1; padding:10px; border-radius:10px; border:0; font-weight:700; cursor:pointer; }
    .primary { background:var(--accent); color:#fff; }
    .secondary { background:#2b3d5c; color:#dce6f7; }
    .track { display:flex; align-items:center; justify-content:space-between; padding:10px 14px; border-bottom:1px solid rgba(255,255,255,.06); }
    .meta { max-width:78%; cursor:pointer; }
    .title { font-size:14px; font-weight:600; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
    .sub { font-size:12px; color:var(--muted); }
    .heart { background:none; border:0; color:#ff4d6d; font-size:20px; cursor:pointer; }
    .player { position:fixed; left:0; right:0; bottom:0; background:#0f1726; border-top:1px solid #2b3d5c; padding:10px 14px; }
    audio { width:100%; height:36px; margin-top:6px; }
  </style>
</head>
<body>
  <div class="topbar">
    <button class="secondary btn" style="flex:0 0 auto;padding:6px 10px;" id="favBtn" onclick="toggleFavFilter()">Favorites</button>
    <div style="font-weight:700;">FoxFM5S Mini</div>
    <span id="count" class="sub">0 files</span>
  </div>
  <div class="search"><input id="q" placeholder="Search in Playlist Tracks" oninput="render()"></div>
  <div class="actions">
    <button class="btn primary" onclick="playIndex(0)">Play All</button>
    <button class="btn secondary" onclick="shufflePlay()">Shuffle</button>
  </div>
  <div id="list"></div>
  <div class="player">
    <div id="now" class="sub">Select a track to play</div>
    <audio id="audio" controls></audio>
  </div>
  <script>
    const tg = window.Telegram && window.Telegram.WebApp;
    if (tg) tg.expand();

    let tracks = [];
    let onlyFav = false;
    const audio = document.getElementById('audio');

    async function loadTracks() {
      const res = await fetch('/api/tracks');
      tracks = await res.json();
      render();
    }

    function toggleFavFilter() {
      onlyFav = !onlyFav;
      document.getElementById('favBtn').style.outline = onlyFav ? '2px solid #4f6ef7' : 'none';
      render();
    }

    function filtered() {
      const q = document.getElementById('q').value.trim().toLowerCase();
      return tracks.filter(t =>
        (!onlyFav || t.favorite) &&
        (t.title.toLowerCase().includes(q) || t.artist.toLowerCase().includes(q))
      );
    }

    function render() {
      const items = filtered();
      document.getElementById('count').innerText = `${items.length} files`;
      const el = document.getElementById('list');
      el.innerHTML = '';
      items.forEach(t => {
        const row = document.createElement('div');
        row.className = 'track';
        row.innerHTML = `
          <div class="meta" onclick="playTrack('${t.id}')">
            <div class="title">${escapeHtml(t.title)}</div>
            <div class="sub">${escapeHtml(t.duration)} · ${escapeHtml(t.artist)}</div>
          </div>
          <button class="heart" onclick="toggleFav('${t.id}')">${t.favorite ? '♥' : '♡'}</button>
        `;
        el.appendChild(row);
      });
    }

    function playTrack(id) {
      const t = tracks.find(x => x.id === id);
      if (!t) return;
      document.getElementById('now').innerText = `${t.title} — ${t.artist}`;
      audio.src = t.stream_url;
      audio.play().catch(() => {});
    }

    function playIndex(i) {
      const items = filtered();
      if (items[i]) playTrack(items[i].id);
    }

    function shufflePlay() {
      const items = filtered();
      if (!items.length) return;
      playTrack(items[Math.floor(Math.random() * items.length)].id);
    }

    async function toggleFav(id) {
      const t = tracks.find(x => x.id === id);
      if (!t) return;
      const nextFav = !t.favorite;
      t.favorite = nextFav;
      render();
      await fetch(`/api/tracks/${encodeURIComponent(id)}/favorite`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ favorite: nextFav })
      });
    }

    function escapeHtml(s) {
      return String(s).replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
    }

    loadTracks();
  </script>
</body>
</html>
"""


def format_duration(seconds):
    if not seconds:
        return "00:00"
    mins, secs = divmod(int(seconds), 60)
    return f"{mins:02d}:{secs:02d}"


def serialize_track(row):
    source_type = row["source_type"]
    stream_url = row["source_ref"] if source_type == "url" else f"/api/audio/{row['id']}"
    return {
        "id": row["id"],
        "title": row["title"],
