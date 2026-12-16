# ─────────────────────────────────────────────
# Powered by Roaroic | Developer Channel: @roaroic0
# https://t.me/roaroic0
# ─────────────────────────────────────────────
import re
import logging
import asyncio
import aiohttp
from datetime import datetime
from collections import defaultdict
from io import BytesIO
from PIL import Image, ImageDraw, ImageFont, ImageOps
from plugins.Roaroicfutures.Imdbposter import get_movie_detailsx, fetch_image, get_movie_details, _get_imdb_online_metadata
from database.users_chats_db import db
from pyrogram import Client, filters, enums
from info import CHANNELS, MOVIE_UPDATE_CHANNEL, LINK_PREVIEW, ABOVE_PREVIEW, BAD_WORDS, LANDSCAPE_POSTER, TMDB_POSTER, ADMINS, BOT_TOKEN
from Script import script
from database.ia_filterdb import save_file, Media, Media2, MULTIPLE_DB
from pyrogram.types import InlineKeyboardMarkup, InlineKeyboardButton, InputMediaPhoto
from utils import temp
from pymongo.errors import PyMongoError, DuplicateKeyError
from pyrogram.errors import MessageIdInvalid, MessageNotModified, FloodWait
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# Precomputed sets for faster lookups
IGNORE_WORDS = {
    "rarbg", "dub", "sub", "sample", "mkv", "aac", "combined",
    "action", "adventure", "animation", "biography", "comedy", "crime", 
    "documentary", "drama", "family", "fantasy", "film-noir", "history", 
    "horror", "music", "musical", "mystery", "romance", "sci-fi", "sport", 
    "thriller", "war", "western", "hdcam", "hdtc", "camrip", "ts", "tc", 
    "telesync", "dvdscr", "dvdrip", "predvd", "webrip", "web-dl", "tvrip", 
    "hdtv", "hdt", "org", "web dl", "webdl", "bluray", "brrip", "bdrip", "360p", "480p", 
    "720p", "1080p", "2160p", "4k", "1440p", "540p", "240p", "140p", "hevc", 
    "hdrip", "hin", "hindi", "tam", "tamil", "kan", "kannada", "tel", "telugu", 
    "mal", "malayalam", "eng", "english", "pun", "punjabi", "ben", "bengali", 
    "mar", "marathi", "guj", "gujarati", "urd", "urdu", "kor", "korean", "jpn", 
    "japanese", "nf", "netflix", "sonyliv", "sony", "sliv", "amzn", "prime", 
    "primevideo", "hotstar", "zee5", "jio", "jhs", "aha", "hbo", "paramount", 
    "apple", "hoichoi", "sunnxt", "viki"
}|BAD_WORDS

# Genre words can also be legitimate parts of movie titles (e.g. "War",
# "Family", "Action"). Do not delete them while deriving a title from a filename.
IGNORE_WORDS -= {
    "action", "adventure", "animation", "biography", "comedy", "crime",
    "documentary", "drama", "family", "fantasy", "film-noir", "history",
    "horror", "music", "musical", "mystery", "romance", "sci-fi", "sport",
    "thriller", "war", "western"
}

# Constants
CAPTION_LANGUAGES = {
    "hin": "Hindi", "hindi": "Hindi",
    "tam": "Tamil", "tamil": "Tamil",
    "kan": "Kannada", "kannada": "Kannada",
    "tel": "Telugu", "telugu": "Telugu",
    "mal": "Malayalam", "malayalam": "Malayalam",
    "eng": "English", "english": "English",
    "pun": "Punjabi", "punjabi": "Punjabi",
    "ben": "Bengali", "bengali": "Bengali",
    "mar": "Marathi", "marathi": "Marathi",
    "guj": "Gujarati", "gujarati": "Gujarati",
    "urd": "Urdu", "urdu": "Urdu",
    "kor": "Korean", "korean": "Korean",
    "jpn": "Japanese", "japanese": "Japanese",
}

OTT_PLATFORMS = {
    "nf": "Netflix", "netflix": "Netflix",
    "sonyliv": "SonyLiv", "sony": "SonyLiv", "sliv": "SonyLiv",
    "amzn": "Amazon Prime Video", "prime": "Amazon Prime Video", "primevideo": "Amazon Prime Video",
    "hotstar": "Disney+ Hotstar", "zee5": "Zee5",
    "jio": "JioHotstar", "jhs": "JioHotstar",
    "aha": "Aha", "hbo": "HBO Max", "paramount": "Paramount+",
    "apple": "Apple TV+", "hoichoi": "Hoichoi", "sunnxt": "Sun NXT", "viki": "Viki"
}

STANDARD_GENRES = {
    'Action', 'Adventure', 'Animation', 'Biography', 'Comedy', 'Crime', 'Documentary',
    'Drama', 'Family', 'Fantasy', 'Film-Noir', 'History', 'Horror', 'Music',
    'Musical', 'Mystery', 'Romance', 'Sci-Fi', 'Sport', 'Thriller', 'War', 'Western'
}

GENRE_LOOKUP = {genre.casefold(): genre for genre in STANDARD_GENRES}
GENRE_LOOKUP.update({
    "science fiction": "Sci-Fi",
    "film noir": "Film-Noir",
})


def normalize_genres(value):
    """Normalize IMDb/TMDB genre names and keep at most three standard genres."""
    if isinstance(value, str):
        values = [part.strip() for part in value.split(",")]
    elif isinstance(value, (list, tuple, set)):
        values = [str(part).strip() for part in value]
    else:
        values = []

    normalized = []
    for genre in values:
        label = GENRE_LOOKUP.get(genre.casefold())
        if label and label not in normalized:
            normalized.append(label)
        if len(normalized) == 3:
            break
    return ", ".join(normalized) if normalized else "N/A"

# Precompiled regex patterns
CLEAN_PATTERN = re.compile(r'@[^ \n\r\t\.,:;!?()\[\]{}<>\\/"\'=_%]+|\bwww\.[^\s\]\)]+|\([\@^]+\)|\[[\@^]+\]')
NORMALIZE_PATTERN = re.compile(r"[._]+|[()\[\]{}:;'–!,.?_]")
QUALITY_PATTERN = re.compile(
    r"(?<![A-Za-z0-9])(?:2160P|1080P|720P|540P|480P|WEB[- ]?DL|WEBDL|HDTC|HDT|HEVC|ORG|HDRIP|V2)(?![A-Za-z0-9])",
    re.IGNORECASE
)
YEAR_PATTERN = re.compile(r"(?<![A-Za-z0-9])(?:19|20)\d{2}(?![A-Za-z0-9])")
RANGE_REGEX = re.compile(r'\bS(\d{1,2})[^\w\n\r]*E(?:p(?:isode)?)?0*(\d{1,3})\s*(?:to|[-–])\s*(?:S\d{1,2}[^\w\n\r]*)?E(?:p(?:isode)?)?0*(\d{1,3})', re.IGNORECASE)
SINGLE_REGEX = re.compile(r'\bS(\d{1,2})[^\w\n\r]*E(?:p(?:isode)?)?0*(\d{1,3})', re.IGNORECASE)
NAMED_REGEX = re.compile(r'\bSeason\s*0*(\d{1,2})[\s\-,:]*Ep(?:isode)?\s*0*(\d{1,3})', re.IGNORECASE)
X_EPISODE_REGEX = re.compile(r'\b(\d{1,2})\s*[xX]\s*(\d{1,3})\b')
EP_ONLY_RANGE = re.compile(r'\b(?:EP|Episode)\s*0*(\d{1,3})\s*[-–]\s*0*(\d{1,3})\b', re.IGNORECASE)
EP_ONLY_SINGLE = re.compile(r'\b(?:EP|Episode)\s*0*(\d{1,3})\b', re.IGNORECASE)
EP_SUFFIX_RANGE = re.compile(r'\b0*(\d{1,3})\s*[-–]\s*0*(\d{1,3})\s*(?:EP|Episode)\b', re.IGNORECASE)


MEDIA_FILTER = filters.document | filters.video | filters.audio
locks = defaultdict(asyncio.Lock)
pending_updates = {}


def clean_mentions_links(text: str) -> str:
    return CLEAN_PATTERN.sub("", text or "").strip()

def normalize(s: str) -> str:
    s = NORMALIZE_PATTERN.sub(" ", s)
    return re.sub(r"\s+", " ", s).strip()

def remove_ignored_words(text: str) -> str:
    IGNORE_WORDS_LOWER = {w.lower() for w in IGNORE_WORDS}
    return " ".join(word for word in text.split() if word.lower() not in IGNORE_WORDS_LOWER)

def format_quality_label(value: str) -> str:
    value = re.sub(r"\s+", "", str(value).strip()).upper()
    labels = {
        "WEBDL": "WEB-DL", "WEB-DL": "WEB-DL",
        "HDTC": "HDTC", "HDT": "HDT", "HEVC": "HEVC", "ORG": "ORG", "HDRIP": "HDRip", "V2": "V2",
    }
    return labels.get(value, value.lower())


def get_qualities(*texts: str) -> str:
    """Return approved resolution, source and encoding labels in a stable order."""
    found = set()
    for text in texts:
        for quality in QUALITY_PATTERN.findall(str(text or "")):
            label = format_quality_label(quality)
            if label:
                found.add(label)

    order = ("2160p", "1080p", "720p", "540p", "480p", "WEB-DL", "HDTC", "HDT", "HEVC", "ORG", "HDRip", "V2")
    result = [label for label in order if label in found]
    return ", ".join(result) if result else "N/A"

def format_uploaded_duration(seconds):
    """Format the duration reported by Telegram for the actual uploaded media."""
    try:
        total_minutes = int(seconds) // 60
    except (TypeError, ValueError):
        return None
    if total_minutes <= 0:
        return None
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h {minutes}m" if hours and minutes else (f"{hours}h" if hours else f"{minutes}m")


def format_runtime(value):
    """Normalize IMDb/TMDB runtime values, including ISO-8601 and TV episode runtimes."""
    if value in (None, "", "N/A"):
        return None
    if isinstance(value, (list, tuple, set)):
        for item in value:
            formatted = format_runtime(item)
            if formatted:
                return formatted
        return None
    if isinstance(value, (int, float)):
        total_minutes = int(value)
    else:
        raw = str(value).strip()
        if not raw or raw.upper() == "N/A":
            return None

        # ISO-8601 duration, e.g. PT1H53M.
        iso = re.fullmatch(r"(?i)PT(?:(\d+)H)?(?:(\d+)M)?", raw)
        if iso:
            total_minutes = int(iso.group(1) or 0) * 60 + int(iso.group(2) or 0)
        else:
            # Human-readable duration, e.g. "1 hour 53 minutes" or "1h 53m".
            hours_match = re.search(r"(?i)(\d+)\s*(?:h|hours?)\b", raw)
            minutes_match = re.search(r"(?i)(\d+)\s*(?:m|min|mins|minutes?)\b", raw)
            if hours_match or minutes_match:
                total_minutes = int(hours_match.group(1) if hours_match else 0) * 60
                total_minutes += int(minutes_match.group(1) if minutes_match else 0)
            else:
                # IMDb can return multiple runtimes like "113, 110"; use first.
                match = re.search(r"\b(\d{1,3})\b", raw)
                if not match:
                    return None
                total_minutes = int(match.group(1))

    if total_minutes <= 0:
        return None
    hours, minutes = divmod(total_minutes, 60)
    return f"{hours}h {minutes}m" if hours and minutes else (f"{hours}h" if hours else f"{minutes}m")

def extract_ott_platform(text: str) -> str:
    """Use the same OTT filename/caption tags as MovieLover6081."""
    source = str(text or "").lower()
    platforms = {platform for token, platform in OTT_PLATFORMS.items()
                 if re.search(rf"(?<![a-z0-9]){re.escape(token)}(?![a-z0-9])", source)}
    return " | ".join(sorted(platforms)) if platforms else "N/A"


def extract_languages(filename: str, caption: str = "") -> str:
    source = f"{filename or ''} {caption or ''}".lower()
    found = {
        CAPTION_LANGUAGES[key]
        for key in CAPTION_LANGUAGES
        if re.search(rf"(?<![a-z]){re.escape(key)}(?![a-z])", source)
    }
    return ", ".join(sorted(found)) if found else "N/A"

def extract_season_episode(filename: str) -> Tuple[Optional[int], Optional[str]]:
    """Detect common season/episode formats in filenames and captions."""
    source = str(filename or "")
    if m := RANGE_REGEX.search(source):
        return int(m.group(1)), f"{int(m.group(2))}-{int(m.group(3))}"
    for pattern in (SINGLE_REGEX, NAMED_REGEX, X_EPISODE_REGEX):
        if m := pattern.search(source):
            return int(m.group(1)), str(int(m.group(2)))
    if m := EP_ONLY_RANGE.search(source):
        return 1, f"{int(m.group(1))}-{int(m.group(2))}"
    if m := EP_SUFFIX_RANGE.search(source):
        return 1, f"{int(m.group(1))}-{int(m.group(2))}"
    if m := EP_ONLY_SINGLE.search(source):
        return 1, str(int(m.group(1)))
    return None, None

async def scan_database_files_for_title(base_name):
    """Collect every matching movie/episode file already indexed in Telegram DB."""
    tokens = [re.escape(token) for token in base_name.split() if token]
    if not tokens:
        return []

    # Flexible separators allow dots/spaces/hyphens in the indexed filename.
    pattern = re.compile(r".*".join(tokens), re.IGNORECASE)
    query = {"file_name": pattern}
    sources = [Media]
    if MULTIPLE_DB:
        sources.append(Media2)

    matches = []
    for source in sources:
        try:
            cursor = source.find(query)
            records = await cursor.to_list(length=5000)
            for record in records:
                filename = str(getattr(record, "file_name", "") or "")
                if not filename:
                    continue
                caption = str(getattr(record, "caption", "") or "")
                info = extract_media_info(filename, caption)
                if info["base_name"].casefold() != base_name.casefold():
                    continue
                matches.append({
                    "filename": filename,
                    "caption": caption,
                    "processed": info["processed"],
                    "quality": info["quality"],
                    "language": info["language"],
                    "ott_platform": extract_ott_platform(filename, caption),
                    "timestamp": datetime.now(),
                    "tag": info["tag"],
                    "season": info["season"],
                    "episode": info["episode"],
                    "duration_seconds": int(getattr(record, "duration", 0) or 0) or None,
                    "file_size": int(getattr(record, "file_size", 0) or 0)
                })
        except Exception:
            logger.exception("Telegram DB scan failed for '%s'", base_name)

    # Keep the first occurrence of each filename; same file can exist in both DBs.
    unique = {}
    for item in matches:
        unique.setdefault(item["filename"].casefold(), item)
    return list(unique.values())


def schedule_update(bot, base_name, delay=5):
    if handle := pending_updates.get(base_name):
        if not handle.cancelled():
            handle.cancel()
    
    loop = asyncio.get_event_loop()
    pending_updates[base_name] = loop.call_later(
        delay,
        lambda: asyncio.create_task(update_movie_message(bot, base_name))
    )

def extract_media_info(filename: str, caption: str):
    # Preserve the uploader's original title casing (e.g. KGF, RRR, iPhone).
    # Regex-based metadata detection below is case-insensitive, so title-casing
    # the entire filename is unnecessary and damages proper names/acronyms.
    filename = normalize(clean_mentions_links(filename))
    caption_clean = clean_mentions_links(caption).lower() if caption else ""
    unified = f"{filename.lower()} {caption_clean}".strip()

    season = episode = year = None
    tag = "#MOVIE"
    processed_raw = base_raw = filename
    quality = get_qualities(filename, caption_clean)
    ott_platform = extract_ott_platform(f"{filename} {caption or ''}")
    language = extract_languages(filename, caption_clean)

    # Detect episode markers in the filename first. Searching caption + filename
    # together can return a caption match whose index does not exist in filename,
    # causing each episode batch to get a different/incorrect base title.
    filename_episode_match = (
        RANGE_REGEX.search(filename)
        or SINGLE_REGEX.search(filename)
        or NAMED_REGEX.search(filename)
        or X_EPISODE_REGEX.search(filename)
        or EP_ONLY_RANGE.search(filename)
        or EP_SUFFIX_RANGE.search(filename)
        or EP_ONLY_SINGLE.search(filename)
    )
    season, episode = extract_season_episode(filename)
    if season is None:
        season, episode = extract_season_episode(caption_clean)

    if season is not None:
        tag = "#SERIES"
        if filename_episode_match:
            start_idx = filename_episode_match.start()
            end_idx = filename_episode_match.end()
            processed_raw = filename[:end_idx]
            base_raw = filename[:start_idx]
            # Keep the year in the common series title, if it follows the episode marker.
            if year_match := YEAR_PATTERN.search(filename[end_idx:]):
                y = year_match.group(0)
                yi = filename.lower().find(y.lower(), end_idx)
                if yi != -1:
                    processed_raw = filename[:yi + 4]
                    base_raw += f" {y}"
        else:
            # Episode information came from the caption; retain the cleaned filename
            # as the shared series key rather than slicing it with a caption index.
            base_raw = filename
    else:
        if year_match := YEAR_PATTERN.search(unified):
            year = year_match.group(0)
            year_idx = filename.lower().find(year.lower())
            if year_idx != -1:
                processed_raw = filename[:year_idx + 4]
                base_raw = processed_raw
            else:
                # Year may be present only in the caption. Still strip technical
                # filename suffixes so the movie title is detected from its name.
                if qual_match := QUALITY_PATTERN.search(filename):
                    processed_raw = filename[:qual_match.start()]
                    base_raw = processed_raw
        else:
            if qual_match := QUALITY_PATTERN.search(filename):
                processed_raw = filename[:qual_match.start()]
                base_raw = processed_raw

    base_name = normalize(remove_ignored_words(normalize(base_raw)))
    if year and year not in base_name:
        base_name += f" {year}"

    if base_name.endswith(")"):
        base_name = re.sub(r"\s+\(\d{4}\)$", "", base_name)
        if year:
            base_name += f" ({year})"

    return {
        "processed": normalize(processed_raw),
        "base_name": base_name,
        "tag": tag,
        "season": season,
        "episode": episode,
        "year": year,
        "quality": quality,
        "ott_platform": ott_platform,
        "language": language
    }

@Client.on_message(filters.chat(CHANNELS) & MEDIA_FILTER)
async def media_handler(bot, message):
    media = next(
        (getattr(message, ft) for ft in ("document", "video", "audio")
         if getattr(message, ft, None)),
        None
    )
    if not media:
        return

    media.file_type = next(ft for ft in ("document", "video", "audio") if getattr(message, ft, None))
    media.caption = message.caption or ""
    # Telegram supplies the actual duration (seconds) for uploaded video/audio media.
    media.duration = getattr(media, "duration", None)
    success, info = await save_file(media)
    # A duplicate DB record can still be missing from the public movie post.
    # Continue for duplicate result code 0 so the announcement gets reconciled.
    if not success and info != 0:
        return

    try:
        if await db.movie_update_status(bot.me.id):
            await process_and_send_update(
                bot, media.file_name, media.caption,
                media.duration, getattr(media, "file_size", 0) or 0
            )
    except Exception:
        logger.exception("Error processing media")

async def process_and_send_update(bot, filename, caption, duration_seconds=None, file_size=0):
    try:
        media_info = extract_media_info(filename, caption)
        base_name = media_info["base_name"]
        processed = media_info["processed"]

        # Serialize uploads by title without the release year so differently
        # classified batches cannot race and create parallel announcement docs.
        lock_title = re.sub(r"\s*[\(\[]?(?:19|20)\d{2}[\)\]]?\s*$", "", base_name).strip().casefold()
        lock = locks[lock_title or base_name.casefold()]
        async with lock:
            await _process_with_lock(
                bot, filename, caption, media_info, base_name, processed,
                duration_seconds, file_size
            )
    except PyMongoError as e:
        logger.error("Database error: %s", e)
    except Exception as e:
        logger.exception("Processing failed: %s", e)

error_tmdb = False

async def _process_with_lock(bot, filename, caption, media_info, base_name, processed, duration_seconds=None, file_size=0):
    if not hasattr(db, 'movie_updates'):
        db.movie_updates = db.db.movie_updates

    # Different uploads can be classified inconsistently as #MOVIE and #SERIES
    # even when they have the same actual title. Reuse one announcement record
    # by matching the metadata title, preferring the existing SERIES post.
    title_identity = re.sub(r"\s*[\(\[]?(?:19|20)\d{2}[\)\]]?\s*$", "", str(base_name or "")).strip()
    title_pattern = re.compile(
        r"^\s*" + re.escape(title_identity) +
        r"(?:\s*[\(\[]?(?:19|20)\d{2}[\)\]]?)?\s*$",
        re.IGNORECASE
    ) if title_identity else None
    title_records_matched = False
    if title_pattern:
        try:
            title_matches = await db.movie_updates.find(
                {"title": title_pattern}
            ).to_list(length=50)
            if title_matches:
                title_records_matched = True
                # Prefer the series record so episode data and its existing post
                # remain the canonical announcement when a title was split.
                canonical = next(
                    (doc for doc in title_matches if doc.get("tag") == "#SERIES"),
                    next((doc for doc in title_matches if doc.get("message_id")), title_matches[0])
                )
                base_name = canonical["_id"]
                media_info["tag"] = (
                    "#SERIES" if any(doc.get("tag") == "#SERIES" for doc in title_matches)
                    or media_info.get("tag") == "#SERIES" else "#MOVIE"
                )
                merged_files = []
                seen_filenames = set()
                for doc in title_matches:
                    for item in doc.get("files", []):
                        key = str(item.get("filename") or "").casefold()
                        if key and key not in seen_filenames:
                            seen_filenames.add(key)
                            merged_files.append(item)
                # Include the just-uploaded file before the regular duplicate check.
                current_key = str(filename or "").casefold()
                if current_key and current_key not in seen_filenames:
                    merged_files.append({
                        "filename": filename,
                        "caption": caption or "",
                        "processed": processed,
                        "quality": media_info["quality"],
                        "language": media_info["language"],
                        "ott_platform": media_info.get("ott_platform") or extract_ott_platform(filename, caption),
                        "timestamp": datetime.now(),
                        "tag": media_info["tag"],
                        "season": media_info["season"],
                        "episode": media_info["episode"],
                        "duration_seconds": int(duration_seconds) if duration_seconds else None,
                        "file_size": int(file_size or 0)
                    })
                    seen_filenames.add(current_key)

                duplicate_ids = [
                    doc.get("message_id") for doc in title_matches
                    if doc["_id"] != base_name and doc.get("message_id")
                ]
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$set": {"files": merged_files, "tag": media_info["tag"]}}
                )
                for duplicate in title_matches:
                    if duplicate["_id"] == base_name:
                        continue
                    if duplicate.get("message_id"):
                        try:
                            await bot.delete_messages(MOVIE_UPDATE_CHANNEL, duplicate["message_id"])
                        except Exception:
                            logger.warning(
                                "Could not remove duplicate announcement %s for %s",
                                duplicate.get("message_id"), title_identity, exc_info=True
                            )
                    await db.movie_updates.delete_one({"_id": duplicate["_id"]})
                if duplicate_ids:
                    logger.info(
                        "Merged %s duplicate title records into one announcement for '%s'",
                        len(title_matches) - 1, title_identity
                    )
        except Exception:
            logger.exception("Could not consolidate same-title announcement records for '%s'", title_identity)

    movie_doc = await db.movie_updates.find_one({"_id": base_name})
    global error_tmdb
    error_tmdb=False
    file_data = {
        "filename": filename,
        "caption": caption or "",
        "processed": processed,
        "quality": media_info["quality"],
        "language": media_info["language"],
        "ott_platform": media_info.get("ott_platform") or extract_ott_platform(filename, caption),
        "timestamp": datetime.now(),
        "tag": media_info["tag"],
        "season": media_info["season"],
        "episode": media_info["episode"],
        "duration_seconds": int(duration_seconds) if duration_seconds else None,
        "file_size": int(file_size or 0)
    }

    if not movie_doc:
        # IMDb is the primary source for title details and artwork.
        imdb_details = await get_movie_details(base_name) or {}
        logger.info(
            "IMDb lookup for '%s': %s",
            base_name,
            "matched " + str(imdb_details.get("imdb_id")) if imdb_details else "no match"
        )
        # Query TMDB as a second source even when IMDb returns partial metadata.
        tmdb_details = await get_movie_detailsx(base_name) or {}
        logger.info(
            "TMDB lookup for '%s': %s",
            base_name,
            "matched " + str(tmdb_details.get("tmdb_id")) if tmdb_details.get("tmdb_id") else tmdb_details.get("error", "no match")
        )

        # IMDb has priority; TMDB fills every field IMDb does not provide.
        details = dict(tmdb_details)
        for key, value in imdb_details.items():
            if value not in (None, "", [], "N/A"):
                details[key] = value

        # Channel announcement must use the full-width TMDB landscape backdrop first.
        # Only fall back to portrait poster/IMDb artwork when TMDB has no backdrop.
        tmdb_backdrop = tmdb_details.get("backdrop_url")
        tmdb_poster = tmdb_details.get("poster_url")
        imdb_poster = imdb_details.get("poster_url")
        poster_url = tmdb_backdrop or tmdb_poster or imdb_poster
        backup_poster_url = next(
            (url for url in (tmdb_poster, imdb_poster) if url and url != poster_url),
            None
        )
        logger.info(
            "Announcement poster source for '%s': %s",
            base_name,
            "TMDB backdrop" if tmdb_backdrop and poster_url == tmdb_backdrop
            else "TMDB poster" if tmdb_poster and poster_url == tmdb_poster
            else "IMDb" if imdb_poster and poster_url == imdb_poster
            else "no provider artwork"
        )

        # Match MovieLover6081: keep standard IMDb-style genre labels only.
        genres = normalize_genres(details.get("genres"))

        movie_doc = {
            "_id": base_name,
            "title": details.get("title") or imdb_details.get("title") or base_name,
            "files": [file_data],
            "poster_url": poster_url,
            "backdrop_url": tmdb_backdrop or None,
            "is_backdrop": bool(tmdb_backdrop),
            "backup_poster_url": backup_poster_url,
            "is_landscape": True,
            "genres": genres,
            # IMDb is the only valid source for the IMDb rating shown in the post.
            "rating": imdb_details.get("rating") or "N/A",
            "runtime": format_uploaded_duration(duration_seconds) or "N/A",
            "imdb_id": imdb_details.get("imdb_id") or "",
            "imdb_url": imdb_details.get("url") or (
                f"https://www.imdb.com/title/{imdb_details.get('imdb_id')}/"
                if imdb_details.get("imdb_id") else ""
            ),
            "year": imdb_details.get("year") or tmdb_details.get("year") or media_info["year"],
            "tag": media_info["tag"],
            "ott_platform": tmdb_details.get("ott_platform") or "N/A",
            "online_languages": (
                details.get("languages")
                if isinstance(details.get("languages"), str)
                else ", ".join(details.get("languages") or [])
            ),
            "message_id": None,
            "is_photo": False
        }
        try:
            await db.movie_updates.insert_one(movie_doc)
            # Wait briefly so a multi-part upload can finish, then scan the full
            # Telegram file database and publish one consolidated announcement.
            schedule_update(bot, base_name, delay=8)
            movie_doc = await db.movie_updates.find_one({"_id": base_name})
        except DuplicateKeyError:
            movie_doc = await db.movie_updates.find_one({"_id": base_name})
            if movie_doc:
                if any(f["filename"] == filename for f in movie_doc["files"]):
                    return
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$push": {"files": file_data}}
                )
                movie_doc["files"].append(file_data)
                await _update_runtime_from_largest_file(movie_doc, base_name)
                schedule_update(bot, base_name)
    else:
        if any(f["filename"] == filename for f in movie_doc["files"]):
            if title_records_matched:
                schedule_update(bot, base_name)
            return
        await db.movie_updates.update_one(
            {"_id": base_name},
            {"$push": {"files": file_data}}
        )
        movie_doc["files"].append(file_data)
        await _update_runtime_from_largest_file(movie_doc, base_name)

        # Repair older movie records that were created without IMDb artwork/details.
        if (
            not movie_doc.get("poster_url")
            or movie_doc.get("genres") in (None, "", "N/A")
            or movie_doc.get("rating") in (None, "", "N/A")
            or movie_doc.get("runtime") in (None, "", "N/A")
            or movie_doc.get("ott_platform") in (None, "", "N/A")
            or movie_doc.get("online_languages") in (None, "", "N/A")
        ):
            imdb_details = await get_movie_details(base_name) or {}
            # Retry both providers for old database records missing poster/details.
            tmdb_details = await get_movie_detailsx(base_name) or {}
            if not isinstance(imdb_details, dict):
                imdb_details = {}
            if not isinstance(tmdb_details, dict) or tmdb_details.get("error"):
                logger.warning(
                    "TMDB metadata unavailable while repairing %s: %s",
                    base_name,
                    tmdb_details.get("error") if isinstance(tmdb_details, dict) else "invalid response"
                )
                tmdb_details = {}

            # Prefer the full-width TMDB landscape backdrop for announcement images.
            # Use portrait TMDB poster and then IMDb only if no backdrop exists.
            tmdb_backdrop = tmdb_details.get("backdrop_url")
            tmdb_poster = tmdb_details.get("poster_url")
            imdb_poster = imdb_details.get("poster_url")
            fresh_poster = tmdb_backdrop or tmdb_poster or imdb_poster
            poster_url = fresh_poster or movie_doc.get("poster_url") or movie_doc.get("backup_poster_url")
            logger.info(
                "Repair poster source for '%s': %s",
                base_name,
                "TMDB backdrop" if tmdb_backdrop and fresh_poster == tmdb_backdrop
                else "TMDB poster" if tmdb_poster and fresh_poster == tmdb_poster
                else "IMDb" if imdb_poster and fresh_poster == imdb_poster
                else "saved artwork/fallback"
            )
            updates = {}
            if poster_url:
                updates["poster_url"] = poster_url
                updates["backup_poster_url"] = next(
                    (url for url in (tmdb_backdrop, imdb_poster, movie_doc.get("backup_poster_url"))
                     if url and url != poster_url),
                    None
                )
            title_candidate = imdb_details.get("title") or tmdb_details.get("title")
            if title_candidate and not movie_doc.get("title"):
                updates["title"] = title_candidate
            for field in ("genres", "rating", "year"):
                current = movie_doc.get(field)
                # Never use TMDB vote_average as an IMDb rating.
                candidate = (
                    imdb_details.get("rating") if field == "rating"
                    else imdb_details.get(field) or tmdb_details.get(field)
                )
                if candidate and current in (None, "", "N/A"):
                    if field == "genres" and not isinstance(candidate, str):
                        candidate = ", ".join(str(item) for item in candidate)
                    updates[field] = candidate

            online_languages = tmdb_details.get("languages") or []
            if online_languages and movie_doc.get("online_languages") in (None, "", "N/A"):
                updates["online_languages"] = ", ".join(str(item) for item in online_languages)
            # Replace any legacy/guessed OTT value with verified India provider data.
            updates["ott_platform"] = tmdb_details.get("ott_platform") or "N/A"

            if imdb_details.get("url"):
                updates["imdb_url"] = imdb_details["url"]

            if updates:
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$set": updates}
                )
                movie_doc.update(updates)

                # Keep the existing channel post; metadata/artwork changes are
                # applied by editing that same post below.
        schedule_update(bot, base_name)

# Telegram limits Bot API edits across a channel. Serialize cosmetic keyboard
# styling so two new announcements cannot trigger overlapping edit requests.
red_button_lock = asyncio.Lock()


async def set_red_get_files_button(message_id, base_name, retries=3):
    """Apply the red GET FILES style without racing concurrent announcements."""
    if not BOT_TOKEN or not message_id:
        logger.warning("Cannot apply red GET FILES button style: BOT_TOKEN/message_id missing.")
        return False

    reply_markup = {
        "inline_keyboard": [[{
            "text": "ɢᴇᴛ ғɪʟᴇs",
            "url": f"https://t.me/{temp.U_NAME}?start=getfile-{base_name.replace(' ', '-')}",
            "style": "danger"
        }]]
    }
    api_url = f"https://api.telegram.org/bot{BOT_TOKEN}/editMessageReplyMarkup"
    timeout = aiohttp.ClientTimeout(total=15)

    async with red_button_lock:
        for attempt in range(1, retries + 1):
            try:
                async with aiohttp.ClientSession(timeout=timeout) as session:
                    async with session.post(
                        api_url,
                        json={
                            "chat_id": MOVIE_UPDATE_CHANNEL,
                            "message_id": message_id,
                            "reply_markup": reply_markup
                        }
                    ) as response:
                        result = await response.json(content_type=None)
                        description = str(result.get("description", "")).lower()

                        if response.status == 200 and result.get("ok"):
                            logger.info("Red GET FILES button confirmed on announcement %s", message_id)
                            return True

                        # Telegram returns this when the exact same keyboard is already set.
                        if "message is not modified" in description:
                            logger.info("Red GET FILES button already active on announcement %s", message_id)
                            return True

                        if response.status == 429:
                            retry_after = int((result.get("parameters") or {}).get("retry_after") or 6)
                            logger.warning(
                                "Telegram rate-limited red button styling for %s; waiting %ss.",
                                message_id, retry_after
                            )
                            if attempt < retries:
                                await asyncio.sleep(max(retry_after, 1) + 1)
                                continue
                            return False

                        # A missing/invalid message ID cannot be fixed by retrying.
                        if "message_id_invalid" in description or "message to edit not found" in description:
                            logger.warning(
                                "Skipping red button styling: announcement %s is no longer editable. "
                                "The original GET FILES URL button remains on the post.",
                                message_id
                            )
                            return False

                        logger.warning(
                            "Red GET FILES attempt %s/%s failed for %s: HTTP %s - %s",
                            attempt, retries, message_id, response.status, result
                        )
            except Exception:
                logger.exception(
                    "Red GET FILES attempt %s/%s raised an error for announcement %s",
                    attempt, retries, message_id
                )

            if attempt < retries:
                await asyncio.sleep(2)

    logger.warning("Red GET FILES styling could not be confirmed for announcement %s.", message_id)
    return False


async def reapply_red_get_files_button_later(message_id, base_name):
    """Second pass catches a later keyboard overwrite from a closely timed edit."""
    await asyncio.sleep(2)
    await set_red_get_files_button(message_id, base_name)

async def _update_runtime_from_largest_file(movie_doc, base_name):
    """Use the runtime belonging to the largest uploaded quality, as in the reference bot."""
    files = movie_doc.get("files") or []
    if not files:
        return
    has_file_sizes = any(int(item.get("file_size") or 0) > 0 for item in files)
    largest_file = max(
        files,
        key=lambda item: (
            int(item.get("file_size") or 0) if has_file_sizes else 0,
            int(item.get("duration_seconds") or 0)
        )
    )
    duration_seconds = int(largest_file.get("duration_seconds") or 0)
    if duration_seconds <= 0:
        return
    runtime = format_uploaded_duration(duration_seconds)
    if not runtime or runtime == "N/A":
        return
    if movie_doc.get("runtime") == runtime:
        return
    movie_doc["runtime"] = runtime
    try:
        await db.movie_updates.update_one(
            {"_id": base_name},
            {"$set": {"runtime": runtime}}
        )
        logger.info(
            "Runtime for %s selected from largest file (%s bytes): %s",
            base_name, largest_file.get("file_size", 0), runtime
        )
    except Exception as runtime_error:
        logger.warning("Could not save largest-file runtime for %s: %s", base_name, runtime_error)


async def _ensure_movie_runtime(movie_doc, base_name):
    """Fill missing runtime from metadata, then prefer the largest uploaded file."""
    runtime = movie_doc.get("runtime")
    if not runtime or str(runtime).strip().upper() in ("N/A", "NONE"):
        try:
            details = await get_movie_detailsx(base_name) or {}
            runtime = details.get("runtime")
            if not runtime:
                imdb_details = await get_movie_details(base_name) or {}
                runtime = imdb_details.get("runtime")
        except Exception as runtime_error:
            logger.warning("Could not fetch runtime for %s: %s", base_name, runtime_error)
        formatted_runtime = format_runtime(runtime)
        if formatted_runtime and formatted_runtime != "N/A":
            movie_doc["runtime"] = formatted_runtime
            try:
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$set": {"runtime": formatted_runtime}}
                )
            except Exception as save_error:
                logger.warning("Could not save runtime for %s: %s", base_name, save_error)
    await _update_runtime_from_largest_file(movie_doc, base_name)
    return movie_doc.get("runtime") or "N/A"


async def _get_movie_artwork(movie_doc, base_name):
    """Prefer the saved TMDB landscape backdrop; look it up before using poster fallbacks."""
    backdrop_url = movie_doc.get("backdrop_url")
    if backdrop_url:
        return backdrop_url
    try:
        details = await get_movie_detailsx(base_name) or {}
        backdrop_url = details.get("backdrop_url")
        if backdrop_url:
            await db.movie_updates.update_one(
                {"_id": base_name},
                {"$set": {"backdrop_url": backdrop_url, "is_backdrop": True}}
            )
            movie_doc["backdrop_url"] = backdrop_url
            movie_doc["is_backdrop"] = True
            return backdrop_url
    except Exception as artwork_error:
        logger.warning("Landscape artwork lookup failed for %s: %s", base_name, artwork_error)
    return movie_doc.get("poster_url") or movie_doc.get("backup_poster_url")


async def _make_channel_thumbnail(image_url, title=None):
    """Prepare a 16:9 thumbnail without cropping, blur, or side-panel effects."""
    if image_url:
        try:
            timeout = aiohttp.ClientTimeout(total=25, connect=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(image_url) as response:
                    response.raise_for_status()
                    raw = await response.read()
            with Image.open(BytesIO(raw)) as original:
                artwork = original.convert("RGB")
                artwork.thumbnail((1280, 720), Image.Resampling.LANCZOS)
                canvas = Image.new("RGB", (1280, 720), (0, 0, 0))
                x = (1280 - artwork.width) // 2
                y = (720 - artwork.height) // 2
                canvas.paste(artwork, (x, y))
                output = BytesIO()
                canvas.save(output, format="JPEG", quality=95, optimize=True)
                output.seek(0)
                output.name = "filmschor_landscape.jpg"
                return output
        except Exception as artwork_error:
            logger.warning("Could not prepare artwork for %s: %s", title, artwork_error)
    return None


async def _refresh_imdb_rating(movie_doc, base_name):
    """Fetch IMDb rating directly using a known title/IMDb ID, then safely fall back."""
    try:
        saved_id = str(movie_doc.get("imdb_id") or "").strip()
        saved_url = str(movie_doc.get("imdb_url") or "").strip()
        match = re.search(r"(tt\d+)", saved_url, re.IGNORECASE)
        imdb_id = saved_id if re.fullmatch(r"tt\d+", saved_id, re.IGNORECASE) else (match.group(1) if match else None)
        title = str(movie_doc.get("title") or base_name or "").strip()
        year = movie_doc.get("year")
        details = {}

        # Query IMDb's live title page first. Supplying the known ID avoids
        # ambiguous title searches and does not depend on IMDbPY returning data.
        try:
            online = await _get_imdb_online_metadata(title, year=year, imdb_id=imdb_id)
            if isinstance(online, dict):
                details.update(online)
        except Exception as error:
            logger.warning("Direct IMDb lookup failed for %s: %s", base_name, error)

        # Fall back to the repository's full IMDb parser when direct metadata
        # is unavailable or does not include a usable score.
        if details.get("rating") in (None, "", "N/A", "n/a", "0", 0, "0.0") or not details.get("imdb_id"):
            try:
                fallback = await get_movie_details(base_name) or {}
                if isinstance(fallback, dict):
                    details.update({
                        key: value for key, value in fallback.items()
                        if value not in (None, "", "N/A", "n/a")
                    })
            except Exception as error:
                logger.warning("IMDb fallback lookup failed for %s: %s", base_name, error)

        rating = details.get("rating")
        resolved_id = str(details.get("imdb_id") or imdb_id or "").strip()
        resolved_url = str(details.get("url") or "").strip()
        if not re.fullmatch(r"tt\d+", resolved_id, re.IGNORECASE):
            id_match = re.search(r"(tt\d+)", resolved_url, re.IGNORECASE)
            resolved_id = id_match.group(1) if id_match else ""

        updates = {}
        if rating not in (None, "", "N/A", "n/a", "0", 0, "0.0"):
            try:
                score = float(rating)
                if 0 < score <= 10:
                    updates["rating"] = score
                    movie_doc["rating"] = score
            except (TypeError, ValueError):
                logger.warning("IMDb returned an invalid rating for %s: %r", base_name, rating)

        if resolved_id:
            updates["imdb_id"] = resolved_id
            updates["imdb_url"] = f"https://www.imdb.com/title/{resolved_id}/"
            movie_doc["imdb_id"] = resolved_id
            movie_doc["imdb_url"] = updates["imdb_url"]
        elif resolved_url.startswith("https://www.imdb.com/title/"):
            updates["imdb_url"] = resolved_url
            movie_doc["imdb_url"] = resolved_url

        if updates:
            await db.movie_updates.update_one({"_id": base_name}, {"$set": updates})
        if "rating" not in updates:
            logger.warning("IMDb score unavailable for %s; kept existing rating %r", base_name, movie_doc.get("rating"))
    except Exception as rating_error:
        logger.warning("Could not refresh IMDb rating for %s: %s", base_name, rating_error)


async def send_movie_update(bot, base_name):
    max_retries = 3
    base_delay = 5
    for attempt in range(max_retries):
        try:
            movie_doc = await db.movie_updates.find_one({"_id": base_name})
            if not movie_doc:
                return None

            await _ensure_movie_runtime(movie_doc, base_name)
            await _refresh_imdb_rating(movie_doc, base_name)
            text = generate_movie_message(movie_doc, base_name)
            buttons = InlineKeyboardMarkup([[
                InlineKeyboardButton(
                    'ɢᴇᴛ ғɪʟᴇs',
                    url=f"https://t.me/{temp.U_NAME}?start=getfile-{base_name.replace(' ', '-')}"
                )
            ]])

            artwork_url = await _get_movie_artwork(movie_doc, base_name)
            resized_poster = await _make_channel_thumbnail(artwork_url, base_name)
            if not resized_poster:
                logger.warning("IMDb/TMDB artwork unavailable for '%s'; using branded fallback.", base_name)
                resized_poster = generate_fallback_poster(movie_doc, base_name)

            msg = await bot.send_photo(
                chat_id=MOVIE_UPDATE_CHANNEL,
                photo=resized_poster,
                caption=text,
                reply_markup=buttons,
                parse_mode=enums.ParseMode.HTML
            )
            is_photo = True

            await db.movie_updates.update_one(
                {"_id": base_name},
                {"$set": {"message_id": msg.id, "is_photo": is_photo}}
            )
            await set_red_get_files_button(msg.id, base_name)
            # Audit the saved data after the first post is visible, then edit that post.
            asyncio.create_task(verify_movie_post_after_send(bot, base_name))
            return msg
        except FloodWait as e:
            wait_time = e.value + 2
            await asyncio.sleep(wait_time)
        except Exception as e:
            logger.error(f"Failed to send movie update: {e}")
            break
    return None

async def _update_movie_message_locked(bot, base_name):
    try:
        movie_doc = await db.movie_updates.find_one({"_id": base_name})
        if not movie_doc:
            return

        # Reconcile the announcement with every matching file already present
        # in the Telegram database before sending or editing the channel post.
        scanned_files = await scan_database_files_for_title(base_name)
        existing_names = {
            str(item.get("filename") or "").casefold()
            for item in movie_doc.get("files", [])
        }
        missing_files = [
            item for item in scanned_files
            if item["filename"].casefold() not in existing_names
        ]
        if missing_files:
            await db.movie_updates.update_one(
                {"_id": base_name},
                {"$push": {"files": {"$each": missing_files}}}
            )
            movie_doc["files"].extend(missing_files)
            logger.info(
                "Telegram DB scan added %s missing file(s) to '%s'",
                len(missing_files), base_name
            )

        await _ensure_movie_runtime(movie_doc, base_name)
        await _refresh_imdb_rating(movie_doc, base_name)
        text = generate_movie_message(movie_doc, base_name)
        buttons = InlineKeyboardMarkup([[
            InlineKeyboardButton(
                'ɢᴇᴛ ғɪʟᴇs',
                url=f"https://t.me/{temp.U_NAME}?start=getfile-{base_name.replace(' ', '-')}"
            )
        ]])

        message_id = movie_doc.get("message_id")
        is_photo = movie_doc.get("is_photo", False)

        if not message_id:
            await send_movie_update(bot, base_name)
            return

        try:
            if is_photo:
                # Refresh the actual poster media as well as its caption.
                # Editing only the caption leaves an old/fallback thumbnail in place.
                artwork_url = await _get_movie_artwork(movie_doc, base_name)
                resized_poster = await _make_channel_thumbnail(artwork_url, base_name)
                if not resized_poster:
                    resized_poster = generate_fallback_poster(movie_doc, base_name)

                media = InputMediaPhoto(
                    media=resized_poster,
                    caption=text,
                    parse_mode=enums.ParseMode.HTML
                )
                await bot.edit_message_media(
                    chat_id=MOVIE_UPDATE_CHANNEL,
                    message_id=message_id,
                    media=media,
                    reply_markup=buttons
                )
                await set_red_get_files_button(message_id, base_name)
            else:
                # Telegram cannot turn a text message into a photo by editing it.
                # Upgrade legacy text-only announcements by sending the photo first,
                # then remove the old bot message only after the new post succeeds.
                artwork_url = await _get_movie_artwork(movie_doc, base_name)
                resized_poster = await _make_channel_thumbnail(artwork_url, base_name)
                if not resized_poster:
                    resized_poster = generate_fallback_poster(movie_doc, base_name)

                new_msg = await bot.send_photo(
                    chat_id=MOVIE_UPDATE_CHANNEL,
                    photo=resized_poster,
                    caption=text,
                    reply_markup=buttons,
                    parse_mode=enums.ParseMode.HTML
                )
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$set": {"message_id": new_msg.id, "is_photo": True}}
                )
                await set_red_get_files_button(new_msg.id, base_name)
                # Keep the old text-only announcement in channel history.
                # The database now points to the new photo announcement.
            return
        except MessageNotModified:
            await set_red_get_files_button(message_id, base_name)
            return
        except MessageIdInvalid:
            logger.warning(
                "Stored announcement message %s for %s is no longer valid; "
                "creating a replacement announcement.",
                message_id, base_name
            )
            # The saved Telegram message no longer exists or cannot be edited.
            # Clear the stale ID so the normal sender creates a fresh 16:9 post
            # and stores its new message ID for subsequent quality updates.
            await db.movie_updates.update_one(
                {"_id": base_name},
                {"$set": {"message_id": None, "is_photo": False}}
            )
            await send_movie_update(bot, base_name)
            return
        except Exception:
            logger.exception(
                "Could not edit existing announcement for %s; keeping the old post.",
                base_name
            )
            return
    except Exception as e:
        logger.error(f"Failed to update movie message: {e}")


async def update_movie_message(bot, base_name):
    """Serialize all announcement sends/edits for one movie to prevent duplicate posts."""
    async with locks[base_name]:
        await _update_movie_message_locked(bot, base_name)


async def verify_movie_post_after_send(bot, base_name):
    """Re-scan Telegram DB 15 seconds after posting and edit the same announcement if anything is missing."""
    await asyncio.sleep(15)
    changed = False
    try:
        async with locks[base_name]:
            movie_doc = await db.movie_updates.find_one({"_id": base_name})
            if not movie_doc:
                return

            files = movie_doc.get("files", [])

            # The initial announcement may have been created from one upload
            # while other qualities were already indexed in Telegram DB.
            # Re-scan both configured DBs after posting and merge missing files.
            scanned_files = await scan_database_files_for_title(base_name)
            known_names = {
                str(item.get("filename") or "").casefold()
                for item in files
            }
            newly_found = [
                item for item in scanned_files
                if str(item.get("filename") or "").casefold() not in known_names
            ]
            if newly_found:
                files.extend(newly_found)
                changed = True
                logger.info(
                    "Post-send DB reconciliation found %s additional file(s) for '%s'.",
                    len(newly_found), base_name
                )
            else:
                logger.info(
                    "Post-send DB reconciliation found no additional files for '%s' (scanned %s).",
                    base_name, len(scanned_files)
                )

            for item in files:
                filename = str(item.get("filename") or "")
                caption = str(item.get("caption") or "")
                quality = get_qualities(filename, caption)
                language = extract_languages(filename, caption)
                # Match MovieLover6081: retain OTT tags detected from file names/captions.
                ott = extract_ott_platform(f"{filename} {caption}")

                if item.get("quality") != quality:
                    # Remove legacy codec/bit-depth labels from already-saved records too.
                    item["quality"] = quality
                    changed = True
                if language != "N/A" and item.get("language") != language:
                    item["language"] = language
                    changed = True
                if item.get("ott_platform") != ott:
                    item["ott_platform"] = ott
                    changed = True

            # Prefer the actual uploaded media duration when available.
            before_runtime = movie_doc.get("runtime")
            await _update_runtime_from_largest_file(movie_doc, base_name)
            if movie_doc.get("runtime") != before_runtime:
                changed = True

            # Always re-check OTT so old guessed/stale platform values are removed.
            missing = True
            if missing:
                imdb = await get_movie_details(base_name) or {}
                tmdb = await get_movie_detailsx(base_name) or {}
                if not isinstance(imdb, dict):
                    imdb = {}
                if not isinstance(tmdb, dict) or tmdb.get("error"):
                    tmdb = {}

                updates = {}
                # Keep the same file-derived OTT labels as MovieLover6081.
                verified_ott = extract_ott_platform(" ".join(
                    f"{item.get('filename', '')} {item.get('caption', '')}"
                    for item in movie_doc.get("files", [])
                ))
                if movie_doc.get("ott_platform") != verified_ott:
                    updates["ott_platform"] = verified_ott
                for field in ("genres", "rating", "runtime", "ott_platform",
                              "languages", "poster_url", "year", "title"):
                    value = imdb.get(field)
                    # IMDb rating must never be filled from TMDB vote_average.
                    if field != "rating" and value in (None, "", [], "N/A"):
                        value = tmdb.get(field)
                    if value in (None, "", [], "N/A"):
                        if field == "rating" and movie_doc.get("rating") in (None, "", "N/A"):
                            updates["rating"] = "N/A"
                        continue
                    if field == "genres" and movie_doc.get("genres") in (None, "", "N/A"):
                        normalized = normalize_genres(value)
                        if normalized != "N/A":
                            updates["genres"] = normalized
                    elif field == "rating" and movie_doc.get("rating") in (None, "", "N/A"):
                        updates["rating"] = value
                    elif field == "runtime" and movie_doc.get("runtime") in (None, "", "N/A"):
                        formatted = format_runtime(value)
                        if formatted:
                            updates["runtime"] = formatted
                    elif field == "ott_platform":
                        updates["ott_platform"] = verified_ott
                    elif field == "languages" and movie_doc.get("online_languages") in (None, "", "N/A"):
                        updates["online_languages"] = (value if isinstance(value, str)
                                                       else ", ".join(str(v) for v in value))
                    elif field == "poster_url" and not movie_doc.get("poster_url"):
                        updates["poster_url"] = value
                        updates["is_landscape"] = True
                    elif field in ("year", "title") and not movie_doc.get(field):
                        updates[field] = value

                if updates:
                    movie_doc.update(updates)
                    changed = True

            if changed:
                save_fields = {
                    key: movie_doc[key]
                    for key in ("runtime", "genres", "rating", "ott_platform",
                                "online_languages", "poster_url", "is_landscape",
                                "year", "title")
                    if key in movie_doc
                }
                save_fields["files"] = files
                await db.movie_updates.update_one(
                    {"_id": base_name}, {"$set": save_fields}
                )

        if changed:
            logger.info("Second-pass audit repaired metadata for '%s'; editing original post.", base_name)
            await update_movie_message(bot, base_name)
        else:
            logger.info("Second-pass audit found no further metadata for '%s'.", base_name)
    except Exception:
        logger.exception("Second-pass audit failed for '%s'.", base_name)


async def sync_movie_updates_after_file_delete(bot, deleted_filenames):
    """Remove deleted database files from movie announcements and clean empty posts."""
    deleted_keys = {
        re.sub(r"[^a-z0-9]+", " ", str(name).lower()).strip()
        for name in deleted_filenames if name
    }
    if not deleted_keys:
        return

    async for movie_doc in db.movie_updates.find({}):
        movie_files = movie_doc.get("files", [])
        remaining_files = [
            item for item in movie_files
            if re.sub(
                r"[^a-z0-9]+", " ",
                str(item.get("filename", "")).lower()
            ).strip() not in deleted_keys
        ]
        if len(remaining_files) == len(movie_files):
            continue

        base_name = movie_doc["_id"]
        pending = pending_updates.pop(base_name, None)
        if pending and not pending.cancelled():
            pending.cancel()

        if remaining_files:
            await db.movie_updates.update_one(
                {"_id": base_name},
                {"$set": {"files": remaining_files}}
            )
            await update_movie_message(bot, base_name)
            logger.info("Updated channel announcement after file deletion: %s", base_name)
            continue

        message_id = movie_doc.get("message_id")
        if message_id:
            try:
                await bot.delete_messages(
                    chat_id=MOVIE_UPDATE_CHANNEL,
                    message_ids=message_id
                )
            except MessageIdInvalid:
                pass
            except Exception:
                logger.exception(
                    "Could not delete channel announcement for %s", base_name
                )
                continue

        await db.movie_updates.delete_one({"_id": base_name})
        logger.info("Deleted empty movie announcement: %s", base_name)

def generate_fallback_poster(movie_doc, base_name):
    """Create a branded poster when TMDB/IMDb has no usable artwork."""
    width, height = 1280, 720
    image = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(image)

    # Deep blue/purple vertical gradient with subtle geometric decoration.
    top = (12, 18, 38)
    bottom = (48, 20, 68)
    for y in range(height):
        ratio = y / max(height - 1, 1)
        color = tuple(int(top[k] * (1 - ratio) + bottom[k] * ratio) for k in range(3))
        draw.line((0, y, width, y), fill=color)
    draw.ellipse((width - 310, 90, width + 160, 560), outline=(91, 75, 130), width=5)
    draw.ellipse((-190, 760, 300, 1250), outline=(75, 61, 112), width=5)
    draw.rounded_rectangle((42, 42, width - 42, height - 42), radius=28,
                           outline=(145, 125, 185), width=3)

    try:
        font_path = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
        small_font = ImageFont.truetype(font_path, 28)
        title_font = ImageFont.truetype(font_path, 58)
        footer_font = ImageFont.truetype(font_path, 26)
    except Exception:
        small_font = title_font = footer_font = ImageFont.load_default()

    is_series = any(f.get("tag") == "#SERIES" for f in movie_doc.get("files", []))
    label = "NEW SERIES" if is_series else "NEW MOVIE"
    draw.text((width // 2, 145), label, font=small_font, fill=(230, 205, 255), anchor="mm")

    title = str(base_name or "Untitled").strip()
    words = title.split()
    lines, line = [], ""
    for word in words:
        candidate = (line + " " + word).strip()
        if draw.textbbox((0, 0), candidate, font=title_font)[2] <= width - 130:
            line = candidate
        else:
            if line:
                lines.append(line)
            line = word
    if line:
        lines.append(line)
    if not lines:
        lines = ["Untitled"]
    # Keep long titles readable and inside the poster.
    if len(lines) > 5:
        lines = lines[:5]
        lines[-1] = lines[-1][:24] + "…"

    line_height = 76
    y = height // 2 - (len(lines) * line_height) // 2
    for title_line in lines:
        draw.text((width // 2, y), title_line, font=title_font,
                  fill=(255, 255, 255), anchor="mm", stroke_width=1,
                  stroke_fill=(30, 20, 45))
        y += line_height

    draw.line((300, 555, width - 300, 555), fill=(170, 145, 205), width=3)
    draw.text((width // 2, 615), "FILMS CHOR", font=footer_font,
              fill=(230, 205, 255), anchor="mm")
    output = BytesIO()
    image.save(output, format="JPEG", quality=92)
    output.seek(0)
    output.name = "movie_poster.jpg"
    return output


def generate_movie_message(movie_doc, base_name):
    all_qualities = set()
    all_languages = set()
    all_ott_platforms = set()
    all_tags = set()
    episodes_by_season = defaultdict(set)

    for file in movie_doc.get("files", []):
        # Re-check both the stored quality and original filename/caption-derived
        # text so older records and uploads with multiple tags are not missed.
        quality_source = " ".join(
            str(file.get(key) or "")
            for key in ("quality", "filename", "processed")
        )
        detected_qualities = get_qualities(quality_source)
        quality_values = (
            detected_qualities.split(",")
            if detected_qualities != "N/A"
            else str(file.get("quality") or "").split(",")
        )
        for quality in quality_values:
            quality = format_quality_label(quality.strip())
            if quality and quality.strip().upper() not in ("N/A", "NA", "NONE", "NULL"):
                all_qualities.add(quality)
        language = str(file.get("language") or "N/A")
        if language != "N/A":
            all_languages.update(l.strip() for l in language.split(",") if l.strip())
        ott_platform = str(file.get("ott_platform") or "N/A")
        if ott_platform != "N/A":
            platforms = [p.strip() for p in ott_platform.split("|") if p.strip()]
            all_ott_platforms.update(platforms)
        if file.get("tag"):
            all_tags.add(file["tag"])
        # Episode numbers must come from the original filename stored in the Telegram database.
        db_filename = str(file.get("filename") or "")
        filename_season, filename_episode = extract_season_episode(db_filename)
        season = filename_season if filename_season is not None else file.get("season")
        episode = filename_episode if filename_episode is not None else file.get("episode")
        if season is not None and episode:
            episodes_by_season[int(season)].add(str(episode))

    primary_tag = "#SERIES" if "#SERIES" in all_tags else "#MOVIE"
    epi_block = ""
    if episodes_by_season:
        episode_lines = []
        for season, episodes in sorted(episodes_by_season.items(), key=lambda x: int(x[0])):
            # Normalize every episode entry to a numeric interval, then sort
            # all intervals together. This prevents singles appearing before
            # ranges (e.g. 1, 10, 19, 1-9, 10-18) in the channel caption.
            intervals = []
            for ep in episodes:
                value = str(ep).strip()
                match = re.fullmatch(r"(\d+)\s*[-–]\s*(\d+)", value)
                if match:
                    first, last = int(match.group(1)), int(match.group(2))
                    intervals.append((min(first, last), max(first, last)))
                    continue
                try:
                    number = int(value)
                    intervals.append((number, number))
                except ValueError:
                    logger.warning("Ignoring unrecognized episode value: %s", value)

            # Keep explicitly supplied ranges separate (e.g. 1-7, 8-15),
            # but compact consecutive individual episode numbers (1,2,...,8)
            # into one readable range (1-8).
            unique_intervals = sorted(set(intervals), key=lambda item: (item[0], item[1]))
            explicit_ranges = [
                (first, last) for first, last in unique_intervals if first != last
            ]
            single_numbers = sorted({
                first for first, last in unique_intervals
                if first == last and not any(
                    range_start <= first <= range_end
                    for range_start, range_end in explicit_ranges
                )
            })

            compact_singles = []
            if single_numbers:
                range_start = previous = single_numbers[0]
                for number in single_numbers[1:]:
                    if number == previous + 1:
                        previous = number
                        continue
                    compact_singles.append((range_start, previous))
                    range_start = previous = number
                compact_singles.append((range_start, previous))

            display_intervals = sorted(
                set(explicit_ranges + compact_singles),
                key=lambda item: (item[0], item[1])
            )
            all_ep_parts = [
                str(first) if first == last else f"{first}-{last}"
                for first, last in display_intervals
            ]
            episode_lines.append(f"S{int(season)} {', '.join(all_ep_parts)}")

        epi_str = " | ".join(episode_lines)
        if epi_str:
            epi_block = f"📺 EPISODES: <b>{epi_str}</b>"

    genres = movie_doc.get("genres", "N/A")
    if isinstance(genres, (list, tuple, set)):
        genres = ", ".join(str(item) for item in genres if item) or "N/A"
    runtime = str(movie_doc.get("runtime") or "N/A")
    if runtime != "N/A":
        minute_match = re.fullmatch(r"\s*(\d+)\s*(?:minutes?|mins?|m)\s*", runtime, re.I)
        if minute_match:
            total_minutes = int(minute_match.group(1))
            hours, minutes = divmod(total_minutes, 60)
            runtime = f"{hours}h {minutes}m" if hours and minutes else (
                f"{hours}h" if hours else f"{minutes}m"
            )
        else:
            runtime = runtime.replace(" minutes", "m").replace(" minute", "m").replace(" min", "m")
            if runtime.isdigit():
                total_minutes = int(runtime)
                hours, minutes = divmod(total_minutes, 60)
                runtime = f"{hours}h {minutes}m" if hours and minutes else (
                    f"{hours}h" if hours else f"{minutes}m"
                )
    rating = str(movie_doc.get("rating") or "N/A")
    if rating != "N/A" and not rating.endswith("/10"):
        try:
            rating = f"{float(rating):.1f}/10"
        except (TypeError, ValueError):
            pass

    # Link the displayed rating directly to the movie's IMDb title page.
    # Never send users to a TMDB URL when the saved metadata has no IMDb page.
    imdb_url = str(movie_doc.get("imdb_url") or "").strip()
    imdb_id = str(movie_doc.get("imdb_id") or "").strip()
    # Recover a missing ID from a previously saved official IMDb URL.
    url_id_match = re.search(r"(tt\d+)", imdb_url, re.IGNORECASE)
    if not re.fullmatch(r"tt\d+", imdb_id, re.IGNORECASE) and url_id_match:
        imdb_id = url_id_match.group(1)
    if not re.fullmatch(r"tt\d+", imdb_id, re.IGNORECASE):
        imdb_id = ""
    # Always use the canonical official IMDb title URL, never a TMDB or search URL.
    imdb_url = f"https://www.imdb.com/title/{imdb_id}/" if imdb_id else ""
    rating_link = (
        f'<a href="{imdb_url}"><b>{rating}</b></a>'
        if imdb_url and rating != "N/A" else f"<b>{rating}</b>"
    )
    # Show resolution qualities first, highest to lowest, then source/codec labels.
    # Example: 1080p, 720p, 480p, WEB-DL, HEVC.
    def quality_sort_key(label):
        match = re.fullmatch(r"(\d{3,4})p", str(label).strip(), re.IGNORECASE)
        if match:
            return (0, -int(match.group(1)), "")
        label_order = {"WEB-DL": 0, "HDTC": 1, "HDT": 2, "HEVC": 3, "ORG": 4, "HDRip": 5, "V2": 6}
        return (1, label_order.get(str(label), 99), str(label).upper())

    quality_str = ", ".join(sorted(all_qualities, key=quality_sort_key))
    quality_line = f"🎬 ǫᴜᴀʟɪᴛʏ  : <b>{quality_str or 'N/A'}</b>"
    language_str = ", ".join(sorted(all_languages)) if all_languages else "N/A"
    # Do not use file-level tags: they are not proof of streaming availability.
    ott_str = ", ".join(sorted(all_ott_platforms)) if all_ott_platforms else (
        str(movie_doc.get("ott_platform") or "N/A").strip() or "N/A"
    )
    if not all_languages:
        online_languages = movie_doc.get("online_languages")
        if online_languages:
            language_str = online_languages

    # Match MovieLover6081's title layout: show the year after the title.
    display_title = str(movie_doc.get("title") or base_name).strip()
    display_title = re.sub(r"\s*[\(\[]?(?:19|20)\d{2}[\)\]]?\s*$", "", display_title).strip()
    release_year = str(
        movie_doc.get("year")
        or (YEAR_PATTERN.search(str(base_name or "")).group(0)
            if YEAR_PATTERN.search(str(base_name or "")) else "")
    ).strip()

    return script.MOVIE_UPDATE_NOTIFY_TXT.format(
        poster_url=movie_doc.get("poster_url", ""),
        imdb_url=imdb_url,
        filename=display_title,
        year=release_year,
        tag=primary_tag,
        genres=genres,
        runtime=runtime,
        ott=ott_str,
        quality=quality_str,
        language=language_str,
        episodes=epi_block,
        rating=rating_link,
        search_link=temp.B_LINK
    )


# Refresh task controls. The stop command leaves the current movie intact.
refresh_running = False
refresh_stop_requested = False


@Client.on_message(filters.command("refreshmovies") & filters.user(ADMINS))
async def refresh_all_movie_metadata(bot, message):
    """Admin utility: re-fetch IMDb/TMDB details and refresh existing channel posts."""
    global refresh_running, refresh_stop_requested

    if refresh_running:
        await message.reply_text("<b>⚠️ Refresh pehle se chal raha hai. Use /stoprefresh to stop it.</b>")
        return

    refresh_running = True
    refresh_stop_requested = False
    status = await message.reply_text(
        "<b>🔄 IMDb/TMDB se purani movies ki details aur posters refresh ho rahe hain...</b>"
    )
    if not hasattr(db, "movie_updates"):
        db.movie_updates = db.db.movie_updates

    checked = updated = posted = failed = post_failed = posts_reconciled = 0
    stopped = False
    refresh_state = db.db["movie_refresh_state"]
    # Every manual /refreshmovies run starts from the beginning so no older
    # announcement is skipped because of a checkpoint left by a previous run.
    last_id = None
    resume_query = {}
    await refresh_state.update_one(
        {"_id": "metadata_refresh"},
        {"$set": {"last_id": None, "completed": False}},
        upsert=True
    )
    await status.edit_text(
        "<b>🔄 Full refresh: har purani movie post ka IMDb ID, rating link aur metadata check ho raha hai...</b>"
    )

    async def save_refresh_checkpoint(movie_id):
        await refresh_state.update_one(
            {"_id": "metadata_refresh"},
            {"$set": {"last_id": movie_id, "completed": False}},
            upsert=True
        )

    def has_value(value):
        return value not in (None, "", [], {}, "N/A", "n/a")

    def first_value(*values):
        return next((value for value in values if has_value(value)), None)

    try:
        # Always scan the Telegram file database first. This catches titles that
        # have indexed files but never received a movie_updates record/channel post.
        database_titles = {}
        media_sources = [Media]
        if MULTIPLE_DB:
            media_sources.append(Media2)

        for source in media_sources:
            async for record in source.find({}):
                if refresh_stop_requested:
                    stopped = True
                    break
                filename = str(getattr(record, "file_name", "") or "").strip()
                if not filename:
                    continue
                caption = str(getattr(record, "caption", "") or "")
                media_info = extract_media_info(filename, caption)
                base_name = str(media_info.get("base_name") or "").strip()
                if not base_name:
                    continue
                database_titles.setdefault(base_name.casefold(), {
                    "base_name": base_name,
                    "filename": filename,
                    "caption": caption,
                    "duration": getattr(record, "duration", None)
                })
            if stopped:
                break

        logger.info(
            "Refresh database scan found %s unique movie/series title(s) across %s Telegram DB(s).",
            len(database_titles), len(media_sources)
        )
        await status.edit_text(
            f"<b>🔎 Telegram Database scan complete: {len(database_titles)} unique titles found.\\n"
            f"Missing channel posts check ho rahe hain...</b>"
        )

        missing_posts_found = missing_posts_created = 0
        for entry in database_titles.values():
            if refresh_stop_requested:
                stopped = True
                break

            base_name = entry["base_name"]
            try:
                existing = await db.movie_updates.find_one({"_id": base_name})
                if not existing:
                    # Match an older canonical title record even if punctuation,
                    # casing or the release-year suffix differs.
                    identity = re.sub(
                        r"\s*[\(\[]?(?:19|20)\d{2}[\)\]]?\s*$",
                        "", base_name
                    ).strip()
                    if identity:
                        title_pattern = re.compile(
                            r"^\s*" + re.escape(identity) +
                            r"(?:\s*[\(\[]?(?:19|20)\d{2}[\)\]]?)?\s*$",
                            re.IGNORECASE
                        )
                        existing = await db.movie_updates.find_one({"title": title_pattern})

                if existing and existing.get("message_id"):
                    # The channel post exists, but its saved file list may be stale.
                    # update_movie_message rescans both Telegram DBs, merges every
                    # missing quality/episode, and edits this same channel post.
                    await update_movie_message(bot, existing["_id"])
                    latest = await db.movie_updates.find_one({"_id": existing["_id"]})
                    if latest and latest.get("message_id"):
                        posts_reconciled += 1
                    else:
                        post_failed += 1
                        logger.error(
                            "Refresh could not reconcile existing channel post for DB title '%s'.",
                            base_name
                        )
                    await asyncio.sleep(1)
                    continue

                missing_posts_found += 1
                if not existing:
                    await process_and_send_update(
                        bot, entry["filename"], entry["caption"], entry["duration"]
                    )
                    existing = await db.movie_updates.find_one({"_id": base_name})
                    if not existing:
                        identity = re.sub(
                            r"\s*[\(\[]?(?:19|20)\d{2}[\)\]]?\s*$",
                            "", base_name
                        ).strip()
                        if identity:
                            existing = await db.movie_updates.find_one({
                                "title": re.compile(r"^\s*" + re.escape(identity), re.IGNORECASE)
                            })

                if existing and not existing.get("message_id"):
                    pending = pending_updates.get(existing["_id"])
                    if pending and not pending.cancelled():
                        pending.cancel()
                    sent = await send_movie_update(bot, existing["_id"])
                    latest = await db.movie_updates.find_one({"_id": existing["_id"]})
                    if sent and latest and latest.get("message_id"):
                        missing_posts_created += 1
                    else:
                        post_failed += 1
                        logger.error(
                            "Refresh could not create missing channel post for DB title '%s'.",
                            base_name
                        )
                await asyncio.sleep(1)
            except Exception:
                failed += 1
                logger.exception("Missing-post scan failed for DB title '%s'.", base_name)

        logger.info(
            "Refresh missing-post scan complete: found=%s created=%s",
            missing_posts_found, missing_posts_created
        )

        async for movie_doc in db.movie_updates.find(resume_query).sort("_id", 1):
            if refresh_stop_requested:
                stopped = True
                break

            base_name = movie_doc.get("_id")
            if not base_name:
                continue

            checked += 1
            try:
                # Query both sources independently. One provider failing must not
                # prevent valid metadata from the other provider being refreshed.
                imdb_details = await get_movie_details(base_name)
                tmdb_details = await get_movie_detailsx(base_name)

                if not isinstance(imdb_details, dict) or imdb_details.get("error"):
                    imdb_details = {}
                if not isinstance(tmdb_details, dict) or tmdb_details.get("error"):
                    logger.warning(
                        "TMDB metadata unavailable for %s: %s",
                        base_name,
                        tmdb_details.get("error") if isinstance(tmdb_details, dict) else "invalid response"
                    )
                    tmdb_details = {}

                if refresh_stop_requested:
                    stopped = True
                    break

                # Prefer IMDb for IMDb-specific fields; use TMDB to fill gaps.
                # This avoids a blank/partial provider response erasing good data.
                title = first_value(imdb_details.get("title"), tmdb_details.get("title"), movie_doc.get("title"), base_name)
                raw_genres = first_value(imdb_details.get("genres"), tmdb_details.get("genres"))
                if isinstance(raw_genres, (list, tuple, set)):
                    genres = ", ".join(str(item) for item in raw_genres if item)
                elif isinstance(raw_genres, str):
                    genres = raw_genres.strip()
                else:
                    genres = None

                raw_languages = first_value(imdb_details.get("languages"), tmdb_details.get("languages"))
                if isinstance(raw_languages, (list, tuple, set)):
                    online_languages = ", ".join(str(item) for item in raw_languages if item)
                elif isinstance(raw_languages, str):
                    online_languages = raw_languages.strip()
                else:
                    online_languages = None

                runtime = format_runtime(first_value(
                    imdb_details.get("runtime"),
                    tmdb_details.get("runtime"),
                    tmdb_details.get("episode_run_time")
                ))
                old_runtime = format_runtime(movie_doc.get("runtime"))

                # Always prefer the landscape TMDB backdrop for channel artwork.
                tmdb_backdrop = tmdb_details.get("backdrop_url")
                tmdb_poster = tmdb_details.get("poster_url")
                imdb_poster = imdb_details.get("poster_url")
                poster_url = first_value(
                    tmdb_backdrop, tmdb_poster, imdb_poster,
                    movie_doc.get("poster_url"), movie_doc.get("backup_poster_url")
                )
                logger.info(
                    "Refresh poster source for '%s': %s",
                    base_name,
                    "TMDB backdrop" if tmdb_backdrop and poster_url == tmdb_backdrop
                    else "TMDB poster" if tmdb_poster and poster_url == tmdb_poster
                    else "IMDb" if imdb_poster and poster_url == imdb_poster
                    else "saved artwork" if poster_url
                    else "no artwork"
                )

                # Do not fall back to TMDB or an old cached value for IMDb ratings.
                rating = imdb_details.get("rating")
                year = first_value(imdb_details.get("year"), tmdb_details.get("year"), movie_doc.get("year"))
                # Clear stale/guessed values when TMDB has no India streaming provider.
                ott = tmdb_details.get("ott_platform") or "N/A"
                imdb_id = str(first_value(
                    imdb_details.get("imdb_id"), tmdb_details.get("imdb_id"),
                    movie_doc.get("imdb_id"), ""
                ) or "").strip()
                if not re.fullmatch(r"tt\d+", imdb_id, re.IGNORECASE):
                    imdb_id = ""
                imdb_url = str(first_value(
                    imdb_details.get("url"), movie_doc.get("imdb_url")
                ) or "").strip()
                if not re.fullmatch(
                    r"https?://(?:www\.)?imdb\.com/title/tt\d+/?",
                    imdb_url, re.IGNORECASE
                ):
                    imdb_url = f"https://www.imdb.com/title/{imdb_id}/" if imdb_id else ""
                else:
                    imdb_url = imdb_url.rstrip("/") + "/"

                # If both sources returned no usable metadata, leave this movie
                # untouched rather than counting a no-op as a successful refresh.
                has_fresh_metadata = any((
                    has_value(imdb_details.get("title")),
                    has_value(imdb_details.get("genres")),
                    has_value(imdb_details.get("rating")),
                    has_value(imdb_details.get("runtime")),
                    has_value(imdb_details.get("year")),
                    has_value(tmdb_details.get("title")),
                    has_value(tmdb_details.get("genres")),
                    has_value(tmdb_details.get("rating")),
                    has_value(tmdb_details.get("runtime")),
                    has_value(tmdb_details.get("episode_run_time")),
                    has_value(tmdb_details.get("ott_platform")),
                    has_value(tmdb_details.get("languages")),
                    has_value(tmdb_details.get("poster_url")),
                    has_value(tmdb_details.get("backdrop_url")),
                    has_value(imdb_details.get("poster_url"))
                ))
                if not has_fresh_metadata:
                    failed += 1
                    logger.warning("No fresh IMDb/TMDB metadata found for %s; keeping saved data", base_name)
                    await save_refresh_checkpoint(base_name)
                    await asyncio.sleep(1)
                    continue

                updates = {
                    "title": title,
                    "genres": genres or movie_doc.get("genres") or "N/A",
                    # If IMDb temporarily blocks/omits its score, preserve the
                    # previously saved value instead of wiping every channel rating.
                    "rating": rating if has_value(rating) else (movie_doc.get("rating") or "N/A"),
                    "runtime": runtime or old_runtime or "N/A",
                    "year": year,
                    "ott_platform": ott,
                    "online_languages": online_languages or movie_doc.get("online_languages") or "N/A",
                    "poster_url": poster_url,
                    "backup_poster_url": first_value(
                        *(url for url in (tmdb_poster, imdb_poster, movie_doc.get("backup_poster_url"))
                          if url and url != poster_url)
                    ),
                    "imdb_id": imdb_id or "",
                    "imdb_url": imdb_url or ""
                }
                await db.movie_updates.update_one(
                    {"_id": base_name},
                    {"$set": updates}
                )
                movie_doc.update(updates)
                updated += 1

                if refresh_stop_requested:
                    stopped = True
                    break

                # Existing announcements are edited in place. If no message ID
                # is saved, explicitly send a new announcement and verify that
                # Telegram's returned message ID was saved to MongoDB.
                if movie_doc.get("message_id"):
                    await update_movie_message(bot, base_name)
                else:
                    sent_message = await send_movie_update(bot, base_name)
                    if not sent_message:
                        post_failed += 1
                        logger.error(
                            "Refresh could not create channel announcement for %s",
                            base_name
                        )

                latest_doc = await db.movie_updates.find_one({"_id": base_name})
                if latest_doc and latest_doc.get("message_id"):
                    posted += 1
                elif not movie_doc.get("message_id") and sent_message is None:
                    pass
                else:
                    post_failed += 1
                    logger.error(
                        "No saved channel message ID after refresh for %s",
                        base_name
                    )

                await save_refresh_checkpoint(base_name)

                if refresh_stop_requested:
                    stopped = True
                    break
                await asyncio.sleep(1)
            except Exception:
                failed += 1
                logger.exception("Metadata refresh failed for %s", base_name)
                # Mark this item as attempted so a later resume continues
                # forward instead of getting stuck on one bad metadata record.
                if base_name:
                    await save_refresh_checkpoint(base_name)

        if refresh_stop_requested:
            stopped = True

        if not stopped:
            await refresh_state.update_one(
                {"_id": "metadata_refresh"},
                {"$set": {"last_id": None, "completed": True}},
                upsert=True
            )

        result_title = "⏹️ Refresh stopped." if stopped else "✅ Refresh complete!"
        await status.edit_text(
            f"<b>{result_title}\\n\\n"
            f"Telegram DB titles scanned: {len(database_titles)}\\n"
            f"Missing channel posts found: {missing_posts_found}\\n"
            f"Missing channel posts created: {missing_posts_created}\\n"
            f"Existing channel posts reconciled/edited: {posts_reconciled}\\n"
            f"Movies checked: {checked}\\n"
            f"Metadata updated: {updated}\\n"
            f"Channel posts refreshed: {posted}\\n"
            f"Post creation/update failures: {post_failed}\\n"
            f"Metadata failures / no metadata: {failed}</b>"
        )
    finally:
        refresh_running = False
        refresh_stop_requested = False


@Client.on_message(filters.command("stoprefresh") & filters.user(ADMINS))
async def stop_refresh_all_movie_metadata(bot, message):
    global refresh_stop_requested

    if not refresh_running:
        await message.reply_text("<b>ℹ️ Abhi koi movie refresh nahi chal raha.</b>")
        return

    refresh_stop_requested = True
    await message.reply_text(
        "<b>⏹️ Stop request mil gayi. Current movie ka kaam complete hote hi refresh ruk jayega.</b>"
    )