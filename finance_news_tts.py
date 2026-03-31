"""
Finance News TTS — Daily Podcast Briefing
==========================================
Fetches top finance headlines from RSS feeds, writes a two-host podcast
script, and converts it to a smooth MP3 using Microsoft Edge TTS
(neural voices — 100% free, no API key required).

Dependencies:
    pip install edge-tts feedparser requests pydub

    Also requires ffmpeg on PATH for audio merging:
    - Windows : winget install ffmpeg  (or choco install ffmpeg)
    - macOS   : brew install ffmpeg
    - Linux   : sudo apt install ffmpeg

Usage:
    python finance_news_tts.py
    Saves: finance_news_YYYY-MM-DD.mp3 in the same directory

Voices used:
    HOST_A - en-US-GuyNeural      (male, warm & professional)
    HOST_B - en-US-JennyNeural    (female, clear & engaging)
"""

import asyncio
import os
import re
import datetime
import tempfile

import feedparser
import edge_tts
from pydub import AudioSegment

# CONFIG
MAX_STORIES = 6
OUTPUT_DIR  = "."

VOICE_A = "en-US-GuyNeural"
VOICE_B = "en-US-JennyNeural"

RSS_FEEDS = [
    "https://feeds.reuters.com/reuters/businessNews",
    "https://finance.yahoo.com/news/rssindex",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
]


# 1. RSS FETCH

def clean(text):
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"&[a-z]+;", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"[^\w\s.,!?\-']", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def fetch_headlines():
    entries = []
    for url in RSS_FEEDS:
        try:
            for e in feedparser.parse(url).entries:
                title   = clean(e.get("title", ""))
                summary = clean(e.get("summary", e.get("description", "")))
                if title:
                    entries.append({"title": title, "summary": summary})
        except Exception as exc:
            print(f"[WARN] {url}: {exc}")
    seen, unique = set(), []
    for e in entries:
        key = e["title"][:60].lower()
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return unique[:MAX_STORIES]


# 2. SCRIPT BUILDER

def two_sentence(text):
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    return " ".join(parts[:2]).strip()


def build_podcast_script(headlines):
    today = datetime.date.today().strftime("%A, %B %d, %Y")
    script = []

    script.append((VOICE_A,
        f"Good morning, and welcome to your daily finance briefing for {today}. "
        f"We have {len(headlines)} stories for you today. Let's dive right in."))
    script.append((VOICE_B,
        "Morning! Markets are moving, so let's not waste any time."))

    reactions = [
        "That's a significant development. Worth watching closely.",
        "Interesting. The implications for investors here could be substantial.",
        "Thanks for that. Markets will certainly have an opinion on this one.",
        "Noted. Let's see how that plays out over the coming sessions.",
        "That could shift sentiment in the sector. Good one to keep an eye on.",
        "Absolutely. A story that might have legs throughout the week.",
    ]

    for i, item in enumerate(headlines, start=1):
        summary = two_sentence(item["summary"])
        if summary and len(summary) > 20:
            script.append((VOICE_A, f"Story {i}. {item['title']}. {summary}"))
        else:
            script.append((VOICE_A, f"Story {i}. {item['title']}."))
        script.append((VOICE_B, reactions[(i - 1) % len(reactions)]))

    script.append((VOICE_A,
        "And that wraps up today's finance briefing. "
        "This is not financial advice — always do your own research."))
    script.append((VOICE_B,
        "Have a productive trading day, and we'll be back tomorrow morning. Take care."))

    return script


# 3. EDGE TTS

async def synthesise_line(voice, text, out_path):
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(out_path)


async def synthesise_all(script, tmp_dir):
    tasks, paths = [], []
    for idx, (voice, text) in enumerate(script):
        path = os.path.join(tmp_dir, f"segment_{idx:03d}.mp3")
        paths.append(path)
        tasks.append(synthesise_line(voice, text, path))
    print(f"[INFO] Synthesising {len(tasks)} segments in parallel ...")
    await asyncio.gather(*tasks)
    return paths


# 4. MERGE

def merge_segments(paths, output_path, pause_ms=600):
    silence  = AudioSegment.silent(duration=pause_ms)
    combined = AudioSegment.empty()
    for i, path in enumerate(paths):
        combined += AudioSegment.from_mp3(path)
        if i < len(paths) - 1:
            combined += silence
    combined.export(output_path, format="mp3", bitrate="128k")
    print(f"[OK]   Saved: {output_path}  ({len(combined)/1000:.1f}s)")


# 5. MAIN

def main():
    today_str   = datetime.date.today().isoformat()
    output_file = os.path.join(OUTPUT_DIR, f"finance_news_{today_str}.mp3")

    print("=" * 60)
    print("  Finance News Podcast - Daily Briefing")
    print(f"  Date   : {today_str}")
    print(f"  Voice A: {VOICE_A}  (Host A)")
    print(f"  Voice B: {VOICE_B}  (Host B)")
    print("=" * 60)

    print("\n[1/4] Fetching headlines ...")
    headlines = fetch_headlines()
    if not headlines:
        print("[ERROR] No headlines retrieved.")
        return
    print(f"       {len(headlines)} stories found.")

    print("\n[2/4] Writing podcast script ...")
    script = build_podcast_script(headlines)
    print(f"       {len(script)} lines of dialogue.")
    for voice, line in script[:4]:
        label = "HOST A" if voice == VOICE_A else "HOST B"
        print(f"       [{label}] {line[:80]}...")

    print("\n[3/4] Running Edge TTS (neural voices) ...")
    with tempfile.TemporaryDirectory() as tmp_dir:
        paths = asyncio.run(synthesise_all(script, tmp_dir))
        print("\n[4/4] Merging audio ...")
        merge_segments(paths, output_file)

    print(f"\nPodcast ready: {output_file}")


if __name__ == "__main__":
    main()
