"""
Spotify Telegram Bot
Requirements: pip install python-telegram-bot spotipy
"""

import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler,
    CallbackQueryHandler, ContextTypes, filters
)
import spotipy
from spotipy.oauth2 import SpotifyOAuth

# ─── Config ───────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN = "YOUR_TELEGRAM_BOT_TOKEN"
SPOTIFY_CLIENT_ID = "YOUR_SPOTIFY_CLIENT_ID"
SPOTIFY_CLIENT_SECRET = "YOUR_SPOTIFY_CLIENT_SECRET"
SPOTIFY_REDIRECT_URI = "http://localhost:8888/callback"

SCOPE = (
    "user-read-playback-state "
    "user-modify-playback-state "
    "user-read-currently-playing "
    "playlist-read-private "
    "playlist-modify-public "
    "playlist-modify-private "
    "user-top-read "
    "user-read-recently-played"
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Spotify Auth ──────────────────────────────────────────────────────────────
def get_spotify():
    return spotipy.Spotify(auth_manager=SpotifyOAuth(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
        redirect_uri=SPOTIFY_REDIRECT_URI,
        scope=SCOPE,
        open_browser=False
    ))

sp = get_spotify()


# ─── Helpers ───────────────────────────────────────────────────────────────────
def ms_to_min(ms: int) -> str:
    total = ms // 1000
    return f"{total // 60}:{total % 60:02d}"

def track_text(track: dict) -> str:
    name = track["name"]
    artists = ", ".join(a["name"] for a in track["artists"])
    album = track["album"]["name"]
    duration = ms_to_min(track["duration_ms"])
    url = track["external_urls"]["spotify"]
    return f"🎵 *{name}*\n👤 {artists}\n💿 {album}\n⏱ {duration}\n🔗 [Spotify]({url})"


# ─── /start ────────────────────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎧 *Spotify Bot*\n\n"
        "دستورات موجود:\n"
        "/now — آهنگ در حال پخش\n"
        "/search `<نام>` — جستجو\n"
        "/play — ادامه پخش\n"
        "/pause — توقف\n"
        "/next — آهنگ بعدی\n"
        "/prev — آهنگ قبلی\n"
        "/playlists — پلی‌لیست‌هام\n"
        "/newplaylist `<نام>` — ساخت پلی‌لیست\n"
        "/stats — آمار موزیکی من\n"
        "/recent — اخیراً گوش دادم"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /now ──────────────────────────────────────────────────────────────────────
async def now_playing(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        current = sp.current_playback()
        if not current or not current.get("item"):
            await update.message.reply_text("❌ چیزی در حال پخش نیست.")
            return

        track = current["item"]
        is_playing = current["is_playing"]
        progress = ms_to_min(current["progress_ms"])
        duration = ms_to_min(track["duration_ms"])
        status = "▶️ در حال پخش" if is_playing else "⏸ متوقف"

        text = (
            f"{status}\n\n"
            f"🎵 *{track['name']}*\n"
            f"👤 {', '.join(a['name'] for a in track['artists'])}\n"
            f"💿 {track['album']['name']}\n"
            f"⏱ {progress} / {duration}\n"
            f"🔗 [باز کردن در Spotify]({track['external_urls']['spotify']})"
        )

        # Album art
        if track["album"]["images"]:
            img_url = track["album"]["images"][0]["url"]
            keyboard = InlineKeyboardMarkup([[
                InlineKeyboardButton("⏸ Pause", callback_data="pause"),
                InlineKeyboardButton("⏭ Next", callback_data="next"),
            ]])
            await update.message.reply_photo(img_url, caption=text,
                                             parse_mode="Markdown",
                                             reply_markup=keyboard)
        else:
            await update.message.reply_text(text, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /search ───────────────────────────────────────────────────────────────────
async def search(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = " ".join(ctx.args)
    if not query:
        await update.message.reply_text("✏️ مثال: /search Metallica Nothing Else Matters")
        return
    try:
        results = sp.search(q=query, limit=5, type="track")
        tracks = results["tracks"]["items"]
        if not tracks:
            await update.message.reply_text("❌ نتیجه‌ای یافت نشد.")
            return

        text = "🔍 *نتایج جستجو:*\n\n"
        buttons = []
        for i, t in enumerate(tracks, 1):
            artists = ", ".join(a["name"] for a in t["artists"])
            text += f"{i}. *{t['name']}* — {artists}\n"
            buttons.append([InlineKeyboardButton(
                f"▶️ {i}. {t['name'][:30]}",
                callback_data=f"play_uri:{t['uri']}"
            )])

        await update.message.reply_text(text, parse_mode="Markdown",
                                        reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── Playback controls ─────────────────────────────────────────────────────────
async def play(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        sp.start_playback()
        await update.message.reply_text("▶️ پخش شروع شد.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")

async def pause(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        sp.pause_playback()
        await update.message.reply_text("⏸ پخش متوقف شد.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")

async def next_track(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        sp.next_track()
        await update.message.reply_text("⏭ آهنگ بعدی.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")

async def prev_track(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        sp.previous_track()
        await update.message.reply_text("⏮ آهنگ قبلی.")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /playlists ────────────────────────────────────────────────────────────────
async def playlists(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        result = sp.current_user_playlists(limit=10)
        items = result["items"]
        if not items:
            await update.message.reply_text("❌ پلی‌لیستی پیدا نشد.")
            return

        text = "📋 *پلی‌لیست‌های من:*\n\n"
        buttons = []
        for p in items:
            text += f"• *{p['name']}* ({p['tracks']['total']} آهنگ)\n"
            buttons.append([InlineKeyboardButton(
                f"▶️ {p['name'][:35]}",
                callback_data=f"play_uri:{p['uri']}"
            )])

        await update.message.reply_text(text, parse_mode="Markdown",
                                        reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /newplaylist ──────────────────────────────────────────────────────────────
async def new_playlist(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    name = " ".join(ctx.args)
    if not name:
        await update.message.reply_text("✏️ مثال: /newplaylist نام پلی‌لیست")
        return
    try:
        user_id = sp.current_user()["id"]
        pl = sp.user_playlist_create(user_id, name, public=False)
        url = pl["external_urls"]["spotify"]
        await update.message.reply_text(
            f"✅ پلی‌لیست *{name}* ساخته شد!\n🔗 [باز کردن]({url})",
            parse_mode="Markdown"
        )
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /stats ────────────────────────────────────────────────────────────────────
async def stats(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        top_tracks = sp.current_user_top_tracks(limit=5, time_range="short_term")
        top_artists = sp.current_user_top_artists(limit=5, time_range="short_term")

        text = "📊 *آمار ۴ هفته اخیر:*\n\n"
        text += "🎵 *آهنگ‌های برتر:*\n"
        for i, t in enumerate(top_tracks["items"], 1):
            artists = ", ".join(a["name"] for a in t["artists"])
            text += f"{i}. {t['name']} — {artists}\n"

        text += "\n🎤 *آرتیست‌های برتر:*\n"
        for i, a in enumerate(top_artists["items"], 1):
            genres = ", ".join(a["genres"][:2]) if a["genres"] else "—"
            text += f"{i}. {a['name']} ({genres})\n"

        await update.message.reply_text(text, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /recent ───────────────────────────────────────────────────────────────────
async def recent(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    try:
        result = sp.current_user_recently_played(limit=8)
        items = result["items"]
        text = "🕐 *اخیراً گوش دادم:*\n\n"
        for item in items:
            t = item["track"]
            artists = ", ".join(a["name"] for a in t["artists"])
            text += f"• *{t['name']}* — {artists}\n"
        await update.message.reply_text(text, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── Inline button callbacks ───────────────────────────────────────────────────
async def button_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    try:
        if data == "pause":
            sp.pause_playback()
            await query.edit_message_caption(
                caption=query.message.caption + "\n\n⏸ متوقف شد.",
                parse_mode="Markdown"
            )
        elif data == "next":
            sp.next_track()
            await query.edit_message_caption(
                caption=query.message.caption + "\n\n⏭ آهنگ بعدی پخش شد.",
                parse_mode="Markdown"
            )
        elif data.startswith("play_uri:"):
            uri = data.split(":", 1)[1]
            if "playlist" in uri:
                sp.start_playback(context_uri=uri)
            else:
                sp.start_playback(uris=[uri])
            await query.edit_message_text("▶️ شروع به پخش شد!", parse_mode="Markdown")
    except Exception as e:
        await query.edit_message_text(f"⚠️ خطا: {e}")


# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("now", now_playing))
    app.add_handler(CommandHandler("search", search))
    app.add_handler(CommandHandler("play", play))
    app.add_handler(CommandHandler("pause", pause))
    app.add_handler(CommandHandler("next", next_track))
    app.add_handler(CommandHandler("prev", prev_track))
    app.add_handler(CommandHandler("playlists", playlists))
    app.add_handler(CommandHandler("newplaylist", new_playlist))
    app.add_handler(CommandHandler("stats", stats))
    app.add_handler(CommandHandler("recent", recent))
    app.add_handler(CallbackQueryHandler(button_callback))

    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
