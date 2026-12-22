# -*- coding: utf-8 -*-
"""
Enigma2 TV v3.5 — Przeglądarka nagrań (HDD/NAS), Blu-ray ISO/BDMV (NFSv3) i Menedżer Timerów.

Obsługiwane endpointy OpenWebif:
  - /api/movielist, /api/getlocations, /api/moviedelete
  - /api/about (wolne miejsce na dysku HDD/NAS)
  - /api/timerlist, /api/timeradd, /api/timeraddbyeventid,
    /api/timertogglestatus, /api/timerdelete, /api/timercleanup

Optymalizacja 60 FPS na Android TV:
  - Stała pula lekkich wierszy (zero tworzenia widgetów podczas przewijania)
  - Pełna integracja z ThemeManager (Warstwa 1: kolory, zaokrąglenia, overscan, czcionki)
  - Atomowy zapis postępu oglądania nagrań (recordings_resume.json)
"""

import datetime
import json
import os
import re
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.screenmanager import Screen
from kivy.uix.widget import Widget
from kivy.utils import escape_markup, platform

from theme_manager import ThemeManager

PL_MONTHS_SHORT = ["", "sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"]


def _fmt_duration_hms(sec):
    try:
        s = max(0, int(sec or 0))
    except Exception:
        return ""
    h = s // 3600
    m = (s % 3600) // 60
    rem = s % 60
    if h > 0:
        return f"{h:d}:{m:02d}:{rem:02d}"
    return f"{m:02d}:{rem:02d}"


def _fmt_filesize(num_bytes):
    try:
        b = float(num_bytes or 0)
    except Exception:
        return ""
    if b <= 0:
        return ""
    if b >= 1024.0 ** 3:
        return f"{b / (1024.0 ** 3):.2f} GB"
    if b >= 1024.0 ** 2:
        return f"{b / (1024.0 ** 2):.0f} MB"
    if b >= 1024.0:
        return f"{b / 1024.0:.0f} KB"
    return f"{int(b)} B"


_XVID_RE = re.compile(r"(?:^|[^a-z0-9])xvid(?:$|[^a-z0-9])", re.IGNORECASE)
_DIVX_RE = re.compile(r"(?:^|[^a-z0-9])divx(?:$|[^a-z0-9])", re.IGNORECASE)


def _norm_dir_path(path):
    """Normalizuje ścieżkę katalogu Enigma2 (/hdd/movie <-> /media/hdd/movie) do porównań."""
    p = str(path or "").strip().replace("\\", "/")
    while "//" in p:
        p = p.replace("//", "/")
    p = p.rstrip("/")
    if p == "/hdd" or p.startswith("/hdd/"):
        p = "/media" + p
    return p


def _is_default_movie_location(filepath, current_dir, default_dir):
    """Zwraca True, jeśli plik znajduje się w domyślnej ścieżce nagrań dekodera (np. /media/hdd/movie/)."""
    def_norm = _norm_dir_path(default_dir or "/media/hdd/movie")
    if not def_norm:
        def_norm = "/media/hdd/movie"
    f_dir = _norm_dir_path(os.path.dirname(filepath or "")) if filepath else ""
    c_dir = _norm_dir_path(current_dir or "")
    for cand in (f_dir, c_dir):
        if not cand:
            continue
        if cand == def_norm or cand.startswith(def_norm + "/"):
            return True
    return False


NAS_VIDEO_EXTS = (
    ".mkv", ".mp4", ".m4v", ".avi", ".ts", ".m2ts",
    ".mov", ".webm", ".mpg", ".mpeg", ".vob", ".flv", ".wmv",
)


def _is_valid_ipv4_simple(ip_str):
    parts = (ip_str or "").strip().split(".")
    return len(parts) == 4 and all(p.isascii() and p.isdigit() and 0 <= int(p) <= 255 for p in parts)


def _infer_media_badge(filename, is_default_dir=True):
    """Zwraca etykietę typu pliku: REC dla nagrań .ts w domyślnym katalogu, a dla plików z NAS np. MKV/XVID/TS/MP4."""
    base = os.path.basename(str(filename or "").strip())
    ext = os.path.splitext(base)[1].lstrip(".").upper()
    if is_default_dir and ext in ("TS", "M2TS", ""):
        return "REC"
    if _XVID_RE.search(base) and ext in ("AVI", "MKV", "MP4", "DIVX", ""):
        return "XVID"
    if _DIVX_RE.search(base) and ext in ("AVI", "DIVX", ""):
        return "DIVX"
    if ext:
        return ext[:6]
    return "REC" if is_default_dir else "FILE"


def _parse_openwebif_length_sec(length_str, is_default_ts=True, filesize=0):
    """Konwertuje pole 'length' z /api/movielist na sekundy, odfiltrowując fałszywe '0:59' z OpenWebif dla NAS/MKV."""
    if not length_str:
        return 0
    s = str(length_str).strip()
    if not s or s in ("?:??", "??:??", "0:00", "00:00", "0:00:00", "-1:59", "-0:01"):
        return 0
    # OpenWebif dla plików bez metadanych .ap (MKV/AVI/NAS) liczy czas z wartości -1 -> '0:59' / '00:59'
    if s in ("0:59", "00:59", "0:00:59"):
        if (not is_default_ts) or int(filesize or 0) >= 50 * 1024 * 1024:
            return 0
    if ":" in s:
        parts = s.split(":")
        try:
            nums = [int(p.strip()) for p in parts]
            if any(n < 0 for n in nums):
                return 0
            if len(nums) == 3:
                return nums[0] * 3600 + nums[1] * 60 + nums[2]
            if len(nums) == 2:
                return nums[0] * 60 + nums[1]
        except Exception:
            return 0
    digits = "".join(c for c in s if c.isdigit())
    if digits:
        val = int(digits)
        return val * 60 if "min" in s.lower() else val
    return 0


def _fmt_ts_short(ts):
    if not ts:
        return ""
    try:
        dt = datetime.datetime.fromtimestamp(int(ts))
        return f"{dt.day} {PL_MONTHS_SHORT[dt.month]} {dt.strftime('%H:%M')}"
    except Exception:
        return ""


def _fmt_ts_hm(ts):
    if not ts:
        return "--:--"
    try:
        return datetime.datetime.fromtimestamp(int(ts)).strftime("%H:%M")
    except Exception:
        return "--:--"


def _make_lbl(text="", font_size=14, color=(0.95, 0.96, 0.98, 1), halign="left",
              valign="middle", bold=False, markup=False, shorten=True, **kwargs):
    lbl = Label(
        text=text, font_size=sp(font_size), color=color, halign=halign, valign=valign,
        bold=bold, markup=markup, shorten=shorten, shorten_from="right", **kwargs
    )
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
    return lbl


class _ThemedBox(BoxLayout):
    """Lekki kontener z tłem RoundedRectangle + cienka ramka (zero shaderów)."""
    def __init__(self, bg=(0.025, 0.03, 0.042, 0.96), border=(0.28, 0.31, 0.36, 0.75),
                 radius=10.0, lw=1.0, **kwargs):
        super().__init__(**kwargs)
        self._r = dp(radius)
        fl = float(lw) <= 0.05
        with self.canvas.before:
            self._bg_col = Color(*bg)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0, 0, 0, 0) if fl else Color(*border)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=0.01 if fl else lw)
        self.bind(pos=self._redraw, size=self._redraw)

    def apply_style(self, bg=None, border=None, radius=None, lw=None, grad_tex=None):
        if bg is not None:
            self._bg_col.rgba = (1, 1, 1, 1) if grad_tex is not None else bg
        if grad_tex is not None:
            self._bg_rect.texture = grad_tex
        else:
            self._bg_rect.texture = None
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
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)


class _SimpleBar(Widget):
    """Lekki pasek postępu rysowany dwoma prostokątami na Canvas."""
    def __init__(self, fill_color=(0.40, 0.78, 0.96, 1), **kwargs):
        super().__init__(**kwargs)
        self._progress = 0.0
        self._visible = False
        with self.canvas:
            self._bg_col = Color(0.14, 0.17, 0.22, 0.85)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(2)])
            self._fg_col = Color(*fill_color)
            self._fg_rect = RoundedRectangle(pos=self.pos, size=(0, self.height), radius=[dp(2)])
        self.bind(pos=self._redraw, size=self._redraw)

    def set_color(self, color):
        self._fg_col.rgba = color

    def set_progress(self, frac, visible=True):
        self._visible = bool(visible)
        self._progress = max(0.0, min(1.0, float(frac or 0.0)))
        self._redraw()

    def _redraw(self, *args):
        if not self._visible:
            self._bg_col.a = 0.0
            self._fg_col.a = 0.0
            return
        self._bg_col.a = 0.85
        self._fg_col.a = 1.0
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._fg_rect.pos = self.pos
        self._fg_rect.size = (self.width * self._progress, self.height)


class _ActionBtn(ButtonBehavior, BoxLayout):
    """Przycisk pilota Android TV z fokusem i obsługą ThemeManager."""
    def __init__(self, text, accent=(0.40, 0.78, 0.96, 1), font_size=13.5, **kwargs):
        super().__init__(padding=(dp(10), dp(4)), **kwargs)
        self._accent = accent
        self._focused = False
        self._danger = False
        self._frameless = False
        self._r = dp(7)
        with self.canvas.before:
            self._bg_col = Color(0.07, 0.085, 0.12, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0.32, 0.36, 0.42, 0.70)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=1.0)
            self._acc_col = Color(*accent)
            self._acc_rect = Rectangle(pos=self.pos, size=(0, 0))
        self.bind(pos=self._redraw, size=self._redraw)
        self.lbl = _make_lbl(text, font_size=font_size, halign="center", bold=True, shorten=False)
        self.add_widget(self.lbl)

    def set_focus(self, focused, danger=False, focus_bg=(0.12, 0.34, 0.54, 0.98),
                  idle_bg=(0.07, 0.085, 0.12, 0.95), accent=None, frameless=None):
        self._focused = bool(focused)
        self._danger = bool(danger)
        if frameless is not None:
            self._frameless = bool(frameless)
            self._r = dp(2.5 if self._frameless else 7)
            self._bg_rect.radius = [self._r]
        if accent is not None:
            self._accent = accent
        if focused:
            self._bg_col.rgba = (0.56, 0.13, 0.15, 0.85 if self._frameless else 0.98) if danger else focus_bg
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else ((0.95, 0.35, 0.35, 1) if danger else self._accent)
            self._bd_line.width = 0.01 if self._frameless else 2.0
            self._acc_col.rgba = (0.95, 0.35, 0.35, 1) if danger else self._accent
            self.lbl.color = (1, 1, 1, 1)
        else:
            self._bg_col.rgba = idle_bg
            self._bd_col.rgba = (0, 0, 0, 0) if self._frameless else (0.30, 0.34, 0.42, 0.65)
            self._bd_line.width = 0.01 if self._frameless else 1.0
            self._acc_col.rgba = (0, 0, 0, 0) if self._frameless else self._accent
            self.lbl.color = (0.94, 0.96, 0.98, 1)
        self._redraw()

    def _redraw(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)
        self._acc_rect.pos = (self.x + dp(3), self.y + dp(5))
        self._acc_rect.size = (dp(2.5), max(0, self.height - dp(10)))


# =============================================================================
# MAGAZYN POZYCJI WZNOWIENIA NAGRAŃ (recordings_resume.json)
# =============================================================================
class ResumeStore:
    """Atomowo zapisuje postęp oglądania nagrań (klucz: ścieżka pliku na dekoderze)."""
    MAX_ENTRIES = 200

    def __init__(self, user_data_dir):
        self.path = os.path.join(user_data_dir or ".", "recordings_resume.json")
        self._data = {}
        self._load()

    def _load(self):
        if not os.path.isfile(self.path):
            self._data = {}
            return
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                self._data = raw
        except Exception:
            self._data = {}

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
            if len(self._data) > self.MAX_ENTRIES:
                items = sorted(self._data.items(), key=lambda kv: kv[1].get("updated_at", 0), reverse=True)
                self._data = dict(items[:self.MAX_ENTRIES])
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._data, f, ensure_ascii=False)
            os.replace(tmp, self.path)
        except Exception:
            pass

    def get(self, key):
        if not key:
            return None
        rec = self._data.get(key)
        if isinstance(rec, dict) and int(rec.get("pos_ms", 0)) >= 15000:
            return rec
        return None

    def get_duration_ms(self, key):
        if not key:
            return 0
        rec = self._data.get(key)
        if isinstance(rec, dict):
            try:
                return max(0, int(rec.get("dur_ms", 0) or 0))
            except Exception:
                return 0
        return 0

    def update(self, key, pos_ms, dur_ms=0):
        if not key:
            return
        pos_ms = max(0, int(pos_ms or 0))
        dur_ms = max(0, int(dur_ms or 0))
        prev_dur = self.get_duration_ms(key)
        eff_dur = dur_ms if dur_ms > 0 else prev_dur
        reset_pos = (pos_ms < 15000) or (eff_dur > 0 and (float(pos_ms) / float(eff_dur)) >= 0.95)
        if reset_pos:
            if eff_dur >= 1000:
                self._data[key] = {
                    "pos_ms": 0,
                    "dur_ms": eff_dur,
                    "updated_at": int(time.time()),
                }
                self._save()
            elif key in self._data:
                del self._data[key]
                self._save()
            return
        self._data[key] = {
            "pos_ms": pos_ms,
            "dur_ms": eff_dur,
            "updated_at": int(time.time()),
        }
        self._save()

    def clear(self, key):
        if key and key in self._data:
            del self._data[key]
            self._save()


# =============================================================================
# OKNA MODALNE: POTWIERDZENIE / WZNOWIENIE / PLANOWANIE TIMERA
# =============================================================================
class ConfirmActionModal(ModalView):
    """Uniwersalne okno dialogowe z 2 przyciskami dla pilota Android TV."""
    def __init__(self, title, message, yes_label="Tak", no_label="Anuluj",
                 on_yes=None, on_no=None, danger=False, theme=None,
                 pos_hint=None, size_hint_x=0.56, **kwargs):
        super().__init__(
            size_hint=(size_hint_x, None),
            height=dp(265),
            pos_hint=pos_hint if pos_hint is not None else {"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.68),
            **kwargs,
        )
        self.on_yes = on_yes
        self.on_no = on_no
        self.danger = bool(danger)
        self.sel_idx = 0
        self.theme = theme

        acc = (0.95, 0.35, 0.35, 1) if danger else (theme.color("accent") if theme else (0.40, 0.78, 0.96, 1))
        bg = theme.color("bg_card") if theme else (0.032, 0.038, 0.055, 0.99)
        rad = theme.metric("radius_panel", 12.0) if theme else 12.0

        is_fl = bool(theme and theme.is_frameless())
        frame = _ThemedBox(bg=(0.045, 0.065, 0.105, 0.92) if is_fl else bg, border=(0, 0, 0, 0) if is_fl else acc, radius=rad, lw=0.0 if is_fl else 1.6,
                           orientation="vertical", padding=(dp(22), dp(18)), spacing=dp(10))
        frame.add_widget(_make_lbl(title, 17, acc, halign="center", bold=True,
                                   size_hint_y=None, height=dp(28), shorten=False))
        frame.add_widget(_make_lbl(message, 14.5, (0.95, 0.96, 0.98, 1), halign="center",
                                   valign="middle", shorten=False, size_hint_y=1))

        row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(16), padding=(dp(20), 0))
        self.btn_yes = _ActionBtn(yes_label, accent=acc, font_size=14)
        self.btn_yes.bind(on_release=lambda *a: self._do_yes())
        self.btn_no = _ActionBtn(no_label, accent=(0.48, 0.52, 0.58, 1), font_size=14)
        self.btn_no.bind(on_release=lambda *a: self._do_no())
        row.add_widget(self.btn_yes)
        row.add_widget(self.btn_no)
        frame.add_widget(row)

        frame.add_widget(_make_lbl(
            "Lewo/Prawo wybór  •  OK zatwierdź  •  WSTECZ zamknij",
            11.5, (0.55, 0.60, 0.68, 1), halign="center", size_hint_y=None, height=dp(18), shorten=False,
        ))
        self.add_widget(frame)
        self._refresh()

    def _refresh(self):
        foc_bg = self.theme.color("bg_focus") if self.theme else (0.12, 0.34, 0.54, 0.98)
        idle_bg = self.theme.color("bg_button") if self.theme else (0.07, 0.085, 0.12, 0.95)
        is_fl = bool(self.theme and self.theme.is_frameless())
        self.btn_yes.set_focus(self.sel_idx == 0, danger=self.danger, focus_bg=foc_bg, idle_bg=idle_bg, frameless=is_fl)
        self.btn_no.set_focus(self.sel_idx == 1, danger=False, focus_bg=foc_bg, idle_bg=idle_bg, frameless=is_fl)

    def _do_yes(self):
        self.dismiss()
        if self.on_yes:
            self.on_yes()

    def _do_no(self):
        self.dismiss()
        if self.on_no:
            self.on_no()

    def handle_key(self, key):
        if key in (275, 276):
            self.sel_idx = 1 - self.sel_idx
            self._refresh()
            return True
        if key in (13, 271, 23):
            if self.sel_idx == 0:
                self._do_yes()
            else:
                self._do_no()
            return True
        if key == 27:
            self.dismiss()
            return True
        return True


class TimerAddModal(ModalView):
    """Planowanie timera z EPG: REC/ZAP, margines przed/po oraz wybór katalogu docelowego."""
    MARGIN_BEFORE_OPTS = [0, 2, 5, 10, 15]
    MARGIN_AFTER_OPTS = [0, 5, 10, 15, 30]

    def __init__(self, channel_name, sref, event, profiles, make_req_fn, clean_text_fn,
                 on_done=None, locations=None, theme=None, **kwargs):
        super().__init__(
            size_hint=(0.64, None),
            height=dp(420),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.72),
            **kwargs,
        )
        self.channel_name = clean_text_fn(channel_name or "", single_line=True)
        self.sref = sref or ""
        self.event = event or {}
        self.profiles = list(profiles or [])
        self.make_req_fn = make_req_fn
        self.clean_text_fn = clean_text_fn
        self.on_done = on_done
        self.theme = theme

        self.justplay = 0  # 0 = REC, 1 = ZAP
        self.before_idx = 2  # 5 min
        self.after_idx = 2   # 10 min
        self.locations = list(locations) if locations else ["/hdd/movie/"]
        self.loc_idx = 0
        self.sel_row = 0     # 0=typ, 1=przed, 2=po, 3=katalog, 4=ZAPISZ, 5=ANULUJ
        self._submitting = False

        acc = theme.color("accent") if theme else (0.40, 0.78, 0.96, 1)
        acc2 = theme.color("accent_secondary") if theme else (0.34, 0.80, 0.62, 1)
        bg = theme.color("bg_card") if theme else (0.032, 0.040, 0.060, 0.99)
        rad = theme.metric("radius_panel", 12.0) if theme else 12.0

        is_fl = bool(theme and theme.is_frameless())
        frame = _ThemedBox(bg=(0.045, 0.065, 0.105, 0.92) if is_fl else bg, border=(0, 0, 0, 0) if is_fl else acc, radius=rad, lw=0.0 if is_fl else 1.6,
                           orientation="vertical", padding=(dp(20), dp(16)), spacing=dp(8))
        frame.add_widget(_make_lbl("PLANOWANIE TIMERA (ENIGMA2)", 16.5, acc, halign="center", bold=True,
                                   size_hint_y=None, height=dp(26), shorten=False))

        ev_title = clean_text_fn(self.event.get("title") or "Audycja", single_line=True)
        b_ts = int(self.event.get("begin_timestamp") or 0)
        d_sec = int(self.event.get("duration_sec") or 0)
        time_info = f"{_fmt_ts_short(b_ts)} – {_fmt_ts_hm(b_ts + d_sec)} ({d_sec // 60} min)" if b_ts and d_sec else ""
        frame.add_widget(_make_lbl(
            f"[b]{escape_markup(self.channel_name)}[/b]  •  {escape_markup(ev_title)}",
            14.5, (0.95, 0.96, 0.98, 1), halign="center", markup=True, size_hint_y=None, height=dp(24),
        ))
        self.time_preview_lbl = _make_lbl(time_info, 12.5, acc2, halign="center",
                                          size_hint_y=None, height=dp(20), shorten=False)
        frame.add_widget(self.time_preview_lbl)

        self.opt_btns = []
        for idx in range(4):
            btn = _ActionBtn("", accent=acc, font_size=14, size_hint_y=None, height=dp(42))
            btn.lbl.halign = "left"
            btn.padding = (dp(14), dp(4))
            btn.bind(on_release=lambda *a, i=idx: self._cycle_row(i, 1))
            frame.add_widget(btn)
            self.opt_btns.append(btn)

        self.status_lbl = _make_lbl("", 12.5, acc2, halign="center", size_hint_y=None, height=dp(20), shorten=False)
        frame.add_widget(self.status_lbl)

        btn_row = BoxLayout(size_hint_y=None, height=dp(44), spacing=dp(14), padding=(dp(20), 0))
        self.btn_save = _ActionBtn("DODAJ TIMER", accent=acc2, font_size=14)
        self.btn_save.bind(on_release=lambda *a: self._submit())
        self.btn_cancel = _ActionBtn("ANULUJ", accent=(0.48, 0.52, 0.58, 1), font_size=14)
        self.btn_cancel.bind(on_release=lambda *a: self.dismiss())
        btn_row.add_widget(self.btn_save)
        btn_row.add_widget(self.btn_cancel)
        frame.add_widget(btn_row)

        frame.add_widget(_make_lbl(
            "▲▼ pole  •  ◄► / OK zmień wartość  •  WSTECZ anuluj",
            11.5, (0.55, 0.60, 0.68, 1), halign="center", size_hint_y=None, height=dp(18), shorten=False,
        ))
        self.add_widget(frame)
        self._refresh()
        self._fetch_locations_async()

    def _fetch_locations_async(self):
        if not self.profiles:
            return
        profiles = list(self.profiles)

        def _worker():
            for prof in profiles:
                url = f"http://{prof['ip']}:{prof['web_port']}/api/getlocations"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=4) as r:
                        locs = json.loads(r.read().decode("utf-8", "replace")).get("locations") or []
                    clean_locs = [str(x).strip() for x in locs if str(x).strip()]
                    if clean_locs:
                        Clock.schedule_once(lambda dt, cl=clean_locs: self._apply_locations(cl))
                        return
                except Exception:
                    continue

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_locations(self, locs):
        if locs:
            self.locations = locs
            self.loc_idx = 0
            self._refresh()

    def _cycle_row(self, row, step):
        self.sel_row = row
        if row == 0:
            self.justplay = 1 - self.justplay
        elif row == 1:
            self.before_idx = (self.before_idx + step) % len(self.MARGIN_BEFORE_OPTS)
        elif row == 2:
            self.after_idx = (self.after_idx + step) % len(self.MARGIN_AFTER_OPTS)
        elif row == 3 and self.locations:
            self.loc_idx = (self.loc_idx + step) % len(self.locations)
        self._refresh()

    def _refresh(self):
        m_before = self.MARGIN_BEFORE_OPTS[self.before_idx]
        m_after = self.MARGIN_AFTER_OPTS[self.after_idx]
        loc = self.locations[self.loc_idx] if self.locations else "/hdd/movie/"
        type_txt = "Nagrywanie na dysk (REC)" if self.justplay == 0 else "Tylko przełącz kanał (ZAP)"

        labels = [
            f"Typ akcji:           ◄  {type_txt}  ►",
            f"Margines przed:      ◄  -{m_before} min  ►",
            f"Margines po:         ◄  +{m_after} min  ►",
            f"Katalog docelowy:    ◄  {loc}  ►",
        ]
        foc_bg = self.theme.color("bg_focus") if self.theme else (0.12, 0.34, 0.54, 0.98)
        idle_bg = self.theme.color("bg_button") if self.theme else (0.07, 0.085, 0.12, 0.95)
        is_fl = bool(self.theme and self.theme.is_frameless())
        for i, btn in enumerate(self.opt_btns):
            btn.lbl.text = labels[i]
            btn.set_focus(self.sel_row == i, focus_bg=foc_bg, idle_bg=idle_bg, frameless=is_fl)

        self.btn_save.set_focus(self.sel_row == 4, focus_bg=foc_bg, idle_bg=idle_bg, frameless=is_fl)
        self.btn_cancel.set_focus(self.sel_row == 5, danger=False, focus_bg=foc_bg, idle_bg=idle_bg, frameless=is_fl)

        b_ts = int(self.event.get("begin_timestamp") or 0)
        d_sec = int(self.event.get("duration_sec") or 0)
        if b_ts > 0 and d_sec > 0:
            adj_b = max(0, b_ts - m_before * 60)
            adj_e = b_ts + d_sec + m_after * 60
            self.time_preview_lbl.text = f"Czas timera: {_fmt_ts_short(adj_b)} – {_fmt_ts_hm(adj_e)}  ({(adj_e - adj_b) // 60} min)"

    def _submit(self):
        if self._submitting:
            return
        if not self.profiles:
            self.status_lbl.text = "Brak skonfigurowanego dekodera."
            return
        self._submitting = True
        self.status_lbl.text = "Wysyłam timer do dekodera..."

        b_ts = int(self.event.get("begin_timestamp") or 0)
        d_sec = int(self.event.get("duration_sec") or 0)
        m_before = self.MARGIN_BEFORE_OPTS[self.before_idx]
        m_after = self.MARGIN_AFTER_OPTS[self.after_idx]
        adj_b = max(0, b_ts - m_before * 60) if b_ts > 0 else 0
        adj_e = (b_ts + d_sec + m_after * 60) if (b_ts > 0 and d_sec > 0) else 0
        ev_id = self.event.get("id")
        title = self.clean_text_fn(self.event.get("title") or self.channel_name or "Nagranie", single_line=True)
        desc = self.clean_text_fn(self.event.get("shortdesc") or "", single_line=True)[:180]
        loc = self.locations[self.loc_idx] if self.locations else "/hdd/movie/"
        justplay = int(self.justplay)
        sref = self.sref
        profiles = list(self.profiles)

        def _worker():
            ok = False
            msg = "Błąd dodawania timera"
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                try:
                    if adj_b > 0 and adj_e > adj_b:
                        params = urllib.parse.urlencode({
                            "sRef": sref,
                            "begin": adj_b,
                            "end": adj_e,
                            "name": title,
                            "description": desc,
                            "justplay": justplay,
                            "afterevent": 3,
                            "dirname": loc,
                            "eit": int(ev_id) if ev_id else 0,
                        })
                        url = f"{base}/api/timeradd?{params}"
                    elif ev_id:
                        url = f"{base}/api/timeraddbyeventid?sRef={urllib.parse.quote(sref, safe='')}&eventid={ev_id}&justplay={justplay}"
                    else:
                        msg = "Brak czasu i ID audycji."
                        break
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        res = json.loads(r.read().decode("utf-8", "replace"))
                    ok = bool(res.get("result"))
                    raw_msg = self.clean_text_fn(res.get("message") or "", single_line=True)
                    base_msg = raw_msg or ("Timer dodany pomyślnie!" if ok else "Nie udało się dodać timera")
                    msg = f"[Zapasowy {prof['ip']}] {base_msg}" if prof.get("is_backup") else base_msg
                    if ok or not ev_id:
                        break
                    # Fallback do timeraddbyeventid gdyby timeradd zwrócił konflikt formatu
                    url2 = f"{base}/api/timeraddbyeventid?sRef={urllib.parse.quote(sref, safe='')}&eventid={ev_id}&justplay={justplay}"
                    req2 = self.make_req_fn(url2, profile=prof)
                    with urllib.request.urlopen(req2, timeout=7) as r2:
                        res2 = json.loads(r2.read().decode("utf-8", "replace"))
                    ok = bool(res2.get("result"))
                    raw2 = self.clean_text_fn(res2.get("message") or "", single_line=True)
                    msg = raw2 or ("Timer dodany pomyślnie!" if ok else msg)
                    break
                except urllib.error.HTTPError as e:
                    msg = f"Błąd 401 ({prof['ip']}): sprawdź login OpenWebif" if e.code == 401 else f"Błąd HTTP {e.code} ({prof['ip']})"
                except Exception as e:
                    msg = f"Błąd timera ({prof['ip']}): {e}"
            Clock.schedule_once(lambda dt: self._finish(ok, msg))

        threading.Thread(target=_worker, daemon=True).start()

    def _finish(self, ok, msg):
        self._submitting = False
        if ok:
            self.dismiss()
            if self.on_done:
                self.on_done(True, msg)
        else:
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = msg
            if self.on_done:
                self.on_done(False, msg)

    def handle_key(self, key):
        if self._submitting:
            return True
        if key == 27:
            self.dismiss()
            return True
        if key == 273:
            self.sel_row = (self.sel_row - 1) % 6
            self._refresh()
            return True
        if key == 274:
            self.sel_row = (self.sel_row + 1) % 6
            self._refresh()
            return True
        if key == 276:
            if self.sel_row < 4:
                self._cycle_row(self.sel_row, -1)
            else:
                self.sel_row = 4 if self.sel_row == 5 else 5
                self._refresh()
            return True
        if key == 275:
            if self.sel_row < 4:
                self._cycle_row(self.sel_row, 1)
            else:
                self.sel_row = 5 if self.sel_row == 4 else 4
                self._refresh()
            return True
        if key in (13, 271, 23):
            if self.sel_row < 4:
                self._cycle_row(self.sel_row, 1)
            elif self.sel_row == 4:
                self._submit()
            else:
                self.dismiss()
            return True
        return True




# =============================================================================
def _bd_resume_key(export_path, rel_path, mpls_name):
    exp = str(export_path or "").strip().rstrip("/")
    rel = str(rel_path or "").strip().strip("/")
    mpls = str(mpls_name or "").strip().lower()
    return f"bd::{exp}::{rel}::{mpls}"


# OKNO BLU-RAY UHD (UDF 2.50 / BDMV + MENU TYTUŁÓW, ROZDZIAŁÓW I ODTWARZANIE)
# =============================================================================
class BlurayDiscModal(ModalView):
    """Natywne okno płyty Blu-ray (.iso UDF 2.50 / BDMV) w stylu Enigma2 TV."""
    VISIBLE_ROWS = 8

    def __init__(self, disc_title, nas_cfg, export_path, rel_path, is_iso,
                 get_inspector_cls_fn, filesize_readable="", theme=None, on_play_title=None,
                 resume_store=None, **kwargs):
        super().__init__(
            size_hint=(0.90, 0.88),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.72),
            **kwargs,
        )
        self.disc_title = str(disc_title or "Blu-ray").strip()
        self.nas_cfg = dict(nas_cfg or {})
        self.export_path = str(export_path or "").strip()
        self.rel_path = str(rel_path or "").strip()
        self.is_iso = bool(is_iso)
        self.get_inspector_cls_fn = get_inspector_cls_fn
        self.filesize_readable = str(filesize_readable or "").strip()
        self.theme = theme
        self.on_play_title = on_play_title
        self.resume_store = resume_store

        self.active_tab = "titles"  # "titles" | "chapters" | "clpi"
        self.loading = True
        self.error_msg = ""
        self.disc_data = None
        self.titles = []
        self.sel_title_idx = 0
        self.sel_row_idx = 0
        self.top_idx = 0
        self._closed = False

        tm = theme
        is_fl = bool(tm and tm.is_frameless())
        acc = tm.color("accent") if tm else (0.40, 0.78, 0.96, 1)
        acc2 = tm.color("accent_secondary") if tm else (0.34, 0.80, 0.62, 1)
        warn = tm.color("warning") if tm else (0.94, 0.76, 0.22, 1)
        bg = (0.042, 0.060, 0.098, 0.94) if is_fl else (tm.color("bg_panel") if tm else (0.032, 0.042, 0.064, 0.99))
        card_bg = tm.color("bg_card") if tm else (0.024, 0.032, 0.050, 0.96)
        list_bg = tm.color("bg_list") if tm else (0.018, 0.024, 0.038, 0.96)
        rad = tm.metric("radius_panel", 12.0) if tm else 12.0
        lw = 0.0 if is_fl else 1.5

        frame = _ThemedBox(
            bg=bg, border=(0, 0, 0, 0) if is_fl else acc, radius=rad, lw=lw,
            orientation="vertical", padding=(dp(18), dp(14)), spacing=dp(8),
        )

        # Nagłówek płyty
        hdr_row = BoxLayout(size_hint_y=None, height=dp(28), spacing=dp(10))
        self.hdr_title_lbl = _make_lbl(
            f"BLU-RAY  •  {self.disc_title}", 17.5, acc, bold=True, size_hint_x=0.72
        )
        self.hdr_badges_lbl = _make_lbl(
            "ISO (UDF / ISO-9660)" if self.is_iso else "PŁYTA (NFSv3)", 12.5, warn,
            halign="right", bold=True, size_hint_x=0.28, shorten=False
        )
        hdr_row.add_widget(self.hdr_title_lbl)
        hdr_row.add_widget(self.hdr_badges_lbl)
        frame.add_widget(hdr_row)

        self.sub_hdr_lbl = _make_lbl(
            "Łączenie z NFSv3 i analiza struktury płyty...", 12.5,
            tm.color("text_secondary") if tm else (0.72, 0.78, 0.86, 1),
            size_hint_y=None, height=dp(20),
        )
        frame.add_widget(self.sub_hdr_lbl)

        # Zakładki: TYTUŁY | ROZDZIAŁY | DANE PŁYTY (CLPI)
        tabs_row = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.tab_titles_btn = _ActionBtn("TYTUŁY", accent=acc, font_size=13)
        self.tab_titles_btn.bind(on_release=lambda *a: self._set_tab("titles"))
        self.tab_chapters_btn = _ActionBtn("ROZDZIAŁY", accent=acc2, font_size=13)
        self.tab_chapters_btn.bind(on_release=lambda *a: self._set_tab("chapters"))
        self.tab_clpi_btn = _ActionBtn("DANE PŁYTY (CLPI)", accent=warn, font_size=13)
        self.tab_clpi_btn.bind(on_release=lambda *a: self._set_tab("clpi"))
        tabs_row.add_widget(self.tab_titles_btn)
        tabs_row.add_widget(self.tab_chapters_btn)
        tabs_row.add_widget(self.tab_clpi_btn)
        frame.add_widget(tabs_row)

        # Treść 2-kolumnowa: LEWA = lista, PRAWA = szczegóły wybranego elementu
        body = BoxLayout(orientation="horizontal", spacing=dp(10))

        left_box = _ThemedBox(
            bg=list_bg, border=(0, 0, 0, 0) if is_fl else (0.24, 0.30, 0.38, 0.70),
            radius=max(2.0, rad - 2.0), lw=0.0 if is_fl else 1.0,
            orientation="horizontal", padding=(dp(6), dp(6)), spacing=dp(4), size_hint_x=0.58,
        )
        rows_col = BoxLayout(orientation="vertical", spacing=dp(2))
        self.row_widgets = [_MediaListRow(i, self._on_row_clicked) for i in range(self.VISIBLE_ROWS)]
        for rw in self.row_widgets:
            rows_col.add_widget(rw)
        left_box.add_widget(rows_col)

        self.scrollbar = Widget(size_hint_x=None, width=dp(5))
        with self.scrollbar.canvas:
            Color(0.14, 0.17, 0.22, 0.7)
            self._sb_track = Rectangle(pos=self.scrollbar.pos, size=self.scrollbar.size)
            Color(0.50, 0.56, 0.64, 0.9)
            self._sb_thumb = RoundedRectangle(pos=self.scrollbar.pos, size=(dp(5), dp(40)), radius=[dp(2.5)])
        self.scrollbar.bind(pos=self._update_scrollbar, size=self._update_scrollbar)
        left_box.add_widget(self.scrollbar)
        left_box.bind(on_touch_down=self._on_list_scroll)
        body.add_widget(left_box)

        right_box = _ThemedBox(
            bg=card_bg, border=(0, 0, 0, 0) if is_fl else (0.24, 0.34, 0.44, 0.70),
            radius=max(2.0, rad - 2.0), lw=0.0 if is_fl else 1.0,
            orientation="vertical", padding=(dp(12), dp(10)), spacing=dp(6), size_hint_x=0.42,
        )
        self.det_hdr_lbl = _make_lbl(
            "ANALIZA PŁYTY...", 13.5, acc, bold=True, size_hint_y=None, height=dp(22)
        )
        self.det_body_lbl = _make_lbl(
            "Odczytywanie struktury płyty (BDMV / VIDEO_TS / ISO) z serwera NAS...\nProszę chwilę poczekać.",
            12.8, tm.color("text_primary") if tm else (0.92, 0.95, 0.98, 1),
            valign="top", markup=True, shorten=False,
        )
        right_box.add_widget(self.det_hdr_lbl)
        right_box.add_widget(self.det_body_lbl)
        body.add_widget(right_box)
        frame.add_widget(body)

        self.status_lbl = _make_lbl(
            "Odczyt struktury płyty (Blu-ray / DVD)...", 12.5, acc2,
            halign="center", size_hint_y=None, height=dp(20), shorten=False,
        )
        frame.add_widget(self.status_lbl)

        frame.add_widget(_make_lbl(
            "▲▼ Wybór  •  ◄► Zakładka  •  CH± Strona  •  OK Odtwarzaj  •  WSTECZ Zamknij",
            11.5, tm.color("text_muted") if tm else (0.55, 0.60, 0.68, 1),
            halign="center", size_hint_y=None, height=dp(18), shorten=False,
        ))

        self.add_widget(frame)
        self.bind(on_dismiss=lambda *a: setattr(self, "_closed", True))
        self._refresh_tabs()
        self._start_inspect_async()

    def _start_inspect_async(self):
        if platform != "android":
            self._on_inspect_done({
                "ok": False,
                "error": "Natywny inspektor Blu-ray (UDF 2.50 / BDMV) działa bezpośrednio na Android TV.",
            })
            return

        cls = self.get_inspector_cls_fn() if self.get_inspector_cls_fn else None
        if cls is None:
            self._on_inspect_done({
                "ok": False,
                "error": "Nie znaleziono natywnej klasy BlurayDiscInspector — przebuduj APK z nowym p4a_hook.py (v3.5).",
            })
            return

        ip = str(self.nas_cfg.get("ip") or "").strip()
        port = int(self.nas_cfg.get("port") or 2049)
        uid = int(self.nas_cfg.get("uid") or 0)
        gid = int(self.nas_cfg.get("gid") or 0)
        exp = self.export_path
        rel = self.rel_path
        is_iso = self.is_iso

        def _worker():
            try:
                raw = str(cls.inspectDiscJson(ip, port, exp, rel, is_iso, uid, gid) or "{}")
                data = json.loads(raw)
            except Exception as e:
                data = {"ok": False, "error": f"Wyjątek inspektora Blu-ray: {e}"}
            Clock.schedule_once(lambda dt, d=data: self._on_inspect_done(d))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_inspect_done(self, data):
        if self._closed:
            return
        self.loading = False
        self.disc_data = data if isinstance(data, dict) else {"ok": False, "error": "Błędna odpowiedź JSON."}
        if not self.disc_data.get("ok"):
            self.error_msg = str(self.disc_data.get("error") or "Nie udało się odczytać struktury Blu-ray.")
            self.sub_hdr_lbl.text = "Błąd analizy płyty Blu-ray"
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = self.error_msg[:105]
            self.det_hdr_lbl.text = "BŁĄD PARSOWANIA"
            self.det_body_lbl.text = escape_markup(self.error_msg)
            self._render_list()
            return

        self.titles = list(self.disc_data.get("titles") or [])
        self.sel_title_idx = 0
        self.sel_row_idx = 0
        self.top_idx = 0

        is_dvd = bool(self.disc_data.get("is_dvd"))
        is_uhd = (not is_dvd) and bool(self.disc_data.get("is_uhd"))
        meta_title = str(self.disc_data.get("meta_title") or "").strip()
        vol_label = str(self.disc_data.get("volume_label") or "").strip()
        shown_title = meta_title or self.disc_title or vol_label or ("DVD-Video" if is_dvd else "Blu-ray")
        disc_hdr_prefix = "DVD-VIDEO" if is_dvd else ("BLU-RAY UHD" if is_uhd else "BLU-RAY")
        self.hdr_title_lbl.text = f"{disc_hdr_prefix}  •  {shown_title}"

        idx_info = self.disc_data.get("index") or {}
        menu_tag = str(idx_info.get("top_menu") or "").strip()
        if is_dvd:
            badges = ["DVD-VIDEO", "ISO" if self.is_iso else "VIDEO_TS"]
        else:
            badges = ["BD-UHD" if is_uhd else "BD-HD", "UDF 2.50" if self.is_iso else "BDMV"]
        if menu_tag and menu_tag != "none":
            badges.append(menu_tag)
        self.hdr_badges_lbl.text = "  •  ".join(badges)

        ms = int(self.disc_data.get("inspect_ms") or 0)
        disc_b = int(self.disc_data.get("disc_bytes") or 0)
        sz_txt = _fmt_filesize(disc_b) if disc_b > 0 else self.filesize_readable
        mpls_tot = int(self.disc_data.get("mpls_total") or 0)
        mpls_unq = int(self.disc_data.get("mpls_unique") or 0)
        loops_skip = int(self.disc_data.get("loops_skipped") or 0)
        if is_dvd:
            sub_parts = [f"NFSv3 ({'DVD ISO' if self.is_iso else 'VIDEO_TS'})"]
            if sz_txt:
                sub_parts.append(sz_txt)
            sub_parts.append(f"Tytuły IFO: {mpls_tot} (wyświetlane: {len(self.titles)})")
        else:
            sub_parts = [f"NFSv3 ({'ISO' if self.is_iso else 'BDMV'})"]
            if sz_txt:
                sub_parts.append(sz_txt)
            loop_note = f", pętle: -{loops_skip}" if loops_skip > 0 else ""
            sub_parts.append(f"Playlisty: {mpls_tot} (unikalne: {mpls_unq}{loop_note})")
        sub_parts.append(f"Analiza: {ms} ms")
        self.sub_hdr_lbl.text = "  •  ".join(sub_parts)

        if self.disc_data.get("screen_pass_warning"):
            sp_cnt = int(self.disc_data.get("screen_pass_count") or 0)
            self.status_lbl.color = (1.0, 0.80, 0.30, 1)
            self.status_lbl.text = f"UWAGA: Wykryto {sp_cnt} wariantów playlisty (Screen Pass) — zweryfikuj numer .mpls przed OK"
        elif self.titles:
            t0 = self.titles[0]
            self.status_lbl.color = self.theme.color("accent_secondary") if self.theme else (0.34, 0.80, 0.62, 1)
            self.status_lbl.text = (
                f"Gotowe ({ms} ms)  •  Główny tytuł: {t0.get('mpls', '')} ({t0.get('duration_str', '')}, "
                f"{t0.get('segment_count', 0)} seg., {t0.get('chapter_count', 0)} rozdz.)  •  OK = Odtwarzaj"
            )
        else:
            self.status_lbl.color = (1.0, 0.80, 0.30, 1)
            self.status_lbl.text = "Nie znaleziono żadnych poprawnych playlist .mpls w BDMV/PLAYLIST."

        self._refresh_tabs()
        self._render_list()
        self._render_details()

    def _current_title(self):
        if 0 <= self.sel_title_idx < len(self.titles):
            return self.titles[self.sel_title_idx]
        return None

    def _current_rows(self):
        if self.loading or self.error_msg or not self.titles:
            return []
        if self.active_tab == "titles":
            return self.titles
        cur_t = self._current_title()
        if not cur_t:
            return []
        if self.active_tab == "chapters":
            return cur_t.get("chapters") or []
        return cur_t.get("segments") or []

    def _refresh_tabs(self):
        tm = self.theme
        is_fl = bool(tm and tm.is_frameless())
        foc_bg = tm.color("bg_focus") if tm else (0.12, 0.34, 0.54, 0.98)
        idle_bg = tm.color("bg_button") if tm else (0.07, 0.085, 0.12, 0.95)
        acc = tm.color("accent") if tm else (0.40, 0.78, 0.96, 1)
        acc2 = tm.color("accent_secondary") if tm else (0.34, 0.80, 0.62, 1)
        warn = tm.color("warning") if tm else (0.94, 0.76, 0.22, 1)

        cur_t = self._current_title()
        ch_cnt = len(cur_t.get("chapters") or []) if cur_t else 0
        seg_cnt = len(cur_t.get("segments") or []) if cur_t else 0
        self.tab_titles_btn.lbl.text = f"TYTUŁY ({len(self.titles)})"
        self.tab_chapters_btn.lbl.text = f"ROZDZIAŁY ({ch_cnt})"
        is_dvd = bool((self.disc_data or {}).get("is_dvd"))
        self.tab_clpi_btn.lbl.text = f"DANE PŁYTY / {'IFO' if is_dvd else 'CLPI'} ({seg_cnt})"

        self.tab_titles_btn.set_focus(self.active_tab == "titles", focus_bg=foc_bg, idle_bg=idle_bg, accent=acc, frameless=is_fl)
        self.tab_chapters_btn.set_focus(self.active_tab == "chapters", focus_bg=foc_bg, idle_bg=idle_bg, accent=acc2, frameless=is_fl)
        self.tab_clpi_btn.set_focus(self.active_tab == "clpi", focus_bg=foc_bg, idle_bg=idle_bg, accent=warn, frameless=is_fl)

    def _set_tab(self, tab):
        if tab not in ("titles", "chapters", "clpi"):
            return
        self.active_tab = tab
        self.sel_row_idx = self.sel_title_idx if tab == "titles" else 0
        self.top_idx = 0
        self._ensure_visible()
        self._refresh_tabs()
        self._render_list()
        self._render_details()

    def _ensure_visible(self):
        rows = self._current_rows()
        if not rows:
            self.sel_row_idx = 0
            self.top_idx = 0
            return
        self.sel_row_idx = max(0, min(self.sel_row_idx, len(rows) - 1))
        if self.sel_row_idx < self.top_idx:
            self.top_idx = self.sel_row_idx
        elif self.sel_row_idx >= self.top_idx + self.VISIBLE_ROWS:
            self.top_idx = self.sel_row_idx - self.VISIBLE_ROWS + 1
        self.top_idx = max(0, min(self.top_idx, max(0, len(rows) - self.VISIBLE_ROWS)))

    def _render_list(self):
        rows = self._current_rows()
        tm = self.theme
        acc = tm.color("accent") if tm else (0.40, 0.78, 0.96, 1)
        acc2 = tm.color("accent_secondary") if tm else (0.34, 0.80, 0.62, 1)
        warn = tm.color("warning") if tm else (0.98, 0.78, 0.28, 1)
        t_pri = tm.hex_color("text_primary") if tm else "#F2F5FA"
        t_sec = tm.hex_color("text_secondary") if tm else "#A8B3C2"
        t_acc = tm.hex_color("accent") if tm else "#5CC8FF"

        for slot in range(self.VISIBLE_ROWS):
            idx = self.top_idx + slot
            rw = self.row_widgets[slot]
            if idx >= len(rows):
                rw.bind_empty()
                continue
            item = rows[idx]
            sel = (idx == self.sel_row_idx)
            if self.active_tab == "titles":
                is_main = bool(item.get("is_main"))
                mpls = str(item.get("mpls") or "")
                dur_s = str(item.get("duration_str") or "")
                segs = int(item.get("segment_count") or 0)
                chs = int(item.get("chapter_count") or 0)
                has_dv = bool(item.get("has_dv"))
                hdr_s = str(item.get("hdr") or "")
                vfmt = str(item.get("video_format") or "")
                is_dvd = bool((self.disc_data or {}).get("is_dvd"))
                badge = "DVD" if is_dvd else ("DV P7" if has_dv else (hdr_s[:6].upper() if hdr_s else (vfmt or "BD")))
                bcol = warn if has_dv else (acc if is_main else acc2)
                prefix = "[GŁÓWNY]  " if is_main else f"Tytuł #{idx + 1}  "
                pl_tag = " [PL]" if (item.get("has_pl_audio") or item.get("has_pl_sub")) else ""
                sb_tag = f"  •  {segs} seg." if segs > 1 else ""
                res_tag = ""
                if self.resume_store:
                    r_rec = self.resume_store.get(_bd_resume_key(self.export_path, self.rel_path, mpls))
                    if r_rec and int(r_rec.get("pos_ms", 0)) >= 30000:
                        res_tag = f"  •  ► {_fmt_duration_hms(int(r_rec['pos_ms']) // 1000)}"
                title_mk = f"[color={t_acc if sel else t_pri}][b]{escape_markup(prefix + mpls)}[/b][/color][color={t_sec}]{escape_markup(pl_tag + sb_tag + res_tag)}[/color]"
                meta = f"{dur_s}  •  {chs} r." if chs > 0 else dur_s
                rw.bind_entry(badge, bcol, title_mk, meta, sel, tm)
            elif self.active_tab == "chapters":
                cnum = int(item.get("num") or (idx + 1))
                cstart = str(item.get("start_str") or "0:00:00")
                cdur = str(item.get("dur_str") or "")
                title_mk = f"[color={t_acc if sel else t_pri}][b]Rozdział {cnum:02d}[/b][/color]"
                meta = f"{cstart}  ({cdur})" if cdur else cstart
                rw.bind_entry(f"CH {cnum:02d}", acc2, title_mk, meta, sel, tm)
            else:
                clip = str(item.get("clip") or "")
                dur_ms = int(item.get("dur_ms") or 0)
                exts = int(item.get("extents") or 0)
                ep_cnt = int(item.get("ep_count") or 0)
                b_sz = _fmt_filesize(item.get("bytes") or 0)
                title_mk = f"[color={t_acc if sel else t_pri}][b]{idx + 1:02d}.  {escape_markup(clip)}[/b][/color]  [color={t_sec}]{_fmt_duration_hms(dur_ms // 1000)}[/color]"
                meta = f"{b_sz}  •  EP:{ep_cnt}" if b_sz else f"EP:{ep_cnt} • ext:{exts}"
                is_dvd = bool((self.disc_data or {}).get("is_dvd"))
                seg_b = f"CELL {idx + 1}" if is_dvd else (f"EXT {exts}" if exts else "M2TS")
                rw.bind_entry(seg_b, warn if (not is_dvd and exts > 1) else acc, title_mk, meta, sel, tm)

        self._update_scrollbar()

    def _render_details(self):
        if self.loading or self.error_msg:
            return
        cur_t = self._current_title()
        if not cur_t:
            self.det_hdr_lbl.text = "BRAK TYTUŁÓW"
            self.det_body_lbl.text = "Nie wykryto playlist .mpls na tej płycie."
            return

        tm = self.theme
        c_acc = tm.hex_color("accent") if tm else "#5CC8FF"
        c_sec = tm.hex_color("accent_secondary") if tm else "#58D4A0"
        c_mut = tm.hex_color("text_muted") if tm else "#8A99AD"

        is_dvd = bool((self.disc_data or {}).get("is_dvd"))
        if self.active_tab == "clpi":
            self.det_hdr_lbl.text = f"DIAGNOSTYKA PŁYTY  •  {cur_t.get('mpls', '')}"
            idx_o = (self.disc_data or {}).get("index") or {}
            idx_lbl = "VIDEO_TS.IFO" if is_dvd else "index.bdmv"
            lines = [
                f"[color={c_acc}][b]Magazyn:[/b][/color] {escape_markup(str((self.disc_data or {}).get('storage_diag') or ''))}",
                f"[color={c_acc}][b]{idx_lbl}:[/b][/color] {escape_markup(str(idx_o.get('magic') or '?'))}  •  Menu: {escape_markup(str(idx_o.get('top_menu') or '?'))}  •  Tytuły: {idx_o.get('title_count', 0)}",
                f"[color={c_acc}][b]Etykieta / Meta:[/b][/color] {escape_markup(str((self.disc_data or {}).get('volume_label') or '-'))} / {escape_markup(str((self.disc_data or {}).get('meta_title') or '-'))}",
                f"[color={c_acc}][b]Suma klipów:[/b][/color] {_fmt_filesize(cur_t.get('total_bytes') or 0)}  •  Ekstenty: {cur_t.get('extent_count', 0)}  •  EP_map: {cur_t.get('ep_entries', 0)}",
                f"[color={c_acc}][b]Strumień:[/b][/color] {escape_markup(str(cur_t.get('bd_uri') or '(poza limitem top 15)'))}",
            ]
            segs = cur_t.get("segments") or []
            if 0 <= self.sel_row_idx < len(segs):
                sg = segs[self.sel_row_idx]
                lines.append("")
                lines.append(f"[color={c_sec}][b]WYBRANY SEGMENT ({escape_markup(str(sg.get('clip') or ''))}):[/b][/color]")
                lines.append(f"• IN/OUT (45 kHz): {sg.get('in_45k', 0)} → {sg.get('out_45k', 0)}")
                lines.append(f"• Zakres SPN (EP_map): {sg.get('start_spn', -1)} → {sg.get('end_spn', -1)}  (wpisów: {sg.get('ep_count', 0)})")
                lines.append(f"• Rozmiar: {_fmt_filesize(sg.get('bytes') or 0)}  •  Ekstenty UDF: {sg.get('extents', 0)}")
                if self.is_iso and "first_off" in sg:
                    lines.append(f"• Offset w ISO: 0x{int(sg.get('first_off') or 0):X} ({sg.get('first_off', 0)} B)")
            self.det_body_lbl.text = "\n".join(lines)
            return

        # Widok szczegółów wybranego tytułu (dla zakładek TYTUŁY i ROZDZIAŁY)
        self.det_hdr_lbl.text = f"SZCZEGÓŁY  •  {cur_t.get('mpls', '')}"
        vfmt = cur_t.get("video_format") or "?"
        vcod = cur_t.get("video_codec") or "?"
        fps_v = float(cur_t.get("fps") or 0.0)
        fps_s = f"{fps_v:.3f} fps".rstrip("0").rstrip(".") if fps_v > 0 else "?"
        hdr_s = cur_t.get("hdr") or "SDR"
        lines = [
            f"[color={c_acc}][b]WIDEO:[/b][/color] {escape_markup(vfmt)}  •  {escape_markup(vcod)}  •  {escape_markup(fps_s)}  •  [color=#F5CA4E][b]{escape_markup(hdr_s)}[/b][/color]",
            f"[color={c_acc}][b]CZAS / SEGMENTY:[/b][/color] {cur_t.get('duration_str', '')}  •  {cur_t.get('segment_count', 0)} seg.  •  {cur_t.get('chapter_count', 0)} rozdz.",
            "",
            f"[color={c_sec}][b]AUDIO ({'tabela IFO' if is_dvd else 'tabela STN'}):[/b][/color]",
        ]
        auds = cur_t.get("audio") or []
        if auds:
            for i, a in enumerate(auds[:6], 1):
                lang = a.get("lang") or "UND"
                cod = a.get("codec") or "?"
                ch = a.get("channels") or ""
                rate = a.get("rate") or ""
                extra = " ".join(p for p in (cod, ch, rate) if p)
                lines.append(f"{i}. {escape_markup(lang)}  •  {escape_markup(extra)}  [color={c_mut}]({a.get('pid', '')})[/color]")
            if len(auds) > 6:
                lines.append(f"[color={c_mut}]... (+{len(auds) - 6} kolejnych ścieżek audio)[/color]")
        else:
            lines.append(f"[color={c_mut}]Brak wpisów audio w tabeli STN[/color]")

        subs = cur_t.get("subtitles") or []
        lines.append("")
        lines.append(f"[color={c_sec}][b]NAPISY {'VobSub' if is_dvd else 'PGS'} ({len(subs)}):[/b][/color]")
        if subs:
            langs = []
            for s in subs:
                lg = s.get("lang") or "UND"
                if lg not in langs:
                    langs.append(lg)
            lines.append(escape_markup(", ".join(langs[:12]) + (f" (+{len(langs) - 12})" if len(langs) > 12 else "")))
        else:
            lines.append(f"[color={c_mut}]Brak napisów {'VobSub' if is_dvd else 'PGS'}[/color]")

        segs = cur_t.get("segments") or []
        if segs:
            lines.append("")
            preview = " → ".join(str(s.get("clip") or "") for s in segs[:3])
            if len(segs) > 3:
                preview += f" → ... ({len(segs)})"
            lines.append(f"[color={c_acc}][b]{'KOMÓRKI .VOB' if is_dvd else 'KLIPY .M2TS'}:[/b][/color] {escape_markup(preview)}")
            lines.append(f"[color={c_mut}]EP_map: {cur_t.get('ep_entries', 0)}  •  Ekstenty: {cur_t.get('extent_count', 0)}  •  {_fmt_filesize(cur_t.get('total_bytes') or 0)}[/color]")

        if self.resume_store:
            r_rec = self.resume_store.get(_bd_resume_key(self.export_path, self.rel_path, cur_t.get("mpls", "")))
            if r_rec and int(r_rec.get("pos_ms", 0)) >= 30000:
                r_ms = int(r_rec["pos_ms"])
                d_ms = int(cur_t.get("duration_ms") or r_rec.get("dur_ms") or 0)
                pct = int(round((r_ms / float(d_ms)) * 100.0)) if d_ms > 0 else 0
                lines.append("")
                lines.append(f"[color={c_sec}][b]► WZNOWIENIE:[/b][/color] {_fmt_duration_hms(r_ms // 1000)}" + (f" ({pct}%)" if pct > 0 else ""))

        if (self.disc_data or {}).get("screen_pass_warning"):
            lines.append("")
            lines.append("[color=#F5CA4E][b][!] Wykryto Screen Pass — wiele playlist o zbliżonym czasie![/b][/color]")

        self.det_body_lbl.text = "\n".join(lines)

    def _update_scrollbar(self, *args):
        self._sb_track.pos, self._sb_track.size = self.scrollbar.pos, self.scrollbar.size
        total = len(self._current_rows())
        if total <= self.VISIBLE_ROWS:
            self._sb_thumb.pos, self._sb_thumb.size = self.scrollbar.pos, self.scrollbar.size
            return
        th = max(dp(20), self.scrollbar.height * (self.VISIBLE_ROWS / float(total)))
        frac = self.top_idx / float(max(1, total - self.VISIBLE_ROWS))
        ty = self.scrollbar.top - th - frac * (self.scrollbar.height - th)
        self._sb_thumb.pos, self._sb_thumb.size = (self.scrollbar.x, ty), (self.scrollbar.width, th)

    def _on_list_scroll(self, widget, touch):
        rows = self._current_rows()
        if not widget.collide_point(*touch.pos) or not rows or not touch.is_mouse_scrolling:
            return False
        step = -2 if touch.button == "scrollup" else 2 if touch.button == "scrolldown" else 0
        if step:
            self.top_idx = max(0, min(self.top_idx + step, max(0, len(rows) - self.VISIBLE_ROWS)))
            self._render_list()
            return True
        return False

    def _on_row_clicked(self, slot):
        idx = self.top_idx + slot
        rows = self._current_rows()
        if idx >= len(rows):
            return
        if idx == self.sel_row_idx:
            self._confirm_current()
        else:
            self.sel_row_idx = idx
            if self.active_tab == "titles":
                self.sel_title_idx = idx
                self._refresh_tabs()
            self._render_list()
            self._render_details()

    def _move(self, delta):
        rows = self._current_rows()
        if not rows:
            return
        self.sel_row_idx = (self.sel_row_idx + delta) % len(rows)
        if self.active_tab == "titles":
            self.sel_title_idx = self.sel_row_idx
            self._refresh_tabs()
        self._ensure_visible()
        self._render_list()
        self._render_details()

    def _confirm_current(self):
        cur_t = self._current_title()
        if not cur_t:
            return
        bd_uri = str(cur_t.get("bd_uri") or "").strip()
        if not bd_uri or not cur_t.get("playable"):
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = f"Tytuł {cur_t.get('mpls', '')} nie ma rozwiązanych segmentów .m2ts do odtwarzania."
            return
        start_ms = 0
        from_chapter = False
        if self.active_tab == "chapters":
            chs = cur_t.get("chapters") or []
            if 0 <= self.sel_row_idx < len(chs):
                start_ms = int(chs[self.sel_row_idx].get("start_ms") or 0)
                from_chapter = True
        if self.on_play_title:
            self.dismiss()
            self.on_play_title(self.disc_data, cur_t, start_ms, from_chapter)
            return
        self.status_lbl.color = self.theme.color("accent") if self.theme else (0.40, 0.78, 0.96, 1)
        self.status_lbl.text = f"Gotowy strumień: {bd_uri}"

    def handle_key(self, key):
        if key == 27:
            self.dismiss()
            return True
        if self.loading:
            return True
        if key == 273:
            self._move(-1)
            return True
        if key == 274:
            self._move(1)
            return True
        if key == 280:
            self._move(-self.VISIBLE_ROWS)
            return True
        if key == 281:
            self._move(self.VISIBLE_ROWS)
            return True
        if key in (275, 276):
            order = ("titles", "chapters", "clpi")
            cur_i = order.index(self.active_tab) if self.active_tab in order else 0
            step = 1 if key == 275 else -1
            self._set_tab(order[(cur_i + step) % len(order)])
            return True
        if key in (13, 271, 23):
            self._confirm_current()
            return True
        return True


# =============================================================================
# LEKKI WIERSZ LISTY (STAŁA PULA — 60 FPS)
# =============================================================================
class _MediaListRow(ButtonBehavior, BoxLayout):
    """Wiersz wielokrotnego użytku dla nagrań, katalogów i timerów (wraz z pikoną stacji)."""
    def __init__(self, slot_idx, on_click, **kwargs):
        super().__init__(orientation="horizontal", padding=(dp(10), dp(2)), spacing=dp(8), **kwargs)
        self.slot_idx = slot_idx
        self.on_click = on_click
        self.has_item = False
        self._selected = False
        self._picon_key = ""

        with self.canvas.before:
            self._bg_col = Color(0, 0, 0, 0)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(6)])
            self._ln_col = Color(0, 0, 0, 0)
            self._top_ln = Rectangle(pos=self.pos, size=(self.width, dp(1)))
            self._bot_ln = Rectangle(pos=self.pos, size=(self.width, dp(1)))
            self._acc_col = Color(0, 0, 0, 0)
            self._acc_bar = RoundedRectangle(pos=self.pos, size=(dp(3), 0), radius=[dp(1.5)])
        self.bind(pos=self._redraw, size=self._redraw)

        self.badge_lbl = _make_lbl("", 11.5, (0.40, 0.78, 0.96, 1), halign="center", bold=True,
                                   size_hint_x=None, width=dp(80), shorten=False)
        self.picon_wrap = BoxLayout(size_hint_x=None, width=0, opacity=0)
        self.picon_img = Image(allow_stretch=True, keep_ratio=True, opacity=0)
        self.picon_wrap.add_widget(self.picon_img)
        self.title_lbl = _make_lbl("", 14.5, (0.95, 0.96, 0.98, 1), markup=True)
        self.prog_wrap = BoxLayout(size_hint_x=None, width=dp(52), padding=(0, dp(11)))
        self.prog_bar = _SimpleBar()
        self.prog_wrap.add_widget(self.prog_bar)
        self.meta_lbl = _make_lbl("", 12.5, (0.68, 0.74, 0.82, 1), halign="right",
                                  size_hint_x=None, width=dp(130), shorten=False)

        self.add_widget(self.badge_lbl)
        self.add_widget(self.picon_wrap)
        self.add_widget(self.title_lbl)
        self.add_widget(self.prog_wrap)
        self.add_widget(self.meta_lbl)

    def _redraw(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        w = max(0, self.width - dp(8))
        self._top_ln.pos = (self.x + dp(4), self.top - dp(1))
        self._top_ln.size = (w, dp(1))
        self._bot_ln.pos = (self.x + dp(4), self.y)
        self._bot_ln.size = (w, dp(1))
        ah = max(0, self.height - dp(10))
        self._acc_bar.pos = (self.x + dp(2), self.y + dp(5))
        self._acc_bar.size = (dp(3.5), ah)

    def on_release(self):
        if self.has_item and self.on_click:
            self.on_click(self.slot_idx)

    def _on_picon_ready(self, req_key, tex):
        if req_key == self._picon_key and tex is not None:
            self.picon_img.texture = tex
            self.picon_img.opacity = 1
            self.picon_wrap.width = dp(42)
            self.picon_wrap.opacity = 1

    def bind_empty(self):
        self.has_item = False
        self._picon_key = ""
        self.badge_lbl.text = ""
        self.title_lbl.text = ""
        self.meta_lbl.text = ""
        self.picon_img.texture = None
        self.picon_img.opacity = 0
        self.picon_wrap.width = 0
        self.picon_wrap.opacity = 0
        self.prog_bar.set_progress(0.0, visible=False)
        self._bg_col.rgba = (0, 0, 0, 0)
        self._ln_col.rgba = (0, 0, 0, 0)
        self._acc_col.rgba = (0, 0, 0, 0)

    def bind_entry(self, badge_text, badge_color, title_markup, meta_text,
                   selected, theme, prog_frac=None, picon_manager=None, picon_sref="", picon_channel=""):
        self.has_item = True
        self._selected = bool(selected)
        rad = dp(theme.metric("radius_item", 6.0)) if theme else dp(6.0)
        is_fl = bool(theme and theme.is_frameless())
        self._bg_rect.radius = [rad]
        self.badge_lbl.text = badge_text
        self.badge_lbl.color = badge_color
        self.title_lbl.text = title_markup
        self.meta_lbl.text = meta_text
        self.meta_lbl.color = theme.color("text_secondary") if theme else (0.72, 0.76, 0.81, 1)

        if picon_manager is not None and (picon_sref or picon_channel):
            pkey = picon_sref or f"ch:{picon_channel}"
            if pkey != self._picon_key:
                self._picon_key = pkey
                self.picon_img.texture = None
                self.picon_img.opacity = 0
                self.picon_wrap.width = 0
                self.picon_wrap.opacity = 0
                picon_manager.get_picon(pkey, picon_channel, self._on_picon_ready)
        else:
            self._picon_key = ""
            self.picon_img.texture = None
            self.picon_img.opacity = 0
            self.picon_wrap.width = 0
            self.picon_wrap.opacity = 0

        if prog_frac is not None and prog_frac > 0.0:
            self.prog_wrap.width = dp(52)
            self.prog_bar.set_color(theme.color("accent") if theme else (0.40, 0.78, 0.96, 1))
            self.prog_bar.set_progress(prog_frac, visible=True)
        else:
            self.prog_wrap.width = 0
            self.prog_bar.set_progress(0.0, visible=False)

        if selected:
            self._bg_col.rgba = theme.color("bg_sel") if theme else (0.12, 0.14, 0.18, 0.95)
            ac = theme.color("accent") if theme else (0.40, 0.78, 0.96, 1)
            if is_fl:
                self._ln_col.rgba = (0, 0, 0, 0)
                self._acc_col.rgba = ac
            else:
                self._ln_col.rgba = (ac[0], ac[1], ac[2], 0.60)
                self._acc_col.rgba = (0, 0, 0, 0)
        else:
            self._bg_col.rgba = (1.0, 1.0, 1.0, 0.03) if is_fl else (0, 0, 0, 0)
            self._ln_col.rgba = (0, 0, 0, 0)
            self._acc_col.rgba = (0, 0, 0, 0)


# =============================================================================
# EKRAN PRZEGLĄDARKI NAGRAŃ (HDD/NAS) I TIMERÓW
# =============================================================================
class RecordingsScreen(Screen):
    VISIBLE_ROWS = 11 if platform == "android" else 14

    COLOR_RED = (0.90, 0.22, 0.24, 1)
    COLOR_GREEN = (0.22, 0.80, 0.42, 1)
    COLOR_YELLOW = (0.94, 0.78, 0.20, 1)
    COLOR_BLUE = (0.26, 0.66, 0.98, 1)

    def __init__(self, video_backend, theme_manager, resume_store,
                 get_profiles_fn, make_req_fn, clean_text_fn,
                 get_decoder_pair_fn=None, picon_manager=None,
                 get_nas_config_fn=None, on_open_nas_settings_fn=None, **kwargs):
        super().__init__(**kwargs)
        self.video_backend = video_backend
        self.theme = theme_manager
        self.resume_store = resume_store
        self.get_profiles_fn = get_profiles_fn
        self.get_decoder_pair_fn = get_decoder_pair_fn
        self.make_req_fn = make_req_fn
        self.clean_text_fn = clean_text_fn
        self.picon_manager = picon_manager
        self.get_nas_config_fn = get_nas_config_fn
        self.on_open_nas_settings_fn = on_open_nas_settings_fn

        self.active_tab = "movies"  # "movies" | "nas" | "timers"
        self._decoder_choice = "auto"  # "auto" | "primary" | "backup"
        self.current_dir = ""
        self.dir_stack = []
        self.locations = []
        self.default_location = "/media/hdd/movie/"
        self.loc_idx = 0
        self.hdd_info_text = "Dysk: sprawdzanie..."

        self.movies_items = []
        self.nas_items = []
        self.timers_items = []
        self.nas_current_subpath = ""
        self.nas_dir_stack = []
        self.nas_active_export = ""
        self.nas_exports = []
        self.nas_export_idx = 0
        self.nas_last_error = ""
        self.nas_last_error_code = ""
        self.nas_last_cfg_sig = None
        self._nas_client_cls = None
        self._bd_inspector_cls = None
        self.sel_idx = 0
        self.top_idx = 0
        self._req_id = 0
        self._meta_req_id = 0
        self._active_profile = None
        self.active_modal = None

        self.root_box = BoxLayout(orientation="horizontal", padding=dp(14), spacing=dp(12))

        # === LEWA KOLUMNA: PODSUMOWANIE + SZCZEGÓŁY ===
        left_col = BoxLayout(orientation="vertical", size_hint_x=0.36, spacing=dp(6))
        self.left_panel = _ThemedBox(orientation="vertical", padding=(dp(14), dp(12)), spacing=dp(8))

        self.panel_header_lbl = _make_lbl("NAGRANIA (HDD/NAS)", 17.5, (0.40, 0.78, 0.96, 1),
                                          halign="center", bold=True, size_hint_y=None, height=dp(26))
        self.decoder_lbl = _make_lbl("Dekoder: --", 12, (0.94, 0.78, 0.20, 1),
                                     halign="center", bold=True, size_hint_y=None, height=dp(19))
        self.hdd_lbl = _make_lbl("Dysk: --", 12.5, (0.34, 0.80, 0.62, 1),
                                 halign="center", bold=True, size_hint_y=None, height=dp(20))
        self.dir_lbl = _make_lbl("/hdd/movie/", 12, (0.72, 0.76, 0.81, 1),
                                 halign="center", size_hint_y=None, height=dp(20))
        self.left_panel.add_widget(self.panel_header_lbl)
        self.left_panel.add_widget(self.decoder_lbl)
        self.left_panel.add_widget(self.hdd_lbl)
        self.left_panel.add_widget(self.dir_lbl)

        self.detail_card = _ThemedBox(orientation="vertical", padding=(dp(12), dp(10)), spacing=dp(6))
        self.det_title_lbl = _make_lbl("Wybierz pozycję z listy", 15.5, (0.95, 0.96, 0.98, 1),
                                       bold=True, size_hint_y=None, height=dp(44), shorten=False, valign="top")
        self.det_meta_lbl = _make_lbl("", 12.5, (0.40, 0.78, 0.96, 1),
                                      size_hint_y=None, height=dp(40), shorten=False, valign="top")
        self.det_resume_bar = _SimpleBar(size_hint_y=None, height=dp(6))
        self.det_resume_lbl = Label(
            text="", font_size=sp(11.5), color=(0.34, 0.80, 0.62, 1),
            halign="left", valign="top", shorten=False, size_hint_y=None, height=0,
        )
        self.det_resume_lbl.bind(
            width=lambda inst, w: setattr(inst, "text_size", (max(0, w), None)),
            texture_size=lambda inst, ts: setattr(inst, "height", (ts[1] + dp(4)) if inst.text else 0),
        )
        self.det_desc_lbl = _make_lbl("", 13, (0.78, 0.82, 0.88, 1), valign="top", shorten=False)

        self.detail_card.add_widget(self.det_title_lbl)
        self.detail_card.add_widget(self.det_meta_lbl)
        self.detail_card.add_widget(self.det_resume_bar)
        self.detail_card.add_widget(self.det_resume_lbl)
        self.detail_card.add_widget(self.det_desc_lbl)
        self.left_panel.add_widget(self.detail_card)

        self.status_lbl = _make_lbl("", 12.5, (0.40, 0.78, 0.96, 1), halign="center",
                                    size_hint_y=None, height=dp(22), shorten=False)
        self.left_panel.add_widget(self.status_lbl)
        left_col.add_widget(self.left_panel)

        lbtns = BoxLayout(size_hint_y=None, height=dp(36), spacing=dp(8))
        self.btn_back = _ActionBtn("< POWRÓT DO TV", accent=(0.40, 0.78, 0.96, 1), font_size=13)
        self.btn_back.bind(on_release=lambda *a: self.go_back())
        lbtns.add_widget(self.btn_back)
        left_col.add_widget(lbtns)
        self.root_box.add_widget(left_col)

        # === PRAWA KOLUMNA: ZAKŁADKI + LISTA + PASEK AKCJI ===
        right_col = BoxLayout(orientation="vertical", size_hint_x=0.64, spacing=dp(6))

        tabs_row = BoxLayout(size_hint_y=None, height=dp(40), spacing=dp(8))
        self.tab_movies_btn = _ActionBtn("NAGRANIA", accent=(0.40, 0.78, 0.96, 1), font_size=13.5)
        self.tab_movies_btn.bind(on_release=lambda *a: self.set_tab("movies"))
        self.tab_nas_btn = _ActionBtn("NAS (NFS)", accent=(0.94, 0.76, 0.22, 1), font_size=13.5)
        self.tab_nas_btn.bind(on_release=lambda *a: self.set_tab("nas"))
        self.tab_timers_btn = _ActionBtn("TIMERY", accent=(0.34, 0.80, 0.62, 1), font_size=13.5)
        self.tab_timers_btn.bind(on_release=lambda *a: self.set_tab("timers"))
        tabs_row.add_widget(self.tab_movies_btn)
        tabs_row.add_widget(self.tab_nas_btn)
        tabs_row.add_widget(self.tab_timers_btn)
        right_col.add_widget(tabs_row)

        self.list_panel = _ThemedBox(orientation="horizontal", padding=(dp(6), dp(6)), spacing=dp(4))
        rows_box = BoxLayout(orientation="vertical", spacing=dp(2))
        self.row_widgets = [_MediaListRow(i, self._on_row_clicked) for i in range(self.VISIBLE_ROWS)]
        for rw in self.row_widgets:
            rows_box.add_widget(rw)
        self.list_panel.add_widget(rows_box)

        self.scrollbar = Widget(size_hint_x=None, width=dp(5))
        with self.scrollbar.canvas:
            self._sb_track_col = Color(0.14, 0.17, 0.22, 0.7)
            self._sb_track = Rectangle(pos=self.scrollbar.pos, size=self.scrollbar.size)
            self._sb_thumb_col = Color(0.50, 0.56, 0.64, 0.9)
            self._sb_thumb = RoundedRectangle(pos=self.scrollbar.pos, size=(dp(5), dp(40)), radius=[dp(2.5)])
        self.scrollbar.bind(pos=self._update_scrollbar, size=self._update_scrollbar)
        self.list_panel.add_widget(self.scrollbar)
        self.list_panel.bind(on_touch_down=self._on_list_scroll)
        right_col.add_widget(self.list_panel)

        bbar = BoxLayout(size_hint_y=None, height=dp(38), spacing=dp(8))
        # Kolejność i kolory zgodne z fizycznym pilotem: CZERWONY, ZIELONY, ŻÓŁTY, NIEBIESKI
        self.btn_red = _ActionBtn("Usuń [CZERW]", accent=self.COLOR_RED, font_size=12.5)
        self.btn_red.bind(on_release=lambda *a: self._on_red_action())
        self.btn_green = _ActionBtn("Katalog [ZIEL]", accent=self.COLOR_GREEN, font_size=12.5)
        self.btn_green.bind(on_release=lambda *a: self._on_green_action())
        self.btn_yellow = _ActionBtn("Dekoder [ŻÓŁT]", accent=self.COLOR_YELLOW, font_size=12.5)
        self.btn_yellow.bind(on_release=lambda *a: self._on_yellow_action())
        self.btn_blue = _ActionBtn("Odśwież [NIEB]", accent=self.COLOR_BLUE, font_size=12.5)
        self.btn_blue.bind(on_release=lambda *a: self._on_blue_action())
        for b, col in (
            (self.btn_red, self.COLOR_RED),
            (self.btn_green, self.COLOR_GREEN),
            (self.btn_yellow, self.COLOR_YELLOW),
            (self.btn_blue, self.COLOR_BLUE),
        ):
            b._bd_col.rgba = (col[0], col[1], col[2], 0.65)
            b._bg_col.rgba = (col[0] * 0.16, col[1] * 0.16, col[2] * 0.16, 0.92)
            bbar.add_widget(b)
        right_col.add_widget(bbar)

        self.root_box.add_widget(right_col)
        self.add_widget(self.root_box)

        if self.theme:
            self.theme.subscribe(self.apply_theme)
            self.apply_theme(self.theme)

    def apply_theme(self, tm):
        if not tm:
            return
        ox, oy = tm.overscan()
        pad = tm.layout("panel_padding", 14.0)
        self.root_box.padding = (dp(pad + ox), dp(pad + oy))
        rad = tm.metric("radius_panel", 10.0)
        lw = tm.metric("border_width", 1.0)
        is_fl = tm.is_frameless()
        grad = tm.panel_gradient_texture()
        self.left_panel.apply_style(bg=tm.color("bg_panel"), border=tm.color("border"), radius=rad, lw=lw, grad_tex=grad)
        self.detail_card.apply_style(bg=tm.color("bg_card"), border=tm.color("border_sub"), radius=(max(2.0, rad - 1.5) if is_fl else max(4.0, rad - 2.0)), lw=0.0 if is_fl else 1.0)
        self.list_panel.apply_style(bg=tm.color("bg_list"), border=tm.color("border_sub"), radius=rad, lw=lw)
        self.panel_header_lbl.color = tm.color("accent")
        self.hdd_lbl.color = tm.color("accent_secondary")
        self.dir_lbl.color = tm.color("text_secondary")
        self.det_title_lbl.color = tm.color("text_primary")
        self.det_meta_lbl.color = tm.color("accent")
        self.det_desc_lbl.color = tm.color("text_secondary")
        self.det_resume_bar.set_color(tm.color("accent_secondary"))
        idle_bg = tm.color("bg_button")
        self.btn_back.set_focus(False, idle_bg=idle_bg, accent=tm.color("accent"), frameless=is_fl)
        for b, col in (
            (self.btn_red, self.COLOR_RED),
            (self.btn_green, self.COLOR_GREEN),
            (self.btn_yellow, self.COLOR_YELLOW),
            (self.btn_blue, self.COLOR_BLUE),
        ):
            b._frameless = is_fl
            b._r = dp(2.5 if is_fl else 7)
            b._bg_rect.radius = [b._r]
            if is_fl:
                b._bd_col.rgba = (0, 0, 0, 0)
                b._bd_line.width = 0.01
                b._bg_col.rgba = (col[0] * 0.24, col[1] * 0.24, col[2] * 0.24, 0.34)
                b._acc_col.rgba = col
            else:
                b._bd_col.rgba = (col[0], col[1], col[2], 0.65)
                b._bd_line.width = 1.0
                b._bg_col.rgba = (col[0] * 0.16, col[1] * 0.16, col[2] * 0.16, 0.92)
                b._acc_col.rgba = col
            b._redraw()
        self._refresh_tabs_ui()
        self._render_list()

    def _refresh_tabs_ui(self):
        is_fl = bool(self.theme and self.theme.is_frameless())
        foc_bg = self.theme.color("bg_focus") if self.theme else (0.12, 0.34, 0.54, 0.98)
        idle_bg = self.theme.color("bg_button") if self.theme else (0.07, 0.085, 0.12, 0.95)
        acc = self.theme.color("accent") if self.theme else (0.40, 0.78, 0.96, 1)
        acc2 = self.theme.color("accent_secondary") if self.theme else (0.34, 0.80, 0.62, 1)
        warn = self.theme.color("warning") if self.theme else (0.94, 0.76, 0.22, 1)

        m_cnt = sum(1 for x in self.movies_items if x.get("kind") == "movie")
        n_cnt = sum(1 for x in self.nas_items if x.get("kind") in ("movie", "bd_iso", "bd_bdmv", "dvd_folder"))
        t_cnt = len(self.timers_items)
        self.tab_movies_btn.lbl.text = f"NAGRANIA ({m_cnt})"
        self.tab_nas_btn.lbl.text = f"NAS NFS ({n_cnt})" if n_cnt else "NAS (NFS)"
        self.tab_timers_btn.lbl.text = f"TIMERY ({t_cnt})"
        self.tab_movies_btn.set_focus(self.active_tab == "movies", focus_bg=foc_bg, idle_bg=idle_bg, accent=acc, frameless=is_fl)
        self.tab_nas_btn.set_focus(self.active_tab == "nas", focus_bg=foc_bg, idle_bg=idle_bg, accent=warn, frameless=is_fl)
        self.tab_timers_btn.set_focus(self.active_tab == "timers", focus_bg=foc_bg, idle_bg=idle_bg, accent=acc2, frameless=is_fl)

        if self.active_tab == "movies":
            self.panel_header_lbl.text = "NAGRANIA (HDD / NAS)"
            self.btn_red.lbl.text = "Usuń [CZERW]"
            self.btn_green.lbl.text = "Katalog [ZIEL]"
            self.btn_blue.lbl.text = "Odśwież [NIEB]"
            self._refresh_decoder_indicator()
        elif self.active_tab == "nas":
            self.panel_header_lbl.text = "NAS (NFSv3)"
            self.btn_red.lbl.text = "Ustawienia [CZERW]"
            self.btn_green.lbl.text = "Udział [ZIEL]"
            self.btn_yellow.lbl.text = "Katalog gł. [ŻÓŁT]"
            self.btn_blue.lbl.text = "Odśwież [NIEB]"
            self._refresh_nas_indicator()
        else:
            self.panel_header_lbl.text = "ZAPLANOWANE TIMERY"
            self.btn_red.lbl.text = "Usuń [CZERW]"
            self.btn_green.lbl.text = "Wyczyść [ZIEL]"
            self.btn_blue.lbl.text = "Odśwież [NIEB]"
            self._refresh_decoder_indicator()

    def _get_decoder_pair(self):
        if self.get_decoder_pair_fn:
            try:
                p, b = self.get_decoder_pair_fn()
                has_b = bool(b and b.get("ip") and b.get("ip") != (p.get("ip") if p else ""))
                return (p if (p and p.get("ip")) else None), (b if has_b else None)
            except Exception:
                pass
        profs = self.get_profiles_fn() or []
        p = next((x for x in profs if not x.get("is_backup")), None)
        b = next((x for x in profs if x.get("is_backup")), None)
        return p, b

    def _get_target_profiles(self):
        primary, backup = self._get_decoder_pair()
        if self._decoder_choice == "primary":
            return [primary] if primary else ([backup] if backup else [])
        if self._decoder_choice == "backup":
            return [backup] if backup else ([primary] if primary else [])
        return self.get_profiles_fn() or []

    def _refresh_decoder_indicator(self):
        primary, backup = self._get_decoder_pair()
        has_both = bool(primary and backup)
        active = self._active_profile
        if not active:
            if self._decoder_choice == "backup" and backup:
                active = backup
            elif self._decoder_choice == "primary" and primary:
                active = primary
            else:
                profs = self.get_profiles_fn() or []
                active = profs[0] if profs else None

        if active:
            is_bk = bool(active.get("is_backup"))
            tag = "ZAPASOWY" if is_bk else "PODSTAWOWY"
            self.decoder_lbl.text = f"Dekoder: {tag} ({active.get('ip', '')})"
            self.decoder_lbl.color = self.COLOR_YELLOW if is_bk else (0.40, 0.78, 0.96, 1)
            if has_both:
                self.btn_yellow.lbl.text = "Podst [ŻÓŁT]" if is_bk else "Zapas [ŻÓŁT]"
            else:
                self.btn_yellow.lbl.text = "Dekoder [ŻÓŁT]"
        else:
            self.decoder_lbl.text = "Dekoder: brak konfiguracji"
            self.btn_yellow.lbl.text = "Dekoder [ŻÓŁT]"

    def _get_nas_cfg(self):
        raw = {}
        if self.get_nas_config_fn:
            try:
                raw = self.get_nas_config_fn() or {}
            except Exception:
                raw = {}
        ip = str(raw.get("nas_nfs_ip") or "").strip()
        share = str(raw.get("nas_nfs_share") or "").strip()
        try:
            port = int(str(raw.get("nas_nfs_port") or "2049").strip() or "2049")
            if not (1 <= port <= 65535):
                port = 2049
        except Exception:
            port = 2049
        try:
            uid = int(str(raw.get("nas_nfs_uid") or "0").strip() or "0")
            uid = max(0, min(65535, uid))
        except Exception:
            uid = 0
        try:
            gid = int(str(raw.get("nas_nfs_gid") or "0").strip() or "0")
            gid = max(0, min(65535, gid))
        except Exception:
            gid = 0
        return {"ip": ip, "share": share, "port": port, "uid": uid, "gid": gid}

    def _get_nfs_client_cls(self):
        if platform != "android":
            return None
        if self._nas_client_cls is None:
            try:
                from jnius import autoclass
                self._nas_client_cls = autoclass("org.kivy.android.NfsV3Client")
            except Exception as e:
                print(f"[NFS] Nie udało się załadować NfsV3Client: {e}")
                self._nas_client_cls = None
        return self._nas_client_cls

    def _get_bd_inspector_cls(self):
        if platform != "android":
            return None
        if self._bd_inspector_cls is None:
            try:
                from jnius import autoclass
                self._bd_inspector_cls = autoclass("org.kivy.android.BlurayDiscInspector")
            except Exception as e:
                print(f"[BD] Nie udało się załadować BlurayDiscInspector: {e}")
                self._bd_inspector_cls = None
        return self._bd_inspector_cls

    def _open_bluray_modal(self, item):
        ncfg = self._get_nas_cfg()
        exp = str(item.get("export_path") or self.nas_active_export or ncfg.get("share") or "").strip()
        rel = str(item.get("rel_path") or item.get("dirname") or "").strip()
        is_iso = (item.get("kind") == "bd_iso")
        title = item.get("disc_title") or item.get("title") or os.path.basename(rel) or "Blu-ray"
        modal = BlurayDiscModal(
            disc_title=title,
            nas_cfg=ncfg,
            export_path=exp,
            rel_path=rel,
            is_iso=is_iso,
            get_inspector_cls_fn=self._get_bd_inspector_cls,
            filesize_readable=item.get("filesize_readable", ""),
            theme=self.theme,
            resume_store=self.resume_store,
            on_play_title=lambda dd, ti, sm, fc=False, e=exp, r=rel, it=item: self._start_bluray_playback(
                it, e, r, dd, ti, start_pos_ms=sm, from_chapter=fc
            ),
        )
        self._open_modal(modal)

    def _launch_bluray_item(self, movie_item, bd_uri, start_pos_ms=0):
        app = App.get_running_app()
        if app and hasattr(app, "play_recording_fullscreen"):
            app.play_recording_fullscreen(movie_item, bd_uri, start_pos_ms=start_pos_ms)

    def _start_bluray_playback(self, disc_item, export_path, rel_path, disc_data, title_info,
                               start_pos_ms=0, from_chapter=False):
        bd_uri = str((title_info or {}).get("bd_uri") or "").strip()
        if not bd_uri:
            self.status_lbl.text = "Brak identyfikatora sesji Blu-ray (e2bd://) do odtwarzania."
            return
        dd = disc_data or {}
        is_dvd = bool(dd.get("is_dvd")) or bd_uri.startswith("e2dvd://")
        is_iso = bool(dd.get("is_iso", disc_item.get("kind") == "bd_iso"))
        is_uhd = (not is_dvd) and bool(dd.get("is_uhd"))
        meta_title = str(dd.get("meta_title") or "").strip()
        vol_label = str(dd.get("volume_label") or "").strip()
        base_title = meta_title or disc_item.get("disc_title") or disc_item.get("title") or vol_label or ("DVD" if is_dvd else "Blu-ray")
        mpls = str(title_info.get("mpls") or "").strip()
        is_main = bool(title_info.get("is_main"))
        shown_title = base_title if is_main else f"{base_title} ({mpls})"

        vfmt = str(title_info.get("video_format") or "").strip()
        vcod = str(title_info.get("video_codec") or "").strip()
        hdr_s = str(title_info.get("hdr") or "").strip()
        ch_parts = ["DVD-VIDEO" if is_dvd else ("BLU-RAY UHD" if is_uhd else "BLU-RAY")]
        if vfmt or vcod:
            ch_parts.append(" ".join(p for p in (vfmt, vcod) if p))
        if hdr_s and not is_dvd:
            ch_parts.append(hdr_s)
        segs = int(title_info.get("segment_count") or 0)
        if segs > 1:
            ch_parts.append(f"{segs} {'kom.' if is_dvd else 'seg.'}")

        total_b = int(title_info.get("total_bytes") or 0)
        sz_txt = _fmt_filesize(total_b) if total_b > 0 else str(disc_item.get("filesize_readable") or "")
        dur_sec = int(int(title_info.get("duration_ms") or 0) // 1000)
        resume_key = _bd_resume_key(export_path, rel_path, mpls)

        movie_item = {
            "kind": "movie",
            "is_nas": True,
            "is_bluray": not is_dvd,
            "is_dvd": is_dvd,
            "filename": resume_key,
            "title": shown_title,
            "channel": "  •  ".join(ch_parts),
            "dur_sec": dur_sec,
            "filesize_readable": sz_txt,
            "media_badge": ("DVD ISO" if is_iso else "DVD") if is_dvd else ("ISO" if is_iso else "BDMV"),
        }

        if (not from_chapter) and int(start_pos_ms or 0) <= 0 and self.resume_store:
            res_rec = self.resume_store.get(resume_key)
            if res_rec and int(res_rec.get("pos_ms", 0)) >= 30000:
                pos_ms = int(res_rec["pos_ms"])
                self._open_modal(ConfirmActionModal(
                    title="WZNÓW DVD" if is_dvd else "WZNÓW BLU-RAY",
                    message=f"{shown_title}\n\nZapisana pozycja: {_fmt_duration_hms(pos_ms // 1000)}\nWznowić od ostatniego momentu?",
                    yes_label="Wznów",
                    no_label="Od początku",
                    on_yes=lambda m=movie_item, u=bd_uri, p=pos_ms: self._launch_bluray_item(m, u, start_pos_ms=p),
                    on_no=lambda m=movie_item, u=bd_uri: self._launch_bluray_item(m, u, start_pos_ms=0),
                    theme=self.theme,
                ))
                return

        self._launch_bluray_item(movie_item, bd_uri, start_pos_ms=int(start_pos_ms or 0))

    def _refresh_nas_indicator(self):
        ncfg = self._get_nas_cfg()
        ip = ncfg["ip"]
        port = ncfg["port"]
        exp = self.nas_active_export or ncfg["share"]
        if ip and _is_valid_ipv4_simple(ip):
            self.decoder_lbl.text = f"Serwer NAS: {ip}:{port} (NFSv3)"
            self.decoder_lbl.color = self.COLOR_YELLOW
        elif ip:
            self.decoder_lbl.text = f"Serwer NAS: błędny IP ({ip})"
            self.decoder_lbl.color = self.COLOR_RED
        else:
            self.decoder_lbl.text = "Serwer NAS: brak konfiguracji IP"
            self.decoder_lbl.color = self.COLOR_RED
        self.hdd_lbl.text = f"Udział: {exp or '(brak)'}  •  UID:{ncfg['uid']} / GID:{ncfg['gid']}"
        if exp:
            sub = self.nas_current_subpath.strip("/")
            full_p = f"{exp.rstrip('/')}/{sub}" if sub else exp
            self.dir_lbl.text = full_p
        else:
            self.dir_lbl.text = "Ustawienia → SERWER NAS (NFS)"

    def _open_nas_settings(self):
        if self.on_open_nas_settings_fn:
            try:
                self.on_open_nas_settings_fn()
                return
            except Exception:
                pass
        app = App.get_running_app()
        if app and app.root:
            app.root.current = "settings"

    def _fetch_nas_dir(self, subpath="", export_override=None, clear_cache=False):
        self._req_id += 1
        rid = self._req_id
        ncfg = self._get_nas_cfg()
        cfg_sig = (ncfg["ip"], ncfg["share"], ncfg["port"], ncfg["uid"], ncfg["gid"])
        if self.nas_last_cfg_sig != cfg_sig:
            self.nas_last_cfg_sig = cfg_sig
            self.nas_active_export = ncfg["share"]
            self.nas_exports = []
            self.nas_export_idx = 0
            self.nas_dir_stack.clear()
            subpath = ""

        if export_override is not None:
            self.nas_active_export = export_override.strip()

        exp = (self.nas_active_export or ncfg["share"] or "").strip()
        ip = ncfg["ip"]
        port = ncfg["port"]
        uid = ncfg["uid"]
        gid = ncfg["gid"]
        clean_sub = (subpath or "").strip().replace("\\", "/").strip("/")
        self.nas_current_subpath = clean_sub
        self.nas_last_error = ""
        self.nas_last_error_code = ""
        self._refresh_nas_indicator()

        if not ip:
            self._on_nas_loaded(
                rid, [], clean_sub, exp,
                "Nie wpisano adresu IP serwera NAS (NFS).\n\nNaciśnij [CZERW] (Ustawienia), przejdź do sekcji SERWER NAS (NFS) i podaj IPv4 serwera NAS (np. 192.168.1.100) oraz ścieżkę udziału (np. /volume1/Filmy).",
                "NO_IP",
            )
            return
        if not _is_valid_ipv4_simple(ip):
            self._on_nas_loaded(
                rid, [], clean_sub, exp,
                f"Nieprawidłowy adres IPv4 serwera NAS: \'{ip}\'.\n\nNaciśnij [CZERW] (Ustawienia) i popraw adres IP w sekcji SERWER NAS (NFS).",
                "BAD_IP",
            )
            return
        if platform != "android":
            self._on_nas_loaded(
                rid, [], clean_sub, exp,
                "Natywny klient NFSv3 (Java/RPC) działa bezpośrednio na Android TV.\nNa komputerze użyj zakładki NAGRANIA (HDD/NAS) przez dekoder.",
                "DESKTOP",
            )
            return

        nfs_cls = self._get_nfs_client_cls()
        if not nfs_cls:
            self._on_nas_loaded(
                rid, [], clean_sub, exp,
                "Nie udało się uruchomić natywnej klasy NfsV3Client w aplikacji.",
                "ERR",
            )
            return

        self.status_lbl.text = f"Łączenie z NAS {ip}:{port}..."

        def _worker():
            used_exp = exp
            try:
                if clear_cache:
                    try:
                        nfs_cls.clearMountCache()
                    except Exception:
                        pass

                # Jeśli ścieżka udziału nie jest wpisana, spróbuj automatycznie pobrać listę eksportów z NAS
                if not used_exp:
                    exp_raw = str(nfs_cls.listExportsJson(ip) or "{}")
                    exp_obj = json.loads(exp_raw)
                    if exp_obj.get("ok") and exp_obj.get("exports"):
                        exps_found = [str(x).strip() for x in exp_obj.get("exports") if str(x).strip()]
                        if exps_found:
                            used_exp = exps_found[0]
                            self.nas_exports = exps_found
                            self.nas_export_idx = 0
                    if not used_exp:
                        err_m = exp_obj.get("error") or (
                            f"Brak ścieżki udziału NFS dla {ip} oraz serwer nie zwrócił listy eksportów.\n\n"
                            "Naciśnij [CZERW] (Ustawienia) i wpisz ścieżkę udziału (np. /volume1/Filmy)."
                        )
                        Clock.schedule_once(lambda dt: self._on_nas_loaded(rid, [], clean_sub, "", err_m, exp_obj.get("code") or "NO_SHARE"))
                        return

                raw_str = str(nfs_cls.listDirectoryJson(ip, int(port), used_exp, clean_sub, int(uid), int(gid)) or "{}")
                data = json.loads(raw_str)
                if not data.get("ok"):
                    code = str(data.get("code") or "ERR")
                    msg = str(data.get("error") or "Błąd połączenia z serwerem NAS (NFS).")
                    if code == "INSECURE":
                        msg += "\n\nPodpowiedź NAS (Synology/QNAP/Linux):\n• Włącz opcję \'insecure\' (zezwól na porty > 1024)\n• Dodaj IP telewizora do uprawnień NFS (odczyt)"
                    elif code == "ACCES":
                        msg += "\n\nPodpowiedź: sprawdź UID/GID (np. 0/0 lub Squash: mapuj wszystkich na admin/guest) w ustawieniach NFS na NAS."
                    Clock.schedule_once(lambda dt: self._on_nas_loaded(rid, [], clean_sub, used_exp, msg, code))
                    return

                norm_exp = str(data.get("export") or used_exp)
                norm_sub = str(data.get("path") or clean_sub).strip("/")
                entries = data.get("entries") or []
                items = []
                if norm_sub:
                    parent_sub = norm_sub.rsplit("/", 1)[0] if "/" in norm_sub else ""
                    items.append({
                        "kind": "parent",
                        "is_nas": True,
                        "title": "..  Katalog nadrzędny",
                        "dirname": parent_sub,
                    })

                dirs_list = []
                bd_iso_list = []
                files_list = []
                has_bdmv_dir = False
                has_playlist_dir = False
                has_clipinf_dir = False
                has_video_ts_dir = False
                has_video_ts_ifo = False
                for ent in entries:
                    if not isinstance(ent, dict):
                        continue
                    name = str(ent.get("name") or "").strip()
                    if not name or name.startswith(".") or name in ("@eaDir", "#recycle", "$RECYCLE.BIN", "System Volume Information"):
                        continue
                    etype = ent.get("type")
                    child_rel = f"{norm_sub}/{name}" if norm_sub else name
                    if etype == "dir":
                        up = name.upper()
                        if up == "BDMV":
                            has_bdmv_dir = True
                        elif up == "PLAYLIST":
                            has_playlist_dir = True
                        elif up == "CLIPINF":
                            has_clipinf_dir = True
                        elif up == "VIDEO_TS":
                            has_video_ts_dir = True
                        dirs_list.append({
                            "kind": "dir",
                            "is_nas": True,
                            "title": name,
                            "dirname": child_rel,
                        })
                    elif etype == "file":
                        low = name.lower()
                        fsize = int(ent.get("size") or 0)
                        mtime = int(ent.get("mtime") or 0)
                        if low == "video_ts.ifo":
                            has_video_ts_ifo = True
                        if low.endswith(".iso"):
                            title = os.path.splitext(name)[0] or name
                            bd_iso_list.append({
                                "kind": "bd_iso",
                                "is_nas": True,
                                "is_iso": True,
                                "title": title,
                                "disc_title": title,
                                "channel": f"NAS ({ip})",
                                "description": f"Obraz płyty ISO (Blu-ray / DVD): {norm_exp}/{child_rel}",
                                "filename": f"nfs://{ip}:{port}{norm_exp}/{child_rel}",
                                "rel_path": child_rel,
                                "export_path": norm_exp,
                                "begin_ts": mtime,
                                "filesize": fsize,
                                "filesize_readable": _fmt_filesize(fsize),
                                "media_badge": "ISO",
                            })
                            continue
                        if not low.endswith(NAS_VIDEO_EXTS):
                            continue
                        badge = _infer_media_badge(name, is_default_dir=False)
                        title = os.path.splitext(name)[0] or name
                        full_key = f"nfs://{ip}:{port}{norm_exp}/{child_rel}"
                        nfs_uri = str(nfs_cls.buildNfsUri(ip, int(port), norm_exp, child_rel, int(uid), int(gid)) or "")
                        files_list.append({
                            "kind": "movie",
                            "is_nas": True,
                            "is_default_dir": False,
                            "title": title,
                            "channel": f"NAS ({ip})",
                            "description": f"Plik NFSv3: {norm_exp}/{child_rel}",
                            "filename": full_key,
                            "nfs_uri": nfs_uri,
                            "rel_path": child_rel,
                            "export_path": norm_exp,
                            "sref": "",
                            "begin_ts": mtime,
                            "length_str": "",
                            "dur_sec": 0,
                            "filesize": fsize,
                            "filesize_readable": _fmt_filesize(fsize),
                            "media_badge": badge,
                        })

                if has_bdmv_dir or (has_playlist_dir and has_clipinf_dir):
                    disc_rel = norm_sub
                    if not has_bdmv_dir and disc_rel.upper().endswith("BDMV"):
                        disc_rel = disc_rel[:-4].rstrip("/")
                    disc_lbl = os.path.basename(disc_rel.rstrip("/")) or os.path.basename(norm_exp.rstrip("/")) or "Blu-ray BDMV"
                    items.append({
                        "kind": "bd_bdmv",
                        "is_nas": True,
                        "is_iso": False,
                        "title": f"» Otwórz płytę Blu-ray: {disc_lbl}",
                        "disc_title": disc_lbl,
                        "dirname": disc_rel,
                        "rel_path": disc_rel,
                        "export_path": norm_exp,
                        "channel": f"NAS ({ip})",
                        "description": f"Struktura Blu-ray BDMV po NFSv3: {norm_exp}/{disc_rel}",
                        "media_badge": "BDMV",
                    })
                elif has_video_ts_dir or has_video_ts_ifo:
                    disc_rel = norm_sub
                    if not has_video_ts_dir and disc_rel.upper().endswith("VIDEO_TS"):
                        disc_rel = disc_rel[:-8].rstrip("/")
                    disc_lbl = os.path.basename(disc_rel.rstrip("/")) or os.path.basename(norm_exp.rstrip("/")) or "DVD VIDEO_TS"
                    items.append({
                        "kind": "dvd_folder",
                        "is_nas": True,
                        "is_iso": False,
                        "title": f"» Otwórz płytę DVD: {disc_lbl}",
                        "disc_title": disc_lbl,
                        "dirname": disc_rel,
                        "rel_path": disc_rel,
                        "export_path": norm_exp,
                        "channel": f"NAS ({ip})",
                        "description": f"Struktura DVD VIDEO_TS po NFSv3: {norm_exp}/{disc_rel}",
                        "media_badge": "DVD",
                    })

                dirs_list.sort(key=lambda x: x["title"].lower())
                bd_iso_list.sort(key=lambda x: x["title"].lower())
                files_list.sort(key=lambda x: x["title"].lower())
                items.extend(dirs_list)
                items.extend(bd_iso_list)
                items.extend(files_list)
                Clock.schedule_once(lambda dt: self._on_nas_loaded(rid, items, norm_sub, norm_exp, "", ""))
            except Exception as e:
                err_txt = f"Wyjątek klienta NFSv3: {e}"
                Clock.schedule_once(lambda dt: self._on_nas_loaded(rid, [], clean_sub, used_exp, err_txt, "ERR"))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_nas_loaded(self, rid, items, used_sub, used_exp, err, err_code):
        if rid != self._req_id:
            return
        if used_exp:
            self.nas_active_export = used_exp
        self.nas_current_subpath = used_sub or ""
        self.nas_items = items
        self.nas_last_error = err or ""
        self.nas_last_error_code = err_code or ""
        self.sel_idx = 0
        for idx_i, x_i in enumerate(items):
            if x_i.get("kind") in ("bd_bdmv", "dvd_folder"):
                self.sel_idx = idx_i
                break
        self.top_idx = 0
        if err:
            first_line = err.splitlines()[0].strip()
            self.status_lbl.text = first_line[:95]
            self.status_lbl.color = self.COLOR_RED
        else:
            self.status_lbl.color = self.theme.color("accent") if self.theme else (0.40, 0.78, 0.96, 1)
            mc = sum(1 for x in items if x.get("kind") == "movie")
            bc = sum(1 for x in items if x.get("kind") in ("bd_iso", "bd_bdmv", "dvd_folder"))
            dc = sum(1 for x in items if x.get("kind") == "dir")
            if bc > 0:
                self.status_lbl.text = f"NAS (NFS): {bc} BD/DVD, {mc} wideo, {dc} folderów"
            else:
                self.status_lbl.text = f"NAS (NFS): {mc} plików wideo, {dc} folderów"
        self._refresh_tabs_ui()
        self._render_list()
        self._render_details()

    def _cycle_nas_export(self):
        ncfg = self._get_nas_cfg()
        ip = ncfg["ip"]
        if not ip or not _is_valid_ipv4_simple(ip):
            self.status_lbl.text = "Najpierw wpisz poprawny IP serwera NAS w Ustawieniach [CZERW]."
            return
        if len(self.nas_exports) > 1:
            self.nas_export_idx = (self.nas_export_idx + 1) % len(self.nas_exports)
            self.nas_dir_stack.clear()
            self._fetch_nas_dir("", export_override=self.nas_exports[self.nas_export_idx])
            return
        nfs_cls = self._get_nfs_client_cls()
        if not nfs_cls:
            self.status_lbl.text = "Lista udziałów NFS dostępna tylko na Android TV."
            return
        self.status_lbl.text = f"Pobieram listę udziałów NFS z {ip}..."

        def _worker():
            try:
                raw = str(nfs_cls.listExportsJson(ip) or "{}")
                obj = json.loads(raw)
                exps = [str(x).strip() for x in (obj.get("exports") or []) if str(x).strip()] if obj.get("ok") else []
                err_m = "" if obj.get("ok") else str(obj.get("error") or "Nie udało się pobrać listy udziałów NFS.")
            except Exception as e:
                exps, err_m = [], f"Błąd odczytu udziałów: {e}"

            def _done(dt):
                if err_m:
                    self.status_lbl.text = err_m[:95]
                    return
                if not exps:
                    self.status_lbl.text = "Serwer NAS nie udostępnił listy eksportów NFS."
                    return
                self.nas_exports = exps
                cur = (self.nas_active_export or ncfg["share"] or "").strip()
                if cur in exps and len(exps) > 1:
                    self.nas_export_idx = (exps.index(cur) + 1) % len(exps)
                else:
                    self.nas_export_idx = 0
                chosen = exps[self.nas_export_idx]
                self.nas_dir_stack.clear()
                self._fetch_nas_dir("", export_override=chosen)
            Clock.schedule_once(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _on_yellow_action(self):
        if self.active_tab == "nas":
            self.nas_dir_stack.clear()
            self._fetch_nas_dir("")
            return
        primary, backup = self._get_decoder_pair()
        if not primary or not backup:
            self.status_lbl.text = "Brak skonfigurowanego dekodera zapasowego w Ustawieniach."
            return
        cur_is_backup = bool(self._active_profile.get("is_backup")) if self._active_profile else (self._decoder_choice == "backup")
        if cur_is_backup:
            self._decoder_choice = "primary"
            self._active_profile = primary
            label = f"PODSTAWOWY ({primary['ip']})"
        else:
            self._decoder_choice = "backup"
            self._active_profile = backup
            label = f"ZAPASOWY ({backup['ip']})"

        self.dir_stack.clear()
        self.current_dir = ""
        self.locations = []
        self.loc_idx = 0
        self.movies_items = []
        self.timers_items = []
        self.sel_idx = 0
        self.top_idx = 0
        self.hdd_lbl.text = "Dysk: sprawdzanie..."
        self.dir_lbl.text = ""
        self.status_lbl.text = f"Przełączono na dekoder {label}..."
        self._refresh_tabs_ui()
        self._render_list()
        self._render_details()
        self._fetch_hdd_and_locations()
        self.refresh_current_tab()

    def _on_blue_action(self):
        if self.active_tab == "nas":
            self._fetch_nas_dir(self.nas_current_subpath, clear_cache=True)
            return
        self._fetch_hdd_and_locations()
        self.refresh_current_tab()

    def on_pre_enter(self):
        self.video_backend.hide()

    def open_tab(self, tab="movies"):
        self.active_tab = tab if tab in ("movies", "nas", "timers") else "movies"
        self.sel_idx = 0
        self.top_idx = 0
        self._refresh_tabs_ui()
        self.refresh_current_tab()
        if self.active_tab != "nas":
            self._fetch_hdd_and_locations()

    def set_tab(self, tab):
        if tab not in ("movies", "nas", "timers"):
            return
        self.active_tab = tab
        self.sel_idx = 0
        self.top_idx = 0
        self._refresh_tabs_ui()
        self.refresh_current_tab()
        if tab != "nas" and not self.locations:
            self._fetch_hdd_and_locations()

    def go_back(self):
        app = App.get_running_app()
        if app and app.root:
            app.root.current = "main"

    def _current_items(self):
        if self.active_tab == "movies":
            return self.movies_items
        if self.active_tab == "nas":
            return self.nas_items
        return self.timers_items

    def refresh_current_tab(self):
        if self.active_tab == "movies":
            self._fetch_movies(self.current_dir)
        elif self.active_tab == "nas":
            self._fetch_nas_dir(self.nas_current_subpath)
        else:
            self._fetch_timers()

    def _fetch_hdd_and_locations(self):
        self._meta_req_id += 1
        mrid = self._meta_req_id
        profiles = self._get_target_profiles()
        if not profiles:
            self.hdd_lbl.text = "Dysk: brak dekodera"
            return

        def _worker():
            hdd_txt = ""
            locs = []
            default_loc = ""
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                try:
                    req = self.make_req_fn(f"{base}/api/getlocations", profile=prof)
                    with urllib.request.urlopen(req, timeout=5) as r:
                        loc_payload = json.loads(r.read().decode("utf-8", "replace"))
                    locs = [str(x).strip() for x in (loc_payload.get("locations") or []) if str(x).strip()]
                    default_loc = str(loc_payload.get("default") or "").strip()
                except Exception:
                    pass
                try:
                    req2 = self.make_req_fn(f"{base}/api/about", profile=prof)
                    with urllib.request.urlopen(req2, timeout=5) as r2:
                        about = json.loads(r2.read().decode("utf-8", "replace"))
                    hdds = (about.get("info") or {}).get("hdd") or about.get("hdd") or []
                    if isinstance(hdds, list) and hdds:
                        h0 = hdds[0]
                        cap = self.clean_text_fn(h0.get("capacity") or "", single_line=True)
                        free = self.clean_text_fn(h0.get("free") or "", single_line=True)
                        model = self.clean_text_fn(h0.get("model") or "HDD", single_line=True)
                        if free and cap:
                            hdd_txt = f"{model}: wolne {free} / {cap}"
                        elif free:
                            hdd_txt = f"{model}: wolne {free}"
                except Exception:
                    pass
                if locs or hdd_txt or default_loc:
                    break
            Clock.schedule_once(lambda dt: self._on_meta_loaded(mrid, locs, default_loc, hdd_txt))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_meta_loaded(self, mrid, locs, default_loc, hdd_txt):
        if mrid != self._meta_req_id:
            return
        if default_loc:
            self.default_location = default_loc
        elif locs:
            self.default_location = locs[0]
        if locs:
            self.locations = locs
            if not self.current_dir:
                self.current_dir = self.default_location or locs[0]
                self.dir_lbl.text = self.current_dir
            else:
                cur_n = _norm_dir_path(self.current_dir)
                for idx, loc in enumerate(locs):
                    if _norm_dir_path(loc) == cur_n:
                        self.loc_idx = idx
                        break
        # Zaktualizuj flagi REC/MKV/XVID dla już wczytanych plików, jeśli zmieniło się default_location
        if self.movies_items:
            changed = False
            for it in self.movies_items:
                if it.get("kind") != "movie":
                    continue
                is_def = _is_default_movie_location(it.get("filename", ""), self.current_dir, self.default_location)
                new_badge = _infer_media_badge(it.get("filename", ""), is_default_dir=is_def)
                if it.get("media_badge") != new_badge or it.get("is_default_dir") != is_def:
                    it["is_default_dir"] = is_def
                    it["media_badge"] = new_badge
                    changed = True
            if changed and self.active_tab == "movies":
                self._render_list()
                self._render_details()
        self.hdd_info_text = hdd_txt or "Dysk: brak danych HDD"
        self.hdd_lbl.text = self.hdd_info_text

    def _fetch_movies(self, dirname=""):
        self._req_id += 1
        rid = self._req_id
        self.status_lbl.text = "Pobieram listę nagrań z dekodera..."
        profiles = self._get_target_profiles()
        default_dir_snap = self.default_location or "/media/hdd/movie/"

        def _worker():
            items = []
            used_dir = dirname
            used_prof = None
            err = ""
            if not profiles:
                err = "Brak skonfigurowanego adresu IP dekodera."
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                q = f"?dirname={urllib.parse.quote(dirname, safe='')}" if dirname else ""
                url = f"{base}/api/movielist{q}"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=10) as r:
                        data = json.loads(r.read().decode("utf-8", "replace"))
                    used_prof = prof
                    used_dir = str(data.get("directory") or dirname or "/hdd/movie/")
                    # Podkatalogi
                    bookmarks = data.get("bookmarks") or []
                    if self.dir_stack:
                        items.append({
                            "kind": "parent",
                            "title": "..  (Katalog nadrzędny)",
                            "dirname": self.dir_stack[-1],
                        })
                    for bdir in bookmarks:
                        bd = str(bdir).strip()
                        if not bd:
                            continue
                        full_sub = bd if bd.startswith("/") else os.path.join(used_dir.rstrip("/"), bd)
                        if full_sub.rstrip("/") == used_dir.rstrip("/"):
                            continue
                        items.append({
                            "kind": "dir",
                            "title": os.path.basename(full_sub.rstrip("/")) or full_sub,
                            "dirname": full_sub.rstrip("/") + "/",
                        })
                    for mv in (data.get("movies") or []):
                        if not isinstance(mv, dict):
                            continue
                        fname = str(mv.get("filename") or "")
                        sref = str(mv.get("serviceref") or "")
                        title = self.clean_text_fn(mv.get("eventname") or os.path.basename(fname) or "Nagranie", single_line=True)
                        ch = self.clean_text_fn(mv.get("servicename") or "", single_line=True)
                        desc = self.clean_text_fn(mv.get("descriptionExtended") or mv.get("description") or "", single_line=False)
                        fsize = int(mv.get("filesize") or 0)
                        is_def_dir = _is_default_movie_location(fname, used_dir, default_dir_snap)
                        ext = os.path.splitext(fname)[1].lstrip(".").upper()
                        is_def_ts = is_def_dir and ext in ("TS", "M2TS", "")
                        media_badge = _infer_media_badge(fname, is_default_dir=is_def_dir)
                        raw_length_str = str(mv.get("length") or "").strip()
                        dur_sec = _parse_openwebif_length_sec(raw_length_str, is_default_ts=is_def_ts, filesize=fsize)
                        clean_len_str = _fmt_duration_hms(dur_sec) if dur_sec > 0 else ""
                        items.append({
                            "kind": "movie",
                            "title": title,
                            "channel": ch,
                            "description": desc,
                            "filename": fname,
                            "sref": sref,
                            "begin_ts": int(mv.get("recordingtime") or 0),
                            "length_str": clean_len_str,
                            "dur_sec": dur_sec,
                            "filesize": fsize,
                            "filesize_readable": str(mv.get("filesize_readable") or _fmt_filesize(fsize)),
                            "is_default_dir": is_def_dir,
                            "media_badge": media_badge,
                        })
                    items_dirs = [x for x in items if x["kind"] != "movie"]
                    items_movies = sorted([x for x in items if x["kind"] == "movie"],
                                          key=lambda x: x.get("begin_ts", 0), reverse=True)
                    items = items_dirs + items_movies
                    err = ""
                    break
                except urllib.error.HTTPError as e:
                    err = f"Błąd 401 ({prof['ip']}): sprawdź login OpenWebif" if e.code == 401 else f"Błąd HTTP {e.code} ({prof['ip']})"
                except Exception as e:
                    err = f"Błąd pobierania nagrań ({prof['ip']}): {e}"
            Clock.schedule_once(lambda dt: self._on_movies_loaded(rid, items, used_dir, used_prof, err))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_movies_loaded(self, rid, items, used_dir, used_prof, err):
        if rid != self._req_id or self.active_tab != "movies":
            return
        if used_prof is not None:
            self._active_profile = used_prof
        self.current_dir = used_dir
        self.dir_lbl.text = used_dir or "/hdd/movie/"
        self.movies_items = items
        self.sel_idx = 0
        self.top_idx = 0
        if err:
            self.status_lbl.text = err
        else:
            cnt = sum(1 for x in items if x.get("kind") == "movie")
            tag = f" [ZAPAS {used_prof['ip']}]" if (used_prof and used_prof.get("is_backup")) else (f" [{used_prof['ip']}]" if used_prof else "")
            self.status_lbl.text = f"Załadowano {cnt} nagrań{tag}  •  OK = Odtwórz" if cnt else f"Brak nagrań w {used_dir}{tag}"
        self._refresh_tabs_ui()
        self._render_list()
        self._render_details()

    def _fetch_timers(self):
        self._req_id += 1
        rid = self._req_id
        self.status_lbl.text = "Pobieram listę timerów..."
        profiles = self._get_target_profiles()

        def _worker():
            timers = []
            used_prof = None
            err = ""
            if not profiles:
                err = "Brak skonfigurowanego adresu IP dekodera."
            for prof in profiles:
                base = f"http://{prof['ip']}:{prof['web_port']}"
                try:
                    req = self.make_req_fn(f"{base}/api/timerlist", profile=prof)
                    with urllib.request.urlopen(req, timeout=8) as r:
                        data = json.loads(r.read().decode("utf-8", "replace"))
                    used_prof = prof
                    for tm_raw in (data.get("timers") or []):
                        if not isinstance(tm_raw, dict):
                            continue
                        timers.append({
                            "kind": "timer",
                            "name": self.clean_text_fn(tm_raw.get("name") or "Timer", single_line=True),
                            "channel": self.clean_text_fn(tm_raw.get("servicename") or "", single_line=True),
                            "sref": str(tm_raw.get("serviceref") or ""),
                            "description": self.clean_text_fn(tm_raw.get("description") or "", single_line=False),
                            "begin": int(tm_raw.get("begin") or 0),
                            "end": int(tm_raw.get("end") or 0),
                            "duration": int(tm_raw.get("duration") or 0),
                            "disabled": bool(tm_raw.get("disabled", 0)),
                            "justplay": int(tm_raw.get("justplay") or 0),
                            "state": int(tm_raw.get("state") or 0),  # 0=waiting, 1=prep, 2=running, 3=ended
                            "dirname": ("" if str(tm_raw.get("dirname") or "").strip() in ("", "None", "null") else str(tm_raw.get("dirname")).strip()),
                        })
                    timers.sort(key=lambda x: (x.get("state") == 3, x.get("begin", 0)))
                    err = ""
                    break
                except urllib.error.HTTPError as e:
                    err = f"Błąd 401 ({prof['ip']}): sprawdź login OpenWebif" if e.code == 401 else f"Błąd HTTP {e.code} ({prof['ip']})"
                except Exception as e:
                    err = f"Błąd pobierania timerów ({prof['ip']}): {e}"
            Clock.schedule_once(lambda dt: self._on_timers_loaded(rid, timers, used_prof, err))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_timers_loaded(self, rid, timers, used_prof, err):
        if rid != self._req_id or self.active_tab != "timers":
            return
        if used_prof is not None:
            self._active_profile = used_prof
        self.timers_items = timers
        self.sel_idx = max(0, min(self.sel_idx, max(0, len(timers) - 1)))
        self._ensure_visible()
        if err:
            self.status_lbl.text = err
        else:
            tag = f" [ZAPAS {used_prof['ip']}]" if (used_prof and used_prof.get("is_backup")) else (f" [{used_prof['ip']}]" if used_prof else "")
            self.status_lbl.text = f"Timerów: {len(timers)}{tag}  •  OK = Wł/Wył" if timers else f"Brak zaplanowanych timerów{tag}."
        self._refresh_tabs_ui()
        self._render_list()
        self._render_details()

    def _ensure_visible(self):
        items = self._current_items()
        if not items:
            self.top_idx = 0
            return
        if self.sel_idx < self.top_idx:
            self.top_idx = self.sel_idx
        elif self.sel_idx >= self.top_idx + self.VISIBLE_ROWS:
            self.top_idx = self.sel_idx - self.VISIBLE_ROWS + 1
        self.top_idx = max(0, min(self.top_idx, max(0, len(items) - self.VISIBLE_ROWS)))

    def _render_list(self):
        items = self._current_items()
        tm = self.theme
        acc = tm.color("accent") if tm else (0.40, 0.78, 0.96, 1)
        acc2 = tm.color("accent_secondary") if tm else (0.34, 0.80, 0.62, 1)
        warn = tm.color("warning") if tm else (1.0, 0.80, 0.30, 1)
        err = tm.color("error") if tm else (0.95, 0.35, 0.35, 1)
        muted = tm.color("text_muted") if tm else (0.48, 0.52, 0.58, 1)
        t_pri = tm.hex_color("text_primary") if tm else "#F2F5FA"
        t_sec = tm.hex_color("text_secondary") if tm else "#A8B3C2"
        t_acc = tm.hex_color("accent") if tm else "#5CC8FF"

        for slot in range(self.VISIBLE_ROWS):
            idx = self.top_idx + slot
            rw = self.row_widgets[slot]
            if idx >= len(items):
                rw.bind_empty()
                continue
            it = items[idx]
            sel = (idx == self.sel_idx)
            kind = it.get("kind")

            if kind == "parent":
                rw.bind_entry("[W GÓRĘ]", warn, f"[color={t_acc if sel else t_pri}][b]..  Katalog nadrzędny[/b][/color]", "", sel, tm)
            elif kind == "dir":
                rw.bind_entry("[KATALOG]", acc, f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['title'])}[/b][/color]", "Folder", sel, tm)
            elif kind == "bd_bdmv":
                rw.bind_entry("[BDMV]", acc2, f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['title'])}[/b][/color]", "Blu-ray BDMV", sel, tm)
            elif kind == "dvd_folder":
                rw.bind_entry("[DVD]", acc2, f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['title'])}[/b][/color]", "DVD VIDEO_TS", sel, tm)
            elif kind == "bd_iso":
                sz_m = it.get("filesize_readable") or "Obraz ISO"
                rw.bind_entry("[ISO]", warn, f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['title'])}[/b][/color]", sz_m, sel, tm)
            elif kind == "movie":
                fname = it.get("filename")
                res_rec = self.resume_store.get(fname) if self.resume_store else None
                stored_dur_ms = self.resume_store.get_duration_ms(fname) if (self.resume_store and hasattr(self.resume_store, "get_duration_ms")) else 0
                eff_dur_sec = int(it.get("dur_sec") or 0)
                if eff_dur_sec <= 0 and stored_dur_ms >= 1000:
                    eff_dur_sec = int(stored_dur_ms // 1000)
                prog = None
                if res_rec:
                    dur_ms = int(res_rec.get("dur_ms") or 0) or (eff_dur_sec * 1000)
                    if dur_ms > 0:
                        prog = min(1.0, float(res_rec["pos_ms"]) / float(dur_ms))
                m_badge = it.get("media_badge") or "REC"
                badge = "WZNÓW" if prog else m_badge
                bcol = acc2 if prog else (acc if m_badge == "REC" else warn)
                ch_part = f"  [color={t_sec}]• {escape_markup(it['channel'])}[/color]" if it.get("channel") else ""
                title_mk = f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['title'])}[/b][/color]{ch_part}"
                meta = it.get("length_str") or (_fmt_duration_hms(eff_dur_sec) if eff_dur_sec > 0 else "")
                if it.get("filesize_readable"):
                    meta = f"{meta}  •  {it['filesize_readable']}" if meta else it["filesize_readable"]
                rw.bind_entry(badge, bcol, title_mk, meta, sel, tm, prog_frac=prog, picon_manager=self.picon_manager, picon_sref="", picon_channel=it.get("channel", ""))
            elif kind == "timer":
                state = it.get("state", 0)
                if it.get("disabled"):
                    badge, bcol = "WYŁ", muted
                elif state == 2:
                    badge, bcol = "● NAGRYWA", err
                elif state == 3:
                    badge, bcol = "KONIEC", acc2
                else:
                    badge, bcol = ("ZAP" if it.get("justplay") else "OCZEKUJE"), (warn if it.get("justplay") else acc)
                ch_part = f"  [color={t_sec}]• {escape_markup(it['channel'])}[/color]" if it.get("channel") else ""
                title_mk = f"[color={t_acc if sel else t_pri}][b]{escape_markup(it['name'])}[/b][/color]{ch_part}"
                meta = f"{_fmt_ts_short(it['begin'])}–{_fmt_ts_hm(it['end'])}" if it.get("begin") else ""
                rw.bind_entry(badge, bcol, title_mk, meta, sel, tm, picon_manager=self.picon_manager, picon_sref=it.get("sref", ""), picon_channel=it.get("channel", ""))

        self._update_scrollbar()

    def _render_details(self):
        items = self._current_items()
        if not items or self.sel_idx >= len(items):
            if self.active_tab == "nas" and self.nas_last_error:
                err_titles = {
                    "NO_IP": "BRAK ADRESU IP NAS (NFS)",
                    "BAD_IP": "BŁĘDNY ADRES IP NAS",
                    "NO_SHARE": "BRAK ŚCIEŻKI UDZIAŁU NFS",
                    "INSECURE": "ODMOWA DOSTĘPU NFS (INSECURE)",
                    "NOENT": "NIE ZNALEZIONO UDZIAŁU NFS",
                    "ACCES": "BRAK UPRAWNIEŃ ODCZYTU NFS",
                    "CONN": "SERWER NAS NIEOSIĄGALNY",
                    "TIMEOUT": "PRZEKROCZONO CZAS POŁĄCZENIA NAS",
                    "DESKTOP": "KLIENT NFSv3 (ANDROID TV)",
                }
                self.det_title_lbl.text = err_titles.get(self.nas_last_error_code, "BŁĄD POŁĄCZENIA NAS (NFS)")
                self.det_meta_lbl.text = f"Kod: {self.nas_last_error_code or 'ERR'}  •  [CZERW] Ustawienia  •  [NIEB] Ponów"
                self.det_resume_bar.set_progress(0.0, visible=False)
                self.det_resume_lbl.text = ""
                self.det_desc_lbl.text = self.nas_last_error
                return
            self.det_title_lbl.text = "Brak plików wideo w folderze" if self.active_tab == "nas" else "Brak elementów"
            self.det_meta_lbl.text = self.dir_lbl.text if self.active_tab == "nas" else ""
            self.det_resume_bar.set_progress(0.0, visible=False)
            self.det_resume_lbl.text = ""
            self.det_desc_lbl.text = (
                "Obsługiwane formaty: MKV, MP4, AVI, TS, M2TS, VOB, MOV, WEBM, Blu-ray (BDMV/ISO), DVD (VIDEO_TS/ISO).\n"
                "Użyj [ZIEL] aby zmienić udział NFS, [CZERW] aby otworzyć Ustawienia lub [NIEB] aby odświeżyć."
                if self.active_tab == "nas"
                else "Użyj ◄► aby zmienić zakładkę lub NIEBIESKI aby odświeżyć."
            )
            return

        it = items[self.sel_idx]
        kind = it.get("kind")
        if kind in ("parent", "dir"):
            self.det_title_lbl.text = it.get("title", "")
            self.det_meta_lbl.text = it.get("dirname", "")
            self.det_resume_bar.set_progress(0.0, visible=False)
            self.det_resume_lbl.text = ""
            self.det_desc_lbl.text = "Naciśnij OK, aby otworzyć katalog."
            return
        if kind in ("bd_iso", "bd_bdmv", "dvd_folder"):
            self.det_title_lbl.text = it.get("disc_title") or it.get("title", "")
            if kind == "dvd_folder":
                m_parts = ["DVD VIDEO_TS (NFSv3)"]
                r_lbl = "Natywny player DVD-Video (VIDEO_TS.IFO / VTS_xx_0.IFO • .VOB)"
            elif kind == "bd_iso":
                m_parts = ["OBRAZ PŁYTY ISO (Blu-ray / DVD)"]
                r_lbl = "Auto-detekcja Blu-ray (UDF 2.50) lub DVD-Video (UDF 1.02 / ISO-9660)"
            else:
                m_parts = ["BLU-RAY BDMV (NFSv3)"]
                r_lbl = "Natywny player Blu-ray (UDF 2.50 / BDMV • .mpls / .clpi)"
            if it.get("filesize_readable"):
                m_parts.append(it["filesize_readable"])
            if it.get("begin_ts"):
                m_parts.append(_fmt_ts_short(it["begin_ts"]))
            self.det_meta_lbl.text = "  •  ".join(m_parts)
            self.det_resume_bar.set_progress(0.0, visible=False)
            self.det_resume_lbl.text = r_lbl
            self.det_desc_lbl.text = (
                f"{it.get('description', '')}\n\n"
                "Naciśnij OK, aby otworzyć okno płyty — wybrać tytuł lub rozdział, "
                "podejrzeć ścieżki Audio/Napisy i uruchomić bezpośrednie odtwarzanie po NFSv3."
            )
            return

        if kind == "movie":
            self.det_title_lbl.text = it.get("title", "")
            parts = []
            if it.get("channel"):
                parts.append(it["channel"])
            if it.get("begin_ts"):
                parts.append(_fmt_ts_short(it["begin_ts"]))
            fname = it.get("filename")
            stored_dur_ms = self.resume_store.get_duration_ms(fname) if (self.resume_store and hasattr(self.resume_store, "get_duration_ms")) else 0
            eff_dur_sec = int(it.get("dur_sec") or 0)
            if eff_dur_sec <= 0 and stored_dur_ms >= 1000:
                eff_dur_sec = int(stored_dur_ms // 1000)
            m_badge = it.get("media_badge") or "REC"
            if m_badge != "REC":
                parts.insert(0, m_badge)
            dur_txt = it.get("length_str") or (_fmt_duration_hms(eff_dur_sec) if eff_dur_sec > 0 else "")
            if dur_txt:
                parts.append(dur_txt)
            if it.get("filesize_readable"):
                parts.append(it["filesize_readable"])
            self.det_meta_lbl.text = "  •  ".join(parts)

            res_rec = self.resume_store.get(fname) if self.resume_store else None
            if res_rec:
                pos_s = int(res_rec.get("pos_ms", 0)) // 1000
                dur_s = (int(res_rec.get("dur_ms", 0)) // 1000) or eff_dur_sec
                frac = min(1.0, float(pos_s) / float(dur_s)) if dur_s > 0 else 0.0
                self.det_resume_bar.set_progress(frac, visible=True)
                self.det_resume_lbl.text = f"Zapisana pozycja: {_fmt_duration_hms(pos_s)}" + (f" / {_fmt_duration_hms(dur_s)}" if dur_s else "")
            else:
                self.det_resume_bar.set_progress(0.0, visible=False)
                self.det_resume_lbl.text = ""

            self.det_desc_lbl.text = it.get("description") or it.get("filename") or "Brak opisu nagrania."
        elif kind == "timer":
            self.det_title_lbl.text = it.get("name", "")
            t_type = "ZAP (przełącz)" if it.get("justplay") else "REC (nagrywanie)"
            st_map = {0: "Oczekuje", 1: "Przygotowanie", 2: "Nagrywa", 3: "Zakończony"}
            st_txt = "Wyłączony" if it.get("disabled") else st_map.get(it.get("state", 0), "Aktywny")
            dur_min = max(0, (it.get("end", 0) - it.get("begin", 0)) // 60)
            self.det_meta_lbl.text = f"{it.get('channel', '')}  •  {t_type}  •  {st_txt}\n{_fmt_ts_short(it['begin'])} – {_fmt_ts_hm(it['end'])} ({dur_min} min)"
            self.det_resume_bar.set_progress(0.0, visible=False)
            dn = (it.get("dirname") or "").strip()
            self.det_resume_lbl.text = "" if dn in ("", "None", "null") else dn
            self.det_desc_lbl.text = it.get("description") or "OK = włącz/wyłącz timer  •  CZERWONY = usuń  •  ŻÓŁTY = zmień dekoder"

    def _update_scrollbar(self, *args):
        self._sb_track.pos, self._sb_track.size = self.scrollbar.pos, self.scrollbar.size
        total = len(self._current_items())
        if total <= self.VISIBLE_ROWS:
            self._sb_thumb.pos, self._sb_thumb.size = self.scrollbar.pos, self.scrollbar.size
            return
        th = max(dp(24), self.scrollbar.height * (self.VISIBLE_ROWS / float(total)))
        frac = self.top_idx / float(max(1, total - self.VISIBLE_ROWS))
        ty = self.scrollbar.top - th - frac * (self.scrollbar.height - th)
        self._sb_thumb.pos, self._sb_thumb.size = (self.scrollbar.x, ty), (self.scrollbar.width, th)

    def _on_list_scroll(self, widget, touch):
        items = self._current_items()
        if not self.list_panel.collide_point(*touch.pos) or not items or not touch.is_mouse_scrolling:
            return False
        step = -3 if touch.button == "scrollup" else 3 if touch.button == "scrolldown" else 0
        if step:
            self.top_idx = max(0, min(self.top_idx + step, max(0, len(items) - self.VISIBLE_ROWS)))
            self._render_list()
            return True
        return False

    def _on_row_clicked(self, slot):
        idx = self.top_idx + slot
        items = self._current_items()
        if idx >= len(items):
            return
        if idx == self.sel_idx:
            self._activate_selected()
        else:
            self.sel_idx = idx
            self._render_list()
            self._render_details()

    def move_selection(self, delta):
        items = self._current_items()
        if not items:
            return
        self.sel_idx = (self.sel_idx + delta) % len(items)
        self._ensure_visible()
        self._render_list()
        self._render_details()

    def _build_movie_stream_url(self, movie_item):
        if movie_item.get("is_nas") and movie_item.get("nfs_uri"):
            return movie_item["nfs_uri"]
        prof = self._active_profile
        if not prof:
            profs = self.get_profiles_fn()
            prof = profs[0] if profs else None
        if not prof:
            return ""
        fname = movie_item.get("filename") or ""
        if not fname:
            return ""
        q_file = urllib.parse.quote(fname, safe="/")
        u = prof.get("username") or ""
        p = prof.get("password") or ""
        auth_prefix = ""
        if u or p:
            auth_prefix = f"{urllib.parse.quote(u, safe='')}:{urllib.parse.quote(p, safe='')}@"
        return f"http://{auth_prefix}{prof['ip']}:{prof['web_port']}/file?file={q_file}"

    def _start_movie_playback(self, movie_item, start_pos_ms=0):
        app = App.get_running_app()
        url = self._build_movie_stream_url(movie_item)
        if not url:
            self.status_lbl.text = "Nie udało się zbudować adresu nagrania."
            return
        if app and hasattr(app, "play_recording_fullscreen"):
            app.play_recording_fullscreen(movie_item, url, start_pos_ms=start_pos_ms)

    def _activate_selected(self):
        items = self._current_items()
        if not items or self.sel_idx >= len(items):
            return
        it = items[self.sel_idx]
        kind = it.get("kind")

        if kind == "parent":
            if self.active_tab == "nas" or it.get("is_nas"):
                prev_sub = self.nas_dir_stack.pop() if self.nas_dir_stack else it.get("dirname", "")
                self._fetch_nas_dir(prev_sub)
                return
            prev_dir = self.dir_stack.pop() if self.dir_stack else ""
            self._fetch_movies(prev_dir)
            return
        if kind == "dir":
            if self.active_tab == "nas" or it.get("is_nas"):
                self.nas_dir_stack.append(self.nas_current_subpath)
                self._fetch_nas_dir(it.get("dirname", ""))
                return
            self.dir_stack.append(self.current_dir)
            self._fetch_movies(it.get("dirname", ""))
            return
        if kind in ("bd_iso", "bd_bdmv", "dvd_folder"):
            self._open_bluray_modal(it)
            return
        if kind == "movie":
            res_rec = self.resume_store.get(it.get("filename")) if self.resume_store else None
            if res_rec and int(res_rec.get("pos_ms", 0)) >= 30000:
                pos_ms = int(res_rec["pos_ms"])
                self._open_modal(ConfirmActionModal(
                    title="WZNÓW NAGRANIE",
                    message=f"{it.get('title', '')}\n\nZapisana pozycja: {_fmt_duration_hms(pos_ms // 1000)}\nWznowić od ostatniego momentu?",
                    yes_label="Wznów",
                    no_label="Od początku",
                    on_yes=lambda m=it, p=pos_ms: self._start_movie_playback(m, start_pos_ms=p),
                    on_no=lambda m=it: self._start_movie_playback(m, start_pos_ms=0),
                    theme=self.theme,
                ))
            else:
                self._start_movie_playback(it, start_pos_ms=0)
            return
        if kind == "timer":
            self._toggle_timer_status(it)

    def _open_modal(self, modal):
        if self.active_modal:
            try:
                self.active_modal.dismiss()
            except Exception:
                pass
        modal.bind(on_dismiss=lambda *a: setattr(self, "active_modal", None))
        self.active_modal = modal
        modal.open()

    def _on_green_action(self):
        if self.active_tab == "nas":
            self._cycle_nas_export()
            return
        if self.active_tab == "movies":
            if len(self.locations) > 1:
                self.loc_idx = (self.loc_idx + 1) % len(self.locations)
                self.dir_stack.clear()
                self._fetch_movies(self.locations[self.loc_idx])
            else:
                self.status_lbl.text = "Brak dodatkowych zakładek katalogów na dekoderze."
        else:
            self._open_modal(ConfirmActionModal(
                title="WYCZYŚĆ ZAKOŃCZONE TIMERY",
                message="Usunąć wszystkie zakończone timery z listy dekodera?",
                yes_label="Wyczyść",
                no_label="Anuluj",
                on_yes=self._cleanup_timers,
                theme=self.theme,
            ))

    def _on_red_action(self):
        if self.active_tab == "nas":
            self._open_nas_settings()
            return
        items = self._current_items()
        if not items or self.sel_idx >= len(items):
            return
        it = items[self.sel_idx]
        if it.get("kind") == "movie":
            self._open_modal(ConfirmActionModal(
                title="USUŃ NAGRANIE",
                message=f"Czy na pewno trwale usunąć nagranie z dysku?\n\n{it.get('title', '')}",
                yes_label="Usuń",
                no_label="Anuluj",
                on_yes=lambda m=it: self._delete_movie(m),
                danger=True,
                theme=self.theme,
            ))
        elif it.get("kind") == "timer":
            self._open_modal(ConfirmActionModal(
                title="USUŃ TIMER",
                message=f"Usunąć wybrany timer z dekodera?\n\n{it.get('name', '')}",
                yes_label="Usuń",
                no_label="Anuluj",
                on_yes=lambda t=it: self._delete_timer(t),
                danger=True,
                theme=self.theme,
            ))

    def _delete_movie(self, movie_item):
        sref = movie_item.get("sref") or ""
        if not sref:
            self.status_lbl.text = "Brak ServiceReference nagrania do usunięcia."
            return
        profs = [self._active_profile] if self._active_profile else self.get_profiles_fn()
        self.status_lbl.text = "Usuwam nagranie..."

        def _worker():
            ok, msg = False, "Nie udało się usunąć nagrania"
            for prof in profs:
                if not prof:
                    continue
                url = f"http://{prof['ip']}:{prof['web_port']}/api/moviedelete?sRef={urllib.parse.quote(sref, safe='')}"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=8) as r:
                        res = json.loads(r.read().decode("utf-8", "replace"))
                    ok = bool(res.get("result"))
                    msg = self.clean_text_fn(res.get("message") or ("Usunięto nagranie." if ok else msg), single_line=True)
                    break
                except Exception as e:
                    msg = f"Błąd usuwania: {e}"
            def _done(dt):
                if ok and self.resume_store:
                    self.resume_store.clear(movie_item.get("filename"))
                self.status_lbl.text = msg
                if ok:
                    self._fetch_movies(self.current_dir)
            Clock.schedule_once(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _toggle_timer_status(self, timer_item):
        profs = [self._active_profile] if self._active_profile else self.get_profiles_fn()
        self.status_lbl.text = "Zmieniam status timera..."

        def _worker():
            ok, msg = False, "Błąd zmiany statusu timera"
            params = urllib.parse.urlencode({
                "sRef": timer_item.get("sref", ""),
                "begin": timer_item.get("begin", 0),
                "end": timer_item.get("end", 0),
            })
            for prof in profs:
                if not prof:
                    continue
                url = f"http://{prof['ip']}:{prof['web_port']}/api/timertogglestatus?{params}"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        res = json.loads(r.read().decode("utf-8", "replace"))
                    ok = bool(res.get("result"))
                    msg = self.clean_text_fn(res.get("message") or ("Zmieniono status timera." if ok else msg), single_line=True)
                    break
                except Exception as e:
                    msg = f"Błąd: {e}"
            def _done(dt):
                self.status_lbl.text = msg
                if ok:
                    self._fetch_timers()
            Clock.schedule_once(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _delete_timer(self, timer_item):
        profs = [self._active_profile] if self._active_profile else self.get_profiles_fn()
        self.status_lbl.text = "Usuwam timer..."

        def _worker():
            ok, msg = False, "Błąd usuwania timera"
            params = urllib.parse.urlencode({
                "sRef": timer_item.get("sref", ""),
                "begin": timer_item.get("begin", 0),
                "end": timer_item.get("end", 0),
            })
            for prof in profs:
                if not prof:
                    continue
                url = f"http://{prof['ip']}:{prof['web_port']}/api/timerdelete?{params}"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        res = json.loads(r.read().decode("utf-8", "replace"))
                    ok = bool(res.get("result"))
                    msg = self.clean_text_fn(res.get("message") or ("Timer usunięty." if ok else msg), single_line=True)
                    break
                except Exception as e:
                    msg = f"Błąd: {e}"
            def _done(dt):
                self.status_lbl.text = msg
                if ok:
                    self._fetch_timers()
            Clock.schedule_once(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def _cleanup_timers(self):
        profs = [self._active_profile] if self._active_profile else self.get_profiles_fn()
        self.status_lbl.text = "Czyszczę zakończone timery..."

        def _worker():
            ok, msg = False, "Błąd czyszczenia timerów"
            for prof in profs:
                if not prof:
                    continue
                url = f"http://{prof['ip']}:{prof['web_port']}/api/timercleanup"
                try:
                    req = self.make_req_fn(url, profile=prof)
                    with urllib.request.urlopen(req, timeout=7) as r:
                        res = json.loads(r.read().decode("utf-8", "replace"))
                    ok = bool(res.get("result"))
                    msg = self.clean_text_fn(res.get("message") or ("Wyczyszczono zakończone timery." if ok else msg), single_line=True)
                    break
                except Exception as e:
                    msg = f"Błąd: {e}"
            def _done(dt):
                self.status_lbl.text = msg
                if ok:
                    self._fetch_timers()
            Clock.schedule_once(_done)

        threading.Thread(target=_worker, daemon=True).start()

    def handle_dpad(self, key):
        if self.active_modal:
            if hasattr(self.active_modal, "handle_key"):
                return self.active_modal.handle_key(key)
            return True

        if key == 27:
            if self.active_tab == "movies" and self.dir_stack:
                self._fetch_movies(self.dir_stack.pop())
                return True
            if self.active_tab == "nas" and self.nas_dir_stack:
                self._fetch_nas_dir(self.nas_dir_stack.pop())
                return True
            if self.active_tab == "nas" and self.nas_current_subpath:
                parent_sub = self.nas_current_subpath.rsplit("/", 1)[0] if "/" in self.nas_current_subpath else ""
                self._fetch_nas_dir(parent_sub)
                return True
            self.go_back()
            return True
        if key == 273:
            self.move_selection(-1)
            return True
        if key == 274:
            self.move_selection(1)
            return True
        if key == 280:
            self.move_selection(-self.VISIBLE_ROWS)
            return True
        if key == 281:
            self.move_selection(self.VISIBLE_ROWS)
            return True
        if key in (275, 276):
            order = ("movies", "nas", "timers")
            cur_i = order.index(self.active_tab) if self.active_tab in order else 0
            step = 1 if key == 275 else -1
            self.set_tab(order[(cur_i + step) % len(order)])
            return True
        if key in (13, 271, 23):
            self._activate_selected()
            return True
        if key in (ord("r"), 8):
            self._on_red_action()
            return True
        if key == ord("g"):
            self._on_green_action()
            return True
        if key == ord("y"):
            self._on_yellow_action()
            return True
        if key == ord("b"):
            self._on_blue_action()
            return True
        if key == ord("m"):
            App.get_running_app().root.current = "settings"
            return True
        return False
