"""
Finance News TTS - Daily Audio Briefing
=======================================
Fetches top finance headlines from RSS feeds, builds a spoken script,
and converts it to a natural-sounding .wav file using Coqui TTS.

Dependencies:
    pip install TTS feedparser requests

Usage:
    python finance_news_tts.py
    Saves: finance_news_YYYY-MM-DD.wav in the same directory
"""

import os
import re
import datetime
import textwrap

import feedparser
import requests

# CONFIG
MAX_HEADLINES = 8
OUTPUT_DIR    = "."
TTS_MODEL     = "tts_models/en/ljspeech/tacotron2-DDC"

RSS_FEEDS = [
    "https://feeds.reuters.com/reuters/businessNews",
    "https://finance.yahoo.com/news/rssindex",
    "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    "https://feeds.content.dowjones.io/public/rss/mw_topstories",
]


def clean_text(text):
    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"&[a-z]+;", " ", text, flags=re.IGNORECASE)
    text = re.sub(r"[^\w\s.,!?\-']", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def fetch_headlines(max_items=MAX_HEADLINES):
    entries = []
    for url in RSS_FEEDS:
        try:
            feed = feedparser.parse(url)
            for entry in feed.entries:
                title   = clean_text(entry.get("title", ""))
                summary = clean_text(entry.get("summary", entry.get("description", "")))
                if title:
                    entries.append({"title": title, "summary": summary})
        except Exception as exc:
            print(f"[WARN] Could not fetch {url}: {exc}")
    seen, unique = set(), []
    for e in entries:
        key = e["title"][:60].lower()
        if key not in seen:
            seen.add(key)
            unique.append(e)
    return unique[:max_items]


def build_script(headlines):
    today = datetime.date.today().strftime("%A, %B %d, %Y")
    intro = (
        f"Good morning. Here is your finance news briefing for {today}. "
        "Let's get straight to the top stories."
    )
    stories = []
    for i, item in enumerate(headlines, start=1):
        sentences = re.split(r"(?<=[.!?])\s+", item["summary"])
        short_summary = " ".join(sentences[:2]).strip()
        if short_summary and len(short_summary) > 20:
            stories.append(f"Story {i}. {item['title']}. {short_summary}")
        else:
            stories.append(f"Story {i}. {item['title']}.")
    outro = "That's all for today's finance briefing. Have a productive trading day."
    return intro + "\n\n" + "\n\n".join(stories) + "\n\n" + outro


def text_to_speech(script, output_path):
    try:
        from TTS.api import TTS
    except ImportError:
        raise ImportError("Coqui TTS not installed. Run: pip install TTS")
    print(f"[INFO] Loading TTS model: {TTS_MODEL}")
    tts = TTS(model_name=TTS_MODEL, progress_bar=True, gpu=False)
    tts.tts_to_file(text=script, file_path=output_path)
    print(f"[OK]   Saved: {output_path}")


def main():
    today_str   = datetime.date.today().isoformat()
    output_file = os.path.join(OUTPUT_DIR, f"finance_news_{today_str}.wav")
    print("=" * 60)
    print("  Finance News TTS - Daily Briefing")
    print(f"  Date : {today_str}")
    print("=" * 60)
    print("\n[1/3] Fetching headlines ...")
    headlines = fetch_headlines()
    if not headlines:
        print("[ERROR] No headlines retrieved.")
        return
    print(f"      Got {len(headlines)} stories.")
    print("\n[2/3] Building script ...")
    script = build_script(headlines)
    print(textwrap.fill(script[:400], width=72))
    print("\n[3/3] Running text-to-speech ...")
    text_to_speech(script, output_file)
    print(f"\nDone! Audio saved to: {output_file}")


if __name__ == "__main__":
    main()
