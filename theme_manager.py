# -*- coding: utf-8 -*-
"""
Enigma2 TV v3.2 — Dwuwarstwowy system skórek (ThemeManager), 4 style Infobaru + skin_userXX.json (01–16).

Warstwa 1 (Theme Tokens):
    Palety kolorów RGBA, zaokrąglenia, przezroczystość, skala czcionek, overscan,
    widoczność odznak, sekcja konfiguracji Infobaru ("infobar") oraz lekka tekstura gradientu 1x32 px.

Warstwa 2 (Layout Presets):
    4 zoptymalizowane układy listy kanałów dla Android TV (60 FPS, stałe pule widgetów):
      - classic_e2        (Classic E2 FHD — układ dekodera Enigma2)
      - modern_ott        (Modern OTT — wysuwany panel po lewej, karty z zaokrągleniami)
      - compact_telemetry (Compact / Telemetry — gęsta lista + górny HUD techniczny)
      - picon_wall        (Picon Wall — siatka kafelkowa pikon 4x3 / 4x4)

Nowości v2.8:
    - 4 style dolnego Infobaru wybierane niezależnie w Ustawieniach, menu bukietów i skin_user*.json:
        * Podstawowy (Classic E2)
        * Minimalny (Compact)
        * E2TV ZZPicon (400×170 px)
        * E2TV MetrixHD (Flat OSD — z wyborem pikon 220×132 lub zzpikon 400×170, dolnym paskiem odznak i dopasowanym HUD)
    - Sekcja "infobar" w skin_user.json / skin_user01–16.json (pełna walidacja, eksport i backup po LAN/QR).
"""

import copy
import json
import os
import re

SKIN_PRESETS = [
    ("classic_e2", "Classic E2 FHD"),
    ("modern_ott", "Modern OTT"),
    ("compact_telemetry", "Compact / Telemetry"),
    ("picon_wall", "Picon Wall (siatka)"),
    ("frameless_glass", "Frameless Glass (bezramkowa)"),
]

INFOBAR_STYLES = [
    ("auto", "Auto (wg skórki)"),
    ("classic", "Podstawowy (Classic E2)"),
    ("compact", "Minimalny (Compact)"),
    ("zzpicon", "E2TV ZZPicon (400×170)"),
    ("bigpicon", "E2TV BIG Picon (400×240)"),
    ("metrix", "E2TV MetrixHD (Flat OSD)"),
    ("glass", "E2TV Frameless Glass (bezramkowy)"),
]

INFOBAR_QUICK_CYCLE = ["classic", "compact", "zzpicon", "bigpicon", "metrix", "glass"]

INFOBAR_PICON_MODES = [
    ("picon", "Pikony standardowe (220×132)"),
    ("zzpicon", "ZZPikony panoramiczne (400×170)"),
    ("bigpicon", "BIG pikony (400×240)"),
]

INFOBAR_TIMEOUTS = [
    ("default", "Domyślny"),
    ("5", "5 sekund"),
    ("6", "6 sekund"),
    ("7", "7 sekund"),
    ("8", "8 sekund"),
    ("9", "9 sekund"),
    ("10", "10 sekund"),
    ("12", "12 sekund"),
    ("15", "15 sekund"),
    ("20", "20 sekund"),
    ("30", "30 sekund"),
    ("infinite", "Nieskończony"),
]

AFR_MODES = [
    ("off", "Wyłączony"),
    ("auto", "Auto (50/60/24 Hz)"),
    ("force_50hz", "Wymuś 50 Hz (SAT/Sport)"),
]

HUD_STYLES = [
    ("full", "Pełny HUD (diagnostyka + SNR + wykres 120s)"),
    ("maxi", "Maxi HUD (pełne Wideo/Audio + ścieżki + BD/DVD)"),
    ("mini", "Mini HUD (kompaktowy pasek)"),
]

HUD_MODES = [
    ("off", "Wyłączony przy starcie (włączany pilotem)"),
    ("on", "Włączony automatycznie przy starcie"),
    ("auto", "Auto (wg skórki)"),
]

USER_SKIN_SLOTS = [("default", "skin_user.json (domyślny)")] + [
    (f"{i:02d}", f"skin_user{i:02d}.json") for i in range(1, 17)
]

DEFAULT_BADGES = {
    "picon": True,
    "clock": True,
    "resolution": True,
    "fps": True,
    "hz": True,
    "codec": True,
    "bitrate": True,
    "audio": True,
    "drop": True,
    "engine": True,
    "hdr": True,
    "atmos": True,
    "signal": True,
    "buffer": True,
    "graph": True,
}

DEFAULT_INFOBAR_CONFIG = {
    "style": "auto",           # "auto" | "classic" | "compact" | "zzpicon" | "bigpicon" | "metrix" | "glass"
    "picon_type": "picon",     # "picon" (220x132) | "zzpicon" (400x170) | "bigpicon" (400x240)
    "timeout": "default",      # "default" (6s) | "5".."30" | "infinite"
    "radius": -1.0,            # -1 = domyślne zaokrąglenie stylu (MetrixHD = 2 dp)
    "alpha": -1.0,             # -1 = dziedziczy infobar_alpha
    "margin_x": -1.0,          # -1 = domyślny margines boczny stylu
    "margin_bottom": -1.0,     # -1 = domyślny margines dolny stylu
    "accent_bar_dp": 3.0,      # grubość górnego paska akcentu MetrixHD (dp)
    "show_clock": True,
    "show_next_epg": True,
    "show_badges_bar": True,   # dolny pasek graficznych odznak w MetrixHD
    "show_hint": True,
    "hud_match_style": True,   # wizualne dopasowanie górnego HUD do stylu MetrixHD
}

_HEX_RE = re.compile(r"^#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")

_GRADIENT_TEX_CACHE = {}


def normalize_skin_id(val):
    s = str(val or "").strip().lower()
    for k, _ in SKIN_PRESETS:
        if k == s:
            return k
    return "classic_e2"


def skin_label(skin_id):
    sid = normalize_skin_id(skin_id)
    for k, lbl in SKIN_PRESETS:
        if k == sid:
            return lbl
    return SKIN_PRESETS[0][1]


def normalize_infobar_style(val):
    s = str(val or "").strip().lower()
    if s in ("podstawowy", "classic_e2", "default"):
        return "classic"
    if s in ("minimalny", "minimal", "slim"):
        return "compact"
    if s in ("zz", "zzpicons", "400x170", "e2tv zzpicon", "e2tv_zzpicon"):
        return "zzpicon"
    if s in ("big", "bigpicon", "bigpicons", "400x240", "e2tv big picon", "e2tv_bigpicon"):
        return "bigpicon"
    if s in ("metrixhd", "metrix_hd", "flat", "e2tv metrixhd", "e2tv_metrixhd"):
        return "metrix"
    if s in ("glass", "frameless", "frameless_glass", "frameless glass", "e2tv glass", "e2tv_glass", "e2tv frameless glass"):
        return "glass"
    for k, _ in INFOBAR_STYLES:
        if k == s:
            return k
    return "auto"


def infobar_style_label(style_key):
    sk = normalize_infobar_style(style_key)
    for k, lbl in INFOBAR_STYLES:
        if k == sk:
            return lbl
    return INFOBAR_STYLES[0][1]


def normalize_infobar_picon_mode(val):
    s = str(val or "").strip().lower()
    if s in ("zzpicon", "zzpicons", "zz", "400x170"):
        return "zzpicon"
    if s in ("bigpicon", "bigpicons", "big", "400x240"):
        return "bigpicon"
    return "picon"


def infobar_picon_mode_label(mode_key):
    mk = normalize_infobar_picon_mode(mode_key)
    for k, lbl in INFOBAR_PICON_MODES:
        if k == mk:
            return lbl
    return INFOBAR_PICON_MODES[0][1]


def normalize_infobar_timeout(val):
    if val is None:
        return "default"
    s = str(val).strip().lower()
    if not s or s in ("default", "domyślny", "domyslny", "auto"):
        return "default"
    if s in ("infinite", "inf", "0", "0s", "nieskończony", "nieskonczony", "never", "always"):
        return "infinite"
    m = re.match(r"^(\d+)", s)
    if m:
        num = m.group(1)
        for k, _ in INFOBAR_TIMEOUTS:
            if k == num:
                return k
    return "default"


def infobar_timeout_label(timeout_key):
    tk = normalize_infobar_timeout(timeout_key)
    for k, lbl in INFOBAR_TIMEOUTS:
        if k == tk:
            return lbl
    return INFOBAR_TIMEOUTS[0][1]


def infobar_timeout_to_ms(timeout_key):
    tk = normalize_infobar_timeout(timeout_key)
    if tk == "default":
        return 6000
    if tk == "infinite":
        return 0
    try:
        return max(1000, int(tk) * 1000)
    except Exception:
        return 6000


def infobar_timeout_to_sec(timeout_key):
    ms = infobar_timeout_to_ms(timeout_key)
    return 0.0 if ms <= 0 else (ms / 1000.0)


def normalize_afr_mode(val):
    if isinstance(val, bool):
        return "auto" if val else "off"
    s = str(val or "").strip().lower()
    if s in ("true", "1", "on", "yes"):
        return "auto"
    if s in ("false", "0", "no"):
        return "off"
    for k, _ in AFR_MODES:
        if k == s:
            return k
    return "auto"


def afr_mode_label(mode_key):
    mk = normalize_afr_mode(mode_key)
    for k, lbl in AFR_MODES:
        if k == mk:
            return lbl
    return AFR_MODES[1][1]


def normalize_hud_style(val):
    s = str(val or "").strip().lower()
    if s in ("mini", "1", "compact"):
        return "mini"
    if s in ("maxi", "3", "max", "extended"):
        return "maxi"
    return "full"


def hud_style_label(style_key):
    sk = normalize_hud_style(style_key)
    for k, lbl in HUD_STYLES:
        if k == sk:
            return lbl
    return HUD_STYLES[0][1]


def hud_style_to_level(style_key):
    sk = normalize_hud_style(style_key)
    if sk == "mini":
        return 1
    if sk == "maxi":
        return 3
    return 2


def normalize_hud_mode(val):
    s = str(val or "").strip().lower()
    if s in ("off", "0", "none", "disabled", "false"):
        return "off"
    if s in ("on", "always", "true", "yes", "1", "2", "3", "mini", "full", "maxi", "max", "compact", "diagnostic", "diagnostics", "detailed"):
        return "on"
    if s == "auto":
        return "auto"
    return "off"


def hud_mode_label(mode_key):
    mk = normalize_hud_mode(mode_key)
    for k, lbl in HUD_MODES:
        if k == mk:
            return lbl
    return HUD_MODES[0][1]


def hud_mode_to_level(mode_key, default_level=0, preferred_level=2):
    mk = normalize_hud_mode(mode_key)
    if mk == "off":
        return 0
    if mk == "on":
        return int(preferred_level)
    return int(default_level)


def normalize_user_skin_slot(val):
    s = str(val or "").strip().lower()
    if not s or s in ("default", "0", "00", "skin_user.json"):
        return "default"
    m = re.search(r"(\d{1,2})", s)
    if m:
        num = int(m.group(1))
        if 1 <= num <= 16:
            return f"{num:02d}"
    return "default"


def user_skin_filename(slot):
    sl = normalize_user_skin_slot(slot)
    return "skin_user.json" if sl == "default" else f"skin_user{sl}.json"


def user_skin_slot_label(slot):
    sl = normalize_user_skin_slot(slot)
    for k, lbl in USER_SKIN_SLOTS:
        if k == sl:
            return lbl
    return USER_SKIN_SLOTS[0][1]


def _clamp(val, lo, hi, fallback):
    try:
        v = float(val)
        if v != v:  # NaN
            return fallback
        return max(lo, min(hi, v))
    except Exception:
        return fallback


def parse_color(val, fallback):
    """Parsuje kolor z formatu '#RRGGBB', '#RRGGBBAA', '#RGB' lub listy [r, g, b(, a)]."""
    if isinstance(val, (list, tuple)) and len(val) in (3, 4):
        try:
            nums = [float(x) for x in val]
            if any(x > 1.0 for x in nums[:3]):
                r, g, b = nums[0] / 255.0, nums[1] / 255.0, nums[2] / 255.0
                a = (nums[3] / 255.0) if (len(nums) == 4 and nums[3] > 1.0) else (nums[3] if len(nums) == 4 else 1.0)
            else:
                r, g, b = nums[0], nums[1], nums[2]
                a = nums[3] if len(nums) == 4 else 1.0
            return (
                max(0.0, min(1.0, r)),
                max(0.0, min(1.0, g)),
                max(0.0, min(1.0, b)),
                max(0.0, min(1.0, a)),
            )
        except Exception:
            return tuple(fallback) if fallback is not None else None

    if isinstance(val, str):
        s = val.strip()
        if _HEX_RE.match(s):
            h = s.lstrip("#")
            if len(h) == 3:
                h = "".join(c * 2 for c in h) + "ff"
            elif len(h) == 6:
                h = h + "ff"
            try:
                r = int(h[0:2], 16) / 255.0
                g = int(h[2:4], 16) / 255.0
                b = int(h[4:6], 16) / 255.0
                a = int(h[6:8], 16) / 255.0
                return (r, g, b, a)
            except Exception:
                return tuple(fallback) if fallback is not None else None
    return tuple(fallback) if fallback is not None else None


def rgba_to_hex(rgba, include_alpha=False):
    r = max(0, min(255, int(round(rgba[0] * 255.0))))
    g = max(0, min(255, int(round(rgba[1] * 255.0))))
    b = max(0, min(255, int(round(rgba[2] * 255.0))))
    if include_alpha:
        a = max(0, min(255, int(round((rgba[3] if len(rgba) > 3 else 1.0) * 255.0))))
        return f"#{r:02X}{g:02X}{b:02X}{a:02X}"
    return f"#{r:02X}{g:02X}{b:02X}"


def rgba_to_android_argb(rgba, alpha_override=None):
    """Konwertuje krotkę RGBA (0..1) do podpisanego 32-bitowego Android Color ARGB int."""
    r = max(0, min(255, int(round(rgba[0] * 255.0))))
    g = max(0, min(255, int(round(rgba[1] * 255.0))))
    b = max(0, min(255, int(round(rgba[2] * 255.0))))
    a_val = alpha_override if alpha_override is not None else (rgba[3] if len(rgba) > 3 else 1.0)
    a = max(0, min(255, int(round(max(0.0, min(1.0, a_val)) * 255.0))))
    unsigned = (a << 24) | (r << 16) | (g << 8) | b
    return unsigned - 0x100000000 if unsigned >= 0x80000000 else unsigned


def get_panel_gradient_texture(top_rgba, bottom_rgba, steps=32):
    """Zwraca lekką, cache'owaną teksturę pionowego gradientu 1x32 px (0 narzutu shaderów)."""
    key = (
        tuple(int(round(c * 255)) for c in top_rgba[:4]),
        tuple(int(round(c * 255)) for c in bottom_rgba[:4]),
        int(steps),
    )
    cached = _GRADIENT_TEX_CACHE.get(key)
    if cached is not None:
        return cached
    try:
        from kivy.graphics.texture import Texture
    except Exception:
        return None
    buf = bytearray()
    n = max(2, int(steps))
    for i in range(n):
        t = i / float(n - 1)
        r = int(round((bottom_rgba[0] + (top_rgba[0] - bottom_rgba[0]) * t) * 255))
        g = int(round((bottom_rgba[1] + (top_rgba[1] - bottom_rgba[1]) * t) * 255))
        b = int(round((bottom_rgba[2] + (top_rgba[2] - bottom_rgba[2]) * t) * 255))
        a = int(round((bottom_rgba[3] + (top_rgba[3] - bottom_rgba[3]) * t) * 255))
        buf.extend((
            max(0, min(255, r)),
            max(0, min(255, g)),
            max(0, min(255, b)),
            max(0, min(255, a)),
        ))
    tex = Texture.create(size=(1, n), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.wrap = "clamp_to_edge"
    if len(_GRADIENT_TEX_CACHE) > 32:
        _GRADIENT_TEX_CACHE.clear()
    _GRADIENT_TEX_CACHE[key] = tex
    return tex


# =============================================================================
# 4 WBUDOWANE STYLE SKÓREK (WARSTWA 1 + WARSTWA 2)
# =============================================================================
BUILTIN_SKINS = {
    "classic_e2": {
        "id": "classic_e2",
        "name": "Classic E2 FHD",
        "layout": {
            "mode": "classic_e2",
            "list_side": "right",
            "left_ratio": 0.37,
            "visible_rows_android": 12,
            "visible_rows_desktop": 16,
            "grid_cols": 1,
            "grid_rows_android": 12,
            "grid_rows_desktop": 16,
            "infobar_style": "classic",
            "default_top_hud": False,
            "default_hud_level": 0,
            "row_spacing": 1.0,
            "panel_padding": 14.0,
            "show_upcoming_count": 4,
            "show_header_picon": True,
        },
        "colors": {
            "bg_window": (0.015, 0.018, 0.025, 1.0),
            "bg_panel": (0.025, 0.030, 0.042, 0.96),
            "bg_list": (0.018, 0.022, 0.032, 0.96),
            "bg_card": (0.030, 0.038, 0.055, 0.95),
            "bg_sel": (0.120, 0.140, 0.180, 0.95),
            "bg_focus": (0.120, 0.340, 0.540, 0.98),
            "bg_button": (0.070, 0.080, 0.110, 0.95),
            "border": (0.280, 0.310, 0.360, 0.75),
            "border_sub": (0.180, 0.210, 0.260, 0.70),
            "accent": (0.400, 0.780, 0.960, 1.0),
            "accent_secondary": (0.340, 0.800, 0.620, 1.0),
            "text_primary": (0.950, 0.960, 0.980, 1.0),
            "text_secondary": (0.720, 0.760, 0.810, 1.0),
            "text_muted": (0.480, 0.520, 0.580, 1.0),
            "error": (0.950, 0.350, 0.350, 1.0),
            "warning": (1.000, 0.800, 0.300, 1.0),
            "live_dot": (0.300, 0.880, 0.540, 1.0),
            "infobar_bg": (0.031, 0.051, 0.086, 0.91),
            "infobar_border": (0.337, 0.769, 0.961, 0.69),
            "hud_bg": (0.024, 0.039, 0.067, 0.86),
        },
        "metrics": {
            "radius_panel": 10.0,
            "radius_item": 5.0,
            "border_width": 1.0,
            "panel_alpha": 0.96,
            "infobar_alpha": 0.91,
            "font_scale": 1.0,
            "overscan_x": 0.0,
            "overscan_y": 0.0,
            "use_panel_gradient": False,
        },
        "top_hud": "auto",
        "infobar": dict(DEFAULT_INFOBAR_CONFIG),
        "badges": dict(DEFAULT_BADGES),
    },
    "modern_ott": {
        "id": "modern_ott",
        "name": "Modern OTT",
        "layout": {
            "mode": "modern_ott",
            "list_side": "left",
            "left_ratio": 0.57,
            "visible_rows_android": 11,
            "visible_rows_desktop": 14,
            "grid_cols": 1,
            "grid_rows_android": 11,
            "grid_rows_desktop": 14,
            "infobar_style": "modern",
            "default_top_hud": False,
            "default_hud_level": 0,
            "row_spacing": 4.0,
            "panel_padding": 16.0,
            "show_upcoming_count": 3,
            "show_header_picon": True,
        },
        "colors": {
            "bg_window": (0.028, 0.034, 0.052, 1.0),
            "bg_panel": (0.055, 0.068, 0.102, 0.84),
            "bg_list": (0.044, 0.054, 0.084, 0.82),
            "bg_card": (0.072, 0.090, 0.135, 0.86),
            "bg_sel": (0.145, 0.215, 0.340, 0.94),
            "bg_focus": (0.180, 0.440, 0.780, 0.98),
            "bg_button": (0.085, 0.105, 0.155, 0.88),
            "border": (0.680, 0.780, 0.920, 0.26),
            "border_sub": (0.550, 0.650, 0.820, 0.18),
            "accent": (0.360, 0.760, 1.000, 1.0),
            "accent_secondary": (0.440, 0.900, 0.720, 1.0),
            "text_primary": (0.975, 0.980, 0.995, 1.0),
            "text_secondary": (0.780, 0.820, 0.880, 1.0),
            "text_muted": (0.540, 0.600, 0.690, 1.0),
            "error": (0.980, 0.380, 0.420, 1.0),
            "warning": (1.000, 0.820, 0.340, 1.0),
            "live_dot": (0.340, 0.920, 0.600, 1.0),
            "infobar_bg": (0.048, 0.062, 0.098, 0.84),
            "infobar_border": (0.720, 0.840, 1.000, 0.32),
            "hud_bg": (0.045, 0.058, 0.092, 0.82),
        },
        "metrics": {
            "radius_panel": 16.0,
            "radius_item": 11.0,
            "border_width": 1.1,
            "panel_alpha": 0.84,
            "infobar_alpha": 0.84,
            "font_scale": 1.02,
            "overscan_x": 0.0,
            "overscan_y": 0.0,
            "use_panel_gradient": True,
        },
        "top_hud": "auto",
        "infobar": dict(DEFAULT_INFOBAR_CONFIG),
        "badges": dict(DEFAULT_BADGES),
    },
    "compact_telemetry": {
        "id": "compact_telemetry",
        "name": "Compact / Telemetry",
        "layout": {
            "mode": "compact_telemetry",
            "list_side": "right",
            "left_ratio": 0.31,
            "visible_rows_android": 15,
            "visible_rows_desktop": 20,
            "grid_cols": 1,
            "grid_rows_android": 15,
            "grid_rows_desktop": 20,
            "infobar_style": "compact",
            "default_top_hud": True,
            "default_hud_level": 1,
            "row_spacing": 0.5,
            "panel_padding": 10.0,
            "show_upcoming_count": 2,
            "show_header_picon": False,
        },
        "colors": {
            "bg_window": (0.010, 0.014, 0.018, 1.0),
            "bg_panel": (0.018, 0.025, 0.032, 0.94),
            "bg_list": (0.014, 0.019, 0.026, 0.94),
            "bg_card": (0.024, 0.034, 0.044, 0.94),
            "bg_sel": (0.075, 0.165, 0.145, 0.95),
            "bg_focus": (0.090, 0.320, 0.250, 0.98),
            "bg_button": (0.050, 0.072, 0.088, 0.94),
            "border": (0.200, 0.480, 0.420, 0.72),
            "border_sub": (0.140, 0.260, 0.250, 0.60),
            "accent": (0.220, 0.920, 0.720, 1.0),
            "accent_secondary": (0.360, 0.800, 1.000, 1.0),
            "text_primary": (0.940, 0.975, 0.965, 1.0),
            "text_secondary": (0.700, 0.800, 0.780, 1.0),
            "text_muted": (0.450, 0.550, 0.540, 1.0),
            "error": (0.980, 0.340, 0.340, 1.0),
            "warning": (1.000, 0.780, 0.220, 1.0),
            "live_dot": (0.220, 0.940, 0.620, 1.0),
            "infobar_bg": (0.016, 0.024, 0.032, 0.84),
            "infobar_border": (0.220, 0.920, 0.720, 0.65),
            "hud_bg": (0.012, 0.020, 0.028, 0.88),
        },
        "metrics": {
            "radius_panel": 6.0,
            "radius_item": 3.0,
            "border_width": 1.0,
            "panel_alpha": 0.94,
            "infobar_alpha": 0.84,
            "font_scale": 0.94,
            "overscan_x": 0.0,
            "overscan_y": 0.0,
            "use_panel_gradient": False,
        },
        "top_hud": "mini",
        "infobar": dict(DEFAULT_INFOBAR_CONFIG),
        "badges": dict(DEFAULT_BADGES),
    },
    "picon_wall": {
        "id": "picon_wall",
        "name": "Picon Wall (siatka)",
        "layout": {
            "mode": "picon_wall",
            "list_side": "right",
            "left_ratio": 0.31,
            "visible_rows_android": 12,
            "visible_rows_desktop": 16,
            "grid_cols": 4,
            "grid_rows_android": 3,
            "grid_rows_desktop": 4,
            "infobar_style": "picon",
            "default_top_hud": False,
            "default_hud_level": 0,
            "row_spacing": 8.0,
            "panel_padding": 14.0,
            "show_upcoming_count": 3,
            "show_header_picon": True,
        },
        "colors": {
            "bg_window": (0.018, 0.018, 0.028, 1.0),
            "bg_panel": (0.034, 0.036, 0.056, 0.92),
            "bg_list": (0.024, 0.026, 0.042, 0.92),
            "bg_card": (0.050, 0.055, 0.086, 0.94),
            "bg_sel": (0.140, 0.190, 0.320, 0.96),
            "bg_focus": (0.200, 0.420, 0.720, 0.98),
            "bg_button": (0.075, 0.082, 0.125, 0.94),
            "border": (0.420, 0.500, 0.720, 0.55),
            "border_sub": (0.250, 0.300, 0.440, 0.45),
            "accent": (0.480, 0.760, 1.000, 1.0),
            "accent_secondary": (0.980, 0.740, 0.280, 1.0),
            "text_primary": (0.965, 0.970, 0.990, 1.0),
            "text_secondary": (0.760, 0.790, 0.860, 1.0),
            "text_muted": (0.500, 0.540, 0.640, 1.0),
            "error": (0.960, 0.340, 0.380, 1.0),
            "warning": (1.000, 0.780, 0.280, 1.0),
            "live_dot": (0.300, 0.900, 0.560, 1.0),
            "infobar_bg": (0.034, 0.038, 0.062, 0.90),
            "infobar_border": (0.480, 0.760, 1.000, 0.62),
            "hud_bg": (0.028, 0.032, 0.052, 0.86),
        },
        "metrics": {
            "radius_panel": 14.0,
            "radius_item": 10.0,
            "border_width": 1.2,
            "panel_alpha": 0.92,
            "infobar_alpha": 0.90,
            "font_scale": 1.0,
            "overscan_x": 0.0,
            "overscan_y": 0.0,
            "use_panel_gradient": True,
        },
        "top_hud": "auto",
        "infobar": dict(DEFAULT_INFOBAR_CONFIG),
        "badges": dict(DEFAULT_BADGES),
    },
    "frameless_glass": {
        "id": "frameless_glass",
        "name": "Frameless Glass",
        "layout": {
            "mode": "frameless_glass",
            "frameless": True,
            "list_side": "right",
            "left_ratio": 0.37,
            "visible_rows_android": 12,
            "visible_rows_desktop": 16,
            "grid_cols": 1,
            "grid_rows_android": 12,
            "grid_rows_desktop": 16,
            "infobar_style": "glass",
            "default_top_hud": False,
            "default_hud_level": 0,
            "row_spacing": 3.0,
            "panel_padding": 14.0,
            "show_upcoming_count": 4,
            "show_header_picon": True,
        },
        "colors": {
            "bg_window": (0.039, 0.055, 0.086, 1.0),
            "bg_panel": (0.100, 0.132, 0.195, 0.34),
            "bg_list": (0.090, 0.120, 0.180, 0.28),
            "bg_card": (0.120, 0.156, 0.230, 0.36),
            "bg_sel": (0.298, 0.788, 1.000, 0.22),
            "bg_focus": (0.220, 0.580, 0.860, 0.56),
            "bg_button": (0.145, 0.188, 0.265, 0.34),
            "border": (0.000, 0.000, 0.000, 0.00),
            "border_sub": (0.000, 0.000, 0.000, 0.00),
            "accent": (0.400, 0.830, 1.000, 1.0),
            "accent_secondary": (0.340, 0.880, 0.670, 1.0),
            "text_primary": (0.965, 0.980, 1.000, 1.0),
            "text_secondary": (0.760, 0.810, 0.880, 1.0),
            "text_muted": (0.550, 0.615, 0.700, 1.0),
            "error": (0.950, 0.320, 0.350, 1.0),
            "warning": (0.980, 0.790, 0.250, 1.0),
            "live_dot": (0.280, 0.910, 0.580, 1.0),
            "infobar_bg": (0.027, 0.043, 0.075, 0.78),
            "infobar_border": (0.000, 0.000, 0.000, 0.00),
            "hud_bg": (0.027, 0.043, 0.075, 0.76),
        },
        "metrics": {
            "radius_panel": 5.0,
            "radius_item": 3.0,
            "border_width": 0.0,
            "panel_alpha": 0.34,
            "infobar_alpha": 0.78,
            "font_scale": 1.0,
            "overscan_x": 0.0,
            "overscan_y": 0.0,
            "use_panel_gradient": False,
        },
        "top_hud": "auto",
        "infobar": dict(DEFAULT_INFOBAR_CONFIG),
        "badges": dict(DEFAULT_BADGES),
    },
}


class ThemeManager:
    """Centralny menedżer skórek v2.9: tokeny, 4 układy, 4 style Infobaru + skin_user01–16.json."""

    def __init__(self, user_data_dir=""):
        self.user_data_dir = user_data_dir or ""
        self.skin_id = "classic_e2"
        self.use_user_skin = True
        self.user_skin_slot = "default"
        self.hud_mode_override = "off"
        self.hud_style_override = "full"
        self.infobar_style_override = "auto"
        self.infobar_picon_mode_override = "picon"
        self.infobar_timeout_override = "default"
        self.active_skin = copy.deepcopy(BUILTIN_SKINS["classic_e2"])
        self.user_skin_path = ""
        self.user_skin_loaded = False
        self.user_skin_warnings = []
        self.user_skin_error = ""
        self._listeners = []

    def subscribe(self, callback):
        if callback and callback not in self._listeners:
            self._listeners.append(callback)

    def unsubscribe(self, callback):
        if callback in self._listeners:
            self._listeners.remove(callback)

    def _notify(self):
        for cb in list(self._listeners):
            try:
                cb(self)
            except Exception as e:
                print(f"[THEME][ERR] {cb}: {e}", flush=True)

    def get_search_dirs(self):
        """Zwraca uporządkowaną listę katalogów przeszukiwanych pod kątem plików skin_user*.json."""
        dirs = []
        try:
            from kivy.utils import platform as kivy_platform
        except Exception:
            kivy_platform = "linux"

        if kivy_platform == "android":
            try:
                from jnius import autoclass
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                ext_dir = act.getExternalFilesDir(None)
                if ext_dir is not None:
                    dirs.append(ext_dir.getAbsolutePath())
            except Exception:
                pass
            dirs.append("/storage/emulated/0/Android/data/pl.dom.enigma.enigma2tv/files")
            dirs.append("/storage/emulated/0/Download/Enigma2TV")
            dirs.append("/sdcard/Download/Enigma2TV")
            dirs.append("/sdcard")

        if self.user_data_dir:
            dirs.append(self.user_data_dir)
        dirs.append(os.getcwd())

        seen = set()
        unique = []
        for d in dirs:
            if d and d not in seen:
                seen.add(d)
                unique.append(d)
        return unique

    def get_candidate_user_skin_paths(self, extra_path="", slot=None):
        """Zwraca listę ścieżek przeszukiwanych pod kątem wybranego pliku skin_user.json / skin_userXX.json."""
        fname = user_skin_filename(self.user_skin_slot if slot is None else slot)
        paths = []
        if extra_path:
            paths.append(extra_path)
        for d in self.get_search_dirs():
            paths.append(os.path.join(d, fname))

        seen = set()
        unique = []
        for p in paths:
            if p and p not in seen:
                seen.add(p)
                unique.append(p)
        return unique

    def get_preferred_export_path(self, slot=None):
        """Ścieżka zapisu dostępna dla użytkownika (Android/data/.../files/skin_userXX.json lub user_data_dir)."""
        cands = self.get_candidate_user_skin_paths(slot=slot)
        for p in cands:
            parent = os.path.dirname(p)
            try:
                os.makedirs(parent, exist_ok=True)
                if os.access(parent, os.W_OK):
                    return p
            except Exception:
                continue
        fname = user_skin_filename(self.user_skin_slot if slot is None else slot)
        return os.path.join(self.user_data_dir or os.getcwd(), fname)

    def find_user_skin_file(self, extra_path="", slot=None):
        for p in self.get_candidate_user_skin_paths(extra_path=extra_path, slot=slot):
            try:
                if os.path.isfile(p):
                    return p
            except Exception:
                continue
        return ""

    def scan_available_user_skins(self):
        """Skanuje wszystkie sloty (default oraz 01–16) i zwraca słownik znalezionych plików z nazwą motywu."""
        found = {}
        dirs = self.get_search_dirs()
        for slot_key, _ in USER_SKIN_SLOTS:
            fname = user_skin_filename(slot_key)
            for d in dirs:
                p = os.path.join(d, fname)
                try:
                    if os.path.isfile(p):
                        skin_name = ""
                        infobar_st = ""
                        try:
                            with open(p, "r", encoding="utf-8") as f:
                                raw = json.load(f)
                            if isinstance(raw, dict):
                                if isinstance(raw.get("name"), str):
                                    skin_name = raw["name"].strip()[:36]
                                ib_obj = raw.get("infobar")
                                if isinstance(ib_obj, dict) and ib_obj.get("style"):
                                    infobar_st = normalize_infobar_style(ib_obj.get("style"))
                        except Exception:
                            skin_name = "błąd JSON"
                        found[slot_key] = {
                            "path": p,
                            "filename": fname,
                            "name": skin_name,
                            "infobar_style": infobar_st,
                        }
                        break
                except Exception:
                    continue
        return found

    def _apply_user_overrides(self, base_skin, raw_data):
        """Bezpiecznie waliduje i nakłada nadpisania z skin_user*.json na kopię skórki bazowej."""
        warnings = []
        if not isinstance(raw_data, dict):
            return base_skin, ["Plik skórki użytkownika musi zawierać obiekt JSON ({...})."]

        out = copy.deepcopy(base_skin)
        if "infobar" not in out or not isinstance(out["infobar"], dict):
            out["infobar"] = dict(DEFAULT_INFOBAR_CONFIG)

        if "base_skin" in raw_data and raw_data["base_skin"]:
            req_base = str(raw_data["base_skin"]).strip().lower()
            if req_base in BUILTIN_SKINS:
                out = copy.deepcopy(BUILTIN_SKINS[req_base])
            else:
                warnings.append(f"Nieznana skórka bazowa '{req_base}' — zachowano '{base_skin['id']}'.")

        if isinstance(raw_data.get("name"), str) and raw_data["name"].strip():
            out["name"] = raw_data["name"].strip()[:40]

        raw_colors = raw_data.get("colors")
        if isinstance(raw_colors, dict):
            for ck, cval in raw_colors.items():
                if ck in out["colors"]:
                    parsed = parse_color(cval, None)
                    if parsed is not None:
                        out["colors"][ck] = parsed
                    else:
                        warnings.append(f"Nieprawidłowy kolor '{ck}': {cval!r}")
                else:
                    warnings.append(f"Nieznany token koloru '{ck}'")
        elif raw_colors is not None:
            warnings.append("Pole 'colors' musi być obiektem JSON.")

        m_src = {}
        if isinstance(raw_data.get("metrics"), dict):
            m_src.update(raw_data["metrics"])
        for flat_key in (
            "radius_panel", "radius_item", "border_width",
            "panel_alpha", "infobar_alpha", "font_scale",
            "overscan_x", "overscan_y", "use_panel_gradient",
        ):
            if flat_key in raw_data:
                m_src[flat_key] = raw_data[flat_key]

        ranges = {
            "radius_panel": (0.0, 28.0),
            "radius_item": (0.0, 24.0),
            "border_width": (0.0, 3.0),
            "panel_alpha": (0.12, 1.0),
            "infobar_alpha": (0.25, 1.0),
            "font_scale": (0.80, 1.30),
            "overscan_x": (0.0, 64.0),
            "overscan_y": (0.0, 64.0),
        }
        for mk, (lo, hi) in ranges.items():
            if mk in m_src:
                val = _clamp(m_src[mk], lo, hi, None)
                if val is None:
                    warnings.append(f"Nieprawidłowa wartość '{mk}': {m_src[mk]!r}")
                else:
                    out["metrics"][mk] = val

        if "use_panel_gradient" in m_src:
            out["metrics"]["use_panel_gradient"] = bool(m_src["use_panel_gradient"])

        if "panel_alpha" in m_src:
            pa = out["metrics"]["panel_alpha"]
            for ck in ("bg_panel", "bg_list", "bg_card"):
                c = out["colors"][ck]
                out["colors"][ck] = (c[0], c[1], c[2], pa)
        if "infobar_alpha" in m_src:
            ia = out["metrics"]["infobar_alpha"]
            c = out["colors"]["infobar_bg"]
            out["colors"]["infobar_bg"] = (c[0], c[1], c[2], ia)

        if "top_hud" in raw_data:
            th = str(raw_data["top_hud"]).strip().lower()
            if th in ("auto", "off", "on", "mini", "full", "maxi", "always"):
                out["top_hud"] = "on" if th == "always" else th
            else:
                warnings.append(f"Nieznany tryb 'top_hud': {th!r} (dozwolone: auto, off, on, mini, full, maxi)")

        # Sekcja "infobar" (v2.8 — konfiguracja wszystkich 4 stylów Infobaru + dopasowanie HUD)
        raw_ib = raw_data.get("infobar")
        if isinstance(raw_ib, dict):
            if "style" in raw_ib:
                st_raw = str(raw_ib["style"]).strip().lower()
                if st_raw in ("auto", "classic", "modern", "compact", "picon", "zzpicon", "bigpicon", "big", "metrix", "metrixhd", "glass", "frameless", "frameless_glass"):
                    if st_raw == "metrixhd":
                        out["infobar"]["style"] = "metrix"
                    elif st_raw in ("frameless", "frameless_glass"):
                        out["infobar"]["style"] = "glass"
                    elif st_raw == "big":
                        out["infobar"]["style"] = "bigpicon"
                    else:
                        out["infobar"]["style"] = st_raw
                else:
                    warnings.append(f"Nieznany styl 'infobar.style': {st_raw!r}")
            if "picon_type" in raw_ib:
                pt_raw = str(raw_ib["picon_type"]).strip().lower()
                if pt_raw in ("picon", "zzpicon", "bigpicon", "big", "400x240", "400x170"):
                    out["infobar"]["picon_type"] = normalize_infobar_picon_mode(pt_raw)
                else:
                    warnings.append(f"Nieznany typ 'infobar.picon_type': {pt_raw!r} (dozwolone: picon, zzpicon, bigpicon)")
            if "timeout" in raw_ib:
                out["infobar"]["timeout"] = normalize_infobar_timeout(raw_ib["timeout"])
            ib_num_ranges = {
                "radius": (-1.0, 28.0),
                "alpha": (-1.0, 1.0),
                "margin_x": (-1.0, 96.0),
                "margin_bottom": (-1.0, 96.0),
                "accent_bar_dp": (0.0, 8.0),
            }
            for ik, (lo, hi) in ib_num_ranges.items():
                if ik in raw_ib:
                    val = _clamp(raw_ib[ik], lo, hi, None)
                    if val is None:
                        warnings.append(f"Nieprawidłowa wartość 'infobar.{ik}': {raw_ib[ik]!r}")
                    else:
                        if ik == "alpha" and 0.0 <= val < 0.25:
                            val = 0.25
                        out["infobar"][ik] = val
            for ib_bool in ("show_clock", "show_next_epg", "show_badges_bar", "show_hint", "hud_match_style"):
                if ib_bool in raw_ib:
                    out["infobar"][ib_bool] = bool(raw_ib[ib_bool])
        elif raw_ib is not None:
            warnings.append("Pole 'infobar' musi być obiektem JSON.")

        raw_badges = raw_data.get("badges")
        if isinstance(raw_badges, dict):
            for bk, bval in raw_badges.items():
                if bk in out["badges"]:
                    out["badges"][bk] = bool(bval)
                else:
                    warnings.append(f"Nieznana odznaka '{bk}'")
        elif raw_badges is not None:
            warnings.append("Pole 'badges' musi być obiektem JSON.")

        return out, warnings

    def apply(self, skin_id=None, use_user_skin=None, hud_mode=None,
              hud_style=None, user_skin_slot=None,
              infobar_style=None, infobar_picon_mode=None, infobar_timeout=None, extra_user_path=""):
        """Ładuje wybraną skórkę + opcjonalny skin_userXX.json i powiadamia subskrybentów."""
        if skin_id is not None:
            self.skin_id = normalize_skin_id(skin_id)
        if use_user_skin is not None:
            self.use_user_skin = bool(use_user_skin)
        if hud_mode is not None:
            self.hud_mode_override = normalize_hud_mode(hud_mode)
        if hud_style is not None:
            self.hud_style_override = normalize_hud_style(hud_style)
        if user_skin_slot is not None:
            self.user_skin_slot = normalize_user_skin_slot(user_skin_slot)
        if infobar_style is not None:
            self.infobar_style_override = normalize_infobar_style(infobar_style)
        if infobar_picon_mode is not None:
            self.infobar_picon_mode_override = normalize_infobar_picon_mode(infobar_picon_mode)
        if infobar_timeout is not None:
            self.infobar_timeout_override = normalize_infobar_timeout(infobar_timeout)

        base = copy.deepcopy(BUILTIN_SKINS[self.skin_id])
        self.user_skin_path = ""
        self.user_skin_loaded = False
        self.user_skin_warnings = []
        self.user_skin_error = ""

        if self.use_user_skin:
            found = self.find_user_skin_file(extra_path=extra_user_path, slot=self.user_skin_slot)
            if found:
                self.user_skin_path = found
                try:
                    with open(found, "r", encoding="utf-8") as f:
                        raw = json.load(f)
                    base, warns = self._apply_user_overrides(base, raw)
                    self.user_skin_loaded = True
                    self.user_skin_warnings = warns
                except Exception as e:
                    self.user_skin_error = f"Błąd {os.path.basename(found)}: {e}"
                    self.user_skin_loaded = False

        self.active_skin = base

        try:
            from kivy.core.window import Window
            Window.clearcolor = self.color("bg_window")
        except Exception:
            pass

        self._notify()
        return self.active_skin

    def build_user_skin_template_dict(self, slot=None):
        """Buduje pełny słownik szablonu skin_userXX.json (w tym sekcję 'infobar')."""
        use_slot = self.user_skin_slot if slot is None else normalize_user_skin_slot(slot)
        fname = user_skin_filename(use_slot)
        skin = self.active_skin
        ib_cfg = dict(DEFAULT_INFOBAR_CONFIG)
        ib_cfg.update(skin.get("infobar") or {})
        ib_cfg["style"] = self.effective_infobar_style()
        ib_cfg["picon_type"] = self.effective_infobar_picon_type()
        ib_cfg["timeout"] = self.effective_infobar_timeout_key()
        return {
            "_info": f"Enigma2 TV v3.2 — własny motyw ({fname}). Edytuj wybrane pola; błędne wartości wracają bezpiecznie do domyślnych.",
            "base_skin": skin["id"],
            "name": f"{skin['name']} ({use_slot if use_slot != 'default' else 'User'})",
            "radius_panel": skin["metrics"]["radius_panel"],
            "radius_item": skin["metrics"]["radius_item"],
            "border_width": skin["metrics"]["border_width"],
            "panel_alpha": skin["metrics"]["panel_alpha"],
            "infobar_alpha": skin["metrics"]["infobar_alpha"],
            "font_scale": skin["metrics"]["font_scale"],
            "overscan_x": skin["metrics"]["overscan_x"],
            "overscan_y": skin["metrics"]["overscan_y"],
            "use_panel_gradient": skin["metrics"]["use_panel_gradient"],
            "top_hud": skin.get("top_hud", "auto"),
            "infobar": ib_cfg,
            "colors": {
                k: rgba_to_hex(v, include_alpha=(len(v) > 3 and v[3] < 0.999))
                for k, v in skin["colors"].items()
            },
            "badges": dict(skin["badges"]),
        }

    def export_user_skin_template(self, target_path=None, slot=None):
        """Zapisuje czytelny, gotowy do edycji plik skin_userXX.json z aktualnymi tokenami i sekcją infobar."""
        use_slot = self.user_skin_slot if slot is None else normalize_user_skin_slot(slot)
        dest = target_path or self.get_preferred_export_path(slot=use_slot)
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        template = self.build_user_skin_template_dict(slot=use_slot)
        tmp = dest + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(template, f, ensure_ascii=False, indent=2)
        os.replace(tmp, dest)
        return dest

    def save_uploaded_user_skin(self, raw_data, slot="default"):
        """Waliduje przesłany obiekt JSON (np. przez serwer LAN/QR) i zapisuje atomowo na wybrany slot."""
        use_slot = normalize_user_skin_slot(slot)
        if not isinstance(raw_data, dict):
            raise ValueError("Plik skórki musi być obiektem JSON ({...}).")
        base_id = normalize_skin_id(raw_data.get("base_skin") or self.skin_id)
        _, warnings = self._apply_user_overrides(BUILTIN_SKINS[base_id], raw_data)
        dest = self.get_preferred_export_path(slot=use_slot)
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        tmp = dest + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(raw_data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, dest)
        return dest, warnings

    def read_user_skin_raw_json(self, slot="default", fallback_template=False):
        """Zwraca (bytes_json, filename, exists_on_disk) dla pobrania skórki przez LAN/QR."""
        use_slot = normalize_user_skin_slot(slot)
        fname = user_skin_filename(use_slot)
        found = self.find_user_skin_file(slot=use_slot)
        if found and os.path.isfile(found):
            with open(found, "rb") as f:
                return f.read(), fname, True
        if fallback_template:
            tpl = self.build_user_skin_template_dict(slot=use_slot)
            return json.dumps(tpl, ensure_ascii=False, indent=2).encode("utf-8"), fname, False
        return None, fname, False

    # === SZYBKIE AKCESORY TOKENÓW (WARSTWA 1 I 2 + INFOBAR v2.8) ===
    def color(self, key, alpha_override=None):
        c = self.active_skin["colors"].get(key)
        if c is None:
            c = BUILTIN_SKINS["classic_e2"]["colors"].get(key, (1.0, 1.0, 1.0, 1.0))
        if alpha_override is not None:
            return (c[0], c[1], c[2], max(0.0, min(1.0, float(alpha_override))))
        return c

    def hex_color(self, key):
        return rgba_to_hex(self.color(key), include_alpha=False)

    def metric(self, key, default=0.0):
        return self.active_skin["metrics"].get(key, default)

    def layout(self, key, default=None):
        return self.active_skin["layout"].get(key, default)

    def infobar_cfg(self, key, default=None):
        ib = self.active_skin.get("infobar") or DEFAULT_INFOBAR_CONFIG
        return ib.get(key, DEFAULT_INFOBAR_CONFIG.get(key, default))

    def layout_mode(self):
        return self.active_skin["layout"]["mode"]

    def is_grid_layout(self):
        return self.layout_mode() == "picon_wall"

    def is_frameless(self):
        return bool(self.layout("frameless", False) or float(self.metric("border_width", 1.0)) <= 0.05)

    def font_size(self, base_sp):
        return float(base_sp) * float(self.metric("font_scale", 1.0))

    def overscan(self):
        return float(self.metric("overscan_x", 0.0)), float(self.metric("overscan_y", 0.0))

    def effective_infobar_style(self):
        """Zwraca finalny styl dolnego Infobaru: 'classic', 'modern', 'compact', 'picon', 'zzpicon', 'metrix' lub 'glass'."""
        if self.infobar_style_override != "auto":
            return self.infobar_style_override
        skin_ib = str(self.infobar_cfg("style", "auto") or "auto").strip().lower()
        if skin_ib and skin_ib != "auto":
            return skin_ib
        return str(self.layout("infobar_style", "classic") or "classic")

    def effective_infobar_picon_type(self):
        """Zwraca 'zzpicon' (400×170), 'bigpicon' (400×240) albo 'picon' (220×132) dla aktywnego Infobaru."""
        eff_style = self.effective_infobar_style()
        if eff_style == "zzpicon":
            return "zzpicon"
        if eff_style == "bigpicon":
            return "bigpicon"
        if eff_style in ("metrix", "glass"):
            if self.user_skin_loaded:
                skin_pt = str(self.infobar_cfg("picon_type", "") or "").strip().lower()
                if skin_pt in ("picon", "zzpicon", "bigpicon"):
                    if self.infobar_picon_mode_override in ("zzpicon", "bigpicon"):
                        return self.infobar_picon_mode_override
                    return skin_pt
            return normalize_infobar_picon_mode(self.infobar_picon_mode_override)
        return "picon"

    def effective_infobar_uses_zzpicon(self):
        return self.effective_infobar_picon_type() == "zzpicon"

    def effective_infobar_uses_bigpicon(self):
        return self.effective_infobar_picon_type() == "bigpicon"

    def effective_infobar_timeout_key(self):
        if self.infobar_timeout_override != "default":
            return self.infobar_timeout_override
        if self.user_skin_loaded:
            skin_to = normalize_infobar_timeout(self.infobar_cfg("timeout", "default"))
            if skin_to != "default":
                return skin_to
        return "default"

    def effective_infobar_timeout_ms(self):
        return infobar_timeout_to_ms(self.effective_infobar_timeout_key())

    def effective_infobar_timeout_sec(self):
        return infobar_timeout_to_sec(self.effective_infobar_timeout_key())

    def effective_hud_matches_metrix(self):
        return bool(self.effective_infobar_style() == "metrix" and self.infobar_cfg("hud_match_style", True))

    def effective_hud_matches_glass(self):
        return bool(
            (self.effective_infobar_style() == "glass" or self.is_frameless())
            and not self.effective_hud_matches_metrix()
            and self.infobar_cfg("hud_match_style", True)
        )

    def panel_gradient_texture(self):
        if not self.metric("use_panel_gradient", False):
            return None
        base = self.color("bg_panel")
        top = (
            min(1.0, base[0] + 0.045),
            min(1.0, base[1] + 0.055),
            min(1.0, base[2] + 0.075),
            base[3],
        )
        bot = (
            max(0.0, base[0] - 0.015),
            max(0.0, base[1] - 0.015),
            max(0.0, base[2] - 0.018),
            min(1.0, base[3] + 0.05),
        )
        return get_panel_gradient_texture(top, bot)

    def effective_hud_style_level(self):
        """Zwraca preferowany poziom nakładki HUD wybrany przez użytkownika: 1 = Mini HUD, 2 = Pełny HUD, 3 = Maxi HUD."""
        return hud_style_to_level(self.hud_style_override)

    def effective_hud_level(self):
        """Zwraca startowy poziom nakładki HUD: 0 = wyłączony, 1 = Mini HUD, 2 = Pełny HUD, 3 = Maxi HUD."""
        pref = self.effective_hud_style_level()
        if self.hud_mode_override == "off":
            return 0
        if self.hud_mode_override == "on":
            return pref
        skin_hud = str(self.active_skin.get("top_hud", "auto")).strip().lower()
        if skin_hud == "off":
            return 0
        if skin_hud == "mini":
            return 1
        if skin_hud == "full":
            return 2
        if skin_hud == "maxi":
            return 3
        if skin_hud in ("on", "always"):
            return pref
        default_lvl = int(self.layout("default_hud_level", 1 if self.layout("default_top_hud", False) else 0))
        return pref if default_lvl > 0 else 0

    def effective_top_hud_enabled(self):
        return self.effective_hud_level() > 0

    def status_summary(self):
        name = self.active_skin.get("name", skin_label(self.skin_id))
        fname = user_skin_filename(self.user_skin_slot)
        if self.user_skin_error:
            return f"{name} (błąd {fname})"
        if self.user_skin_loaded:
            w = f", {len(self.user_skin_warnings)} ostrz." if self.user_skin_warnings else ""
            return f"{name} + {os.path.basename(self.user_skin_path)}{w}"
        return name

    def infobar_summary(self):
        st = self.effective_infobar_style()
        pt_code = self.effective_infobar_picon_type()
        pt = "BIG Picon" if pt_code == "bigpicon" else ("ZZPicon" if pt_code == "zzpicon" else "Picon")
        if st == "glass":
            return f"Frameless Glass ({pt})"
        if st == "metrix":
            return f"E2TV MetrixHD ({pt})"
        if st == "bigpicon":
            return "E2TV BIG Picon (400×240)"
        if st == "zzpicon":
            return "E2TV ZZPicon (400×170)"
        if st == "compact":
            return "Minimalny (Compact)"
        return "Podstawowy (Classic E2)"

    def build_native_skin_json(self):
        """Buduje kompaktowy payload JSON przekazywany do TvVlcController / TvExoController."""
        m = self.active_skin["metrics"]
        hud_lvl = self.effective_hud_level()
        hud_pref = self.effective_hud_style_level()
        eff_ib_style = self.effective_infobar_style()
        eff_picon_type = self.effective_infobar_picon_type()
        ib_alpha = float(self.infobar_cfg("alpha", -1.0))
        if ib_alpha >= 0.25:
            final_ib_alpha = ib_alpha
        elif eff_ib_style == "glass":
            final_ib_alpha = min(float(m.get("infobar_alpha", 0.78)), 0.78)
        else:
            final_ib_alpha = float(m.get("infobar_alpha", 0.91))
        final_hud_alpha = min(float(self.color("hud_bg")[3]), 0.76) if self.effective_hud_matches_glass() else float(self.color("hud_bg")[3])
        ib_rad = float(self.infobar_cfg("radius", -1.0))
        ib_mx = float(self.infobar_cfg("margin_x", -1.0))
        ib_mb = float(self.infobar_cfg("margin_bottom", -1.0))

        eff_ib_timeout_ms = self.effective_infobar_timeout_ms()

        payload = {
            "skin_id": self.active_skin["id"],
            "frameless": bool(self.is_frameless() or eff_ib_style == "glass"),
            "infobar_style": eff_ib_style,
            "infobar_picon_type": eff_picon_type,
            "infobar_timeout_ms": int(eff_ib_timeout_ms),
            "hud_match_metrix": bool(self.effective_hud_matches_metrix()),
            "hud_match_glass": bool(self.effective_hud_matches_glass()),
            "hud_level": int(hud_lvl),
            "hud_preferred_level": int(hud_pref),
            "top_hud": bool(hud_lvl > 0),
            "radius_dp": float(m.get("radius_panel", 10.0)),
            "overscan_x_dp": float(m.get("overscan_x", 0.0)),
            "overscan_y_dp": float(m.get("overscan_y", 0.0)),
            "font_scale": float(m.get("font_scale", 1.0)),
            "infobar": {
                "style": eff_ib_style,
                "picon_type": eff_picon_type,
                "timeout_ms": int(eff_ib_timeout_ms),
                "radius_dp": ib_rad,
                "alpha": final_ib_alpha,
                "margin_x_dp": ib_mx,
                "margin_bottom_dp": ib_mb,
                "accent_bar_dp": float(self.infobar_cfg("accent_bar_dp", 3.0)),
                "show_clock": bool(self.infobar_cfg("show_clock", True)),
                "show_next_epg": bool(self.infobar_cfg("show_next_epg", True)),
                "show_badges_bar": bool(self.infobar_cfg("show_badges_bar", True)),
                "show_hint": bool(self.infobar_cfg("show_hint", True)),
                "hud_match_style": bool(self.infobar_cfg("hud_match_style", True)),
            },
            "colors": {
                "infobar_bg": rgba_to_android_argb(self.color("infobar_bg"), alpha_override=final_ib_alpha),
                "infobar_border": rgba_to_android_argb(self.color("infobar_border")),
                "hud_bg": rgba_to_android_argb(self.color("hud_bg"), alpha_override=final_hud_alpha),
                "accent": rgba_to_android_argb(self.color("accent")),
                "accent_secondary": rgba_to_android_argb(self.color("accent_secondary")),
                "text_primary": rgba_to_android_argb(self.color("text_primary")),
                "text_secondary": rgba_to_android_argb(self.color("text_secondary")),
                "text_muted": rgba_to_android_argb(self.color("text_muted")),
                "live_dot": rgba_to_android_argb(self.color("live_dot")),
                "error": rgba_to_android_argb(self.color("error")),
                "warning": rgba_to_android_argb(self.color("warning")),
            },
            "badges": dict(self.active_skin.get("badges", DEFAULT_BADGES)),
        }
        return json.dumps(payload, separators=(",", ":"), ensure_ascii=False)
