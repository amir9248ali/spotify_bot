"""
Spotify Telegram Bot (Free API - No Premium needed)
Requirements: pip install python-telegram-bot spotipy
"""

import os
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, CallbackQueryHandler,
    ContextTypes
)
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

# ─── Config ───────────────────────────────────────────────────────────────────
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")
SPOTIFY_CLIENT_ID = os.environ.get("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.environ.get("SPOTIFY_CLIENT_SECRET")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ─── Spotify (no login needed) ────────────────────────────────────────────────
sp = spotipy.Spotify(auth_manager=SpotifyClientCredentials(
    client_id=SPOTIFY_CLIENT_ID,
    client_secret=SPOTIFY_CLIENT_SECRET
))

# ─── Helpers ──────────────────────────────────────────────────────────────────
def ms_to_min(ms):
    total = ms // 1000
    return f"{total // 60}:{total % 60:02d}"


# ─── /start ───────────────────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    text = (
        "🎧 *Spotify Bot*\n\n"
        "دستورات:\n"
        "/track `<نام آهنگ>` — جستجوی آهنگ\n"
        "/artist `<نام آرتیست>` — اطلاعات آرتیست\n"
        "/album `<نام آلبوم>` — جستجوی آلبوم\n"
    )
    await update.message.reply_text(text, parse_mode="Markdown")


# ─── /track ───────────────────────────────────────────────────────────────────
async def search_track(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = " ".join(ctx.args)
    if not query:
        await update.message.reply_text("✏️ مثال: /track Bohemian Rhapsody")
        return
    try:
        results = sp.search(q=query, limit=5, type="track")
        tracks = results["tracks"]["items"]
        if not tracks:
            await update.message.reply_text("❌ آهنگی پیدا نشد.")
            return

        text = "🎵 *نتایج جستجو:*\n\n"
        buttons = []
        for i, t in enumerate(tracks, 1):
            artists = ", ".join(a["name"] for a in t["artists"])
            text += f"{i}. *{t['name']}* — {artists}\n"
            buttons.append([InlineKeyboardButton(
                f"ℹ️ {t['name'][:35]}",
                callback_data=f"track:{t['id']}"
            )])

        await update.message.reply_text(text, parse_mode="Markdown",
                                        reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /artist ──────────────────────────────────────────────────────────────────
async def search_artist(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = " ".join(ctx.args)
    if not query:
        await update.message.reply_text("✏️ مثال: /artist Coldplay")
        return
    try:
        results = sp.search(q=query, limit=1, type="artist")
        artists = results["artists"]["items"]
        if not artists:
            await update.message.reply_text("❌ آرتیستی پیدا نشد.")
            return

        a = artists[0]
        genres = ", ".join(a["genres"][:3]) if a["genres"] else "—"
        followers = f"{a['followers']['total']:,}"
        url = a["external_urls"]["spotify"]

        text = (
            f"🎤 *{a['name']}*\n\n"
            f"🎼 ژانر: {genres}\n"
            f"👥 فالوور: {followers}\n"
            f"⭐ امتیاز: {a['popularity']}/100\n"
            f"🔗 [باز کردن در Spotify]({url})"
        )

        if a["images"]:
            await update.message.reply_photo(a["images"][0]["url"],
                                             caption=text, parse_mode="Markdown")
        else:
            await update.message.reply_text(text, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── /album ───────────────────────────────────────────────────────────────────
async def search_album(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = " ".join(ctx.args)
    if not query:
        await update.message.reply_text("✏️ مثال: /album The Dark Side of the Moon")
        return
    try:
        results = sp.search(q=query, limit=5, type="album")
        albums = results["albums"]["items"]
        if not albums:
            await update.message.reply_text("❌ آلبومی پیدا نشد.")
            return

        text = "💿 *نتایج جستجو:*\n\n"
        buttons = []
        for i, al in enumerate(albums, 1):
            artists = ", ".join(a["name"] for a in al["artists"])
            year = al["release_date"][:4]
            text += f"{i}. *{al['name']}* — {artists} ({year})\n"
            buttons.append([InlineKeyboardButton(
                f"ℹ️ {al['name'][:35]}",
                callback_data=f"album:{al['id']}"
            )])

        await update.message.reply_text(text, parse_mode="Markdown",
                                        reply_markup=InlineKeyboardMarkup(buttons))
    except Exception as e:
        await update.message.reply_text(f"⚠️ خطا: {e}")


# ─── Callbacks ────────────────────────────────────────────────────────────────
async def button_callback(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    data = query.data

    try:
        if data.startswith("track:"):
            t = sp.track(data.split(":")[1])
            artists = ", ".join(a["name"] for a in t["artists"])
            text = (
                f"🎵 *{t['name']}*\n"
                f"👤 {artists}\n"
                f"💿 {t['album']['name']}\n"
                f"📅 {t['album']['release_date'][:4]}\n"
                f"⏱ {ms_to_min(t['duration_ms'])}\n"
                f"⭐ امتیاز: {t['popularity']}/100\n"
                f"🔗 [باز کردن در Spotify]({t['external_urls']['spotify']})"
            )
            if t["album"]["images"]:
                await query.message.reply_photo(t["album"]["images"][0]["url"],
                                                caption=text, parse_mode="Markdown")
            else:
                await query.edit_message_text(text, parse_mode="Markdown")

        elif data.startswith("album:"):
            al = sp.album(data.split(":")[1])
            artists = ", ".join(a["name"] for a in al["artists"])
            tracks = al["tracks"]["items"]
            track_list = "\n".join(
                f"{i}. {t['name']} ({ms_to_min(t['duration_ms'])})"
                for i, t in enumerate(tracks[:10], 1)
            )
            text = (
                f"💿 *{al['name']}*\n"
                f"👤 {artists}\n"
                f"📅 {al['release_date'][:4]}\n"
                f"🎵 {al['total_tracks']} آهنگ\n\n"
                f"{track_list}\n\n"
                f"🔗 [باز کردن در Spotify]({al['external_urls']['spotify']})"
            )
            if al["images"]:
                await query.message.reply_photo(al["images"][0]["url"],
                                                caption=text, parse_mode="Markdown")
            else:
                await query.edit_message_text(text, parse_mode="Markdown")
    except Exception as e:
        await query.message.reply_text(f"⚠️ خطا: {e}")


# ─── Main ─────────────────────────────────────────────────────────────────────
def main():
    app = Application.builder().token(TELEGRAM_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("track", search_track))
    app.add_handler(CommandHandler("artist", search_artist))
    app.add_handler(CommandHandler("album", search_album))
    app.add_handler(CallbackQueryHandler(button_callback))
    print("🤖 Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
