import base64
import datetime
import hashlib
import html
import io
import json
import os
import re
import shutil
from collections import OrderedDict
import socket
import ssl
import struct
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from kivy.app import App
from kivy.clock import Clock
from kivy.core.image import Image as CoreImage
from kivy.core.window import Window
from kivy.graphics import Color, Ellipse, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import NoTransition, Screen, ScreenManager
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.utils import escape_markup, platform

from theme_manager import (
    AFR_MODES,
    HUD_MODES,
    HUD_STYLES,
    INFOBAR_PICON_MODES,
    INFOBAR_QUICK_CYCLE,
    INFOBAR_STYLES,
    INFOBAR_TIMEOUTS,
    SKIN_PRESETS,
    USER_SKIN_SLOTS,
    ThemeManager,
    afr_mode_label,
    hud_mode_label,
    hud_style_label,
    infobar_picon_mode_label,
    infobar_style_label,
    infobar_timeout_label,
    infobar_timeout_to_sec,
    normalize_afr_mode,
    normalize_hud_mode,
    normalize_hud_style,
    normalize_infobar_picon_mode,
    normalize_infobar_style,
    normalize_infobar_timeout,
    normalize_skin_id,
    normalize_user_skin_slot,
    skin_label,
    user_skin_filename,
    user_skin_slot_label,
)
from recordings_screen import BlurayDiscModal, ConfirmActionModal, RecordingsScreen, ResumeStore, TimerAddModal
from config_sync import ConfigBackupManager, ConfigBackupModal

if platform not in ("android", "ios"):
    Window.size = (1280, 720)
    Window.minimum_width = 960
    Window.minimum_height = 540

APP_VERSION = "3.6"

DEFAULT_E2I_PROXY_PORT = "8099"
E2I_HOST_LABELS = {
    "canalplus": "CANAL+",
    "canalplus2": "CANAL+",
    "tvpvod": "TVP VOD",
    "playerpl": "PLAYER",
    "polsatboxgo": "POLSAT BOX",
    "max": "MAX",
    "rakutentv": "RAKUTEN",
    "megogonet": "MEGOGO",
}

DEFAULT_PICON_DIR = "/usr/share/enigma2/picon"
PICON_PRESETS = [
    "/usr/share/enigma2/picon",
    "/media/hdd/picon",
    "/media/usb/picon",
    "/picon",
]

DEFAULT_ZZPICON_DIR = "/usr/share/enigma2/zzpicon"
ZZPICON_PRESETS = [
    "/usr/share/enigma2/zzpicon",
    "/media/hdd/zzpicon",
    "/media/usb/zzpicon",
    "/zzpicon",
]

DEFAULT_BIGPICON_DIR = "/media/hdd/picon"
BIGPICON_PRESETS = [
    "/media/hdd/picon",
    "/media/usb/picon",
    "/usr/share/enigma2/bigpicon",
    "/media/hdd/bigpicon",
    "/picon",
]

DEFAULT_NAS_NFS_PORT = "2049"
DEFAULT_NAS_NFS_UID = "0"
DEFAULT_NAS_NFS_GID = "0"
NAS_NFS_SHARE_PRESETS = [
    "/volume1/Filmy",
    "/volume1/video",
    "/volume1/Media",
    "/export/media",
    "/mnt/nas",
    "/share/Multimedia",
]

VIDEO_ENGINES = [
    ("vlc", "LibVLC 3.6 (domyślny)"),
    ("exo_hw", "ExoPlayer Media3 (HW)"),
    ("exo_tunneled", "ExoPlayer Media3 (Tunneled)"),
]

PIG_MODES = [
    ("follow", "Auto (podąża za kursorem)"),
    ("enigma2", "Enigma2 (ostatni oglądany)"),
]

DEINTERLACE_MODES = [
    ("off", "Wyłączony (domyślny)"),
    ("yadif2x", "50p Yadif 2x (zalecany — najlepsza płynność)"),
    ("linear", "50p Linear (lekki — dla słabszych boxów)"),
    ("bob", "50p Bob (najlżejszy)"),
]

_UHD_4K_RE = re.compile(r"(?:^|[^a-z0-9])(?:4k\d*|uhd\d*|2160p?)(?:$|[^a-z])", re.IGNORECASE)

REMOTE_MODES = [
    ("android", "Android (domyślny)"),
    ("enigma2", "Enigma2 (jak w dekoderze)"),
    ("custom", "Własne (konfiguracja klawiszy)"),
]

LONG_OK_ACTIONS = [
    ("hud", "Włącz / Wyłącz wybrany HUD (Pełny / Maxi / Mini)"),
    ("hud_full", "Włącz / Wyłącz Pełny HUD"),
    ("hud_maxi", "Włącz / Wyłącz Maxi HUD"),
    ("hud_mini", "Włącz / Wyłącz Mini HUD"),
    ("audio", "Wybór Audio i Napisów"),
    ("subs", "Wybór Napisów"),
    ("epg", "Pełny przewodnik EPG"),
    ("recall", "Poprzedni kanał (Recall)"),
    ("bouquets", "Bukiety i Ustawienia"),
    ("off", "Wyłączone (natychmiastowy klawisz)"),
]

LONG_OK_VOD_ACTIONS = [
    ("hud", "Włącz / Wyłącz wybrany HUD (Pełny / Maxi / Mini)"),
    ("hud_full", "Włącz / Wyłącz Pełny HUD"),
    ("hud_maxi", "Włącz / Wyłącz Maxi HUD"),
    ("hud_mini", "Włącz / Wyłącz Mini HUD"),
    ("audio", "Wybór Audio i Napisów"),
    ("subs", "Wybór Napisów"),
    ("pause", "Pauza / Wznów odtwarzanie"),
    ("off", "Wyłączone (natychmiastowy klawisz)"),
]

TV_KEY_LONG_OK = 10023
TV_KEY_LONG_UP = 10019
TV_KEY_LONG_DOWN = 10020

# (action_id, group, full_label, short_bar_label)
CUSTOM_REMOTE_ACTIONS = [
    ("player_infobar", "player", "TV: Pasek info (Infobar)", "Infobar"),
    ("player_list", "player", "TV: Otwórz listę kanałów", "Lista kanałów"),
    ("player_zap_prev", "player", "TV: Poprzedni kanał", "Kanał -"),
    ("player_zap_next", "player", "TV: Następny kanał", "Kanał +"),
    ("player_audio", "player", "TV: Audio / Napisy", "Audio"),
    ("player_subs", "player", "TV: Napisy", "Napisy"),
    ("player_epg", "player", "TV: Przewodnik EPG", "EPG"),
    ("player_menu", "player", "TV: Konfiguracja dekodera (Menu)", "Menu"),
    ("player_bouquets", "player", "TV: Bukiety i Ustawienia", "Bukiety"),
    ("player_hud", "player", "TV: Przełącz pasek telemetrii HUD", "HUD"),
    ("player_recall", "player", "TV: Poprzedni kanał (Recall)", "Recall"),
    ("vod_infobar", "vod", "NAS/VOD: Pasek info (Infobar)", "Infobar"),
    ("vod_exit", "vod", "NAS/VOD: Zakończ / Powrót do listy", "Powrót"),
    ("vod_pause", "vod", "NAS/VOD: Pauza / Wznów", "Pauza"),
    ("vod_seek_back_short", "vod", "NAS/VOD: Przewiń -30 s", "-30 s"),
    ("vod_seek_fwd_short", "vod", "NAS/VOD: Przewiń +30 s", "+30 s"),
    ("vod_seek_fwd_long", "vod", "NAS/VOD: Przewiń +5 min", "+5 min"),
    ("vod_seek_back_long", "vod", "NAS/VOD: Przewiń -5 min", "-5 min"),
    ("vod_audio", "vod", "NAS/VOD: Audio / Napisy", "Audio"),
    ("vod_subs", "vod", "NAS/VOD: Napisy", "Napisy"),
    ("vod_hud", "vod", "NAS/VOD: Przełącz pasek telemetrii HUD", "HUD"),
    ("list_channels", "list", "Lista: Lista kanałów (aktywny)", "Lista kanałów"),
    ("list_bouquets", "list", "Lista: Bukiety i Ustawienia", "Bukiety/Ustawienia"),
    ("list_settings", "list", "Lista: Konfiguracja dekodera (Menu)", "Menu"),
    ("list_refresh", "list", "Lista: Odśwież listę kanałów i EPG", "Odśwież listę"),
    ("list_pip", "list", "Lista: Podgląd PIP", "Podgląd PIP"),
    ("list_epg", "list", "Lista: Pełny EPG", "EPG"),
    ("list_audio", "list", "Lista: Wybór audio (E2iPlayer)", "Audio E2i"),
    ("list_page_up", "list", "Lista: Strona w górę", "Strona -"),
    ("list_page_down", "list", "Lista: Strona w dół", "Strona +"),
    ("list_bouquet_next", "list", "Lista: Następny bukiet", "Bukiet +"),
    ("list_bouquet_prev", "list", "Lista: Poprzedni bukiet", "Bukiet -"),
    ("list_recordings", "list", "Lista: Nagrania (HDD/NAS) i Timery", "Nagrania"),
    ("list_skin_next", "list", "Lista: Szybka zmiana skórki", "Skórka"),
]

CUSTOM_ACTION_META = {
    aid: {"group": grp, "title": title, "short": short}
    for aid, grp, title, short in CUSTOM_REMOTE_ACTIONS
}

DEFAULT_CUSTOM_KEYMAP_ANDROID = {
    "player_infobar": "OK",
    "player_list": "BACK",
    "player_zap_prev": "UP",
    "player_zap_next": "DOWN",
    "player_audio": "LEFT",
    "player_subs": "SUBTITLES",
    "player_epg": "RIGHT",
    "player_menu": "MENU",
    "player_bouquets": "",
    "player_hud": "INFO",
    "player_recall": "LAST_CH",
    "vod_infobar": "OK",
    "vod_exit": "BACK",
    "vod_pause": "PLAY_PAUSE",
    "vod_seek_back_short": "LEFT",
    "vod_seek_fwd_short": "RIGHT",
    "vod_seek_fwd_long": "UP",
    "vod_seek_back_long": "DOWN",
    "vod_audio": "AUDIO",
    "vod_subs": "SUBTITLES",
    "vod_hud": "INFO",
    "list_channels": "",
    "list_bouquets": "LEFT",
    "list_settings": "BLUE",
    "list_refresh": "GREEN",
    "list_pip": "YELLOW",
    "list_epg": "GUIDE",
    "list_audio": "AUDIO",
    "list_page_up": "CH_UP",
    "list_page_down": "RIGHT",
    "list_bouquet_next": "",
    "list_bouquet_prev": "",
    "list_recordings": "",
    "list_skin_next": "",
}

DEFAULT_CUSTOM_KEYMAP_ENIGMA2 = {
    "player_infobar": "OK",
    "player_list": "UP",
    "player_zap_prev": "LEFT",
    "player_zap_next": "RIGHT",
    "player_audio": "AUDIO",
    "player_subs": "SUBTITLES",
    "player_epg": "GUIDE",
    "player_menu": "MENU",
    "player_bouquets": "GREEN",
    "player_hud": "INFO",
    "player_recall": "LAST_CH",
    "vod_infobar": "OK",
    "vod_exit": "BACK",
    "vod_pause": "PLAY_PAUSE",
    "vod_seek_back_short": "LEFT",
    "vod_seek_fwd_short": "RIGHT",
    "vod_seek_fwd_long": "UP",
    "vod_seek_back_long": "DOWN",
    "vod_audio": "AUDIO",
    "vod_subs": "SUBTITLES",
    "vod_hud": "INFO",
    "list_channels": "RED",
    "list_bouquets": "GREEN",
    "list_settings": "YELLOW",
    "list_refresh": "BLUE",
    "list_pip": "",
    "list_epg": "GUIDE",
    "list_audio": "AUDIO",
    "list_page_up": "LEFT",
    "list_page_down": "RIGHT",
    "list_bouquet_next": "CH_UP",
    "list_bouquet_prev": "CH_DOWN",
    "list_recordings": "",
    "list_skin_next": "",
}

ANDROID_KC_TO_KEY_ID = {
    19: "UP",
    20: "DOWN",
    21: "LEFT",
    22: "RIGHT",
    23: "OK",
    66: "OK",
    160: "OK",
    4: "BACK",
    82: "MENU",
    166: "CH_UP",
    167: "CH_DOWN",
    172: "GUIDE",
    165: "INFO",
    183: "RED",
    184: "GREEN",
    185: "YELLOW",
    186: "BLUE",
    222: "AUDIO",
    175: "SUBTITLES",
    85: "PLAY_PAUSE",
    126: "PLAY",
    127: "PAUSE",
    86: "STOP",
    89: "REWIND",
    90: "FAST_FWD",
    87: "MEDIA_NEXT",
    88: "MEDIA_PREV",
    92: "PAGE_UP",
    93: "PAGE_DOWN",
    164: "MUTE",
    170: "TV",
    229: "LAST_CH",
    174: "BOOKMARK",
    17: "STAR",
    18: "POUND",
    131: "F1",
    132: "F2",
    133: "F3",
    134: "F4",
    **{7 + d: f"KEY_{d}" for d in range(10)},
}

KIVY_KEY_TO_KEY_ID = {
    273: "UP",
    274: "DOWN",
    276: "LEFT",
    275: "RIGHT",
    13: "OK",
    271: "OK",
    27: "BACK",
    ord("m"): "MENU",
    280: "CH_UP",
    281: "CH_DOWN",
    ord("e"): "GUIDE",
    ord("i"): "INFO",
    ord("r"): "RED",
    ord("g"): "GREEN",
    ord("y"): "YELLOW",
    ord("b"): "BLUE",
    ord("a"): "AUDIO",
    ord("s"): "SUBTITLES",
    32: "PLAY_PAUSE",
    282: "F1",
    283: "F2",
    284: "F3",
    285: "F4",
    **{48 + d: f"KEY_{d}" for d in range(10)},
}

KEY_ID_LABELS = {
    "UP": "GÓRA",
    "DOWN": "DÓŁ",
    "LEFT": "LEWO",
    "RIGHT": "PRAWO",
    "OK": "OK",
    "BACK": "WSTECZ",
    "MENU": "MENU",
    "CH_UP": "CH+ / PG+",
    "CH_DOWN": "CH- / PG-",
    "GUIDE": "EPG / GUIDE",
    "INFO": "INFO",
    "RED": "CZERWONY",
    "GREEN": "ZIELONY",
    "YELLOW": "ŻÓŁTY",
    "BLUE": "NIEBIESKI",
    "AUDIO": "AUDIO",
    "SUBTITLES": "NAPISY",
    "PLAY_PAUSE": "PLAY/PAUSE",
    "PLAY": "PLAY",
    "PAUSE": "PAUSE",
    "STOP": "STOP",
    "REWIND": "REWIND",
    "FAST_FWD": "FFWD",
    "MEDIA_NEXT": "NASTĘPNY",
    "MEDIA_PREV": "POPRZEDNI",
    "PAGE_UP": "PAGE UP",
    "PAGE_DOWN": "PAGE DOWN",
    "MUTE": "MUTE",
    "TV": "TV",
    "LAST_CH": "OSTATNI",
    "BOOKMARK": "ULUBIONE",
    "STAR": "*",
    "POUND": "#",
    "F1": "F1",
    "F2": "F2",
    "F3": "F3",
    "F4": "F4",
    **{f"KEY_{d}": f"CYFRA {d}" for d in range(10)},
}

_CTRL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x85\x88\x89\x8b-\x9f]")
_HTML_BR_RE = re.compile(r"<br\s*/?>", re.IGNORECASE)


UPDATE_API_HOST = "api.github.com"
UPDATE_DOWNLOAD_HOSTS = ("github.com", "githubusercontent.com")


def _urlopen_https(req, timeout=10):
    """HTTPS z pełną weryfikacją certyfikatu (CA z certifi, bo p4a nie dostarcza systemowych)."""
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except Exception:
        ctx = ssl.create_default_context()
    return urllib.request.urlopen(req, timeout=timeout, context=ctx)


def _is_trusted_https_url(url, allowed_hosts):
    """True tylko dla https:// i hosta równego (lub będącego subdomeną) jednemu z allowed_hosts."""
    try:
        parsed = urllib.parse.urlsplit(url or "")
    except ValueError:
        return False
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not host:
        return False
    return any(host == h or host.endswith("." + h) for h in allowed_hosts)


def version_key(ver):
    """Klucz porównania wersji zgodny z numeracją projektu (1.7 < 1.71 < 1.8 < 2.0).

    Drugi człon jest traktowany jak część dziesiętna (8 == 80 > 71), kolejne jako liczby całkowite.
    """
    parts = re.findall(r"\d+", str(ver or ""))
    if not parts:
        return (0, "")
    minor = parts[1].rstrip("0") if len(parts) > 1 else ""
    return (int(parts[0]), minor) + tuple(int(x) for x in parts[2:])


def clean_epg_text(val, single_line=False):
    """Dekoduje encje HTML (&quot;, &amp;, &#39;, &nbsp; itd.) i znaki sterujące DVB z OpenWebif."""
    if val is None:
        return ""
    s = str(val)
    for _ in range(3):
        unesc = html.unescape(s)
        if unesc == s:
            break
        s = unesc
    s = _HTML_BR_RE.sub("\n", s)
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    s = s.replace("\u008a", "\n").replace("\u0086", "").replace("\u0087", "")
    s = s.replace("\u00a0", " ")
    s = _CTRL_CHARS_RE.sub("", s)
    if single_line:
        return re.sub(r"\s+", " ", s).strip()
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in s.split("\n")]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def clean_epg_event(ev):
    if not isinstance(ev, dict):
        return ev
    for key in ("title", "sname", "genre"):
        if key in ev and ev[key] is not None:
            ev[key] = clean_epg_text(ev[key], single_line=True)
    for key in ("shortdesc", "longdesc"):
        if key in ev and ev[key] is not None:
            ev[key] = clean_epg_text(ev[key], single_line=False)
    return ev


def clean_epg_events(events):
    return [clean_epg_event(ev) for ev in (events or [])]


def is_e2iplayer_sref(sref):
    """Wykrywa wtyczkowy format strumienia E2iPlayer w ServiceReference (bez dekodowania base64)."""
    if not sref:
        return False
    parts = sref.split(":", 10)
    if len(parts) < 11:
        return False
    tail = parts[10]
    if not tail:
        return False
    uri_part = tail.split(":", 1)[0]
    low = uri_part.lower()
    if "e2iplayer%3a//" in low or "e2iplayer://" in low:
        return True
    return "e2iplayer://" in urllib.parse.unquote(uri_part).lower()


def short_sref(sref):
    """Zwraca 10-polowy prefiks DVB ServiceReference (do mapowania EPG dla strumieni z URL)."""
    if not sref:
        return ""
    parts = sref.strip().split(":")
    if len(parts) >= 10:
        return ":".join(parts[:10]) + ":"
    return sref.strip()


def normalize_dvb_sref(sref):
    """Usuwa dopisaną nazwę kanału (#DESCRIPTION) po pustym polu URL '::' dla kanałów DVB/SAT.

    Np. '1:0:19:3B67:12C:13E:820000:0:0:0::Eurosport 1 Poland' -> '1:0:19:3B67:12C:13E:820000:0:0:0:'.
    Nie modyfikuje markerów (1:64:), bukietów (1:7:), streamów IPTV ani E2iPlayer.
    """
    if not sref:
        return ""
    s = str(sref).strip()
    if s.startswith("1:64:") or s.startswith("1:7:"):
        return s
    if is_e2iplayer_sref(s):
        return s
    parts = s.split(":", 11)
    if len(parts) >= 12 and parts[10].strip() == "":
        if all(p and all(c in "0123456789abcdefABCDEF" for c in p) for p in parts[:10]):
            return ":".join(parts[:10]) + ":"
    return s


def clean_services(services):
    for b in (services or []):
        if not isinstance(b, dict):
            continue
        if "servicename" in b and b["servicename"] is not None:
            b["servicename"] = clean_epg_text(b["servicename"], single_line=True)
        for sub in b.get("subservices", []) or []:
            if not isinstance(sub, dict):
                continue
            raw_sref = sub.get("servicereference") or ""
            norm_sref = normalize_dvb_sref(raw_sref)
            if norm_sref != raw_sref:
                sub["servicereference"] = norm_sref
                if not (sub.get("servicename") or "").strip():
                    parts = str(raw_sref).split(":", 11)
                    if len(parts) >= 12 and parts[11].strip():
                        sub["servicename"] = parts[11].strip()
            if "servicename" in sub and sub["servicename"] is not None:
                sub["servicename"] = clean_epg_text(sub["servicename"], single_line=True)
    return services or []


def get_e2i_proxy_port(cfg):
    """Zwraca aktywny port E2iStreamProxy (domyślnie 8099) lub pusty string gdy wyłączony (0)."""
    raw = (cfg or {}).get("e2i_proxy_port", DEFAULT_E2I_PROXY_PORT)
    val = str("" if raw is None else raw).strip()
    if not val or val == "0":
        return ""
    if val.isascii() and val.isdigit() and 1 <= int(val) <= 65535:
        return val
    return ""


def _parse_link_res_score(name_str):
    """Zwraca krotkę (px_area, height, width) z opisu linku (np. '1920x1080', '3840x2160'), albo (-1, -1, -1)."""
    if not name_str:
        return (-1, -1, -1)
    best = None
    for m in re.finditer(r"(\d{3,4})\s*[x×]\s*(\d{3,4})", str(name_str)):
        w = int(m.group(1))
        h = int(m.group(2))
        if h == 1088:
            h = 1080
        elif h == 544:
            h = 540
        cand = (w * h, h, w)
        if best is None or cand > best:
            best = cand
    return best if best is not None else (-1, -1, -1)


def _format_top_res_variant_label(link_name, idx):
    """Tworzy czytelny opis wariantu audio dla najwyższej rozdzielczości (bez obniżania rozdzielczości)."""
    s = clean_epg_text(str(link_name or ""), single_line=True).strip()
    if not s:
        return f"Wariant #{idx}"

    lang_map = {
        "pl": "PL",
        "pol": "PL",
        "polski": "PL",
        "qaa": "ORYG (qaa)",
        "org": "ORYG",
        "qad_desc": "Audiodeskrypcja",
        "pl-x-aux_desc": "Audiodeskrypcja",
        "audiodeskrypcja": "Audiodeskrypcja",
        "en": "EN",
        "eng": "EN",
        "de": "DE",
        "fr": "FR",
    }
    lang_tag = ""
    m_lang = re.match(r"^\[([^\]]+)\]\s*(.*)$", s)
    rest = s
    if m_lang:
        raw_lang = m_lang.group(1).strip()
        lang_tag = lang_map.get(raw_lang.lower(), raw_lang.upper())
        rest = m_lang.group(2).strip()

    low = rest.lower()
    audio_codec = ""
    if "ec-3" in low or "eac3" in low:
        audio_codec = "E-AC3 (DD+)"
    elif "ac-3" in low or "ac3" in low or "a52" in low:
        audio_codec = "AC3"
    elif "mp4a" in low or "aac" in low:
        audio_codec = "AAC"
    elif "opus" in low:
        audio_codec = "OPUS"
    elif "mp3" in low or "mpga" in low:
        audio_codec = "MPEG"

    bitrate_txt = ""
    m_br = re.search(r"\b(?:bitrate:\s*)?(\d{6,9})\b", rest, flags=re.IGNORECASE)
    if m_br:
        bps = int(m_br.group(1))
        if bps >= 1000000:
            bitrate_txt = f"{bps / 1000000.0:.1f} Mbps"
        elif bps >= 1000:
            bitrate_txt = f"{bps // 1000} kbps"

    fps_txt = ""
    m_fps = re.search(r"\b(\d{2,3})\s*fps\b", rest, flags=re.IGNORECASE)
    if m_fps:
        fps_txt = f"{m_fps.group(1)} fps"

    parts = [p for p in (lang_tag, audio_codec, bitrate_txt, fps_txt) if p]
    if len(parts) >= 2:
        return "  •  ".join(parts)

    cleaned = re.sub(r"\b\d{3,4}\s*[x×]\s*\d{3,4}\b", "", s)
    cleaned = re.sub(r"\b(?:res|bitrate):\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s{2,}", " ", cleaned).strip(" -|•")
    return cleaned if cleaned else s


def extract_top_res_audio_variants(links):
    """Filtruje listę linków z /resolve do wariantów mających najwyższą rozdzielczość wideo.

    Zwraca None, jeśli wariantów jest mniej niż 2 (np. tylko 1 strumień najwyższej rozdzielczości).
    Każdy element to słownik: {'idx': int, 'label': str, 'raw_name': str, 'res_text': str}.
    """
    if not isinstance(links, list) or len(links) < 2:
        return None

    parsed = []
    for pos, it in enumerate(links):
        if not isinstance(it, dict):
            continue
        if str(it.get("needsResolve", "0")) != "0":
            continue
        raw_idx = it.get("idx", pos)
        try:
            idx = int(raw_idx)
        except Exception:
            idx = pos
        raw_name = str(it.get("name") or "")
        score = _parse_link_res_score(raw_name)
        parsed.append((score, idx, raw_name))

    if len(parsed) < 2:
        return None

    top_score = max(p[0] for p in parsed)
    if top_score[0] <= 0:
        return None

    top_variants = [p for p in parsed if p[0] == top_score]
    if len(top_variants) < 2:
        return None

    res_text = f"{top_score[2]}x{top_score[1]}"
    out = []
    for _, idx, raw_name in top_variants:
        out.append({
            "idx": idx,
            "label": _format_top_res_variant_label(raw_name, idx),
            "raw_name": raw_name,
            "res_text": res_text,
        })
    return out


def parse_e2iplayer_host(sref):
    """Wyciąga nazwę hosta (np. canalplus, tvpvod, max) z zakodowanego payloadu E2iPlayer://."""
    if not sref:
        return ""
    try:
        m = re.search(r"E2iPlayer(?:%3[aA]|:)//([A-Za-z0-9_\-=]+)", sref)
        if not m:
            dec = urllib.parse.unquote(sref)
            m = re.search(r"E2iPlayer://([A-Za-z0-9_\-=]+)", dec)
        if not m:
            return ""
        b64_part = m.group(1)
        pad = "=" * (-len(b64_part) % 4)
        payload = json.loads(base64.urlsafe_b64decode((b64_part + pad).encode("ascii")).decode("utf-8"))
        return str(payload.get("hostName") or payload.get("resolver") or "").strip().lower()
    except Exception:
        return ""


def extract_e2iplayer_name_id(sref):
    """Wyciąga identyfikator sprzed E2iPlayer:// (np. C+Premium.pl -> cpluspremium) na potrzeby pikon."""
    if not sref:
        return ""
    parts = sref.split(":", 10)
    if len(parts) < 11:
        return ""
    uri_part = parts[10].split(":", 1)[0]
    m = re.split(r"E2iPlayer(?:%3[aA]|:)//", uri_part, maxsplit=1)
    if len(m) < 2 or not m[0]:
        return ""
    prefix = m[0].strip()
    if "." in prefix:
        prefix = prefix.rsplit(".", 1)[0]
    prefix = prefix.replace("&", "and").replace("+", "plus")
    return re.sub(r"[^a-zA-Z0-9]+", "", prefix).lower()


def format_e2i_source_tag(sref):
    host = parse_e2iplayer_host(sref)
    if not host:
        return "E2I PROXY"
    lbl = E2I_HOST_LABELS.get(host, host.upper())
    return f"E2I • {lbl}"


def is_valid_ipv4(ip_str):
    parts = (ip_str or "").strip().split(".")
    return len(parts) == 4 and all(p.isascii() and p.isdigit() and 0 <= int(p) <= 255 for p in parts)


def probe_tcp_reachable(ip, port, timeout=1.5):
    """Sprawdza szybko przez TCP, czy host dekodera odpowiada na wskazanym porcie."""
    return measure_tcp_ping_ms(ip, port, timeout=timeout) >= 0


def measure_tcp_ping_ms(ip, port, timeout=1.2):
    """Mierzy czas odpowiedzi TCP (RTT w ms) dekodera Enigma2; zwraca -1 gdy niedostępny."""
    ip_s = (ip or "").strip()
    if not ip_s:
        return -1
    try:
        p_int = int(str(port or "80").strip())
    except Exception:
        p_int = 80
    t0 = time.perf_counter()
    try:
        with socket.create_connection((ip_s, p_int), timeout=timeout):
            elapsed_ms = int(round((time.perf_counter() - t0) * 1000.0))
            return max(1, elapsed_ms)
    except Exception:
        return -1


def probe_e2i_proxy_status(cfg, timeout=2.5, ip_override=None):
    """Sprawdza czy na dekoderze działa aktywny serwis E2iStreamProxy (/status)."""
    ip = (ip_override if ip_override is not None else (cfg or {}).get("ip", "")).strip()
    port = get_e2i_proxy_port(cfg)
    if not ip or not port:
        return False
    try:
        url = f"http://{ip}:{port}/status"
        req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if getattr(resp, "status", 200) != 200:
                return False
            data = json.loads(resp.read().decode("utf-8", "replace"))
            return isinstance(data, dict) and data.get("service") == "E2iStreamProxy"
    except Exception:
        return False


def notify_e2i_proxy_stop(cfg, ip_override=None):
    """Asynchronicznie zwalnia bieżącą sesję tego klienta w E2iStreamProxy (/stop?self=1)."""
    ip = (ip_override if ip_override is not None else (cfg or {}).get("ip", "")).strip()
    port = get_e2i_proxy_port(cfg)
    if not ip or not port:
        return

    def _worker():
        try:
            url = f"http://{ip}:{port}/stop?self=1"
            req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
            with urllib.request.urlopen(req, timeout=2.0):
                pass
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()


def video_engine_label(engine_key):
    for k, lbl in VIDEO_ENGINES:
        if k == engine_key:
            return lbl
    return VIDEO_ENGINES[0][1]


def normalize_video_engine(engine_key):
    ek = str(engine_key or "").strip().lower()
    return ek if any(k == ek for k, _ in VIDEO_ENGINES) else "vlc"


def pig_mode_label(mode_key):
    for k, lbl in PIG_MODES:
        if k == mode_key:
            return lbl
    return PIG_MODES[0][1]


def deinterlace_mode_label(mode_key):
    for k, lbl in DEINTERLACE_MODES:
        if k == mode_key:
            return lbl
    return DEINTERLACE_MODES[0][1]


def normalize_deinterlace_mode(mode_key):
    mk = str(mode_key or "").strip().lower()
    return mk if any(k == mk for k, _ in DEINTERLACE_MODES) else "off"


def is_uhd_4k_channel(channel_name="", sref=""):
    """Wykrywa kanały 4K UHD po nazwie, aby automatycznie ominąć deinterlace i zostawić pełne HW."""
    name = clean_epg_text(channel_name or "", single_line=True)
    if name and _UHD_4K_RE.search(name):
        return True
    return False


def remote_mode_label(mode_key):
    for k, lbl in REMOTE_MODES:
        if k == mode_key:
            return lbl
    return REMOTE_MODES[0][1]


def normalize_long_tv_action(val, default="off"):
    s = str(val or "").strip().lower()
    for k, _ in LONG_OK_ACTIONS:
        if k == s:
            return k
    return default


def long_tv_action_label(key, default="off"):
    nk = normalize_long_tv_action(key, default=default)
    for k, lbl in LONG_OK_ACTIONS:
        if k == nk:
            return lbl
    return LONG_OK_ACTIONS[-1][1]


def normalize_long_vod_action(val, default="off"):
    s = str(val or "").strip().lower()
    for k, _ in LONG_OK_VOD_ACTIONS:
        if k == s:
            return k
    return default


def long_vod_action_label(key, default="off"):
    nk = normalize_long_vod_action(key, default=default)
    for k, lbl in LONG_OK_VOD_ACTIONS:
        if k == nk:
            return lbl
    return LONG_OK_VOD_ACTIONS[-1][1]


def normalize_long_ok_action(val):
    return normalize_long_tv_action(val, default="hud")


def long_ok_action_label(key):
    return long_tv_action_label(key, default="hud")


def normalize_long_ok_vod_action(val):
    return normalize_long_vod_action(val, default="hud")


def long_ok_vod_action_label(key):
    return long_vod_action_label(key, default="hud")


def parse_openwebif_signal(data):
    """Parsuje odpowiedź /api/tunersignal, /api/signal lub /web/signal do (snr_pct, snr_db, agc_pct, ber, tuner_info)."""
    if not isinstance(data, dict):
        return None

    def _get_ci(d, *keys):
        for k in keys:
            if k in d and d[k] is not None:
                return d[k]
        low_map = {str(k).lower(): v for k, v in d.items()}
        for k in keys:
            lk = k.lower()
            if lk in low_map and low_map[lk] is not None:
                return low_map[lk]
        return None

    def _parse_int(val):
        if val is None or isinstance(val, bool):
            return -1
        m = re.search(r"-?\d+", str(val))
        return int(m.group(0)) if m else -1

    in_sb_raw = _get_ci(data, "instandby", "inStandby", "e2instandby")
    in_standby = str(in_sb_raw).strip().lower() in ("true", "1", "yes")

    snr_pct = _parse_int(_get_ci(data, "snr", "e2snr"))
    # OpenATV 6.4 / starsze OpenWebif używają literówki "acg" / "e2acg" zamiast "agc"
    agc_pct = _parse_int(_get_ci(data, "agc", "acg", "e2agc", "e2acg"))
    ber = _parse_int(_get_ci(data, "ber", "e2ber"))

    raw_db = _get_ci(data, "snrdb", "snr_db", "e2snrdb")
    snr_db = ""
    if raw_db is not None:
        s_db = str(raw_db).strip()
        if s_db and s_db.lower() not in ("n/a", "none", "null", "0", "0.0", "0.00", "0 db", "0.0 db", "0.00 db"):
            m_db = re.search(r"(\d+(?:[.,]\d+)?)", s_db)
            if m_db:
                num_s = m_db.group(1).replace(",", ".")
                try:
                    num_f = float(num_s)
                except Exception:
                    num_f = 0.0
                if "%" in s_db:
                    if snr_pct < 0 and num_f > 0.0:
                        snr_pct = int(round(num_f))
                elif num_f > 0.0:
                    snr_db = f"{num_s} dB"

    if snr_pct <= 0 and not snr_db and agc_pct <= 0:
        if in_standby:
            return (-1, "", -1, -1, "Standby")
        return None

    tuner_parts = []
    t_type = clean_epg_text(_get_ci(data, "tunertype", "tuner_type", "e2tunertype") or "", single_line=True)
    t_name = clean_epg_text(_get_ci(data, "tunername", "tuner_name", "e2tunername") or "", single_line=True)
    t_num = _get_ci(data, "tunernumber", "tuner_number", "e2tunernumber")
    if t_name:
        tuner_parts.append(t_name)
    elif t_num is not None and str(t_num).strip() != "":
        tn_s = str(t_num).strip()
        if tn_s.isdigit() and 0 <= int(tn_s) < 26:
            tuner_parts.append(f"Tuner {chr(ord('A') + int(tn_s))}")
        else:
            tuner_parts.append(f"Tuner {tn_s}")
    if t_type and t_type not in (t_name or ""):
        tuner_parts.append(t_type)
    tuner_info = " • ".join(tuner_parts)

    return (snr_pct, snr_db, agc_pct, ber, tuner_info)


def parse_openwebif_signal_xml(xml_text):
    """Parsuje XML z uniwersalnego endpointu /web/signal (OpenATV 6.4, OpenPLi, VTi, OpenBH)."""
    if not xml_text or "<" not in xml_text:
        return None
    data = {}
    for tag in ("e2instandby", "e2snrdb", "e2snr", "e2ber", "e2acg", "e2agc", "e2tunername", "e2tunertype", "e2tunernumber"):
        m = re.search(rf"<{tag}\b[^>]*>(.*?)</{tag}>", xml_text, re.IGNORECASE | re.DOTALL)
        if m:
            val = clean_epg_text(m.group(1), single_line=True)
            if val != "":
                data[tag] = val
    return parse_openwebif_signal(data) if data else None


def _format_lamedb_transponder(tp_type, raw_params):
    """Formatuje parametry transpondera z lamedb/lamedb5 do czytelnego opisu (DVB-S2 / 13.0E / 11449 H 27500 5/6 ...)."""
    p = [x.strip() for x in (raw_params or "").split(":")]
    if tp_type == "s" and len(p) >= 5:
        try:
            freq_khz = int(p[0])
            sr_sym = int(p[1])
            freq_mhz = int(round(freq_khz / 1000.0)) if freq_khz > 100000 else freq_khz
            sr_ksym = int(round(sr_sym / 1000.0)) if sr_sym > 100000 else sr_sym
        except Exception:
            return ""
        pol_map = {"0": "H", "1": "V", "2": "L", "3": "R"}
        fec_map = {
            "0": "Auto", "1": "1/2", "2": "2/3", "3": "3/4", "4": "5/6",
            "5": "7/8", "6": "8/9", "7": "3/5", "8": "4/5", "9": "9/10", "10": "6/7", "15": "None",
        }
        mod_map = {"0": "Auto", "1": "QPSK", "2": "8PSK", "3": "QAM16", "4": "16APSK", "5": "32APSK"}
        roll_map = {"0": "0.35", "1": "0.25", "2": "0.20", "3": "Auto"}

        pol = pol_map.get(p[2], "")
        fec = fec_map.get(p[3], "")
        orb_str = ""
        try:
            orb = int(p[4])
            if orb > 1800:
                orb -= 3600
            orb_str = f"{abs(orb) / 10.0:.1f}{'W' if orb < 0 else 'E'}"
        except Exception:
            orb_str = ""

        is_s2 = (len(p) > 7 and p[7] == "1")
        sys_str = "DVB-S2" if is_s2 else "DVB-S"

        tp_tokens = [str(freq_mhz)]
        if pol:
            tp_tokens.append(pol)
        if sr_ksym > 0:
            tp_tokens.append(str(sr_ksym))
        if fec:
            tp_tokens.append(fec)
        if is_s2:
            if len(p) > 8 and p[8] in mod_map:
                tp_tokens.append(mod_map[p[8]])
            if len(p) > 9 and p[9] in roll_map:
                tp_tokens.append(roll_map[p[9]])

        parts = [sys_str]
        if orb_str:
            parts.append(orb_str)
        parts.append(" ".join(tp_tokens))
        return " / ".join(parts)

    if tp_type == "c" and len(p) >= 2:
        try:
            freq_khz = int(p[0])
            sr_sym = int(p[1])
            freq_mhz = int(round(freq_khz / 1000.0)) if freq_khz > 100000 else freq_khz
            sr_ksym = int(round(sr_sym / 1000.0)) if sr_sym > 100000 else sr_sym
        except Exception:
            return ""
        c_mod_map = {"0": "Auto", "1": "QAM16", "2": "QAM32", "3": "QAM64", "4": "QAM128", "5": "QAM256"}
        tokens = [f"{freq_mhz} MHz"]
        if sr_ksym > 0:
            tokens.append(str(sr_ksym))
        if len(p) > 3 and p[3] in c_mod_map:
            tokens.append(c_mod_map[p[3]])
        return "DVB-C / " + " ".join(tokens)

    if tp_type == "t" and len(p) >= 2:
        try:
            freq_raw = int(p[0])
            freq_mhz = int(round(freq_raw / 1000000.0)) if freq_raw > 10000000 else int(round(freq_raw / 1000.0))
        except Exception:
            return ""
        bw_map = {"0": "8MHz", "1": "7MHz", "2": "6MHz", "3": "Auto", "4": "5MHz", "5": "1.7MHz", "6": "10MHz"}
        sys_str = "DVB-T2" if (len(p) > 10 and p[10] == "1") else "DVB-T"
        bw = bw_map.get(p[1], "")
        return f"{sys_str} / {freq_mhz} MHz" + (f" {bw}" if bw else "")

    return ""


def parse_lamedb_text(text):
    """Parsuje /etc/enigma2/lamedb (v4) lub lamedb5 (v5) do słowników transponderów i serwisów."""
    transponders = {}
    services = {}
    if not text:
        return {"transponders": transponders, "services": services, "has_caid_data": False}

    lines = text.splitlines()
    if not lines:
        return {"transponders": transponders, "services": services, "has_caid_data": False}

    is_v5 = "/5/" in lines[0]

    def _parse_flags_str(flags_line):
        provider = ""
        caids = []
        for tok in (flags_line or "").split(","):
            tok = tok.strip()
            if tok.startswith("p:") and not provider:
                provider = clean_epg_text(tok[2:], single_line=True)
            elif tok.startswith("C:"):
                raw_c = tok[2:].strip().upper()
                if raw_c and all(ch in "0123456789ABCDEF" for ch in raw_c):
                    c4 = raw_c.zfill(4)[-4:]
                    if c4 not in caids:
                        caids.append(c4)
        return provider, caids

    if is_v5:
        for ln in lines[1:]:
            s = ln.strip()
            if s.startswith("t:"):
                if "," not in s:
                    continue
                left, right = s[2:].split(",", 1)
                lp = left.split(":")
                if len(lp) >= 3 and ":" in right:
                    try:
                        tp_key = (int(lp[0], 16), int(lp[1], 16), int(lp[2], 16))
                        tp_type, tp_params = right.split(":", 1)
                        tp_str = _format_lamedb_transponder(tp_type.strip().lower(), tp_params)
                        if tp_str:
                            transponders[tp_key] = tp_str
                    except Exception:
                        continue
            elif s.startswith("s:"):
                m = re.match(r'^s:([^,]+),"(?:[^"\\]|\\.)*"(?:,(.*))?$', s)
                if not m:
                    continue
                hdr_parts = m.group(1).split(":")
                if len(hdr_parts) >= 4:
                    try:
                        svc_key = (
                            int(hdr_parts[0], 16),
                            int(hdr_parts[1], 16),
                            int(hdr_parts[2], 16),
                            int(hdr_parts[3], 16),
                        )
                        prov, caids = _parse_flags_str(m.group(2) or "")
                        services[svc_key] = {"provider": prov, "caids": caids}
                    except Exception:
                        continue
        caid_cnt = sum(1 for v in services.values() if v.get("caids"))
        return {"transponders": transponders, "services": services, "has_caid_data": caid_cnt >= 5}

    # Format klasyczny lamedb v4
    section = ""
    i = 0
    n = len(lines)
    while i < n:
        ln = lines[i].strip()
        if ln == "transponders":
            section = "tp"
            i += 1
            continue
        if ln == "services":
            section = "svc"
            i += 1
            continue
        if ln == "end":
            section = ""
            i += 1
            continue

        if section == "tp":
            if ":" in ln and i + 1 < n:
                hp = ln.split(":")
                if len(hp) >= 3:
                    try:
                        tp_key = (int(hp[0], 16), int(hp[1], 16), int(hp[2], 16))
                        data_ln = lines[i + 1].strip()
                        if len(data_ln) >= 3 and data_ln[1] == " ":
                            tp_str = _format_lamedb_transponder(data_ln[0].lower(), data_ln[2:])
                            if tp_str:
                                transponders[tp_key] = tp_str
                    except Exception:
                        pass
                i += 2
                while i < n and lines[i].strip() != "/":
                    i += 1
                i += 1
                continue
        elif section == "svc":
            if ":" in ln and i + 2 < n:
                hp = ln.split(":")
                if len(hp) >= 4:
                    try:
                        svc_key = (int(hp[0], 16), int(hp[1], 16), int(hp[2], 16), int(hp[3], 16))
                        prov, caids = _parse_flags_str(lines[i + 2].strip())
                        services[svc_key] = {"provider": prov, "caids": caids}
                    except Exception:
                        pass
                i += 3
                continue
        i += 1

    caid_cnt = sum(1 for v in services.values() if v.get("caids"))
    return {"transponders": transponders, "services": services, "has_caid_data": caid_cnt >= 5}


def parse_dvb_sref_ids(sref):
    """Wyciąga (sid, ns, tsid, onid) jako liczby całkowite z referencji DVB (np. 1:0:19:3DC0:44C:13E:820000:0:0:0:)."""
    if not sref:
        return None
    parts = normalize_dvb_sref(sref).split(":")
    if len(parts) < 7:
        return None
    try:
        sid = int(parts[3], 16)
        tsid = int(parts[4], 16)
        onid = int(parts[5], 16)
        ns = int(parts[6], 16)
        return (sid, ns, tsid, onid)
    except Exception:
        return None


def lookup_channel_tech_from_lamedb(db, sref):
    """Zwraca (tech_str, caids_list, svc_found) dla kanału DVB na podstawie zbuforowanego lamedb."""
    if not db or not sref:
        return "", [], False
    ids = parse_dvb_sref_ids(sref)
    if not ids:
        return "", [], False
    sid, ns, tsid, onid = ids
    tp_str = (db.get("transponders") or {}).get((ns, tsid, onid), "")
    services_map = db.get("services") or {}
    svc = services_map.get((sid, ns, tsid, onid))
    svc_found = svc is not None
    if svc is None:
        svc = {}
    prov = svc.get("provider", "")
    caids = list(svc.get("caids") or [])
    if prov and tp_str:
        return f"{prov} / {tp_str}", caids, svc_found
    return tp_str or prov, caids, svc_found


def parse_pmt_from_ts_bytes(buf, target_sid=None):
    """Parsuje tablice PAT + PMT z surowego strumienia MPEG-TS -> {'is_fta', 'pairs', 'caids'} lub None."""
    if not buf or len(buf) < 188:
        return None
    pmt_pids = {}
    target_pmt_pid = None
    pat_buf, pat_len = bytearray(), 0
    pmt_buf, pmt_len, active_pmt_pid = bytearray(), 0, None

    p = buf.find(b"\x47")
    limit = len(buf) - 188
    while 0 <= p <= limit:
        if buf[p] != 0x47:
            p = buf.find(b"\x47", p + 1)
            continue
        if p + 376 <= len(buf) and buf[p + 188] != 0x47:
            p = buf.find(b"\x47", p + 1)
            continue
        pkt = buf[p:p + 188]
        p += 188
        pid = ((pkt[1] & 0x1F) << 8) | pkt[2]
        pusi = bool(pkt[1] & 0x40)
        afc = (pkt[3] >> 4) & 3
        if not (afc & 1):
            continue
        o = 4 + (1 + pkt[4] if (afc & 2) else 0)
        if o >= 188:
            continue
        pay = pkt[o:]

        if pid == 0 and not pmt_pids:
            if pusi and pay:
                s = pay[1 + pay[0]:]
                if len(s) >= 3 and s[0] == 0x00:
                    pat_len = 3 + (((s[1] & 0x0F) << 8) | s[2])
                    if 12 <= pat_len <= 4096:
                        pat_buf = bytearray(s[:pat_len])
            elif pat_len and len(pat_buf) < pat_len:
                pat_buf.extend(pay[:pat_len - len(pat_buf)])
            if pat_len and len(pat_buf) >= pat_len:
                sec = bytes(pat_buf[:pat_len])
                for i in range(8, len(sec) - 4, 4):
                    prog = (sec[i] << 8) | sec[i + 1]
                    ppid = ((sec[i + 2] & 0x1F) << 8) | sec[i + 3]
                    if prog and ppid:
                        pmt_pids[ppid] = prog
                        if target_sid is not None and prog == target_sid:
                            target_pmt_pid = ppid
                if target_pmt_pid is None and len(pmt_pids) == 1:
                    target_pmt_pid = next(iter(pmt_pids))
                pat_buf, pat_len = bytearray(), 0
            continue

        if not pmt_pids:
            continue
        if target_pmt_pid is not None:
            if pid != target_pmt_pid:
                continue
        elif pid not in pmt_pids:
            continue

        if pusi and pay:
            s = pay[1 + pay[0]:]
            if len(s) >= 3 and s[0] == 0x02:
                pmt_len = 3 + (((s[1] & 0x0F) << 8) | s[2])
                if 16 <= pmt_len <= 4096:
                    pmt_buf = bytearray(s[:pmt_len])
                    active_pmt_pid = pid
        elif pmt_len and pid == active_pmt_pid and len(pmt_buf) < pmt_len:
            pmt_buf.extend(pay[:pmt_len - len(pmt_buf)])

        if pmt_len and len(pmt_buf) >= pmt_len:
            s = bytes(pmt_buf[:pmt_len])
            pil = ((s[10] & 0x0F) << 8) | s[11]
            sec_end = len(s) - 4
            if 12 + pil > sec_end:
                pmt_buf, pmt_len, active_pmt_pid = bytearray(), 0, None
                continue
            pairs = []
            seen = set()

            def _scan_ca(data):
                j = 0
                dn = len(data)
                while j + 2 <= dn:
                    tag, dlen = data[j], data[j + 1]
                    if j + 2 + dlen > dn:
                        break
                    if tag == 0x09 and dlen >= 4:
                        caid = f"{(data[j + 2] << 8) | data[j + 3]:04X}"
                        ecmpid = ((data[j + 4] & 0x1F) << 8) | data[j + 5]
                        pair = (caid, ecmpid)
                        if pair not in seen:
                            seen.add(pair)
                            pairs.append(pair)
                    j += 2 + dlen

            _scan_ca(s[12:12 + pil])
            i = 12 + pil
            while i + 5 <= sec_end:
                el = ((s[i + 3] & 0x0F) << 8) | s[i + 4]
                _scan_ca(s[i + 5:min(sec_end, i + 5 + el)])
                i += 5 + el

            pairs.sort()
            caids = []
            for c, _ep in pairs:
                if c not in caids:
                    caids.append(c)
            return {"is_fta": len(pairs) == 0, "pairs": pairs, "caids": caids}

    return None


def parse_pmt_info_string(raw_str):
    """Parsuje wynik TvExoController.getStreamPmtInfo() ('FTA' lub '0500:020F,0B01:020E') -> słownik PMT."""
    s = (raw_str or "").strip().upper()
    if not s:
        return None
    if s == "FTA":
        return {"is_fta": True, "pairs": [], "caids": []}
    pairs = []
    caids = []
    for tok in s.split(","):
        tok = tok.strip()
        if ":" not in tok:
            continue
        c_hex, p_hex = tok.split(":", 1)
        try:
            caid = c_hex.strip().zfill(4)[-4:]
            ecmpid = int(p_hex.strip(), 16)
            pairs.append((caid, ecmpid))
            if caid not in caids:
                caids.append(caid)
        except Exception:
            continue
    if not pairs:
        return None
    return {"is_fta": False, "pairs": pairs, "caids": caids}


def parse_ecm_info_text(text):
    """Parsuje /tmp/ecm*.info (OSCam / NCam / CCcam) -> {'caid', 'ecm_pid', 'ecm_time', 'srvid', 'fta'}."""
    if not text or not text.strip():
        return None
    low = text.lower()
    if re.search(r"\b(?:source|system)\s*[:=]\s*fta\b", low):
        return {"caid": "", "ecm_pid": None, "ecm_time": "", "srvid": None, "fta": True}

    caid = ""
    m_ca = re.search(r"(?i)\bcaid\s*[:=]\s*(?:0x)?([0-9a-fA-F]{1,4})\b", text)
    if not m_ca:
        m_ca = re.search(r"(?i)\b([0-9a-fA-F]{4}):[0-9a-fA-F]{6}\b", text)
    if m_ca:
        caid = m_ca.group(1).upper().zfill(4)

    ecm_pid = None
    m_pid = re.search(r"(?i)\bpid\s*[:=]\s*(?:0x)?([0-9a-fA-F]{1,4})\b", text)
    if m_pid:
        try:
            ecm_pid = int(m_pid.group(1), 16)
        except Exception:
            ecm_pid = None

    ecm_time_str = ""
    m_et = re.search(r"(?i)\becm\s*time\s*[:=]\s*([0-9]+(?:[.,][0-9]+)?)\s*(ms|s|sec)?", text)
    if not m_et:
        m_et = re.search(r"(?i)\b(?:decode|from)\s*[:=].*?\(([0-9]+(?:[.,][0-9]+)?)\s*(ms|s)\)", text)
    if m_et:
        try:
            val = float(m_et.group(1).replace(",", "."))
            unit = (m_et.group(2) or "").lower()
            if unit == "ms" or (not unit and val >= 10.0):
                sec = val / 1000.0
            else:
                sec = val
            if sec > 0.0:
                ecm_time_str = f"{sec:.3f}s" if sec < 10.0 else f"{sec:.2f}s"
        except Exception:
            ecm_time_str = ""

    srvid = None
    m_sid = re.search(r"(?i)\b(?:srvid|sid)\s*[:=]\s*(?:0x)?([0-9a-fA-F]{1,4})\b", text)
    if m_sid:
        try:
            srvid = int(m_sid.group(1), 16)
        except Exception:
            srvid = None

    if not caid and not ecm_time_str:
        return None
    return {"caid": caid, "ecm_pid": ecm_pid, "ecm_time": ecm_time_str, "srvid": srvid, "fta": False}


def format_ca_hud_tag(caid="", ecm_time_str="", is_fta=False):
    if is_fta:
        return "| FTA |"
    if caid and ecm_time_str:
        return f"| CA: {caid} ({ecm_time_str}) |"
    if caid:
        return f"| CA: {caid} |"
    return ""


def android_kc_to_key_id(kc):
    if kc in ANDROID_KC_TO_KEY_ID:
        return ANDROID_KC_TO_KEY_ID[kc]
    return f"ANDROID_{int(kc)}" if kc is not None and int(kc) > 0 else ""


def kivy_key_to_key_id(nkey):
    if nkey in KIVY_KEY_TO_KEY_ID:
        return KIVY_KEY_TO_KEY_ID[nkey]
    if nkey is not None and 32 < int(nkey) < 127:
        return f"CHAR_{chr(int(nkey)).upper()}"
    return f"KEY_{int(nkey)}" if nkey is not None and int(nkey) > 0 else ""


def key_id_to_label(key_id):
    if not key_id:
        return "(brak)"
    if key_id in KEY_ID_LABELS:
        return KEY_ID_LABELS[key_id]
    if key_id.startswith("ANDROID_"):
        return f"PILOT #{key_id[8:]}"
    if key_id.startswith("CHAR_"):
        return key_id[5:]
    if key_id.startswith("KEY_"):
        return f"KLAWISZ #{key_id[4:]}"
    return str(key_id)


def normalize_custom_keymap(raw_map, base_preset="android"):
    base = DEFAULT_CUSTOM_KEYMAP_ENIGMA2 if base_preset == "enigma2" else DEFAULT_CUSTOM_KEYMAP_ANDROID
    out = dict(base)
    if isinstance(raw_map, dict):
        for aid in CUSTOM_ACTION_META:
            if aid in raw_map:
                val = raw_map.get(aid)
                out[aid] = str(val).strip() if val else ""
        # Bezpieczna auto-migracja ze starego układu bazowego Android (v3.3 przed dodaniem sekcji NAS/VOD):
        # przywraca 1:1 obsługę LEWO (Bukiety/Menu) i PRAWO (Strona +) na Liście kanałów bez ruszania bazy Enigma2.
        has_vod_keys = any(k.startswith("vod_") for k in raw_map)
        if not has_vod_keys:
            list_vals = {
                out.get(aid, "")
                for aid, meta in CUSTOM_ACTION_META.items()
                if meta["group"] == "list"
            }
            if (
                out.get("list_bouquets") == "RED"
                and out.get("list_channels", "") == ""
                and "LEFT" not in list_vals
            ):
                out["list_bouquets"] = "LEFT"
            if (
                out.get("list_page_down") == "CH_DOWN"
                and "RIGHT" not in list_vals
            ):
                out["list_page_down"] = "RIGHT"
    return out


def extract_custom_android_keycodes(keymap):
    """Zwraca listę niestandardowych kodów Android (CSV) do zarejestrowania w PythonActivity."""
    codes = []
    for kid in (keymap or {}).values():
        if isinstance(kid, str) and kid.startswith("ANDROID_"):
            num = kid[8:]
            if num.isascii() and num.isdigit():
                codes.append(num)
    return ",".join(sorted(set(codes)))


def is_valid_port(port_str):
    p = (port_str or "").strip()
    return p.isascii() and p.isdigit() and 1 <= int(p) <= 65535


def get_decoder_profile(cfg, use_backup=False):
    """Zwraca parametry połączenia (IP, porty, login/hasło, autoryzacja strumienia) dla dekodera podstawowego lub zapasowego."""
    cfg = cfg or {}
    if use_backup:
        return {
            "is_backup": True,
            "ip": (cfg.get("backup_ip") or "").strip(),
            "web_port": (str(cfg.get("backup_web_port", "") or "").strip()) or "80",
            "stream_port": (str(cfg.get("backup_stream_port", "") or "").strip()) or "8001",
            "username": (cfg.get("backup_username", "") or "").strip(),
            "password": cfg.get("backup_password", "") or "",
            "stream_auth": bool(cfg.get("backup_stream_auth", False)),
        }
    return {
        "is_backup": False,
        "ip": (cfg.get("ip") or "").strip(),
        "web_port": (str(cfg.get("web_port", "") or "").strip()) or "80",
        "stream_port": (str(cfg.get("stream_port", "") or "").strip()) or "8001",
        "username": (cfg.get("username", "") or "").strip(),
        "password": cfg.get("password", "") or "",
        "stream_auth": bool(cfg.get("stream_auth", False)),
    }


def get_ordered_webif_profiles(cfg, prefer_backup=False):
    """Zwraca uporządkowaną listę profili OpenWebif (podstawowy + opcjonalny zapasowy) do próby połączenia."""
    primary = get_decoder_profile(cfg, use_backup=False)
    backup = get_decoder_profile(cfg, use_backup=True)
    has_backup = bool(backup["ip"] and backup["ip"] != primary["ip"])
    if not has_backup:
        return [primary] if primary["ip"] else []
    if prefer_backup:
        return [backup, primary] if primary["ip"] else [backup]
    return [primary, backup] if primary["ip"] else [backup]


def build_auth_headers(username="", password=""):
    headers = {"User-Agent": "EnigmaTV-Python"}
    u = (username or "").strip()
    p = password or ""
    if u or p:
        token = base64.b64encode(f"{u}:{p}".encode("utf-8")).decode("ascii")
        headers["Authorization"] = f"Basic {token}"
    return headers


def make_webif_request(url, cfg=None, username=None, password=None, profile=None):
    if profile is not None:
        username = profile.get("username", "")
        password = profile.get("password", "")
    elif username is None and password is None and cfg is not None:
        username = cfg.get("username", "")
        password = cfg.get("password", "")
    return urllib.request.Request(url, headers=build_auth_headers(username or "", password or ""))


# === PALETA KOLORÓW ENIGMA2 DARK SKIN ===
C_BLACK = (0.015, 0.018, 0.025, 1)
C_PANEL = (0.025, 0.030, 0.042, 1)
C_BORDER = (0.28, 0.31, 0.36, 0.75)
C_BORDER_SUB = (0.18, 0.21, 0.26, 0.7)
C_CYAN = (0.40, 0.78, 0.96, 1)
C_MINT = (0.34, 0.80, 0.62, 1)
C_WHITE = (0.95, 0.96, 0.98, 1)
C_GRAY = (0.72, 0.76, 0.81, 1)
C_MUTED = (0.48, 0.52, 0.58, 1)
C_SEL_BG = (0.12, 0.14, 0.18, 0.95)
C_FOCUS_BG = (0.12, 0.34, 0.54, 0.98)
C_ERROR = (0.95, 0.35, 0.35, 1)
C_KEY_RED = (0.94, 0.22, 0.24, 1)
C_KEY_RED_DIM = (0.94, 0.22, 0.24, 0.14)
C_KEY_RED_RING = (0.94, 0.22, 0.24, 0.52)
C_KEY_GREEN = (0.24, 0.88, 0.48, 1)
C_KEY_GREEN_DIM = (0.24, 0.88, 0.48, 0.14)
C_KEY_GREEN_RING = (0.24, 0.88, 0.48, 0.52)

PL_DAYS = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]
PL_MONTHS = [
    "", "stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca",
    "lipca", "sierpnia", "września", "października", "listopada", "grudnia",
]
PL_MONTHS_SHORT = ["", "sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]

_RAINBOW_TEX = None


def get_rainbow_texture():
    global _RAINBOW_TEX
    if _RAINBOW_TEX is not None:
        return _RAINBOW_TEX
    stops = [
        (0.00, (145, 70, 255)), (0.25, (40, 140, 255)), (0.50, (35, 220, 235)),
        (0.72, (95, 230, 95)), (0.88, (250, 225, 45)), (1.00, (255, 125, 35)),
    ]
    buf = bytearray()
    for i in range(64):
        t = i / 63.0
        r, g, b = stops[-1][1]
        for s in range(len(stops) - 1):
            t0, c0 = stops[s]
            t1, c1 = stops[s + 1]
            if t0 <= t <= t1:
                f = (t - t0) / (t1 - t0) if t1 > t0 else 0
                r = int(c0[0] + (c1[0] - c0[0]) * f)
                g = int(c0[1] + (c1[1] - c0[1]) * f)
                b = int(c0[2] + (c1[2] - c0[2]) * f)
                break
        buf.extend((r, g, b, 255))
    tex = Texture.create(size=(64, 1), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.wrap = "clamp_to_edge"
    _RAINBOW_TEX = tex
    return tex


def make_label(text="", font_size=15, color=C_WHITE, halign="left", valign="middle",
               bold=False, markup=False, shorten=True, **kwargs):
    lbl = Label(
        text=text, font_size=sp(font_size), color=color, halign=halign, valign=valign,
        bold=bold, markup=markup, shorten=shorten, shorten_from="right", **kwargs
    )
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
    return lbl


def fmt_epg_date_short(ts):
    if not ts:
        return ""
    dt = datetime.datetime.fromtimestamp(ts)
    return f"{dt.day} {PL_MONTHS_SHORT[dt.month]}"


def fmt_epg_time(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%H:%M") if ts else "--:--"


def normalize_remote_key(key, scancode):
    """Normalizuje kody klawiszy pilota Android TV (SDL2 / Mi Box) oraz klawiatury PC."""
    if key in (273, 19) or scancode == 82:
        return 273
    if key in (274, 20) or scancode == 81:
        return 274
    if key in (276, 21) or scancode == 80:
        return 276
    if key in (275, 22) or scancode == 79:
        return 275
    if key in (13, 271, 23, 1073741943) or scancode in (40, 88, 119):
        return 13
    if key in (27, 4, 1073742094) or scancode in (41, 270):
        return 27
    if key in (319, 1073741942) or scancode == 118:
        return ord("m")
    if key in (280,) or scancode == 75:
        return 280
    if key in (281,) or scancode == 78:
        return 281
    return key


# =============================================================================
# WARSTWA ODTWARZANIA WIDEO: Android (natywny LibVLC HW) / Windows (VLC)
# =============================================================================
class DesktopVLCBackend:
    """Na Windows/Linux uruchamia płynny, sprzętowy VLC (okno podglądu PIG lub pełny ekran)."""
    def __init__(self):
        self.current_sref = ""
        self.is_playing = False
        self.is_embedded = False
        self._proc = None
        self._deinterlace_mode = "off"

    @staticmethod
    def _find_vlc():
        return next((p for p in (
            shutil.which("vlc"),
            r"C:\Program Files\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        ) if p and os.path.exists(p)), None)

    def _kill_previous(self):
        if self._proc and self._proc.poll() is None:
            try:
                self._proc.terminate()
            except Exception:
                pass
        self._proc = None

    def get_status(self):
        return ""

    def get_playback_state(self):
        if not self.is_playing:
            return 0
        if self._proc is not None:
            rc = self._proc.poll()
            if rc is not None:
                return -1 if rc != 0 else 0
            return 2
        return 0

    def set_infobar_hint(self, hint_text):
        pass

    def set_video_engine(self, engine):
        pass

    def set_next_stream_config(self, stream_cfg=None):
        pass

    def set_deinterlace_mode(self, mode):
        self._deinterlace_mode = normalize_deinterlace_mode(mode)

    def set_auto_refresh_rate(self, enabled):
        pass

    def set_afr_mode(self, mode):
        pass

    def apply_skin_config(self, skin_json):
        pass

    def toggle_top_hud(self):
        return False

    def get_hud_level(self):
        return 0

    def set_hud_level(self, level):
        pass

    def toggle_hud_mode(self, target_level=0):
        return 0

    def cycle_hud_mode(self):
        return 0

    def update_signal_info(self, snr_pct, snr_db, agc_pct, ber, tuner_info="", channel_tech="", ca_info=""):
        pass

    def clear_signal_info(self):
        pass

    def get_stream_pmt_info(self):
        return ""

    def update_decoder_ping(self, primary_ip, primary_ms, backup_ip="", backup_ms=-2, nas_ip="", nas_ms=-2):
        pass

    def clear_decoder_ping(self):
        pass

    def set_infobar_timeout(self, timeout_sec):
        pass

    def show_quick_zap_bar(self, data, duration=2.8):
        pass

    def hide_quick_zap_bar(self):
        pass

    def set_vod_mode(self, enabled, badge="REC"):
        pass

    def toggle_pause(self):
        return False

    def seek_to_ms(self, pos_ms):
        pass

    def seek_by_ms(self, delta_ms):
        pass

    def get_position_ms(self):
        return 0

    def get_duration_ms(self):
        return 0

    def play_recording_fullscreen(self, url, title, duration_sec=0, start_pos_ms=0, infobar_data=None, vod_badge="REC"):
        vlc = self._find_vlc()
        if not vlc:
            return False, f"Nie znaleziono VLC. URL: {url}"
        self._kill_previous()
        cmd = [vlc, "--fullscreen", "--no-video-title-show"]
        if start_pos_ms and int(start_pos_ms) >= 1000:
            cmd.append(f"--start-time={int(start_pos_ms) // 1000}")
        cmd.append(url)
        self._proc = subprocess.Popen(cmd)
        self.current_sref = ""
        self.is_playing = True
        return True, f"Nagranie VLC: {title}"

    def play_pig(self, url, sref, name, widget=None, stream_cfg=None):
        vlc = self._find_vlc()
        if not vlc:
            return False, f"Zainstaluj VLC lub otwórz ręcznie: {url}"
        self._kill_previous()
        self._proc = subprocess.Popen([
            vlc, "--qt-minimal-view", "--no-video-title-show",
            "--video-on-top", "--width=520", "--height=292", url,
        ])
        self.current_sref = sref
        self.is_playing = True
        return True, f"Podgląd PIG w VLC: {name}"

    def play_fullscreen(self, url, sref, name, infobar_data=None, show_quick_zap=False, stream_cfg=None):
        vlc = self._find_vlc()
        if not vlc:
            return False, f"Nie znaleziono VLC. URL: {url}"
        self._kill_previous()
        cmd = [vlc, "--fullscreen", "--no-video-title-show"]
        if self._deinterlace_mode != "off" and not is_uhd_4k_channel(name, sref):
            cmd.extend(["--deinterlace=1", f"--deinterlace-mode={self._deinterlace_mode}"])
        cmd.append(url)
        self._proc = subprocess.Popen(cmd)
        self.current_sref = sref
        self.is_playing = True
        return True, f"Pełny ekran VLC: {name}"

    def sync_pig_widget(self, widget):
        pass

    def show_infobar_rich(self, data, duration=6.0):
        pass

    def update_infobar_picon(self, path):
        pass

    def show_toast(self, title, subtitle, duration=2.0):
        pass

    def toggle_infobar(self):
        pass

    def is_track_menu_open(self):
        return False

    def open_track_menu(self, tab=0):
        pass

    def open_custom_audio_menu(self, title_text, variants, current_idx):
        return False

    def poll_custom_audio_choice(self):
        return -1

    def close_track_menu(self):
        pass

    def move_track_menu(self, delta):
        pass

    def toggle_track_tab(self, delta=1):
        pass

    def confirm_track_menu(self):
        pass

    def toggle_mute(self):
        return False

    def change_volume(self, delta):
        return 100

    def hide(self):
        pass

    def stop(self):
        self._kill_previous()
        self.is_playing = False
        self.current_sref = ""


class AndroidLibVLCBackend:
    """Na Android TV: natywny LibVLC (TvVlcController) lub AndroidX Media3/ExoPlayer (TvExoController) + Infobar Enigma2."""
    def __init__(self):
        self.current_sref = ""
        self.is_playing = False
        self.is_embedded = False
        self._initialized = False
        self._use_intent = False
        self._muted = False
        self._volume = 100
        self._ctrl = None
        self._vlc_ctrl = None
        self._exo_ctrl = None
        self._video_engine = "vlc"
        self._infobar_hint = ""
        self._deinterlace_mode = "off"
        self._afr_mode = "auto"
        self._auto_refresh_rate = True
        self._infobar_timeout_sec = 6.0
        self._skin_json = ""

    def _apply_ctrl_settings(self, ctrl):
        if not ctrl:
            return
        if self._infobar_hint:
            try:
                ctrl.setInfobarHint(self._infobar_hint)
            except Exception:
                pass
        try:
            ctrl.setDeinterlaceMode(self._deinterlace_mode)
        except Exception:
            pass
        try:
            ctrl.setAfrMode(self._afr_mode)
        except Exception:
            try:
                ctrl.setAutoRefreshRate(self._afr_mode != "off")
            except Exception:
                pass
        if self._skin_json:
            try:
                ctrl.applySkinConfig(self._skin_json)
            except Exception:
                pass
        if self._video_engine in ("exo_hw", "exo_tunneled"):
            try:
                ctrl.setTunnelingMode(self._video_engine == "exo_tunneled")
            except Exception:
                pass

    def _load_controller_for_engine(self, engine):
        from jnius import autoclass
        if engine in ("exo_hw", "exo_tunneled"):
            if self._exo_ctrl is None:
                self._exo_ctrl = autoclass("org.kivy.android.TvExoController")
            return self._exo_ctrl
        if self._vlc_ctrl is None:
            self._vlc_ctrl = autoclass("org.kivy.android.TvVlcController")
        return self._vlc_ctrl

    def _ensure_init(self):
        if self._initialized and self._ctrl is not None:
            return not self._use_intent
        self._initialized = True
        try:
            self._ctrl = self._load_controller_for_engine(self._video_engine)
            self._use_intent = False
            self.is_embedded = True
            self._apply_ctrl_settings(self._ctrl)
            return True
        except Exception:
            if self._video_engine != "vlc":
                try:
                    self._video_engine = "vlc"
                    self._ctrl = self._load_controller_for_engine("vlc")
                    self._use_intent = False
                    self.is_embedded = True
                    self._apply_ctrl_settings(self._ctrl)
                    return True
                except Exception:
                    pass
            self._use_intent = True
            self.is_embedded = False
            return False

    def set_video_engine(self, engine):
        new_eng = normalize_video_engine(engine)
        old_eng = self._video_engine
        self._video_engine = new_eng
        if new_eng == old_eng:
            if self.is_embedded and self._ctrl and new_eng in ("exo_hw", "exo_tunneled"):
                try:
                    self._ctrl.setTunnelingMode(new_eng == "exo_tunneled")
                except Exception:
                    pass
            return

        old_family = "exo" if old_eng in ("exo_hw", "exo_tunneled") else "vlc"
        new_family = "exo" if new_eng in ("exo_hw", "exo_tunneled") else "vlc"

        if old_family != new_family:
            if self._ctrl is not None:
                try:
                    self._ctrl.stopAndRelease()
                except Exception:
                    pass
            self.is_playing = False
            self.current_sref = ""
            if self._initialized:
                try:
                    self._ctrl = self._load_controller_for_engine(new_eng)
                    self._use_intent = False
                    self.is_embedded = True
                    self._apply_ctrl_settings(self._ctrl)
                except Exception:
                    self._ctrl = None
                    self._initialized = False
        else:
            if self.is_embedded and self._ctrl:
                self._apply_ctrl_settings(self._ctrl)

    @staticmethod
    def _open_intent(url):
        from jnius import autoclass
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Intent = autoclass("android.content.Intent")
        Uri = autoclass("android.net.Uri")
        intent = Intent(Intent.ACTION_VIEW)
        intent.setDataAndType(Uri.parse(url), "video/*")
        PythonActivity.mActivity.startActivity(intent)

    @staticmethod
    def _widget_norm_bounds(widget):
        ww = max(1.0, float(Window.width))
        wh = max(1.0, float(Window.height))
        if not widget:
            return 0.02, 0.14, 0.33, 0.34
        x, y = widget.to_window(*widget.pos)
        w, h = widget.size
        if w < 10 or h < 10:
            return 0.02, 0.14, 0.33, 0.34
        pad = float(dp(3))
        fx = max(0.0, (x + pad) / ww)
        fy = max(0.0, (wh - (y + h) + pad) / wh)
        fw = max(0.05, (w - pad * 2.0) / ww)
        fh = max(0.05, (h - pad * 2.0) / wh)
        return fx, fy, fw, fh

    def get_status(self):
        if self.is_embedded and self._ctrl:
            try:
                return str(self._ctrl.getStatus() or "")
            except Exception:
                return ""
        return ""

    def get_playback_state(self):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.getPlaybackState())
            except Exception:
                return 0
        return 0

    def set_infobar_hint(self, hint_text):
        if not hint_text:
            return
        self._infobar_hint = str(hint_text)
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setInfobarHint(self._infobar_hint)
            except Exception:
                pass

    def set_next_stream_config(self, stream_cfg=None):
        if self._video_engine not in ("exo_hw", "exo_tunneled"):
            return
        if not self.is_embedded or not self._ctrl:
            return
        cfg = stream_cfg if isinstance(stream_cfg, dict) else {}
        mime = str(cfg.get("mime_type") or "")
        scheme = str(cfg.get("drm_scheme") or "")
        lic_url = str(cfg.get("license_url") or "")
        hdrs = cfg.get("headers")
        hdrs_json = json.dumps(hdrs, ensure_ascii=False) if isinstance(hdrs, dict) and hdrs else ""
        try:
            self._ctrl.setNextStreamConfig(mime, scheme, lic_url, hdrs_json)
        except Exception:
            pass

    def set_deinterlace_mode(self, mode):
        self._deinterlace_mode = normalize_deinterlace_mode(mode)
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setDeinterlaceMode(self._deinterlace_mode)
            except Exception:
                pass

    def set_afr_mode(self, mode):
        self._afr_mode = normalize_afr_mode(mode)
        self._auto_refresh_rate = (self._afr_mode != "off")
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setAfrMode(self._afr_mode)
            except Exception:
                try:
                    self._ctrl.setAutoRefreshRate(self._auto_refresh_rate)
                except Exception:
                    pass

    def set_auto_refresh_rate(self, enabled):
        self.set_afr_mode("auto" if enabled else "off")

    def apply_skin_config(self, skin_json):
        self._skin_json = str(skin_json or "")
        if self.is_embedded and self._ctrl and self._skin_json:
            try:
                self._ctrl.applySkinConfig(self._skin_json)
            except Exception:
                pass

    def toggle_top_hud(self):
        if self.is_embedded and self._ctrl:
            try:
                return bool(self._ctrl.toggleTopHud())
            except Exception:
                return False
        return False

    def get_hud_level(self):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.getHudLevel())
            except Exception:
                return 0
        return 0

    def set_hud_level(self, level):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setHudLevel(int(level))
            except Exception:
                pass

    def toggle_hud_mode(self, target_level=0):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.toggleHudMode(int(target_level)))
            except Exception:
                try:
                    return int(self._ctrl.cycleHudMode())
                except Exception:
                    return 0
        return 0

    def cycle_hud_mode(self):
        return self.toggle_hud_mode(0)

    def update_signal_info(self, snr_pct, snr_db, agc_pct, ber, tuner_info="", channel_tech="", ca_info=""):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.updateSignalInfo(
                    int(snr_pct), str(snr_db or ""), int(agc_pct), int(ber),
                    str(tuner_info or ""), str(channel_tech or ""), str(ca_info or ""),
                )
            except Exception:
                try:
                    self._ctrl.updateSignalInfo(
                        int(snr_pct), str(snr_db or ""), int(agc_pct), int(ber), str(tuner_info or "")
                    )
                except Exception:
                    pass

    def clear_signal_info(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.clearSignalInfo()
            except Exception:
                pass

    def get_stream_pmt_info(self):
        if self.is_embedded and self._ctrl:
            try:
                return str(self._ctrl.getStreamPmtInfo() or "")
            except Exception:
                return ""
        return ""

    def update_decoder_ping(self, primary_ip, primary_ms, backup_ip="", backup_ms=-2, nas_ip="", nas_ms=-2):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.updateDecoderPing(
                    str(primary_ip or ""), int(primary_ms),
                    str(backup_ip or ""), int(backup_ms),
                    str(nas_ip or ""), int(nas_ms),
                )
            except Exception:
                try:
                    self._ctrl.updateDecoderPing(
                        str(primary_ip or ""), int(primary_ms), str(backup_ip or ""), int(backup_ms)
                    )
                except Exception:
                    pass

    def clear_decoder_ping(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.clearDecoderPing()
            except Exception:
                pass

    def set_infobar_timeout(self, timeout_sec):
        try:
            self._infobar_timeout_sec = max(0.0, float(timeout_sec))
        except Exception:
            self._infobar_timeout_sec = 6.0

    def show_quick_zap_bar(self, data, duration=2.8):
        if not self.is_embedded or not self._ctrl or not data:
            return
        try:
            self._ctrl.showQuickZapBar(
                clean_epg_text(data.get("ch_title", ""), single_line=True),
                clean_epg_text(data.get("now_title", ""), single_line=True),
                int(data.get("now_begin", 0) or 0),
                int(data.get("now_dur", 0) or 0),
                str(data.get("picon_path", "")),
                int(duration * 1000),
            )
        except Exception:
            pass

    def hide_quick_zap_bar(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.hideQuickZapBar()
            except Exception:
                pass

    def set_vod_mode(self, enabled, badge="REC"):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setVodMode(bool(enabled))
            except Exception:
                pass
            try:
                self._ctrl.setVodBadge(str(badge or "REC").strip().upper() or "REC")
            except Exception:
                pass

    def toggle_pause(self):
        if self.is_embedded and self._ctrl:
            try:
                return bool(self._ctrl.togglePause())
            except Exception:
                return False
        return False

    def seek_to_ms(self, pos_ms):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.seekToMs(int(max(0, pos_ms)))
            except Exception:
                pass

    def seek_by_ms(self, delta_ms):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.seekByMs(int(delta_ms))
            except Exception:
                pass

    def get_position_ms(self):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.getPositionMs())
            except Exception:
                return 0
        return 0

    def get_duration_ms(self):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.getDurationMs())
            except Exception:
                return 0
        return 0

    def sync_pig_widget(self, widget):
        if not self.is_embedded or not self.is_playing or not self._ctrl or not widget:
            return
        fx, fy, fw, fh = self._widget_norm_bounds(widget)
        try:
            self._ctrl.setBounds(fx, fy, fw, fh, False)
        except Exception:
            pass

    def play_pig(self, url, sref, name, widget=None, stream_cfg=None):
        if not self._ensure_init():
            self._open_intent(url)
            return True, f"Otwarto w zewnętrznym odtwarzaczu: {name}"
        self.set_vod_mode(False)
        self.set_next_stream_config(stream_cfg)
        fx, fy, fw, fh = self._widget_norm_bounds(widget)
        self.current_sref = sref
        self.is_playing = True
        try:
            self._ctrl.playWithOptions(url, fx, fy, fw, fh, False, False)
        except Exception as e:
            return False, f"Błąd startu PIG: {e}"
        if widget:
            Clock.schedule_once(lambda dt: self.sync_pig_widget(widget), 0.12)
        return True, f"PIG: {name} (łączenie...)"

    def play_fullscreen(self, url, sref, name, infobar_data=None, show_quick_zap=False, stream_cfg=None):
        if not self._ensure_init():
            self._open_intent(url)
            return False, f"Otwarto w zewnętrznym odtwarzaczu: {name}"
        self.set_vod_mode(False)
        self.set_next_stream_config(stream_cfg)
        self.current_sref = sref
        self.is_playing = True
        allow_deint = (self._deinterlace_mode != "off") and (not is_uhd_4k_channel(name, sref))
        try:
            self._ctrl.playWithOptions(url, 0.0, 0.0, 1.0, 1.0, True, bool(allow_deint))
        except Exception as e:
            return False, f"Błąd startu Fullscreen: {e}"
        if infobar_data:
            if show_quick_zap:
                self.show_quick_zap_bar(infobar_data, 2.8)
            else:
                self.show_infobar_rich(infobar_data, self._infobar_timeout_sec)
        return True, f"Fullscreen: {name} (łączenie...)"

    def play_recording_fullscreen(self, url, title, duration_sec=0, start_pos_ms=0, infobar_data=None, vod_badge="REC"):
        if not self._ensure_init():
            self._open_intent(url)
            return False, f"Otwarto w zewnętrznym odtwarzaczu: {title}"
        self.current_sref = ""
        self.is_playing = True
        self.set_vod_mode(True, badge=vod_badge)
        self.set_next_stream_config(None)
        allow_deint = (self._deinterlace_mode != "off") and (not is_uhd_4k_channel(title, ""))
        if infobar_data:
            self.show_infobar_rich(infobar_data, self._infobar_timeout_sec)
        try:
            self._ctrl.playWithOptions(url, 0.0, 0.0, 1.0, 1.0, True, bool(allow_deint))
            if start_pos_ms and int(start_pos_ms) >= 1000:
                self._ctrl.seekToMs(int(start_pos_ms))
        except Exception as e:
            self.set_vod_mode(False)
            return False, f"Błąd startu nagrania: {e}"
        return True, f"Nagranie: {title}"

    def show_infobar_rich(self, data, duration=6.0):
        if not self.is_embedded or not self._ctrl or not data:
            return
        try:
            if self._infobar_hint:
                self._ctrl.setInfobarHint(self._infobar_hint)
            self._ctrl.showInfobarRich(
                clean_epg_text(data.get("ch_title", ""), single_line=True),
                str(data.get("now_time", "")),
                clean_epg_text(data.get("now_title", ""), single_line=True),
                int(data.get("now_begin", 0) or 0),
                int(data.get("now_dur", 0) or 0),
                str(data.get("next_time", "")),
                clean_epg_text(data.get("next_title", ""), single_line=True),
                str(data.get("next_dur_text", "")),
                str(data.get("picon_path", "")),
                str(data.get("source_tag", "ENIGMA2")),
                int(duration * 1000),
            )
        except Exception:
            pass

    def update_infobar_picon(self, path):
        if self.is_embedded and self._ctrl and path:
            try:
                self._ctrl.updateInfobarPicon(str(path))
            except Exception:
                pass

    def show_toast(self, title, subtitle, duration=2.0):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.showToast(str(title), str(subtitle), int(duration * 1000))
            except Exception:
                pass

    def toggle_infobar(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.toggleInfobar()
            except Exception:
                pass

    def is_track_menu_open(self):
        if self.is_embedded and self._ctrl:
            try:
                return bool(self._ctrl.isTrackMenuOpen())
            except Exception:
                return False
        return False

    def open_track_menu(self, tab=0):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.openTrackMenu(int(tab))
            except Exception:
                pass

    def open_custom_audio_menu(self, title_text, variants, current_idx):
        if not self.is_embedded or not self._ctrl or not variants:
            return False
        try:
            payload = json.dumps(
                [{"id": int(v.get("idx", 0)), "label": str(v.get("label", ""))} for v in variants],
                ensure_ascii=False,
            )
            self._ctrl.openCustomAudioMenu(str(title_text or "AUDIO I NAPISY"), payload, int(current_idx))
            return True
        except Exception:
            return False

    def poll_custom_audio_choice(self):
        if self.is_embedded and self._ctrl:
            try:
                return int(self._ctrl.pollCustomAudioChoice())
            except Exception:
                return -1
        return -1

    def close_track_menu(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.closeTrackMenu()
            except Exception:
                pass

    def move_track_menu(self, delta):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.moveTrackMenu(int(delta))
            except Exception:
                pass

    def toggle_track_tab(self, delta=1):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.stepTrackTab(int(delta))
            except Exception:
                try:
                    self._ctrl.toggleTrackTab()
                except Exception:
                    pass

    def confirm_track_menu(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.confirmTrackMenu()
            except Exception:
                pass

    def toggle_mute(self):
        self._muted = not self._muted
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.setVolume(0 if self._muted else self._volume)
            except Exception:
                pass
        return self._muted

    def change_volume(self, delta):
        self._volume = max(0, min(100, self._volume + int(delta * 100)))
        if self.is_embedded and self._ctrl and not self._muted:
            try:
                self._ctrl.setVolume(self._volume)
            except Exception:
                pass
        return self._volume

    def hide(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.hide()
            except Exception:
                pass
        self.is_playing = False
        self.current_sref = ""

    def stop(self):
        if self.is_embedded and self._ctrl:
            try:
                self._ctrl.stopAndRelease()
            except Exception:
                pass
        self.is_playing = False
        self.current_sref = ""

    def finish_app(self):
        for c in (self._vlc_ctrl, self._exo_ctrl):
            if c is not None and c is not self._ctrl:
                try:
                    c.stopAndRelease()
                except Exception:
                    pass
        try:
            if self._ctrl is not None:
                self._ctrl.finishApp()
                return
            from jnius import autoclass
            autoclass("org.kivy.android.TvVlcController").finishApp()
            return
        except Exception:
            pass
        self.stop()


# =============================================================================
# KOMPONENTY UI (ENIGMA2 SKIN)
# =============================================================================
class EnigmaFrame(BoxLayout):
    def __init__(self, bg=C_PANEL, border=C_BORDER, radius=10, lw=1.0, **kwargs):
        super().__init__(**kwargs)
        self._r = dp(radius)
        fl = float(lw) <= 0.05
        with self.canvas.before:
            self._bg_col = Color(*bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0, 0, 0, 0) if fl else Color(*border)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=0.01 if fl else lw)
        self.bind(pos=self._redraw, size=self._redraw)

    def apply_theme_style(self, bg=None, border=None, radius=None, lw=None, grad_tex=None):
        if bg is not None:
            self._bg_col.rgba = (1, 1, 1, 1) if grad_tex is not None else bg
        self._bg_rect.texture = grad_tex
        if border is not None:
            self._bd_col.rgba = border
        if radius is not None:
            self._r = dp(radius)
            self._bg_rect.radius = [self._r]
        if lw is not None:
            if float(lw) <= 0.05:
                self._bd_col.rgba = (0, 0, 0, 0)
                self._bd_line.width = 0.01
            else:
                self._bd_line.width = lw
        self._redraw()

    def _redraw(self, *args):
        self._bg_rect.pos, self._bg_rect.size = self.pos, self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)


class RedKeyIcon(Widget):
    """Wektorowa grafika klucza (czerwony = brak proxy, zielony = aktywny E2iStreamProxy)."""
    def __init__(self, glow=False, color=C_KEY_RED, **kwargs):
        super().__init__(**kwargs)
        self._glow = glow
        with self.canvas:
            if glow:
                self._halo_col = Color(color[0], color[1], color[2], 0.14)
                self._halo_fill = Ellipse(pos=self.pos, size=(0, 0))
                self._halo_bd_col = Color(color[0], color[1], color[2], 0.52)
                self._halo_bd = Line(circle=(0, 0, 1), width=dp(1.4))
            else:
                self._halo_col = None
                self._halo_bd_col = None
                self._halo_fill = None
                self._halo_bd = None
            self._key_col = Color(*color)
            self._bow = Line(circle=(0, 0, 1), width=dp(1.3))
            self._shaft = RoundedRectangle(pos=self.pos, size=(0, 0), radius=[dp(2)])
            self._tooth1 = RoundedRectangle(pos=self.pos, size=(0, 0), radius=[dp(1)])
            self._tooth2 = RoundedRectangle(pos=self.pos, size=(0, 0), radius=[dp(1)])
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        w, h = self.width, self.height
        if w < 4 or h < 4:
            if self._halo_fill is not None:
                self._halo_fill.size = (0, 0)
                self._halo_bd.circle = (0, 0, 0.1)
            self._bow.circle = (0, 0, 0.1)
            self._shaft.size = (0, 0)
            self._tooth1.size = (0, 0)
            self._tooth2.size = (0, 0)
            return

        if self._glow:
            dia = min(w, h) * 0.94
            self._halo_fill.pos = (self.center_x - dia / 2.0, self.center_y - dia / 2.0)
            self._halo_fill.size = (dia, dia)
            self._halo_bd.circle = (self.center_x, self.center_y, dia / 2.0)
            avail_w = dia * 0.72
            avail_h = dia * 0.46
        else:
            avail_w = w * 0.92
            avail_h = h * 0.68

        kw = min(avail_w, avail_h * 1.65)
        kh = kw / 1.65
        ox = self.center_x - kw / 2.0
        oy = self.center_y - kh / 2.0

        cx = ox + kw * 0.25
        cy = oy + kh * 0.56
        r_mid = max(dp(2.4), kh * 0.28)
        stroke_half = max(dp(1.1), kh * 0.085)
        self._bow.width = stroke_half
        self._bow.circle = (cx, cy, r_mid)

        sh = max(dp(2.2), stroke_half * 1.95)
        sx = cx + r_mid + stroke_half * 0.30
        ex = ox + kw * 0.96
        sw = max(dp(2.0), ex - sx)
        self._shaft.pos = (sx, cy - sh / 2.0)
        self._shaft.size = (sw, sh)
        self._shaft.radius = [sh / 2.0]

        t1_w = max(dp(2.0), kw * 0.09)
        t1_h = max(dp(3.0), kh * 0.32)
        t1_x = ex - t1_w - kw * 0.04
        t1_y = cy - sh / 2.0 - t1_h + sh * 0.25
        self._tooth1.pos = (t1_x, t1_y)
        self._tooth1.size = (t1_w, t1_h)
        self._tooth1.radius = [max(dp(0.8), t1_w * 0.25)]

        t2_w = max(dp(1.8), kw * 0.08)
        t2_h = max(dp(2.2), kh * 0.22)
        t2_x = t1_x - t2_w - kw * 0.075
        t2_y = cy - sh / 2.0 - t2_h + sh * 0.25
        self._tooth2.pos = (t2_x, t2_y)
        self._tooth2.size = (t2_w, t2_h)
        self._tooth2.radius = [max(dp(0.8), t2_w * 0.25)]

    def set_color(self, color, dim_color=None, ring_color=None):
        self._key_col.rgba = color
        if self._glow and self._halo_col is not None and self._halo_bd_col is not None:
            self._halo_col.rgba = dim_color or (color[0], color[1], color[2], 0.14)
            self._halo_bd_col.rgba = ring_color or (color[0], color[1], color[2], 0.52)


class EncryptedStreamModal(ModalView):
    """Okno informacyjne po włączeniu szyfrowanego kanału (format wtyczkowy E2iPlayer)."""
    def __init__(self, channel_name="", detail_text="", **kwargs):
        super().__init__(
            size_hint=(0.55, None),
            height=dp(430),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.72),
            **kwargs,
        )
        app_ref = App.get_running_app()
        tm = getattr(app_ref, "theme_manager", None) if app_ref else None
        is_fl = bool(tm and tm.is_frameless())
        frame = EnigmaFrame(
            bg=(0.045, 0.065, 0.105, 0.92) if is_fl else (0.032, 0.036, 0.052, 0.99),
            border=(0, 0, 0, 0) if is_fl else C_KEY_RED,
            radius=4.5 if is_fl else 14,
            lw=0.0 if is_fl else 1.6,
            orientation="vertical",
            padding=(dp(24), dp(24)),
            spacing=dp(10),
        )
        frame.add_widget(make_label(
            "STREAMING SZYFROWANY", 13, C_KEY_RED, halign="center", bold=True,
            size_hint_y=None, height=dp(20), shorten=False,
        ))
        
        # Dodatkowy odstęp, aby aureola klucza nie nachodziła na napis
        frame.add_widget(Widget(size_hint_y=None, height=dp(4)))
        
        icon_wrap = BoxLayout(size_hint_y=None, height=dp(116))
        icon_wrap.add_widget(Widget())
        icon_wrap.add_widget(RedKeyIcon(glow=True, size_hint=(None, None), size=(dp(110), dp(110))))
        icon_wrap.add_widget(Widget())
        frame.add_widget(icon_wrap)
        
        ch_clean = clean_epg_text(channel_name, single_line=True)
        if ch_clean:
            frame.add_widget(make_label(
                ch_clean, 17.5, C_WHITE, halign="center", bold=True,
                size_hint_y=None, height=dp(26),
            ))
        frame.add_widget(make_label(
            "Ten streaming jest szyfrowany", 16, C_KEY_RED, halign="center", bold=True,
            size_hint_y=None, height=dp(24), shorten=False,
        ))
        info_msg = detail_text or "Włącz port E2iStreamProxy (domyślnie 8099) w Ustawieniach lub uruchom plugin na dekoderze."
        frame.add_widget(make_label(
            info_msg,
            13, C_GRAY, halign="center", valign="top", shorten=False,
            size_hint_y=None, height=dp(36),
        ))
        
        frame.add_widget(Widget(size_hint_y=None, height=dp(10)))
        
        btn_wrap = BoxLayout(size_hint_y=None, height=dp(44), padding=(dp(60), 0))
        ok_btn = PillButton(text="OK — Zamknij", accent=C_KEY_RED, font_size=14)
        if tm:
            ok_btn.apply_theme(tm)
        ok_btn.set_tv_focus(True, danger=True)
        ok_btn.bind(on_release=lambda *a: self.dismiss())
        btn_wrap.add_widget(ok_btn)
        frame.add_widget(btn_wrap)
        self.add_widget(frame)

    def handle_key(self, key):
        if key in (13, 271, 23, 27):
            self.dismiss()
            return True
        return True


class E2iAudioVariantModal(ModalView):
    """Wybór strumienia o najwyższej rozdzielczości na liście kanałów (nie zasłania PIG)."""
    def __init__(self, channel_name, variants, current_idx, on_select, open_on_left=False, theme=None, **kwargs):
        row_h = dp(42)
        list_h = min(dp(340), max(dp(90), len(variants) * (row_h + dp(5))))
        total_h = min(Window.height * 0.88, dp(155) + list_h)
        pos_h = {"x": 0.015, "center_y": 0.5} if open_on_left else {"right": 0.98, "center_y": 0.5}
        w_hint = 0.54 if open_on_left else 0.58
        super().__init__(
            size_hint=(w_hint, None),
            height=total_h,
            pos_hint=pos_h,
            background_color=(0, 0, 0, 0.55),
            **kwargs,
        )
        self.variants = list(variants or [])
        self.on_select = on_select
        res_tag = self.variants[0].get("res_text", "") if self.variants else ""

        init_pos = 0
        for i, v in enumerate(self.variants):
            if v.get("idx") == current_idx:
                init_pos = i
                break
        self.sel_idx = init_pos
        self.rows = []

        is_fl = bool(theme and theme.is_frameless())
        self._theme = theme
        frame = EnigmaFrame(
            bg=(0.045, 0.065, 0.105, 0.90) if is_fl else (0.030, 0.038, 0.058, 0.99),
            border=(0, 0, 0, 0) if is_fl else C_KEY_GREEN,
            radius=5 if is_fl else 14,
            lw=0.0 if is_fl else 1.6,
            orientation="vertical",
            padding=(dp(20), dp(16)),
            spacing=dp(8),
        )
        hdr_txt = f"ŚCIEŻKA AUDIO  •  {res_tag}" if res_tag else "WYBÓR ŚCIEŻKI AUDIO"
        frame.add_widget(make_label(
            hdr_txt, 13, C_KEY_GREEN, halign="center", bold=True,
            size_hint_y=None, height=dp(20), shorten=False,
        ))
        ch_clean = clean_epg_text(channel_name, single_line=True)
        if ch_clean:
            frame.add_widget(make_label(
                ch_clean, 17, C_WHITE, halign="center", bold=True,
                size_hint_y=None, height=dp(26),
            ))

        self.scroll = ScrollView(bar_width=dp(4), bar_color=C_CYAN)
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(5))
        box.bind(minimum_height=box.setter("height"))

        for i, v in enumerate(self.variants):
            active_mark = "[AKTYWNA]  " if v.get("idx") == current_idx else "   "
            btn = PillButton(
                text=f"{active_mark}{v.get('label', '')}",
                accent=C_KEY_GREEN if v.get("idx") == current_idx else C_CYAN,
                font_size=14.5,
                size_hint_y=None,
                height=row_h,
            )
            btn.lbl.halign = "left"
            btn.padding = (dp(14), dp(4))
            if theme:
                btn.apply_theme(theme)
            btn.bind(on_release=lambda *a, pos=i: self._choose(pos))
            box.add_widget(btn)
            self.rows.append(btn)

        self.scroll.add_widget(box)
        frame.add_widget(self.scroll)

        frame.add_widget(make_label(
            "Góra/Dół = wybór   •   OK = włącz   •   Wstecz = zamknij",
            12, C_MUTED, halign="center", size_hint_y=None, height=dp(20), shorten=False,
        ))
        self.add_widget(frame)
        self._refresh()

    def _refresh(self):
        for i, r in enumerate(self.rows):
            v = self.variants[i]
            is_cur = (v.get("idx") == self.variants[self.sel_idx].get("idx")) if False else (i == self.sel_idx)
            r.set_tv_focus(is_cur)
        if self.rows:
            self.scroll.scroll_to(self.rows[self.sel_idx], padding=dp(20), animate=False)

    def _choose(self, pos):
        if 0 <= pos < len(self.variants):
            chosen = self.variants[pos]
            self.dismiss()
            if self.on_select:
                self.on_select(chosen)

    def handle_key(self, key):
        if not self.rows:
            self.dismiss()
            return True
        if key == 273:
            self.sel_idx = (self.sel_idx - 1) % len(self.rows)
            self._refresh()
            return True
        if key == 274:
            self.sel_idx = (self.sel_idx + 1) % len(self.rows)
            self._refresh()
            return True
        if key in (13, 271, 23, 275):
            self._choose(self.sel_idx)
            return True
        if key in (27, 276):
            self.dismiss()
            return True
        return True


class CustomRemoteModal(ModalView):
    """Inteligentny konfigurator własnych klawiszy pilota (uczenie na żywo + rozwiązywanie konfliktów)."""
    def __init__(self, initial_keymap, on_save, on_cancel=None, **kwargs):
        super().__init__(
            size_hint=(0.78, 0.90),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.72),
            auto_dismiss=False,
            **kwargs,
        )
        self.keymap = normalize_custom_keymap(initial_keymap)
        self.on_save = on_save
        self.on_cancel = on_cancel
        self._saved = False
        self.zone = "list"      # "list" | "buttons"
        self.sel_idx = 0
        self.btn_idx = 0        # 0=ZAPISZ, 1=BAZA ANDROID, 2=BAZA ENIGMA2, 3=ANULUJ
        self.capturing_action_id = None
        self.action_rows = []
        self.action_ids = []

        app_ref = App.get_running_app()
        self._theme = getattr(app_ref, "theme_manager", None) if app_ref else None
        is_fl = bool(self._theme and self._theme.is_frameless())
        frame = EnigmaFrame(
            bg=(0.045, 0.065, 0.105, 0.92) if is_fl else (0.028, 0.036, 0.056, 0.99),
            border=(0, 0, 0, 0) if is_fl else C_CYAN,
            radius=4.5 if is_fl else 14,
            lw=0.0 if is_fl else 1.6,
            orientation="vertical",
            padding=(dp(18), dp(14)),
            spacing=dp(7),
        )
        frame.add_widget(make_label(
            "WŁASNE STEROWANIE PILOTEM", 17.5, C_CYAN, halign="center", bold=True,
            size_hint_y=None, height=dp(26), shorten=False,
        ))
        self.banner_lbl = make_label(
            "OK / ► przypisz klawisz  |  ◄ / DEL wyczyść  |  WSTECZ zamknij",
            12.5, C_GRAY, halign="center", size_hint_y=None, height=dp(22), shorten=False,
        )
        frame.add_widget(self.banner_lbl)

        self.scroll = ScrollView(bar_width=dp(5), bar_color=C_CYAN, do_scroll_x=False)
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4), padding=(0, dp(2), dp(6), dp(2)))
        box.bind(minimum_height=box.setter("height"))

        sec_styles = {
            "player": ("──  PEŁNY EKRAN (OGLĄDANIE TV)  ──", C_MINT),
            "vod": ("──  NAS / VOD (FILMY I NAGRANIA)  ──", (0.98, 0.78, 0.28, 1)),
            "list": ("──  LISTA KANAŁÓW  ──", C_CYAN),
        }
        last_grp = None
        for aid, grp, title, _short in CUSTOM_REMOTE_ACTIONS:
            if grp != last_grp:
                last_grp = grp
                sec_title, sec_col = sec_styles.get(grp, ("──  INNE  ──", C_CYAN))
                box.add_widget(make_label(
                    sec_title, 12, sec_col, halign="center", bold=True,
                    size_hint_y=None, height=dp(22), shorten=False,
                ))
            row_idx = len(self.action_ids)
            row = self._make_action_row(row_idx, aid, title)
            box.add_widget(row)
            self.action_rows.append(row)
            self.action_ids.append(aid)

        self.scroll.add_widget(box)
        frame.add_widget(self.scroll)

        btn_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(40), spacing=dp(8))
        self.btn_save = PillButton(text="ZAPISZ", accent=C_MINT, font_size=13.5)
        self.btn_save.bind(on_release=lambda *a: self._save_and_close())
        self.btn_android = PillButton(text="Baza: Android", accent=C_CYAN, font_size=13)
        self.btn_android.bind(on_release=lambda *a: self._load_preset("android"))
        self.btn_enigma2 = PillButton(text="Baza: Enigma2", accent=(0.92, 0.78, 0.22, 1), font_size=13)
        self.btn_enigma2.bind(on_release=lambda *a: self._load_preset("enigma2"))
        self.btn_cancel = PillButton(text="ANULUJ", accent=C_MUTED, font_size=13.5)
        self.btn_cancel.bind(on_release=lambda *a: self.dismiss())
        self.bottom_btns = [self.btn_save, self.btn_android, self.btn_enigma2, self.btn_cancel]
        for b in self.bottom_btns:
            btn_row.add_widget(b)
        frame.add_widget(btn_row)

        self.add_widget(frame)
        self.bind(on_dismiss=self._on_modal_dismiss)
        self._refresh_ui()

    def _make_action_row(self, idx, aid, title):
        row = PillButton(text="", accent=C_CYAN, font_size=13.5, size_hint_y=None, height=dp(38))
        row.remove_widget(row.lbl)
        row.orientation = "horizontal"
        row.padding = (dp(12), dp(4))
        row.spacing = dp(8)
        row._title_lbl = make_label(title, 13.5, C_WHITE, bold=False)
        row._key_lbl = make_label("", 13.5, C_CYAN, halign="right", bold=True, size_hint_x=None, width=dp(155), shorten=False)
        row.add_widget(row._title_lbl)
        row.add_widget(row._key_lbl)
        row.bind(on_release=lambda *a, i=idx: self._on_row_click(i))
        return row

    def is_capturing(self):
        return self.capturing_action_id is not None

    def _set_capture(self, aid):
        self.capturing_action_id = aid
        app = App.get_running_app()
        if app and hasattr(app, "set_android_key_capture"):
            app.set_android_key_capture(aid is not None)
        if aid is not None:
            meta = CUSTOM_ACTION_META.get(aid, {})
            self.banner_lbl.color = (1.0, 0.84, 0.28, 1)
            self.banner_lbl.text = f"NASŁUCHIWANIE: Naciśnij klawisz na pilocie dla [{meta.get('title', aid)}]  (WSTECZ = anuluj)"
        self._refresh_ui()

    def _on_modal_dismiss(self, *args):
        self.capturing_action_id = None
        app = App.get_running_app()
        if app and hasattr(app, "set_android_key_capture"):
            app.set_android_key_capture(False)
        if not self._saved and self.on_cancel:
            self.on_cancel()

    def _on_row_click(self, idx):
        self.zone = "list"
        self.sel_idx = idx
        self._set_capture(self.action_ids[idx])

    def _load_preset(self, preset_name):
        if preset_name == "enigma2":
            self.keymap = dict(DEFAULT_CUSTOM_KEYMAP_ENIGMA2)
            self.banner_lbl.color = C_MINT
            self.banner_lbl.text = "Załadowano bazowy układ: Enigma2. Możesz dostosować wybrane klawisze i nacisnąć ZAPISZ."
        else:
            self.keymap = dict(DEFAULT_CUSTOM_KEYMAP_ANDROID)
            self.banner_lbl.color = C_CYAN
            self.banner_lbl.text = "Załadowano bazowy układ: Android. Możesz dostosować wybrane klawisze i nacisnąć ZAPISZ."
        self._refresh_ui()

    def _save_and_close(self):
        if not (self.keymap.get("list_settings") or self.keymap.get("list_bouquets")):
            # Bez żadnego z tych klawiszy z listy kanałów nie dałoby się wrócić do Ustawień
            self.banner_lbl.color = C_ERROR
            self.banner_lbl.text = "Przypisz klawisz do „Lista: Konfiguracja dekodera” lub „Lista: Bukiety i Ustawienia”."
            return
        self._saved = True
        self._set_capture(None)
        self.dismiss()
        if self.on_save:
            self.on_save(dict(self.keymap))

    def on_captured_key(self, key_id):
        aid = self.capturing_action_id
        if not aid:
            return False
        if not key_id or key_id == "BACK":
            self._set_capture(None)
            self.banner_lbl.color = C_GRAY
            self.banner_lbl.text = "Anulowano przypisywanie klawisza."
            return True

        target_group = CUSTOM_ACTION_META[aid]["group"]
        if target_group == "list" and key_id in ("UP", "DOWN", "OK"):
            self._set_capture(None)
            self.banner_lbl.color = C_ERROR
            self.banner_lbl.text = f"Klawisz [{key_id_to_label(key_id)}] jest zarezerwowany do nawigacji po liście kanałów."
            return True

        cleared_titles = []
        for other_aid, other_kid in list(self.keymap.items()):
            if other_aid != aid and other_kid == key_id:
                if CUSTOM_ACTION_META.get(other_aid, {}).get("group") == target_group:
                    self.keymap[other_aid] = ""
                    cleared_titles.append(CUSTOM_ACTION_META[other_aid]["title"])

        self.keymap[aid] = key_id
        self._set_capture(None)
        lbl = key_id_to_label(key_id)
        self.banner_lbl.color = C_MINT
        if cleared_titles:
            self.banner_lbl.text = f"Przypisano [{lbl}]  (przeniesiono z: {cleared_titles[0]})"
        else:
            self.banner_lbl.text = f"Przypisano [{lbl}] do: {CUSTOM_ACTION_META[aid]['title']}"
        return True

    def _clear_selected(self):
        if self.zone == "list" and 0 <= self.sel_idx < len(self.action_ids):
            aid = self.action_ids[self.sel_idx]
            self.keymap[aid] = ""
            self.banner_lbl.color = C_GRAY
            self.banner_lbl.text = f"Wyczyszczono przypisanie dla: {CUSTOM_ACTION_META[aid]['title']}"
            self._refresh_ui()

    def _refresh_ui(self):
        is_fl = bool(self._theme and self._theme.is_frameless())
        for i, row in enumerate(self.action_rows):
            aid = self.action_ids[i]
            kid = self.keymap.get(aid, "")
            is_cap = (self.capturing_action_id == aid)
            is_foc = (self.zone == "list" and i == self.sel_idx)
            row._r = dp(2.5 if is_fl else 7)
            row._bg_rect.radius = [row._r]
            if is_cap:
                row._bg_col.rgba = (0.36, 0.28, 0.06, 0.82 if is_fl else 0.98)
                row._bd_col.rgba = (0, 0, 0, 0) if is_fl else (1.0, 0.82, 0.25, 1)
                row._bd_line.width = 0.01 if is_fl else 2.0
                row._acc_col.rgba = (1.0, 0.82, 0.25, 1)
                row._title_lbl.color = (1, 1, 1, 1)
                row._key_lbl.color = (1.0, 0.88, 0.40, 1)
                row._key_lbl.text = "[NACIŚNIJ KLAWISZ...]"
            elif is_foc:
                row._bg_col.rgba = self._theme.color("bg_focus") if is_fl else C_FOCUS_BG
                row._bd_col.rgba = (0, 0, 0, 0) if is_fl else C_CYAN
                row._bd_line.width = 0.01 if is_fl else 1.9
                row._acc_col.rgba = C_CYAN
                row._title_lbl.color = (1, 1, 1, 1)
                row._key_lbl.color = (1, 1, 1, 1)
                row._key_lbl.text = f"[{key_id_to_label(kid)}]"
            else:
                row._bg_col.rgba = (1.0, 1.0, 1.0, 0.05) if is_fl else (0.06, 0.078, 0.11, 0.90)
                row._bd_col.rgba = (0, 0, 0, 0) if is_fl else (0.24, 0.29, 0.36, 0.55)
                row._bd_line.width = 0.01 if is_fl else 1.0
                row._acc_col.rgba = C_MINT if kid else (0, 0, 0, 0) if is_fl else (0.3, 0.34, 0.4, 0.4)
                row._title_lbl.color = C_WHITE
                row._key_lbl.color = C_MINT if kid else C_MUTED
                row._key_lbl.text = key_id_to_label(kid)

        for j, b in enumerate(self.bottom_btns):
            if self._theme:
                b.apply_theme(self._theme)
            b.set_tv_focus(self.zone == "buttons" and j == self.btn_idx, danger=(j == 3))

        if self.zone == "list" and self.action_rows:
            self.scroll.scroll_to(self.action_rows[self.sel_idx], padding=dp(24), animate=False)

    def handle_key(self, key):
        if self.capturing_action_id is not None:
            return self.on_captured_key(kivy_key_to_key_id(key))

        if key == 8:
            self._clear_selected()
            return True

        if self.zone == "list":
            if key == 273:
                if self.sel_idx > 0:
                    self.sel_idx -= 1
                else:
                    self.zone = "buttons"
                    self.btn_idx = 0
                self._refresh_ui()
                return True
            if key == 274:
                if self.sel_idx < len(self.action_rows) - 1:
                    self.sel_idx += 1
                else:
                    self.zone = "buttons"
                    self.btn_idx = 0
                self._refresh_ui()
                return True
            if key == 276:
                self._clear_selected()
                return True
            if key in (13, 271, 23, 275):
                self._set_capture(self.action_ids[self.sel_idx])
                return True
            if key == 27:
                self.dismiss()
                return True
        else:
            if key == 273:
                self.zone = "list"
                self.sel_idx = len(self.action_rows) - 1
                self._refresh_ui()
                return True
            if key == 274:
                self.zone = "list"
                self.sel_idx = 0
                self._refresh_ui()
                return True
            if key == 276:
                self.btn_idx = (self.btn_idx - 1) % len(self.bottom_btns)
                self._refresh_ui()
                return True
            if key == 275:
                self.btn_idx = (self.btn_idx + 1) % len(self.bottom_btns)
                self._refresh_ui()
                return True
            if key in (13, 271, 23):
                if self.btn_idx == 0:
                    self._save_and_close()
                elif self.btn_idx == 1:
                    self._load_preset("android")
                elif self.btn_idx == 2:
                    self._load_preset("enigma2")
                else:
                    self.dismiss()
                return True
            if key == 27:
                self.dismiss()
                return True
        return True


class UpdateConfirmModal(ModalView):
    """Okno pytające o zgodę na aktualizację aplikacji (pełna obsługa pilota)."""
    def __init__(self, new_version, on_confirm, **kwargs):
        super().__init__(
            size_hint=(0.56, None),
            height=dp(300),
            pos_hint={"right": 0.97, "center_y": 0.5},
            background_color=(0, 0, 0, 0.55),
            **kwargs,
        )
        self.on_confirm = on_confirm
        self.sel_idx = 0

        app_ref = App.get_running_app()
        self._theme = getattr(app_ref, "theme_manager", None) if app_ref else None
        is_fl = bool(self._theme and self._theme.is_frameless())
        frame = EnigmaFrame(
            bg=(0.045, 0.065, 0.105, 0.92) if is_fl else (0.032, 0.036, 0.052, 0.99),
            border=(0, 0, 0, 0) if is_fl else C_CYAN,
            radius=4.5 if is_fl else 14,
            lw=0.0 if is_fl else 1.6,
            orientation="vertical",
            padding=(dp(24), dp(20)),
            spacing=dp(12),
        )
        frame.add_widget(make_label(
            "DOSTĘPNA AKTUALIZACJA", 18, C_CYAN, halign="center", bold=True,
            size_hint_y=None, height=dp(30), shorten=False,
        ))
        frame.add_widget(make_label(
            f"Nowa wersja: v{new_version}\nObecna wersja: v{APP_VERSION}",
            15, C_WHITE, halign="center", bold=True,
            size_hint_y=None, height=dp(50), shorten=False,
        ))
        frame.add_widget(make_label(
            "Czy chcesz pobrać i zainstalować aktualizację?",
            14, C_GRAY, halign="center",
            size_hint_y=None, height=dp(28), shorten=False,
        ))
        frame.add_widget(Widget(size_hint_y=1))

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(16), padding=(dp(24), 0))
        self.btn_yes = PillButton(text="Aktualizuj", accent=C_MINT, font_size=14.5)
        self.btn_yes.bind(on_release=lambda *a: self._confirm())
        self.btn_no = PillButton(text="Anuluj", accent=C_MUTED, font_size=14.5)
        self.btn_no.bind(on_release=lambda *a: self.dismiss())
        btn_row.add_widget(self.btn_yes)
        btn_row.add_widget(self.btn_no)
        frame.add_widget(btn_row)

        frame.add_widget(make_label(
            "◄► wybór  •  OK zatwierdź  •  WSTECZ anuluj",
            11.5, C_MUTED, halign="center", size_hint_y=None, height=dp(18), shorten=False,
        ))
        self.add_widget(frame)
        self._refresh_focus()

    def _refresh_focus(self):
        if self._theme:
            self.btn_yes.apply_theme(self._theme)
            self.btn_no.apply_theme(self._theme)
        self.btn_yes.set_tv_focus(self.sel_idx == 0)
        self.btn_no.set_tv_focus(self.sel_idx == 1)

    def _confirm(self):
        self.dismiss()
        if self.on_confirm:
            self.on_confirm()

    def handle_key(self, key):
        if key in (275, 276):
            self.sel_idx = 1 - self.sel_idx
            self._refresh_focus()
            return True
        if key in (13, 271, 23):
            if self.sel_idx == 0:
                self._confirm()
            else:
                self.dismiss()
            return True
        if key == 27:
            self.dismiss()
            return True
        return True


class GradientProgressBar(Widget):
    def __init__(self, framed=True, **kwargs):
        super().__init__(**kwargs)
        self._progress = 0.0
        self._visible_bar = True
        self._framed = framed
        with self.canvas:
            self._bg_col = Color(0.08, 0.09, 0.12, 0.9 if framed else 0.45)
            self._bg_rect = Rectangle(pos=self.pos, size=self.size)
            self._fg_col = Color(1, 1, 1, 1)
            self._fg_rect = Rectangle(texture=get_rainbow_texture(), pos=self.pos, size=(0, self.height))
            self._bd_col = Color(0.55, 0.60, 0.68, 0.85 if framed else 0.0)
            self._bd_line = Line(rectangle=(self.x, self.y, self.width, self.height), width=1.0)
        self.bind(pos=self._redraw, size=self._redraw)

    def set_progress(self, value, visible=True):
        self._visible_bar = visible
        self._progress = max(0.0, min(1.0, float(value)))
        self._redraw()

    def _redraw(self, *args):
        if not self._visible_bar:
            self._bg_col.a = self._fg_col.a = self._bd_col.a = 0
            return
        self._bg_col.a = 0.9 if self._framed else 0.45
        self._fg_col.a = 1.0
        self._bd_col.a = 0.85 if self._framed else 0.0
        pad = dp(1.5) if self._framed else 0
        iw, ih = max(0.0, self.width - pad * 2), max(0.0, self.height - pad * 2)
        fw = iw * self._progress
        self._bg_rect.pos, self._bg_rect.size = self.pos, self.size
        self._fg_rect.pos, self._fg_rect.size = (self.x + pad, self.y + pad), (fw, ih)
        p = max(0.01, self._progress) if fw > 0 else 0.0
        self._fg_rect.tex_coords = (0, 0, p, 0, p, 1, 0, 1)
        self._bd_line.rectangle = (self.x, self.y, self.width, self.height)


class LoadingSpinnerWidget(Widget):
    """Płynnie obracające się kółko ładowania rysowane natywnie na Canvas Kivy."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._angle = 0.0
        with self.canvas:
            Color(0.22, 0.30, 0.40, 0.55)
            self._track = Line(circle=(0, 0, dp(22), 0, 360), width=dp(3))
            Color(*C_CYAN)
            self._arc = Line(circle=(0, 0, dp(22), 0, 110), width=dp(3.4))
            Color(*C_MINT)
            self._arc2 = Line(circle=(0, 0, dp(14), 180, 260), width=dp(2.4))
        self.bind(pos=self._redraw, size=self._redraw)

    def advance(self, step=18.0):
        self._angle = (self._angle + step) % 360.0
        self._redraw()

    def _redraw(self, *args):
        cx, cy = self.center_x, self.center_y
        r = max(dp(12), min(self.width, self.height) * 0.38)
        self._track.circle = (cx, cy, r, 0, 360)
        self._arc.circle = (cx, cy, r, self._angle, self._angle + 115.0)
        self._arc2.circle = (cx, cy, r * 0.62, 360.0 - self._angle, 360.0 - self._angle + 90.0)


class LoadingPanel(BoxLayout):
    """Panel ładowania z obracającym się kółkiem i wędrującymi kropkami."""
    def __init__(self, base_text="Pobieram EPG z dekodera", **kwargs):
        super().__init__(orientation="vertical", spacing=dp(10), padding=(dp(20), dp(24)), **kwargs)
        self._base_text = base_text
        self._tick_count = 0
        self._ev = None

        self.add_widget(Widget(size_hint_y=1))
        self.spinner = LoadingSpinnerWidget(size_hint=(None, None), size=(dp(58), dp(58)), pos_hint={"center_x": 0.5})
        self.add_widget(self.spinner)
        self.msg_lbl = make_label(f"{base_text} .", 16.5, C_CYAN, halign="center", bold=True,
                                  size_hint_y=None, height=dp(28), shorten=False)
        self.add_widget(self.msg_lbl)
        self.sub_lbl = make_label("Proszę czekać — ładowanie przewodnika z OpenWebif", 12.5, C_MUTED,
                                  halign="center", size_hint_y=None, height=dp(20), shorten=False)
        self.add_widget(self.sub_lbl)
        self.add_widget(Widget(size_hint_y=1))

    def start(self, text=None):
        if text:
            self._base_text = text
        self._tick_count = 0
        self._update_dots()
        if self._ev is None:
            self._ev = Clock.schedule_interval(self._on_tick, 0.08)

    def stop(self):
        if self._ev is not None:
            self._ev.cancel()
            self._ev = None

    def _update_dots(self):
        phase = (self._tick_count // 4) % 4
        dots = "." * phase if phase > 0 else ""
        self.msg_lbl.text = f"{self._base_text} {dots}".rstrip()

    def _on_tick(self, dt):
        self._tick_count += 1
        self.spinner.advance(16.0)
        if self._tick_count % 4 == 0:
            self._update_dots()


class PillButton(ButtonBehavior, BoxLayout):
    def __init__(self, text, accent=C_CYAN, underline=False, font_size=14, **kwargs):
        super().__init__(**kwargs)
        self._underline = underline
        self._default_accent = accent
        self._frameless = False
        self._r = dp(7)
        self._idle_bg = (0.07, 0.08, 0.11, 0.95 if not underline else 0.0)
        self._focus_bg = C_FOCUS_BG
        self._focused = False
        self._danger = False
        self.padding = (dp(3), dp(4)) if underline else (dp(10), dp(4))
        with self.canvas.before:
            self._bg_col = Color(*self._idle_bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0.32, 0.36, 0.42, 0.7 if not underline else 0.0)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=1.0)
            self._acc_col = Color(*accent)
            self._acc_rect = Rectangle(pos=self.pos, size=(0, 0))
        self.bind(pos=self._redraw, size=self._redraw)
        self.lbl = make_label(text, font_size=font_size, halign="center", bold=not underline, shorten=False)
        self.add_widget(self.lbl)

    def apply_theme(self, tm):
        if not tm:
            return
        self._frameless = tm.is_frameless()
        self._r = dp(2.5 if self._frameless else 7)
        self._bg_rect.radius = [self._r]
        if self._underline:
            self._idle_bg = (0, 0, 0, 0)
        elif self._frameless:
            self._idle_bg = tm.color("bg_button")
        else:
            self._idle_bg = (0.07, 0.08, 0.11, 0.95)
        self._focus_bg = tm.color("bg_focus") if self._frameless else C_FOCUS_BG
        self.set_tv_focus(self._focused, danger=self._danger)

    def set_tv_focus(self, focused, danger=False):
        self._focused = bool(focused)
        self._danger = bool(danger)
        if focused:
            if self._frameless:
                self._bg_col.rgba = (0.56, 0.13, 0.15, 0.80) if danger else self._focus_bg
                self._bd_col.rgba = (0, 0, 0, 0)
                self._bd_line.width = 0.01
            else:
                self._bg_col.rgba = (0.56, 0.13, 0.15, 0.98) if danger else self._focus_bg
                self._bd_col.rgba = C_ERROR if danger else C_CYAN
                self._bd_line.width = 2.0
            self._acc_col.rgba = C_ERROR if danger else C_CYAN
            self.lbl.color = (1, 1, 1, 1)
        else:
            self._bg_col.rgba = self._idle_bg
            if self._frameless or self._underline:
                self._bd_col.rgba = (0, 0, 0, 0)
                self._bd_line.width = 0.01
            else:
                self._bd_col.rgba = (0.32, 0.36, 0.42, 0.7)
                self._bd_line.width = 1.0
            self._acc_col.rgba = (0, 0, 0, 0) if (self._frameless and not self._underline) else self._default_accent
            self.lbl.color = C_WHITE
        self._redraw()

    def _redraw(self, *args):
        self._bg_rect.pos, self._bg_rect.size = self.pos, self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)
        if self._underline:
            bw = min(self.width * 0.72, dp(96))
            self._acc_rect.pos = (self.center_x - bw / 2, self.y + dp(1))
            self._acc_rect.size = (bw, dp(2.5))
        else:
            self._acc_rect.pos = (self.x + dp(3), self.y + dp(5))
            self._acc_rect.size = (dp(2.5), max(0, self.height - dp(10)))


class TVSettingField(ButtonBehavior, BoxLayout):
    """Pole konfiguracji przyjazne pilotowi Android TV z wyraźnym fokusem i wskaźnikiem edycji."""
    def __init__(self, title, value, hint="", empty_placeholder="", is_password=False, **kwargs):
        super().__init__(orientation="vertical", padding=(dp(10), dp(2)), spacing=dp(0), **kwargs)
        self._value = value
        self._empty_placeholder = empty_placeholder
        self._is_password = is_password
        self._focused = False
        self._editing = False
        self._frameless = False
        self._r = dp(7)
        with self.canvas.before:
            self._bg_col = Color(0.07, 0.09, 0.13, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0.28, 0.33, 0.40, 0.75)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=1.0)
        self.bind(pos=self._redraw, size=self._redraw)

        top = BoxLayout(size_hint_y=None, height=dp(13))
        self.title_lbl = make_label(title, 10.5, C_GRAY, bold=True)
        hint_w = dp(145) if len(hint or "") > 16 else dp(96)
        self.hint_lbl = make_label(hint, 9.5, C_MUTED, halign="right", size_hint_x=None, width=hint_w)
        top.add_widget(self.title_lbl)
        top.add_widget(self.hint_lbl)
        self.add_widget(top)

        self.val_lbl = make_label("", 13.5, C_WHITE, bold=True)
        self.add_widget(self.val_lbl)
        self._refresh_visual()

    def _redraw(self, *args):
        self._bg_rect.pos, self._bg_rect.size = self.pos, self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)

    def set_frameless(self, enabled):
        self._frameless = bool(enabled)
        self._r = dp(2.5 if self._frameless else 7)
        self._bg_rect.radius = [self._r]
        self._refresh_visual()

    @property
    def text(self):
        return self._value

    @text.setter
    def text(self, val):
        self._value = str(val)
        self._refresh_visual()

    def set_state(self, focused, editing):
        self._focused = focused
        self._editing = editing
        self._refresh_visual()

    def _display_text(self):
        if self._editing:
            return self._value + "_"
        if not self._value:
            return self._empty_placeholder
        if self._is_password:
            return "•" * len(self._value)
        return self._value

    def _refresh_visual(self):
        shown = self._display_text()
        is_placeholder = (not self._editing and not self._value and bool(self._empty_placeholder))
        if self._focused:
            self._bg_col.rgba = (0.22, 0.58, 0.86, 0.52) if self._frameless else (0.11, 0.27, 0.44, 0.98)
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else C_CYAN
            self._bd_line.width = 0.01 if self._frameless else 1.9
            self.title_lbl.color = C_CYAN
            self.val_lbl.color = C_GRAY if is_placeholder else (1, 1, 1, 1)
            self.val_lbl.text = shown
        elif self._editing:
            self._bg_col.rgba = (0.16, 0.48, 0.42, 0.48) if self._frameless else (0.07, 0.16, 0.24, 0.96)
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else C_MINT
            self._bd_line.width = 0.01 if self._frameless else 1.6
            self.title_lbl.color = C_MINT
            self.val_lbl.color = (1, 1, 1, 1)
            self.val_lbl.text = shown
        else:
            self._bg_col.rgba = (0.145, 0.188, 0.265, 0.30) if self._frameless else (0.065, 0.082, 0.115, 0.95)
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else (0.26, 0.31, 0.38, 0.65)
            self._bd_line.width = 0.01 if self._frameless else 1.0
            self.title_lbl.color = C_GRAY
            self.val_lbl.color = C_MUTED if is_placeholder else C_WHITE
            self.val_lbl.text = shown


class TVCheckboxField(ButtonBehavior, BoxLayout):
    """Checkbox przyjazny pilotowi Android TV."""
    def __init__(self, title, checked=False, hint="[OK/◄►]", on_text="WŁ (login:hasło@)", off_text="WYŁ (domyślnie)", **kwargs):
        super().__init__(orientation="horizontal", padding=(dp(10), dp(4)), spacing=dp(8), **kwargs)
        self._checked = bool(checked)
        self._focused = False
        self._frameless = False
        self._r = dp(7)
        self._on_text = on_text
        self._off_text = off_text
        with self.canvas.before:
            self._bg_col = Color(0.065, 0.082, 0.115, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0.26, 0.31, 0.38, 0.65)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=1.0)
        self.bind(pos=self._redraw, size=self._redraw)

        self.box_lbl = make_label("[  ]", 14.5, C_MUTED, halign="center", bold=True,
                                  size_hint_x=None, width=dp(32), shorten=False)
        self.title_lbl = make_label(title, 12, C_WHITE, bold=True)
        self.state_lbl = make_label("", 11, C_MUTED, halign="right", bold=True,
                                    size_hint_x=None, width=dp(122), shorten=False)
        self._hint = hint
        self.add_widget(self.box_lbl)
        self.add_widget(self.title_lbl)
        self.add_widget(self.state_lbl)
        self._refresh_visual()

    def _redraw(self, *args):
        self._bg_rect.pos, self._bg_rect.size = self.pos, self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)

    def set_frameless(self, enabled):
        self._frameless = bool(enabled)
        self._r = dp(2.5 if self._frameless else 7)
        self._bg_rect.radius = [self._r]
        self._refresh_visual()

    @property
    def checked(self):
        return self._checked

    @checked.setter
    def checked(self, val):
        self._checked = bool(val)
        self._refresh_visual()

    def toggle(self):
        self._checked = not self._checked
        self._refresh_visual()

    def set_state(self, focused, editing=False):
        self._focused = focused
        self._refresh_visual()

    def _refresh_visual(self):
        if self._checked:
            self.box_lbl.text = "[✓]"
            self.box_lbl.color = C_MINT
            self.state_lbl.text = self._on_text
            self.state_lbl.color = C_MINT
        else:
            self.box_lbl.text = "[  ]"
            self.box_lbl.color = C_MUTED
            self.state_lbl.text = f"WYŁ  •  {self._hint}" if self._focused else self._off_text
            self.state_lbl.color = C_GRAY if self._focused else C_MUTED

        if self._focused:
            self._bg_col.rgba = (0.22, 0.58, 0.86, 0.52) if self._frameless else (0.11, 0.27, 0.44, 0.98)
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else C_CYAN
            self._bd_line.width = 0.01 if self._frameless else 1.9
            self.title_lbl.color = (1, 1, 1, 1)
        else:
            self._bg_col.rgba = (0.145, 0.188, 0.265, 0.30) if self._frameless else (0.065, 0.082, 0.115, 0.95)
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else (0.26, 0.31, 0.38, 0.65)
            self._bd_line.width = 0.01 if self._frameless else 1.0
            self.title_lbl.color = C_WHITE


class PiconManager:
    """Asynchroniczne pobieranie i cache'owanie pikon (lista: 220×132, infobar: zzpicon/BIG) z dekodera."""
    def __init__(self, cache_dir, default_dir=DEFAULT_PICON_DIR, webif_route="picon", max_size=None, max_textures=260):
        self.cache_dir = cache_dir
        self.default_dir = (default_dir or DEFAULT_PICON_DIR).rstrip("/")
        self.webif_route = (webif_route or "").strip("/")
        self.max_size = (int(max_size[0]), int(max_size[1])) if max_size else None
        self.max_textures = int(max_textures) if max_textures else 0
        os.makedirs(self.cache_dir, exist_ok=True)
        self._purge_zero_sref_cache()
        self._android_gfx = None
        if platform == "android" and self.max_size:
            try:
                from jnius import autoclass
                self._android_gfx = (
                    autoclass("android.graphics.BitmapFactory"),
                    autoclass("android.graphics.BitmapFactory$Options"),
                    autoclass("android.graphics.Bitmap"),
                    autoclass("android.graphics.Bitmap$CompressFormat"),
                    autoclass("java.io.FileOutputStream"),
                )
            except Exception:
                self._android_gfx = None
        self.executor = ThreadPoolExecutor(max_workers=6)
        self.textures = OrderedDict()
        self.file_paths, self.missing, self.pending = {}, set(), {}
        self.ip, self.web_port, self.picon_dir = "", "80", self.default_dir
        self.username, self.password = "", ""

    @staticmethod
    def _parse_png_dimensions(raw):
        if raw and len(raw) >= 24 and raw[:8] == b"\x89PNG\r\n\x1a\n" and raw[12:16] == b"IHDR":
            w, h = struct.unpack(">II", raw[16:24])
            if w > 0 and h > 0:
                return w, h
        return 0, 0

    def _downscale_if_needed(self, cache_file, raw):
        """Skaluje w dół zbyt duże pikony listy kanałów do max_size (np. 220×132), aby nie muliły UI."""
        if not self.max_size or not raw:
            return raw
        w, h = self._parse_png_dimensions(raw)
        max_w, max_h = self.max_size
        if w <= 0 or h <= 0 or (w <= max_w and h <= max_h):
            return raw
        scale = min(max_w / float(w), max_h / float(h))
        tw = max(1, int(round(w * scale)))
        th = max(1, int(round(h * scale)))
        tmp_path = f"{cache_file}.rsz.{threading.get_ident()}.tmp"
        if self._android_gfx is not None:
            BitmapFactory, BFOptions, Bitmap, CompressFormat, FileOutputStream = self._android_gfx
            bmp = None
            scaled = None
            fos = None
            try:
                if not os.path.exists(cache_file):
                    with open(cache_file, "wb") as f:
                        f.write(raw)
                opts = BFOptions()
                sample = 1
                while (w // (sample * 2)) >= tw and (h // (sample * 2)) >= th:
                    sample *= 2
                opts.inSampleSize = sample
                bmp = BitmapFactory.decodeFile(cache_file, opts)
                if bmp is None:
                    return raw
                if bmp.getWidth() > max_w or bmp.getHeight() > max_h:
                    scaled = Bitmap.createScaledBitmap(bmp, tw, th, True)
                else:
                    scaled = bmp
                fos = FileOutputStream(tmp_path)
                ok = scaled.compress(CompressFormat.PNG, 100, fos)
                fos.flush()
                fos.close()
                fos = None
                if ok and os.path.exists(tmp_path):
                    with open(tmp_path, "rb") as f:
                        new_raw = f.read()
                    if new_raw and new_raw[:8] == b"\x89PNG\r\n\x1a\n":
                        os.replace(tmp_path, cache_file)
                        return new_raw
            except Exception:
                pass
            finally:
                if fos is not None:
                    try:
                        fos.close()
                    except Exception:
                        pass
                if scaled is not None and scaled is not bmp:
                    try:
                        scaled.recycle()
                    except Exception:
                        pass
                if bmp is not None:
                    try:
                        bmp.recycle()
                    except Exception:
                        pass
                if os.path.exists(tmp_path):
                    try:
                        os.remove(tmp_path)
                    except Exception:
                        pass
            return raw
        try:
            from PIL import Image as PilImage
            with PilImage.open(io.BytesIO(raw)) as im:
                im = im.convert("RGBA")
                resample = getattr(PilImage, "Resampling", PilImage).LANCZOS
                im = im.resize((tw, th), resample)
                out_buf = io.BytesIO()
                im.save(out_buf, format="PNG", optimize=True)
                new_raw = out_buf.getvalue()
            if new_raw and new_raw[:8] == b"\x89PNG\r\n\x1a\n":
                try:
                    with open(tmp_path, "wb") as f:
                        f.write(new_raw)
                    os.replace(tmp_path, cache_file)
                except Exception:
                    pass
                return new_raw
        except Exception:
            if os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass
        return raw

    def _sync_cache_source_meta(self, pdir):
        """Czyści stare pliki cache po zmianie ścieżki pikon (lub migracji z /picon/ na ścisłą ścieżkę)."""
        meta_path = os.path.join(self.cache_dir, ".picon_source_meta")
        expected = f"strict_dir_v1|{pdir}"
        prev = ""
        try:
            if os.path.exists(meta_path):
                with open(meta_path, "r", encoding="utf-8") as f:
                    prev = f.read().strip()
        except Exception:
            prev = ""
        if prev != expected:
            self.clear_cache()
            try:
                with open(meta_path, "w", encoding="utf-8") as f:
                    f.write(expected)
            except Exception:
                pass

    def configure(self, ip, web_port, picon_dir, username="", password=""):
        pdir = (picon_dir or self.default_dir).rstrip("/")
        u = (username or "").strip()
        pw = password or ""
        if ip:
            self._sync_cache_source_meta(pdir)
        if (ip, web_port, pdir, u, pw) != (self.ip, self.web_port, self.picon_dir, self.username, self.password):
            self.ip, self.web_port, self.picon_dir = ip, web_port, pdir
            self.username, self.password = u, pw
            self.missing.clear()

    def _purge_zero_sref_cache(self):
        """Usuwa ewentualne stare pliki cache z pustym tripletem 0_0_0_0 (np. 5002_0_1_0_0_0_0_0_0_0.png)."""
        try:
            if not os.path.isdir(self.cache_dir):
                return
            pat = re.compile(r"^[0-9A-Fa-f]+_[0-9A-Fa-f]+_[0-9A-Fa-f]+_0+_0+_0+_0+_0+_0+_0+\.png$")
            for entry in os.scandir(self.cache_dir):
                if entry.is_file() and pat.match(entry.name):
                    try:
                        os.remove(entry.path)
                    except OSError:
                        pass
        except Exception:
            pass

    @staticmethod
    def _is_generic_zero_sref(parts):
        """True gdy SID, TSID, ONID i Namespace (pola 3..6) są wszystkie zerami (wspólne dla wielu IPTV)."""
        if len(parts) < 10:
            return False
        return all((p.strip() == "" or p.strip("0") == "") for p in parts[3:7])

    @staticmethod
    def _candidate_names(sref, channel_name=""):
        names = []
        if sref:
            parts = sref.strip().split(":")
            if len(parts) >= 10:
                if not PiconManager._is_generic_zero_sref(parts):
                    names.append("_".join(parts[:10]))
                    if parts[0] != "1":
                        names.append("1_" + "_".join(parts[1:10]))
                        names.append("1_0_1_" + "_".join(parts[3:10]))
                        if parts[2] != "19":
                            names.append("1_0_19_" + "_".join(parts[3:10]))
            else:
                cleaned = sref.strip().rstrip(":").replace(":", "_")
                if cleaned:
                    names.append(cleaned)
            e2i_nid = extract_e2iplayer_name_id(sref)
            if e2i_nid:
                names.append(e2i_nid)
        
        if channel_name:
            # Zastąpienie znaków specjalnych
            cn_raw = channel_name.strip()
            cn_raw = cn_raw.replace("&", "and").replace("+", "plus")
            
            # Translacja polskich i innych znaków
            trans_map = str.maketrans(
                "ąćęłńóśźżĄĆĘŁŃÓŚŹŻçÇñÑ",
                "acelnoszzACELNOSZZcCnN"
            )
            cn_trans = cn_raw.translate(trans_map)
            
            # Czyszczenie (tylko litery i cyfry)
            snp_trans = re.sub(r"[^a-zA-Z0-9]+", "", cn_trans).lower()
            snp_raw = re.sub(r"[^a-zA-Z0-9]+", "", cn_raw).lower()
            
            # Dodawanie wariantów
            for base in [snp_trans, snp_raw]:
                if base:
                    names.append(base)
                    # Fallback bez "hd" na końcu
                    if base.endswith("hd"):
                        names.append(base[:-2])

        # Nazwy trafiają do ścieżki pliku cache i do URL-a — odrzuć wszystko poza bezpiecznymi znakami
        names = [n for n in names if re.fullmatch(r"[A-Za-z0-9_\-]+", n)]
        return list(dict.fromkeys(names))

    def get_cached_path(self, sref, channel_name=""):
        if not sref:
            return ""
        if sref in self.file_paths and os.path.exists(self.file_paths[sref]):
            return self.file_paths[sref]
        cands = self._candidate_names(sref, channel_name)
        if cands:
            cf = os.path.join(self.cache_dir, f"{cands[0]}.png")
            if os.path.exists(cf):
                self.file_paths[sref] = cf
                return cf
        return ""

    def get_picon(self, sref, channel_name, callback):
        if not sref:
            return callback(sref, None)
        if sref in self.textures:
            self.textures.move_to_end(sref)
            return callback(sref, self.textures[sref])
        if sref in self.missing:
            return callback(sref, None)
        if sref in self.pending:
            self.pending[sref].append(callback)
            return
        self.pending[sref] = [callback]
        self.executor.submit(self._worker, sref, channel_name)

    def _worker(self, sref, channel_name):
        cands = self._candidate_names(sref, channel_name)
        if not cands:
            return Clock.schedule_once(lambda dt: self._finish(sref, None, ""))

        cache_file = os.path.join(self.cache_dir, f"{cands[0]}.png")
        raw = None
        if os.path.exists(cache_file):
            try:
                with open(cache_file, "rb") as f:
                    raw = f.read()
            except Exception:
                raw = None
            if raw and self.max_size:
                raw = self._downscale_if_needed(cache_file, raw)

        if not raw and self.ip:
            urls = []
            for c in cands:
                p1 = urllib.parse.quote(f"{self.picon_dir}/{c}.png", safe="/")
                urls.append(f"http://{self.ip}:{self.web_port}/file?file={p1}")
            if self.webif_route:
                urls.extend(f"http://{self.ip}:{self.web_port}/{self.webif_route}/{c}.png" for c in cands[:2])
            hdrs = build_auth_headers(self.username, self.password)
            for url in urls:
                try:
                    req = urllib.request.Request(url, headers=hdrs)
                    with urllib.request.urlopen(req, timeout=2.5) as resp:
                        data = resp.read()
                        if data and data[:8] == b"\x89PNG\r\n\x1a\n":
                            raw = data
                            try:
                                with open(cache_file, "wb") as f:
                                    f.write(raw)
                            except Exception:
                                pass
                            if self.max_size:
                                raw = self._downscale_if_needed(cache_file, raw)
                            break
                except Exception:
                    continue

        Clock.schedule_once(lambda dt: self._finish(sref, raw, cache_file if raw else ""))

    def _finish(self, sref, raw, fpath):
        tex = None
        if raw:
            try:
                tex = CoreImage(io.BytesIO(raw), ext="png").texture
                self.textures[sref] = tex
                self.textures.move_to_end(sref)
                if self.max_textures > 0:
                    while len(self.textures) > self.max_textures:
                        self.textures.popitem(last=False)
                if fpath and os.path.exists(fpath):
                    self.file_paths[sref] = fpath
            except Exception:
                tex = None
        if tex is None:
            self.missing.add(sref)
        for cb in self.pending.pop(sref, []):
            cb(sref, tex)

    def get_cache_stats(self):
        count, total_bytes = 0, 0
        try:
            if os.path.isdir(self.cache_dir):
                for entry in os.scandir(self.cache_dir):
                    if entry.is_file() and not entry.name.startswith("."):
                        count += 1
                        try:
                            total_bytes += entry.stat().st_size
                        except OSError:
                            pass
        except Exception:
            pass
        return count, total_bytes

    def clear_cache(self):
        removed, freed = 0, 0
        try:
            if os.path.isdir(self.cache_dir):
                for entry in os.scandir(self.cache_dir):
                    if entry.is_file() and not entry.name.startswith("."):
                        try:
                            sz = entry.stat().st_size
                        except OSError:
                            sz = 0
                        try:
                            os.remove(entry.path)
                            removed += 1
                            freed += sz
                        except OSError:
                            pass
        except Exception:
            pass
        self.textures.clear()
        self.file_paths.clear()
        self.missing.clear()
        return removed, freed

    def shutdown(self):
        self.executor.shutdown(wait=False)


class ChannelRowWidget(ButtonBehavior, BoxLayout):
    def __init__(self, slot_idx, on_slot_click, **kwargs):
        super().__init__(orientation="horizontal", **kwargs)
        self.slot_idx, self.on_slot_click = slot_idx, on_slot_click
        self.current_sref, self.is_marker = "", False
        self.padding, self.spacing = (dp(8), dp(2)), dp(8)

        with self.canvas.before:
            self._sel_col = Color(0, 0, 0, 0)
            self._sel_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(5)])
            self._line_col = Color(0, 0, 0, 0)
            self._top_line = Rectangle(pos=self.pos, size=(self.width, dp(1)))
            self._bot_line = Rectangle(pos=self.pos, size=(self.width, dp(1)))
            self._acc_col = Color(0, 0, 0, 0)
            self._acc_bar = RoundedRectangle(pos=self.pos, size=(dp(3.5), 0), radius=[dp(1.0)])
        self.bind(pos=self._redraw, size=self._redraw)

        self.num_lbl = make_label("", 14.5, halign="right", size_hint_x=None, width=dp(42), shorten=False)
        self.add_widget(self.num_lbl)

        self.bar_wrap = BoxLayout(size_hint_x=None, width=dp(42), padding=(0, dp(8)))
        self.progress = GradientProgressBar(framed=True)
        self.bar_wrap.add_widget(self.progress)
        self.add_widget(self.bar_wrap)

        self.picon_wrap = BoxLayout(size_hint_x=None, width=dp(48))
        self.picon_img = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        self.picon_wrap.add_widget(self.picon_img)
        self.add_widget(self.picon_wrap)

        self.name_wrap = BoxLayout(orientation="horizontal", spacing=0, padding=(dp(6), 0, 0, 0))
        self.key_icon = RedKeyIcon(glow=False, size_hint_x=None, width=0, opacity=0)
        self.text_lbl = make_label("", 15, markup=True)
        self.name_wrap.add_widget(self.key_icon)
        self.name_wrap.add_widget(self.text_lbl)
        self.add_widget(self.name_wrap)

    def _redraw(self, *args):
        self._sel_rect.pos, self._sel_rect.size = self.pos, self.size
        w = max(0, self.width - dp(8))
        self._top_line.pos, self._top_line.size = (self.x + dp(4), self.top - dp(1)), (w, dp(1))
        self._bot_line.pos, self._bot_line.size = (self.x + dp(4), self.y), (w, dp(1))
        ah = max(0, self.height - dp(10))
        self._acc_bar.pos = (self.x + dp(2), self.y + dp(5))
        self._acc_bar.size = (dp(3.5), ah)

    def on_release(self):
        if not self.is_marker and self.current_sref:
            self.on_slot_click(self.slot_idx)

    def _set_key_icon(self, mode):
        if mode == "green":
            self.key_icon.set_color(C_KEY_GREEN, C_KEY_GREEN_DIM, C_KEY_GREEN_RING)
            self.key_icon.width = dp(22)
            self.key_icon.opacity = 1
            self.name_wrap.spacing = dp(6)
        elif mode == "red":
            self.key_icon.set_color(C_KEY_RED, C_KEY_RED_DIM, C_KEY_RED_RING)
            self.key_icon.width = dp(22)
            self.key_icon.opacity = 1
            self.name_wrap.spacing = dp(6)
        else:
            self.key_icon.width = 0
            self.key_icon.opacity = 0
            self.name_wrap.spacing = 0

    def bind_empty(self):
        self.current_sref, self.is_marker = "", False
        self.num_lbl.text = self.text_lbl.text = ""
        self.progress.set_progress(0.0, visible=False)
        self.picon_wrap.width, self.picon_wrap.opacity = 0, 0
        self.picon_img.texture, self.picon_img.opacity = None, 0
        self._set_selected(False)
        self._set_key_icon("none")

    def bind_marker(self, title):
        self.current_sref, self.is_marker = "", True
        self.num_lbl.text, self.num_lbl.width = "", dp(6)
        self.bar_wrap.width, self.bar_wrap.opacity = 0, 0
        self.progress.set_progress(0.0, visible=False)
        self.picon_wrap.width, self.picon_wrap.opacity = 0, 0
        self.picon_img.texture, self.picon_img.opacity = None, 0
        t = escape_markup(clean_epg_text(title, single_line=True))
        if not t.startswith("---"):
            t = f"--- {t} ---"
        self.text_lbl.text = f"[color=#66C7F5]»[/color]  [color=#B8C6D6][b]{t}[/b][/color]"
        self._set_selected(False)
        self._set_key_icon("none")

    def bind_channel(self, item, selected, epg_event, picon_manager, is_live=False, is_blocked=None, key_mode=None):
        self.is_marker = False
        sref = item.get("sref", "")
        name = clean_epg_text(item.get("name", ""), single_line=True)
        if key_mode is None:
            is_enc = bool(item.get("encrypted", False)) if is_blocked is None else bool(is_blocked)
            mode = "red" if is_enc else "none"
        else:
            mode = key_mode
            is_enc = (mode == "red")
        self.current_sref = sref
        self.num_lbl.width, self.bar_wrap.width, self.bar_wrap.opacity = dp(42), dp(42), 1
        self.picon_wrap.width, self.picon_wrap.opacity = dp(48), 1
        self.num_lbl.text = str(item.get("num", 0))
        self.num_lbl.color = C_CYAN if selected else C_WHITE
        self._set_key_icon(mode)

        epg_title = ""
        if epg_event and epg_event.get("title"):
            epg_title = clean_epg_text(epg_event.get("title", ""), single_line=True)
            self.progress.set_progress(epg_event.get("_progress", 0.0), visible=True)
        else:
            self.progress.set_progress(0.0, visible=False)

        tm = getattr(self, "_theme", None)
        if tm is not None:
            ch_hex = tm.hex_color("accent") if selected else tm.hex_color("text_primary")
            epg_hex = tm.hex_color("accent_secondary") if selected else tm.hex_color("text_secondary")
            dot_hex = tm.hex_color("live_dot")
            self.num_lbl.color = tm.color("accent") if selected else tm.color("text_primary")
        else:
            ch_hex, epg_hex = ("#5CC8FF", "#73B9D9") if selected else ("#F2F5FA", "#A6B0BD")
            dot_hex = "#4CE08A"
        live_dot = f"[color={dot_hex}]● [/color]" if (is_live and not is_enc) else ""
        sn, se = escape_markup(name), escape_markup(epg_title)
        self.text_lbl.text = f"{live_dot}[color={ch_hex}]{sn}[/color]" + (f"  [color={epg_hex}]{se}[/color]" if se else "")
        self._set_selected(selected)

        self.picon_img.texture, self.picon_img.opacity = None, 0
        picon_manager.get_picon(sref, name, self._on_picon_ready)

    def apply_theme(self, tm):
        self._theme = tm
        if not tm:
            return
        self._sel_rect.radius = [dp(tm.metric("radius_item", 5.0))]
        self.progress._framed = not tm.is_frameless()
        self.progress._redraw()
        self.num_lbl.font_size = sp(tm.font_size(14.0 if tm.layout_mode() == "compact_telemetry" else 14.5))
        self.text_lbl.font_size = sp(tm.font_size(14.0 if tm.layout_mode() == "compact_telemetry" else 15.0))
        if tm.layout_mode() == "compact_telemetry":
            self.padding = (dp(6), dp(1))
            self.spacing = dp(6)
        elif tm.layout_mode() in ("modern_ott", "frameless_glass"):
            self.padding = (dp(12), dp(3))
            self.spacing = dp(10)
        else:
            self.padding = (dp(8), dp(2))
            self.spacing = dp(8)

    def _on_picon_ready(self, sref, tex):
        if sref == self.current_sref and not self.is_marker:
            self.picon_img.texture = tex
            self.picon_img.opacity = 1 if tex else 0

    def _set_selected(self, sel):
        tm = getattr(self, "_theme", None)
        if tm is not None:
            self._sel_col.rgba = tm.color("bg_sel") if sel else (0, 0, 0, 0)
            ac = tm.color("accent")
            if tm.is_frameless():
                self._line_col.rgba = (0, 0, 0, 0)
                self._acc_col.rgba = ac if sel else (0, 0, 0, 0)
            else:
                self._line_col.rgba = (ac[0], ac[1], ac[2], 0.62) if sel else (0, 0, 0, 0)
                self._acc_col.rgba = (0, 0, 0, 0)
        else:
            self._sel_col.rgba = C_SEL_BG if sel else (0, 0, 0, 0)
            self._line_col.rgba = (0.35, 0.72, 0.95, 0.55) if sel else (0, 0, 0, 0)
            self._acc_col.rgba = (0, 0, 0, 0)


class PiconTileWidget(ButtonBehavior, BoxLayout):
    """Ultralekki kafelek kanału dla skórki Picon Wall (stała pula — 60 FPS na Android TV)."""
    def __init__(self, slot_idx, on_slot_click, **kwargs):
        super().__init__(orientation="vertical", padding=(dp(8), dp(6)), spacing=dp(4), **kwargs)
        self.slot_idx = slot_idx
        self.on_slot_click = on_slot_click
        self.current_sref = ""
        self.is_marker = False
        self._theme = None
        self._r = dp(10)

        with self.canvas.before:
            self._bg_col = Color(0.050, 0.055, 0.086, 0.94)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0.250, 0.300, 0.440, 0.45)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=1.1)
        self.bind(pos=self._redraw, size=self._redraw)

        self.picon_img = Image(allow_stretch=True, keep_ratio=True, opacity=0, size_hint_y=0.68)
        self.add_widget(self.picon_img)

        self.progress = GradientProgressBar(framed=False, size_hint_y=None, height=dp(4))
        self.add_widget(self.progress)

        self.title_lbl = make_label("", 12.5, C_WHITE, halign="center", bold=True, markup=True,
                                    size_hint_y=None, height=dp(20))
        self.add_widget(self.title_lbl)

    def _redraw(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)

    def apply_theme(self, tm):
        self._theme = tm
        if not tm:
            return
        self._r = dp(tm.metric("radius_item", 10.0))
        self._bg_rect.radius = [self._r]
        self.title_lbl.font_size = sp(tm.font_size(12.0))
        self._redraw()

    def on_release(self):
        if not self.is_marker and self.current_sref:
            self.on_slot_click(self.slot_idx)

    def bind_empty(self):
        self.current_sref = ""
        self.is_marker = False
        self.picon_img.texture = None
        self.picon_img.opacity = 0
        self.progress.set_progress(0.0, visible=False)
        self.title_lbl.text = ""
        self._bg_col.rgba = (0, 0, 0, 0)
        self._bd_col.rgba = (0, 0, 0, 0)

    def bind_marker(self, title):
        self.current_sref = ""
        self.is_marker = True
        self.picon_img.texture = None
        self.picon_img.opacity = 0
        self.progress.set_progress(0.0, visible=False)
        t = escape_markup(clean_epg_text(title, single_line=True))
        ac_hex = self._theme.hex_color("accent") if self._theme else "#66C7F5"
        self.title_lbl.text = f"[color={ac_hex}][b]» {t}[/b][/color]"
        self._bg_col.rgba = self._theme.color("bg_panel", 0.55) if self._theme else (0.03, 0.035, 0.05, 0.55)
        self._bd_col.rgba = self._theme.color("border_sub") if self._theme else (0.25, 0.30, 0.44, 0.45)
        self._bd_line.width = 1.0

    def bind_channel(self, item, selected, epg_event, picon_manager, is_live=False, is_blocked=None, key_mode=None):
        self.is_marker = False
        sref = item.get("sref", "")
        name = clean_epg_text(item.get("name", ""), single_line=True)
        num = item.get("num", 0)
        self.current_sref = sref
        is_enc = (key_mode == "red")

        if epg_event and epg_event.get("title"):
            self.progress.set_progress(epg_event.get("_progress", 0.0), visible=True)
        else:
            self.progress.set_progress(0.0, visible=False)

        tm = self._theme
        if tm is not None:
            ch_hex = tm.hex_color("accent") if selected else tm.hex_color("text_primary")
            dot_hex = tm.hex_color("live_dot")
            if selected:
                self._bg_col.rgba = tm.color("bg_sel")
                self._bd_col.rgba = tm.color("accent")
                self._bd_line.width = 2.0
            else:
                self._bg_col.rgba = tm.color("bg_card")
                self._bd_col.rgba = tm.color("border_sub")
                self._bd_line.width = 1.0
        else:
            ch_hex, dot_hex = ("#5CC8FF" if selected else "#F2F5FA"), "#4CE08A"
            self._bg_col.rgba = C_SEL_BG if selected else (0.05, 0.055, 0.086, 0.94)
            self._bd_col.rgba = C_CYAN if selected else (0.25, 0.30, 0.44, 0.45)
            self._bd_line.width = 2.0 if selected else 1.0

        prefix = ""
        if is_live and not is_enc:
            prefix = f"[color={dot_hex}]● [/color]"
        elif key_mode == "green":
            prefix = "[color=#3DE07A]◆ [/color]"
        elif key_mode == "red":
            prefix = "[color=#F0383D]✖ [/color]"
        self.title_lbl.text = f"{prefix}[color={ch_hex}]{num}. {escape_markup(name)}[/color]"

        self.picon_img.texture = None
        self.picon_img.opacity = 0
        picon_manager.get_picon(sref, name, self._on_picon_ready)

    def _on_picon_ready(self, sref, tex):
        if sref == self.current_sref and not self.is_marker:
            self.picon_img.texture = tex
            self.picon_img.opacity = 1 if tex else 0


class EPGTableRow(ButtonBehavior, BoxLayout):
    def __init__(self, idx, on_click, theme=None, **kwargs):
        super().__init__(orientation="horizontal", size_hint_y=None, height=dp(34),
                         padding=(dp(10), dp(2)), spacing=dp(8), **kwargs)
        self.idx, self.on_click, self._theme = idx, on_click, theme
        is_fl = bool(theme and theme.is_frameless())
        rad = dp(theme.metric("radius_item", 3.0) if is_fl else 5.0)
        with self.canvas.before:
            self._bg = Color(0, 0, 0, 0)
            self._rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[rad])
            self._ln_col = Color(0, 0, 0, 0) if is_fl else Color(0.18, 0.22, 0.28, 0.35)
            self._ln = Rectangle(pos=self.pos, size=(self.width, dp(1)))
            self._acc_col = Color(0, 0, 0, 0)
            self._acc_bar = RoundedRectangle(pos=self.pos, size=(dp(3.5), 0), radius=[dp(1.0)])
        self.bind(pos=self._redraw, size=self._redraw)

        self.col1 = make_label("", 13.5, C_GRAY, size_hint_x=None, width=dp(80), shorten=False)
        self.col2 = make_label("", 13.5, C_CYAN, size_hint_x=None, width=dp(100), shorten=False)
        self.col3 = make_label("", 14, C_WHITE, markup=True)
        self.col4 = make_label("", 13, C_MUTED, halign="right", size_hint_x=None, width=dp(64), shorten=False)
        for c in (self.col1, self.col2, self.col3, self.col4):
            self.add_widget(c)

    def _redraw(self, *args):
        self._rect.pos, self._rect.size = self.pos, self.size
        self._ln.pos, self._ln.size = (self.x + dp(4), self.y), (max(0, self.width - dp(8)), dp(1))
        ah = max(0, self.height - dp(10))
        self._acc_bar.pos = (self.x + dp(2), self.y + dp(5))
        self._acc_bar.size = (dp(3.5), ah)

    def on_release(self):
        self.on_click(self.idx)

    def set_selected(self, sel):
        tm = self._theme
        if tm and tm.is_frameless():
            self._ln_col.rgba = (0, 0, 0, 0)
            if sel:
                self._bg.rgba = tm.color("bg_sel")
                self._acc_col.rgba = tm.color("accent")
            else:
                self._bg.rgba = (1.0, 1.0, 1.0, 0.03 if self.idx % 2 == 0 else 0.0)
                self._acc_col.rgba = (0, 0, 0, 0)
            return
        self._acc_col.rgba = (0, 0, 0, 0)
        if sel:
            self._bg.rgba, self._ln_col.rgba = (0.12, 0.24, 0.38, 0.92), (0.35, 0.72, 0.95, 0.65)
        else:
            self._bg.rgba = (0.04, 0.05, 0.07, 0.35 if self.idx % 2 == 0 else 0.0)
            self._ln_col.rgba = (0.18, 0.22, 0.28, 0.25)


class BouquetModal(ModalView):
    """Menu bukietów i kolorowych opcji — otwiera się po stronie listy, nie zasłania aktywnego PIG."""
    def __init__(self, bouquets, current_idx, current_pig_mode, on_select, on_pig,
                 on_toggle_pig_mode, on_epg, on_refresh, on_settings, on_exit,
                 on_recordings=None, on_nas_nfs=None, on_timers=None, on_cycle_skin=None,
                 on_cycle_infobar=None, on_clear_picons=None, on_clear_zzpicons=None, on_clear_bigpicons=None,
                 current_skin_name="", current_infobar_name="", open_on_left=False, theme=None, **kwargs):
        pos_h = {"x": 0.015, "center_y": 0.5} if open_on_left else {"right": 0.98, "center_y": 0.5}
        w_hint = 0.54 if open_on_left else 0.58
        super().__init__(
            size_hint=(w_hint, 0.88),
            pos_hint=pos_h,
            background_color=(0, 0, 0, 0.55),
            **kwargs,
        )
        self.opened_at = time.monotonic()
        self.bouquets = bouquets
        self.actions = [
            (
                ">  Nagrania (HDD / NAS)", on_recordings or (lambda: None),
                (0.06, 0.16, 0.22, 0.94), (0.26, 0.64, 0.86, 0.72),
                (0.38, 0.82, 1.00, 1), (0.74, 0.94, 1.00, 1), (0.12, 0.34, 0.50, 0.98),
            ),
            (
                ">  Odtwarzaj z NAS (NFS)", on_nas_nfs or (lambda: None),
                (0.16, 0.12, 0.04, 0.94), (0.76, 0.56, 0.18, 0.75),
                (0.98, 0.78, 0.28, 1), (1.00, 0.92, 0.68, 1), (0.34, 0.24, 0.07, 0.98),
            ),
            (
                ">  Zaplanowane Timery", on_timers or (lambda: None),
                (0.10, 0.16, 0.10, 0.94), (0.36, 0.68, 0.36, 0.72),
                (0.46, 0.88, 0.48, 1), (0.78, 0.98, 0.78, 1), (0.16, 0.36, 0.18, 0.98),
            ),
            (
                f">  Skórka: {current_skin_name or 'Classic E2 FHD'}  (zmień)", on_cycle_skin or (lambda: None),
                (0.16, 0.09, 0.22, 0.94), (0.64, 0.38, 0.86, 0.72),
                (0.82, 0.56, 1.00, 1), (0.92, 0.82, 1.00, 1), (0.30, 0.16, 0.46, 0.98),
            ),
            (
                f">  Infobar: {current_infobar_name or 'Podstawowy'}  (zmień)", on_cycle_infobar or (lambda: None),
                (0.06, 0.15, 0.24, 0.94), (0.28, 0.66, 0.92, 0.75),
                (0.42, 0.84, 1.00, 1), (0.76, 0.94, 1.00, 1), (0.12, 0.34, 0.54, 0.98),
            ),
            (
                ">  Podgląd PIP (bieżący kanał)", on_pig,
                (0.17, 0.14, 0.04, 0.94), (0.65, 0.52, 0.14, 0.70),
                (0.95, 0.78, 0.22, 1), (0.98, 0.89, 0.55, 1), (0.34, 0.26, 0.07, 0.98),
            ),
            (
                f">  Tryb PIP: {pig_mode_label(current_pig_mode)}", on_toggle_pig_mode,
                (0.05, 0.17, 0.12, 0.94), (0.20, 0.62, 0.44, 0.70),
                (0.28, 0.85, 0.58, 1), (0.64, 0.96, 0.78, 1), (0.09, 0.34, 0.24, 0.98),
            ),
            (
                ">  Pełny EPG (bieżący kanał)", on_epg,
                (0.05, 0.13, 0.20, 0.94), (0.24, 0.58, 0.78, 0.70),
                (0.35, 0.78, 0.98, 1), (0.70, 0.91, 1.00, 1), (0.10, 0.30, 0.46, 0.98),
            ),
            (
                ">  Odśwież listę bukietów", on_refresh,
                (0.12, 0.09, 0.21, 0.94), (0.48, 0.38, 0.78, 0.70),
                (0.68, 0.56, 0.98, 1), (0.85, 0.79, 1.00, 1), (0.24, 0.18, 0.44, 0.98),
            ),
            (
                ">  Ustawienia IP, skórek, AFR i PIP", on_settings,
                (0.19, 0.11, 0.05, 0.94), (0.72, 0.44, 0.18, 0.70),
                (0.96, 0.60, 0.24, 1), (1.00, 0.82, 0.60, 1), (0.38, 0.21, 0.08, 0.98),
            ),
            (
                ">  Czyszczenie pikon w cache", on_clear_picons or (lambda: None),
                (0.18, 0.13, 0.06, 0.94), (0.68, 0.48, 0.20, 0.70),
                (0.96, 0.72, 0.28, 1), (1.00, 0.88, 0.62, 1), (0.36, 0.24, 0.09, 0.98),
            ),
            (
                ">  Czyszczenie zzpikon w cache", on_clear_zzpicons or (lambda: None),
                (0.17, 0.11, 0.07, 0.94), (0.66, 0.42, 0.22, 0.70),
                (0.96, 0.62, 0.30, 1), (1.00, 0.84, 0.62, 1), (0.36, 0.21, 0.10, 0.98),
            ),
            (
                ">  Czyszczenie BIG pikon w cache", on_clear_bigpicons or (lambda: None),
                (0.16, 0.10, 0.08, 0.94), (0.64, 0.38, 0.24, 0.70),
                (0.96, 0.56, 0.32, 1), (1.00, 0.82, 0.64, 1), (0.35, 0.19, 0.11, 0.98),
            ),
            (
                "⬆  Aktualizacja aplikacji z GitHub", lambda: App.get_running_app().check_for_updates(),
                (0.05, 0.10, 0.18, 0.94), (0.20, 0.48, 0.72, 0.70),
                (0.30, 0.65, 0.95, 1), (0.65, 0.85, 1.00, 1), (0.08, 0.28, 0.48, 0.98),
            ),
            (
                "✕  Zamknij aplikację", on_exit,
                (0.24, 0.06, 0.07, 0.95), (0.76, 0.22, 0.24, 0.80),
                (0.96, 0.28, 0.28, 1), (1.00, 0.66, 0.66, 1), (0.56, 0.12, 0.14, 0.98),
            ),
        ]
        self.on_select = on_select
        self.sel_idx = max(0, min(current_idx, len(bouquets) + len(self.actions) - 1))
        self.rows = []
        self.row_styles = []

        self._theme = theme
        is_fl = bool(theme and theme.is_frameless())
        frame = EnigmaFrame(
            bg=(0.045, 0.065, 0.105, 0.90) if is_fl else (0.03, 0.04, 0.06, 0.98),
            border=(0, 0, 0, 0) if is_fl else C_CYAN,
            radius=5 if is_fl else 12,
            lw=0.0 if is_fl else 1.3,
            orientation="vertical", padding=dp(16), spacing=dp(8),
        )
        frame.add_widget(make_label("BUKIETY I MENU PILOTEM", 17, C_CYAN, bold=True, size_hint_y=None, height=dp(26)))

        self.scroll = ScrollView(bar_width=dp(4), bar_color=C_CYAN)
        box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(4))
        box.bind(minimum_height=box.setter("height"))

        for idx, b in enumerate(bouquets):
            cnt = sum(1 for c in b.get("subservices", []) if not c.get("servicereference", "").startswith("1:64:"))
            bname = clean_epg_text(b.get("servicename", "Bukiet"), single_line=True)
            row = self._make_row(f"{bname}   ({cnt})", idx)
            box.add_widget(row)
            self.rows.append(row)
            self.row_styles.append(None)

        sep_lbl = make_label("--  OPCJE I USTAWIENIA APLIKACJI  --", 12, C_CYAN, halign="center",
                             bold=True, size_hint_y=None, height=dp(24))
        box.add_widget(sep_lbl)

        for a_idx, spec in enumerate(self.actions):
            row = self._make_row(spec[0], len(bouquets) + a_idx)
            box.add_widget(row)
            self.rows.append(row)
            self.row_styles.append(spec[2:])

        self.scroll.add_widget(box)
        frame.add_widget(self.scroll)
        frame.add_widget(make_label("Góra/Dół = wybór  |  OK = zatwierdź  |  Wstecz = zamknij menu",
                                    12.5, C_MUTED, halign="center", size_hint_y=None, height=dp(22)))
        self.add_widget(frame)
        self._refresh()

    def _make_row(self, text, idx):
        btn = PillButton(text=text, accent=(0, 0, 0, 0), font_size=14.5, size_hint_y=None, height=dp(38))
        btn.lbl.halign = "left"
        btn.padding = (dp(14), dp(4))
        btn.bind(on_release=lambda *a: self._activate(idx))
        return btn

    def _refresh(self):
        is_fl = bool(self._theme and self._theme.is_frameless())
        for i, r in enumerate(self.rows):
            st = self.row_styles[i]
            r._r = dp(2.5 if is_fl else 7)
            r._bg_rect.radius = [r._r]
            if i == self.sel_idx:
                if st is not None:
                    _, _, acc, _, bg_foc = st
                    r._bg_col.rgba = (bg_foc[0], bg_foc[1], bg_foc[2], 0.72) if is_fl else bg_foc
                    r._bd_col.rgba = (0, 0, 0, 0) if is_fl else acc
                    r._acc_col.rgba = acc
                    r._bd_line.width = 0.01 if is_fl else 1.8
                else:
                    r._bg_col.rgba = self._theme.color("bg_focus") if is_fl else C_FOCUS_BG
                    r._bd_col.rgba = (0, 0, 0, 0) if is_fl else C_CYAN
                    r._acc_col.rgba = self._theme.color("accent") if is_fl else C_CYAN
                    r._bd_line.width = 0.01 if is_fl else 1.6
                r.lbl.color = (1, 1, 1, 1)
            else:
                if st is not None:
                    bg_id, bd_id, acc, txt_id, _ = st
                    r._bg_col.rgba = (bg_id[0], bg_id[1], bg_id[2], 0.34) if is_fl else bg_id
                    r._bd_col.rgba = (0, 0, 0, 0) if is_fl else bd_id
                    r._acc_col.rgba = acc
                    r._bd_line.width = 0.01 if is_fl else 1.1
                    r.lbl.color = txt_id
                else:
                    r._bg_col.rgba = (1.0, 1.0, 1.0, 0.05) if is_fl else (0.06, 0.075, 0.10, 0.8)
                    r._bd_col.rgba = (0, 0, 0, 0) if is_fl else (0.2, 0.23, 0.28, 0.4)
                    r._acc_col.rgba = (0, 0, 0, 0)
                    r._bd_line.width = 0.01 if is_fl else 1.0
                    r.lbl.color = C_GRAY
        if self.rows:
            self.scroll.scroll_to(self.rows[self.sel_idx], padding=dp(24), animate=False)

    def _activate(self, idx):
        self.dismiss()
        if idx < len(self.bouquets):
            self.on_select(idx)
        else:
            a_idx = idx - len(self.bouquets)
            if 0 <= a_idx < len(self.actions):
                self.actions[a_idx][1]()

    def handle_key(self, key):
        if key == 273:
            self.sel_idx = (self.sel_idx - 1) % len(self.rows)
            self._refresh()
            return True
        if key == 274:
            self.sel_idx = (self.sel_idx + 1) % len(self.rows)
            self._refresh()
            return True
        if key in (13, 271, 23):
            self._activate(self.sel_idx)
            return True
        if key in (27, 276):
            self.dismiss()
            return True
        return False


# =============================================================================
# EKRANY APLIKACJI
# =============================================================================
class SettingsScreen(Screen):
    """Konfiguracja v1.9: Dekoder podstawowy/zapasowy, E2iStreamProxy, pikony, PIP, deinterlace 25i->50p i tryb pilota."""
    KB_MODES = ["123", "abc", "ABC", "#@!"]
    KB_LAYOUTS = {
        "123": [
            ["1", "2", "3"],
            ["4", "5", "6"],
            ["7", "8", "9"],
            [".", "0", "⌫"],
        ],
        "abc": [
            ["a", "b", "c", "d", "e", "f", "g", "h"],
            ["i", "j", "k", "l", "m", "n", "o", "p"],
            ["q", "r", "s", "t", "u", "v", "w", "x"],
            ["y", "z", "/", "_", "-", ".", "SPC", "⌫"],
        ],
        "ABC": [
            ["A", "B", "C", "D", "E", "F", "G", "H"],
            ["I", "J", "K", "L", "M", "N", "O", "P"],
            ["Q", "R", "S", "T", "U", "V", "W", "X"],
            ["Y", "Z", "/", "_", "-", ".", "SPC", "⌫"],
        ],
        "#@!": [
            ["0", "1", "2", "3", "4", "5", "6", "7"],
            ["8", "9", "!", "@", "#", "$", "%", "^"],
            ["&", "*", "(", ")", "-", "_", "=", "+"],
            ["/", "\\", ":", ";", ".", ",", "?", "⌫"],
        ],
    }
    KB_ACTIONS = ["WYCZYŚĆ", "GOTOWE", "ZAPISZ"]

    # Dekoder podstawowy
    IDX_IP = 0
    IDX_USER = 1
    IDX_PASS = 2
    IDX_STREAM_AUTH = 3
    IDX_WEB_PORT = 4
    IDX_STREAM_PORT = 5
    # Dekoder zapasowy (opcjonalny)
    IDX_BACKUP_IP = 6
    IDX_BACKUP_USER = 7
    IDX_BACKUP_PASS = 8
    IDX_BACKUP_STREAM_AUTH = 9
    IDX_BACKUP_WEB_PORT = 10
    IDX_BACKUP_STREAM_PORT = 11
    # Serwer NAS (NFSv3 — opcjonalny, v3.3)
    IDX_NAS_IP = 12
    IDX_NAS_SHARE = 13
    IDX_NAS_PORT = 14
    IDX_NAS_UID = 15
    IDX_NAS_GID = 16
    # Opcje wspólne, tuner i zapping
    IDX_E2I_PORT = 17
    IDX_PICON = 18
    IDX_ZZPICON = 19
    IDX_BIGPICON = 20
    IDX_VIDEO_ENGINE = 21
    IDX_PIG_MODE = 22
    IDX_DEINTERLACE = 23
    IDX_AFR_MODE = 24
    IDX_REMOTE_MODE = 25
    IDX_ZAP_BEFORE_STREAM = 26
    IDX_AUTOSTART_LAST = 27
    IDX_QUICK_ZAP_BAR = 28
    IDX_LONG_OK_ACTION = 29
    IDX_LONG_UP_ACTION = 30
    IDX_LONG_DOWN_ACTION = 31
    IDX_LONG_OK_VOD_ACTION = 32
    IDX_LONG_UP_VOD_ACTION = 33
    IDX_LONG_DOWN_VOD_ACTION = 34
    # Wygląd, skórki, Infobar i HUD (v3.4)
    IDX_SKIN = 35
    IDX_INFOBAR_STYLE = 36
    IDX_INFOBAR_PICON_MODE = 37
    IDX_INFOBAR_TIMEOUT = 38
    IDX_HUD_STYLE = 39
    IDX_TOP_HUD = 40
    IDX_USER_SKIN = 41
    IDX_USER_SKIN_SLOT = 42
    IDX_EXPORT_SKIN = 43
    # Kopia zapasowa, cache i aktualizacje (v3.4)
    IDX_CONFIG_SYNC = 44
    IDX_CLEAR_PICONS = 45
    IDX_CLEAR_ZZPICONS = 46
    IDX_CLEAR_BIGPICONS = 47
    IDX_CHECK_UPDATE = 48
    # Przyciski dolne
    IDX_BTN_SAVE = 49
    IDX_BTN_CANCEL = 50
    IDX_BTN_EXIT = 51

    EDITABLE_FIELDS = (
        IDX_IP, IDX_USER, IDX_PASS, IDX_WEB_PORT, IDX_STREAM_PORT,
        IDX_BACKUP_IP, IDX_BACKUP_USER, IDX_BACKUP_PASS, IDX_BACKUP_WEB_PORT, IDX_BACKUP_STREAM_PORT,
        IDX_NAS_IP, IDX_NAS_SHARE, IDX_NAS_PORT, IDX_NAS_UID, IDX_NAS_GID,
        IDX_E2I_PORT, IDX_PICON, IDX_ZZPICON, IDX_BIGPICON,
    )
    NUMERIC_FIELDS = (
        IDX_IP, IDX_WEB_PORT, IDX_STREAM_PORT,
        IDX_BACKUP_IP, IDX_BACKUP_WEB_PORT, IDX_BACKUP_STREAM_PORT,
        IDX_NAS_IP, IDX_NAS_PORT, IDX_NAS_UID, IDX_NAS_GID,
        IDX_E2I_PORT,
    )
    IP_FIELDS = (IDX_IP, IDX_BACKUP_IP, IDX_NAS_IP)
    PORT_FIELDS = (
        IDX_WEB_PORT, IDX_STREAM_PORT,
        IDX_BACKUP_WEB_PORT, IDX_BACKUP_STREAM_PORT,
        IDX_NAS_PORT, IDX_E2I_PORT,
    )
    UID_GID_FIELDS = (IDX_NAS_UID, IDX_NAS_GID)
    CHECKBOX_FIELDS = (
        IDX_STREAM_AUTH, IDX_BACKUP_STREAM_AUTH,
        IDX_ZAP_BEFORE_STREAM, IDX_AUTOSTART_LAST, IDX_QUICK_ZAP_BAR,
        IDX_USER_SKIN,
    )

    FIELD_NAMES = {
        IDX_IP: "Adres IP dekodera podstawowego",
        IDX_USER: "Użytkownik OpenWebif dekodera podstawowego",
        IDX_PASS: "Hasło OpenWebif dekodera podstawowego",
        IDX_WEB_PORT: "Port OpenWebif dekodera podstawowego",
        IDX_STREAM_PORT: "Port strumienia dekodera podstawowego",
        IDX_BACKUP_IP: "Adres IP dekodera zapasowego",
        IDX_BACKUP_USER: "Użytkownik OpenWebif dekodera zapasowego",
        IDX_BACKUP_PASS: "Hasło OpenWebif dekodera zapasowego",
        IDX_BACKUP_WEB_PORT: "Port OpenWebif dekodera zapasowego",
        IDX_BACKUP_STREAM_PORT: "Port strumienia dekodera zapasowego",
        IDX_NAS_IP: "Adres IP serwera NAS (NFS)",
        IDX_NAS_SHARE: "Ścieżka udziału NAS (NFS)",
        IDX_NAS_PORT: "Port serwera NAS (NFS)",
        IDX_NAS_UID: "NAS NFS UID (domyślnie 0)",
        IDX_NAS_GID: "NAS NFS GID (domyślnie 0)",
        IDX_E2I_PORT: "Port E2iStreamProxy (0=wył)",
        IDX_PICON: "Ścieżka pikon (lista 220×132) w dekoderze",
        IDX_ZZPICON: "Ścieżka zzpikon (400×170) w dekoderze",
        IDX_BIGPICON: "Ścieżka BIG pikon (400×240) w dekoderze",
    }

    def __init__(self, video_backend, **kwargs):
        super().__init__(**kwargs)
        self.video_backend = video_backend
        self.zone = "fields"
        self.field_idx = 0
        self.active_edit_idx = 0
        self.kb_mode = "123"
        self.pad_r, self.pad_c = 1, 0
        self.picon_options = list(PICON_PRESETS)
        self.zzpicon_options = list(ZZPICON_PRESETS)
        self.bigpicon_options = list(BIGPICON_PRESETS)
        self.nas_share_options = list(NAS_NFS_SHARE_PRESETS)
        self._pending_focus_idx = None
        self.video_engine_key = "vlc"
        self.pig_mode_key = "follow"
        self.deinterlace_mode_key = "off"
        self.afr_mode_key = "auto"
        self.skin_id_key = "classic_e2"
        self.infobar_style_key = "auto"
        self.infobar_picon_mode_key = "picon"
        self.infobar_timeout_key = "default"
        self.hud_style_key = "full"
        self.hud_mode_key = "off"
        self.user_skin_slot_key = "default"
        self.available_user_skins = {}
        self.long_ok_action_key = "hud"
        self.long_up_action_key = "off"
        self.long_down_action_key = "audio"
        self.long_ok_vod_action_key = "hud"
        self.long_up_vod_action_key = "off"
        self.long_down_vod_action_key = "audio"
        self.remote_mode_key = "android"
        self._custom_keymap_edited = False
        self.custom_keymap_draft = dict(DEFAULT_CUSTOM_KEYMAP_ANDROID)
        self.active_modal = None
        self.pad_rows_btns = []
        self.pad_rows_keys = []

        outer = BoxLayout(orientation="vertical", padding=(dp(18), dp(10)))
        self._theme = None
        card = EnigmaFrame(
            bg=(0.032, 0.042, 0.064, 1), border=C_CYAN, radius=14, lw=1.3,
            orientation="vertical", padding=(dp(14), dp(9)), spacing=dp(6),
        )
        self._card = card

        hdr = BoxLayout(size_hint_y=None, height=dp(24), spacing=dp(12))
        hdr.add_widget(make_label(f"Konfiguracja dekodera Enigma2  (v{APP_VERSION})", 17.5, C_CYAN, bold=True, size_hint_x=0.52))
        hdr.add_widget(make_label(
            "Pilot: Góra/Dół pole (przewija)  •  OK/Prawo edytuj  •  Wstecz = powrót",
            11.5, C_GRAY, halign="right", size_hint_x=0.48,
        ))
        card.add_widget(hdr)

        body = BoxLayout(orientation="horizontal", spacing=dp(12))

        # === LEWA KOLUMNA: PRZEWIJANA LISTA PÓL KONFIGURACJI ===
        left_col = BoxLayout(orientation="vertical", size_hint_x=0.51, spacing=dp(4))

        self.fields_scroll = ScrollView(
            bar_width=dp(4),
            bar_color=C_CYAN,
            bar_inactive_color=(0.24, 0.34, 0.44, 0.55),
            scroll_type=["bars", "content"],
            do_scroll_x=False,
        )
        fields_box = BoxLayout(
            orientation="vertical",
            size_hint_y=None,
            spacing=dp(5),
            padding=(0, dp(2), dp(6), dp(4)),
        )
        fields_box.bind(minimum_height=fields_box.setter("height"))

        field_h = dp(48)
        chk_h = dp(38)

        # --- Sekcja 1: Dekoder podstawowy ---
        self.ip_field = TVSettingField(
            "Adres IP dekodera podstawowego", "192.168.1.50", "[OK / ►] wpisz",
            size_hint_y=None, height=field_h,
        )
        self.user_field = TVSettingField(
            "Użytkownik OpenWebif dekodera podstawowego", "", "[OK / ►] wpisz",
            empty_placeholder="(opcjonalny — bez logowania)",
            size_hint_y=None, height=field_h,
        )
        self.pass_field = TVSettingField(
            "Hasło OpenWebif dekodera podstawowego", "", "[OK / ►] wpisz",
            empty_placeholder="(opcjonalne — bez hasła)", is_password=True,
            size_hint_y=None, height=field_h,
        )
        self.stream_auth_field = TVCheckboxField(
            "Autoryzacja strumienia dekodera podstawowego", checked=False,
            size_hint_y=None, height=chk_h,
        )
        self.web_field = TVSettingField(
            "Port OpenWebif dekodera podstawowego", "80", "[OK / ►] wpisz",
            empty_placeholder="80 (domyślnie)",
            size_hint_y=None, height=field_h,
        )
        self.stream_field = TVSettingField(
            "Port strumienia dekodera podstawowego", "8001", "[OK / ►] wpisz",
            empty_placeholder="8001 (domyślnie)",
            size_hint_y=None, height=field_h,
        )

        # --- Sekcja 2: Dekoder zapasowy (opcjonalny) ---
        self.backup_ip_field = TVSettingField(
            "Adres IP dekodera zapasowego (opcjonalnie)", "", "[OK / ►] wpisz",
            empty_placeholder="(brak — tylko dekoder podstawowy)",
            size_hint_y=None, height=field_h,
        )
        self.backup_user_field = TVSettingField(
            "Użytkownik OpenWebif dekodera zapasowego", "", "[OK / ►] wpisz",
            empty_placeholder="(opcjonalny — bez logowania)",
            size_hint_y=None, height=field_h,
        )
        self.backup_pass_field = TVSettingField(
            "Hasło OpenWebif dekodera zapasowego", "", "[OK / ►] wpisz",
            empty_placeholder="(opcjonalne — bez hasła)", is_password=True,
            size_hint_y=None, height=field_h,
        )
        self.backup_stream_auth_field = TVCheckboxField(
            "Autoryzacja strumienia dekodera zapasowego", checked=False,
            size_hint_y=None, height=chk_h,
        )
        self.backup_web_field = TVSettingField(
            "Port OpenWebif dekodera zapasowego", "80", "[OK / ►] wpisz",
            empty_placeholder="80 (domyślnie)",
            size_hint_y=None, height=field_h,
        )
        self.backup_stream_field = TVSettingField(
            "Port strumienia dekodera zapasowego", "8001", "[OK / ►] wpisz",
            empty_placeholder="8001 (domyślnie)",
            size_hint_y=None, height=field_h,
        )

        # --- Sekcja 2b: Serwer NAS (NFSv3) ---
        self.nas_ip_field = TVSettingField(
            "Adres IP serwera NAS (NFS)", "", "[OK / ►] wpisz",
            empty_placeholder="Brak (wyłączone)",
            size_hint_y=None, height=field_h,
        )
        self.nas_share_field = TVSettingField(
            "Ścieżka udziału NAS (NFS)", "", "[OK/►] edytuj  [◄] preset",
            empty_placeholder="np. /volume1/Filmy",
            size_hint_y=None, height=field_h,
        )
        self.nas_port_field = TVSettingField(
            "Port serwera NAS (NFS)", DEFAULT_NAS_NFS_PORT, "[OK / ►] wpisz",
            empty_placeholder="2049 (domyślnie)",
            size_hint_y=None, height=field_h,
        )
        self.nas_uid_field = TVSettingField(
            "NAS NFS UID (użytkownik)", DEFAULT_NAS_NFS_UID, "[OK / ►] wpisz",
            empty_placeholder="0 (root/anon)",
            size_hint_y=None, height=field_h,
        )
        self.nas_gid_field = TVSettingField(
            "NAS NFS GID (grupa)", DEFAULT_NAS_NFS_GID, "[OK / ►] wpisz",
            empty_placeholder="0 (root/anon)",
            size_hint_y=None, height=field_h,
        )

        # --- Sekcja 3: Opcje wspólne ---
        self.e2i_proxy_field = TVSettingField(
            "Port E2iStreamProxy (8099, 0=wył)", DEFAULT_E2I_PROXY_PORT, "[OK / ►] wpisz",
            empty_placeholder="0 (wyłączone)",
            size_hint_y=None, height=field_h,
        )
        self.picon_field = TVSettingField(
            "Ścieżka pikon (lista 220×132) w dekoderze", DEFAULT_PICON_DIR, "[OK/►] edytuj  [◄] preset",
            size_hint_y=None, height=field_h,
        )
        self.zzpicon_field = TVSettingField(
            "Ścieżka zzpikon (400×170) w dekoderze", DEFAULT_ZZPICON_DIR, "[OK/►] edytuj  [◄] preset",
            size_hint_y=None, height=field_h,
        )
        self.bigpicon_field = TVSettingField(
            "Ścieżka BIG pikon (400×240) w dekoderze", DEFAULT_BIGPICON_DIR, "[OK/►] edytuj  [◄] preset",
            size_hint_y=None, height=field_h,
        )
        self.video_engine_field = TVSettingField(
            "Silnik wideo (odtwarzacz)", video_engine_label("vlc"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.pig_field = TVSettingField(
            "Tryb podglądu PIP na liście", pig_mode_label("follow"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.deinterlace_field = TVSettingField(
            "Konwertuj 25i na 50p (deinterlace — tylko LibVLC)", deinterlace_mode_label("off"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.afr_field = TVSettingField(
            "Auto Frame Rate (AFR 50/60 Hz)", afr_mode_label("auto"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.remote_field = TVSettingField(
            "Tryb sterowania pilotem", remote_mode_label("android"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.zap_before_field = TVCheckboxField(
            "Zapuj dekoder przed streamem (1 tuner)", checked=False,
            on_text="WŁ (/api/zap)", off_text="WYŁ (domyślnie)",
            size_hint_y=None, height=chk_h,
        )
        self.autostart_last_field = TVCheckboxField(
            "Autostart ostatniego kanału na pełnym ekranie", checked=False,
            on_text="WŁ (start TV)", off_text="WYŁ (lista)",
            size_hint_y=None, height=chk_h,
        )
        self.quick_zap_field = TVCheckboxField(
            "Mini-infobar podczas szybkiego zappingu (CH±)", checked=True,
            on_text="WŁ (dyskretny)", off_text="WYŁ (pełny bar)",
            size_hint_y=None, height=chk_h,
        )
        self.long_ok_field = TVSettingField(
            "Długie przytrzymanie OK (TV pełny ekran)", long_ok_action_label("hud"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.long_up_field = TVSettingField(
            "Długie przytrzymanie GÓRA (TV pełny ekran)", long_tv_action_label("off", default="off"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.long_down_field = TVSettingField(
            "Długie przytrzymanie DÓŁ (TV pełny ekran)", long_tv_action_label("audio", default="audio"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.long_ok_vod_field = TVSettingField(
            "Długie przytrzymanie OK (NAS / VOD)", long_ok_vod_action_label("hud"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.long_up_vod_field = TVSettingField(
            "Długie przytrzymanie GÓRA (NAS / VOD)", long_vod_action_label("off", default="off"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.long_down_vod_field = TVSettingField(
            "Długie przytrzymanie DÓŁ (NAS / VOD)", long_vod_action_label("audio", default="audio"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.skin_field = TVSettingField(
            "Skórka wizualna (5 stylów)", skin_label("classic_e2"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.infobar_style_field = TVSettingField(
            "Styl dolnego Infobaru (6 stylów)", infobar_style_label("auto"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.infobar_picon_mode_field = TVSettingField(
            "Pikony w Infobarze MetrixHD / Glass", infobar_picon_mode_label("picon"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.infobar_timeout_field = TVSettingField(
            "Czas wyświetlania infobara", infobar_timeout_label("default"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.hud_style_field = TVSettingField(
            "Styl nakładki HUD (Pełny / Maxi / Mini)", hud_style_label("full"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.hud_field = TVSettingField(
            "HUD przy starcie pełnego ekranu", hud_mode_label("off"), "[OK / ◄ ►] zmień",
            size_hint_y=None, height=field_h,
        )
        self.user_skin_field = TVCheckboxField(
            "Własny motyw skin_userXX.json", checked=True,
            on_text="WŁ (aktywny)", off_text="WYŁ",
            size_hint_y=None, height=chk_h,
        )
        self.user_skin_slot_field = TVSettingField(
            "Wybór pliku skórki (skin_user01–16.json)", user_skin_slot_label("default"), "[◄ ►] numer  [OK] załaduj",
            size_hint_y=None, height=field_h,
        )
        self.export_skin_field = TVSettingField(
            "Szablon skin_userXX.json (eksport / przeładuj)", "Naciśnij OK — zapisz szablon", "[OK] zapisz  [◄] przeładuj",
            size_hint_y=None, height=field_h,
        )
        self.config_sync_field = TVSettingField(
            "Eksport / Import ustawień i skórek (JSON / QR / LAN)", "Kopia ustawień oraz skin_user01–16.json przez QR/LAN", "[OK] otwórz",
            size_hint_y=None, height=field_h,
        )
        self.clear_picons_field = TVSettingField(
            "Czyszczenie pikon w cache", "Usuwa zbuforowane pikony z pamięci aplikacji", "[OK] wyczyść",
            size_hint_y=None, height=field_h,
        )
        self.clear_zzpicons_field = TVSettingField(
            "Czyszczenie zzpikon w cache", "Usuwa zbuforowane zzpikony (400×170) z pamięci aplikacji", "[OK] wyczyść",
            size_hint_y=None, height=field_h,
        )
        self.clear_bigpicons_field = TVSettingField(
            "Czyszczenie BIG pikon w cache", "Usuwa zbuforowane BIG pikony (400×240) z pamięci aplikacji", "[OK] wyczyść",
            size_hint_y=None, height=field_h,
        )
        self.check_update_field = TVSettingField(
            "Aktualizacja aplikacji z GitHub", f"Bieżąca wersja: v{APP_VERSION} (OTA)", "[OK] sprawdź",
            size_hint_y=None, height=field_h,
        )

        self.fields = [
            self.ip_field,
            self.user_field,
            self.pass_field,
            self.stream_auth_field,
            self.web_field,
            self.stream_field,
            self.backup_ip_field,
            self.backup_user_field,
            self.backup_pass_field,
            self.backup_stream_auth_field,
            self.backup_web_field,
            self.backup_stream_field,
            self.nas_ip_field,
            self.nas_share_field,
            self.nas_port_field,
            self.nas_uid_field,
            self.nas_gid_field,
            self.e2i_proxy_field,
            self.picon_field,
            self.zzpicon_field,
            self.bigpicon_field,
            self.video_engine_field,
            self.pig_field,
            self.deinterlace_field,
            self.afr_field,
            self.remote_field,
            self.zap_before_field,
            self.autostart_last_field,
            self.quick_zap_field,
            self.long_ok_field,
            self.long_up_field,
            self.long_down_field,
            self.long_ok_vod_field,
            self.long_up_vod_field,
            self.long_down_vod_field,
            self.skin_field,
            self.infobar_style_field,
            self.infobar_picon_mode_field,
            self.infobar_timeout_field,
            self.hud_style_field,
            self.hud_field,
            self.user_skin_field,
            self.user_skin_slot_field,
            self.export_skin_field,
            self.config_sync_field,
            self.clear_picons_field,
            self.clear_zzpicons_field,
            self.clear_bigpicons_field,
            self.check_update_field,
        ]

        section_headers = {
            self.IDX_IP: ("──  DEKODER PODSTAWOWY  ──", C_CYAN),
            self.IDX_BACKUP_IP: ("──  DEKODER ZAPASOWY (OPCJONALNIE)  ──", (1.0, 0.80, 0.30, 1)),
            self.IDX_NAS_IP: ("──  SERWER NAS (NFSv3 — OPCJONALNIE)  ──", (0.98, 0.78, 0.28, 1)),
            self.IDX_E2I_PORT: ("──  OPCJE WSPÓLNE, TUNER I ZAPPING  ──", C_MINT),
            self.IDX_SKIN: ("──  WYGLĄD, SKÓRKI, INFOBAR I HUD (v3.6)  ──", (0.76, 0.62, 1.0, 1)),
            self.IDX_CONFIG_SYNC: ("──  KOPIA ZAPASOWA, CACHE I AKTUALIZACJE  ──", (0.96, 0.72, 0.28, 1)),
        }
        for idx, fld in enumerate(self.fields):
            if idx in section_headers:
                sec_txt, sec_col = section_headers[idx]
                fields_box.add_widget(make_label(
                    sec_txt, 10.5, sec_col, halign="center", bold=True,
                    size_hint_y=None, height=dp(18), shorten=False,
                ))
            fld.bind(on_release=lambda *a, i=idx: self._on_field_click(i))
            fields_box.add_widget(fld)

        self.fields_scroll.add_widget(fields_box)
        left_col.add_widget(self.fields_scroll)

        self.status_lbl = make_label("", 12, C_ERROR, size_hint_y=None, height=dp(16))
        left_col.add_widget(self.status_lbl)

        btn_row = BoxLayout(spacing=dp(8), size_hint_y=None, height=dp(36))
        self.save_btn = PillButton(text="ZAPISZ", accent=C_MINT, font_size=13.5)
        self.save_btn.bind(on_release=self.save_and_connect)
        self.cancel_btn = PillButton(text="ANULUJ", accent=C_MUTED, font_size=13.5)
        self.cancel_btn.bind(on_release=self.go_back)
        self.exit_btn = PillButton(text="ZAMKNIJ", accent=C_ERROR, font_size=13.5)
        self.exit_btn.bind(on_release=lambda *a: App.get_running_app().exit_application())
        btn_row.add_widget(self.save_btn)
        btn_row.add_widget(self.cancel_btn)
        btn_row.add_widget(self.exit_btn)
        left_col.add_widget(btn_row)
        body.add_widget(left_col)

        # === PRAWA KOLUMNA: PRZEŁĄCZANA KLAWIATURA TV ===
        right_col = EnigmaFrame(
            bg=(0.022, 0.030, 0.048, 0.96), border=C_BORDER_SUB, radius=10,
            orientation="vertical", size_hint_x=0.49, padding=dp(9), spacing=dp(6),
        )
        self._right_col = right_col
        self.pad_title = make_label("Edycja: Adres IP dekodera podstawowego", 13, C_MINT, halign="center",
                                    bold=True, size_hint_y=None, height=dp(20))
        right_col.add_widget(self.pad_title)

        # Rząd 0: wybór trybu klawiatury (123 / abc / ABC / #@!)
        self.mode_bar = BoxLayout(orientation="horizontal", spacing=dp(5), size_hint_y=None, height=dp(34))
        self.mode_btns = []
        for idx, m_lbl in enumerate(self.KB_MODES):
            b = PillButton(text=m_lbl, accent=C_CYAN, font_size=13.5)
            b.padding = (dp(4), dp(2))
            b.bind(on_release=lambda *a, c=idx: self._on_pad_click(0, c))
            self.mode_bar.add_widget(b)
            self.mode_btns.append(b)
        right_col.add_widget(self.mode_bar)

        # Środek: dynamiczna siatka klawiszy (wiersze 1..4)
        self.keys_holder = BoxLayout(orientation="vertical")
        right_col.add_widget(self.keys_holder)

        # Dół (wiersz 5): zmniejszony rząd akcji WYCZYŚĆ / GOTOWE / ZAPISZ
        self.action_bar = BoxLayout(orientation="horizontal", spacing=dp(6), size_hint_y=None, height=dp(34))
        self.action_btns = []
        for idx, a_lbl in enumerate(self.KB_ACTIONS):
            acc = C_MINT if a_lbl == "ZAPISZ" else (C_CYAN if a_lbl == "GOTOWE" else C_ERROR)
            b = PillButton(text=a_lbl, accent=acc, font_size=12.5)
            b.padding = (dp(4), dp(2))
            b.bind(on_release=lambda *a, c=idx: self._on_pad_click(5, c))
            self.action_bar.add_widget(b)
            self.action_btns.append(b)
        right_col.add_widget(self.action_bar)

        body.add_widget(right_col)
        card.add_widget(body)
        outer.add_widget(card)
        self.add_widget(outer)

        self._rebuild_keyboard("123")

    def apply_theme(self, tm):
        self._theme = tm
        if not tm:
            return
        is_fl = tm.is_frameless()
        rad = tm.metric("radius_panel", 14.0)
        lw = tm.metric("border_width", 1.3)
        if is_fl:
            self._card.apply_theme_style(bg=tm.color("bg_panel"), border=(0, 0, 0, 0), radius=rad, lw=0.0)
            self._right_col.apply_theme_style(bg=tm.color("bg_card"), border=(0, 0, 0, 0), radius=max(2.0, rad - 1.5), lw=0.0)
        else:
            self._card.apply_theme_style(bg=(0.032, 0.042, 0.064, 1), border=C_CYAN, radius=14, lw=1.3)
            self._right_col.apply_theme_style(bg=(0.022, 0.030, 0.048, 0.96), border=C_BORDER_SUB, radius=10, lw=1.0)
        for fld in self.fields:
            if hasattr(fld, "set_frameless"):
                fld.set_frameless(is_fl)
        self._refresh_focus()

    def _rebuild_keyboard(self, mode):
        self.kb_mode = mode if mode in self.KB_LAYOUTS else "123"
        layout = self.KB_LAYOUTS[self.kb_mode]
        cols = len(layout[0])
        self.keys_holder.clear_widgets()
        grid = GridLayout(cols=cols, spacing=dp(5 if cols > 4 else 7))

        mid_btns = []
        for r_off, row_keys in enumerate(layout):
            r_idx = r_off + 1
            row_btns = []
            for c_idx, key_lbl in enumerate(row_keys):
                if cols <= 3:
                    fs = 19
                elif len(key_lbl) > 1:
                    fs = 12
                else:
                    fs = 15.5
                btn = PillButton(text=key_lbl, accent=(0, 0, 0, 0), font_size=fs)
                btn.padding = (dp(2), dp(2))
                btn.bind(on_release=lambda *a, rr=r_idx, cc=c_idx: self._on_pad_click(rr, cc))
                grid.add_widget(btn)
                row_btns.append(btn)
            mid_btns.append(row_btns)
        self.keys_holder.add_widget(grid)

        self.pad_rows_btns = [self.mode_btns] + mid_btns + [self.action_btns]
        self.pad_rows_keys = [list(self.KB_MODES)] + [list(r) for r in layout] + [list(self.KB_ACTIONS)]
        self.pad_r = max(0, min(self.pad_r, len(self.pad_rows_btns) - 1))
        self.pad_c = max(0, min(self.pad_c, len(self.pad_rows_btns[self.pad_r]) - 1))

    def _has_saved_ip(self):
        app = App.get_running_app()
        return bool(app and app.config_data.get("ip"))

    def on_pre_enter(self):
        app = App.get_running_app()
        cfg = app.config_data
        if is_e2iplayer_sref(getattr(self.video_backend, "current_sref", "")):
            active_ip = getattr(app.main_screen, "_active_stream_ip", "") or cfg.get("ip", "")
            notify_e2i_proxy_stop(cfg, ip_override=active_ip)
        app.main_screen._cancel_failover_monitor()
        app.main_screen._clear_direct_dash_state()
        self.video_backend.hide()

        self.ip_field.text = cfg.get("ip", "192.168.1.50")
        self.user_field.text = cfg.get("username", "")
        self.pass_field.text = cfg.get("password", "")
        self.stream_auth_field.checked = bool(cfg.get("stream_auth", False))
        self.web_field.text = str(cfg.get("web_port", "80") or "80")
        self.stream_field.text = str(cfg.get("stream_port", "8001") or "8001")

        self.backup_ip_field.text = cfg.get("backup_ip", "")
        self.backup_user_field.text = cfg.get("backup_username", "")
        self.backup_pass_field.text = cfg.get("backup_password", "")
        self.backup_stream_auth_field.checked = bool(cfg.get("backup_stream_auth", False))
        self.backup_web_field.text = str(cfg.get("backup_web_port", "80") or "80")
        self.backup_stream_field.text = str(cfg.get("backup_stream_port", "8001") or "8001")

        self.nas_ip_field.text = str(cfg.get("nas_nfs_ip", "") or "").strip()
        nshare = str(cfg.get("nas_nfs_share", "") or "").strip()
        self.nas_share_options = list(NAS_NFS_SHARE_PRESETS)
        if nshare and nshare not in self.nas_share_options:
            self.nas_share_options.insert(0, nshare)
        self.nas_share_field.text = nshare
        self.nas_port_field.text = str(cfg.get("nas_nfs_port", DEFAULT_NAS_NFS_PORT) or DEFAULT_NAS_NFS_PORT)
        self.nas_uid_field.text = str(cfg.get("nas_nfs_uid", DEFAULT_NAS_NFS_UID) if cfg.get("nas_nfs_uid") not in (None, "") else DEFAULT_NAS_NFS_UID)
        self.nas_gid_field.text = str(cfg.get("nas_nfs_gid", DEFAULT_NAS_NFS_GID) if cfg.get("nas_nfs_gid") not in (None, "") else DEFAULT_NAS_NFS_GID)

        self.e2i_proxy_field.text = str(cfg.get("e2i_proxy_port", DEFAULT_E2I_PROXY_PORT))

        pdir = cfg.get("picon_dir", DEFAULT_PICON_DIR) or DEFAULT_PICON_DIR
        self.picon_options = list(PICON_PRESETS)
        if pdir not in self.picon_options:
            self.picon_options.insert(0, pdir)
        self.picon_field.text = pdir

        zzdir = cfg.get("zzpicon_dir", DEFAULT_ZZPICON_DIR) or DEFAULT_ZZPICON_DIR
        self.zzpicon_options = list(ZZPICON_PRESETS)
        if zzdir not in self.zzpicon_options:
            self.zzpicon_options.insert(0, zzdir)
        self.zzpicon_field.text = zzdir

        bigdir = cfg.get("bigpicon_dir", DEFAULT_BIGPICON_DIR) or DEFAULT_BIGPICON_DIR
        self.bigpicon_options = list(BIGPICON_PRESETS)
        if bigdir not in self.bigpicon_options:
            self.bigpicon_options.insert(0, bigdir)
        self.bigpicon_field.text = bigdir

        self.video_engine_key = normalize_video_engine(cfg.get("video_engine", "vlc"))
        self.video_engine_field.text = video_engine_label(self.video_engine_key)

        pm = cfg.get("pig_mode", "follow")
        self.pig_mode_key = pm if any(k == pm for k, _ in PIG_MODES) else "follow"
        self.pig_field.text = pig_mode_label(self.pig_mode_key)

        self.deinterlace_mode_key = normalize_deinterlace_mode(cfg.get("deinterlace_mode", "off"))
        self.deinterlace_field.text = deinterlace_mode_label(self.deinterlace_mode_key)

        self.afr_mode_key = app.get_afr_mode()
        self.afr_field.text = afr_mode_label(self.afr_mode_key)

        rm = cfg.get("remote_mode", "android")
        self.remote_mode_key = rm if any(k == rm for k, _ in REMOTE_MODES) else "android"
        self._custom_keymap_edited = (self.remote_mode_key == "custom")
        km_base = "enigma2" if self.remote_mode_key == "enigma2" else "android"
        self.custom_keymap_draft = normalize_custom_keymap(cfg.get("custom_keymap"), base_preset=km_base)
        self._update_remote_field_ui()

        self.zap_before_field.checked = app.get_zap_before_stream()
        self.autostart_last_field.checked = app.get_autostart_last_channel()
        self.quick_zap_field.checked = app.get_quick_zap_minibar()
        self.long_ok_action_key = app.get_long_ok_action()
        self.long_ok_field.text = long_ok_action_label(self.long_ok_action_key)
        self.long_up_action_key = app.get_long_up_action()
        self.long_up_field.text = long_tv_action_label(self.long_up_action_key, default="off")
        self.long_down_action_key = app.get_long_down_action()
        self.long_down_field.text = long_tv_action_label(self.long_down_action_key, default="audio")
        self.long_ok_vod_action_key = app.get_long_ok_vod_action()
        self.long_ok_vod_field.text = long_ok_vod_action_label(self.long_ok_vod_action_key)
        self.long_up_vod_action_key = app.get_long_up_vod_action()
        self.long_up_vod_field.text = long_vod_action_label(self.long_up_vod_action_key, default="off")
        self.long_down_vod_action_key = app.get_long_down_vod_action()
        self.long_down_vod_field.text = long_vod_action_label(self.long_down_vod_action_key, default="audio")

        self.skin_id_key = app.get_skin_id()
        self.skin_field.text = skin_label(self.skin_id_key)
        self.infobar_style_key = app.get_infobar_style()
        self.infobar_style_field.text = infobar_style_label(self.infobar_style_key)
        self.infobar_picon_mode_key = app.get_infobar_picon_mode()
        self.infobar_picon_mode_field.text = infobar_picon_mode_label(self.infobar_picon_mode_key)
        self.infobar_timeout_key = app.get_infobar_timeout()
        self.infobar_timeout_field.text = infobar_timeout_label(self.infobar_timeout_key)
        self.hud_style_key = app.get_hud_style()
        self.hud_style_field.text = hud_style_label(self.hud_style_key)
        self.hud_mode_key = app.get_hud_mode()
        self.hud_field.text = hud_mode_label(self.hud_mode_key)
        self.user_skin_field.checked = app.get_use_user_skin()
        self.user_skin_slot_key = app.get_user_skin_slot()
        self._rescan_user_skins()
        self._refresh_user_skin_status_label()
        self._refresh_picon_cache_label()
        self._refresh_zzpicon_cache_label()
        self._refresh_bigpicon_cache_label()

        self.status_lbl.text = ""
        self.zone = "fields"
        target_idx = self._pending_focus_idx if (self._pending_focus_idx is not None and 0 <= self._pending_focus_idx < len(self.fields)) else self.IDX_IP
        self._pending_focus_idx = None
        self.field_idx = target_idx
        self.active_edit_idx = target_idx if target_idx in self.EDITABLE_FIELDS else self.IDX_IP
        self._rebuild_keyboard("123" if self.active_edit_idx in self.NUMERIC_FIELDS else "abc")
        self.pad_r, self.pad_c = 1, 0
        has_ip = self._has_saved_ip()
        self.cancel_btn.disabled = not has_ip
        self.cancel_btn.opacity = 1.0 if has_ip else 0.35
        self._refresh_focus()
        if target_idx == self.IDX_IP:
            Clock.schedule_once(lambda dt: setattr(self.fields_scroll, "scroll_y", 1.0), 0.05)
        else:
            Clock.schedule_once(lambda dt: self._scroll_focused_field_into_view(), 0.08)

    def _update_remote_field_ui(self):
        self.remote_field.text = remote_mode_label(self.remote_mode_key)
        if self.remote_mode_key == "custom":
            self.remote_field.hint_lbl.text = "[OK] edytuj  [◄ ►] zmień"
        else:
            self.remote_field.hint_lbl.text = "[OK / ◄ ►] zmień"

    def _select_default_kb_for_field(self, idx):
        desired = "123" if idx in self.NUMERIC_FIELDS else "abc"
        if self.kb_mode != desired:
            self._rebuild_keyboard(desired)

    def _scroll_focused_field_into_view(self):
        if self.field_idx == 0:
            self.fields_scroll.scroll_y = 1.0
            return
        if 0 < self.field_idx < len(self.fields):
            target = self.fields[self.field_idx]
            try:
                self.fields_scroll.scroll_to(target, padding=dp(18), animate=False)
            except Exception:
                pass

    def _refresh_focus(self):
        fname = self.FIELD_NAMES.get(self.active_edit_idx, "Pole tekstowe")
        self.pad_title.text = f"Edycja: {fname}   [{self.kb_mode}]"

        for idx, fld in enumerate(self.fields):
            fld.set_state(
                focused=(self.zone == "fields" and self.field_idx == idx),
                editing=(self.zone == "pad" and idx == self.active_edit_idx and idx in self.EDITABLE_FIELDS),
            )

        is_fl = bool(self._theme and self._theme.is_frameless())
        for idx, btn, base_bg, foc_bg, acc in (
            (self.IDX_BTN_SAVE, self.save_btn, (0.08, 0.26, 0.20, 0.95), (0.14, 0.44, 0.34, 0.98), C_MINT),
            (self.IDX_BTN_CANCEL, self.cancel_btn, (0.08, 0.09, 0.12, 0.95), C_FOCUS_BG, C_MUTED),
            (self.IDX_BTN_EXIT, self.exit_btn, (0.25, 0.07, 0.08, 0.95), (0.56, 0.13, 0.15, 0.98), C_ERROR),
        ):
            focused = (self.zone == "fields" and self.field_idx == idx)
            btn._r = dp(2.5 if is_fl else 7)
            btn._bg_rect.radius = [btn._r]
            if is_fl:
                btn._bg_col.rgba = (foc_bg[0], foc_bg[1], foc_bg[2], 0.72) if focused else (base_bg[0], base_bg[1], base_bg[2], 0.42)
                btn._bd_col.rgba = (0, 0, 0, 0)
                btn._bd_line.width = 0.01
            else:
                btn._bg_col.rgba = foc_bg if focused else base_bg
                btn._bd_col.rgba = (acc if idx == self.IDX_BTN_EXIT else C_CYAN) if focused else (0.30, 0.35, 0.42, 0.7)
                btn._bd_line.width = 2.0 if focused else 1.0
            btn._acc_col.rgba = (acc if idx == self.IDX_BTN_EXIT else C_CYAN) if focused else (0, 0, 0, 0) if is_fl else acc
            btn.lbl.color = (1, 1, 1, 1) if focused else C_WHITE
            btn._redraw()

        for r, row_btns in enumerate(self.pad_rows_btns):
            for c, btn in enumerate(row_btns):
                key_lbl = self.pad_rows_keys[r][c]
                focused = (self.zone == "pad" and self.pad_r == r and self.pad_c == c)
                btn._r = dp(2.5 if is_fl else 7)
                btn._bg_rect.radius = [btn._r]
                if focused:
                    btn._bg_col.rgba = (0.22, 0.58, 0.86, 0.62) if is_fl else C_FOCUS_BG
                    btn._bd_col.rgba = (0, 0, 0, 0) if is_fl else C_CYAN
                    btn._bd_line.width = 0.01 if is_fl else 2.0
                    btn.lbl.color = (1, 1, 1, 1)
                elif r == 0:
                    active_mode = (key_lbl == self.kb_mode)
                    if is_fl:
                        btn._bg_col.rgba = (0.14, 0.44, 0.36, 0.55) if active_mode else (0.145, 0.188, 0.265, 0.30)
                        btn._bd_col.rgba = (0, 0, 0, 0)
                        btn._bd_line.width = 0.01
                    else:
                        btn._bg_col.rgba = (0.09, 0.30, 0.24, 0.96) if active_mode else (0.065, 0.082, 0.115, 0.95)
                        btn._bd_col.rgba = C_MINT if active_mode else (0.28, 0.33, 0.40, 0.65)
                        btn._bd_line.width = 1.5 if active_mode else 1.0
                    btn._acc_col.rgba = C_MINT if active_mode else (0, 0, 0, 0)
                    btn.lbl.color = (1, 1, 1, 1) if active_mode else C_GRAY
                else:
                    if key_lbl == "ZAPISZ":
                        btn._bg_col.rgba = (0.10, 0.36, 0.28, 0.46) if is_fl else (0.09, 0.28, 0.22, 0.95)
                    elif key_lbl == "WYCZYŚĆ":
                        btn._bg_col.rgba = (0.36, 0.12, 0.15, 0.46) if is_fl else (0.22, 0.09, 0.11, 0.95)
                    elif key_lbl in ("⌫", "SPC"):
                        btn._bg_col.rgba = (0.18, 0.22, 0.32, 0.42) if is_fl else (0.12, 0.14, 0.20, 0.95)
                    else:
                        btn._bg_col.rgba = (0.145, 0.188, 0.265, 0.32) if is_fl else (0.075, 0.095, 0.135, 0.95)
                    btn._bd_col.rgba = (0, 0, 0, 0) if is_fl else (0.28, 0.33, 0.40, 0.65)
                    btn._bd_line.width = 0.01 if is_fl else 1.0
                    btn.lbl.color = C_WHITE
                btn._redraw()

        if self.zone == "fields":
            self._scroll_focused_field_into_view()

    def _cycle_picon(self, step):
        cur = self.picon_field.text
        idx = self.picon_options.index(cur) if cur in self.picon_options else 0
        self.picon_field.text = self.picon_options[(idx + step) % len(self.picon_options)]

    def _cycle_zzpicon(self, step):
        cur = self.zzpicon_field.text
        idx = self.zzpicon_options.index(cur) if cur in self.zzpicon_options else 0
        self.zzpicon_field.text = self.zzpicon_options[(idx + step) % len(self.zzpicon_options)]

    def _cycle_bigpicon(self, step):
        cur = self.bigpicon_field.text
        idx = self.bigpicon_options.index(cur) if cur in self.bigpicon_options else 0
        self.bigpicon_field.text = self.bigpicon_options[(idx + step) % len(self.bigpicon_options)]

    def _cycle_nas_share(self, step):
        cur = self.nas_share_field.text.strip()
        if cur in self.nas_share_options:
            idx = self.nas_share_options.index(cur)
            self.nas_share_field.text = self.nas_share_options[(idx + step) % len(self.nas_share_options)]
        elif self.nas_share_options:
            self.nas_share_field.text = self.nas_share_options[0]

    def _cycle_video_engine(self, step):
        keys = [k for k, _ in VIDEO_ENGINES]
        idx = keys.index(self.video_engine_key) if self.video_engine_key in keys else 0
        self.video_engine_key = keys[(idx + step) % len(keys)]
        self.video_engine_field.text = video_engine_label(self.video_engine_key)

    def _cycle_pig_mode(self, step):
        keys = [k for k, _ in PIG_MODES]
        idx = keys.index(self.pig_mode_key) if self.pig_mode_key in keys else 0
        self.pig_mode_key = keys[(idx + step) % len(keys)]
        self.pig_field.text = pig_mode_label(self.pig_mode_key)

    def _cycle_deinterlace_mode(self, step):
        keys = [k for k, _ in DEINTERLACE_MODES]
        idx = keys.index(self.deinterlace_mode_key) if self.deinterlace_mode_key in keys else 0
        self.deinterlace_mode_key = keys[(idx + step) % len(keys)]
        self.deinterlace_field.text = deinterlace_mode_label(self.deinterlace_mode_key)

    def _cycle_afr_mode(self, step):
        keys = [k for k, _ in AFR_MODES]
        idx = keys.index(self.afr_mode_key) if self.afr_mode_key in keys else 1
        self.afr_mode_key = keys[(idx + step) % len(keys)]
        self.afr_field.text = afr_mode_label(self.afr_mode_key)

    def _cycle_skin_id(self, step):
        keys = [k for k, _ in SKIN_PRESETS]
        idx = keys.index(self.skin_id_key) if self.skin_id_key in keys else 0
        self.skin_id_key = keys[(idx + step) % len(keys)]
        self.skin_field.text = skin_label(self.skin_id_key)

    def _cycle_infobar_style(self, step):
        keys = [k for k, _ in INFOBAR_STYLES]
        idx = keys.index(self.infobar_style_key) if self.infobar_style_key in keys else 0
        self.infobar_style_key = keys[(idx + step) % len(keys)]
        self.infobar_style_field.text = infobar_style_label(self.infobar_style_key)

    def _cycle_infobar_picon_mode(self, step):
        keys = [k for k, _ in INFOBAR_PICON_MODES]
        idx = keys.index(self.infobar_picon_mode_key) if self.infobar_picon_mode_key in keys else 0
        self.infobar_picon_mode_key = keys[(idx + step) % len(keys)]
        self.infobar_picon_mode_field.text = infobar_picon_mode_label(self.infobar_picon_mode_key)

    def _cycle_infobar_timeout(self, step):
        keys = [k for k, _ in INFOBAR_TIMEOUTS]
        idx = keys.index(self.infobar_timeout_key) if self.infobar_timeout_key in keys else 0
        self.infobar_timeout_key = keys[(idx + step) % len(keys)]
        self.infobar_timeout_field.text = infobar_timeout_label(self.infobar_timeout_key)

    def _cycle_long_ok_action(self, step):
        keys = [k for k, _ in LONG_OK_ACTIONS]
        idx = keys.index(self.long_ok_action_key) if self.long_ok_action_key in keys else 0
        self.long_ok_action_key = keys[(idx + step) % len(keys)]
        self.long_ok_field.text = long_ok_action_label(self.long_ok_action_key)

    def _cycle_long_up_action(self, step):
        keys = [k for k, _ in LONG_OK_ACTIONS]
        idx = keys.index(self.long_up_action_key) if self.long_up_action_key in keys else 0
        self.long_up_action_key = keys[(idx + step) % len(keys)]
        self.long_up_field.text = long_tv_action_label(self.long_up_action_key, default="off")

    def _cycle_long_down_action(self, step):
        keys = [k for k, _ in LONG_OK_ACTIONS]
        idx = keys.index(self.long_down_action_key) if self.long_down_action_key in keys else 0
        self.long_down_action_key = keys[(idx + step) % len(keys)]
        self.long_down_field.text = long_tv_action_label(self.long_down_action_key, default="audio")

    def _cycle_long_ok_vod_action(self, step):
        keys = [k for k, _ in LONG_OK_VOD_ACTIONS]
        idx = keys.index(self.long_ok_vod_action_key) if self.long_ok_vod_action_key in keys else 0
        self.long_ok_vod_action_key = keys[(idx + step) % len(keys)]
        self.long_ok_vod_field.text = long_ok_vod_action_label(self.long_ok_vod_action_key)

    def _cycle_long_up_vod_action(self, step):
        keys = [k for k, _ in LONG_OK_VOD_ACTIONS]
        idx = keys.index(self.long_up_vod_action_key) if self.long_up_vod_action_key in keys else 0
        self.long_up_vod_action_key = keys[(idx + step) % len(keys)]
        self.long_up_vod_field.text = long_vod_action_label(self.long_up_vod_action_key, default="off")

    def _cycle_long_down_vod_action(self, step):
        keys = [k for k, _ in LONG_OK_VOD_ACTIONS]
        idx = keys.index(self.long_down_vod_action_key) if self.long_down_vod_action_key in keys else 0
        self.long_down_vod_action_key = keys[(idx + step) % len(keys)]
        self.long_down_vod_field.text = long_vod_action_label(self.long_down_vod_action_key, default="audio")

    def _cycle_hud_style(self, step):
        keys = [k for k, _ in HUD_STYLES]
        idx = keys.index(self.hud_style_key) if self.hud_style_key in keys else 0
        self.hud_style_key = keys[(idx + step) % len(keys)]
        self.hud_style_field.text = hud_style_label(self.hud_style_key)

    def _cycle_hud_mode(self, step):
        keys = [k for k, _ in HUD_MODES]
        idx = keys.index(self.hud_mode_key) if self.hud_mode_key in keys else 0
        self.hud_mode_key = keys[(idx + step) % len(keys)]
        self.hud_field.text = hud_mode_label(self.hud_mode_key)

    def _rescan_user_skins(self):
        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None)
        self.available_user_skins = tm.scan_available_user_skins() if tm else {}
        self._update_user_skin_slot_label()

    def _update_user_skin_slot_label(self):
        fname = user_skin_filename(self.user_skin_slot_key)
        info = self.available_user_skins.get(self.user_skin_slot_key)
        if info:
            extra = f" — {info['name']}" if info.get("name") else ""
            self.user_skin_slot_field.text = f"{fname}  [ZNALEZIONO{extra}]"
        else:
            self.user_skin_slot_field.text = f"{fname}  (brak pliku)"

    def _cycle_user_skin_slot(self, step):
        keys = [k for k, _ in USER_SKIN_SLOTS]
        idx = keys.index(self.user_skin_slot_key) if self.user_skin_slot_key in keys else 0
        self.user_skin_slot_key = keys[(idx + step) % len(keys)]
        self._update_user_skin_slot_label()
        self._refresh_user_skin_status_label()

    def _refresh_user_skin_status_label(self):
        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None)
        fname = user_skin_filename(self.user_skin_slot_key)
        if tm and tm.user_skin_loaded and os.path.basename(tm.user_skin_path) == fname:
            self.export_skin_field.text = f"Aktywny: {fname}  (OK = nadpisz szablon)"
        elif tm and tm.user_skin_error:
            self.export_skin_field.text = tm.user_skin_error
        elif self.user_skin_slot_key in self.available_user_skins:
            self.export_skin_field.text = f"Plik {fname} gotowy — naciśnij ◄ aby załadować"
        else:
            self.export_skin_field.text = f"Brak {fname} — naciśnij OK, aby zapisać szablon"

    def _export_user_skin_template(self):
        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None)
        if not tm:
            return
        try:
            tm.apply(
                skin_id=self.skin_id_key,
                use_user_skin=False,
                hud_mode=self.hud_mode_key,
                hud_style=self.hud_style_key,
                user_skin_slot=self.user_skin_slot_key,
                infobar_style=self.infobar_style_key,
                infobar_picon_mode=self.infobar_picon_mode_key,
                infobar_timeout=self.infobar_timeout_key,
            )
            dest = tm.export_user_skin_template(slot=self.user_skin_slot_key)
            self._rescan_user_skins()
            self.status_lbl.color = C_MINT
            self.status_lbl.text = f"Zapisano szablon: {dest}"
            self.export_skin_field.text = f"Zapisano: {os.path.basename(dest)}"
        except Exception as e:
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = f"Błąd zapisu {user_skin_filename(self.user_skin_slot_key)}: {e}"

    def _reload_user_skin_now(self):
        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None)
        if not tm:
            return
        self.user_skin_field.checked = True
        self._rescan_user_skins()
        tm.apply(
            skin_id=self.skin_id_key,
            use_user_skin=True,
            hud_mode=self.hud_mode_key,
            hud_style=self.hud_style_key,
            user_skin_slot=self.user_skin_slot_key,
            infobar_style=self.infobar_style_key,
            infobar_picon_mode=self.infobar_picon_mode_key,
            infobar_timeout=self.infobar_timeout_key,
        )
        if hasattr(app, "video_backend") and app.video_backend:
            app.video_backend.apply_skin_config(tm.build_native_skin_json())
        self._refresh_user_skin_status_label()
        fname = user_skin_filename(self.user_skin_slot_key)
        if tm.user_skin_error:
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = tm.user_skin_error
        elif tm.user_skin_loaded:
            self.status_lbl.color = C_MINT
            self.status_lbl.text = f"Załadowano skórkę: {tm.status_summary()}"
        else:
            self.status_lbl.color = C_CYAN
            self.status_lbl.text = f"Brak pliku {fname} — aktywna skórka: {skin_label(self.skin_id_key)}"

    def _refresh_picon_cache_label(self):
        app = App.get_running_app()
        pm = getattr(app, "picon_manager", None)
        if not pm:
            return
        cnt, total_b = pm.get_cache_stats()
        if cnt > 0:
            mb = total_b / (1024.0 * 1024.0)
            self.clear_picons_field.text = f"Zbuforowane pikony: {cnt} plików ({mb:.1f} MB)"
        else:
            self.clear_picons_field.text = "Cache pikon jest pusty (0 plików)"

    def _clear_picon_cache_now(self):
        app = App.get_running_app()
        msg = app.clear_picon_cache()
        self._refresh_picon_cache_label()
        self.status_lbl.color = C_MINT
        self.status_lbl.text = msg

    def _refresh_zzpicon_cache_label(self):
        app = App.get_running_app()
        zzm = getattr(app, "zzpicon_manager", None)
        if not zzm:
            return
        cnt, total_b = zzm.get_cache_stats()
        if cnt > 0:
            mb = total_b / (1024.0 * 1024.0)
            self.clear_zzpicons_field.text = f"Zbuforowane zzpikony: {cnt} plików ({mb:.1f} MB)"
        else:
            self.clear_zzpicons_field.text = "Cache zzpikon jest pusty (0 plików)"

    def _clear_zzpicon_cache_now(self):
        app = App.get_running_app()
        msg = app.clear_zzpicon_cache()
        self._refresh_zzpicon_cache_label()
        self.status_lbl.color = C_MINT
        self.status_lbl.text = msg

    def _refresh_bigpicon_cache_label(self):
        app = App.get_running_app()
        bm = getattr(app, "bigpicon_manager", None)
        if not bm:
            return
        cnt, total_b = bm.get_cache_stats()
        if cnt > 0:
            mb = total_b / (1024.0 * 1024.0)
            self.clear_bigpicons_field.text = f"Zbuforowane BIG pikony: {cnt} plików ({mb:.1f} MB)"
        else:
            self.clear_bigpicons_field.text = "Cache BIG pikon jest pusty (0 plików)"

    def _clear_bigpicon_cache_now(self):
        app = App.get_running_app()
        msg = app.clear_bigpicon_cache()
        self._refresh_bigpicon_cache_label()
        self.status_lbl.color = C_MINT
        self.status_lbl.text = msg

    def _open_config_sync_modal(self):
        if self.active_modal:
            return
        App.get_running_app().open_config_backup_modal(host_screen=self)

    def _trigger_update_from_settings(self):
        app = App.get_running_app()
        if app.config_data.get("ip"):
            app.root.current = "main"
            Clock.schedule_once(lambda dt: app.check_for_updates(), 0.1)
        else:
            self.status_lbl.color = C_CYAN
            self.status_lbl.text = "Sprawdzanie aktualizacji na GitHub..."
            app.check_for_updates()

    def _cycle_remote_mode(self, step, open_custom_if_selected=False):
        keys = [k for k, _ in REMOTE_MODES]
        prev_mode = self.remote_mode_key
        idx = keys.index(self.remote_mode_key) if self.remote_mode_key in keys else 0
        self.remote_mode_key = keys[(idx + step) % len(keys)]
        if self.remote_mode_key == "custom" and not self._custom_keymap_edited:
            if prev_mode == "enigma2":
                self.custom_keymap_draft = dict(DEFAULT_CUSTOM_KEYMAP_ENIGMA2)
            elif prev_mode == "android":
                self.custom_keymap_draft = dict(DEFAULT_CUSTOM_KEYMAP_ANDROID)
        self._update_remote_field_ui()
        if open_custom_if_selected and self.remote_mode_key == "custom":
            self._open_custom_remote_modal(prev_mode=prev_mode)

    def _open_custom_remote_modal(self, prev_mode=None):
        if self.active_modal:
            return
        restore_mode = prev_mode if prev_mode in ("android", "enigma2") else None
        if not self._custom_keymap_edited:
            if restore_mode == "enigma2":
                self.custom_keymap_draft = dict(DEFAULT_CUSTOM_KEYMAP_ENIGMA2)
            elif restore_mode == "android":
                self.custom_keymap_draft = dict(DEFAULT_CUSTOM_KEYMAP_ANDROID)
        self.remote_mode_key = "custom"
        self._update_remote_field_ui()

        def _on_saved(new_map):
            self._custom_keymap_edited = True
            self.custom_keymap_draft = normalize_custom_keymap(new_map)
            self.status_lbl.color = C_MINT
            self.status_lbl.text = "Zapisano własne klawisze pilota (naciśnij ZAPISZ, aby zastosować)."

        def _on_cancelled():
            if restore_mode is not None:
                self.remote_mode_key = restore_mode
                self._update_remote_field_ui()
                self._refresh_focus()

        modal = CustomRemoteModal(self.custom_keymap_draft, on_save=_on_saved, on_cancel=_on_cancelled)
        modal.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = modal
        modal.open()

    def _apply_char(self, ch):
        if self.active_edit_idx not in self.EDITABLE_FIELDS:
            return
        fld = self.fields[self.active_edit_idx]
        cur = fld.text

        if ch in self.KB_MODES:
            self._rebuild_keyboard(ch)
            self.pad_r = 0
            self.pad_c = self.KB_MODES.index(ch)
            self._refresh_focus()
            return
        if ch == "⌫":
            fld.text = cur[:-1]
        elif ch == "WYCZYŚĆ":
            fld.text = ""
        elif ch == "GOTOWE":
            self.zone = "fields"
            self.field_idx = self.active_edit_idx
        elif ch == "ZAPISZ":
            self.save_and_connect()
            return
        else:
            out_ch = " " if ch == "SPC" else ch
            if self.active_edit_idx in self.IP_FIELDS:
                if out_ch in "0123456789." and len(cur) < 15:
                    fld.text = cur + out_ch
            elif self.active_edit_idx in self.PORT_FIELDS or self.active_edit_idx in self.UID_GID_FIELDS:
                if out_ch in "0123456789" and len(cur) < 5:
                    fld.text = cur + out_ch
            else:
                if len(cur) < 96:
                    fld.text = cur + out_ch
        self.status_lbl.color = C_ERROR
        self.status_lbl.text = ""
        self._refresh_focus()

    def _enter_pad_for_field(self, idx):
        self.active_edit_idx = idx
        self._select_default_kb_for_field(idx)
        self.zone = "pad"
        self.pad_r, self.pad_c = 1, 0
        self._refresh_focus()

    def _on_field_click(self, idx):
        self.field_idx = idx
        if idx in self.EDITABLE_FIELDS:
            self._enter_pad_for_field(idx)
            return
        if idx in self.CHECKBOX_FIELDS:
            self.fields[idx].toggle()
            self.zone = "fields"
        elif idx == self.IDX_VIDEO_ENGINE:
            self._cycle_video_engine(1)
            self.zone = "fields"
        elif idx == self.IDX_PIG_MODE:
            self._cycle_pig_mode(1)
            self.zone = "fields"
        elif idx == self.IDX_DEINTERLACE:
            self._cycle_deinterlace_mode(1)
            self.zone = "fields"
        elif idx == self.IDX_AFR_MODE:
            self._cycle_afr_mode(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_OK_ACTION:
            self._cycle_long_ok_action(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_UP_ACTION:
            self._cycle_long_up_action(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_DOWN_ACTION:
            self._cycle_long_down_action(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_OK_VOD_ACTION:
            self._cycle_long_ok_vod_action(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_UP_VOD_ACTION:
            self._cycle_long_up_vod_action(1)
            self.zone = "fields"
        elif idx == self.IDX_LONG_DOWN_VOD_ACTION:
            self._cycle_long_down_vod_action(1)
            self.zone = "fields"
        elif idx == self.IDX_SKIN:
            self._cycle_skin_id(1)
            self.zone = "fields"
        elif idx == self.IDX_INFOBAR_STYLE:
            self._cycle_infobar_style(1)
            self.zone = "fields"
        elif idx == self.IDX_INFOBAR_PICON_MODE:
            self._cycle_infobar_picon_mode(1)
            self.zone = "fields"
        elif idx == self.IDX_INFOBAR_TIMEOUT:
            self._cycle_infobar_timeout(1)
            self.zone = "fields"
        elif idx == self.IDX_HUD_STYLE:
            self._cycle_hud_style(1)
            self.zone = "fields"
        elif idx == self.IDX_TOP_HUD:
            self._cycle_hud_mode(1)
            self.zone = "fields"
        elif idx == self.IDX_USER_SKIN_SLOT:
            self.zone = "fields"
            self._reload_user_skin_now()
        elif idx == self.IDX_EXPORT_SKIN:
            self.zone = "fields"
            self._export_user_skin_template()
        elif idx == self.IDX_CONFIG_SYNC:
            self.zone = "fields"
            self._open_config_sync_modal()
        elif idx == self.IDX_CLEAR_PICONS:
            self.zone = "fields"
            self._clear_picon_cache_now()
        elif idx == self.IDX_CLEAR_ZZPICONS:
            self.zone = "fields"
            self._clear_zzpicon_cache_now()
        elif idx == self.IDX_CLEAR_BIGPICONS:
            self.zone = "fields"
            self._clear_bigpicon_cache_now()
        elif idx == self.IDX_CHECK_UPDATE:
            self.zone = "fields"
            self._trigger_update_from_settings()
        elif idx == self.IDX_REMOTE_MODE:
            self.zone = "fields"
            if self.remote_mode_key == "custom":
                self._open_custom_remote_modal()
            else:
                self._cycle_remote_mode(1, open_custom_if_selected=True)
        self._refresh_focus()

    def _on_pad_click(self, r, c):
        self.zone = "pad"
        if r < len(self.pad_rows_keys) and c < len(self.pad_rows_keys[r]):
            self.pad_r, self.pad_c = r, c
            self._apply_char(self.pad_rows_keys[r][c])

    def handle_dpad(self, key, codepoint=""):
        if self.active_modal:
            if hasattr(self.active_modal, "handle_key"):
                return self.active_modal.handle_key(key)
            return True

        if key == 8:
            if self.field_idx in self.EDITABLE_FIELDS:
                self.active_edit_idx = self.field_idx
            self._apply_char("⌫")
            return True
        if codepoint and len(codepoint) == 1 and ord(codepoint) >= 32:
            if self.zone == "fields" and self.field_idx in self.EDITABLE_FIELDS:
                self.active_edit_idx = self.field_idx
            if self.active_edit_idx in self.EDITABLE_FIELDS:
                self._apply_char(codepoint)
                return True

        valid = list(range(len(self.fields))) + (
            [self.IDX_BTN_SAVE, self.IDX_BTN_CANCEL, self.IDX_BTN_EXIT]
            if self._has_saved_ip()
            else [self.IDX_BTN_SAVE, self.IDX_BTN_EXIT]
        )

        if self.zone == "fields":
            if key == 273:
                pos = valid.index(self.field_idx) if self.field_idx in valid else 0
                self.field_idx = valid[(pos - 1) % len(valid)]
                if self.field_idx in self.EDITABLE_FIELDS:
                    self.active_edit_idx = self.field_idx
                    self._select_default_kb_for_field(self.field_idx)
                self._refresh_focus()
                return True
            if key == 274:
                pos = valid.index(self.field_idx) if self.field_idx in valid else 0
                self.field_idx = valid[(pos + 1) % len(valid)]
                if self.field_idx in self.EDITABLE_FIELDS:
                    self.active_edit_idx = self.field_idx
                    self._select_default_kb_for_field(self.field_idx)
                self._refresh_focus()
                return True
            if key == 275:
                if self.field_idx in self.EDITABLE_FIELDS:
                    self._enter_pad_for_field(self.field_idx)
                    return True
                if self.field_idx in self.CHECKBOX_FIELDS:
                    self.fields[self.field_idx].toggle()
                elif self.field_idx == self.IDX_VIDEO_ENGINE:
                    self._cycle_video_engine(1)
                elif self.field_idx == self.IDX_PIG_MODE:
                    self._cycle_pig_mode(1)
                elif self.field_idx == self.IDX_DEINTERLACE:
                    self._cycle_deinterlace_mode(1)
                elif self.field_idx == self.IDX_AFR_MODE:
                    self._cycle_afr_mode(1)
                elif self.field_idx == self.IDX_LONG_OK_ACTION:
                    self._cycle_long_ok_action(1)
                elif self.field_idx == self.IDX_LONG_UP_ACTION:
                    self._cycle_long_up_action(1)
                elif self.field_idx == self.IDX_LONG_DOWN_ACTION:
                    self._cycle_long_down_action(1)
                elif self.field_idx == self.IDX_LONG_OK_VOD_ACTION:
                    self._cycle_long_ok_vod_action(1)
                elif self.field_idx == self.IDX_LONG_UP_VOD_ACTION:
                    self._cycle_long_up_vod_action(1)
                elif self.field_idx == self.IDX_LONG_DOWN_VOD_ACTION:
                    self._cycle_long_down_vod_action(1)
                elif self.field_idx == self.IDX_SKIN:
                    self._cycle_skin_id(1)
                elif self.field_idx == self.IDX_INFOBAR_STYLE:
                    self._cycle_infobar_style(1)
                elif self.field_idx == self.IDX_INFOBAR_PICON_MODE:
                    self._cycle_infobar_picon_mode(1)
                elif self.field_idx == self.IDX_INFOBAR_TIMEOUT:
                    self._cycle_infobar_timeout(1)
                elif self.field_idx == self.IDX_HUD_STYLE:
                    self._cycle_hud_style(1)
                elif self.field_idx == self.IDX_TOP_HUD:
                    self._cycle_hud_mode(1)
                elif self.field_idx == self.IDX_USER_SKIN_SLOT:
                    self._cycle_user_skin_slot(1)
                elif self.field_idx == self.IDX_EXPORT_SKIN:
                    self._export_user_skin_template()
                elif self.field_idx == self.IDX_CONFIG_SYNC:
                    self._open_config_sync_modal()
                elif self.field_idx == self.IDX_CLEAR_PICONS:
                    self._clear_picon_cache_now()
                elif self.field_idx == self.IDX_CLEAR_ZZPICONS:
                    self._clear_zzpicon_cache_now()
                elif self.field_idx == self.IDX_CLEAR_BIGPICONS:
                    self._clear_bigpicon_cache_now()
                elif self.field_idx == self.IDX_CHECK_UPDATE:
                    self._trigger_update_from_settings()
                elif self.field_idx == self.IDX_REMOTE_MODE:
                    self._cycle_remote_mode(1, open_custom_if_selected=False)
                elif self.field_idx == self.IDX_BTN_SAVE:
                    self.field_idx = self.IDX_BTN_CANCEL if self._has_saved_ip() else self.IDX_BTN_EXIT
                elif self.field_idx == self.IDX_BTN_CANCEL:
                    self.field_idx = self.IDX_BTN_EXIT
                self._refresh_focus()
                return True
            if key == 276:
                if self.field_idx in self.CHECKBOX_FIELDS:
                    self.fields[self.field_idx].toggle()
                elif self.field_idx == self.IDX_NAS_SHARE:
                    self._cycle_nas_share(1)
                elif self.field_idx == self.IDX_PICON:
                    self._cycle_picon(1)
                elif self.field_idx == self.IDX_ZZPICON:
                    self._cycle_zzpicon(1)
                elif self.field_idx == self.IDX_BIGPICON:
                    self._cycle_bigpicon(1)
                elif self.field_idx == self.IDX_VIDEO_ENGINE:
                    self._cycle_video_engine(-1)
                elif self.field_idx == self.IDX_PIG_MODE:
                    self._cycle_pig_mode(-1)
                elif self.field_idx == self.IDX_DEINTERLACE:
                    self._cycle_deinterlace_mode(-1)
                elif self.field_idx == self.IDX_AFR_MODE:
                    self._cycle_afr_mode(-1)
                elif self.field_idx == self.IDX_LONG_OK_ACTION:
                    self._cycle_long_ok_action(-1)
                elif self.field_idx == self.IDX_LONG_UP_ACTION:
                    self._cycle_long_up_action(-1)
                elif self.field_idx == self.IDX_LONG_DOWN_ACTION:
                    self._cycle_long_down_action(-1)
                elif self.field_idx == self.IDX_LONG_OK_VOD_ACTION:
                    self._cycle_long_ok_vod_action(-1)
                elif self.field_idx == self.IDX_LONG_UP_VOD_ACTION:
                    self._cycle_long_up_vod_action(-1)
                elif self.field_idx == self.IDX_LONG_DOWN_VOD_ACTION:
                    self._cycle_long_down_vod_action(-1)
                elif self.field_idx == self.IDX_SKIN:
                    self._cycle_skin_id(-1)
                elif self.field_idx == self.IDX_INFOBAR_STYLE:
                    self._cycle_infobar_style(-1)
                elif self.field_idx == self.IDX_INFOBAR_PICON_MODE:
                    self._cycle_infobar_picon_mode(-1)
                elif self.field_idx == self.IDX_INFOBAR_TIMEOUT:
                    self._cycle_infobar_timeout(-1)
                elif self.field_idx == self.IDX_HUD_STYLE:
                    self._cycle_hud_style(-1)
                elif self.field_idx == self.IDX_TOP_HUD:
                    self._cycle_hud_mode(-1)
                elif self.field_idx == self.IDX_USER_SKIN_SLOT:
                    self._cycle_user_skin_slot(-1)
                elif self.field_idx == self.IDX_EXPORT_SKIN:
                    self._reload_user_skin_now()
                elif self.field_idx == self.IDX_REMOTE_MODE:
                    self._cycle_remote_mode(-1, open_custom_if_selected=False)
                elif self.field_idx == self.IDX_BTN_EXIT:
                    self.field_idx = self.IDX_BTN_CANCEL if self._has_saved_ip() else self.IDX_BTN_SAVE
                elif self.field_idx == self.IDX_BTN_CANCEL:
                    self.field_idx = self.IDX_BTN_SAVE
                self._refresh_focus()
                return True
            if key in (13, 271, 23):
                if self.field_idx in self.EDITABLE_FIELDS:
                    self._enter_pad_for_field(self.field_idx)
                elif self.field_idx in self.CHECKBOX_FIELDS:
                    self.fields[self.field_idx].toggle()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_VIDEO_ENGINE:
                    self._cycle_video_engine(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_PIG_MODE:
                    self._cycle_pig_mode(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_DEINTERLACE:
                    self._cycle_deinterlace_mode(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_AFR_MODE:
                    self._cycle_afr_mode(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_OK_ACTION:
                    self._cycle_long_ok_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_UP_ACTION:
                    self._cycle_long_up_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_DOWN_ACTION:
                    self._cycle_long_down_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_OK_VOD_ACTION:
                    self._cycle_long_ok_vod_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_UP_VOD_ACTION:
                    self._cycle_long_up_vod_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_LONG_DOWN_VOD_ACTION:
                    self._cycle_long_down_vod_action(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_SKIN:
                    self._cycle_skin_id(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_INFOBAR_STYLE:
                    self._cycle_infobar_style(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_INFOBAR_PICON_MODE:
                    self._cycle_infobar_picon_mode(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_INFOBAR_TIMEOUT:
                    self._cycle_infobar_timeout(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_HUD_STYLE:
                    self._cycle_hud_style(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_TOP_HUD:
                    self._cycle_hud_mode(1)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_USER_SKIN_SLOT:
                    self._reload_user_skin_now()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_EXPORT_SKIN:
                    self._export_user_skin_template()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_CONFIG_SYNC:
                    self._open_config_sync_modal()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_CLEAR_PICONS:
                    self._clear_picon_cache_now()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_CLEAR_ZZPICONS:
                    self._clear_zzpicon_cache_now()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_CLEAR_BIGPICONS:
                    self._clear_bigpicon_cache_now()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_CHECK_UPDATE:
                    self._trigger_update_from_settings()
                    self._refresh_focus()
                elif self.field_idx == self.IDX_REMOTE_MODE:
                    if self.remote_mode_key == "custom":
                        self._open_custom_remote_modal()
                    else:
                        self._cycle_remote_mode(1, open_custom_if_selected=True)
                    self._refresh_focus()
                elif self.field_idx == self.IDX_BTN_SAVE:
                    self.save_and_connect()
                elif self.field_idx == self.IDX_BTN_CANCEL:
                    self.go_back()
                elif self.field_idx == self.IDX_BTN_EXIT:
                    App.get_running_app().exit_application()
                return True
            if key == 27:
                if self._has_saved_ip():
                    self.go_back()
                    return True
                self.status_lbl.color = C_ERROR
                self.status_lbl.text = "Naciśnij WSTECZ ponownie, aby zamknąć aplikację"
                return True

        else:
            num_rows = len(self.pad_rows_btns)
            old_cols = len(self.pad_rows_btns[self.pad_r])
            if key == 273:
                self.pad_r = (self.pad_r - 1) % num_rows
                new_cols = len(self.pad_rows_btns[self.pad_r])
                if new_cols != old_cols:
                    self.pad_c = min(new_cols - 1, int(round(self.pad_c * (new_cols - 1) / max(1, old_cols - 1))))
                self._refresh_focus()
                return True
            if key == 274:
                self.pad_r = (self.pad_r + 1) % num_rows
                new_cols = len(self.pad_rows_btns[self.pad_r])
                if new_cols != old_cols:
                    self.pad_c = min(new_cols - 1, int(round(self.pad_c * (new_cols - 1) / max(1, old_cols - 1))))
                self._refresh_focus()
                return True
            if key == 275:
                self.pad_c = (self.pad_c + 1) % old_cols
                self._refresh_focus()
                return True
            if key == 276:
                if self.pad_c > 0:
                    self.pad_c -= 1
                else:
                    self.zone = "fields"
                    self.field_idx = self.active_edit_idx
                self._refresh_focus()
                return True
            if key in (13, 271, 23):
                self._apply_char(self.pad_rows_keys[self.pad_r][self.pad_c])
                return True
            if key == 27:
                self.zone = "fields"
                self.field_idx = self.active_edit_idx
                self._refresh_focus()
                return True

        return False

    def go_back(self, *args):
        app = App.get_running_app()
        if app.config_data.get("ip"):
            app.root.current = "main"

    def save_and_connect(self, *args):
        ip = self.ip_field.text.strip()
        if not is_valid_ipv4(ip):
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "Podaj poprawny adres IPv4 dekodera podstawowego (np. 192.168.1.50)"
            return
        backup_ip = self.backup_ip_field.text.strip()
        if backup_ip:
            if not is_valid_ipv4(backup_ip):
                self.status_lbl.color = C_ERROR
                self.status_lbl.text = "Podaj poprawny adres IPv4 dekodera zapasowego lub zostaw puste"
                return
            if backup_ip == ip:
                self.status_lbl.color = C_ERROR
                self.status_lbl.text = "Adres IP dekodera zapasowego musi różnić się od podstawowego"
                return

        web_port = self.web_field.text.strip() or "80"
        stream_port = self.stream_field.text.strip() or "8001"
        backup_web_port = self.backup_web_field.text.strip() or "80"
        backup_stream_port = self.backup_stream_field.text.strip() or "8001"
        for p_val, p_lbl in (
            (web_port, "Port OpenWebif dekodera podstawowego"),
            (stream_port, "Port strumienia dekodera podstawowego"),
            (backup_web_port, "Port OpenWebif dekodera zapasowego"),
            (backup_stream_port, "Port strumienia dekodera zapasowego"),
        ):
            if not is_valid_port(p_val):
                self.status_lbl.color = C_ERROR
                self.status_lbl.text = f"{p_lbl} musi wynosić 1-65535"
                return

        nas_ip = self.nas_ip_field.text.strip()
        if nas_ip and not is_valid_ipv4(nas_ip):
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "Podaj poprawny adres IPv4 serwera NAS (NFS) lub zostaw puste"
            return
        nas_share = self.nas_share_field.text.strip()
        nas_port = self.nas_port_field.text.strip() or DEFAULT_NAS_NFS_PORT
        if not is_valid_port(nas_port):
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "Port serwera NAS (NFS) musi wynosić 1-65535 (domyślnie 2049)"
            return
        nas_uid = self.nas_uid_field.text.strip()
        if not nas_uid:
            nas_uid = DEFAULT_NAS_NFS_UID
        elif not (nas_uid.isascii() and nas_uid.isdigit() and 0 <= int(nas_uid) <= 65535):
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "NAS NFS UID musi być liczbą z zakresu 0-65535"
            return
        nas_gid = self.nas_gid_field.text.strip()
        if not nas_gid:
            nas_gid = DEFAULT_NAS_NFS_GID
        elif not (nas_gid.isascii() and nas_gid.isdigit() and 0 <= int(nas_gid) <= 65535):
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "NAS NFS GID musi być liczbą z zakresu 0-65535"
            return

        e2i_port_raw = self.e2i_proxy_field.text.strip()
        if not e2i_port_raw or e2i_port_raw == "0":
            e2i_port = "0"
        elif is_valid_port(e2i_port_raw):
            e2i_port = e2i_port_raw
        else:
            self.status_lbl.color = C_ERROR
            self.status_lbl.text = "Port E2iStreamProxy musi wynosić 1-65535 (lub 0 aby wyłączyć)"
            return

        app = App.get_running_app()
        app.save_config(
            ip=ip,
            web_port=web_port,
            stream_port=stream_port,
            username=self.user_field.text.strip(),
            password=self.pass_field.text,
            stream_auth=self.stream_auth_field.checked,
            backup_ip=backup_ip,
            backup_web_port=backup_web_port,
            backup_stream_port=backup_stream_port,
            backup_username=self.backup_user_field.text.strip(),
            backup_password=self.backup_pass_field.text,
            backup_stream_auth=self.backup_stream_auth_field.checked,
            picon_dir=self.picon_field.text.strip() or DEFAULT_PICON_DIR,
            zzpicon_dir=self.zzpicon_field.text.strip() or DEFAULT_ZZPICON_DIR,
            bigpicon_dir=self.bigpicon_field.text.strip() or DEFAULT_BIGPICON_DIR,
            video_engine=self.video_engine_key,
            pig_mode=self.pig_mode_key,
            deinterlace_mode=self.deinterlace_mode_key,
            afr_mode=self.afr_mode_key,
            skin_id=self.skin_id_key,
            infobar_style=self.infobar_style_key,
            infobar_picon_mode=self.infobar_picon_mode_key,
            infobar_timeout=self.infobar_timeout_key,
            hud_style=self.hud_style_key,
            hud_mode=self.hud_mode_key,
            use_user_skin=self.user_skin_field.checked,
            user_skin_slot=self.user_skin_slot_key,
            zap_before_stream=self.zap_before_field.checked,
            autostart_last_channel=self.autostart_last_field.checked,
            quick_zap_minibar=self.quick_zap_field.checked,
            long_ok_action=self.long_ok_action_key,
            long_up_action=self.long_up_action_key,
            long_down_action=self.long_down_action_key,
            long_ok_vod_action=self.long_ok_vod_action_key,
            long_up_vod_action=self.long_up_vod_action_key,
            long_down_vod_action=self.long_down_vod_action_key,
            remote_mode=self.remote_mode_key,
            custom_keymap=self.custom_keymap_draft,
            e2i_proxy_port=e2i_port,
            nas_nfs_ip=nas_ip,
            nas_nfs_share=nas_share,
            nas_nfs_port=nas_port,
            nas_nfs_uid=nas_uid,
            nas_nfs_gid=nas_gid,
        )
        if platform == "android":
            try:
                from jnius import autoclass
                autoclass("org.kivy.android.NfsV3Client").clearMountCache()
            except Exception:
                pass
        app.apply_skin_settings()
        app.apply_remote_settings()
        app.root.current = "main"
        app.main_screen.load_bouquets()


class FullscreenPlayerScreen(Screen):
    """Ekran pełnoekranowy dla Android TV (Live TV + Nagrania VOD + HUD 3-trybowy + Zapping + Recall + Long-OK)."""
    def __init__(self, video_backend, **kwargs):
        super().__init__(**kwargs)
        self.video_backend = video_backend
        self.vod_mode = False
        self.vod_item = None
        self.vod_url = ""
        self._num_buf = ""
        self._num_ev = None

    def set_vod_session(self, movie_item=None, url=""):
        self.vod_mode = bool(movie_item)
        self.vod_item = movie_item
        self.vod_url = url or ""

    def on_enter(self):
        app = App.get_running_app()
        if app:
            app.sync_long_ok_state()
            app.sync_signal_polling()

    def on_leave(self):
        self._cancel_num_zap()
        app = App.get_running_app()
        if app:
            app.disable_all_android_long_presses()
            app.stop_signal_polling()

    def _cancel_num_zap(self):
        if self._num_ev is not None:
            self._num_ev.cancel()
            self._num_ev = None
        self._num_buf = ""

    def _push_num_digit(self, digit_char):
        app = App.get_running_app()
        # Pojedyncze "0" bez wpisanego prefiksu działa jak Recall (powrót na poprzedni kanał jak w Enigma2)
        if not self._num_buf and digit_char == "0":
            if app and app.main_screen:
                app.main_screen.recall_previous_channel()
            return True
        if len(self._num_buf) < 4:
            self._num_buf += digit_char
        if self._num_ev is not None:
            self._num_ev.cancel()
        self.video_backend.show_toast("Wybór kanału", f"{self._num_buf}_", 1.8)
        self._num_ev = Clock.schedule_once(lambda dt: self._commit_num_zap(), 1.35)
        return True

    def _commit_num_zap(self):
        if self._num_ev is not None:
            self._num_ev.cancel()
            self._num_ev = None
        raw = self._num_buf
        self._num_buf = ""
        if not raw or not raw.isdigit():
            return
        ch_num = int(raw)
        app = App.get_running_app()
        if app and app.main_screen:
            if not app.main_screen.zap_to_channel_number(ch_num):
                self.video_backend.show_toast("Kanał", f"Brak kanału nr {ch_num} w tym bukiecie", 2.0)

    def _exec_tv_long_action(self, app, act):
        if act == "hud":
            app.toggle_hud_live(0)
        elif act == "hud_full":
            app.toggle_hud_live(2)
        elif act == "hud_maxi":
            app.toggle_hud_live(3)
        elif act == "hud_mini":
            app.toggle_hud_live(1)
        elif act == "audio":
            self._open_audio(app)
        elif act == "subs":
            self.video_backend.open_track_menu(1)
        elif act == "epg":
            app.open_epg_from("player")
        elif act == "recall":
            app.main_screen.recall_previous_channel()
        elif act == "bouquets":
            self._exit_to_main(app)
            Clock.schedule_once(lambda dt: app.main_screen.open_bouquet_modal(), 0.08)

    def _exec_vod_long_action(self, app, act):
        if act == "hud":
            app.toggle_hud_live(0)
        elif act == "hud_full":
            app.toggle_hud_live(2)
        elif act == "hud_maxi":
            app.toggle_hud_live(3)
        elif act == "hud_mini":
            app.toggle_hud_live(1)
        elif act == "audio":
            self.video_backend.open_track_menu(0)
        elif act == "subs":
            self.video_backend.open_track_menu(1)
        elif act == "pause":
            self.video_backend.toggle_pause()

    def handle_long_ok(self):
        app = App.get_running_app()
        if not app or self.video_backend.is_track_menu_open():
            return True
        if self.vod_mode:
            self._exec_vod_long_action(app, app.get_long_ok_vod_action())
        else:
            self._exec_tv_long_action(app, app.get_long_ok_action())
        return True

    def handle_long_up(self):
        app = App.get_running_app()
        if not app or self.video_backend.is_track_menu_open():
            return True
        if self.vod_mode:
            self._exec_vod_long_action(app, app.get_long_up_vod_action())
        else:
            self._exec_tv_long_action(app, app.get_long_up_action())
        return True

    def handle_long_down(self):
        app = App.get_running_app()
        if not app or self.video_backend.is_track_menu_open():
            return True
        if self.vod_mode:
            self._exec_vod_long_action(app, app.get_long_down_vod_action())
        else:
            self._exec_tv_long_action(app, app.get_long_down_action())
        return True

    def _exit_vod(self, app):
        app.save_active_vod_position()
        self.vod_mode = False
        self.vod_item = None
        self.vod_url = ""
        self.video_backend.set_vod_mode(False)
        self.video_backend.hide()
        app.root.current = "recordings"
        app.recordings_screen._render_list()
        app.recordings_screen._render_details()

    def _exit_to_main(self, app):
        if self.vod_mode:
            self._exit_vod(app)
            return
        app._awaiting_e2i_audio_pick = False
        app.main_screen._e2i_var_req += 1
        app.root.current = "main"

    def _open_audio(self, app):
        if not self.vod_mode and app.main_screen.try_open_e2i_audio_selector(return_to_player=True):
            return
        self.video_backend.open_track_menu(0)

    def _exec_player_action(self, app, action):
        if action == "player_infobar":
            self.video_backend.toggle_infobar()
            return True
        if action == "player_hud":
            app.toggle_hud_live(0)
            return True
        if action == "player_recall":
            app.main_screen.recall_previous_channel()
            return True
        if action == "player_list":
            self._exit_to_main(app)
            return True
        if action == "player_zap_prev":
            app.main_screen.zap_in_fullscreen(-1)
            return True
        if action == "player_zap_next":
            app.main_screen.zap_in_fullscreen(1)
            return True
        if action == "player_audio":
            self._open_audio(app)
            return True
        if action == "player_subs":
            self.video_backend.open_track_menu(1)
            return True
        if action == "player_epg":
            app.open_epg_from("player")
            return True
        if action == "player_menu":
            app._awaiting_e2i_audio_pick = False
            app.main_screen._e2i_var_req += 1
            app.root.current = "settings"
            return True
        if action == "player_bouquets":
            self._exit_to_main(app)
            Clock.schedule_once(lambda dt: app.main_screen.open_bouquet_modal(), 0.08)
            return True
        return False

    def _exec_vod_action(self, app, action):
        if action == "vod_infobar":
            self.video_backend.toggle_infobar()
            return True
        if action == "vod_exit":
            self._exit_vod(app)
            return True
        if action == "vod_pause":
            self.video_backend.toggle_pause()
            return True
        if action == "vod_seek_back_short":
            self.video_backend.seek_by_ms(-30000)
            return True
        if action == "vod_seek_fwd_short":
            self.video_backend.seek_by_ms(30000)
            return True
        if action == "vod_seek_fwd_long":
            self.video_backend.seek_by_ms(300000)
            return True
        if action == "vod_seek_back_long":
            self.video_backend.seek_by_ms(-300000)
            return True
        if action == "vod_audio":
            self.video_backend.open_track_menu(0)
            return True
        if action == "vod_subs":
            self.video_backend.open_track_menu(1)
            return True
        if action == "vod_hud":
            app.toggle_hud_live(0)
            return True
        return False

    def _handle_vod_dpad(self, app, key, kid):
        rmode = app.get_remote_mode() if app else "android"
        if rmode == "custom":
            c_act = app.resolve_custom_action("vod", kid)
            if c_act and self._exec_vod_action(app, c_act):
                return True
            # Bezpieczne fallbacki wyłącznie dla klawiszy nieprzypisanych w sekcji NAS / VOD
            if key == 27 or kid in ("BACK", "STOP"):
                self._exit_vod(app)
                return True
            if key == 32 or kid in ("PLAY_PAUSE", "PLAY", "PAUSE"):
                self.video_backend.toggle_pause()
                return True
            if kid == "REWIND":
                self.video_backend.seek_by_ms(-30000)
                return True
            if kid == "FAST_FWD":
                self.video_backend.seek_by_ms(30000)
                return True
            if key == 280 or kid == "CH_UP":
                self.video_backend.seek_by_ms(300000)
                return True
            if key == 281 or kid == "CH_DOWN":
                self.video_backend.seek_by_ms(-300000)
                return True
            if key in (ord("a"), ord("y"), ord("m")) or kid in ("AUDIO", "YELLOW", "MENU"):
                self.video_backend.open_track_menu(0)
                return True
            if key == ord("s") or kid == "SUBTITLES":
                self.video_backend.open_track_menu(1)
                return True
            if key in (ord("h"), ord("i")) or kid == "INFO":
                app.toggle_hud_live(0)
                return True
            return True

        if key == 27 or kid in ("BACK", "STOP"):
            self._exit_vod(app)
            return True
        if key in (13, 271, 23):
            self.video_backend.toggle_infobar()
            return True
        if key == 32 or kid in ("PLAY_PAUSE", "PLAY", "PAUSE"):
            self.video_backend.toggle_pause()
            return True
        if key == 276 or kid == "REWIND":
            self.video_backend.seek_by_ms(-30000)
            return True
        if key == 275 or kid == "FAST_FWD":
            self.video_backend.seek_by_ms(30000)
            return True
        if key in (273, 280):
            self.video_backend.seek_by_ms(300000)
            return True
        if key in (274, 281):
            self.video_backend.seek_by_ms(-300000)
            return True
        if key in (ord("a"), ord("y"), ord("m")) or kid in ("AUDIO", "YELLOW", "MENU"):
            self.video_backend.open_track_menu(0)
            return True
        if key == ord("s") or kid == "SUBTITLES":
            self.video_backend.open_track_menu(1)
            return True
        if key in (ord("h"), ord("i")) or kid == "INFO":
            app.toggle_hud_live(0)
            return True
        return True

    def handle_dpad(self, key, key_id=None):
        app = App.get_running_app()
        if self.video_backend.is_track_menu_open():
            if key == 27:
                app._awaiting_e2i_audio_pick = False
                self.video_backend.close_track_menu()
                return True
            if key == 273:
                self.video_backend.move_track_menu(-1)
                return True
            if key == 274:
                self.video_backend.move_track_menu(1)
                return True
            if key == 276:
                self.video_backend.toggle_track_tab(-1)
                return True
            if key == 275:
                self.video_backend.toggle_track_tab(1)
                return True
            if key in (13, 271, 23):
                self.video_backend.confirm_track_menu()
                return True
            return True

        if key in (ord("+"), ord("=")):
            v = self.video_backend.change_volume(0.1)
            self.video_backend.show_toast("Głośność", f"{v}%", 2.0)
            return True
        if key == ord("-"):
            v = self.video_backend.change_volume(-0.1)
            self.video_backend.show_toast("Głośność", f"{v}%", 2.0)
            return True

        kid = key_id or kivy_key_to_key_id(key)
        if self.vod_mode:
            return self._handle_vod_dpad(app, key, kid)

        # Wpis numeru kanału cyframi 0-9 (pojedyncze 0 = Recall) oraz zatwierdzenie OK / anulowanie Wstecz
        if self._num_buf:
            if key in (13, 271, 23):
                self._commit_num_zap()
                return True
            if key == 27:
                self._cancel_num_zap()
                return True

        rmode = app.get_remote_mode()

        if rmode == "custom":
            act = app.resolve_custom_action("player", kid)
            if act and self._exec_player_action(app, act):
                return True
            if 48 <= key <= 57:
                return self._push_num_digit(chr(key))
            if key == 32 or kid in ("PLAY_PAUSE", "PLAY", "PAUSE"):
                self.video_backend.toggle_pause()
                return True
            if kid == "LAST_CH" or key == 8:
                app.main_screen.recall_previous_channel()
                return True
            if key == 280 or kid == "CH_UP":
                app.main_screen.zap_in_fullscreen(1)
                return True
            if key == 281 or kid == "CH_DOWN":
                app.main_screen.zap_in_fullscreen(-1)
                return True
            if key == ord("y") or kid == "YELLOW":
                self._open_audio(app)
                return True
            if key == ord("h"):
                app.toggle_hud_live(0)
                return True
            # Bezpieczny powrót do listy na WSTECZ, jeśli nie został inaczej przypisany
            if key == 27 or kid == "BACK":
                self._exit_to_main(app)
                return True
            if key == ord("m") or kid == "MENU":
                self._exec_player_action(app, "player_menu")
                return True
            return False

        if key == 32 or kid in ("PLAY_PAUSE", "PLAY", "PAUSE"):
            self.video_backend.toggle_pause()
            return True
        if 48 <= key <= 57:
            return self._push_num_digit(chr(key))
        if kid == "LAST_CH" or key == 8:
            app.main_screen.recall_previous_channel()
            return True

        if key == ord("h") or (rmode == "android" and kid == "INFO"):
            app.toggle_hud_live(0)
            return True

        if rmode == "enigma2":
            if key in (27, 273, 274, ord("r")):
                self._exit_to_main(app)
                return True
            if key in (13, 271, 23):
                self.video_backend.toggle_infobar()
                return True
            if key in (276, 281):
                app.main_screen.zap_in_fullscreen(-1)
                return True
            if key in (275, 280):
                app.main_screen.zap_in_fullscreen(1)
                return True
            if key in (ord("a"), ord("y")):
                self._open_audio(app)
                return True
            if key == ord("s"):
                self.video_backend.open_track_menu(1)
                return True
            if key == ord("e"):
                app.open_epg_from("player")
                return True
            if key == ord("i") or kid == "INFO":
                app.toggle_hud_live(0)
                return True
            if key == ord("m"):
                app._awaiting_e2i_audio_pick = False
                app.main_screen._e2i_var_req += 1
                app.root.current = "settings"
                return True
            if key == ord("g"):
                self._exit_to_main(app)
                Clock.schedule_once(lambda dt: app.main_screen.open_bouquet_modal(), 0.08)
                return True
            if key == ord("b"):
                self._exit_to_main(app)
                Clock.schedule_once(lambda dt: app.main_screen.load_bouquets(), 0.08)
                return True
            return False

        # Domyślny tryb "android" (identyczny z v1.6 + INFO/h przełącza HUD)
        if key == 27:
            self._exit_to_main(app)
            return True
        if key in (13, 271, 23):
            self.video_backend.toggle_infobar()
            return True
        if key == 273:
            app.main_screen.zap_in_fullscreen(-1)
            return True
        if key == 274:
            app.main_screen.zap_in_fullscreen(1)
            return True
        if key in (276, ord("a"), ord("m")):
            self._open_audio(app)
            return True
        if key == ord("s"):
            self.video_backend.open_track_menu(1)
            return True
        if key in (ord("e"), 275):
            app.open_epg_from("player")
            return True
        return False


class EPGScreen(Screen):
    """Pełny ekran EPG v1.3: natychmiastowy interfejs z animacją ładowania + 2x Lewo na EPG/MENU/EXIT."""
    def __init__(self, video_backend, picon_manager, **kwargs):
        super().__init__(**kwargs)
        self.video_backend = video_backend
        self.picon_manager = picon_manager
        self.return_screen = "main"
        self.channel_item = None
        self.bouquet_items, self.bouquet_ref = [], ""
        self.mode, self.single_events, self.multi_rows = "single", [], []
        self.sel_idx, self.row_widgets = 0, []
        self._req_id = self._sim_req_id = 0
        self._sim_ev = None
        self._pending_fetch_mode = None
        self._lbtn_focus = False
        self._lbtn_idx = 0
        self._left_timer = None
        self._epg_active_is_backup = False
        self.active_modal = None
        self._clock_ev = None

        root = BoxLayout(orientation="horizontal", padding=dp(14), spacing=dp(12))
        self._root_box = root

        left_col = BoxLayout(orientation="vertical", size_hint_x=0.37, spacing=dp(6))
        left_box = EnigmaFrame(bg=C_PANEL, border=C_BORDER, radius=10, orientation="vertical",
                               padding=(dp(12), dp(8)), spacing=dp(5))
        self._left_box = left_box

        self.left_ev_title = make_label("EPG", 18, C_CYAN, halign="center", size_hint_y=None, height=dp(26))
        self.left_ch_name = make_label("", 16.5, C_WHITE, halign="center", bold=True, size_hint_y=None, height=dp(24))
        left_box.add_widget(self.left_ev_title)
        left_box.add_widget(self.left_ch_name)

        self.pig_frame = EnigmaFrame(bg=(0.01, 0.015, 0.025, 1), border=C_BORDER, radius=6,
                                     padding=dp(3), size_hint_y=0.45)
        self.pig_image = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        self.pig_frame.add_widget(self.pig_image)
        self.pig_frame.bind(pos=self._sync_pig, size=self._sync_pig, on_touch_down=self._on_pig_touch)
        left_box.add_widget(self.pig_frame)

        trow = BoxLayout(size_hint_y=None, height=dp(22), spacing=dp(8))
        self.left_start = make_label("", 14, C_WHITE, bold=True, size_hint_x=None, width=dp(48), shorten=False)
        bh = BoxLayout(padding=(0, dp(7)))
        self.left_progress = GradientProgressBar(framed=False)
        bh.add_widget(self.left_progress)
        self.left_end = make_label("", 14, C_WHITE, halign="right", bold=True, size_hint_x=None, width=dp(48), shorten=False)
        trow.add_widget(self.left_start)
        trow.add_widget(bh)
        trow.add_widget(self.left_end)
        left_box.add_widget(trow)

        self.left_sub_title = make_label("", 14, C_CYAN, halign="center", valign="top",
                                         shorten=False, size_hint_y=None, height=dp(36))
        left_box.add_widget(self.left_sub_title)

        info_card = EnigmaFrame(bg=(0.02, 0.03, 0.05, 0.9), border=C_BORDER_SUB, radius=10,
                                orientation="horizontal", padding=dp(10), spacing=dp(10), size_hint_y=0.35)
        self._info_card = info_card
        self.left_picon = Image(allow_stretch=True, keep_ratio=True, size_hint_x=0.58, opacity=0)
        info_card.add_widget(self.left_picon)
        info_card.add_widget(make_label(
            "[b][color=#5CC8FF]i[/color][color=#D93838]i[/color][/b]\n[size=11sp][color=#8C99A8]INFO EPG[/color][/size]",
            34, C_WHITE, halign="center", markup=True, shorten=False, size_hint_x=0.42,
        ))
        left_box.add_widget(info_card)
        left_col.add_widget(left_box)

        lbtns = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(10), padding=(dp(10), 0))
        self._lbtn_actions = [self._toggle_info_single, self._open_settings, self.go_back]
        self._lbtn_widgets = []
        for txt, fn in (("EPG", self._toggle_info_single), ("MENU", self._open_settings), ("EXIT", self.go_back)):
            b = PillButton(text=txt, accent=C_CYAN, font_size=13.5)
            b.bind(on_release=lambda *a, f=fn: f())
            lbtns.add_widget(b)
            self._lbtn_widgets.append(b)
        left_col.add_widget(lbtns)
        root.add_widget(left_col)

        right_col = BoxLayout(orientation="vertical", size_hint_x=0.63, spacing=dp(6))

        top_row = BoxLayout(size_hint_y=None, height=dp(48))
        self.toast_lbl = make_label("", 13.5, C_MINT, bold=True)
        top_row.add_widget(self.toast_lbl)
        clk_box = BoxLayout(orientation="vertical", size_hint_x=None, width=dp(220))
        self.clock_lbl = make_label("00:00:00", 18, C_CYAN, halign="right", valign="bottom", shorten=False)
        self.date_lbl = make_label("", 13.5, C_CYAN, halign="right", valign="top", shorten=False)
        clk_box.add_widget(self.clock_lbl)
        clk_box.add_widget(self.date_lbl)
        top_row.add_widget(clk_box)
        right_col.add_widget(top_row)

        main_card = EnigmaFrame(bg=C_PANEL, border=C_BORDER, radius=10, orientation="vertical",
                                padding=(dp(14), dp(10)), spacing=dp(6))
        self._main_card = main_card
        hdr = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(10))
        self.hdr_channel = make_label("", 18, C_MINT, bold=True, size_hint_x=0.46)
        self.hdr_time = make_label("", 16, C_CYAN, halign="center", size_hint_x=0.38, shorten=False)
        self.hdr_dur = make_label("", 16, C_CYAN, halign="right", size_hint_x=0.16, shorten=False)
        hdr.add_widget(self.hdr_channel)
        hdr.add_widget(self.hdr_time)
        hdr.add_widget(self.hdr_dur)
        main_card.add_widget(hdr)

        sep = Widget(size_hint_y=None, height=dp(1))
        with sep.canvas:
            self._sep_col = Color(*C_BORDER)
            sep_r = Rectangle(pos=sep.pos, size=sep.size)
        sep.bind(pos=lambda i, v: setattr(sep_r, "pos", v), size=lambda i, v: setattr(sep_r, "size", v))
        main_card.add_widget(sep)

        self.body_container = BoxLayout(orientation="vertical", spacing=dp(6))
        main_card.add_widget(self.body_container)

        self.loading_panel = LoadingPanel("Pobieram EPG z dekodera")

        self.info_scroll = ScrollView(bar_width=dp(4), bar_color=C_CYAN)
        self.info_text = Label(text="", markup=True, font_size=sp(15), color=C_GRAY,
                               halign="left", valign="top", size_hint_y=None)
        self.info_text.bind(
            width=lambda inst, w: setattr(inst, "text_size", (w - dp(8), None)),
            texture_size=lambda inst, ts: setattr(inst, "height", ts[1] + dp(12)),
        )
        self.info_scroll.add_widget(self.info_text)

        self.table_view = BoxLayout(orientation="vertical", spacing=dp(5))
        self.tbl_hdr = BoxLayout(size_hint_y=None, height=dp(22), padding=(dp(10), 0), spacing=dp(8))
        self.th1 = make_label("DATA", 12, C_MUTED, bold=True, size_hint_x=None, width=dp(80), shorten=False)
        self.th2 = make_label("GODZINA", 12, C_MUTED, bold=True, size_hint_x=None, width=dp(100), shorten=False)
        self.th3 = make_label("AUDYCJA", 12, C_MUTED, bold=True)
        self.th4 = make_label("CZAS", 12, C_MUTED, halign="right", bold=True, size_hint_x=None, width=dp(64), shorten=False)
        for th in (self.th1, self.th2, self.th3, self.th4):
            self.tbl_hdr.add_widget(th)
        self.table_view.add_widget(self.tbl_hdr)

        self.tbl_scroll = ScrollView(bar_width=dp(4), bar_color=C_CYAN, size_hint_y=0.72)
        self.tbl_box = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2))
        self.tbl_box.bind(minimum_height=self.tbl_box.setter("height"))
        self.tbl_scroll.add_widget(self.tbl_box)
        self.table_view.add_widget(self.tbl_scroll)

        desc_box = EnigmaFrame(bg=(0.018, 0.024, 0.036, 1), border=C_BORDER_SUB, radius=8,
                               padding=(dp(10), dp(6)), size_hint_y=0.28)
        self._desc_box = desc_box
        self.tbl_desc = make_label("", 13, C_GRAY, valign="top", shorten=False)
        desc_box.add_widget(self.tbl_desc)
        self.table_view.add_widget(desc_box)

        right_col.add_widget(main_card)

        bbar = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(12), padding=(dp(8), 0))
        for txt, col, fn in (
            ("Info / Opis", (0.88, 0.24, 0.24, 1), lambda: self.set_mode("info")),
            ("Dodaj timer", (0.24, 0.78, 0.40, 1), self.add_timer_for_selected),
            ("Pojedynczy EPG", (0.92, 0.78, 0.22, 1), lambda: self.set_mode("single")),
            ("Multi EPG", C_CYAN, lambda: self.set_mode("multi")),
        ):
            btn = PillButton(text=txt, accent=col, underline=True, font_size=13.5)
            btn.bind(on_release=lambda *a, f=fn: f())
            bbar.add_widget(btn)
        right_col.add_widget(bbar)

        root.add_widget(right_col)
        self.add_widget(root)
        self._update_clock(0)

    def apply_theme(self, tm):
        if not tm:
            return
        self._theme = tm
        ox, oy = tm.overscan()
        pad = tm.layout("panel_padding", 14.0)
        self._root_box.padding = (dp(pad + ox), dp(pad + oy))
        rad = tm.metric("radius_panel", 10.0)
        lw = tm.metric("border_width", 1.0)
        is_fl = tm.is_frameless()
        grad = tm.panel_gradient_texture()
        self._left_box.apply_theme_style(bg=tm.color("bg_panel"), border=tm.color("border"), radius=rad, lw=lw, grad_tex=grad)
        self._main_card.apply_theme_style(bg=tm.color("bg_panel"), border=tm.color("border"), radius=rad, lw=lw, grad_tex=grad)
        self.pig_frame.apply_theme_style(bg=(0.01, 0.015, 0.025, 1), border=tm.color("border"), radius=(max(2.0, rad - 2.0) if is_fl else max(6.0, rad - 4.0)), lw=0.0 if is_fl else lw)
        self._info_card.apply_theme_style(bg=tm.color("bg_card"), border=tm.color("border_sub"), radius=(0.0 if is_fl else max(6.0, rad - 2.0)), lw=0.0 if is_fl else lw)
        self._desc_box.apply_theme_style(bg=tm.color("bg_card"), border=tm.color("border_sub"), radius=(max(2.0, rad - 1.5) if is_fl else max(6.0, rad - 2.0)), lw=0.0 if is_fl else lw)
        self._sep_col.rgba = (1.0, 1.0, 1.0, 0.08) if is_fl else tm.color("border")
        for b in self._lbtn_widgets:
            b.apply_theme(tm)
        self.left_ev_title.color = tm.color("accent")
        self.hdr_channel.color = tm.color("accent_secondary")
        self.hdr_time.color = tm.color("accent")
        self.hdr_dur.color = tm.color("accent")
        self.clock_lbl.color = tm.color("accent")
        self.date_lbl.color = tm.color("accent")

    def _show_loading_state(self, message="Pobieram EPG z dekodera"):
        self.body_container.clear_widgets()
        self.body_container.add_widget(self.loading_panel)
        self.loading_panel.start(message)

    def _stop_loading_state(self):
        self.loading_panel.stop()

    def _refresh_lbtn_focus(self):
        for i, b in enumerate(self._lbtn_widgets):
            b.set_tv_focus(self._lbtn_focus and i == self._lbtn_idx, danger=(i == 2))

    def _enter_lbtn_focus(self, idx=0):
        self._lbtn_focus = True
        self._lbtn_idx = idx
        self._refresh_lbtn_focus()
        self.toast_lbl.text = "Pasek EPG / MENU / EXIT   •   ◄► wybór   •   OK zatwierdź   •   ▲▼ powrót"

    def _exit_lbtn_focus(self):
        if self._lbtn_focus:
            self._lbtn_focus = False
            self._refresh_lbtn_focus()
            self.toast_lbl.text = ""

    def on_enter(self):
        self._exit_lbtn_focus()
        self._update_clock(0)
        if self._clock_ev is None:
            self._clock_ev = Clock.schedule_interval(self._update_clock, 1.0)
        self._sync_pig()
        Clock.schedule_once(lambda dt: self._sync_pig(), 0.08)
        Clock.schedule_once(lambda dt: self._sync_pig(), 0.25)
        if self._pending_fetch_mode:
            mode = self._pending_fetch_mode
            self._pending_fetch_mode = None
            Clock.schedule_once(lambda dt, m=mode: self._trigger_fetch_for_mode(m), 0.05)

    def on_leave(self):
        self._stop_loading_state()
        self._exit_lbtn_focus()
        if self._clock_ev is not None:
            self._clock_ev.cancel()
            self._clock_ev = None
        if self._sim_ev is not None:
            self._sim_ev.cancel()
            self._sim_ev = None
        if self._left_timer:
            self._left_timer.cancel()
            self._left_timer = None

    def _sync_pig(self, *args):
        app = App.get_running_app()
        if app and app.root and app.root.current == "epg":
            self.video_backend.sync_pig_widget(self.pig_frame)

    def _update_clock(self, dt):
        now = datetime.datetime.now()
        self.clock_lbl.text = now.strftime("%H:%M:%S")
        self.date_lbl.text = f"{PL_DAYS[now.weekday()]} {now.day} {PL_MONTHS[now.month]} {now.year}"

    def _open_settings(self):
        self._exit_lbtn_focus()
        App.get_running_app().root.current = "settings"

    def _toggle_info_single(self):
        self._exit_lbtn_focus()
        self.set_mode("info" if self.mode != "info" else "single")

    def _on_pig_touch(self, widget, touch):
        if widget.collide_point(*touch.pos) and touch.button == "left" and self.channel_item:
            App.get_running_app().main_screen.play_channel_fullscreen(self.channel_item)
            return True
        return False

    def go_back(self):
        self._exit_lbtn_focus()
        app = App.get_running_app()
        if self.return_screen == "player" and self.channel_item and self.video_backend.is_embedded:
            app.main_screen.play_channel_fullscreen(self.channel_item)
        else:
            app.root.current = "main"

    def open_for_channel(self, channel_item, bouquet_items, bouquet_ref,
                         return_screen="main", start_mode="single", initial_now_ev=None):
        self._req_id += 1
        self._exit_lbtn_focus()
        self.channel_item = channel_item
        self.bouquet_items = [it for it in bouquet_items if it["type"] == "channel"]
        self.bouquet_ref = bouquet_ref
        self.return_screen = return_screen
        app = App.get_running_app()
        self._epg_active_is_backup = bool(
            app and app.main_screen and (app.main_screen._webif_active_is_backup or app.main_screen._using_backup_decoder)
        )
        self.toast_lbl.text = ""
        self.single_events, self.multi_rows, self.sel_idx = [], [], 0
        self.row_widgets = []
        self.tbl_box.clear_widgets()
        self.mode = start_mode

        sref = channel_item.get("sref", "")
        name = clean_epg_text(channel_item.get("name", ""), single_line=True)
        self.left_ch_name.text = self.hdr_channel.text = name
        self._update_event_headers(name, initial_now_ev or {})
        self.left_picon.opacity = self.pig_image.opacity = 0
        self.picon_manager.get_picon(sref, name, self._on_picon)

        msg = "Pobieram Multi EPG z dekodera" if start_mode == "multi" else "Pobieram EPG z dekodera"
        self._show_loading_state(msg)
        self._pending_fetch_mode = start_mode

    def _trigger_fetch_for_mode(self, mode):
        if mode == "multi":
            self._fetch_multi_epg()
        else:
            self._fetch_single_epg()

    def _on_picon(self, sref, tex):
        if self.channel_item and self.channel_item.get("sref") == sref and tex:
            self.left_picon.texture, self.left_picon.opacity = tex, 1.0
            if not (self.video_backend.is_embedded and self.video_backend.is_playing):
                self.pig_image.texture, self.pig_image.opacity = tex, 0.85

    def set_mode(self, mode, fetch=False):
        self.mode = mode
        if mode == "info":
            if not self.single_events or fetch:
                self._show_loading_state("Pobieram EPG z dekodera")
                self._fetch_single_epg()
            else:
                self._stop_loading_state()
                self.body_container.clear_widgets()
                self.body_container.add_widget(self.info_scroll)
                self._render_info_view()
        elif mode == "single":
            self.th1.text, self.th2.text, self.th3.text, self.th4.text = "DATA", "GODZINA", "AUDYCJA", "CZAS"
            if not self.single_events or fetch:
                self._show_loading_state("Pobieram EPG z dekodera")
                self._fetch_single_epg()
            else:
                self._stop_loading_state()
                self.body_container.clear_widgets()
                self.body_container.add_widget(self.table_view)
                self._render_single_table()
        elif mode == "multi":
            self.th1.text, self.th2.text, self.th3.text, self.th4.text = "KANAŁ", "TERAZ", "AUDYCJA  /  NASTĘPNIE", "KONIEC"
            self._show_loading_state("Pobieram Multi EPG z dekodera")
            self._fetch_multi_epg()

    def _get_epg_profiles(self, cfg):
        return get_ordered_webif_profiles(cfg, prefer_backup=self._epg_active_is_backup)

    def _fetch_single_epg(self):
        if not self.channel_item:
            return
        self._req_id += 1
        rid = self._req_id
        sref = normalize_dvb_sref(self.channel_item.get("sref", ""))
        cfg = dict(App.get_running_app().config_data)
        profiles = self._get_epg_profiles(cfg)

        def worker():
            evs, err_msg, notice_msg, used_backup = [], "", "", False
            if not profiles:
                err_msg = "Brak skonfigurowanego adresu IP dekodera."
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                url = f"{base}/api/epgservice?sRef={urllib.parse.quote(sref, safe='')}"
                try:
                    req = make_webif_request(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=8) as r:
                        evs = clean_epg_events(json.loads(r.read().decode("utf-8")).get("events", []))
                    if not evs and is_e2iplayer_sref(sref):
                        alt = short_sref(sref)
                        if alt and alt != sref:
                            alt_url = f"{base}/api/epgservice?sRef={urllib.parse.quote(alt, safe='')}"
                            req2 = make_webif_request(alt_url, profile=prof)
                            with urllib.request.urlopen(req2, timeout=6) as r2:
                                evs = clean_epg_events(json.loads(r2.read().decode("utf-8")).get("events", []))
                    err_msg = ""
                    used_backup = bool(prof["is_backup"])
                    if used_backup:
                        notice_msg = f"EPG: dekoder zapasowy ({prof['ip']}:{prof['web_port']})"
                    break
                except urllib.error.HTTPError as e:
                    cur_err = (
                        f"Błąd 401 ({prof['ip']}:{prof['web_port']}): sprawdź login i hasło OpenWebif."
                        if e.code == 401
                        else f"Błąd HTTP {e.code} ({prof['ip']}:{prof['web_port']}) podczas pobierania EPG."
                    )
                except Exception as e:
                    cur_err = f"Błąd pobierania EPG ({prof['ip']}:{prof['web_port']}): {e}"
                err_msg = cur_err if not err_msg else f"{err_msg} | {cur_err}"
            Clock.schedule_once(lambda dt: self._on_single_epg(rid, evs, err_msg, notice_msg, used_backup))

        threading.Thread(target=worker, daemon=True).start()

    def _on_single_epg(self, rid, events, err_msg="", notice_msg="", used_backup=False):
        if rid != self._req_id:
            return
        self._stop_loading_state()
        if not err_msg:
            self._epg_active_is_backup = bool(used_backup)
        now_ts = time.time()
        self.single_events = [e for e in events if (e.get("begin_timestamp") or 0) + (e.get("duration_sec") or 0) >= now_ts - 60] or events
        self.sel_idx = 0
        if err_msg:
            self.toast_lbl.text = err_msg
        elif notice_msg:
            self.toast_lbl.text = notice_msg
        if self.mode == "info":
            self.body_container.clear_widgets()
            self.body_container.add_widget(self.info_scroll)
            self._render_info_view(err_msg)
        elif self.mode == "single":
            self.th1.text, self.th2.text, self.th3.text, self.th4.text = "DATA", "GODZINA", "AUDYCJA", "CZAS"
            self.body_container.clear_widgets()
            self.body_container.add_widget(self.table_view)
            self._render_single_table(err_msg)

    def _render_single_table(self, err_msg=""):
        self.tbl_box.clear_widgets()
        self.row_widgets = []
        if not self.single_events:
            txt = err_msg or "Brak danych EPG dla tego kanału."
            self.tbl_box.add_widget(make_label(txt, 15, C_ERROR if err_msg else C_MUTED, halign="center",
                                               size_hint_y=None, height=dp(60)))
            self.tbl_desc.text = ""
            return

        rid = self._req_id
        events_slice = self.single_events[:100]

        def add_batch(start_i):
            if rid != self._req_id or self.mode != "single":
                return
            end_i = min(len(events_slice), start_i + 24)
            for i in range(start_i, end_i):
                ev = events_slice[i]
                b, d = ev.get("begin_timestamp") or 0, ev.get("duration_sec") or 0
                row = EPGTableRow(i, self._on_table_row_click, theme=getattr(self, "_theme", None))
                row.col1.text = fmt_epg_date_short(b)
                row.col2.text = f"{fmt_epg_time(b)} - {fmt_epg_time(b + d)}" if b else ""
                row.col3.text = f"[b]{escape_markup(clean_epg_text(ev.get('title', ''), single_line=True))}[/b]"
                row.col4.text = f"{int(d // 60)} min" if d else ""
                self.tbl_box.add_widget(row)
                self.row_widgets.append(row)
            if start_i == 0:
                self.sel_idx = max(0, min(self.sel_idx, len(self.row_widgets) - 1))
                self._highlight_table_row()
            if end_i < len(events_slice):
                Clock.schedule_once(lambda dt, nxt=end_i: add_batch(nxt), 0.015)

        add_batch(0)

    def _fetch_multi_epg(self):
        if not self.bouquet_ref:
            self._stop_loading_state()
            return
        self._req_id += 1
        rid = self._req_id
        cfg = dict(App.get_running_app().config_data)
        bref_q = urllib.parse.quote(self.bouquet_ref, safe="")
        profiles = self._get_epg_profiles(cfg)

        def worker():
            now_map, next_map, err_msg, notice_msg, used_backup = {}, {}, "", "", False
            if not profiles:
                err_msg = "Brak skonfigurowanego adresu IP dekodera."
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                cur_now, cur_next, cur_err = {}, {}, ""
                ok_any = False
                for path_q, target in (
                    (f"/api/epgnow?bRef={bref_q}", cur_now),
                    (f"/api/epgnext?bRef={bref_q}", cur_next),
                ):
                    try:
                        req = make_webif_request(base + path_q, profile=prof)
                        with urllib.request.urlopen(req, timeout=8) as r:
                            for ev in clean_epg_events(json.loads(r.read().decode("utf-8")).get("events", [])):
                                if ev.get("sref"):
                                    ev_ref = ev["sref"]
                                    target[ev_ref] = ev
                                    sh = short_sref(ev_ref)
                                    if sh and sh != ev_ref:
                                        target.setdefault(sh, ev)
                        ok_any = True
                    except urllib.error.HTTPError as e:
                        if e.code == 401:
                            cur_err = f"Błąd 401 ({prof['ip']}:{prof['web_port']}): sprawdź login i hasło OpenWebif."
                        elif not cur_err:
                            cur_err = f"Błąd HTTP {e.code} ({prof['ip']}:{prof['web_port']}) Multi EPG."
                    except Exception as e:
                        if not cur_err:
                            cur_err = f"Błąd Multi EPG ({prof['ip']}:{prof['web_port']}): {e}"
                if ok_any:
                    now_map, next_map = cur_now, cur_next
                    err_msg = ""
                    used_backup = bool(prof["is_backup"])
                    if used_backup:
                        notice_msg = f"Multi EPG: dekoder zapasowy ({prof['ip']}:{prof['web_port']})"
                    break
                err_msg = cur_err if not err_msg else f"{err_msg} | {cur_err}"
            Clock.schedule_once(lambda dt: self._on_multi_epg(rid, now_map, next_map, err_msg, notice_msg, used_backup))

        threading.Thread(target=worker, daemon=True).start()

    def _on_multi_epg(self, rid, now_map, next_map, err_msg="", notice_msg="", used_backup=False):
        if rid != self._req_id or self.mode != "multi":
            return
        self._stop_loading_state()
        if not err_msg:
            self._epg_active_is_backup = bool(used_backup)
        self.body_container.clear_widgets()
        self.body_container.add_widget(self.table_view)
        self.multi_rows, self.row_widgets = [], []
        self.tbl_box.clear_widgets()
        if err_msg:
            self.toast_lbl.text = err_msg
        elif notice_msg:
            self.toast_lbl.text = notice_msg

        cur_sref = self.channel_item.get("sref", "") if self.channel_item else ""
        start_sel = 0
        for idx, ch in enumerate(self.bouquet_items):
            sref = ch["sref"]
            sh = short_sref(sref)
            self.multi_rows.append({
                "ch": ch,
                "now": now_map.get(sref) or now_map.get(sh),
                "next": next_map.get(sref) or next_map.get(sh),
            })
            if sref == cur_sref:
                start_sel = idx

        if not self.multi_rows:
            self.tbl_box.add_widget(make_label("Brak kanałów w bieżącym bukiecie.", 15, C_MUTED, halign="center",
                                               size_hint_y=None, height=dp(60)))
            return

        total = len(self.multi_rows)
        highlighted = [False]

        def add_batch(start_i):
            if rid != self._req_id or self.mode != "multi":
                return
            end_i = min(total, start_i + 25)
            for idx in range(start_i, end_i):
                rec = self.multi_rows[idx]
                ch, ev_now, ev_nxt = rec["ch"], rec["now"], rec["next"]
                row = EPGTableRow(idx, self._on_table_row_click, theme=getattr(self, "_theme", None))
                row.col1.width, row.col2.width = dp(145), dp(58)
                row.col1.text = f"{ch['num']}. {clean_epg_text(ch['name'], single_line=True)}"
                row.col1.color = C_MINT
                if ev_now and ev_now.get("title"):
                    b, d = ev_now.get("begin_timestamp") or 0, ev_now.get("duration_sec") or 0
                    row.col2.text = fmt_epg_time(b)
                    now_t = clean_epg_text(ev_now.get("title", ""), single_line=True)
                    nxt_t = clean_epg_text(ev_nxt.get("title", ""), single_line=True) if ev_nxt else ""
                    nxt_txt = f"  [color=#48BF84]| {fmt_epg_time(ev_nxt.get('begin_timestamp'))} {escape_markup(nxt_t)}[/color]" if nxt_t else ""
                    row.col3.text = f"[color=#F2F5FA]{escape_markup(now_t)}[/color]{nxt_txt}"
                    row.col4.text = fmt_epg_time(b + d) if b and d else ""
                else:
                    row.col2.text, row.col3.text, row.col4.text = "--:--", "[color=#6D7682]Brak danych EPG[/color]", ""
                self.tbl_box.add_widget(row)
                self.row_widgets.append(row)

            if not highlighted[0] and len(self.row_widgets) > start_sel:
                self.sel_idx = start_sel
                self._highlight_table_row()
                highlighted[0] = True
            elif start_i == 0 and not highlighted[0] and self.row_widgets:
                self.sel_idx = 0
                self._highlight_table_row()

            if end_i < total:
                Clock.schedule_once(lambda dt, nxt=end_i: add_batch(nxt), 0.015)

        add_batch(0)

    def _on_table_row_click(self, idx):
        self._exit_lbtn_focus()
        if idx == self.sel_idx:
            self._activate_selected()
        else:
            self.sel_idx = idx
            self._highlight_table_row()

    def _highlight_table_row(self):
        if not self.row_widgets:
            return
        self.sel_idx = max(0, min(self.sel_idx, len(self.row_widgets) - 1))
        for i, rw in enumerate(self.row_widgets):
            rw.set_selected(i == self.sel_idx)
        self.tbl_scroll.scroll_to(self.row_widgets[self.sel_idx], padding=dp(36), animate=False)

        if self.mode == "single" and self.sel_idx < len(self.single_events):
            ev = self.single_events[self.sel_idx]
            self._update_event_headers(self.channel_item.get("name", ""), ev)
            desc = clean_epg_text(ev.get("longdesc") or ev.get("shortdesc") or "", single_line=True)
            self.tbl_desc.text = (desc or "Brak szczegółowego opisu.") + "   [OK = opis | ► = Multi EPG | 2×◄ = EPG/MENU/EXIT]"
        elif self.mode == "multi" and self.sel_idx < len(self.multi_rows):
            rec = self.multi_rows[self.sel_idx]
            ev = rec["now"] or {}
            self._update_event_headers(rec["ch"]["name"], ev)
            desc = clean_epg_text(ev.get("longdesc") or ev.get("shortdesc") or "", single_line=True)
            self.tbl_desc.text = (desc or "Brak opisu audycji.") + "   [OK = przełącz | ◄ = Pojedynczy | 2×◄ = EPG/MENU/EXIT]"

    def _update_event_headers(self, ch_name, ev):
        ch_clean = clean_epg_text(ch_name, single_line=True)
        title = clean_epg_text(ev.get("title", ""), single_line=True) if ev else ""
        b, d = (ev.get("begin_timestamp") or 0) if ev else 0, (ev.get("duration_sec") or 0) if ev else 0
        now_ts = time.time()
        self.hdr_channel.text = self.left_ch_name.text = ch_clean
        self.left_ev_title.text, self.left_sub_title.text = (title or ch_clean), title

        if b > 0 and d > 0:
            t1, t2 = fmt_epg_time(b), fmt_epg_time(b + d)
            self.hdr_time.text = f"{fmt_epg_date_short(b)}, {t1} - {t2}"
            self.hdr_dur.text = f"{int(d // 60)} min"
            self.left_start.text, self.left_end.text = t1, t2
            self.left_progress.set_progress(max(0.0, min(1.0, (now_ts - b) / d)) if b <= now_ts else 0.0, visible=True)
        else:
            self.hdr_time.text = self.hdr_dur.text = self.left_start.text = self.left_end.text = ""
            self.left_progress.set_progress(0.0, visible=False)

    def _render_info_view(self, err_msg=""):
        if not self.single_events:
            self.info_text.text = err_msg or "Brak danych EPG dla wybranego kanału."
            return
        self.sel_idx = max(0, min(self.sel_idx, len(self.single_events) - 1))
        ev = self.single_events[self.sel_idx]
        self._update_event_headers(self.channel_item.get("name", "") if self.channel_item else "", ev)
        self._set_info_markup(ev, None)
        # Krótkie opóźnienie: przy przewijaniu ▲/▼ zapytanie idzie tylko dla audycji, na której się zatrzymano
        if self._sim_ev is not None:
            self._sim_ev.cancel()
            self._sim_ev = None
        self._sim_req_id += 1
        self._sim_ev = Clock.schedule_once(lambda dt, e=ev: self._fetch_similar_events(e), 0.35)

    def _set_info_markup(self, ev, similar_lines):
        title = escape_markup(clean_epg_text(ev.get("title") or "", single_line=True))
        shortd = escape_markup(clean_epg_text(ev.get("shortdesc") or "", single_line=False))
        longd = escape_markup(clean_epg_text(ev.get("longdesc") or "", single_line=False))
        parts = []
        if title:
            parts.append(f"[color=#F2F5FA][b]{title}[/b][/color]\n")
        if shortd and shortd != title:
            parts.append(f"[color=#D5DCE4]{shortd}[/color]\n")
        parts.append(f"[color=#C4CDD8]{longd}[/color]\n" if longd else ("" if shortd else "[color=#7A8492]Brak opisu audycji.[/color]\n"))
        if similar_lines is None:
            parts.append("\n[color=#7A8492]Szukam podobnych audycji...[/color]")
        elif similar_lines:
            parts.append("\n[color=#F2F5FA]Podobne audycje:[/color]")
            parts.extend(f"[color=#B5C0CE]{escape_markup(ln)}[/color]" for ln in similar_lines)
        self.info_text.text = "\n".join(parts)

    def _fetch_similar_events(self, ev):
        title = clean_epg_text(ev.get("title") or "", single_line=True)
        if not title:
            return self._set_info_markup(ev, [])
        self._sim_req_id += 1
        rid = self._sim_req_id
        q = title.split(":")[0].strip() if ":" in title and len(title.split(":")[0].strip()) >= 5 else title
        cfg = dict(App.get_running_app().config_data)
        profiles = self._get_epg_profiles(cfg)

        def worker():
            lines = []
            for prof in profiles:
                url = f"http://{prof['ip']}:{prof['web_port']}/api/epgsearch?search={urllib.parse.quote(q)}"
                try:
                    req = make_webif_request(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=5) as r:
                        evs = clean_epg_events(json.loads(r.read().decode("utf-8")).get("events", []))
                    for e in evs:
                        if e.get("id") == ev.get("id"):
                            continue
                        b = e.get("begin_timestamp") or 0
                        if b > 0:
                            dt = datetime.datetime.fromtimestamp(b)
                            sname = clean_epg_text(e.get("sname", ""), single_line=True)
                            lines.append(f"{dt.day} {PL_MONTHS_SHORT[dt.month]} {dt.year}, {dt.strftime('%H:%M')} - {sname}")
                            if len(lines) >= 6:
                                break
                    break
                except Exception:
                    continue
            Clock.schedule_once(lambda dt: self._apply_similar(rid, ev, lines))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_similar(self, rid, ev, lines):
        if rid == self._sim_req_id and self.mode == "info":
            self._set_info_markup(ev, lines)

    def add_timer_for_selected(self):
        ev, sref = None, self.channel_item.get("sref", "") if self.channel_item else ""
        ch_name = self.channel_item.get("name", "") if self.channel_item else ""
        if self.mode in ("single", "info") and self.sel_idx < len(self.single_events):
            ev = self.single_events[self.sel_idx]
        elif self.mode == "multi" and self.sel_idx < len(self.multi_rows):
            rec = self.multi_rows[self.sel_idx]
            sref, ev = rec["ch"]["sref"], rec["now"]
            ch_name = rec["ch"].get("name", ch_name)

        sref = normalize_dvb_sref(sref)
        if not sref or not ev or not (ev.get("begin_timestamp") or ev.get("id")):
            self.toast_lbl.text = "Brak danych audycji do zaplanowania timera."
            return
        app = App.get_running_app()
        cfg = dict(app.config_data)
        profiles = self._get_epg_profiles(cfg)
        if self.active_modal:
            try:
                self.active_modal.dismiss()
            except Exception:
                pass
        modal = TimerAddModal(
            channel_name=ch_name,
            sref=sref,
            event=ev,
            profiles=profiles,
            make_req_fn=make_webif_request,
            clean_text_fn=clean_epg_text,
            on_done=lambda ok, msg: setattr(self.toast_lbl, "text", msg),
            theme=getattr(app, "theme_manager", None),
        )
        modal.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = modal
        modal.open()

    def _activate_selected(self):
        if self.mode == "single":
            self.set_mode("info")
        elif self.mode == "info":
            self.set_mode("single")
        elif self.mode == "multi" and self.sel_idx < len(self.multi_rows):
            App.get_running_app().main_screen.play_channel_fullscreen(self.multi_rows[self.sel_idx]["ch"])

    def _delayed_prev_mode(self, dt):
        self._left_timer = None
        prv = {"single": "info", "info": "multi", "multi": "single"}
        self.set_mode(prv.get(self.mode, "single"))

    def handle_dpad(self, key):
        if self.active_modal:
            if hasattr(self.active_modal, "handle_key"):
                return self.active_modal.handle_key(key)
            return True
        if self._lbtn_focus:
            if key == 276:
                self._lbtn_idx = (self._lbtn_idx - 1) % len(self._lbtn_widgets)
                self._refresh_lbtn_focus()
                return True
            if key == 275:
                self._lbtn_idx = (self._lbtn_idx + 1) % len(self._lbtn_widgets)
                self._refresh_lbtn_focus()
                return True
            if key in (13, 271, 23):
                fn = self._lbtn_actions[self._lbtn_idx]
                self._exit_lbtn_focus()
                fn()
                return True
            if key in (273, 274, 27):
                self._exit_lbtn_focus()
                return True
            return True

        if key == 27:
            if self._left_timer:
                self._left_timer.cancel()
                self._left_timer = None
            self.go_back()
            return True
        if key == 276:
            if self._left_timer is not None:
                self._left_timer.cancel()
                self._left_timer = None
                self._enter_lbtn_focus(0)
            else:
                self._left_timer = Clock.schedule_once(self._delayed_prev_mode, 0.25)
            return True

        if self._left_timer is not None:
            self._left_timer.cancel()
            self._left_timer = None

        if key == 273:
            if self.mode == "info" and self.single_events:
                self.sel_idx = (self.sel_idx - 1) % len(self.single_events)
                self._render_info_view()
            elif self.row_widgets:
                self.sel_idx = max(0, self.sel_idx - 1)
                self._highlight_table_row()
            return True
        if key == 274:
            if self.mode == "info" and self.single_events:
                self.sel_idx = (self.sel_idx + 1) % len(self.single_events)
                self._render_info_view()
            elif self.row_widgets:
                self.sel_idx = min(len(self.row_widgets) - 1, self.sel_idx + 1)
                self._highlight_table_row()
            return True
        if key == 275:
            nxt = {"single": "multi", "multi": "info", "info": "single"}
            self.set_mode(nxt.get(self.mode, "single"))
            return True
        if key in (13, 271, 23):
            self._activate_selected()
            return True
        if key == ord("m"):
            self._open_settings()
            return True
        if key == ord("1"):
            self.set_mode("info")
            return True
        if key == ord("2"):
            self.add_timer_for_selected()
            return True
        if key == ord("3"):
            self.set_mode("single")
            return True
        if key == ord("4"):
            self.set_mode("multi")
            return True
        return False


class EnigmaChannelSelectionScreen(Screen):
    VISIBLE_ROWS = 12 if platform == "android" else 16
    EPG_REFRESH_SEC = 60.0

    def __init__(self, video_backend, picon_manager, zzpicon_manager=None, bigpicon_manager=None, **kwargs):
        super().__init__(**kwargs)
        self.video_backend = video_backend
        self.picon_manager = picon_manager
        self.zzpicon_manager = zzpicon_manager
        self.bigpicon_manager = bigpicon_manager
        self.bouquets, self.bouquet_idx = [], 0
        self.items, self.selected_idx, self.top_idx = [], 0, 0
        self.epg_now, self.epg_next, self.epg_service_cache = {}, {}, {}
        self._epg_b_req = self._epg_s_req = 0
        self._e2i_probe_req = 0
        self._e2i_probe_ts = 0.0
        self.e2i_proxy_active = False
        self.e2i_proxy_active_backup = False
        self._e2i_variants_cache = {}
        self._e2i_selected_idx = {}
        self._e2i_var_req = 0
        self._active_direct_dash_sref = ""
        self._active_direct_dash_url = ""
        self._active_direct_dash_cfg = None
        self._direct_dash_pending_sref = ""
        self._direct_checked_proxy_sref = ""
        self._active_stream_url = ""
        self._play_attempt_id = 0
        self._active_stream_ip = ""
        self._webif_active_ip = ""
        self._webif_active_is_backup = False
        self._using_backup_decoder = False
        self._failover_tried = False
        self._failover_ctx = None
        # Po awarii całego dekodera podstawowego (host nieosiągalny) przez PRIMARY_RETRY_SEC kolejne kanały startują od razu z zapasowego.
        # Gdy podstawowy działa, a zawiódł tylko pojedynczy kanał (np. brak uprawnień/dekodowania), zapamiętujemy wyłącznie ten konkretny sref.
        self.PRIMARY_RETRY_SEC = 60.0
        self._primary_down_until = 0.0
        self._channel_backup_until = {}
        self._failover_ev = None
        self._backup_err_ev = None
        self._backup_err_notified = False
        self._detail_ev = None
        self._pig_auto_ev = None
        self._toast_until = 0.0
        self.active_modal = None
        self.playing_item = None
        self.prev_playing_item = None
        self._quick_zap_ev = None
        self._autostart_done = False
        self._lbtn_focus = False
        self._lbtn_idx = 0
        self._left_timer = None
        self._clock_ev = None
        self._vlc_poll_ev = None
        self._active_layout_mode = "classic_e2"
        self._grid_cols = 1
        self._list_pool = []
        self._tile_pool = []

        root = BoxLayout(orientation="horizontal", padding=dp(14), spacing=dp(12))
        self.root_box = root

        left_col = BoxLayout(orientation="vertical", size_hint_x=0.37, spacing=dp(6))
        self.left_col = left_col
        left_box = EnigmaFrame(bg=C_PANEL, border=C_BORDER, radius=10, orientation="vertical",
                               padding=(dp(12), dp(8)), spacing=dp(5))
        self.left_box = left_box

        self.bouquet_lbl = make_label("Enigma2 TV", 18, C_CYAN, halign="center", size_hint_y=None, height=dp(24))
        self.sel_ch_lbl = make_label("Łączenie z dekoderem...", 16.5, C_WHITE, halign="center", bold=True, size_hint_y=None, height=dp(24))
        left_box.add_widget(self.bouquet_lbl)
        left_box.add_widget(self.sel_ch_lbl)

        self.pig_frame = EnigmaFrame(bg=(0.01, 0.015, 0.025, 1), border=C_BORDER, radius=6,
                                     padding=dp(3), size_hint_y=0.40)
        self.pig_image = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        self.pig_frame.add_widget(self.pig_image)
        self.pig_frame.bind(pos=self._sync_pig, size=self._sync_pig, on_touch_down=self._on_pig_touch)
        left_box.add_widget(self.pig_frame)

        self.epg_title_lbl = make_label("", 14.5, C_CYAN, halign="center", size_hint_y=None, height=dp(24))
        self.epg_desc_lbl = make_label("", 12.5, C_WHITE, valign="top", shorten=False, size_hint_y=0.26)
        left_box.add_widget(self.epg_title_lbl)
        left_box.add_widget(self.epg_desc_lbl)

        time_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(20), spacing=dp(8))
        self.epg_start_lbl = make_label("", 13.5, C_WHITE, bold=True, size_hint_x=None, width=dp(48), shorten=False)
        bar_holder = BoxLayout(padding=(0, dp(6)))
        self.main_progress = GradientProgressBar(framed=False)
        bar_holder.add_widget(self.main_progress)
        self.epg_end_lbl = make_label("", 13.5, C_WHITE, halign="right", bold=True, size_hint_x=None, width=dp(48), shorten=False)
        time_row.add_widget(self.epg_start_lbl)
        time_row.add_widget(bar_holder)
        time_row.add_widget(self.epg_end_lbl)
        left_box.add_widget(time_row)

        up_box = BoxLayout(orientation="vertical", size_hint_y=0.34, spacing=dp(1))
        self.up_box = up_box
        self.upcoming_lbls = [make_label("", 13, markup=True) for _ in range(4)]
        for lbl in self.upcoming_lbls:
            up_box.add_widget(lbl)
        left_box.add_widget(up_box)
        left_col.add_widget(left_box)

        lbtns = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(10), padding=(dp(10), 0))
        self._lbtn_actions = [
            lambda: App.get_running_app().open_epg_from("main"),
            self.open_settings,
            lambda: App.get_running_app().exit_application(),
        ]
        self._lbtn_widgets = []
        for txt, fn in (
            ("EPG", self._lbtn_actions[0]),
            ("MENU", self._lbtn_actions[1]),
            ("EXIT", self._lbtn_actions[2]),
        ):
            b = PillButton(text=txt, accent=C_CYAN, font_size=13.5)
            b.bind(on_release=lambda *a, f=fn: f())
            lbtns.add_widget(b)
            self._lbtn_widgets.append(b)
        left_col.add_widget(lbtns)
        root.add_widget(left_col)

        right_col = BoxLayout(orientation="vertical", size_hint_x=0.63, spacing=dp(5))
        self.right_col = right_col
        top_bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(60), spacing=dp(8))
        self.top_bar = top_bar

        badge1 = EnigmaFrame(bg=(0.03, 0.035, 0.05, 1), border=C_BORDER, radius=9,
                             padding=(dp(6), dp(4)), size_hint_x=None, width=dp(128))
        self.badge1 = badge1
        self.badge_lbl = make_label("TV HD\nStreaming", 12.5, C_WHITE, halign="center", bold=True, shorten=False)
        badge1.add_widget(self.badge_lbl)
        top_bar.add_widget(badge1)

        badge2 = PillButton(text="Bukiety\n& Menu", accent=(0, 0, 0, 0), font_size=12.5, size_hint_x=None, width=dp(100))
        self.badge2 = badge2
        badge2.bind(on_release=lambda *a: self.open_bouquet_modal())
        top_bar.add_widget(badge2)

        picon_box = EnigmaFrame(bg=(0.02, 0.025, 0.035, 1), border=C_BORDER, radius=0,
                                padding=dp(5), size_hint_x=None, width=dp(110))
        self.picon_box = picon_box
        self.header_picon = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        picon_box.add_widget(self.header_picon)
        top_bar.add_widget(picon_box)

        clk_box = BoxLayout(orientation="vertical", size_hint_x=1)
        self.clk_box = clk_box
        self.clock_lbl = make_label("00:00:00", 18, C_CYAN, halign="right", valign="bottom", shorten=False)
        self.day_lbl = make_label("", 13, C_CYAN, halign="right", shorten=False)
        self.date_lbl = make_label("", 13.5, C_CYAN, halign="right", valign="top", shorten=False)
        clk_box.add_widget(self.clock_lbl)
        clk_box.add_widget(self.day_lbl)
        clk_box.add_widget(self.date_lbl)
        top_bar.add_widget(clk_box)
        right_col.add_widget(top_bar)

        self.subinfo_lbl = make_label("", 12, C_MUTED, halign="center", size_hint_y=None, height=dp(18))
        right_col.add_widget(self.subinfo_lbl)

        self.list_wrap = EnigmaFrame(bg=(0.018, 0.022, 0.032, 1), border=C_BORDER_SUB, radius=8,
                                     orientation="horizontal", padding=(dp(4), dp(4)), spacing=dp(4))
        self.rows_holder = BoxLayout(orientation="vertical")
        rows_box = BoxLayout(orientation="vertical", spacing=dp(1))
        self._list_pool = [ChannelRowWidget(i, self._on_slot_clicked) for i in range(self.VISIBLE_ROWS)]
        self.row_widgets = list(self._list_pool)
        for rw in self.row_widgets:
            rows_box.add_widget(rw)
        self.rows_holder.add_widget(rows_box)
        self.list_wrap.add_widget(self.rows_holder)

        self.scrollbar = Widget(size_hint_x=None, width=dp(5))
        with self.scrollbar.canvas:
            Color(0.14, 0.17, 0.22, 0.7)
            self._sb_track = Rectangle(pos=self.scrollbar.pos, size=self.scrollbar.size)
            Color(0.50, 0.56, 0.64, 0.9)
            self._sb_thumb = RoundedRectangle(pos=self.scrollbar.pos, size=(dp(5), dp(40)), radius=[dp(2.5)])
        self.scrollbar.bind(pos=self._update_scrollbar, size=self._update_scrollbar)
        self.list_wrap.add_widget(self.scrollbar)
        self.list_wrap.bind(on_touch_down=self._on_list_scroll)
        right_col.add_widget(self.list_wrap)

        bbar = BoxLayout(size_hint_y=None, height=dp(34), spacing=dp(12), padding=(dp(8), 0))
        self.bbar = bbar
        self._bbar_btns = []
        self._bbar_actions = [
            self.open_bouquet_modal,
            self.load_bouquets,
            self.preview_selected_in_pig,
            self.open_settings,
        ]
        for idx, (txt, col) in enumerate((
            ("◄ Bukiety/Menu", (0.88, 0.24, 0.24, 1)),
            ("Odśwież", (0.24, 0.78, 0.40, 1)),
            ("Podgląd PIP", (0.92, 0.78, 0.22, 1)),
            ("Ustawienia IP", C_CYAN),
        )):
            btn = PillButton(text=txt, accent=col, underline=True, font_size=13)
            btn.bind(on_release=lambda *a, i=idx: self._on_bbar_click(i))
            bbar.add_widget(btn)
            self._bbar_btns.append(btn)
        right_col.add_widget(bbar)

        root.add_widget(right_col)
        self.add_widget(root)

        Clock.schedule_interval(self._refresh_epg_tick, self.EPG_REFRESH_SEC)
        self._update_clock(0)

    def _start_ui_timers(self):
        self._update_clock(0)
        if self._clock_ev is None:
            self._clock_ev = Clock.schedule_interval(self._update_clock, 1.0)
        if self._vlc_poll_ev is None:
            self._vlc_poll_ev = Clock.schedule_interval(self._poll_vlc_status, 0.7)

    def _stop_ui_timers(self):
        if self._clock_ev is not None:
            self._clock_ev.cancel()
            self._clock_ev = None
        if self._vlc_poll_ev is not None:
            self._vlc_poll_ev.cancel()
            self._vlc_poll_ev = None

    def apply_theme(self, tm):
        """Warstwa 1 (tokeny w locie na canvas) + Warstwa 2 (lazy-loading 4 układów skórek)."""
        if not tm:
            return
        ox, oy = tm.overscan()
        pad = tm.layout("panel_padding", 14.0)
        self.root_box.padding = (dp(pad + ox), dp(pad + oy))

        rad = tm.metric("radius_panel", 10.0)
        lw = tm.metric("border_width", 1.0)
        is_fl = tm.is_frameless()
        grad = tm.panel_gradient_texture()
        self.left_box.apply_theme_style(bg=tm.color("bg_panel"), border=tm.color("border"), radius=rad, lw=lw, grad_tex=grad)
        self.list_wrap.apply_theme_style(bg=tm.color("bg_list"), border=tm.color("border_sub"), radius=(max(2.0, rad - 1.0) if is_fl else max(4.0, rad - 2.0)), lw=lw)
        self.badge1.apply_theme_style(bg=tm.color("bg_card"), border=tm.color("border"), radius=(max(2.0, rad - 1.5) if is_fl else max(4.0, rad - 1.0)), lw=lw)
        self.badge2.apply_theme(tm)
        self.picon_box.apply_theme_style(bg=tm.color("bg_card"), border=tm.color("border"), radius=0.0, lw=lw)
        self.pig_frame.apply_theme_style(bg=(0.01, 0.015, 0.025, 1), border=tm.color("border"), radius=(max(2.0, rad - 2.0) if is_fl else max(4.0, rad - 4.0)), lw=lw)
        for b in self._lbtn_widgets:
            b.apply_theme(tm)

        self.bouquet_lbl.color = tm.color("accent")
        self.sel_ch_lbl.color = tm.color("text_primary")
        self.epg_title_lbl.color = tm.color("accent")
        self.epg_desc_lbl.color = tm.color("text_secondary")
        self.clock_lbl.color = tm.color("accent")
        self.day_lbl.color = tm.color("accent")
        self.date_lbl.color = tm.color("accent")
        if not self._lbtn_focus:
            self.subinfo_lbl.color = tm.color("text_muted")

        mode = tm.layout_mode()
        is_modern = (mode == "modern_ott")
        show_hdr_picon = bool(tm.layout("show_header_picon", True))

        # Dopasowanie górnego paska i proporcji PIP/EPG dla Modern OTT (zero nachodzenia zegara, większy PIP)
        if is_modern:
            self.top_bar.spacing = dp(6)
            self.badge1.width = dp(104)
            self.badge2.width = dp(82)
            self.picon_box.width = dp(84) if show_hdr_picon else 0
            self.picon_box.opacity = 1.0 if show_hdr_picon else 0.0
            self.clock_lbl.font_size = sp(16.5)
            self.day_lbl.font_size = sp(12.0)
            self.date_lbl.font_size = sp(12.5)
            self.pig_frame.size_hint_y = 0.54
            self.epg_desc_lbl.size_hint_y = 0.22
            self.up_box.size_hint_y = 0.24
            self.up_box.spacing = dp(0)
            self.left_box.spacing = dp(3)
            self.bbar.spacing = dp(4)
            self.bbar.padding = (dp(2), 0)
        else:
            self.top_bar.spacing = dp(8)
            self.badge1.width = dp(128)
            self.badge2.width = dp(100)
            self.picon_box.width = dp(110) if show_hdr_picon else 0
            self.picon_box.opacity = 1.0 if show_hdr_picon else 0.0
            self.clock_lbl.font_size = sp(18.0)
            self.day_lbl.font_size = sp(13.0)
            self.date_lbl.font_size = sp(13.5)
            self.pig_frame.size_hint_y = 0.40
            self.epg_desc_lbl.size_hint_y = 0.26
            self.up_box.size_hint_y = 0.34
            self.up_box.spacing = dp(1)
            self.left_box.spacing = dp(5)
            self.bbar.spacing = dp(12)
            self.bbar.padding = (dp(8), 0)

        # Układ kolumn (Modern OTT: lista po lewej 57%, PIG po prawej 43%)
        list_side = tm.layout("list_side", "right")
        left_ratio = float(tm.layout("left_ratio", 0.37))
        if list_side == "left":
            self.right_col.size_hint_x = left_ratio
            self.left_col.size_hint_x = max(0.25, 1.0 - left_ratio)
            desired_order = [self.right_col, self.left_col]
        else:
            self.left_col.size_hint_x = left_ratio
            self.right_col.size_hint_x = max(0.35, 1.0 - left_ratio)
            desired_order = [self.left_col, self.right_col]

        # W Kivy children jest w kolejności odwrotnej do add_widget
        if list(reversed(self.root_box.children)) != desired_order:
            self.root_box.clear_widgets()
            for col in desired_order:
                self.root_box.add_widget(col)

        # Warstwa 2: dobór aktywnej puli widgetów (lista vs Picon Wall 4x3 / 4x4)
        is_android = (platform == "android")
        if mode == "picon_wall":
            cols = int(tm.layout("grid_cols", 4))
            rows = int(tm.layout("grid_rows_android" if is_android else "grid_rows_desktop", 3))
            needed = cols * rows
        else:
            cols = 1
            needed = int(tm.layout("visible_rows_android" if is_android else "visible_rows_desktop", 12 if is_android else 16))

        layout_changed = (
            (mode != self._active_layout_mode)
            or (needed != self.VISIBLE_ROWS)
            or (cols != self._grid_cols)
            or (not self.rows_holder.children)
        )
        self._active_layout_mode = mode
        self._grid_cols = cols
        self.VISIBLE_ROWS = needed

        if layout_changed:
            # WAŻNE: najpierw odepnij dzieci z poprzedniego kontenera, inaczej ponowne add_widget rzuci WidgetException!
            for old_container in list(self.rows_holder.children):
                old_container.clear_widgets()
            self.rows_holder.clear_widgets()
            spacing_dp = dp(tm.layout("row_spacing", 1.0))
            if mode == "picon_wall":
                while len(self._tile_pool) < needed:
                    self._tile_pool.append(PiconTileWidget(len(self._tile_pool), self._on_slot_clicked))
                grid = GridLayout(cols=cols, spacing=spacing_dp, padding=(dp(4), dp(4)))
                self.row_widgets = self._tile_pool[:needed]
                for idx, tw in enumerate(self.row_widgets):
                    if tw.parent is not None:
                        tw.parent.remove_widget(tw)
                    tw.slot_idx = idx
                    grid.add_widget(tw)
                self.rows_holder.add_widget(grid)
            else:
                while len(self._list_pool) < needed:
                    self._list_pool.append(ChannelRowWidget(len(self._list_pool), self._on_slot_clicked))
                box = BoxLayout(orientation="vertical", spacing=spacing_dp)
                self.row_widgets = self._list_pool[:needed]
                for idx, rw in enumerate(self.row_widgets):
                    if rw.parent is not None:
                        rw.parent.remove_widget(rw)
                    rw.slot_idx = idx
                    box.add_widget(rw)
                self.rows_holder.add_widget(box)

        for w in self.row_widgets:
            if hasattr(w, "apply_theme"):
                w.apply_theme(tm)

        self._update_bbar_layout()
        self._ensure_visible()
        self._render_viewport()
        Clock.schedule_once(self._sync_pig, 0.08)
        Clock.schedule_once(self._sync_pig, 0.25)

    def _get_pig_mode(self):
        app = App.get_running_app()
        return app.config_data.get("pig_mode", "follow") if app else "follow"

    def _refresh_lbtn_focus(self):
        for i, b in enumerate(self._lbtn_widgets):
            b.set_tv_focus(self._lbtn_focus and i == self._lbtn_idx, danger=(i == 2))

    def _enter_lbtn_focus(self, idx=0):
        self._lbtn_focus = True
        self._lbtn_idx = idx
        self._refresh_lbtn_focus()
        self._toast_until = time.monotonic() + 4.0
        self.subinfo_lbl.color = C_CYAN
        self.subinfo_lbl.text = "Pasek EPG / MENU / EXIT   •   ◄► wybór   •   OK zatwierdź   •   ▲▼ lista"

    def _exit_lbtn_focus(self):
        if self._lbtn_focus:
            self._lbtn_focus = False
            self._refresh_lbtn_focus()
            self._toast_until = 0.0
            self.subinfo_lbl.color = C_MUTED

    def _on_bbar_click(self, idx):
        if 0 <= idx < len(self._bbar_actions) and self._bbar_actions[idx]:
            self._bbar_actions[idx]()

    def _focus_channel_list_action(self):
        if self.active_modal:
            try:
                self.active_modal.dismiss()
            except Exception:
                pass
            self.active_modal = None
        self._exit_lbtn_focus()
        if self.playing_item:
            target_sref = self.playing_item.get("sref", "")
            for i, it in enumerate(self.items):
                if it.get("type") == "channel" and it.get("sref") == target_sref:
                    self.selected_idx = i
                    self._ensure_visible()
                    self._render_viewport()
                    self._on_selection_changed()
                    break
        self._toast_until = time.monotonic() + 2.0
        self.subinfo_lbl.color = C_CYAN
        bname = self.bouquet_lbl.text or "Lista kanałów"
        self.subinfo_lbl.text = f"Lista kanałów: {bname}"
        Clock.schedule_once(self._restore_subinfo_color, 2.05)

    def _cycle_bouquet(self, delta):
        if len(self.bouquets) > 1:
            self.select_bouquet((self.bouquet_idx + delta) % len(self.bouquets))
        else:
            self.move_selection(-self.VISIBLE_ROWS if delta < 0 else self.VISIBLE_ROWS)

    def _exec_list_action(self, action):
        if action == "list_channels":
            self._focus_channel_list_action()
            return True
        if action == "list_bouquets":
            self.open_bouquet_modal()
            return True
        if action == "list_settings":
            self.open_settings()
            return True
        if action == "list_refresh":
            self.load_bouquets()
            return True
        if action == "list_pip":
            self.preview_selected_in_pig()
            return True
        if action == "list_epg":
            App.get_running_app().open_epg_from("main")
            return True
        if action == "list_audio":
            self.open_e2i_audio_selector_for_selected()
            return True
        if action == "list_page_up":
            self.move_selection(-self.VISIBLE_ROWS)
            return True
        if action == "list_page_down":
            self.move_selection(self.VISIBLE_ROWS)
            return True
        if action == "list_bouquet_next":
            self._cycle_bouquet(1)
            return True
        if action == "list_bouquet_prev":
            self._cycle_bouquet(-1)
            return True
        if action == "list_recordings":
            App.get_running_app().open_recordings("movies")
            return True
        if action == "list_skin_next":
            App.get_running_app().cycle_skin_quick()
            return True
        return False

    def _list_hint_tail(self):
        app = App.get_running_app()
        rmode = app.get_remote_mode() if app else "android"
        if rmode == "enigma2":
            return "[OK] Pełny ekran  |  [ZIEL] Bukiety  |  [ŻÓŁT] Menu  |  [NIEB] Odśwież"
        if rmode == "custom" and app:
            km = app.get_custom_keymap()
            bk = km.get("list_bouquets", "")
            k_m = key_id_to_label(km.get("list_settings", ""))
            if bk == "LEFT":
                return f"[OK] Pełny ekran  |  [◄] Bukiety  |  [2×◄] Pasek  |  [{k_m}] Menu"
            k_b = key_id_to_label(bk)
            return f"[OK] Pełny ekran  |  [{k_b}] Bukiety  |  [{k_m}] Menu"
        return "[OK] Pełny ekran  |  [◄] Menu  |  [2×◄] Pasek"

    def refresh_remote_ui(self):
        app = App.get_running_app()
        rmode = app.get_remote_mode() if app else "android"
        if rmode == "enigma2":
            specs = [
                ("Lista kanałów", self._focus_channel_list_action),
                ("Bukiety/Ustawienia", self.open_bouquet_modal),
                ("Menu", self.open_settings),
                ("Odśwież listę", self.load_bouquets),
            ]
        elif rmode == "custom" and app:
            km = app.get_custom_keymap()
            specs = []
            for color_kid in ("RED", "GREEN", "YELLOW", "BLUE"):
                act = app.resolve_custom_action("list", color_kid)
                if act and act in CUSTOM_ACTION_META:
                    specs.append((CUSTOM_ACTION_META[act]["short"], lambda a=act: self._exec_list_action(a)))
                elif color_kid == "RED" and km.get("list_bouquets") == "LEFT":
                    specs.append(("◄ Bukiety/Menu", self.open_bouquet_modal))
                else:
                    specs.append(("---", None))
        else:
            specs = [
                ("◄ Bukiety/Menu", self.open_bouquet_modal),
                ("Odśwież", self.load_bouquets),
                ("Podgląd PIP", self.preview_selected_in_pig),
                ("Ustawienia IP", self.open_settings),
            ]
        for i, (txt, fn) in enumerate(specs):
            if i < len(self._bbar_btns):
                self._bbar_btns[i].lbl.text = txt
                self._bbar_actions[i] = fn
        self._update_bbar_layout()

    def _update_bbar_layout(self):
        if not hasattr(self, "_bbar_btns") or not self._bbar_btns:
            return
        is_modern = (self._active_layout_mode == "modern_ott")
        fs = sp(11.8 if is_modern else 13.0)
        for btn in self._bbar_btns:
            txt_len = max(5, len(btn.lbl.text or ""))
            btn.size_hint_x = float(txt_len + 3) if is_modern else 1.0
            btn.lbl.font_size = fs

    def on_enter(self):
        self._exit_lbtn_focus()
        self.refresh_remote_ui()
        self._start_ui_timers()
        Clock.schedule_once(self._on_enter_resume_pig, 0.06)

    def on_leave(self):
        self._exit_lbtn_focus()
        self._stop_ui_timers()
        if self._left_timer:
            self._left_timer.cancel()
            self._left_timer = None

    def _on_enter_resume_pig(self, dt):
        app = App.get_running_app()
        if not app or not app.root or app.root.current != "main":
            return
        if self.video_backend.is_playing:
            self._sync_pig()
        elif platform == "android" and self.items:
            if self._get_pig_mode() == "enigma2":
                target = self.playing_item or self._find_last_or_first_channel()
                if target:
                    self._start_pig_for_item(target, save_last=False)
            else:
                it = self.get_selected_channel()
                if it:
                    self._start_pig_for_item(it, save_last=False)

    def _sync_pig(self, *args):
        app = App.get_running_app()
        if app and app.root and app.root.current == "main":
            self.video_backend.sync_pig_widget(self.pig_frame)

    def _update_clock(self, dt):
        now = datetime.datetime.now()
        self.clock_lbl.text = now.strftime("%H:%M:%S")
        self.day_lbl.text = PL_DAYS[now.weekday()]
        self.date_lbl.text = f"{now.day} {PL_MONTHS[now.month]} {now.year}"

    def open_settings(self):
        self._exit_lbtn_focus()
        App.get_running_app().root.current = "settings"

    def toggle_pig_mode_quick(self):
        app = App.get_running_app()
        cur = self._get_pig_mode()
        nxt = "enigma2" if cur == "follow" else "follow"
        app.update_config_fields(pig_mode=nxt)
        self.subinfo_lbl.text = f"Tryb PIP zmieniony na: {pig_mode_label(nxt)}"
        if nxt == "enigma2":
            if self._pig_auto_ev:
                self._pig_auto_ev.cancel()
            if platform == "android" and not self.video_backend.is_playing:
                target = self.playing_item or self._find_last_or_first_channel()
                if target:
                    self._start_pig_for_item(target, save_last=False)
        else:
            it = self.get_selected_channel()
            if platform == "android" and it:
                self._start_pig_for_item(it, save_last=False)

    def open_bouquet_modal(self):
        if self.active_modal:
            return
        self._exit_lbtn_focus()
        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None)
        m = BouquetModal(
            bouquets=self.bouquets,
            current_idx=self.bouquet_idx,
            current_pig_mode=self._get_pig_mode(),
            on_select=self.select_bouquet,
            on_pig=self.preview_selected_in_pig,
            on_toggle_pig_mode=self.toggle_pig_mode_quick,
            on_epg=lambda: app.open_epg_from("main"),
            on_refresh=self.load_bouquets,
            on_settings=self.open_settings,
            on_exit=lambda: app.exit_application(),
            on_recordings=lambda: app.open_recordings("movies"),
            on_nas_nfs=lambda: app.open_nas_nfs(),
            on_timers=lambda: app.open_recordings("timers"),
            on_cycle_skin=lambda: app.cycle_skin_quick(),
            on_cycle_infobar=lambda: app.cycle_infobar_quick(),
            on_clear_picons=lambda: app.clear_picon_cache_with_toast(),
            on_clear_zzpicons=lambda: app.clear_zzpicon_cache_with_toast(),
            on_clear_bigpicons=lambda: app.clear_bigpicon_cache_with_toast(),
            current_skin_name=tm.status_summary() if tm else skin_label("classic_e2"),
            current_infobar_name=tm.infobar_summary() if tm else "Podstawowy (Classic E2)",
            open_on_left=(tm.layout("list_side", "right") == "left") if tm else False,
            theme=tm,
        )
        m.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = m
        m.open()

    def load_bouquets(self):
        cfg = dict(App.get_running_app().config_data)
        prof = get_decoder_profile(cfg, use_backup=False)
        pdir = cfg.get("picon_dir", DEFAULT_PICON_DIR)
        zzdir = cfg.get("zzpicon_dir", DEFAULT_ZZPICON_DIR)
        bigdir = cfg.get("bigpicon_dir", DEFAULT_BIGPICON_DIR)
        self._webif_active_is_backup = False
        self.picon_manager.configure(prof["ip"], prof["web_port"], pdir, username=prof["username"], password=prof["password"])
        if self.zzpicon_manager:
            self.zzpicon_manager.configure(prof["ip"], prof["web_port"], zzdir, username=prof["username"], password=prof["password"])
        if self.bigpicon_manager:
            self.bigpicon_manager.configure(prof["ip"], prof["web_port"], bigdir, username=prof["username"], password=prof["password"])
        self.sel_ch_lbl.text = f"Łączenie z {prof['ip']}..."
        self.subinfo_lbl.text = f"OpenWebif: {prof['ip']}:{prof['web_port']}  |  Pikony: {pdir}"
        self.probe_e2i_proxy(force=True)
        self._primary_down_until = 0.0
        self._channel_backup_until.clear()
        threading.Thread(target=self._fetch_bouquets_worker, args=(cfg,), daemon=True).start()

    def _fetch_bouquets_worker(self, cfg):
        profiles = get_ordered_webif_profiles(cfg, prefer_backup=False)
        if not profiles:
            Clock.schedule_once(lambda dt: self._on_bouquets_error("Brak skonfigurowanego adresu IP dekodera."))
            return

        def _try_profile(prof):
            url = f"http://{prof['ip']}:{prof['web_port']}/api/getallservices"
            req = make_webif_request(url, profile=prof)
            with urllib.request.urlopen(req, timeout=8) as r:
                return clean_services(json.loads(r.read().decode("utf-8")).get("services", []))

        first_err = ""
        for idx, prof in enumerate(profiles):
            try:
                services = _try_profile(prof)
                Clock.schedule_once(
                    lambda dt, s=services, p=prof: self._on_bouquets_loaded(s, p["ip"], used_backup=p["is_backup"])
                )
                return
            except urllib.error.HTTPError as e:
                if e.code == 401:
                    err = f"Błąd 401 ({prof['ip']}:{prof['web_port']}): OpenWebif wymaga loginu i hasła — wpisz je w Ustawieniach (MENU)."
                else:
                    err = f"Błąd HTTP {e.code} połączenia z {prof['ip']}:{prof['web_port']}"
            except Exception as e:
                err = f"Błąd połączenia z {prof['ip']}:{prof['web_port']}: {e}"
            if idx == 0:
                first_err = err
            else:
                first_err = f"{first_err}\nDekoder zapasowy ({prof['ip']}:{prof['web_port']}): {err}"

        Clock.schedule_once(lambda dt, m=first_err: self._on_bouquets_error(m))

    def _on_bouquets_error(self, msg):
        self.sel_ch_lbl.text = "Brak połączenia"
        self.epg_title_lbl.text = "Wciśnij LEWO / 2×LEWO -> MENU (Ustawienia)"
        self.epg_desc_lbl.text = msg
        self.items = []
        self._render_viewport()

    def _on_bouquets_loaded(self, services, ip, used_backup=False):
        cfg = App.get_running_app().config_data
        prof = get_decoder_profile(cfg, use_backup=bool(used_backup))
        self._webif_active_ip = ip or prof["ip"]
        self._webif_active_is_backup = bool(used_backup)
        if used_backup:
            self._primary_down_until = time.monotonic() + self.PRIMARY_RETRY_SEC
            self.picon_manager.configure(
                prof["ip"], prof["web_port"], cfg.get("picon_dir", DEFAULT_PICON_DIR),
                username=prof["username"], password=prof["password"],
            )
            if self.zzpicon_manager:
                self.zzpicon_manager.configure(
                    prof["ip"], prof["web_port"], cfg.get("zzpicon_dir", DEFAULT_ZZPICON_DIR),
                    username=prof["username"], password=prof["password"],
                )
            if self.bigpicon_manager:
                self.bigpicon_manager.configure(
                    prof["ip"], prof["web_port"], cfg.get("bigpicon_dir", DEFAULT_BIGPICON_DIR),
                    username=prof["username"], password=prof["password"],
                )
        self.bouquets = services
        self.badge_lbl.text = f"TV HD{' [Z]' if used_backup else ''}\n{ip}"
        if self.bouquets:
            cfg = App.get_running_app().config_data
            saved_bidx = cfg.get("last_bouquet_idx", self.bouquet_idx)
            try:
                saved_bidx = int(saved_bidx)
            except Exception:
                saved_bidx = 0
            if not (0 <= saved_bidx < len(self.bouquets)):
                saved_bidx = 0
            self.select_bouquet(saved_bidx, is_initial=True)
            if used_backup:
                primary_ip = (cfg.get("ip") or "").strip()
                self._toast_until = time.monotonic() + 6.0
                self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1)
                self.subinfo_lbl.text = f"Dekoder podstawowy ({primary_ip}) niedostępny — pobrano listę z zapasowego ({ip})"
                Clock.schedule_once(self._restore_subinfo_color, 6.05)
        else:
            self.sel_ch_lbl.text = "Brak bukietów"

    def _find_last_or_first_channel(self):
        cfg = App.get_running_app().config_data
        last_sref = normalize_dvb_sref(cfg.get("last_sref", ""))
        if last_sref:
            for it in self.items:
                if it["type"] == "channel" and it["sref"] == last_sref:
                    return it
        for it in self.items:
            if it["type"] == "channel":
                return it
        return None

    def select_bouquet(self, idx, is_initial=False):
        if not self.bouquets or not (0 <= idx < len(self.bouquets)):
            return
        self.bouquet_idx = idx
        b = self.bouquets[idx]
        b_name = clean_epg_text(b.get("servicename", "Bukiet"), single_line=True)
        b_ref = b.get("servicereference", "")
        self.bouquet_lbl.text = b_name

        built, ch_num = [], 1
        for sub in b.get("subservices", []):
            sref = sub.get("servicereference", "")
            sname = clean_epg_text(sub.get("servicename", ""), single_line=True)
            if sref.startswith("1:64:"):
                built.append({"type": "marker", "name": sname})
            else:
                is_e2i = is_e2iplayer_sref(sref)
                built.append({
                    "type": "channel",
                    "num": ch_num,
                    "name": sname,
                    "sref": sref,
                    "e2i": is_e2i,
                    "encrypted": is_e2i,
                })
                ch_num += 1

        self.items, self.epg_now, self.epg_next, self.top_idx = built, {}, {}, 0
        self.selected_idx = self._find_next_channel(0, 1)

        if is_initial:
            last_sref = normalize_dvb_sref(App.get_running_app().config_data.get("last_sref", ""))
            if last_sref:
                for i, it in enumerate(self.items):
                    if it["type"] == "channel" and it["sref"] == last_sref:
                        self.selected_idx = i
                        break

        mode_tag = "PIP: Enigma2" if self._get_pig_mode() == "enigma2" else "PIP: Auto"
        self.subinfo_lbl.text = f"{b_name}  •  {mode_tag}  |  {self._list_hint_tail()}"
        self._ensure_visible()
        self._render_viewport()
        self._on_selection_changed()
        self._fetch_epg_bouquet(b_ref)
        if any(it.get("e2i") for it in built):
            self.probe_e2i_proxy(force=True)

        app = App.get_running_app()
        if is_initial and not self._autostart_done and app and app.get_autostart_last_channel():
            self._autostart_done = True
            target = self._find_last_or_first_channel()
            if target and not self._is_e2i_blocked(target):
                Clock.schedule_once(lambda dt, t=target: self.play_channel_fullscreen(t), 0.35)
                return

        if platform == "android" and self._get_pig_mode() == "enigma2" and not self.video_backend.is_playing:
            target = self._find_last_or_first_channel()
            if target and not self._is_e2i_blocked(target):
                Clock.schedule_once(lambda dt, t=target: self._start_pig_for_item(t, save_last=False), 0.35)

    def _find_next_channel(self, start, direction=1):
        if not self.items:
            return 0
        for d in (direction, -direction):
            i = max(0, min(start, len(self.items) - 1))
            while 0 <= i < len(self.items):
                if self.items[i]["type"] == "channel":
                    return i
                i += d
        return 0

    def _ensure_visible(self):
        if not self.items:
            self.top_idx = 0
            return
        if self.selected_idx < self.top_idx:
            self.top_idx = self.selected_idx
        elif self.selected_idx >= self.top_idx + self.VISIBLE_ROWS:
            self.top_idx = self.selected_idx - self.VISIBLE_ROWS + 1
        self.top_idx = max(0, min(self.top_idx, max(0, len(self.items) - self.VISIBLE_ROWS)))

    def _e2i_proxy_port(self):
        app = App.get_running_app()
        return get_e2i_proxy_port(app.config_data if app else {})

    def _is_e2i_proxy_ready(self):
        return bool(self._e2i_proxy_port()) and (bool(self.e2i_proxy_active) or bool(self.e2i_proxy_active_backup))

    def _is_e2i_blocked(self, item):
        if not item:
            return False
        is_e2i = bool(item.get("e2i", item.get("encrypted", False)))
        return is_e2i and not self._is_e2i_proxy_ready()

    def _key_mode_for_item(self, item):
        if not item or not bool(item.get("e2i", item.get("encrypted", False))):
            return "none"
        return "green" if self._is_e2i_proxy_ready() else "red"

    def probe_e2i_proxy(self, force=False):
        app = App.get_running_app()
        cfg = dict(app.config_data) if app else {}
        ip = (cfg.get("ip") or "").strip()
        backup_ip = (cfg.get("backup_ip") or "").strip()
        port = get_e2i_proxy_port(cfg)
        if not ip or not port:
            self._e2i_probe_req += 1
            self._e2i_probe_ts = time.monotonic()
            if self.e2i_proxy_active or self.e2i_proxy_active_backup:
                self.e2i_proxy_active = False
                self.e2i_proxy_active_backup = False
                self._render_viewport()
                self._on_selection_changed()
            return
        if not force and (time.monotonic() - self._e2i_probe_ts) < 4.0:
            return
        self._e2i_probe_req += 1
        rid = self._e2i_probe_req

        def _worker():
            active_primary = probe_e2i_proxy_status(cfg, timeout=2.5, ip_override=ip)
            active_backup = (
                probe_e2i_proxy_status(cfg, timeout=2.5, ip_override=backup_ip)
                if (backup_ip and backup_ip != ip)
                else False
            )
            Clock.schedule_once(
                lambda dt, r=rid, ap=active_primary, ab=active_backup: self._on_e2i_proxy_probed(r, ap, ab)
            )

        threading.Thread(target=_worker, daemon=True).start()

    def _on_e2i_proxy_probed(self, rid, is_active, is_active_backup=False):
        if rid != self._e2i_probe_req:
            return
        self._e2i_probe_ts = time.monotonic()
        prev_ready = self._is_e2i_proxy_ready()
        self.e2i_proxy_active = bool(is_active)
        self.e2i_proxy_active_backup = bool(is_active_backup)
        now_ready = self._is_e2i_proxy_ready()
        if prev_ready != now_ready:
            self._render_viewport()
            sel = self.get_selected_channel()
            if sel and sel.get("e2i"):
                self._on_selection_changed()
            if (
                now_ready
                and platform == "android"
                and self._get_pig_mode() == "enigma2"
                and not self.video_backend.is_playing
                and App.get_running_app().root.current == "main"
            ):
                target = self._find_last_or_first_channel()
                if target and target.get("e2i"):
                    self._start_pig_for_item(target, save_last=False)

    @staticmethod
    def _epg_lookup(mapping, sref):
        if not sref:
            return None
        ev = mapping.get(sref)
        if ev is not None:
            return ev
        sh = short_sref(sref)
        return mapping.get(sh) if sh and sh != sref else None

    def _clear_direct_dash_state(self):
        self._active_direct_dash_sref = ""
        self._active_direct_dash_url = ""
        self._active_direct_dash_cfg = None
        self._direct_dash_pending_sref = ""
        self._direct_checked_proxy_sref = ""
        self._active_stream_url = ""

    def _stop_e2i_proxy_if_active(self, next_is_e2i=False, next_ip=""):
        cur_sref = getattr(self.video_backend, "current_sref", "")
        if not is_e2iplayer_sref(cur_sref):
            return
        app = App.get_running_app()
        if not app:
            return
        stop_ip = (self._active_stream_ip or app.config_data.get("ip", "")).strip()
        if next_is_e2i and next_ip and stop_ip and next_ip.strip() == stop_ip:
            return
        notify_e2i_proxy_stop(app.config_data, ip_override=stop_ip)

    def _render_viewport(self):
        live_sref = self.video_backend.current_sref if self.video_backend.is_playing else ""
        for slot in range(self.VISIBLE_ROWS):
            idx = self.top_idx + slot
            rw = self.row_widgets[slot]
            if idx < len(self.items):
                it = self.items[idx]
                if it["type"] == "marker":
                    rw.bind_marker(it["name"])
                else:
                    rw.bind_channel(
                        it,
                        idx == self.selected_idx,
                        self._epg_lookup(self.epg_now, it["sref"]),
                        self.picon_manager,
                        is_live=(it["sref"] == live_sref),
                        key_mode=self._key_mode_for_item(it),
                    )
            else:
                rw.bind_empty()
        self._update_scrollbar()

    def _update_scrollbar(self, *args):
        self._sb_track.pos, self._sb_track.size = self.scrollbar.pos, self.scrollbar.size
        total = len(self.items)
        if total <= self.VISIBLE_ROWS:
            self._sb_thumb.pos, self._sb_thumb.size = self.scrollbar.pos, self.scrollbar.size
            return
        th = max(dp(24), self.scrollbar.height * (self.VISIBLE_ROWS / total))
        frac = self.top_idx / max(1, total - self.VISIBLE_ROWS)
        ty = self.scrollbar.top - th - frac * (self.scrollbar.height - th)
        self._sb_thumb.pos, self._sb_thumb.size = (self.scrollbar.x, ty), (self.scrollbar.width, th)

    def _on_list_scroll(self, widget, touch):
        if not self.list_wrap.collide_point(*touch.pos) or not self.items or not touch.is_mouse_scrolling:
            return False
        step = -3 if touch.button == "scrollup" else 3 if touch.button == "scrolldown" else 0
        if step:
            self.top_idx = max(0, min(self.top_idx + step, max(0, len(self.items) - self.VISIBLE_ROWS)))
            self._render_viewport()
            return True
        return False

    def _on_slot_clicked(self, slot):
        self._exit_lbtn_focus()
        idx = self.top_idx + slot
        if idx >= len(self.items) or self.items[idx]["type"] != "channel":
            return
        if idx == self.selected_idx:
            self.play_selected_fullscreen()
        else:
            self.selected_idx = idx
            self._render_viewport()
            self._on_selection_changed()

    def _on_pig_touch(self, widget, touch):
        if widget.collide_point(*touch.pos) and touch.button == "left":
            if self._get_pig_mode() == "enigma2" and self.playing_item:
                self.play_channel_fullscreen(self.playing_item)
            else:
                self.play_selected_fullscreen()
            return True
        return False

    def move_selection(self, delta):
        if not self.items:
            return
        direction = 1 if delta > 0 else -1
        target = self.selected_idx + delta
        if target < 0:
            target, direction = len(self.items) - 1, -1
        elif target >= len(self.items):
            target, direction = 0, 1
        ni = self._find_next_channel(target, direction)
        if ni != self.selected_idx:
            self.selected_idx = ni
            self._ensure_visible()
            self._render_viewport()
            self._on_selection_changed()

    def get_selected_channel(self):
        if not self.items or self.selected_idx >= len(self.items):
            return None
        it = self.items[self.selected_idx]
        return it if it["type"] == "channel" else None

    def _on_selection_changed(self):
        it = self.get_selected_channel()
        if not it:
            return
        sref, name = it["sref"], it["name"]
        is_blocked = self._is_e2i_blocked(it)
        self.sel_ch_lbl.text = name
        self.header_picon.opacity = 0
        self.picon_manager.get_picon(sref, name, self._on_header_picon)

        if is_blocked:
            port = self._e2i_proxy_port()
            self.epg_title_lbl.text = "Streaming szyfrowany (E2iPlayer)"
            self.epg_title_lbl.color = C_KEY_RED
            if port:
                self.epg_desc_lbl.text = f"Brak aktywnego E2iStreamProxy na porcie {port}. Uruchom plugin na dekoderze."
            else:
                self.epg_desc_lbl.text = "Port E2iStreamProxy jest wyłączony (0). Włącz go w Ustawieniach (8099)."
            self.epg_start_lbl.text = self.epg_end_lbl.text = ""
            self.main_progress.set_progress(0.0, visible=False)
            for lbl in self.upcoming_lbls:
                lbl.text = ""
        else:
            self.epg_title_lbl.color = C_CYAN
            self._render_left_epg(self._epg_lookup(self.epg_now, sref), self.epg_service_cache.get(sref, []))

        if self._detail_ev:
            self._detail_ev.cancel()
        if not is_blocked:
            self._detail_ev = Clock.schedule_once(lambda dt: self._fetch_epg_service(sref), 0.22)

        if is_blocked:
            if self._pig_auto_ev:
                self._pig_auto_ev.cancel()
            return

        if platform == "android":
            if self._pig_auto_ev:
                self._pig_auto_ev.cancel()
            if self._get_pig_mode() == "follow":
                delay = 2.2 if it.get("e2i") else 1.0
                self._pig_auto_ev = Clock.schedule_once(lambda dt, sr=sref: self._auto_start_pig(sr), delay)

    def _on_header_picon(self, sref, tex):
        it = self.get_selected_channel()
        if not it or it.get("sref") != sref:
            return
        if tex:
            self.header_picon.texture, self.header_picon.opacity = tex, 1
            if not (self.video_backend.is_embedded and self.video_backend.is_playing):
                self.pig_image.texture, self.pig_image.opacity = tex, 0.85

    def _auto_start_pig(self, expected_sref):
        app = App.get_running_app()
        if not app or not app.root or app.root.current != "main":
            return
        if self._get_pig_mode() != "follow":
            return
        it = self.get_selected_channel()
        if not it or it.get("sref") != expected_sref:
            return
        if self._direct_dash_pending_sref == expected_sref:
            return
        if (
            self.video_backend.is_playing
            and self.video_backend.current_sref == expected_sref
            and self.video_backend.get_playback_state() in (1, 2)
        ):
            return
        self._start_pig_for_item(it, save_last=False)

    def show_exit_hint(self):
        self._toast_until = time.monotonic() + 2.0
        self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1)
        self.subinfo_lbl.text = "Naciśnij WSTECZ ponownie, aby zamknąć aplikację"
        Clock.schedule_once(self._restore_subinfo_color, 2.05)

    def _restore_subinfo_color(self, dt):
        if time.monotonic() >= self._toast_until - 0.05 and not self._lbtn_focus:
            self.subinfo_lbl.color = C_MUTED

    def _poll_vlc_status(self, dt):
        if time.monotonic() < self._toast_until or self._lbtn_focus:
            return
        st = self.video_backend.get_status()
        if not st:
            return
        app = App.get_running_app()
        if app and app.root and app.root.current == "main" and self.video_backend.is_playing:
            ch_name = self.playing_item.get("name", "") if self.playing_item else ""
            if not ch_name:
                it = self.get_selected_channel()
                ch_name = it.get("name", "") if it else ""
            mode_tag = "PIP:E2" if self._get_pig_mode() == "enigma2" else "PIP:Auto"
            bk_tag = " [ZAPAS]" if self._using_backup_decoder else ""
            hint_tail = self._list_hint_tail()
            self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1) if self._using_backup_decoder else C_MUTED
            self.subinfo_lbl.text = f"{st} • {ch_name}{bk_tag} ({mode_tag})  |  {hint_tail}"

    def _selected_variant_idx(self, sref):
        try:
            return int(self._e2i_selected_idx.get(sref, 0))
        except Exception:
            return 0

    def _stream_url_for(self, sref, ip_override=None, use_backup=False):
        sref = normalize_dvb_sref(sref)
        cfg = App.get_running_app().config_data
        prof = get_decoder_profile(cfg, use_backup=use_backup)
        ip = (ip_override if ip_override is not None else prof["ip"]).strip()
        if is_e2iplayer_sref(sref):
            e2i_port = self._e2i_proxy_port()
            if ip and e2i_port:
                idx = self._selected_variant_idx(sref)
                idx_q = f"&idx={idx}" if idx > 0 else ""
                return f"http://{ip}:{e2i_port}/stream?ref={urllib.parse.quote(sref, safe='')}{idx_q}"
        parts = sref.split(":", 10)
        if len(parts) >= 11:
            embedded = parts[10].split(":")[0]
            dec = urllib.parse.unquote(embedded)
            if dec.startswith(("http://", "https://", "rtsp://", "rtmp://")):
                return dec
        sport = prof["stream_port"]
        if prof["stream_auth"]:
            u = prof["username"]
            p = prof["password"]
            if u or p:
                u_q = urllib.parse.quote(u, safe="")
                p_q = urllib.parse.quote(p, safe="")
                return f"http://{u_q}:{p_q}@{ip}:{sport}/{sref}"
        return f"http://{ip}:{sport}/{sref}"

    def _is_iptv_sref(self, sref):
        parts = sref.split(":", 10)
        if len(parts) >= 11:
            dec = urllib.parse.unquote(parts[10].split(":")[0])
            return dec.startswith(("http://", "https://", "rtsp://", "rtmp://"))
        return False

    def _is_decoder_served_sref(self, sref):
        """True dla kanałów DVB (8001) oraz E2iStreamProxy (8099), False dla zewnętrznych URL IPTV."""
        if not sref:
            return False
        if is_e2iplayer_sref(sref):
            return True
        return not self._is_iptv_sref(sref)

    def _cancel_failover_monitor(self):
        if self._failover_ev is not None:
            self._failover_ev.cancel()
            self._failover_ev = None
        if self._backup_err_ev is not None:
            self._backup_err_ev.cancel()
            self._backup_err_ev = None
        self._failover_ctx = None

    def _start_failover_monitor(self, item, mode, primary_ip, backup_ip):
        self._cancel_failover_monitor()
        if not backup_ip or backup_ip == primary_ip:
            return
        sref = item.get("sref", "")
        if not self._is_decoder_served_sref(sref):
            return
        is_e2i = is_e2iplayer_sref(sref)
        if is_e2i and not self.e2i_proxy_active_backup:
            return
        self._failover_ctx = {
            "attempt_id": self._play_attempt_id,
            "item": item,
            "mode": mode,
            "started_at": time.monotonic(),
            "is_e2i": is_e2i,
            "primary_ip": primary_ip,
            "backup_ip": backup_ip,
        }
        self._failover_ev = Clock.schedule_interval(self._check_stream_failover, 0.4)

    def _verify_primary_down_async(self, cfg, primary_ip, is_e2i):
        """Sprawdza w tle, czy dekoder podstawowy faktycznie przestał odpowiadać (host/porty),
        aby pojedynczy niedekodowany kanał (np. brak uprawnień SAT) nie blokował podstawowego dla innych kanałów.
        """
        prof = get_decoder_profile(cfg, use_backup=False)
        stream_port = prof["stream_port"]
        web_port = prof["web_port"]

        def _worker():
            if is_e2i:
                proxy_up = probe_e2i_proxy_status(cfg, timeout=2.0, ip_override=primary_ip)
                if not proxy_up:
                    web_up = probe_tcp_reachable(primary_ip, web_port, timeout=2.0)
                    def _apply_e2i(dt):
                        self.e2i_proxy_active = False
                        if not web_up:
                            if not (not self._using_backup_decoder and self.video_backend.is_playing and self.video_backend.get_playback_state() == 2):
                                self._primary_down_until = time.monotonic() + self.PRIMARY_RETRY_SEC
                    Clock.schedule_once(_apply_e2i)
                return

            stream_up = probe_tcp_reachable(primary_ip, stream_port, timeout=2.0)
            if not stream_up:
                web_up = probe_tcp_reachable(primary_ip, web_port, timeout=2.0)
                if not web_up:
                    def _apply_dvb(dt):
                        if not (not self._using_backup_decoder and self.video_backend.is_playing and self.video_backend.get_playback_state() == 2):
                            self._primary_down_until = time.monotonic() + self.PRIMARY_RETRY_SEC
                    Clock.schedule_once(_apply_dvb)

        threading.Thread(target=_worker, daemon=True).start()

    def _check_stream_failover(self, dt):
        ctx = self._failover_ctx
        if not ctx or ctx["attempt_id"] != self._play_attempt_id or not self.video_backend.is_playing:
            self._cancel_failover_monitor()
            return
        now = time.monotonic()
        pstate = self.video_backend.get_playback_state()
        st_txt = (self.video_backend.get_status() or "").upper()
        if pstate == 2:
            # Strumień podstawowy wystartował poprawnie — obserwuj dalej, na wypadek zerwania w trakcie
            ctx["live"] = True
            ctx["err_since"] = None
            self._primary_down_until = 0.0
            sref = ctx["item"].get("sref", "")
            if sref:
                self._channel_backup_until.pop(sref, None)
            return
        # Timeout odczytu (IO_NETWORK_CONNECTION_TIMEOUT) na porcie 8001 oznacza zwykle brak dekodowania
        # pojedynczego kanału SAT — nie może blokować całego dekodera podstawowego na 60 s;
        # realną dostępność hosta weryfikuje asynchronicznie _verify_primary_down_async().
        fast_err = (
            "PARSING_CONTAINER" in st_txt
            or "BAD_HTTP_STATUS" in st_txt
            or "IO_NETWORK_CONNECTION_FAILED" in st_txt
            or "IO_NETWORK_CONNECTION_TIMEOUT" in st_txt
            or "ZAKOŃCZONY" in st_txt
        )
        if ctx.get("live"):
            # Tolerancja na chwilowe przycięcia / utratę pakietów po Wi-Fi:
            # pozwól odtwarzaczowi odzyskać strumień zanim przełączysz na zapasowy.
            if pstate == -1:
                err_since = ctx.get("err_since")
                if err_since is None:
                    ctx["err_since"] = now
                    return
                live_grace = 7.5 if ctx["is_e2i"] else 4.5
                if (now - err_since) >= live_grace:
                    self._trigger_backup_failover(ctx, reason="zerwany strumień", host_down=False)
            else:
                ctx["err_since"] = None
            return
        if pstate == -1 or "BŁĄD" in st_txt or "WYJĄTEK" in st_txt:
            err_since = ctx.get("err_since")
            if err_since is None:
                ctx["err_since"] = now
                return
            grace = 1.0 if fast_err else 2.2
            if (now - err_since) >= grace:
                self._trigger_backup_failover(ctx, reason="błąd odtwarzania", host_down=False)
            return
        ctx["err_since"] = None
        timeout_sec = 28.0 if ctx["is_e2i"] else 12.0
        if (now - ctx["started_at"]) >= timeout_sec:
            self._trigger_backup_failover(ctx, reason="brak odpowiedzi", host_down=False)

    def _trigger_backup_failover(self, ctx, reason="błąd odtwarzania", host_down=False):
        self._cancel_failover_monitor()
        if ctx["attempt_id"] != self._play_attempt_id or self._failover_tried:
            return
        item = ctx["item"]
        sref = item.get("sref", "")
        primary_ip = ctx["primary_ip"]
        backup_ip = ctx["backup_ip"]
        app = App.get_running_app()

        if ctx["is_e2i"] and app:
            notify_e2i_proxy_stop(app.config_data, ip_override=primary_ip)

        self._toast_until = time.monotonic() + 5.0
        self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1)
        self.subinfo_lbl.text = (
            f"Dekoder podstawowy ({primary_ip}): {reason} — przełączam na zapasowy ({backup_ip})..."
        )
        Clock.schedule_once(self._restore_subinfo_color, 5.05)

        # Zapamiętaj failover tylko dla tego konkretnego kanału; globalne _primary_down_until ustaw
        # wyłącznie wtedy, gdy dekoder podstawowy jest faktycznie nieosiągalny w sieci.
        if sref:
            self._channel_backup_until[sref] = time.monotonic() + self.PRIMARY_RETRY_SEC
        if host_down:
            self._primary_down_until = time.monotonic() + self.PRIMARY_RETRY_SEC
        elif app:
            self._verify_primary_down_async(dict(app.config_data), primary_ip, ctx["is_e2i"])

        # Tryb wynika z ekranu, na którym użytkownik jest teraz (mógł przejść z odtwarzacza do EPG)
        cur_screen = app.root.current if (app and app.root) else "main"
        if cur_screen == "player":
            self.play_channel_fullscreen(item, use_backup=True, failover_reason=reason)
        else:
            self._start_pig_for_item(item, save_last=False, use_backup=True, failover_reason=reason)
            if cur_screen == "epg":
                Clock.schedule_once(lambda dt: app.epg_screen._sync_pig(), 0.3)

    def _route_to_backup(self, sref, is_e2i, use_backup, failover_reason, primary_ip, backup_ip, force_primary=False):
        """Decyduje, czy nowy start ma iść od razu na dekoder zapasowy.

        Zwraca (use_backup, failover_reason, direct, quiet): direct = nowa próba odtwarzania (nie kontynuacja
        failoveru), quiet = bez komunikatu o błędzie (podstawowy jest już znany jako niedostępny dla tego kanału/hosta).
        """
        if force_primary:
            return False, "", False, False
        if use_backup or not backup_ip or backup_ip == primary_ip:
            return use_backup, failover_reason, False, False
        if is_e2i and (not self.e2i_proxy_active) and self.e2i_proxy_active_backup:
            return True, "brak E2iStreamProxy na podstawowym", True, False
        now = time.monotonic()
        ch_until = self._channel_backup_until.get(sref, 0.0)
        if ch_until > now and self._is_decoder_served_sref(sref) and (not is_e2i or self.e2i_proxy_active_backup):
            return True, "kanał na zapasowym", True, True
        if ch_until and ch_until <= now:
            self._channel_backup_until.pop(sref, None)
        if (
            now < self._primary_down_until
            and self._is_decoder_served_sref(sref)
            and (not is_e2i or self.e2i_proxy_active_backup)
        ):
            return True, "podstawowy niedostępny", True, True
        return False, failover_reason, False, False

    def _begin_play_attempt(self, use_backup, direct, force_primary=False):
        if (not use_backup) or direct:
            self._play_attempt_id += 1
            self._cancel_failover_monitor()
        self._using_backup_decoder = bool(use_backup)
        self._failover_tried = bool(use_backup) or bool(force_primary)

    def _start_backup_error_watch(self, attempt_id, primary_ip, backup_ip, item=None, direct_backup=False):
        if self._backup_err_ev is not None:
            self._backup_err_ev.cancel()
        self._backup_err_notified = False
        started_at = time.monotonic()
        err_since = [None]
        sref = item.get("sref", "") if item else ""
        is_e2i = is_e2iplayer_sref(sref)
        timeout_sec = 28.0 if is_e2i else 14.0

        def _watch(dt):
            if attempt_id != self._play_attempt_id or not self.video_backend.is_playing:
                if self._backup_err_ev is not None:
                    self._backup_err_ev.cancel()
                    self._backup_err_ev = None
                return
            now = time.monotonic()
            pstate = self.video_backend.get_playback_state()
            if pstate == 2:
                if sref:
                    self._channel_backup_until[sref] = now + self.PRIMARY_RETRY_SEC
                if self._backup_err_ev is not None:
                    self._backup_err_ev.cancel()
                    self._backup_err_ev = None
                return
            failed = False
            if pstate == -1:
                if err_since[0] is None:
                    err_since[0] = now
                elif (now - err_since[0]) >= 1.5:
                    failed = True
            else:
                err_since[0] = None
                if (now - started_at) >= timeout_sec:
                    failed = True
            if not failed:
                return
            if self._backup_err_ev is not None:
                self._backup_err_ev.cancel()
                self._backup_err_ev = None
            if sref:
                self._channel_backup_until.pop(sref, None)

            # Jeśli kanał trafił od razu na zapasowy bez wcześniejszej próby na podstawowym, wróć na podstawowy!
            if direct_backup and item and primary_ip:
                self._primary_down_until = 0.0
                app = App.get_running_app()
                if is_e2i and app:
                    notify_e2i_proxy_stop(app.config_data, ip_override=backup_ip)
                self._toast_until = time.monotonic() + 4.5
                self.subinfo_lbl.color = C_CYAN
                self.subinfo_lbl.text = (
                    f"Dekoder zapasowy ({backup_ip}): błąd — przełączam na podstawowy ({primary_ip})..."
                )
                Clock.schedule_once(self._restore_subinfo_color, 4.55)
                cur_screen = app.root.current if (app and app.root) else "main"
                if cur_screen == "player":
                    self.play_channel_fullscreen(item, use_backup=False, force_primary=True)
                else:
                    self._start_pig_for_item(item, save_last=False, use_backup=False, force_primary=True)
                    if cur_screen == "epg":
                        Clock.schedule_once(lambda _dt: app.epg_screen._sync_pig(), 0.3)
                return

            if not self._backup_err_notified:
                self._backup_err_notified = True
                # Zwolnij wiszące połączenie/tuner na dekoderze zapasowym po obustronnym błędzie kanału
                self._primary_down_until = 0.0
                if is_e2i:
                    app = App.get_running_app()
                    if app:
                        notify_e2i_proxy_stop(app.config_data, ip_override=backup_ip)
                self.video_backend.hide()
                msg = f"Błąd odtwarzania na dekoderze podstawowym ({primary_ip}) i zapasowym ({backup_ip})"
                self._toast_until = time.monotonic() + 5.5
                self.subinfo_lbl.color = C_ERROR
                self.subinfo_lbl.text = msg
                Clock.schedule_once(self._restore_subinfo_color, 5.55)
                self.video_backend.show_toast("Błąd odtwarzania", f"Niedostępny na {primary_ip} oraz {backup_ip}", 4.5)

        self._backup_err_ev = Clock.schedule_interval(_watch, 0.5)

    def _start_pig_for_item(self, item, save_last=True, use_backup=False, failover_reason="", force_primary=False):
        if not item:
            return
        if self._is_e2i_blocked(item):
            self._show_encrypted_modal(item)
            return
        sref, name = item["sref"], item["name"]
        app_ref = App.get_running_app()
        cfg = app_ref.config_data
        primary_ip = (cfg.get("ip") or "").strip()
        backup_ip = (cfg.get("backup_ip") or "").strip()
        is_e2i = is_e2iplayer_sref(sref)

        # Od razu na zapasowy tylko gdy E2iStreamProxy działa wyłącznie tam, kanał jest na zapasowym albo cały host podstawowy nie odpowiada
        use_backup, failover_reason, direct_backup, _quiet = self._route_to_backup(
            sref, is_e2i, use_backup, failover_reason, primary_ip, backup_ip, force_primary=force_primary
        )

        target_ip = backup_ip if (use_backup and backup_ip) else primary_ip
        pig_url = self._stream_url_for(sref, ip_override=target_ip, use_backup=use_backup)
        is_exo_engine = getattr(self.video_backend, "_video_engine", "vlc") in ("exo_hw", "exo_tunneled")
        was_using_backup = bool(self._using_backup_decoder)
        same_active_stream = (
            self.video_backend.is_embedded
            and self.video_backend.is_playing
            and self.video_backend.current_sref == sref
            and self.video_backend.get_playback_state() == 2
            and self._active_stream_ip == target_ip
            and (not force_primary)
            and (bool(use_backup) == was_using_backup)
        )
        reuse_direct_dash = bool(
            same_active_stream
            and is_e2i
            and is_exo_engine
            and self._active_direct_dash_sref == sref
            and self._active_direct_dash_url
        )
        reuse_checked_proxy = bool(
            same_active_stream
            and is_e2i
            and is_exo_engine
            and self._direct_checked_proxy_sref == sref
            and self._active_stream_url == pig_url
        )
        reused_direct_url = self._active_direct_dash_url if reuse_direct_dash else ""
        reused_direct_cfg = self._active_direct_dash_cfg if reuse_direct_dash else None

        self._stop_e2i_proxy_if_active(next_is_e2i=is_e2i, next_ip=target_ip)
        self._begin_play_attempt(use_backup, direct_backup, force_primary=force_primary)

        if not (reuse_direct_dash or reuse_checked_proxy):
            self._clear_direct_dash_state()
        self._active_stream_ip = target_ip
        self.playing_item = item
        if save_last and app_ref:
            app_ref.update_config_fields(last_sref=sref, last_bouquet_idx=self.bouquet_idx)
        if app_ref and app_ref.get_zap_before_stream() and (not is_e2i) and self._is_decoder_served_sref(sref):
            app_ref.send_tuner_zap_async(sref, use_backup=use_backup)

        def _setup_post_pig_monitoring(ok_flag, status_msg):
            if use_backup:
                self._toast_until = time.monotonic() + 4.5
                self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1)
                why = f" ({failover_reason})" if failover_reason else ""
                self.subinfo_lbl.text = f"Dekoder zapasowy ({backup_ip}){why}: {name}"
                Clock.schedule_once(self._restore_subinfo_color, 4.55)
                self._start_backup_error_watch(
                    self._play_attempt_id, primary_ip, backup_ip, item=item, direct_backup=direct_backup
                )
            else:
                self.subinfo_lbl.text = status_msg
                if ok_flag and (not force_primary) and backup_ip and backup_ip != primary_ip:
                    self._start_failover_monitor(item, "pig", primary_ip, backup_ip)
                else:
                    self._cancel_failover_monitor()
            self._render_viewport()

        e2i_port = self._e2i_proxy_port()
        if (
            is_e2i
            and is_exo_engine
            and self.video_backend.is_embedded
            and target_ip
            and e2i_port
            and not reuse_direct_dash
            and not reuse_checked_proxy
        ):
            attempt_snap = self._play_attempt_id
            self._direct_dash_pending_sref = sref
            direct_url = f"http://{target_ip}:{e2i_port}/direct?ref={urllib.parse.quote(sref, safe='')}"
            self._render_viewport()

            def _direct_pig_worker():
                resolved_url = pig_url
                resolved_cfg = None
                no_access_msg = ""
                try:
                    req = urllib.request.Request(direct_url, headers={"User-Agent": "EnigmaTV-Python"})
                    with urllib.request.urlopen(req, timeout=8.0) as resp:
                        data = json.loads(resp.read().decode("utf-8", "replace"))
                    if isinstance(data, dict) and data.get("mode") == "no_access":
                        no_access_msg = str(data.get("error") or "Brak dostępu do kanału w pakiecie CANAL+")
                    elif isinstance(data, dict) and data.get("ok") and data.get("mode") == "direct_dash" and data.get("manifest_url"):
                        resolved_url = str(data["manifest_url"])
                        resolved_cfg = {
                            "mime_type": "application/dash+xml",
                            "drm_scheme": str(data.get("drm_scheme") or "widevine"),
                            "license_url": str(data.get("license_url") or ""),
                            "headers": data.get("headers") if isinstance(data.get("headers"), dict) else {},
                        }
                except Exception:
                    pass

                def _launch_pig_on_ui(dt):
                    if self._direct_dash_pending_sref == sref:
                        self._direct_dash_pending_sref = ""
                    if attempt_snap != self._play_attempt_id:
                        return
                    if no_access_msg:
                        self._clear_direct_dash_state()
                        self._cancel_failover_monitor()
                        self.video_backend.hide()
                        self.playing_item = None
                        self._toast_until = time.monotonic() + 4.5
                        self.subinfo_lbl.color = C_ERROR
                        self.subinfo_lbl.text = f"{name}: {no_access_msg}"
                        Clock.schedule_once(self._restore_subinfo_color, 4.55)
                        self._render_viewport()
                        return
                    cur_screen = app_ref.root.current if (app_ref and app_ref.root) else ""
                    if cur_screen not in ("main", "epg"):
                        return
                    target_widget = (
                        app_ref.epg_screen.pig_frame
                        if (cur_screen == "epg" and hasattr(app_ref, "epg_screen") and app_ref.epg_screen)
                        else self.pig_frame
                    )
                    if resolved_cfg:
                        self._active_direct_dash_sref = sref
                        self._active_direct_dash_url = resolved_url
                        self._active_direct_dash_cfg = resolved_cfg
                        self._direct_checked_proxy_sref = ""
                    else:
                        self._active_direct_dash_sref = ""
                        self._active_direct_dash_url = ""
                        self._active_direct_dash_cfg = None
                        self._direct_checked_proxy_sref = sref
                    self._active_stream_url = resolved_url
                    ok_pig, msg_pig = self.video_backend.play_pig(
                        resolved_url,
                        sref,
                        name,
                        target_widget,
                        stream_cfg=resolved_cfg,
                    )
                    _setup_post_pig_monitoring(ok_pig, msg_pig)

                Clock.schedule_once(_launch_pig_on_ui)

            threading.Thread(target=_direct_pig_worker, daemon=True).start()
            return

        launch_url = reused_direct_url if reuse_direct_dash else pig_url
        launch_cfg = reused_direct_cfg if reuse_direct_dash else None
        self._active_stream_url = launch_url
        cur_screen = app_ref.root.current if (app_ref and app_ref.root) else ""
        target_widget = (
            app_ref.epg_screen.pig_frame
            if (cur_screen == "epg" and hasattr(app_ref, "epg_screen") and app_ref.epg_screen)
            else self.pig_frame
        )
        ok, msg = self.video_backend.play_pig(
            launch_url,
            sref,
            name,
            target_widget,
            stream_cfg=launch_cfg,
        )
        _setup_post_pig_monitoring(ok, msg)

    def preview_selected_in_pig(self):
        it = self.get_selected_channel()
        if it:
            self._start_pig_for_item(it, save_last=True)

    def _show_encrypted_modal(self, item):
        if self.active_modal:
            try:
                self.active_modal.dismiss()
            except Exception:
                pass
            self.active_modal = None
        self._stop_e2i_proxy_if_active(next_is_e2i=False)
        self._clear_direct_dash_state()
        self.video_backend.hide()
        self.playing_item = None
        self._render_viewport()
        ch_name = item.get("name", "") if item else ""
        port = self._e2i_proxy_port()
        if port:
            detail = f"Nie wykryto aktywnego serwisu E2iStreamProxy na porcie {port}.\nSprawdź plugin E2iStreamProxy na dekoderze."
        else:
            detail = "Port E2iStreamProxy jest wyłączony (0).\nUstaw port 8099 w Ustawieniach, aby odtwarzać kanały E2iPlayer."
        modal = EncryptedStreamModal(channel_name=ch_name, detail_text=detail)
        modal.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = modal
        modal.open()

    def _build_infobar_data(self, item, use_backup=False):
        sref = item["sref"]
        name = clean_epg_text(item["name"], single_line=True)
        num = item.get("num", "")
        ch_title = f"{num}. {name}" if num else name

        now_ev = self._epg_lookup(self.epg_now, sref)
        next_ev = self._epg_lookup(self.epg_next, sref)
        svc_evs = self.epg_service_cache.get(sref, [])

        if not now_ev and svc_evs:
            now_ev = svc_evs[0]
        if not next_ev and svc_evs:
            cb = (now_ev.get("begin_timestamp") or 0) if now_ev else 0
            for e in svc_evs:
                if (e.get("begin_timestamp") or 0) > cb:
                    next_ev = e
                    break

        now_time = now_title = ""
        now_begin = now_dur = 0
        if now_ev and now_ev.get("title"):
            now_title = clean_epg_text(now_ev.get("title", ""), single_line=True)
            now_begin = int(now_ev.get("begin_timestamp") or 0)
            now_dur = int(now_ev.get("duration_sec") or 0)
            if now_begin > 0 and now_dur > 0:
                now_time = f"{fmt_epg_time(now_begin)} - {fmt_epg_time(now_begin + now_dur)}"

        next_time = next_title = next_dur_text = ""
        if next_ev and next_ev.get("title"):
            next_title = clean_epg_text(next_ev.get("title", ""), single_line=True)
            nb = int(next_ev.get("begin_timestamp") or 0)
            nd = int(next_ev.get("duration_sec") or 0)
            if nb > 0 and nd > 0:
                next_time = f"{fmt_epg_time(nb)} - {fmt_epg_time(nb + nd)}"
                next_dur_text = f"{int(nd // 60)} min"
            elif nb > 0:
                next_time = fmt_epg_time(nb)

        app_ref = App.get_running_app()
        use_big = bool(app_ref and app_ref.theme_manager and app_ref.theme_manager.effective_infobar_uses_bigpicon())
        use_zz = bool(app_ref and app_ref.theme_manager and app_ref.theme_manager.effective_infobar_uses_zzpicon())
        if use_big and self.bigpicon_manager:
            picon_path = self.bigpicon_manager.get_cached_path(sref, name)
            if not picon_path:
                self.bigpicon_manager.get_picon(sref, name, self._on_fullscreen_bigpicon_ready)
                # Tymczasowy fallback na standardową pikonę z cache, dopóki BIG pikona się nie pobierze
                picon_path = self.picon_manager.get_cached_path(sref, name)
                if not picon_path:
                    self.picon_manager.get_picon(sref, name, self._on_fullscreen_picon_ready)
        elif use_zz and self.zzpicon_manager:
            picon_path = self.zzpicon_manager.get_cached_path(sref, name)
            if not picon_path:
                self.zzpicon_manager.get_picon(sref, name, self._on_fullscreen_zzpicon_ready)
                # Tymczasowy fallback na standardową pikonę z cache, dopóki zzpikona się nie pobierze
                picon_path = self.picon_manager.get_cached_path(sref, name)
                if not picon_path:
                    self.picon_manager.get_picon(sref, name, self._on_fullscreen_picon_ready)
        else:
            picon_path = self.picon_manager.get_cached_path(sref, name)
            if not picon_path:
                self.picon_manager.get_picon(sref, name, self._on_fullscreen_picon_ready)

        return {
            "ch_title": ch_title,
            "now_time": now_time,
            "now_title": now_title,
            "now_begin": now_begin,
            "now_dur": now_dur,
            "next_time": next_time,
            "next_title": next_title,
            "next_dur_text": next_dur_text,
            "picon_path": picon_path,
            "source_tag": (
                (
                    format_e2i_source_tag(sref)
                    if is_e2iplayer_sref(sref)
                    else ("IPTV" if self._is_iptv_sref(sref) else "ENIGMA2")
                )
                + (" (ZAPAS)" if use_backup else "")
            ),
        }

    def _on_fullscreen_picon_ready(self, sref, tex):
        app = App.get_running_app()
        if app and app.root and app.root.current == "player" and self.video_backend.current_sref == sref:
            ch_name = clean_epg_text(self.playing_item.get("name", ""), single_line=True) if self.playing_item else ""
            use_big = bool(app.theme_manager and app.theme_manager.effective_infobar_uses_bigpicon())
            if use_big and self.bigpicon_manager and self.bigpicon_manager.get_cached_path(sref, ch_name):
                return
            use_zz = bool(app.theme_manager and app.theme_manager.effective_infobar_uses_zzpicon())
            if use_zz and self.zzpicon_manager and self.zzpicon_manager.get_cached_path(sref, ch_name):
                return
            path = self.picon_manager.get_cached_path(sref, ch_name)
            if path:
                self.video_backend.update_infobar_picon(path)

    def _on_fullscreen_zzpicon_ready(self, sref, tex):
        app = App.get_running_app()
        if app and app.root and app.root.current == "player" and self.video_backend.current_sref == sref:
            if app.theme_manager and app.theme_manager.effective_infobar_uses_zzpicon() and self.zzpicon_manager:
                ch_name = clean_epg_text(self.playing_item.get("name", ""), single_line=True) if self.playing_item else ""
                path = self.zzpicon_manager.get_cached_path(sref, ch_name)
                if path:
                    self.video_backend.update_infobar_picon(path)

    def _on_fullscreen_bigpicon_ready(self, sref, tex):
        app = App.get_running_app()
        if app and app.root and app.root.current == "player" and self.video_backend.current_sref == sref:
            if app.theme_manager and app.theme_manager.effective_infobar_uses_bigpicon() and self.bigpicon_manager:
                ch_name = clean_epg_text(self.playing_item.get("name", ""), single_line=True) if self.playing_item else ""
                path = self.bigpicon_manager.get_cached_path(sref, ch_name)
                if path:
                    self.video_backend.update_infobar_picon(path)

    def play_selected_fullscreen(self):
        it = self.get_selected_channel()
        if it:
            self.play_channel_fullscreen(it)

    def _fetch_resolve_links_worker(self, sref, callback):
        cfg = dict(App.get_running_app().config_data)
        primary_ip = (cfg.get("ip") or "").strip()
        backup_ip = (cfg.get("backup_ip") or "").strip()
        ip = (
            self._active_stream_ip
            if self._active_stream_ip
            else (backup_ip if (not self.e2i_proxy_active and self.e2i_proxy_active_backup and backup_ip) else primary_ip)
        )
        port = get_e2i_proxy_port(cfg)
        if not ip or not port:
            Clock.schedule_once(lambda dt: callback(None, "Port E2iStreamProxy nie jest skonfigurowany."))
            return

        def _worker():
            variants = None
            err = ""
            try:
                url = f"http://{ip}:{port}/resolve?ref={urllib.parse.quote(sref, safe='')}"
                req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
                with urllib.request.urlopen(req, timeout=18) as resp:
                    payload = json.loads(resp.read().decode("utf-8", "replace"))
                if not payload.get("ok"):
                    err = payload.get("error") or "Błąd pobierania listy wariantów."
                else:
                    variants = extract_top_res_audio_variants(payload.get("links") or [])
            except Exception as e:
                err = f"Błąd odczytu wariantów: {e}"
            Clock.schedule_once(lambda dt, v=variants, m=err: callback(v, m))

        threading.Thread(target=_worker, daemon=True).start()

    def apply_e2i_audio_variant_idx(self, new_idx, return_to_player=True):
        it = self.playing_item or self.get_selected_channel()
        if not it or not it.get("e2i"):
            return
        sref = it["sref"]
        new_idx = int(new_idx)
        old_idx = self._selected_variant_idx(sref)
        self._e2i_selected_idx[sref] = new_idx

        chosen_label = f"Wariant #{new_idx}"
        res_txt = ""
        for v in (self._e2i_variants_cache.get(sref) or []):
            if int(v.get("idx", -1)) == new_idx:
                chosen_label = v.get("label", chosen_label)
                res_txt = v.get("res_text", "")
                break

        self._toast_until = time.monotonic() + 3.5
        self.subinfo_lbl.color = C_MINT
        self.subinfo_lbl.text = f"Audio [{res_txt}]: {chosen_label}" if res_txt else f"Audio: {chosen_label}"
        Clock.schedule_once(self._restore_subinfo_color, 3.55)

        if new_idx == old_idx and self.video_backend.is_playing and self.video_backend.current_sref == sref:
            return
        if return_to_player:
            self.play_channel_fullscreen(it)
        elif self.video_backend.is_playing and self.video_backend.current_sref == sref:
            self._start_pig_for_item(it, save_last=False)

    def _show_variant_modal(self, item, variants, return_to_player=False):
        sref = item["sref"]
        cur_idx = self._selected_variant_idx(sref)
        ch_name = item.get("name", "")
        res_tag = variants[0].get("res_text", "") if variants else ""

        # Na Android TV w trybie pełnoekranowym używamy natywnej nakładki Androida (nad TextureView)
        if return_to_player and self.video_backend.is_embedded:
            title_txt = f"AUDIO I NAPISY  •  {res_tag}" if res_tag else "AUDIO I NAPISY"
            app = App.get_running_app()
            if self.video_backend.open_custom_audio_menu(title_txt, variants, cur_idx):
                if app:
                    app._awaiting_e2i_audio_pick = True
                return

        if self.active_modal:
            try:
                self.active_modal.dismiss()
            except Exception:
                pass
            self.active_modal = None

        def _on_picked(chosen):
            self.apply_e2i_audio_variant_idx(int(chosen.get("idx", 0)), return_to_player=return_to_player)

        app = App.get_running_app()
        tm = getattr(app, "theme_manager", None) if app else None
        modal = E2iAudioVariantModal(
            channel_name=ch_name,
            variants=variants,
            current_idx=cur_idx,
            on_select=_on_picked,
            open_on_left=(tm.layout("list_side", "right") == "left") if tm else False,
            theme=tm,
        )
        modal.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = modal
        modal.open()

    def open_e2i_audio_selector_for_selected(self):
        it = self.get_selected_channel()
        if not it or not it.get("e2i"):
            return False
        if self._is_e2i_blocked(it):
            self._show_encrypted_modal(it)
            return True
        sref = it["sref"]
        if self._active_direct_dash_sref == sref or self._direct_dash_pending_sref == sref:
            self._toast_until = time.monotonic() + 3.0
            self.subinfo_lbl.color = C_CYAN
            self.subinfo_lbl.text = "Direct DASH aktywny — przełączaj ścieżkę Audio na pełnym ekranie."
            Clock.schedule_once(self._restore_subinfo_color, 3.05)
            return True
        if sref in self._e2i_variants_cache:
            vars_list = self._e2i_variants_cache[sref]
            if vars_list:
                self._show_variant_modal(it, vars_list, return_to_player=False)
            else:
                self._toast_until = time.monotonic() + 2.5
                self.subinfo_lbl.color = C_GRAY
                self.subinfo_lbl.text = "Ten kanał ma tylko jeden strumień w najwyższej rozdzielczości."
                Clock.schedule_once(self._restore_subinfo_color, 2.55)
            return True

        self._e2i_var_req += 1
        req_id = self._e2i_var_req
        self._toast_until = time.monotonic() + 8.0
        self.subinfo_lbl.color = C_CYAN
        self.subinfo_lbl.text = f"Pobieram warianty audio dla {it.get('name', '')}..."

        def _cb(vars_list, err_msg):
            if req_id != self._e2i_var_req:
                return
            if err_msg:
                self._toast_until = time.monotonic() + 4.0
                self.subinfo_lbl.color = C_ERROR
                self.subinfo_lbl.text = err_msg
                Clock.schedule_once(self._restore_subinfo_color, 4.05)
                return
            self._e2i_variants_cache[sref] = vars_list
            if vars_list:
                self._toast_until = 0.0
                self.subinfo_lbl.color = C_MUTED
                self._show_variant_modal(it, vars_list, return_to_player=False)
            else:
                self._toast_until = time.monotonic() + 2.5
                self.subinfo_lbl.color = C_GRAY
                self.subinfo_lbl.text = "Ten kanał ma tylko jeden strumień w najwyższej rozdzielczości."
                Clock.schedule_once(self._restore_subinfo_color, 2.55)

        self._fetch_resolve_links_worker(sref, _cb)
        return True

    def try_open_e2i_audio_selector(self, return_to_player=True):
        it = self.playing_item or self.get_selected_channel()
        if not it or not it.get("e2i") or self._is_e2i_blocked(it):
            return False
        sref = it["sref"]
        # W trybie Direct DASH (ExoPlayer) ścieżki audio i napisy pochodzą natywnie z manifestu MPD —
        # pomijamy /resolve (brak zbędnych restartów i brak błędów 500 drm_server.py na kanałach 4K).
        if self._active_direct_dash_sref == sref or self._direct_dash_pending_sref == sref:
            return False
        if sref in self._e2i_variants_cache:
            vars_list = self._e2i_variants_cache[sref]
            if vars_list:
                self._show_variant_modal(it, vars_list, return_to_player=return_to_player)
                return True
            return False

        self._e2i_var_req += 1
        req_id = self._e2i_var_req
        self.video_backend.show_toast("Audio", "Sprawdzam warianty strumienia...", 2.5)

        def _cb(vars_list, err_msg):
            if req_id != self._e2i_var_req:
                return
            app = App.get_running_app()
            same_chan = bool(self.playing_item and self.playing_item.get("sref") == sref)
            if not (app and app.root and app.root.current == "player" and same_chan):
                return
            if vars_list:
                self._e2i_variants_cache[sref] = vars_list
                self._show_variant_modal(it, vars_list, return_to_player=return_to_player)
            else:
                self._e2i_variants_cache[sref] = None
                self.video_backend.open_track_menu(0)

        self._fetch_resolve_links_worker(sref, _cb)
        return True

    def play_channel_fullscreen(self, item, use_backup=False, failover_reason="",
                                force_primary=False, quick_zap=False):
        if self._quick_zap_ev is not None:
            self._quick_zap_ev.cancel()
            self._quick_zap_ev = None
        sref, name = item["sref"], item["name"]

        for i, x in enumerate(self.items):
            if x.get("sref") == sref:
                self.selected_idx = i
                self._ensure_visible()
                break

        if self._is_e2i_blocked(item):
            app = App.get_running_app()
            if app and app.root and app.root.current != "main":
                app.root.current = "main"
            self._show_encrypted_modal(item)
            return

        app = App.get_running_app()
        cfg = app.config_data
        primary_ip = (cfg.get("ip") or "").strip()
        backup_ip = (cfg.get("backup_ip") or "").strip()
        is_e2i = is_e2iplayer_sref(sref)

        use_backup, failover_reason, direct_backup, quiet_backup = self._route_to_backup(
            sref, is_e2i, use_backup, failover_reason, primary_ip, backup_ip, force_primary=force_primary
        )

        target_ip = backup_ip if (use_backup and backup_ip) else primary_ip
        fallback_url = self._stream_url_for(sref, ip_override=target_ip, use_backup=use_backup)
        is_exo_engine = getattr(self.video_backend, "_video_engine", "vlc") in ("exo_hw", "exo_tunneled")
        was_using_backup = bool(self._using_backup_decoder)
        same_active_stream = (
            self.video_backend.is_embedded
            and self.video_backend.is_playing
            and self.video_backend.current_sref == sref
            and self.video_backend.get_playback_state() == 2
            and self._active_stream_ip == target_ip
            and (not force_primary)
            and (bool(use_backup) == was_using_backup)
        )
        reuse_direct_dash = bool(
            same_active_stream
            and is_e2i
            and is_exo_engine
            and self._active_direct_dash_sref == sref
            and self._active_direct_dash_url
        )
        reuse_checked_proxy = bool(
            same_active_stream
            and is_e2i
            and is_exo_engine
            and self._direct_checked_proxy_sref == sref
            and self._active_stream_url == fallback_url
        )
        reused_direct_url = self._active_direct_dash_url if reuse_direct_dash else ""
        reused_direct_cfg = self._active_direct_dash_cfg if reuse_direct_dash else None
        if reuse_direct_dash or reuse_checked_proxy:
            quiet_backup = True

        self._stop_e2i_proxy_if_active(next_is_e2i=is_e2i, next_ip=target_ip)
        self._begin_play_attempt(use_backup, direct_backup, force_primary=force_primary)

        if self.playing_item and self.playing_item.get("sref") and self.playing_item.get("sref") != sref:
            self.prev_playing_item = dict(self.playing_item)

        if not (reuse_direct_dash or reuse_checked_proxy):
            self._clear_direct_dash_state()
        self._active_stream_ip = target_ip
        self.playing_item = item
        app.update_config_fields(last_sref=sref, last_bouquet_idx=self.bouquet_idx)

        if app.get_zap_before_stream() and (not is_e2i) and self._is_decoder_served_sref(sref):
            app.send_tuner_zap_async(sref, use_backup=use_backup)

        if hasattr(app, "player_screen") and app.player_screen:
            app.player_screen.set_vod_session(None, "")
        self.video_backend.set_infobar_hint(app._build_infobar_hint_text())
        self.video_backend.clear_signal_info()
        ib_data = self._build_infobar_data(item, use_backup=use_backup)
        show_mini = bool(quick_zap and app.get_quick_zap_minibar())

        def _setup_post_launch_monitoring(status_msg):
            if use_backup:
                why = f" ({failover_reason})" if failover_reason else ""
                if not quiet_backup:
                    self.video_backend.show_toast(
                        "Dekoder zapasowy",
                        f"Błąd na {primary_ip}{why} — łączę z {backup_ip}",
                        4.5,
                    )
                self._toast_until = time.monotonic() + 5.0
                self.subinfo_lbl.color = (1.0, 0.80, 0.30, 1)
                self.subinfo_lbl.text = f"Dekoder zapasowy ({backup_ip}){why}: {name}"
                Clock.schedule_once(self._restore_subinfo_color, 5.05)
                self._start_backup_error_watch(
                    self._play_attempt_id, primary_ip, backup_ip, item=item, direct_backup=direct_backup
                )
            else:
                self.subinfo_lbl.text = status_msg
                if (not force_primary) and backup_ip and backup_ip != primary_ip:
                    self._start_failover_monitor(item, "fullscreen", primary_ip, backup_ip)
                else:
                    self._cancel_failover_monitor()

        e2i_port = self._e2i_proxy_port()
        if (
            is_e2i
            and is_exo_engine
            and self.video_backend.is_embedded
            and target_ip
            and e2i_port
            and not reuse_direct_dash
            and not reuse_checked_proxy
        ):
            attempt_snap = self._play_attempt_id
            self._direct_dash_pending_sref = sref
            direct_url = f"http://{target_ip}:{e2i_port}/direct?ref={urllib.parse.quote(sref, safe='')}"
            self._render_viewport()
            if target_ip:
                app._clear_decoder_negative_caches(target_ip, clear_unsupported=False)
            app.root.current = "player"
            app.sync_long_ok_state()
            app.sync_signal_polling(force_now=True)

            def _direct_worker():
                resolved_url = fallback_url
                resolved_cfg = None
                no_access_msg = ""
                try:
                    req = urllib.request.Request(direct_url, headers={"User-Agent": "EnigmaTV-Python"})
                    with urllib.request.urlopen(req, timeout=8.0) as resp:
                        data = json.loads(resp.read().decode("utf-8", "replace"))
                    if isinstance(data, dict) and data.get("mode") == "no_access":
                        no_access_msg = str(data.get("error") or "Brak dostępu do kanału w pakiecie CANAL+")
                    elif isinstance(data, dict) and data.get("ok") and data.get("mode") == "direct_dash" and data.get("manifest_url"):
                        resolved_url = str(data["manifest_url"])
                        resolved_cfg = {
                            "mime_type": "application/dash+xml",
                            "drm_scheme": str(data.get("drm_scheme") or "widevine"),
                            "license_url": str(data.get("license_url") or ""),
                            "headers": data.get("headers") if isinstance(data.get("headers"), dict) else {},
                        }
                except Exception:
                    pass

                def _launch_on_ui(dt):
                    if self._direct_dash_pending_sref == sref:
                        self._direct_dash_pending_sref = ""
                    if attempt_snap != self._play_attempt_id:
                        return
                    if no_access_msg:
                        self._clear_direct_dash_state()
                        self._cancel_failover_monitor()
                        self.video_backend.hide()
                        self.playing_item = None
                        self._toast_until = time.monotonic() + 4.5
                        self.subinfo_lbl.color = C_ERROR
                        self.subinfo_lbl.text = f"{name}: {no_access_msg}"
                        Clock.schedule_once(self._restore_subinfo_color, 4.55)
                        self.video_backend.show_infobar_rich(ib_data, 4.5)
                        self.video_backend.show_toast(name, no_access_msg, 4.0)
                        self._render_viewport()
                        return
                    if resolved_cfg:
                        self._active_direct_dash_sref = sref
                        self._active_direct_dash_url = resolved_url
                        self._active_direct_dash_cfg = resolved_cfg
                        self._direct_checked_proxy_sref = ""
                    else:
                        self._active_direct_dash_sref = ""
                        self._active_direct_dash_url = ""
                        self._active_direct_dash_cfg = None
                        self._direct_checked_proxy_sref = sref
                    self._active_stream_url = resolved_url
                    _ok_fs, launch_msg = self.video_backend.play_fullscreen(
                        resolved_url, sref, name,
                        infobar_data=ib_data, show_quick_zap=show_mini, stream_cfg=resolved_cfg,
                    )
                    _setup_post_launch_monitoring(launch_msg)

                Clock.schedule_once(_launch_on_ui)

            threading.Thread(target=_direct_worker, daemon=True).start()
            return

        launch_url = reused_direct_url if reuse_direct_dash else fallback_url
        launch_cfg = reused_direct_cfg if reuse_direct_dash else None
        self._active_stream_url = launch_url
        embedded_fs, msg = self.video_backend.play_fullscreen(
            launch_url,
            sref, name, infobar_data=ib_data, show_quick_zap=show_mini, stream_cfg=launch_cfg,
        )
        _setup_post_launch_monitoring(msg)

        self._render_viewport()
        if embedded_fs and self.video_backend.is_embedded:
            if target_ip:
                app._clear_decoder_negative_caches(target_ip, clear_unsupported=False)
            app.root.current = "player"
            app.sync_long_ok_state()
            app.sync_signal_polling(force_now=True)

    def zap_in_fullscreen(self, delta):
        self.move_selection(delta)
        it = self.get_selected_channel()
        if not it:
            return
        app = App.get_running_app()
        if app and app.get_quick_zap_minibar() and self.video_backend.is_embedded:
            ib_data = self._build_infobar_data(it, use_backup=self._using_backup_decoder)
            self.video_backend.show_quick_zap_bar(ib_data, 2.8)
            if self._quick_zap_ev is not None:
                self._quick_zap_ev.cancel()
            # Lekki debounce 240ms: przy szybkim klikaniu CH+ przeskakuje prosto do docelowego kanału bez zapychania tunera
            self._quick_zap_ev = Clock.schedule_once(
                lambda dt, target=it: self.play_channel_fullscreen(target, quick_zap=True), 0.24
            )
        else:
            self.play_channel_fullscreen(it, quick_zap=False)

    def recall_previous_channel(self):
        prev = self.prev_playing_item
        if not prev or not prev.get("sref"):
            self.video_backend.show_toast("Recall", "Brak poprzedniego kanału", 1.8)
            return False
        cur_sref = self.playing_item.get("sref") if self.playing_item else ""
        if prev.get("sref") == cur_sref:
            return False
        self.play_channel_fullscreen(prev, quick_zap=True)
        return True

    def zap_to_channel_number(self, ch_num):
        for i, it in enumerate(self.items):
            if it.get("type") == "channel" and int(it.get("num", -1)) == int(ch_num):
                self.selected_idx = i
                self._ensure_visible()
                self._render_viewport()
                self.play_channel_fullscreen(it, quick_zap=True)
                return True
        return False

    def _fetch_epg_bouquet(self, b_ref):
        if not b_ref:
            return
        self._epg_b_req += 1
        rid = self._epg_b_req
        cfg = dict(App.get_running_app().config_data)
        bref_q = urllib.parse.quote(b_ref, safe="")
        profiles = get_ordered_webif_profiles(cfg, prefer_backup=self._webif_active_is_backup)

        def worker():
            evs_now, evs_next = [], []
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                cur_now, cur_next = [], []
                ok_any = False
                for path_q, out in (
                    (f"/api/epgnow?bRef={bref_q}", cur_now),
                    (f"/api/epgnext?bRef={bref_q}", cur_next),
                ):
                    try:
                        req = make_webif_request(base + path_q, profile=prof)
                        with urllib.request.urlopen(req, timeout=6) as r:
                            out.extend(clean_epg_events(json.loads(r.read().decode("utf-8")).get("events", [])))
                            ok_any = True
                    except Exception:
                        pass
                if ok_any:
                    evs_now, evs_next = cur_now, cur_next
                    break
            Clock.schedule_once(lambda dt: self._apply_epg_bouquet(rid, evs_now, evs_next))

        threading.Thread(target=worker, daemon=True).start()

    def _apply_epg_bouquet(self, rid, events_now, events_next):
        if rid != self._epg_b_req:
            return
        now_ts = time.time()
        # Udane pobranie zastępuje poprzednie dane w całości (przy błędzie sieci zostają stare)
        if events_now:
            self.epg_now = {}
        if events_next:
            self.epg_next = {}
        for ev in events_now:
            sref = ev.get("sref", "")
            if not sref:
                continue
            b, d = ev.get("begin_timestamp") or 0, ev.get("duration_sec") or 0
            ev["_progress"] = max(0.0, min(1.0, (now_ts - b) / d)) if b > 0 and d > 0 else 0.0
            self.epg_now[sref] = ev
            sh = short_sref(sref)
            if sh and sh != sref:
                self.epg_now.setdefault(sh, ev)
        for ev in events_next:
            sref = ev.get("sref", "")
            if sref:
                self.epg_next[sref] = ev
                sh = short_sref(sref)
                if sh and sh != sref:
                    self.epg_next.setdefault(sh, ev)
        self._render_viewport()
        it = self.get_selected_channel()
        if it and not self._is_e2i_blocked(it):
            self._render_left_epg(self._epg_lookup(self.epg_now, it["sref"]), self.epg_service_cache.get(it["sref"], []))

    def _refresh_epg_tick(self, dt):
        """Okresowo odświeża EPG bieżącego bukietu, żeby lista i infobar nie pokazywały zakończonych audycji."""
        app = App.get_running_app()
        if app and app.root and app.root.current == "settings":
            return
        if not self.bouquets or not (0 <= self.bouquet_idx < len(self.bouquets)):
            return
        now_ts = time.time()
        for sref in list(self.epg_service_cache):
            pending = [
                e for e in self.epg_service_cache[sref]
                if (e.get("begin_timestamp") or 0) + (e.get("duration_sec") or 0) > now_ts
            ]
            if len(pending) >= 3:
                self.epg_service_cache[sref] = pending
            else:
                del self.epg_service_cache[sref]
        self._fetch_epg_bouquet(self.bouquets[self.bouquet_idx].get("servicereference", ""))
        it = self.get_selected_channel()
        if it and it["sref"] not in self.epg_service_cache and not self._is_e2i_blocked(it):
            self._fetch_epg_service(it["sref"])

    def _fetch_epg_service(self, sref):
        if not sref:
            return
        if sref in self.epg_service_cache:
            return self._render_left_epg(self._epg_lookup(self.epg_now, sref), self.epg_service_cache[sref])
        self._epg_s_req += 1
        rid = self._epg_s_req
        cfg = dict(App.get_running_app().config_data)
        profiles = get_ordered_webif_profiles(cfg, prefer_backup=self._webif_active_is_backup)

        def worker():
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                q_sref = normalize_dvb_sref(sref)
                url = f"{base}/api/epgservice?sRef={urllib.parse.quote(q_sref, safe='')}"
                try:
                    req = make_webif_request(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=5) as r:
                        evs = clean_epg_events(json.loads(r.read().decode("utf-8")).get("events", []))
                    if not evs and is_e2iplayer_sref(sref):
                        alt = short_sref(sref)
                        if alt and alt != sref:
                            alt_url = f"{base}/api/epgservice?sRef={urllib.parse.quote(alt, safe='')}"
                            req2 = make_webif_request(alt_url, profile=prof)
                            with urllib.request.urlopen(req2, timeout=5) as r2:
                                evs = clean_epg_events(json.loads(r2.read().decode("utf-8")).get("events", []))
                    Clock.schedule_once(lambda dt, e=evs: self._apply_epg_service(rid, sref, e))
                    return
                except Exception:
                    continue

        threading.Thread(target=worker, daemon=True).start()

    def _apply_epg_service(self, rid, sref, events):
        self.epg_service_cache[sref] = events[:10]
        it = self.get_selected_channel()
        if rid == self._epg_s_req and it and it["sref"] == sref:
            self._render_left_epg(self._epg_lookup(self.epg_now, sref), events[:10])

    def _render_left_epg(self, now_ev, service_events):
        now_ts = time.time()
        cur = now_ev or (service_events[0] if service_events else None)
        upcoming = []
        if cur and service_events:
            cb = cur.get("begin_timestamp") or 0
            upcoming = [e for e in service_events if (e.get("begin_timestamp") or 0) > cb][:len(self.upcoming_lbls)]

        if cur and cur.get("title"):
            self.epg_title_lbl.text = clean_epg_text(cur.get("title", ""), single_line=True)
            desc = clean_epg_text(cur.get("longdesc") or cur.get("shortdesc") or "", single_line=True)
            self.epg_desc_lbl.text = desc or "Brak szczegółowego opisu audycji."
            b, d = cur.get("begin_timestamp") or 0, cur.get("duration_sec") or 0
            if b > 0 and d > 0:
                self.epg_start_lbl.text, self.epg_end_lbl.text = fmt_epg_time(b), fmt_epg_time(b + d)
                self.main_progress.set_progress(max(0.0, min(1.0, (now_ts - b) / d)), visible=True)
            else:
                self.epg_start_lbl.text = self.epg_end_lbl.text = ""
                self.main_progress.set_progress(0.0, visible=False)
        else:
            app = App.get_running_app()
            rmode = app.get_remote_mode() if app else "android"
            self.epg_title_lbl.text = "Brak danych EPG"
            if rmode == "enigma2":
                self.epg_desc_lbl.text = "OK = pełny ekran  |  ZIELONY = Bukiety  |  ŻÓŁTY = Menu  |  NIEBIESKI = Odśwież"
            else:
                self.epg_desc_lbl.text = "OK = pełny ekran  |  ◄ = Menu & Bukiety  |  2×◄ = EPG / MENU / EXIT"
            self.epg_start_lbl.text = self.epg_end_lbl.text = ""
            self.main_progress.set_progress(0.0, visible=False)

        for i, lbl in enumerate(self.upcoming_lbls):
            if i < len(upcoming):
                ev = upcoming[i]
                up_t = clean_epg_text(ev.get("title", ""), single_line=True)
                lbl.text = f"[color=#D5DCE4]{fmt_epg_time(ev.get('begin_timestamp'))}[/color]  [color=#48BF84]{escape_markup(up_t)}[/color]"
            else:
                lbl.text = ""

    def _delayed_open_bouquet(self, dt):
        self._left_timer = None
        self.open_bouquet_modal()

    def handle_dpad(self, key, key_id=None):
        app = App.get_running_app()
        rmode = app.get_remote_mode() if app else "android"

        if self.active_modal:
            if isinstance(self.active_modal, BouquetModal):
                bouquet_kid = app.get_custom_keymap().get("list_bouquets", "") if (app and rmode == "custom") else ""
                allow_left_double = (rmode == "android") or (rmode == "custom" and bouquet_kid == "LEFT")
                if allow_left_double and key == 276 and (time.monotonic() - getattr(self.active_modal, "opened_at", 0.0)) <= 0.35:
                    self.active_modal.dismiss()
                    self._enter_lbtn_focus(0)
                    return True
                kid_cur = key_id or kivy_key_to_key_id(key)
                if rmode == "custom":
                    if bouquet_kid and bouquet_kid != "LEFT" and kid_cur == bouquet_kid:
                        self.active_modal.dismiss()
                        return True
                    if bouquet_kid == "LEFT" and not app.resolve_custom_action("list", "RED") and kid_cur == "RED":
                        self.active_modal.dismiss()
                        return True
                elif key == ord("r") or (rmode == "enigma2" and key == ord("g")):
                    self.active_modal.dismiss()
                    return True
            if hasattr(self.active_modal, "handle_key"):
                return self.active_modal.handle_key(key)
            return True

        if self._lbtn_focus:
            if key == 276:
                self._lbtn_idx = (self._lbtn_idx - 1) % len(self._lbtn_widgets)
                self._refresh_lbtn_focus()
                return True
            if key == 275:
                self._lbtn_idx = (self._lbtn_idx + 1) % len(self._lbtn_widgets)
                self._refresh_lbtn_focus()
                return True
            if key in (13, 271, 23):
                fn = self._lbtn_actions[self._lbtn_idx]
                self._exit_lbtn_focus()
                fn()
                return True
            if key in (273, 274, 27):
                self._exit_lbtn_focus()
                return True
            if key in (ord("r"), ord("g"), ord("y"), ord("b")):
                self._exit_lbtn_focus()
            else:
                return True

        is_grid = (self._active_layout_mode == "picon_wall" and self._grid_cols > 1)
        gcols = self._grid_cols if is_grid else 1

        if rmode == "enigma2":
            if self._left_timer is not None:
                self._left_timer.cancel()
                self._left_timer = None
            if key == 273:
                self.move_selection(-gcols)
                return True
            if key == 274:
                self.move_selection(gcols)
                return True
            if key == 276:
                self.move_selection(-1 if is_grid else -self.VISIBLE_ROWS)
                return True
            if key == 275:
                self.move_selection(1 if is_grid else self.VISIBLE_ROWS)
                return True
            if key == 280:
                self._cycle_bouquet(1)
                return True
            if key == 281:
                self._cycle_bouquet(-1)
                return True
            if key == 27:
                self.show_exit_hint()
                return True
            if key in (13, 271, 23):
                self.play_selected_fullscreen()
                return True
            if key == ord("r"):
                self._focus_channel_list_action()
                return True
            if key == ord("g"):
                self.open_bouquet_modal()
                return True
            if key == ord("y"):
                self.open_settings()
                return True
            if key == ord("b"):
                self.load_bouquets()
                return True
            if key == ord("a"):
                self.open_e2i_audio_selector_for_selected()
                return True
            if key in (ord("e"), ord("i")):
                app.open_epg_from("main")
                return True
            if key == ord("m"):
                self.open_settings()
                return True
            return False

        if rmode == "custom":
            kid = key_id or kivy_key_to_key_id(key)
            act = app.resolve_custom_action("list", kid) if app else None

            # Gest 1×◄ (Bukiety/Menu) oraz 2×◄ (Pasek EPG/MENU/EXIT) gdy list_bouquets == "LEFT"
            if key == 276 and act == "list_bouquets":
                if is_grid and ((self.selected_idx - self.top_idx) % gcols) > 0:
                    if self._left_timer is not None:
                        self._left_timer.cancel()
                        self._left_timer = None
                    self.move_selection(-1)
                    return True
                if self._left_timer is not None:
                    self._left_timer.cancel()
                    self._left_timer = None
                    self._enter_lbtn_focus(0)
                else:
                    self._left_timer = Clock.schedule_once(self._delayed_open_bouquet, 0.24)
                return True

            if self._left_timer is not None:
                self._left_timer.cancel()
                self._left_timer = None

            # W siatce Picon Wall strzałki LEWO/PRAWO przypisane do stronicowania przełączają kafelki w poziomie
            if is_grid and kid in ("LEFT", "RIGHT") and act in ("list_page_up", "list_page_down"):
                self.move_selection(-1 if kid == "LEFT" else 1)
                return True

            if act and self._exec_list_action(act):
                return True
            if key == 273:
                self.move_selection(-gcols)
                return True
            if key == 274:
                self.move_selection(gcols)
                return True
            if key == 276:
                self.move_selection(-1 if is_grid else -self.VISIBLE_ROWS)
                return True
            if key == 275:
                self.move_selection(1 if is_grid else self.VISIBLE_ROWS)
                return True
            if key == 280:
                self.move_selection(-self.VISIBLE_ROWS)
                return True
            if key == 281:
                self.move_selection(self.VISIBLE_ROWS)
                return True
            if key == 27:
                self.show_exit_hint()
                return True
            if key in (13, 271, 23):
                self.play_selected_fullscreen()
                return True
            if kid == "RED" and app and app.get_custom_keymap().get("list_bouquets") == "LEFT":
                self.open_bouquet_modal()
                return True
            if key == ord("m"):
                # Awaryjne wejście do Ustawień klawiszem MENU, o ile nie przypisano go do innej akcji
                self.open_settings()
                return True
            return False

        # Domyślny tryb "android" (w Picon Wall pełna nawigacja 2D, z krawędzi lewej Menu/Pasek)
        if key == 276:
            if is_grid and ((self.selected_idx - self.top_idx) % gcols) > 0:
                if self._left_timer is not None:
                    self._left_timer.cancel()
                    self._left_timer = None
                self.move_selection(-1)
                return True
            if self._left_timer is not None:
                self._left_timer.cancel()
                self._left_timer = None
                self._enter_lbtn_focus(0)
            else:
                self._left_timer = Clock.schedule_once(self._delayed_open_bouquet, 0.24)
            return True

        if self._left_timer is not None:
            self._left_timer.cancel()
            self._left_timer = None

        if key == 273:
            self.move_selection(-gcols)
            return True
        if key == 274:
            self.move_selection(gcols)
            return True
        if key == 275:
            self.move_selection(1 if is_grid else self.VISIBLE_ROWS)
            return True
        if key == 281:
            self.move_selection(self.VISIBLE_ROWS)
            return True
        if key == 280:
            self.move_selection(-self.VISIBLE_ROWS)
            return True
        if key == 27:
            self.show_exit_hint()
            return True
        if key in (13, 271, 23):
            self.play_selected_fullscreen()
            return True
        if key == ord("r"):
            self.open_bouquet_modal()
            return True
        if key == ord("g"):
            self.load_bouquets()
            return True
        if key == ord("y"):
            self.preview_selected_in_pig()
            return True
        if key == ord("a"):
            self.open_e2i_audio_selector_for_selected()
            return True
        if key == ord("b"):
            self.open_settings()
            return True
        if key == ord("e"):
            app.open_epg_from("main")
            return True
        if key == ord("m"):
            self.open_settings()
            return True
        return False


class EnigmaTVApp(App):
    def build(self):
        self.title = "Enigma2 TV"
        Window.clearcolor = C_BLACK
        self.config_path = os.path.join(self.user_data_dir, "enigma_config.json")
        self.config_data = self.load_enigma_config()
        self.theme_manager = ThemeManager(self.user_data_dir)
        self.resume_store = ResumeStore(self.user_data_dir)
        self.config_backup_mgr = ConfigBackupManager(self.user_data_dir, APP_VERSION)
        self.picon_manager = PiconManager(
            os.path.join(self.user_data_dir, "picons_cache"),
            default_dir=DEFAULT_PICON_DIR,
            webif_route="",
            max_size=(220, 132),
            max_textures=260,
        )
        self.zzpicon_manager = PiconManager(
            os.path.join(self.user_data_dir, "zzpicons_cache"),
            default_dir=DEFAULT_ZZPICON_DIR,
            webif_route="",
        )
        self.bigpicon_manager = PiconManager(
            os.path.join(self.user_data_dir, "bigpicons_cache"),
            default_dir=DEFAULT_BIGPICON_DIR,
            webif_route="",
        )
        self._signal_poll_ev = None
        self._signal_fast_ev = None
        self._signal_req_id = 0
        self._signal_busy = False
        self._signal_last_target = None
        self._ping_poll_ev = None
        self._ping_gen = 0
        self._ping_lock = threading.Lock()
        self._ping_state = {"p_ip": "", "p_ms": -2, "b_ip": "", "b_ms": -2, "n_ip": "", "n_ms": -2}
        self._ping_busy = {"p": False, "b": False, "n": False}
        self._signal_endpoint_cache = {}
        self._lamedb_cache = {}
        self._ecm_blocked_until = {}
        self._pmt_cache = {}
        self._last_confirmed_ecm = {}
        self._proxy_signal_unavailable_until = {}
        self._proxy_signal_known_ok = set()
        self._proxy_signal_fail_count = {}
        self._ping_was_offline = set()
        self.video_backend = AndroidLibVLCBackend() if platform == "android" else DesktopVLCBackend()

        # NoTransition eliminuje czarny ekran FBO przy przejściu Fullscreen SurfaceView <-> EPG/Nagrania
        sm = ScreenManager(transition=NoTransition())
        self.settings_screen = SettingsScreen(self.video_backend, name="settings")
        self.main_screen = EnigmaChannelSelectionScreen(
            self.video_backend, self.picon_manager,
            zzpicon_manager=self.zzpicon_manager, bigpicon_manager=self.bigpicon_manager, name="main"
        )
        self.player_screen = FullscreenPlayerScreen(self.video_backend, name="player")
        self.epg_screen = EPGScreen(self.video_backend, self.picon_manager, name="epg")
        self.recordings_screen = RecordingsScreen(
            video_backend=self.video_backend,
            theme_manager=self.theme_manager,
            resume_store=self.resume_store,
            get_profiles_fn=lambda: get_ordered_webif_profiles(
                self.config_data,
                prefer_backup=bool(self.main_screen._webif_active_is_backup),
            ),
            get_decoder_pair_fn=lambda: (
                get_decoder_profile(self.config_data, use_backup=False),
                get_decoder_profile(self.config_data, use_backup=True),
            ),
            make_req_fn=make_webif_request,
            clean_text_fn=clean_epg_text,
            picon_manager=self.picon_manager,
            get_nas_config_fn=lambda: dict(self.config_data),
            on_open_nas_settings_fn=lambda: self.open_settings_at_field(SettingsScreen.IDX_NAS_IP),
            name="recordings",
        )

        self.theme_manager.subscribe(self.settings_screen.apply_theme)
        self.theme_manager.subscribe(self.main_screen.apply_theme)
        self.theme_manager.subscribe(self.epg_screen.apply_theme)

        for sc in (self.settings_screen, self.main_screen, self.player_screen, self.epg_screen, self.recordings_screen):
            sm.add_widget(sc)

        if self.config_data.get("ip"):
            sm.current = "main"
            Clock.schedule_once(lambda dt: self.main_screen.load_bouquets(), 0.15)
        else:
            sm.current = "settings"

        self._last_back_ts = 0.0
        self._awaiting_e2i_audio_pick = False
        Window.bind(on_keyboard=self.on_keyboard)
        self._android_activity_cls = None
        if platform == "android":
            try:
                from jnius import autoclass
                self._android_activity_cls = autoclass("org.kivy.android.PythonActivity")
                Clock.schedule_interval(self._poll_tv_keys, 1.0 / 30.0)
            except Exception:
                pass
        old_apk = self._get_update_apk_path()
        legacy_apk = os.path.join(os.path.dirname(os.path.dirname(old_apk)), "update.apk")
        for stale in (old_apk, legacy_apk):
            if os.path.exists(stale):
                try:
                    os.remove(stale)
                except Exception:
                    pass
        self.apply_skin_settings()
        self.apply_remote_settings()
        return sm

    def get_remote_mode(self):
        rm = (self.config_data or {}).get("remote_mode", "android")
        return rm if any(k == rm for k, _ in REMOTE_MODES) else "android"

    def get_video_engine(self):
        return normalize_video_engine((self.config_data or {}).get("video_engine", "vlc"))

    def get_deinterlace_mode(self):
        return normalize_deinterlace_mode((self.config_data or {}).get("deinterlace_mode", "off"))

    def get_afr_mode(self):
        cfg = self.config_data or {}
        if "afr_mode" in cfg:
            return normalize_afr_mode(cfg.get("afr_mode"))
        return "auto" if bool(cfg.get("auto_refresh_rate", True)) else "off"

    def get_auto_refresh_rate(self):
        return self.get_afr_mode() != "off"

    def get_skin_id(self):
        return normalize_skin_id((self.config_data or {}).get("skin_id", "classic_e2"))

    def get_infobar_style(self):
        return normalize_infobar_style((self.config_data or {}).get("infobar_style", "auto"))

    def get_infobar_picon_mode(self):
        return normalize_infobar_picon_mode((self.config_data or {}).get("infobar_picon_mode", "picon"))

    def get_zzpicon_dir(self):
        return ((self.config_data or {}).get("zzpicon_dir") or DEFAULT_ZZPICON_DIR).strip() or DEFAULT_ZZPICON_DIR

    def get_bigpicon_dir(self):
        return ((self.config_data or {}).get("bigpicon_dir") or DEFAULT_BIGPICON_DIR).strip() or DEFAULT_BIGPICON_DIR

    def get_infobar_timeout(self):
        return normalize_infobar_timeout((self.config_data or {}).get("infobar_timeout", "default"))

    def get_infobar_timeout_sec(self):
        return infobar_timeout_to_sec(self.get_infobar_timeout())

    def get_hud_style(self):
        cfg = self.config_data or {}
        if "hud_style" in cfg:
            return normalize_hud_style(cfg.get("hud_style"))
        hm = str(cfg.get("hud_mode") or "").strip().lower()
        if hm == "mini":
            return "mini"
        if hm == "maxi":
            return "maxi"
        return "full"

    def get_hud_mode(self):
        return normalize_hud_mode((self.config_data or {}).get("hud_mode", "off"))

    def get_use_user_skin(self):
        return bool((self.config_data or {}).get("use_user_skin", True))

    def get_user_skin_slot(self):
        return normalize_user_skin_slot((self.config_data or {}).get("user_skin_slot", "default"))

    def get_zap_before_stream(self):
        return bool((self.config_data or {}).get("zap_before_stream", False))

    def get_autostart_last_channel(self):
        return bool((self.config_data or {}).get("autostart_last_channel", False))

    def get_quick_zap_minibar(self):
        return bool((self.config_data or {}).get("quick_zap_minibar", True))

    def get_long_ok_action(self):
        return normalize_long_ok_action((self.config_data or {}).get("long_ok_action", "hud"))

    def get_long_up_action(self):
        return normalize_long_tv_action((self.config_data or {}).get("long_up_action", "off"), default="off")

    def get_long_down_action(self):
        return normalize_long_tv_action((self.config_data or {}).get("long_down_action", "audio"), default="audio")

    def get_long_ok_vod_action(self):
        return normalize_long_ok_vod_action((self.config_data or {}).get("long_ok_vod_action", "hud"))

    def get_long_up_vod_action(self):
        return normalize_long_vod_action((self.config_data or {}).get("long_up_vod_action", "off"), default="off")

    def get_long_down_vod_action(self):
        return normalize_long_vod_action((self.config_data or {}).get("long_down_vod_action", "audio"), default="audio")

    def apply_skin_settings(self):
        if not hasattr(self, "theme_manager") or not self.theme_manager:
            return
        self.theme_manager.apply(
            skin_id=self.get_skin_id(),
            use_user_skin=self.get_use_user_skin(),
            hud_mode=self.get_hud_mode(),
            hud_style=self.get_hud_style(),
            user_skin_slot=self.get_user_skin_slot(),
            infobar_style=self.get_infobar_style(),
            infobar_picon_mode=self.get_infobar_picon_mode(),
            infobar_timeout=self.get_infobar_timeout(),
        )
        if hasattr(self, "video_backend") and self.video_backend:
            self.video_backend.set_infobar_timeout(self.theme_manager.effective_infobar_timeout_sec())
            self.video_backend.apply_skin_config(self.theme_manager.build_native_skin_json())

    def send_tuner_zap_async(self, sref, use_backup=False):
        """Opcjonalnie przełącza głowicę dekodera (/api/zap) przed otwarciem strumienia (przydatne na tunerach 1-głowicowych)."""
        clean_ref = normalize_dvb_sref(sref)
        if not clean_ref:
            return
        prof = get_decoder_profile(self.config_data, use_backup=bool(use_backup))
        if not prof.get("ip"):
            return

        def _worker():
            url = f"http://{prof['ip']}:{prof['web_port']}/api/zap?sRef={urllib.parse.quote(clean_ref, safe='')}"
            try:
                req = make_webif_request(url, profile=prof)
                with urllib.request.urlopen(req, timeout=3.0):
                    pass
            except Exception:
                pass

        threading.Thread(target=_worker, daemon=True).start()

    def set_android_long_ok(self, enabled):
        if platform == "android" and self._android_activity_cls:
            try:
                self._android_activity_cls.setTvLongOkEnabled(bool(enabled))
            except Exception:
                pass

    def set_android_long_up(self, enabled):
        if platform == "android" and self._android_activity_cls:
            try:
                self._android_activity_cls.setTvLongUpEnabled(bool(enabled))
            except Exception:
                pass

    def set_android_long_down(self, enabled):
        if platform == "android" and self._android_activity_cls:
            try:
                self._android_activity_cls.setTvLongDownEnabled(bool(enabled))
            except Exception:
                pass

    def disable_all_android_long_presses(self):
        self.set_android_long_ok(False)
        self.set_android_long_up(False)
        self.set_android_long_down(False)

    def sync_long_ok_state(self):
        in_player = bool(self.root and self.root.current == "player")
        if in_player:
            if getattr(self, "player_screen", None) and self.player_screen.vod_mode:
                want_ok = (self.get_long_ok_vod_action() != "off")
                want_up = (self.get_long_up_vod_action() != "off")
                want_down = (self.get_long_down_vod_action() != "off")
            else:
                want_ok = (self.get_long_ok_action() != "off")
                want_up = (self.get_long_up_action() != "off")
                want_down = (self.get_long_down_action() != "off")
        else:
            want_ok = False
            want_up = False
            want_down = False
        self.set_android_long_ok(want_ok)
        self.set_android_long_up(want_up)
        self.set_android_long_down(want_down)

    def toggle_hud_live(self, target_level=0):
        lvl = self.video_backend.toggle_hud_mode(target_level)
        self.sync_signal_polling(explicit_level=lvl)
        return lvl

    def cycle_hud_mode_live(self):
        return self.toggle_hud_live(0)

    def stop_signal_polling(self):
        self._signal_req_id += 1
        self._signal_busy = False
        self._signal_last_target = None
        self._ping_gen += 1
        if self._signal_poll_ev is not None:
            self._signal_poll_ev.cancel()
            self._signal_poll_ev = None
        if self._signal_fast_ev is not None:
            self._signal_fast_ev.cancel()
            self._signal_fast_ev = None
        if self._ping_poll_ev is not None:
            self._ping_poll_ev.cancel()
            self._ping_poll_ev = None

    def sync_signal_polling(self, explicit_level=None, force_now=False):
        """Uruchamia niezależny polling pingów dekoderów oraz telemetrii SAT w Pełnym HUD (poziom 2)."""
        cur_screen = self.root.current if self.root else ""
        if cur_screen != "player" or not self.video_backend.is_playing:
            self.stop_signal_polling()
            return
        lvl = explicit_level if explicit_level is not None else self.video_backend.get_hud_level()
        if lvl < 2:
            self.stop_signal_polling()
            return
        item = self.main_screen.playing_item
        sref = item.get("sref", "") if item else ""
        if self.player_screen.vod_mode or not sref or is_e2iplayer_sref(sref) or self.main_screen._is_iptv_sref(sref):
            self.video_backend.clear_signal_info()

        # 1. Niezależny, nieblokujący pomiar pingów obu dekoderów (co 2.0 s, nigdy nie zatrzymywany przez timeout HTTP)
        if self._ping_poll_ev is None:
            self._poll_ping_once(0)
            self._ping_poll_ev = Clock.schedule_interval(self._poll_ping_once, 2.0)
        elif force_now:
            self._poll_ping_once(0)

        # 2. Polling telemetrii SAT (oddzielony od pingów)
        if self._signal_poll_ev is None:
            self._signal_req_id += 1
            self._signal_busy = False
            self._poll_signal_once(0)
            self._signal_poll_ev = Clock.schedule_interval(self._poll_signal_once, 2.5)
        elif force_now:
            self._signal_req_id += 1
            self._signal_busy = False
            if self._signal_fast_ev is not None:
                self._signal_fast_ev.cancel()
            self._signal_fast_ev = Clock.schedule_once(self._poll_signal_once, 0.45)

    def _poll_ping_once(self, dt):
        if not self.root or self.root.current != "player" or not self.video_backend.is_playing:
            self.stop_signal_polling()
            return
        if self.video_backend.get_hud_level() < 2:
            self.stop_signal_polling()
            return
        primary_prof = get_decoder_profile(self.config_data, use_backup=False)
        backup_prof = get_decoder_profile(self.config_data, use_backup=True)
        p_ip = (primary_prof.get("ip") or "").strip()
        b_ip = (backup_prof.get("ip") or "").strip()
        n_ip = str(self.config_data.get("nas_nfs_ip") or "").strip()
        if b_ip == p_ip:
            b_ip = ""
        if not p_ip and not b_ip and not n_ip:
            return
        p_port = primary_prof.get("web_port", "80")
        b_port = backup_prof.get("web_port", "80")
        n_port = str(self.config_data.get("nas_nfs_port") or DEFAULT_NAS_NFS_PORT).strip() or DEFAULT_NAS_NFS_PORT
        gen = self._ping_gen

        with self._ping_lock:
            if self._ping_state["p_ip"] != p_ip:
                self._ping_state["p_ip"] = p_ip
                self._ping_state["p_ms"] = -2
            if self._ping_state["b_ip"] != b_ip:
                self._ping_state["b_ip"] = b_ip
                self._ping_state["b_ms"] = -2
            if self._ping_state["n_ip"] != n_ip:
                self._ping_state["n_ip"] = n_ip
                self._ping_state["n_ms"] = -2

        def _probe_one(role, ip_addr, port_str):
            try:
                ms = measure_tcp_ping_ms(ip_addr, port_str, timeout=0.95)
                if ms < 0 and role == "n" and str(port_str) != "111":
                    ms = measure_tcp_ping_ms(ip_addr, "111", timeout=0.65)
            except Exception:
                ms = -1
            with self._ping_lock:
                self._ping_busy[role] = False
                if role == "p" and self._ping_state["p_ip"] == ip_addr:
                    self._ping_state["p_ms"] = ms
                elif role == "b" and self._ping_state["b_ip"] == ip_addr:
                    self._ping_state["b_ms"] = ms
                elif role == "n" and self._ping_state["n_ip"] == ip_addr:
                    self._ping_state["n_ms"] = ms
                snap = (
                    self._ping_state["p_ip"],
                    self._ping_state["p_ms"],
                    self._ping_state["b_ip"],
                    self._ping_state["b_ms"],
                    self._ping_state["n_ip"],
                    self._ping_state["n_ms"],
                )
            Clock.schedule_once(lambda _dt, g=gen, s=snap: self._apply_ping_result(g, *s))

        if p_ip:
            with self._ping_lock:
                start_p = not self._ping_busy["p"]
                if start_p:
                    self._ping_busy["p"] = True
            if start_p:
                threading.Thread(target=_probe_one, args=("p", p_ip, p_port), daemon=True).start()

        if b_ip:
            with self._ping_lock:
                start_b = not self._ping_busy["b"]
                if start_b:
                    self._ping_busy["b"] = True
            if start_b:
                threading.Thread(target=_probe_one, args=("b", b_ip, b_port), daemon=True).start()

        if n_ip:
            with self._ping_lock:
                start_n = not self._ping_busy["n"]
                if start_n:
                    self._ping_busy["n"] = True
            if start_n:
                threading.Thread(target=_probe_one, args=("n", n_ip, n_port), daemon=True).start()

    def _clear_decoder_negative_caches(self, ip_addr, clear_unsupported=False):
        """Czyści tymczasowe blokady telemetrii (np. po restarcie lub powrocie dekodera z OFFLINE)."""
        ip_s = (ip_addr or "").strip()
        if not ip_s:
            return
        for k in list(self._proxy_signal_unavailable_until.keys()):
            if k[0] == ip_s:
                if clear_unsupported or k in self._proxy_signal_known_ok or self._proxy_signal_fail_count.get(k, 0) > 0:
                    self._proxy_signal_unavailable_until.pop(k, None)
        for k in list(self._proxy_signal_fail_count.keys()):
            if k[0] == ip_s:
                self._proxy_signal_fail_count.pop(k, None)
        for k in list(self._ecm_blocked_until.keys()):
            if k[0] == ip_s:
                self._ecm_blocked_until.pop(k, None)
        for k in list(self._lamedb_cache.keys()):
            if k[0] == ip_s and not (self._lamedb_cache.get(k) or {}).get("ok"):
                self._lamedb_cache.pop(k, None)
        for k in list(self._pmt_cache.keys()):
            if k[0] == ip_s and not (self._pmt_cache.get(k) or {}).get("ok"):
                self._pmt_cache.pop(k, None)

    def _apply_ping_result(self, gen, primary_ip, primary_ms, backup_ip, backup_ms, nas_ip="", nas_ms=-2):
        recovered_ips = []
        for ip_addr, ms in ((primary_ip, primary_ms), (backup_ip, backup_ms)):
            if not ip_addr:
                continue
            if ms == -1:
                self._ping_was_offline.add(ip_addr)
            elif ms >= 0 and ip_addr in self._ping_was_offline:
                self._ping_was_offline.discard(ip_addr)
                self._clear_decoder_negative_caches(ip_addr, clear_unsupported=True)
                recovered_ips.append(ip_addr)
        if recovered_ips and hasattr(self, "main_screen") and self.main_screen:
            self.main_screen.probe_e2i_proxy(force=True)
        if gen != self._ping_gen:
            return
        if not self.root or self.root.current != "player":
            return
        if primary_ip or backup_ip or nas_ip:
            self.video_backend.update_decoder_ping(primary_ip, primary_ms, backup_ip, backup_ms, nas_ip, nas_ms)
        if recovered_ips and self.video_backend.get_hud_level() >= 2:
            active_ip = (getattr(self.main_screen, "_active_stream_ip", "") or "").strip()
            if active_ip in recovered_ips and self._signal_fast_ev is None:
                self._signal_fast_ev = Clock.schedule_once(self._poll_signal_once, 0.5)

    def _fetch_signal_cascade(self, prof):
        """Pobiera sygnał SAT z kaskadą /api/tunersignal -> /api/signal -> /web/signal (OpenATV 6.4/7.x, OpenBH, OpenPLi, VTi)."""
        key = (prof.get("ip", ""), prof.get("web_port", "80"))
        if not key[0]:
            return None
        base = f"http://{key[0]}:{key[1]}"
        cached_ep = self._signal_endpoint_cache.get(key)
        all_eps = ("/api/tunersignal", "/api/signal", "/web/signal")
        endpoints = (cached_ep,) + tuple(e for e in all_eps if e != cached_ep) if cached_ep else all_eps

        standby_res = None
        for ep in endpoints:
            try:
                req = make_webif_request(base + ep, profile=prof)
                with urllib.request.urlopen(req, timeout=2.0) as resp:
                    body = resp.read().decode("utf-8", "replace")
                if ep == "/web/signal":
                    if "<e2" in body.lower():
                        res = parse_openwebif_signal_xml(body)
                        if res is not None:
                            if res[0] >= 0 or res[1] or res[2] >= 0:
                                self._signal_endpoint_cache[key] = ep
                                return res
                            standby_res = res
                else:
                    raw = json.loads(body)
                    if isinstance(raw, dict):
                        res = parse_openwebif_signal(raw)
                        if res is not None:
                            if res[0] >= 0 or res[1] or res[2] >= 0:
                                self._signal_endpoint_cache[key] = ep
                                return res
                            standby_res = res
            except urllib.error.HTTPError as e:
                if e.code in (404, 405, 500) and cached_ep == ep:
                    self._signal_endpoint_cache.pop(key, None)
                continue
            except Exception:
                continue
        return standby_res

    def _fetch_proxy_stream_signal(self, prof, sref):
        """Opcjonalny odczyt sygnału aktywnej głowicy (Standby / 2. tuner) z portu proxy; cichy fallback przy braku wsparcia."""
        ip = (prof.get("ip") or "").strip()
        port = get_e2i_proxy_port(self.config_data)
        if not ip or not port or not sref:
            return None
        cache_key = (ip, port)
        now = time.monotonic()
        if now < self._proxy_signal_unavailable_until.get(cache_key, 0.0):
            return None
        try:
            q_ref = urllib.parse.quote(normalize_dvb_sref(sref), safe="")
            url = f"http://{ip}:{port}/signal?ref={q_ref}"
            req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
            with urllib.request.urlopen(req, timeout=1.8) as resp:
                body = resp.read().decode("utf-8", "replace")
            raw = json.loads(body)
            if not isinstance(raw, dict):
                return None
            # Endpoint odpowiedział poprawnym JSON -> zapamiętaj że ten dekoder obsługuje /signal
            self._proxy_signal_known_ok.add(cache_key)
            self._proxy_signal_fail_count.pop(cache_key, None)
            self._proxy_signal_unavailable_until.pop(cache_key, None)
            if raw.get("ok") is False:
                return None
            res = parse_openwebif_signal(raw)
            if res is not None and (res[0] >= 0 or res[1] or res[2] >= 0):
                return res
            return None
        except urllib.error.HTTPError as e:
            if e.code in (404, 405, 501):
                self._proxy_signal_known_ok.discard(cache_key)
                self._proxy_signal_fail_count.pop(cache_key, None)
                self._proxy_signal_unavailable_until[cache_key] = now + 180.0
            return None
        except Exception:
            # Przejściowy błąd sieci (np. restart dekodera / start wtyczki) — krótki backoff zamiast 180s blokady
            fails = self._proxy_signal_fail_count.get(cache_key, 0) + 1
            self._proxy_signal_fail_count[cache_key] = fails
            if cache_key in self._proxy_signal_known_ok:
                backoff = 4.0 if fails <= 2 else 8.0
            else:
                backoff = 8.0 if fails == 1 else (20.0 if fails == 2 else 45.0)
            self._proxy_signal_unavailable_until[cache_key] = now + backoff
            return None

    def _get_or_fetch_lamedb(self, prof):
        """Pobiera raz na 10 min plik /etc/enigma2/lamedb (lub lamedb5) z dekodera i cache'uje w RAM."""
        key = (prof.get("ip", ""), prof.get("web_port", "80"))
        if not key[0]:
            return None
        now = time.monotonic()
        entry = self._lamedb_cache.get(key)
        if entry is not None:
            ttl = 600.0 if entry.get("ok") else 60.0
            if (now - entry.get("ts", 0.0)) < ttl:
                return entry.get("db")

        base = f"http://{key[0]}:{key[1]}"
        for fname in ("/etc/enigma2/lamedb", "/etc/enigma2/lamedb5"):
            try:
                q_path = urllib.parse.quote(fname, safe="/")
                req = make_webif_request(f"{base}/file?file={q_path}", profile=prof)
                with urllib.request.urlopen(req, timeout=4.0) as resp:
                    txt = resp.read().decode("utf-8", "replace")
                if "eDVB services" in txt[:120]:
                    db = parse_lamedb_text(txt)
                    if db.get("transponders") or db.get("services"):
                        self._lamedb_cache[key] = {"ts": now, "ok": True, "db": db}
                        return db
            except Exception:
                continue

        self._lamedb_cache[key] = {"ts": now, "ok": False, "db": None}
        return None

    def _fetch_status_current_sref(self, prof):
        """Sprawdza przez /api/statusinfo czy dekoder jest w Standby i jaki kanał leci na wyjściu TV (HDMI)."""
        if not prof.get("ip"):
            return None, ""
        base = f"http://{prof['ip']}:{prof['web_port']}"
        try:
            req = make_webif_request(f"{base}/api/statusinfo", profile=prof)
            with urllib.request.urlopen(req, timeout=1.8) as resp:
                raw = json.loads(resp.read().decode("utf-8", "replace"))
            if not isinstance(raw, dict):
                return None, ""
            sb_raw = raw.get("inStandby") if "inStandby" in raw else raw.get("instandby")
            in_sb = str(sb_raw).strip().lower() in ("true", "1", "yes")
            cur_ref = str(raw.get("currservice_serviceref") or "").strip()
            return in_sb, cur_ref
        except Exception:
            return None, ""

    def _get_live_pmt_info(self, prof, sref, stream_url="", native_pmt_raw=""):
        """Zwraca żywy wynik PMT z otwartego strumienia (ExoPlayer w locie bez 2. połączenia, LibVLC z 1-razowym cache)."""
        key = (prof.get("ip", ""), normalize_dvb_sref(sref))
        now = time.monotonic()

        # 1. ExoPlayer Media3: odczyt na żywo z PmtSnifferDataSource (zero dodatkowych połączeń sieciowych)
        if native_pmt_raw:
            parsed = parse_pmt_info_string(native_pmt_raw)
            if parsed is not None:
                self._pmt_cache[key] = {"ts": now, "ok": True, "pmt": parsed}
                return parsed

        # 2. Cache w RAM (5 min przy sukcesie, 10 s przy niepowodzeniu)
        entry = self._pmt_cache.get(key)
        if entry is not None:
            ttl = 300.0 if entry.get("ok") else 10.0
            if (now - entry.get("ts", 0.0)) < ttl:
                return entry.get("pmt")

        # 3. Dla LibVLC / Desktop: 1-razowy przyrostowy odczyt PAT+PMT ze strumienia portu 8001 (do 3 MB dla 4K UHD)
        if stream_url and self.get_video_engine() == "vlc":
            ids = parse_dvb_sref_ids(sref)
            target_sid = ids[0] if ids else None
            try:
                req = urllib.request.Request(stream_url, headers={"User-Agent": "EnigmaTV-PMT"})
                parsed = None
                buf = bytearray()
                deadline = time.monotonic() + 2.6
                with urllib.request.urlopen(req, timeout=2.6) as resp:
                    while len(buf) < 3000000 and time.monotonic() < deadline:
                        chunk = resp.read(131072)
                        if not chunk:
                            break
                        buf.extend(chunk)
                        parsed = parse_pmt_from_ts_bytes(bytes(buf), target_sid=target_sid)
                        if parsed is not None:
                            break
                if parsed is not None:
                    self._pmt_cache[key] = {"ts": now, "ok": True, "pmt": parsed}
                    return parsed
            except Exception:
                pass
            self._pmt_cache[key] = {"ts": now, "ok": False, "pmt": None}
        return None

    def _fetch_ecm_ca_info(self, prof, sref, pmt_info=None, in_standby=False, is_same_tv=False):
        """Wyznacza | FTA | albo | CA: 0B01 (czas) | na podstawie żywego PMT + dopasowania (CAID, ECM_PID) z /tmp/ecm*.info."""
        # Brak jeszcze żywego PMT -> nie zgaduj z zaszumionego lamedb (np. stare flagi C: na TVP INFO HD)
        if pmt_info is None:
            return ""
        if pmt_info.get("is_fta"):
            return format_ca_hud_tag(is_fta=True)

        pmt_pairs = set(pmt_info.get("pairs") or [])
        pmt_caids = list(pmt_info.get("caids") or [])
        pmt_caid_set = set(pmt_caids)
        pmt_pids = {ep for _, ep in pmt_pairs}

        # Preferuj kolejność popularnych CAID przy fallbacku bez czasu ECM
        caid_prio = ("0B01", "1884", "1813", "1803", "1861", "186C", "1870", "0500", "06ED", "0100")
        ordered_caids = sorted(
            pmt_caids,
            key=lambda c: (caid_prio.index(c) if c in caid_prio else 99, c),
        )

        ip_str = prof.get("ip", "")
        ecm_cache_key = (ip_str, normalize_dvb_sref(sref))
        now = time.monotonic()

        def _confirmed_or_pmt_fallback():
            cached = self._last_confirmed_ecm.get(ecm_cache_key)
            if cached and (now - cached[2]) < 25.0:
                return format_ca_hud_tag(caid=cached[0], ecm_time_str=cached[1])
            if ordered_caids:
                return format_ca_hud_tag(caid="/".join(ordered_caids[:2]))
            return ""

        key = (ip_str, prof.get("web_port", "80"))
        if not key[0] or now < self._ecm_blocked_until.get(key, 0.0):
            return _confirmed_or_pmt_fallback()

        base = f"http://{key[0]}:{key[1]}"
        ids = parse_dvb_sref_ids(sref)
        target_sid = ids[0] if ids else None

        # Gdy na TV (HDMI = demux0) leci inny kanał, stream aplikacji bywa na /tmp/ecm1.info
        ecm_paths = (
            ("/tmp/ecm1.info", "/tmp/ecm.info", "/tmp/ecm0.info")
            if (not in_standby and not is_same_tv)
            else ("/tmp/ecm.info", "/tmp/ecm0.info", "/tmp/ecm1.info")
        )

        for path in ecm_paths:
            try:
                q_path = urllib.parse.quote(path, safe="/")
                req = make_webif_request(f"{base}/file?file={q_path}", profile=prof)
                with urllib.request.urlopen(req, timeout=1.4) as resp:
                    txt = resp.read().decode("utf-8", "replace")
                parsed_ecm = parse_ecm_info_text(txt)
                if not parsed_ecm or parsed_ecm.get("fta"):
                    continue
                p_sid = parsed_ecm.get("srvid")
                p_ca = parsed_ecm.get("caid", "")
                p_pid = parsed_ecm.get("ecm_pid")
                p_time = parsed_ecm.get("ecm_time", "")

                # 1. Jeśli ecm.info podaje srvid, musi się zgadzać z SID kanału
                if target_sid is not None and p_sid is not None and p_sid != target_sid:
                    continue
                # 2. Jeśli ecm.info podaje ECM PID (OSCam zawsze podaje `pid: 0x....`), musi należeć do par (CAID, PID) z PMT!
                if p_pid is not None:
                    exact_match = (p_ca, p_pid) in pmt_pairs if p_ca else (p_pid in pmt_pids)
                    if not exact_match:
                        continue
                    self._last_confirmed_ecm[ecm_cache_key] = (p_ca, p_time, now)
                    return format_ca_hud_tag(caid=p_ca, ecm_time_str=p_time)
                # 3. Jeśli brak ECM PID, a zgadza się srvid -> pewny wynik
                if target_sid is not None and p_sid == target_sid:
                    self._last_confirmed_ecm[ecm_cache_key] = (p_ca, p_time, now)
                    return format_ca_hud_tag(caid=p_ca, ecm_time_str=p_time)
                # 4. Brak zarówno PID jak i srvid -> akceptuj tylko gdy nie ma innego kanału na TV
                if (in_standby or is_same_tv) and p_ca and p_ca in pmt_caid_set:
                    self._last_confirmed_ecm[ecm_cache_key] = (p_ca, p_time, now)
                    return format_ca_hud_tag(caid=p_ca, ecm_time_str=p_time)
            except urllib.error.HTTPError as e:
                if e.code in (401, 403):
                    self._ecm_blocked_until[key] = now + 60.0
                    break
                continue
            except Exception:
                continue

        return _confirmed_or_pmt_fallback()

    def _fetch_getcurrent_fallback(self, prof, sref):
        """Awaryjny odczyt dostawcy/typu tunera z /api/getcurrent jeśli plik lamedb jest niedostępny."""
        base = f"http://{prof['ip']}:{prof['web_port']}"
        target_ids = parse_dvb_sref_ids(sref)
        try:
            req = make_webif_request(f"{base}/api/getcurrent", profile=prof)
            with urllib.request.urlopen(req, timeout=1.8) as resp:
                raw = json.loads(resp.read().decode("utf-8", "replace"))
            info = raw.get("info") if isinstance(raw, dict) else None
            if not isinstance(info, dict):
                return ""
            cur_ref = info.get("ref") or info.get("sref") or ""
            cur_ids = parse_dvb_sref_ids(cur_ref)
            if target_ids and cur_ids and cur_ids != target_ids:
                return ""
            prov = clean_epg_text(info.get("provider") or "", single_line=True)
            ttype = clean_epg_text(info.get("tuner_type") or info.get("tunertype") or "", single_line=True)
            parts = [x for x in (prov, ttype) if x]
            return " / ".join(parts)
        except Exception:
            return ""

    def _poll_signal_once(self, dt):
        self._signal_fast_ev = None
        if not self.root or self.root.current != "player" or not self.video_backend.is_playing:
            self.stop_signal_polling()
            return
        if self.video_backend.get_hud_level() < 2:
            self.stop_signal_polling()
            return

        primary_prof = get_decoder_profile(self.config_data, use_backup=False)
        backup_prof = get_decoder_profile(self.config_data, use_backup=True)
        p_ip = primary_prof.get("ip", "")
        b_ip = backup_prof.get("ip", "")
        if b_ip == p_ip:
            b_ip = ""

        item = self.main_screen.playing_item
        sref = item.get("sref", "") if item else ""
        want_signal = (
            (not self.player_screen.vod_mode)
            and bool(sref)
            and (not is_e2iplayer_sref(sref))
            and (not self.main_screen._is_iptv_sref(sref))
        )
        if not want_signal:
            return

        use_bk = bool(self.main_screen._using_backup_decoder)
        sig_prof = backup_prof if (use_bk and b_ip) else primary_prof
        sig_ip = (sig_prof.get("ip") or "").strip()
        if not sig_ip:
            return

        cur_target = (sig_ip, sref)
        if cur_target != self._signal_last_target:
            self._signal_last_target = cur_target
            self._signal_req_id += 1
            self._signal_busy = False
        elif self._signal_busy:
            # Poprzedni odczyt telemetrii dla tego samego kanału nadal trwa — nie przerywaj go ani nie kasuj rid
            return

        self._signal_busy = True
        rid = self._signal_req_id
        native_pmt_raw = self.video_backend.get_stream_pmt_info()
        stream_url = self.main_screen._stream_url_for(sref, ip_override=sig_ip, use_backup=use_bk)

        with self._ping_lock:
            sig_is_offline = (
                (self._ping_state["p_ip"] == sig_ip and self._ping_state["p_ms"] == -1)
                or (self._ping_state["b_ip"] == sig_ip and self._ping_state["b_ms"] == -1)
            )

        def _worker():
            parsed_sig = None
            tech_info = ""
            ca_info = ""
            need_pmt_retry = False
            try:
                if sig_is_offline:
                    parsed_sig = (-1, "", -1, -1, "Brak połączenia (OFFLINE)")
                    db_entry = self._lamedb_cache.get((sig_ip, sig_prof.get("web_port", "80")))
                    if db_entry and db_entry.get("db"):
                        tech_info, _, _ = lookup_channel_tech_from_lamedb(db_entry["db"], sref)
                else:
                    target_ids = parse_dvb_sref_ids(sref)
                    st_standby, st_cur_ref = self._fetch_status_current_sref(sig_prof)
                    cur_ids = parse_dvb_sref_ids(st_cur_ref)

                    in_sb = bool(st_standby is True)
                    is_other_tv = bool(
                        (st_standby is False)
                        and target_ids is not None
                        and cur_ids is not None
                        and cur_ids != target_ids
                    )
                    is_same_tv = bool(
                        (st_standby is False)
                        and target_ids is not None
                        and cur_ids is not None
                        and cur_ids == target_ids
                    )

                    if in_sb:
                        parsed_sig = self._fetch_proxy_stream_signal(sig_prof, sref)
                        if parsed_sig is None:
                            parsed_sig = (-1, "", -1, -1, "Standby")
                    elif is_other_tv:
                        parsed_sig = self._fetch_proxy_stream_signal(sig_prof, sref)
                        if parsed_sig is None:
                            parsed_sig = (-1, "", -1, -1, "Inny kanał na TV")
                    else:
                        parsed_sig = self._fetch_signal_cascade(sig_prof)
                        if parsed_sig is None:
                            parsed_sig = self._fetch_proxy_stream_signal(sig_prof, sref)
                        elif (
                            parsed_sig[0] < 0
                            and not parsed_sig[1]
                            and parsed_sig[2] < 0
                            and parsed_sig[4] == "Standby"
                        ):
                            in_sb = True
                            proxy_sig = self._fetch_proxy_stream_signal(sig_prof, sref)
                            if proxy_sig is not None:
                                parsed_sig = proxy_sig

                    db = self._get_or_fetch_lamedb(sig_prof)
                    tech_info, _lamedb_caids, _svc_found = lookup_channel_tech_from_lamedb(db, sref)
                    if not tech_info and is_same_tv:
                        tech_info = self._fetch_getcurrent_fallback(sig_prof, sref)

                    pmt_info = self._get_live_pmt_info(
                        sig_prof, sref, stream_url=stream_url, native_pmt_raw=native_pmt_raw
                    )
                    ca_info = self._fetch_ecm_ca_info(
                        sig_prof, sref,
                        pmt_info=pmt_info,
                        in_standby=in_sb,
                        is_same_tv=is_same_tv,
                    )
                    need_pmt_retry = (pmt_info is None)
            finally:
                Clock.schedule_once(
                    lambda _dt, r=rid, p=parsed_sig, ti=tech_info, ci=ca_info, npr=need_pmt_retry:
                        self._apply_signal_result(r, p, ti, ci, need_pmt_retry=npr)
                )

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_signal_result(self, rid, parsed, tech_info="", ca_info="", need_pmt_retry=False):
        if rid == self._signal_req_id:
            self._signal_busy = False
        else:
            return
        if not self.root or self.root.current != "player":
            return
        if not self.player_screen.vod_mode and (parsed is not None or tech_info or ca_info):
            if parsed is not None:
                snr_pct, snr_db, agc_pct, ber, tuner_info = parsed
            else:
                snr_pct, snr_db, agc_pct, ber, tuner_info = -1, "", -1, -1, ""
            self.video_backend.update_signal_info(
                snr_pct, snr_db, agc_pct, ber, tuner_info,
                channel_tech=tech_info, ca_info=ca_info,
            )
        # Jeśli ExoPlayer jeszcze nie zdążył zdekodować pierwszej sekcji PMT (pierwsze ~0.45 s), ponów szybko za 0.7 s
        if need_pmt_retry and self._signal_fast_ev is None and self.video_backend.get_hud_level() >= 2:
            self._signal_fast_ev = Clock.schedule_once(self._poll_signal_once, 0.7)

    def clear_picon_cache(self):
        removed, freed = self.picon_manager.clear_cache()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen.header_picon.texture = None
            self.main_screen.header_picon.opacity = 0
            self.main_screen._render_viewport()
        mb = freed / (1024.0 * 1024.0)
        if removed > 0:
            return f"Wyczyszczono cache pikon: usunięto {removed} plików ({mb:.1f} MB)."
        return "Cache pikon był już pusty (0 plików)."

    def clear_picon_cache_with_toast(self):
        msg = self.clear_picon_cache()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 4.0
            self.main_screen.subinfo_lbl.color = C_MINT
            self.main_screen.subinfo_lbl.text = msg
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 4.05)

    def clear_zzpicon_cache(self):
        if not hasattr(self, "zzpicon_manager") or not self.zzpicon_manager:
            return "Cache zzpikon był już pusty (0 plików)."
        removed, freed = self.zzpicon_manager.clear_cache()
        mb = freed / (1024.0 * 1024.0)
        if removed > 0:
            return f"Wyczyszczono cache zzpikon: usunięto {removed} plików ({mb:.1f} MB)."
        return "Cache zzpikon był już pusty (0 plików)."

    def clear_zzpicon_cache_with_toast(self):
        msg = self.clear_zzpicon_cache()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 4.0
            self.main_screen.subinfo_lbl.color = C_MINT
            self.main_screen.subinfo_lbl.text = msg
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 4.05)

    def clear_bigpicon_cache(self):
        if not hasattr(self, "bigpicon_manager") or not self.bigpicon_manager:
            return "Cache BIG pikon był już pusty (0 plików)."
        removed, freed = self.bigpicon_manager.clear_cache()
        mb = freed / (1024.0 * 1024.0)
        if removed > 0:
            return f"Wyczyszczono cache BIG pikon: usunięto {removed} plików ({mb:.1f} MB)."
        return "Cache BIG pikon był już pusty (0 plików)."

    def clear_bigpicon_cache_with_toast(self):
        msg = self.clear_bigpicon_cache()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 4.0
            self.main_screen.subinfo_lbl.color = C_MINT
            self.main_screen.subinfo_lbl.text = msg
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 4.05)

    def apply_imported_config(self, cleaned_cfg, source_label="JSON"):
        if not isinstance(cleaned_cfg, dict) or not cleaned_cfg:
            return
        old_ip = (self.config_data.get("ip") or "").strip()
        self.config_data.update(cleaned_cfg)
        if "custom_keymap" in cleaned_cfg:
            base_p = "enigma2" if self.get_remote_mode() == "enigma2" else "android"
            self.config_data["custom_keymap"] = normalize_custom_keymap(
                self.config_data.get("custom_keymap"), base_preset=base_p
            )
        if "long_ok_action" in cleaned_cfg:
            self.config_data["long_ok_action"] = normalize_long_ok_action(self.config_data.get("long_ok_action"))
        if "long_up_action" in cleaned_cfg:
            self.config_data["long_up_action"] = normalize_long_tv_action(self.config_data.get("long_up_action"), default="off")
        if "long_down_action" in cleaned_cfg:
            self.config_data["long_down_action"] = normalize_long_tv_action(self.config_data.get("long_down_action"), default="audio")
        if "long_ok_vod_action" in cleaned_cfg and "long_down_vod_action" not in cleaned_cfg:
            if str(cleaned_cfg.get("long_ok_vod_action") or "").strip().lower() == "audio":
                self.config_data["long_ok_vod_action"] = "hud"
                self.config_data["long_down_vod_action"] = "audio"
                self.config_data.setdefault("long_up_vod_action", "off")
        if "long_ok_vod_action" in cleaned_cfg:
            self.config_data["long_ok_vod_action"] = normalize_long_ok_vod_action(self.config_data.get("long_ok_vod_action"))
        if "long_up_vod_action" in cleaned_cfg:
            self.config_data["long_up_vod_action"] = normalize_long_vod_action(self.config_data.get("long_up_vod_action"), default="off")
        if "long_down_vod_action" in cleaned_cfg:
            self.config_data["long_down_vod_action"] = normalize_long_vod_action(self.config_data.get("long_down_vod_action"), default="audio")
        self._write_config_file()
        self.apply_skin_settings()
        self.apply_remote_settings()
        if self.root and self.root.current == "settings":
            self.settings_screen.on_pre_enter()
            self.settings_screen.status_lbl.color = C_MINT
            self.settings_screen.status_lbl.text = f"Zaimportowano ustawienia ({source_label})."
        elif hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 4.5
            self.main_screen.subinfo_lbl.color = C_MINT
            self.main_screen.subinfo_lbl.text = f"Zaimportowano ustawienia ({source_label})."
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 4.55)
            new_ip = (self.config_data.get("ip") or "").strip()
            if new_ip and new_ip != old_ip:
                self.main_screen.load_bouquets()

    def open_config_backup_modal(self, host_screen=None):
        host = host_screen or (self.settings_screen if (self.root and self.root.current == "settings") else self.main_screen)
        if host.active_modal:
            try:
                host.active_modal.dismiss()
            except Exception:
                pass
        modal = ConfigBackupModal(
            backup_mgr=self.config_backup_mgr,
            get_config_fn=lambda: dict(self.config_data),
            on_imported_fn=self.apply_imported_config,
            theme=self.theme_manager,
            on_skin_uploaded_fn=self.on_skin_uploaded_via_lan,
        )
        modal.bind(on_dismiss=lambda *a: setattr(host, "active_modal", None))
        host.active_modal = modal
        modal.open()

    def on_skin_uploaded_via_lan(self, slot, dest_or_info, activate):
        if slot == "bundle":
            self.apply_skin_settings()
            msg = f"Wgrano paczkę skórek przez LAN ({dest_or_info})."
        else:
            fname = os.path.basename(str(dest_or_info or ""))
            if activate:
                self.update_config_fields(use_user_skin=True, user_skin_slot=slot)
                self.apply_skin_settings()
                msg = f"Wgrano i aktywowano skórkę {fname} przez LAN."
            else:
                msg = f"Wgrano skórkę {fname} przez LAN."
        if self.root and self.root.current == "settings":
            self.settings_screen.user_skin_field.checked = self.get_use_user_skin()
            self.settings_screen.user_skin_slot_key = self.get_user_skin_slot()
            self.settings_screen._rescan_user_skins()
            self.settings_screen._refresh_user_skin_status_label()
            self.settings_screen.status_lbl.color = C_MINT
            self.settings_screen.status_lbl.text = msg
        elif hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 4.0
            self.main_screen.subinfo_lbl.color = C_MINT
            self.main_screen.subinfo_lbl.text = msg
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 4.05)

    def cycle_skin_quick(self):
        keys = [k for k, _ in SKIN_PRESETS]
        cur = self.get_skin_id()
        nxt = keys[(keys.index(cur) + 1) % len(keys)] if cur in keys else keys[0]
        self.update_config_fields(skin_id=nxt, use_user_skin=False)
        self.apply_skin_settings()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 3.0
            self.main_screen.subinfo_lbl.color = self.theme_manager.color("accent")
            self.main_screen.subinfo_lbl.text = f"Skórka: {self.theme_manager.status_summary()}"
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 3.05)

    def cycle_infobar_quick(self):
        cur_eff = self.theme_manager.effective_infobar_style()
        if cur_eff not in INFOBAR_QUICK_CYCLE:
            cur_eff = "classic"
        nxt = INFOBAR_QUICK_CYCLE[(INFOBAR_QUICK_CYCLE.index(cur_eff) + 1) % len(INFOBAR_QUICK_CYCLE)]
        self.update_config_fields(infobar_style=nxt)
        self.apply_skin_settings()
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._toast_until = time.monotonic() + 3.0
            self.main_screen.subinfo_lbl.color = self.theme_manager.color("accent")
            self.main_screen.subinfo_lbl.text = f"Infobar: {self.theme_manager.infobar_summary()}"
            Clock.schedule_once(self.main_screen._restore_subinfo_color, 3.05)

    def open_settings_at_field(self, field_idx=None):
        if hasattr(self, "settings_screen") and self.settings_screen:
            self.settings_screen._pending_focus_idx = field_idx
        if self.root:
            self.root.current = "settings"

    def open_nas_nfs(self):
        nas_ip = str(self.config_data.get("nas_nfs_ip") or "").strip()
        nas_share = str(self.config_data.get("nas_nfs_share") or "").strip()
        host = self.main_screen if hasattr(self, "main_screen") else None

        def _show_nas_err(title, msg, yes_lbl, no_lbl, on_yes, on_no=None):
            if not host:
                self.open_settings_at_field(SettingsScreen.IDX_NAS_IP)
                return
            if host.active_modal:
                try:
                    host.active_modal.dismiss()
                except Exception:
                    pass
            tm = getattr(self, "theme_manager", None)
            open_on_left = bool(tm and tm.layout("list_side", "right") == "left")
            pos_h = {"x": 0.015, "center_y": 0.5} if open_on_left else {"right": 0.98, "center_y": 0.5}
            w_hint = 0.54 if open_on_left else 0.58
            modal = ConfirmActionModal(
                title=title,
                message=msg,
                yes_label=yes_lbl,
                no_label=no_lbl,
                on_yes=on_yes,
                on_no=on_no,
                theme=tm,
                pos_hint=pos_h,
                size_hint_x=w_hint,
            )
            modal.bind(on_dismiss=lambda *a: setattr(host, "active_modal", None))
            host.active_modal = modal
            modal.open()

        if not nas_ip:
            _show_nas_err(
                "BRAK ADRESU IP NAS (NFS)",
                "Nie wpisano adresu IP serwera NAS w Ustawieniach.\n\nOtworzyć Ustawienia (sekcja SERWER NAS NFS), aby podać IP i ścieżkę udziału?",
                "Ustawienia",
                "Anuluj",
                lambda: self.open_settings_at_field(SettingsScreen.IDX_NAS_IP),
            )
            return

        if not is_valid_ipv4(nas_ip):
            _show_nas_err(
                "NIEPRAWIDŁOWY ADRES IP NAS",
                f"Wpisany adres IP serwera NAS ({nas_ip}) jest nieprawidłowy.\n\nPoprawić konfigurację w Ustawieniach?",
                "Ustawienia",
                "Anuluj",
                lambda: self.open_settings_at_field(SettingsScreen.IDX_NAS_IP),
            )
            return

        if not nas_share:
            _show_nas_err(
                "BRAK ŚCIEŻKI UDZIAŁU NFS",
                f"Wpisano IP serwera NAS ({nas_ip}), ale ścieżka udziału NFS jest pusta.\n\nMożesz otworzyć Ustawienia lub spróbować automatycznie wykryć udziały z serwera NAS.",
                "Wykryj udziały",
                "Ustawienia",
                lambda: self.open_recordings("nas"),
                lambda: self.open_settings_at_field(SettingsScreen.IDX_NAS_SHARE),
            )
            return

        self.open_recordings("nas")

    def open_recordings(self, tab="movies"):
        if hasattr(self, "recordings_screen") and self.recordings_screen:
            self.recordings_screen.open_tab(tab)
            self.root.current = "recordings"

    def save_active_vod_position(self):
        if not hasattr(self, "player_screen") or not self.player_screen.vod_mode:
            return
        mv = self.player_screen.vod_item
        if not mv or not mv.get("filename"):
            return
        pos_ms = self.video_backend.get_position_ms()
        real_dur_ms = self.video_backend.get_duration_ms()
        dur_ms = real_dur_ms or (int(mv.get("dur_sec") or 0) * 1000)
        if real_dur_ms >= 1000 and int(mv.get("dur_sec") or 0) <= 0:
            mv["dur_sec"] = int(real_dur_ms // 1000)
        if (pos_ms > 0 or dur_ms >= 1000) and hasattr(self, "resume_store") and self.resume_store:
            self.resume_store.update(mv["filename"], pos_ms, dur_ms)

    def play_recording_fullscreen(self, movie_item, url, start_pos_ms=0):
        title = clean_epg_text(movie_item.get("title") or "Nagranie", single_line=True)
        vod_badge = str(movie_item.get("media_badge") or "REC").strip().upper() or "REC"
        is_nas_nfs = bool(movie_item.get("is_nas")) or str(url or "").startswith(("e2nfs://", "e2bd://", "e2dvd://"))
        is_def_dir = False if is_nas_nfs else bool(movie_item.get("is_default_dir", vod_badge == "REC"))
        default_src = "NAS NFS" if is_nas_nfs else ("HDD" if is_def_dir else "NAS")
        ch = clean_epg_text(movie_item.get("channel") or default_src, single_line=True)
        dur_sec = int(movie_item.get("dur_sec") or 0)
        if dur_sec <= 0 and hasattr(self, "resume_store") and self.resume_store and hasattr(self.resume_store, "get_duration_ms"):
            stored_dur_ms = self.resume_store.get_duration_ms(movie_item.get("filename"))
            if stored_dur_ms >= 1000:
                dur_sec = int(stored_dur_ms // 1000)
        ib_data = {
            "ch_title": f"{vod_badge}  •  {title}",
            "now_time": "00:00",
            "now_title": f"{ch}  •  {movie_item.get('filesize_readable', '')}".strip(" •"),
            "now_begin": 0,
            "now_dur": dur_sec,
            "next_time": "",
            "next_title": "",
            "next_dur_text": "",
            "picon_path": "",
            "source_tag": "NAS NFS" if is_nas_nfs else ("HDD/NAS" if is_def_dir else "NAS"),
        }
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen._clear_direct_dash_state()
        self.video_backend.set_infobar_hint(self._build_vod_infobar_hint_text())
        self.player_screen.set_vod_session(movie_item, url)
        ok, msg = self.video_backend.play_recording_fullscreen(
            url, title, duration_sec=dur_sec, start_pos_ms=start_pos_ms, infobar_data=ib_data, vod_badge=vod_badge
        )
        if ok and self.video_backend.is_embedded:
            self.root.current = "player"
            self.sync_long_ok_state()
            self.sync_signal_polling()
        else:
            self.player_screen.set_vod_session(None, "")
            if hasattr(self, "recordings_screen"):
                self.recordings_screen.status_lbl.text = msg

    def get_custom_keymap(self):
        return normalize_custom_keymap((self.config_data or {}).get("custom_keymap"))

    def resolve_custom_action(self, group, key_id):
        if not key_id:
            return None
        km = self.get_custom_keymap()
        for aid, kid in km.items():
            if kid == key_id and CUSTOM_ACTION_META.get(aid, {}).get("group") == group:
                return aid
        return None

    def set_android_key_capture(self, enabled):
        if platform == "android" and self._android_activity_cls:
            try:
                self._android_activity_cls.setTvKeyCaptureMode(bool(enabled))
            except Exception:
                pass

    def _is_custom_key_capture_active(self):
        return bool(
            self.root
            and self.root.current == "settings"
            and self.settings_screen.active_modal is not None
            and hasattr(self.settings_screen.active_modal, "is_capturing")
            and self.settings_screen.active_modal.is_capturing()
        )

    def _long_action_short_hint(self, key_sym, act):
        short_map = {
            "hud": "HUD",
            "hud_full": "Pełny HUD",
            "hud_maxi": "Maxi HUD",
            "hud_mini": "Mini HUD",
            "audio": "Audio/Napisy",
            "subs": "Napisy",
            "epg": "EPG",
            "recall": "Recall",
            "bouquets": "Bukiety",
            "pause": "Pauza",
        }
        lbl = short_map.get(act, "")
        return f"[Przytrzymaj {key_sym}] {lbl}" if lbl else ""

    def _build_infobar_hint_text(self):
        rmode = self.get_remote_mode()
        if rmode == "enigma2":
            return "[▲ ▼ / CZERW] Lista   •   [◄ ► / CH±] Kanał   •   [AUDIO / ŻÓŁTY] Audio   •   [EPG] EPG   •   [OK] Pasek"
        if rmode == "custom":
            km = self.get_custom_keymap()
            k_aud = key_id_to_label(km.get("player_audio", ""))
            k_epg = key_id_to_label(km.get("player_epg", ""))
            k_prev = key_id_to_label(km.get("player_zap_prev", ""))
            k_next = key_id_to_label(km.get("player_zap_next", ""))
            k_ib = key_id_to_label(km.get("player_infobar", ""))
            k_list = key_id_to_label(km.get("player_list", ""))
            return f"[{k_aud}] Audio   •   [{k_epg}] EPG   •   [{k_prev}/{k_next}] Kanał   •   [{k_ib}] Pasek   •   [{k_list}] Lista"
        return "[◄ / MENU] Audio & Napisy   •   [►] EPG   •   [▲ ▼] Kanał   •   [OK] Pasek   •   [WSTECZ] Lista"

    def _build_vod_infobar_hint_text(self):
        rmode = self.get_remote_mode()
        long_parts = [
            p for p in (
                self._long_action_short_hint("OK", self.get_long_ok_vod_action()),
                self._long_action_short_hint("▼", self.get_long_down_vod_action()),
                self._long_action_short_hint("▲", self.get_long_up_vod_action()),
            ) if p
        ]
        if rmode == "custom":
            km = self.get_custom_keymap()
            k_sb = key_id_to_label(km.get("vod_seek_back_short", ""))
            k_sf = key_id_to_label(km.get("vod_seek_fwd_short", ""))
            k_aud = key_id_to_label(km.get("vod_audio", ""))
            k_ib = key_id_to_label(km.get("vod_infobar", ""))
            k_ex = key_id_to_label(km.get("vod_exit", ""))
            parts = [f"[{k_sb}/{k_sf}] ±30s", f"[{k_aud}] Audio"] + long_parts + [f"[{k_ib}] Pasek", f"[{k_ex}] Powrót"]
            return "   •   ".join(parts)
        parts = ["[◄ ►] ±30s", "[▲ ▼] ±5min"] + long_parts + ["[OK] Pasek", "[WSTECZ] Powrót"]
        return "   •   ".join(parts)

    def apply_remote_settings(self):
        if platform == "android" and self._android_activity_cls:
            try:
                csv = extract_custom_android_keycodes(self.get_custom_keymap()) if self.get_remote_mode() == "custom" else ""
                self._android_activity_cls.setCustomTvKeys(csv)
            except Exception:
                pass
        if hasattr(self, "main_screen") and self.main_screen:
            self.main_screen.refresh_remote_ui()
        if hasattr(self, "video_backend") and self.video_backend:
            self.video_backend.set_video_engine(self.get_video_engine())
            in_vod = bool(
                self.root and self.root.current == "player"
                and getattr(self, "player_screen", None) and self.player_screen.vod_mode
            )
            self.video_backend.set_infobar_hint(
                self._build_vod_infobar_hint_text() if in_vod else self._build_infobar_hint_text()
            )
            self.video_backend.set_deinterlace_mode(self.get_deinterlace_mode())
            self.video_backend.set_afr_mode(self.get_afr_mode())
            if hasattr(self, "theme_manager") and self.theme_manager:
                self.video_backend.apply_skin_config(self.theme_manager.build_native_skin_json())
        self.sync_long_ok_state()

    def open_epg_from(self, source_screen):
        ch = self.main_screen.playing_item if (source_screen == "player" and self.main_screen.playing_item) else self.main_screen.get_selected_channel()
        if not ch:
            return
        b_ref = ""
        if self.main_screen.bouquets:
            b_ref = self.main_screen.bouquets[self.main_screen.bouquet_idx].get("servicereference", "")
        initial_now = self.main_screen._epg_lookup(self.main_screen.epg_now, ch.get("sref", ""))
        self.epg_screen.open_for_channel(
            channel_item=ch,
            bouquet_items=self.main_screen.items,
            bouquet_ref=b_ref,
            return_screen=source_screen,
            start_mode="single",
            initial_now_ev=initial_now,
        )
        self.root.current = "epg"

    def check_for_updates(self):
        """Uruchamia sprawdzanie aktualizacji z GitHuba w tle."""
        if getattr(self, "_updating", False):
            self._show_update_info("Aktualizacja już w toku...")
            return
        self._updating = True
        self._show_update_info("Sprawdzanie aktualizacji na GitHub...")
        threading.Thread(target=self._check_updates_worker, daemon=True).start()

    def _check_updates_worker(self):
        url = "https://api.github.com/repos/Payti/EnigmaTVApp/releases/latest"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
            with _urlopen_https(req, timeout=12) as r:
                data = json.loads(r.read().decode("utf-8"))
        except Exception as e:
            err_msg = f"Błąd sieci: {e}"
            Clock.schedule_once(lambda dt, m=err_msg: self._finish_update_error(m))
            return

        tag = (data.get("tag_name") or "").lstrip("vV").strip()
        if not tag:
            Clock.schedule_once(lambda dt: self._finish_update_error("Brak tagu wersji w odpowiedzi GitHuba."))
            return

        if version_key(tag) <= version_key(APP_VERSION):
            info_msg = f"Masz już najnowszą wersję (v{APP_VERSION})."
            Clock.schedule_once(lambda dt, m=info_msg: self._finish_update_info(m))
            return

        apk_url = None
        apk_sha256 = ""
        for asset in data.get("assets", []):
            if (asset.get("name") or "").endswith(".apk"):
                apk_url = asset.get("browser_download_url")
                digest = str(asset.get("digest") or "")
                if digest.lower().startswith("sha256:"):
                    apk_sha256 = digest.split(":", 1)[1].strip().lower()
                break

        if not apk_url:
            Clock.schedule_once(lambda dt: self._finish_update_error("Wydanie nie zawiera pliku APK."))
            return
        if not _is_trusted_https_url(apk_url, UPDATE_DOWNLOAD_HOSTS):
            Clock.schedule_once(lambda dt: self._finish_update_error("Nieprawidłowy adres pliku APK w wydaniu."))
            return

        Clock.schedule_once(lambda dt, t=tag, u=apk_url, h=apk_sha256: self._show_update_confirm(t, u, h))

    def _finish_update_error(self, msg):
        self._updating = False
        self._show_update_error(msg)

    def _finish_update_info(self, msg):
        self._updating = False
        self._show_update_info(msg)

    def _show_update_error(self, msg):
        print(f"[UPDATE][ERR] {msg}", flush=True)
        self.main_screen._toast_until = time.monotonic() + 8.0
        self.main_screen.subinfo_lbl.color = C_ERROR
        self.main_screen.subinfo_lbl.text = msg
        Clock.schedule_once(self.main_screen._restore_subinfo_color, 8.05)

    def _show_update_info(self, msg, duration=4.0):
        print(f"[UPDATE][INFO] {msg}", flush=True)
        self.main_screen._toast_until = time.monotonic() + duration
        self.main_screen.subinfo_lbl.color = C_CYAN
        self.main_screen.subinfo_lbl.text = msg
        Clock.schedule_once(self.main_screen._restore_subinfo_color, duration + 0.05)

    def _show_update_confirm(self, new_version, apk_url, apk_sha256=""):
        self._updating = False
        if self.main_screen.active_modal:
            try:
                self.main_screen.active_modal.dismiss()
            except Exception:
                pass
        modal = UpdateConfirmModal(new_version, lambda: self._download_and_install_apk(apk_url, apk_sha256))
        modal.bind(on_dismiss=lambda *a: setattr(self.main_screen, "active_modal", None))
        self.main_screen.active_modal = modal
        modal.open()

    def _get_update_apk_path(self):
        if platform == "android":
            try:
                from jnius import autoclass
                activity = autoclass("org.kivy.android.PythonActivity").mActivity
                files_dir = activity.getFilesDir().getAbsolutePath()
                return os.path.join(files_dir, "updates", "update.apk")
            except Exception:
                pass
        return os.path.join(self.user_data_dir, "updates", "update.apk")

    def _download_and_install_apk(self, url, expected_sha256=""):
        if getattr(self, "_updating", False):
            return
        self._updating = True
        dest = self._get_update_apk_path()
        self._show_update_info("Pobieranie aktualizacji APK...", duration=120.0)
        threading.Thread(target=self._download_apk_worker, args=(url, dest, expected_sha256), daemon=True).start()

    def _download_apk_worker(self, url, dest, expected_sha256=""):
        try:
            if not _is_trusted_https_url(url, UPDATE_DOWNLOAD_HOSTS):
                raise ValueError("Niezaufany adres pobierania")
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            req = urllib.request.Request(url, headers={"User-Agent": "EnigmaTV-Python"})
            sha = hashlib.sha256()
            with _urlopen_https(req, timeout=90) as r, open(dest, "wb") as f:
                if not _is_trusted_https_url(r.geturl(), UPDATE_DOWNLOAD_HOSTS):
                    raise ValueError("Przekierowanie na niezaufany adres")
                total = int(r.headers.get("Content-Length") or 0)
                downloaded = 0
                last_pct = -1
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    sha.update(chunk)
                    downloaded += len(chunk)
                    if total > 0:
                        pct = int(downloaded * 100 / total)
                        if pct >= last_pct + 5 or pct == 100:
                            last_pct = pct
                            Clock.schedule_once(
                                lambda dt, p=pct: self._show_update_info(f"Pobieranie aktualizacji: {p}%", duration=30.0)
                            )
            size_mb = os.path.getsize(dest) / (1024.0 * 1024.0)
            with open(dest, "rb") as f_chk:
                magic = f_chk.read(4)
            print(f"[UPDATE] Pobrano {dest} ({size_mb:.2f} MB), magic={magic!r}", flush=True)
            if magic != b"PK\x03\x04":
                raise ValueError("Pobrany plik nie jest poprawnym archiwum APK")
            if expected_sha256 and sha.hexdigest() != expected_sha256:
                raise ValueError("Suma kontrolna SHA-256 pliku APK nie zgadza się z wydaniem")
        except Exception as e:
            try:
                os.remove(dest)
            except OSError:
                pass
            err_msg = f"Błąd pobierania: {e}"
            Clock.schedule_once(lambda dt, m=err_msg: self._finish_update_error(m))
            return
        Clock.schedule_once(lambda dt, p=dest: self._install_apk(p))

    def _install_apk(self, path):
        self._updating = False
        if platform != "android":
            self._show_update_info(f"Pobrano APK: {path}", duration=6.0)
            return
        try:
            from jnius import autoclass, cast
            PythonActivity = autoclass("org.kivy.android.PythonActivity")
            Intent = autoclass("android.content.Intent")
            Uri = autoclass("android.net.Uri")
            File = autoclass("java.io.File")
            BuildVersion = autoclass("android.os.Build$VERSION")
            FileProvider = autoclass("androidx.core.content.FileProvider")

            activity = PythonActivity.mActivity
            context = cast("android.content.Context", activity)
            pkg = activity.getPackageName()

            print(f"[UPDATE] Start instalacji: {path}, SDK={BuildVersion.SDK_INT}", flush=True)
            if BuildVersion.SDK_INT >= 26:
                pm = activity.getPackageManager()
                can_inst = pm.canRequestPackageInstalls()
                print(f"[UPDATE] canRequestPackageInstalls={can_inst}", flush=True)
                if not can_inst:
                    self.video_backend.hide()
                    Settings = autoclass("android.provider.Settings")
                    perm_intent = Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES)
                    perm_intent.setData(Uri.parse(f"package:{pkg}"))
                    perm_intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
                    activity.startActivity(perm_intent)
                    self._show_update_info("Zezwól na instalację z tego źródła i uruchom aktualizację ponownie.", duration=8.0)
                    return

            self.video_backend.hide()
            apk_file = File(path)
            apk_uri = FileProvider.getUriForFile(context, f"{pkg}.fileprovider", apk_file)
            print(f"[UPDATE] apk_uri={apk_uri.toString()}", flush=True)
            intent = Intent(Intent.ACTION_VIEW)
            intent.setDataAndType(apk_uri, "application/vnd.android.package-archive")
            intent.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            activity.startActivity(intent)
            print("[UPDATE] startActivity(ACTION_VIEW) wywołane", flush=True)
        except Exception as e:
            self._show_update_error(f"Błąd instalacji: {e}")

    def on_pause(self):
        """Aplikacja schodzi w tło (np. HOME): zwolnij strumień, żeby nie grał dalej i nie blokował tunera."""
        self._resume_playback = False
        try:
            self.set_android_key_capture(False)
            self.disable_all_android_long_presses()
            self.stop_signal_polling()
            self.save_active_vod_position()
            if self.video_backend.is_playing:
                if is_e2iplayer_sref(getattr(self.video_backend, "current_sref", "")):
                    active_ip = getattr(self.main_screen, "_active_stream_ip", "") or self.config_data.get("ip", "")
                    notify_e2i_proxy_stop(self.config_data, ip_override=active_ip)
                self.main_screen._cancel_failover_monitor()
                self.main_screen._clear_direct_dash_state()
                self.video_backend.hide()
                self._resume_playback = True
        except Exception as e:
            print(f"[LIFECYCLE] on_pause: {e}", flush=True)
        return True

    def on_resume(self):
        if getattr(self, "_resume_playback", False):
            self._resume_playback = False
            Clock.schedule_once(self._resume_after_pause, 0.4)
        elif self.root and self.root.current == "player":
            self.sync_long_ok_state()

    def _resume_after_pause(self, dt):
        ms = self.main_screen
        cur = self.root.current if self.root else ""
        if cur == "player" and self.player_screen.vod_mode and self.player_screen.vod_item:
            mv = self.player_screen.vod_item
            rec = self.resume_store.get(mv.get("filename")) if self.resume_store else None
            pos_ms = int(rec.get("pos_ms", 0)) if rec else 0
            self.play_recording_fullscreen(mv, self.player_screen.vod_url, start_pos_ms=pos_ms)
        elif cur == "player" and ms.playing_item:
            ms.play_channel_fullscreen(ms.playing_item)
        elif cur == "main":
            ms._on_enter_resume_pig(0)
        elif cur == "epg" and ms.playing_item:
            ms._start_pig_for_item(ms.playing_item, save_last=False)
            Clock.schedule_once(lambda _dt: self.epg_screen._sync_pig(), 0.3)

    def on_stop(self):
        self.set_android_key_capture(False)
        self.disable_all_android_long_presses()
        self.stop_signal_polling()
        self.save_active_vod_position()
        if is_e2iplayer_sref(getattr(self.video_backend, "current_sref", "")):
            active_ip = getattr(self.main_screen, "_active_stream_ip", "") or self.config_data.get("ip", "")
            notify_e2i_proxy_stop(self.config_data, ip_override=active_ip)
        self.video_backend.stop()
        self.picon_manager.shutdown()
        if hasattr(self, "zzpicon_manager") and self.zzpicon_manager:
            self.zzpicon_manager.shutdown()
        if hasattr(self, "bigpicon_manager") and self.bigpicon_manager:
            self.bigpicon_manager.shutdown()

    def _poll_tv_keys(self, dt):
        if not self._android_activity_cls:
            return
        while True:
            kc = self._android_activity_cls.pollTvKey()
            if kc < 0:
                break
            self._dispatch_android_keycode(kc)
        if self._awaiting_e2i_audio_pick:
            chosen_idx = self.video_backend.poll_custom_audio_choice()
            if chosen_idx >= 0:
                self._awaiting_e2i_audio_pick = False
                self.main_screen.apply_e2i_audio_variant_idx(chosen_idx, return_to_player=True)

    def _dispatch_android_keycode(self, kc):
        if self._is_custom_key_capture_active():
            self.settings_screen.active_modal.on_captured_key(android_kc_to_key_id(kc))
            return
        if kc == TV_KEY_LONG_OK:
            if self.root and self.root.current == "player":
                self.player_screen.handle_long_ok()
            return
        if kc == TV_KEY_LONG_UP:
            if self.root and self.root.current == "player":
                self.player_screen.handle_long_up()
            return
        if kc == TV_KEY_LONG_DOWN:
            if self.root and self.root.current == "player":
                self.player_screen.handle_long_down()
            return

        key_id = android_kc_to_key_id(kc)
        codepoint = ""
        nkey = None
        if kc == 19:
            nkey = 273
        elif kc == 20:
            nkey = 274
        elif kc == 21:
            nkey = 276
        elif kc == 22:
            nkey = 275
        elif kc in (23, 66, 160):
            nkey = 13
        elif kc == 4:
            nkey = 27
        elif kc == 82:
            nkey = ord("m")
        elif kc == 166:
            nkey = 280
        elif kc == 167:
            nkey = 281
        elif kc == 172:
            nkey = ord("e")
        elif kc == 165:
            if self.root.current == "epg":
                nkey = ord("1")
            elif self.root.current == "player":
                nkey = ord("i")
            else:
                nkey = ord("e")
        elif kc == 183:
            nkey = ord("1") if self.root.current == "epg" else ord("r")
        elif kc == 184:
            nkey = ord("2") if self.root.current == "epg" else ord("g")
        elif kc == 185:
            nkey = ord("3") if self.root.current == "epg" else ord("y")
        elif kc == 186:
            nkey = ord("4") if self.root.current == "epg" else ord("b")
        elif kc == 222:
            nkey = ord("a")
        elif kc == 175:
            nkey = ord("s")
        elif kc in (85, 126, 127):
            nkey = 32
        elif kc == 86:
            nkey = 27
        elif kc == 89:
            nkey = 276
        elif kc == 90:
            nkey = 275
        elif kc == 67:
            nkey = 8
        elif 7 <= kc <= 16:
            if self.root.current == "epg":
                # Na ekranie EPG kody "1"-"4" oznaczają kolorowe przyciski; cyfry pilota nie mogą ich udawać
                nkey = -int(kc)
            else:
                nkey = 48 + (kc - 7)
                codepoint = str(kc - 7)
        elif key_id:
            nkey = -int(kc)

        if nkey is not None:
            handled = self._route_key(nkey, codepoint, key_id=key_id)
            if not handled and nkey == 27 and platform == "android":
                self.stop()

    def exit_application(self):
        try:
            self.set_android_key_capture(False)
            self.disable_all_android_long_presses()
            self.stop_signal_polling()
            self.save_active_vod_position()
            if is_e2iplayer_sref(getattr(self.video_backend, "current_sref", "")):
                active_ip = getattr(self.main_screen, "_active_stream_ip", "") or self.config_data.get("ip", "")
                notify_e2i_proxy_stop(self.config_data, ip_override=active_ip)
        except Exception:
            pass
        try:
            self.picon_manager.shutdown()
        except Exception:
            pass
        try:
            if hasattr(self, "zzpicon_manager") and self.zzpicon_manager:
                self.zzpicon_manager.shutdown()
            if hasattr(self, "bigpicon_manager") and self.bigpicon_manager:
                self.bigpicon_manager.shutdown()
        except Exception:
            pass
        if platform == "android" and hasattr(self.video_backend, "finish_app"):
            self.video_backend.finish_app()
        else:
            self.video_backend.stop()
            self.stop()

    def _can_double_back_exit(self):
        cur = self.root.current
        if cur == "main":
            return (not self.main_screen.active_modal) and (not self.main_screen._lbtn_focus)
        if cur == "settings":
            return (
                (not self.settings_screen.active_modal)
                and (self.settings_screen.zone == "fields")
                and (not self.settings_screen._has_saved_ip())
            )
        return False

    def _route_key(self, nkey, codepoint="", key_id=None):
        if nkey == 27 and self._can_double_back_exit():
            now = time.monotonic()
            if now - self._last_back_ts <= 1.8:
                self.exit_application()
                return True
            self._last_back_ts = now
        else:
            self._last_back_ts = 0.0

        cur = self.root.current
        if cur == "settings":
            return self.settings_screen.handle_dpad(nkey, codepoint)
        if cur == "main":
            return self.main_screen.handle_dpad(nkey, key_id=key_id)
        if cur == "player":
            return self.player_screen.handle_dpad(nkey, key_id=key_id)
        if cur == "epg":
            return self.epg_screen.handle_dpad(nkey)
        if cur == "recordings":
            return self.recordings_screen.handle_dpad(nkey)
        return False

    def on_keyboard(self, window, key, scancode, codepoint, modifier):
        nkey = normalize_remote_key(key, scancode)
        if self._is_custom_key_capture_active():
            return self.settings_screen.active_modal.on_captured_key(kivy_key_to_key_id(nkey))
        return self._route_key(nkey, codepoint or "", key_id=kivy_key_to_key_id(nkey))

    @staticmethod
    def _migrate_long_vod_defaults(data):
        """Jednorazowa migracja starego układu NAS/VOD (v3.4a: Long-OK=Audio) na zbieżny z TV (Long-OK=HUD, Long-DÓŁ=Audio)."""
        if not isinstance(data, dict):
            return False
        if data.get("long_ok_vod_action") == "audio" and "long_down_vod_action" not in data:
            data["long_ok_vod_action"] = "hud"
            data["long_down_vod_action"] = "audio"
            data.setdefault("long_up_vod_action", "off")
            return True
        return False

    def load_enigma_config(self):
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                migrated = False
                if data.get("picon_dir") == "/usr/share/enigma/picons":
                    data["picon_dir"] = DEFAULT_PICON_DIR
                    migrated = True
                if self._migrate_long_vod_defaults(data):
                    migrated = True
                if migrated:
                    try:
                        tmp_path = self.config_path + ".tmp"
                        with open(tmp_path, "w", encoding="utf-8") as wf:
                            json.dump(data, wf)
                        os.replace(tmp_path, self.config_path)
                    except Exception:
                        pass
                return data
            except Exception:
                pass
        return {}

    def _write_config_file(self):
        os.makedirs(self.user_data_dir, exist_ok=True)
        # Zapis przez plik tymczasowy: przerwanie w trakcie nie zostawia uciętej konfiguracji
        tmp_path = self.config_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(self.config_data, f)
        os.replace(tmp_path, self.config_path)

    def update_config_fields(self, **kwargs):
        self.config_data.update(kwargs)
        self._write_config_file()

    def save_config(self, ip, web_port, stream_port, picon_dir, zzpicon_dir=None, bigpicon_dir=None, video_engine=None, pig_mode=None,
                    deinterlace_mode=None, auto_refresh_rate=None, afr_mode=None,
                    skin_id=None, infobar_style=None, infobar_picon_mode=None, infobar_timeout=None,
                    hud_style=None, hud_mode=None, use_user_skin=None, user_skin_slot=None,
                    zap_before_stream=None, autostart_last_channel=None,
                    quick_zap_minibar=None, long_ok_action=None, long_up_action=None, long_down_action=None,
                    long_ok_vod_action=None, long_up_vod_action=None, long_down_vod_action=None,
                    username="", password="", stream_auth=False, e2i_proxy_port=DEFAULT_E2I_PROXY_PORT,
                    backup_ip="", backup_web_port="80", backup_stream_port="8001",
                    backup_username="", backup_password="", backup_stream_auth=False,
                    nas_nfs_ip=None, nas_nfs_share=None, nas_nfs_port=None, nas_nfs_uid=None, nas_nfs_gid=None,
                    remote_mode=None, custom_keymap=None):
        self.config_data.update({
            "ip": ip,
            "web_port": web_port,
            "stream_port": stream_port,
            "username": username,
            "password": password,
            "stream_auth": bool(stream_auth),
            "backup_ip": (backup_ip or "").strip(),
            "backup_web_port": (backup_web_port or "").strip() or "80",
            "backup_stream_port": (backup_stream_port or "").strip() or "8001",
            "backup_username": (backup_username or "").strip(),
            "backup_password": backup_password or "",
            "backup_stream_auth": bool(backup_stream_auth),
            "picon_dir": picon_dir,
            "e2i_proxy_port": str(e2i_proxy_port),
        })
        if nas_nfs_ip is not None:
            self.config_data["nas_nfs_ip"] = (nas_nfs_ip or "").strip()
        if nas_nfs_share is not None:
            self.config_data["nas_nfs_share"] = (nas_nfs_share or "").strip()
        if nas_nfs_port is not None:
            self.config_data["nas_nfs_port"] = (str(nas_nfs_port or "").strip()) or DEFAULT_NAS_NFS_PORT
        if nas_nfs_uid is not None:
            self.config_data["nas_nfs_uid"] = (str(nas_nfs_uid).strip() if str(nas_nfs_uid).strip() != "" else DEFAULT_NAS_NFS_UID)
        if nas_nfs_gid is not None:
            self.config_data["nas_nfs_gid"] = (str(nas_nfs_gid).strip() if str(nas_nfs_gid).strip() != "" else DEFAULT_NAS_NFS_GID)
        if zzpicon_dir is not None:
            self.config_data["zzpicon_dir"] = (zzpicon_dir or "").strip() or DEFAULT_ZZPICON_DIR
        elif "zzpicon_dir" not in self.config_data:
            self.config_data["zzpicon_dir"] = DEFAULT_ZZPICON_DIR
        if bigpicon_dir is not None:
            self.config_data["bigpicon_dir"] = (bigpicon_dir or "").strip() or DEFAULT_BIGPICON_DIR
        elif "bigpicon_dir" not in self.config_data:
            self.config_data["bigpicon_dir"] = DEFAULT_BIGPICON_DIR
        if video_engine is not None:
            self.config_data["video_engine"] = normalize_video_engine(video_engine)
        elif "video_engine" not in self.config_data:
            self.config_data["video_engine"] = "vlc"
        if pig_mode is not None:
            self.config_data["pig_mode"] = pig_mode
        elif "pig_mode" not in self.config_data:
            self.config_data["pig_mode"] = "follow"
        if deinterlace_mode is not None:
            self.config_data["deinterlace_mode"] = normalize_deinterlace_mode(deinterlace_mode)
        elif "deinterlace_mode" not in self.config_data:
            self.config_data["deinterlace_mode"] = "off"
        if afr_mode is not None:
            norm_afr = normalize_afr_mode(afr_mode)
            self.config_data["afr_mode"] = norm_afr
            self.config_data["auto_refresh_rate"] = (norm_afr != "off")
        elif auto_refresh_rate is not None:
            self.config_data["afr_mode"] = "auto" if bool(auto_refresh_rate) else "off"
            self.config_data["auto_refresh_rate"] = bool(auto_refresh_rate)
        elif "afr_mode" not in self.config_data:
            self.config_data["afr_mode"] = "auto" if bool(self.config_data.get("auto_refresh_rate", True)) else "off"
            self.config_data["auto_refresh_rate"] = (self.config_data["afr_mode"] != "off")
        if skin_id is not None:
            self.config_data["skin_id"] = normalize_skin_id(skin_id)
        elif "skin_id" not in self.config_data:
            self.config_data["skin_id"] = "classic_e2"
        if infobar_style is not None:
            self.config_data["infobar_style"] = normalize_infobar_style(infobar_style)
        elif "infobar_style" not in self.config_data:
            self.config_data["infobar_style"] = "auto"
        if infobar_picon_mode is not None:
            self.config_data["infobar_picon_mode"] = normalize_infobar_picon_mode(infobar_picon_mode)
        elif "infobar_picon_mode" not in self.config_data:
            self.config_data["infobar_picon_mode"] = "picon"
        if infobar_timeout is not None:
            self.config_data["infobar_timeout"] = normalize_infobar_timeout(infobar_timeout)
        elif "infobar_timeout" not in self.config_data:
            self.config_data["infobar_timeout"] = "default"
        if hud_style is not None:
            self.config_data["hud_style"] = normalize_hud_style(hud_style)
        elif "hud_style" not in self.config_data:
            self.config_data["hud_style"] = "full"
        if hud_mode is not None:
            self.config_data["hud_mode"] = normalize_hud_mode(hud_mode)
        elif "hud_mode" not in self.config_data:
            self.config_data["hud_mode"] = "off"
        if use_user_skin is not None:
            self.config_data["use_user_skin"] = bool(use_user_skin)
        elif "use_user_skin" not in self.config_data:
            self.config_data["use_user_skin"] = True
        if user_skin_slot is not None:
            self.config_data["user_skin_slot"] = normalize_user_skin_slot(user_skin_slot)
        elif "user_skin_slot" not in self.config_data:
            self.config_data["user_skin_slot"] = "default"
        if zap_before_stream is not None:
            self.config_data["zap_before_stream"] = bool(zap_before_stream)
        elif "zap_before_stream" not in self.config_data:
            self.config_data["zap_before_stream"] = False
        if autostart_last_channel is not None:
            self.config_data["autostart_last_channel"] = bool(autostart_last_channel)
        elif "autostart_last_channel" not in self.config_data:
            self.config_data["autostart_last_channel"] = False
        if quick_zap_minibar is not None:
            self.config_data["quick_zap_minibar"] = bool(quick_zap_minibar)
        elif "quick_zap_minibar" not in self.config_data:
            self.config_data["quick_zap_minibar"] = True
        if long_ok_action is not None:
            self.config_data["long_ok_action"] = normalize_long_ok_action(long_ok_action)
        elif "long_ok_action" not in self.config_data:
            self.config_data["long_ok_action"] = "hud"
        if long_up_action is not None:
            self.config_data["long_up_action"] = normalize_long_tv_action(long_up_action, default="off")
        elif "long_up_action" not in self.config_data:
            self.config_data["long_up_action"] = "off"
        if long_down_action is not None:
            self.config_data["long_down_action"] = normalize_long_tv_action(long_down_action, default="audio")
        elif "long_down_action" not in self.config_data:
            self.config_data["long_down_action"] = "audio"
        if long_ok_vod_action is not None:
            self.config_data["long_ok_vod_action"] = normalize_long_ok_vod_action(long_ok_vod_action)
        elif "long_ok_vod_action" not in self.config_data:
            self.config_data["long_ok_vod_action"] = "hud"
        if long_up_vod_action is not None:
            self.config_data["long_up_vod_action"] = normalize_long_vod_action(long_up_vod_action, default="off")
        elif "long_up_vod_action" not in self.config_data:
            self.config_data["long_up_vod_action"] = "off"
        if long_down_vod_action is not None:
            self.config_data["long_down_vod_action"] = normalize_long_vod_action(long_down_vod_action, default="audio")
        elif "long_down_vod_action" not in self.config_data:
            self.config_data["long_down_vod_action"] = "audio"
        if remote_mode is not None:
            self.config_data["remote_mode"] = remote_mode
        elif "remote_mode" not in self.config_data:
            self.config_data["remote_mode"] = "android"
        km_base = "enigma2" if self.config_data.get("remote_mode") == "enigma2" else "android"
        if custom_keymap is not None:
            self.config_data["custom_keymap"] = normalize_custom_keymap(custom_keymap, base_preset=km_base)
        elif "custom_keymap" not in self.config_data:
            self.config_data["custom_keymap"] = dict(
                DEFAULT_CUSTOM_KEYMAP_ENIGMA2 if km_base == "enigma2" else DEFAULT_CUSTOM_KEYMAP_ANDROID
            )
        self._write_config_file()


if __name__ == "__main__":
    EnigmaTVApp().run()
