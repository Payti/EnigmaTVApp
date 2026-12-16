# -*- coding: utf-8 -*-
"""
Enigma2 TV v3.4 — Eksport i import ustawień + skórek użytkownika skin_userXX.json (JSON / QR / LAN).

Funkcje:
  - Atomowy eksport i import pełnej konfiguracji do/z pliku JSON (enigma_backup.json).
  - Pełny backup i wgrywanie pliku skin_user.json oraz slotów skin_user01.json–skin_user16.json
    (wraz z sekcją "infobar") przez przeglądarkę telefonu/PC po zeskanowaniu kodu QR lub przez LAN.
  - Eksport i import zbiorczej paczki wszystkich skórek (enigma_skins_bundle.json) oraz transfer TV <-> TV.
  - Wbudowany generator kodów QR (ISO/IEC 18004, Byte mode, ECC-L, wersje 1–5) w czystym Pythonie.
"""

import http.server
import json
import os
import re
import socket
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

from kivy.app import App
from kivy.clock import Clock
from kivy.graphics import Color, Line, Rectangle, RoundedRectangle
from kivy.graphics.texture import Texture
from kivy.metrics import dp, sp
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.image import Image
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget
from kivy.utils import platform

from theme_manager import (
    USER_SKIN_SLOTS,
    normalize_user_skin_slot,
    user_skin_filename,
)

BACKUP_FILENAME = "enigma_backup.json"
SKINS_BUNDLE_FILENAME = "enigma_skins_bundle.json"
DEFAULT_LAN_PORT = 8765

# Dozwolone klucze konfiguracji (zgodne z v2.5–v3.4)
ALLOWED_CONFIG_KEYS = {
    "ip", "web_port", "stream_port", "username", "password", "stream_auth",
    "backup_ip", "backup_web_port", "backup_stream_port",
    "backup_username", "backup_password", "backup_stream_auth",
    "nas_nfs_ip", "nas_nfs_share", "nas_nfs_port", "nas_nfs_uid", "nas_nfs_gid",
    "picon_dir", "zzpicon_dir", "bigpicon_dir", "e2i_proxy_port", "video_engine", "pig_mode",
    "deinterlace_mode", "afr_mode", "auto_refresh_rate",
    "remote_mode", "custom_keymap",
    "skin_id", "infobar_style", "infobar_picon_mode", "infobar_timeout",
    "hud_style", "hud_mode", "use_user_skin", "user_skin_slot",
    "zap_before_stream", "autostart_last_channel",
    "quick_zap_minibar",
    "long_ok_action", "long_up_action", "long_down_action",
    "long_ok_vod_action", "long_up_vod_action", "long_down_vod_action",
    "last_sref", "last_bouquet_idx",
}


# =============================================================================
# CZYSTY GENERATOR KODÓW QR (ISO/IEC 18004, ECC-L, Wersje 1–5, do 106 bajtów)
# =============================================================================
_QR_VER_SPECS = [
    (1, 21, 19, 7, []),
    (2, 25, 34, 10, [6, 18]),
    (3, 29, 55, 15, [6, 22]),
    (4, 33, 80, 20, [6, 26]),
    (5, 37, 108, 26, [6, 30]),
]

_GF_EXP = [0] * 512
_GF_LOG = [0] * 256
_x = 1
for _i in range(255):
    _GF_EXP[_i] = _x
    _GF_LOG[_x] = _i
    _x <<= 1
    if _x & 0x100:
        _x ^= 0x11D
for _i in range(255, 512):
    _GF_EXP[_i] = _GF_EXP[_i - 255]


def _gf_mul(a, b):
    if a == 0 or b == 0:
        return 0
    return _GF_EXP[_GF_LOG[a] + _GF_LOG[b]]


def _rs_generator(degree):
    poly = [1]
    for i in range(degree):
        root = _GF_EXP[i]
        nxt = [0] * (len(poly) + 1)
        for j, coef in enumerate(poly):
            nxt[j] ^= coef
            nxt[j + 1] ^= _gf_mul(coef, root)
        poly = nxt
    return poly


def _rs_encode(data_bytes, ecc_len):
    gen = _rs_generator(ecc_len)
    rem = list(data_bytes) + [0] * ecc_len
    for i in range(len(data_bytes)):
        factor = rem[i]
        if factor != 0:
            for j in range(1, len(gen)):
                rem[i + j] ^= _gf_mul(gen[j], factor)
    return rem[len(data_bytes):]


def _qr_format_bits_l(mask_id):
    data = (0b01 << 3) | (mask_id & 0b111)
    rem = data << 10
    for shift in range(14, 9, -1):
        if rem & (1 << shift):
            rem ^= (0b10100110111 << (shift - 10))
    return ((data << 10) | rem) ^ 0x5412


def _qr_mask_cond(mask_id, r, c):
    if mask_id == 0:
        return (r + c) % 2 == 0
    if mask_id == 1:
        return r % 2 == 0
    if mask_id == 2:
        return c % 3 == 0
    if mask_id == 3:
        return (r + c) % 3 == 0
    if mask_id == 4:
        return ((r // 2) + (c // 3)) % 2 == 0
    if mask_id == 5:
        return ((r * c) % 2) + ((r * c) % 3) == 0
    if mask_id == 6:
        return (((r * c) % 2) + ((r * c) % 3)) % 2 == 0
    return (((r + c) % 2) + ((r * c) % 3)) % 2 == 0


def _qr_penalty(mat):
    n = len(mat)
    score = 0
    for r in range(n):
        run = 1
        for c in range(1, n):
            if mat[r][c] == mat[r][c - 1]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for c in range(n):
        run = 1
        for r in range(1, n):
            if mat[r][c] == mat[r - 1][c]:
                run += 1
            else:
                if run >= 5:
                    score += 3 + (run - 5)
                run = 1
        if run >= 5:
            score += 3 + (run - 5)
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                score += 3
    dark = sum(sum(row) for row in mat)
    pct = (dark * 100.0) / float(n * n)
    score += int(abs(pct - 50.0) // 5) * 10
    return score


def encode_qr_matrix(text):
    """Generuje macierz QR (lista wierszy 0/1) dla tekstu UTF-8 (do 106 bajtów)."""
    raw = str(text or "").encode("utf-8")
    spec = None
    for cand in _QR_VER_SPECS:
        if len(raw) <= cand[2] - 2:
            spec = cand
            break
    if spec is None:
        raw = raw[:106]
        spec = _QR_VER_SPECS[-1]

    _ver, n, data_cw, ecc_cw, align_centers = spec
    bits = []

    def _push(val, width):
        for sh in range(width - 1, -1, -1):
            bits.append((val >> sh) & 1)

    _push(0b0100, 4)
    _push(len(raw), 8)
    for b in raw:
        _push(b, 8)
    max_bits = data_cw * 8
    term = min(4, max_bits - len(bits))
    for _ in range(term):
        bits.append(0)
    while len(bits) % 8 != 0:
        bits.append(0)

    codewords = []
    for i in range(0, len(bits), 8):
        val = 0
        for j in range(8):
            val = (val << 1) | bits[i + j]
        codewords.append(val)

    pad_seq = (0xEC, 0x11)
    pidx = 0
    while len(codewords) < data_cw:
        codewords.append(pad_seq[pidx & 1])
        pidx += 1

    ecc = _rs_encode(codewords, ecc_cw)
    all_cw = codewords + ecc
    stream_bits = []
    for cw in all_cw:
        for sh in range(7, -1, -1):
            stream_bits.append((cw >> sh) & 1)

    base = [[-1] * n for _ in range(n)]
    is_func = [[False] * n for _ in range(n)]

    def _set_func(r, c, val):
        if 0 <= r < n and 0 <= c < n:
            base[r][c] = 1 if val else 0
            is_func[r][c] = True

    def _place_finder(top, left):
        for dr in range(-1, 8):
            for dc in range(-1, 8):
                r, c = top + dr, left + dc
                if 0 <= r < n and 0 <= c < n:
                    in_outer = (0 <= dr <= 6 and 0 <= dc <= 6)
                    dark = False
                    if in_outer:
                        if dr in (0, 6) or dc in (0, 6):
                            dark = True
                        elif 2 <= dr <= 4 and 2 <= dc <= 4:
                            dark = True
                    _set_func(r, c, dark)

    _place_finder(0, 0)
    _place_finder(0, n - 7)
    _place_finder(n - 7, 0)

    for i in range(8, n - 8):
        _set_func(6, i, (i % 2) == 0)
        _set_func(i, 6, (i % 2) == 0)

    for ar in align_centers:
        for ac in align_centers:
            if is_func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = (max(abs(dr), abs(dc)) != 1)
                    _set_func(ar + dr, ac + dc, dark)

    for i in range(9):
        if i != 6:
            _set_func(8, i, False)
            _set_func(i, 8, False)
    for i in range(8):
        _set_func(8, n - 1 - i, False)
    for i in range(7):
        _set_func(n - 1 - i, 8, False)

    _set_func(n - 8, 8, True)

    bit_idx = 0
    col = n - 1
    upward = True
    while col > 0:
        if col == 6:
            col -= 1
        row_range = range(n - 1, -1, -1) if upward else range(n)
        for r in row_range:
            for dc in (0, -1):
                c = col + dc
                if not is_func[r][c]:
                    bval = stream_bits[bit_idx] if bit_idx < len(stream_bits) else 0
                    base[r][c] = bval
                    bit_idx += 1
        col -= 2
        upward = not upward

    best_mat = None
    best_score = 10 ** 9
    for mask_id in range(8):
        cand = [row[:] for row in base]
        for r in range(n):
            for c in range(n):
                if not is_func[r][c] and _qr_mask_cond(mask_id, r, c):
                    cand[r][c] ^= 1
        fmt = _qr_format_bits_l(mask_id)
        f_bits = [(fmt >> i) & 1 for i in range(15)]
        coords1 = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        coords2 = [
            (n - 1, 8), (n - 2, 8), (n - 3, 8), (n - 4, 8), (n - 5, 8), (n - 6, 8), (n - 7, 8),
            (8, n - 8), (8, n - 7), (8, n - 6), (8, n - 5), (8, n - 4), (8, n - 3), (8, n - 2), (8, n - 1),
        ]
        for idx_f in range(15):
            bit_v = f_bits[14 - idx_f]
            r1, c1 = coords1[idx_f]
            r2, c2 = coords2[idx_f]
            cand[r1][c1] = bit_v
            cand[r2][c2] = bit_v
        sc = _qr_penalty(cand)
        if sc < best_score:
            best_score = sc
            best_mat = cand

    return best_mat


def qr_matrix_to_kivy_texture(matrix, scale=6, border=4):
    """Konwertuje macierz QR (0/1) na ostrą teksturę Kivy (bez rozmywania filtracją)."""
    if not matrix:
        return None
    n = len(matrix)
    full_n = n + border * 2
    img_px = full_n * scale
    buf = bytearray(img_px * img_px * 4)
    for mr in range(full_n):
        src_r = (full_n - 1 - mr) - border
        for mc in range(full_n):
            src_c = mc - border
            is_dark = (0 <= src_r < n and 0 <= src_c < n and matrix[src_r][src_c] == 1)
            rgba = b"\x0c\x10\x18\xff" if is_dark else b"\xff\xff\xff\xff"
            for sy in range(scale):
                py = mr * scale + sy
                row_off = py * img_px * 4 + (mc * scale) * 4
                buf[row_off:row_off + scale * 4] = rgba * scale
    tex = Texture.create(size=(img_px, img_px), colorfmt="rgba")
    tex.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    tex.mag_filter = "nearest"
    tex.min_filter = "nearest"
    return tex


# =============================================================================
# POMOCNIKI SIECIOWE I MENEDŻER EKSPORTU/IMPORTU JSON + SKÓREK
# =============================================================================
def get_local_lan_ip():
    """Wykrywa lokalny adres IPv4 urządzenia w sieci LAN (bez wysyłania pakietów w Internet)."""
    for target in (("192.168.1.1", 80), ("10.0.0.1", 80), ("8.8.8.8", 80)):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            try:
                s.connect(target)
                ip = s.getsockname()[0]
                if ip and not ip.startswith("127."):
                    return ip
            finally:
                s.close()
        except Exception:
            continue
    try:
        ip = socket.gethostbyname(socket.gethostname())
        if ip and not ip.startswith("127."):
            return ip
    except Exception:
        pass
    return "127.0.0.1"


def sanitize_imported_config(raw_obj):
    """Waliduje zaimportowany JSON (obsługuje format bezpośredni i kopertę {'config': {...}})."""
    if not isinstance(raw_obj, dict):
        raise ValueError("Plik nie zawiera poprawnego obiektu JSON.")
    cfg = raw_obj.get("config") if isinstance(raw_obj.get("config"), dict) else raw_obj
    if not isinstance(cfg, dict):
        raise ValueError("Brak sekcji konfiguracji w pliku JSON.")

    cleaned = {}
    for k, v in cfg.items():
        if k in ALLOWED_CONFIG_KEYS:
            cleaned[k] = v

    if not cleaned:
        raise ValueError("Plik JSON nie zawiera żadnych rozpoznanych ustawień Enigma2 TV.")

    ip = str(cleaned.get("ip") or "").strip()
    if ip:
        parts = ip.split(".")
        if not (len(parts) == 4 and all(p.isascii() and p.isdigit() and 0 <= int(p) <= 255 for p in parts)):
            raise ValueError(f"Nieprawidłowy adres IP dekodera podstawowego: {ip}")
        cleaned["ip"] = ip

    bip = str(cleaned.get("backup_ip") or "").strip()
    if bip:
        parts = bip.split(".")
        if not (len(parts) == 4 and all(p.isascii() and p.isdigit() and 0 <= int(p) <= 255 for p in parts)):
            raise ValueError(f"Nieprawidłowy adres IP dekodera zapasowego: {bip}")
        cleaned["backup_ip"] = bip

    nip = str(cleaned.get("nas_nfs_ip") or "").strip()
    if nip:
        parts = nip.split(".")
        if not (len(parts) == 4 and all(p.isascii() and p.isdigit() and 0 <= int(p) <= 255 for p in parts)):
            raise ValueError(f"Nieprawidłowy adres IP serwera NAS (NFS): {nip}")
        cleaned["nas_nfs_ip"] = nip

    if "nas_nfs_share" in cleaned:
        cleaned["nas_nfs_share"] = str(cleaned.get("nas_nfs_share") or "").strip()

    for pk in ("web_port", "stream_port", "backup_web_port", "backup_stream_port", "nas_nfs_port"):
        if pk in cleaned:
            pv = str(cleaned[pk] or "").strip()
            if pv and not (pv.isascii() and pv.isdigit() and 1 <= int(pv) <= 65535):
                raise ValueError(f"Nieprawidłowy port ({pk}): {pv}")
            cleaned[pk] = pv

    for ik in ("nas_nfs_uid", "nas_nfs_gid"):
        if ik in cleaned:
            iv = str(cleaned[ik] or "").strip()
            if iv and not (iv.isascii() and iv.isdigit() and 0 <= int(iv) <= 65535):
                raise ValueError(f"Nieprawidłowa wartość {ik}: {iv}")
            cleaned[ik] = iv

    return cleaned


class ConfigBackupManager:
    """Obsługuje zapis/odczyt pliku enigma_backup.json, paczek skin_user*.json i import po LAN."""

    def __init__(self, user_data_dir="", app_version="3.4"):
        self.user_data_dir = user_data_dir or ""
        self.app_version = app_version

    def get_candidate_paths(self):
        paths = []
        if platform == "android":
            try:
                from jnius import autoclass
                act = autoclass("org.kivy.android.PythonActivity").mActivity
                ext_dir = act.getExternalFilesDir(None)
                if ext_dir is not None:
                    paths.append(os.path.join(ext_dir.getAbsolutePath(), BACKUP_FILENAME))
            except Exception:
                pass
            paths.append(f"/storage/emulated/0/Android/data/pl.dom.enigma.enigma2tv/files/{BACKUP_FILENAME}")
            paths.append(f"/storage/emulated/0/Download/Enigma2TV/{BACKUP_FILENAME}")
            paths.append(f"/sdcard/Download/Enigma2TV/{BACKUP_FILENAME}")
            paths.append(f"/sdcard/{BACKUP_FILENAME}")

        if self.user_data_dir:
            paths.append(os.path.join(self.user_data_dir, BACKUP_FILENAME))
        paths.append(os.path.join(os.getcwd(), BACKUP_FILENAME))

        seen, unique = set(), []
        for p in paths:
            if p and p not in seen:
                seen.add(p)
                unique.append(p)
        return unique

    def get_preferred_export_path(self):
        for p in self.get_candidate_paths():
            parent = os.path.dirname(p)
            try:
                os.makedirs(parent, exist_ok=True)
                if os.access(parent, os.W_OK):
                    return p
            except Exception:
                continue
        return os.path.join(self.user_data_dir or os.getcwd(), BACKUP_FILENAME)

    def build_export_payload(self, config_data):
        clean_cfg = {k: v for k, v in (config_data or {}).items() if k in ALLOWED_CONFIG_KEYS}
        return {
            "app": "Enigma2 TV",
            "version": self.app_version,
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "config": clean_cfg,
        }

    def build_skins_bundle_payload(self, theme_manager):
        """Buduje paczkę JSON zawierającą wszystkie istniejące na urządzeniu pliki skin_user*.json."""
        skins_map = {}
        if theme_manager is not None:
            found = theme_manager.scan_available_user_skins()
            for slot_key, info in found.items():
                p = info.get("path", "")
                if p and os.path.isfile(p):
                    try:
                        with open(p, "r", encoding="utf-8") as f:
                            skins_map[slot_key] = json.load(f)
                    except Exception:
                        pass
        return {
            "app": "Enigma2 TV",
            "type": "user_skins_bundle",
            "version": self.app_version,
            "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
            "skins": skins_map,
        }

    def import_skins_bundle(self, raw_bundle, theme_manager):
        """Zapisuje skórki z paczki {'skins': {'default': {...}, '01': {...}, ...}}."""
        if theme_manager is None:
            raise RuntimeError("Brak menedżera skórek.")
        if not isinstance(raw_bundle, dict) or not isinstance(raw_bundle.get("skins"), dict):
            raise ValueError("Nieprawidłowy format paczki skórek (brak obiektu 'skins').")
        saved_files = []
        for raw_slot, skin_obj in raw_bundle["skins"].items():
            if not isinstance(skin_obj, dict):
                continue
            sl = normalize_user_skin_slot(raw_slot)
            dest, _warns = theme_manager.save_uploaded_user_skin(skin_obj, slot=sl)
            saved_files.append(os.path.basename(dest))
        return saved_files

    def export_to_file(self, config_data, target_path=None):
        dest = target_path or self.get_preferred_export_path()
        os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
        payload = self.build_export_payload(config_data)
        tmp = dest + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp, dest)
        return dest

    def find_backup_file(self):
        for p in self.get_candidate_paths():
            try:
                if os.path.isfile(p):
                    return p
            except Exception:
                continue
        return ""

    def import_from_file(self, source_path=None):
        src = source_path or self.find_backup_file()
        if not src or not os.path.isfile(src):
            raise FileNotFoundError(f"Nie znaleziono pliku {BACKUP_FILENAME}.")
        with open(src, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return sanitize_imported_config(raw), src

    def _base_lan_url(self, host_or_url):
        s = str(host_or_url or "").strip()
        if not s:
            raise ValueError("Podaj adres IP drugiego telewizora/boxa.")
        if not s.startswith(("http://", "https://")):
            if ":" not in s:
                s = f"http://{s}:{DEFAULT_LAN_PORT}"
            else:
                s = f"http://{s}"
        parsed = urllib.parse.urlsplit(s)
        return f"{parsed.scheme}://{parsed.netloc}"

    def import_from_lan_url(self, host_or_url, timeout=6.0, theme_manager=None):
        base = self._base_lan_url(host_or_url)
        cfg_url = f"{base}/config.json"
        req = urllib.request.Request(cfg_url, headers={"User-Agent": "EnigmaTV-ConfigSync"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8", "replace"))
        cleaned = sanitize_imported_config(raw)

        # Przy okazji pobierz też ewentualne pliki skin_user*.json z drugiego TV
        if theme_manager is not None:
            try:
                b_req = urllib.request.Request(f"{base}/skins/download-all", headers={"User-Agent": "EnigmaTV-ConfigSync"})
                with urllib.request.urlopen(b_req, timeout=timeout) as b_resp:
                    b_raw = json.loads(b_resp.read().decode("utf-8", "replace"))
                if isinstance(b_raw, dict) and isinstance(b_raw.get("skins"), dict) and b_raw["skins"]:
                    self.import_skins_bundle(b_raw, theme_manager)
            except Exception:
                pass
        return cleaned, cfg_url


# =============================================================================
# TYMCZASOWY SERWER HTTP LAN (USTAWIENIA + SKÓRKI skin_user.json / 01–16)
# =============================================================================
_WEB_UI_HTML = r"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Enigma2 TV v3.4 — Backup i transfer LAN (Ustawienia + Skórki)</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: #0b101b; color: #eef3fa; margin: 0; padding: 16px; }
  .card { max-width: 760px; margin: 0 auto 16px auto; background: #131b2c;
          border: 1px solid #2b4466; border-radius: 12px; padding: 18px; }
  h1 { margin: 0 0 6px 0; font-size: 20px; color: #5cc8ff; }
  h2 { margin: 0 0 10px 0; font-size: 16px; color: #52d9a0; }
  h3 { margin: 14px 0 8px 0; font-size: 14px; color: #8ad8ff; }
  p { color: #a8b7cc; font-size: 13.5px; line-height: 1.45; margin: 6px 0 10px 0; }
  .btn { display: inline-block; background: #1e6fa8; color: #fff; border: none;
         border-radius: 8px; padding: 9px 15px; font-size: 14px; font-weight: 600;
         text-decoration: none; cursor: pointer; margin: 4px 6px 4px 0; }
  .btn-green { background: #1d8a5c; }
  .btn-purple { background: #6441a5; }
  .btn-sm { padding: 5px 10px; font-size: 12px; border-radius: 6px; margin: 0; }
  textarea { width: 100%; box-sizing: border-box; min-height: 145px; background: #090e18;
             color: #dce8f8; border: 1px solid #355070; border-radius: 8px; padding: 10px;
             font-family: monospace; font-size: 12px; }
  select, input[type=file] { color: #eef3fa; background: #090e18; border: 1px solid #355070;
                             border-radius: 6px; padding: 7px 10px; font-size: 13.5px; margin: 6px 0; }
  .row { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; margin: 6px 0; }
  .slot-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
               gap: 8px; margin: 10px 0 14px 0; }
  .slot-item { background: #0c1322; border: 1px solid #243956; border-radius: 8px;
               padding: 9px 10px; display: flex; flex-direction: column; gap: 6px; }
  .slot-item.exists { border-color: #2f9e73; background: #0e1d24; }
  .slot-name { font-weight: 700; font-size: 13px; color: #5cc8ff; }
  .slot-meta { font-size: 12px; color: #9db0c8; min-height: 16px; }
  .msg { margin-top: 8px; font-weight: 600; font-size: 13.5px; }
  label.chk { display: inline-flex; align-items: center; gap: 6px; font-size: 13.5px; color: #cfe0f5; }
</style>
</head>
<body>
  <div class="card">
    <h1>Enigma2 TV v3.4 — Kopia i transfer przez LAN</h1>
    <p>Pobierz lub wgraj ustawienia aplikacji (<b>enigma_backup.json</b>) oraz własne skórki użytkownika (<b>skin_user.json</b> i sloty <b>skin_user01.json – skin_user16.json</b> z parametrami Infobaru).</p>
    <a class="btn" href="/download">Pobierz enigma_backup.json</a>
    <a class="btn btn-purple" href="/skins/download-all">Pobierz wszystkie skórki (paczka JSON)</a>
  </div>

  <div class="card">
    <h2>1. Wgraj ustawienia aplikacji (enigma_backup.json)</h2>
    <input type="file" id="fileInput" accept=".json,application/json">
    <textarea id="jsonBox" placeholder="Lub wklej tutaj zawartość pliku enigma_backup.json..."></textarea>
    <button class="btn btn-green" onclick="uploadCfg()">Wyślij i zastosuj ustawienia na TV</button>
    <div id="msg" class="msg"></div>
  </div>

  <div class="card">
    <h2>2. Skórki użytkownika (skin_user.json oraz skin_user01–16.json)</h2>
    <p>Kliknij <b>Pobierz</b> przy dowolnym slocie, aby pobrać zapisaną skórkę (lub gotowy szablon dla pustego slotu). Wgrany plik <b>skin_userXX.json</b> automatycznie wybiera właściwy numer slotu.</p>
    <div id="slotsGrid" class="slot-grid">Ładowanie listy slotów skórek...</div>

    <h3>Wgraj skórkę użytkownika na wybrany slot (lub paczkę wszystkich skórek)</h3>
    <div class="row">
      <label for="slotSelect">Slot docelowy:</label>
      <select id="slotSelect"></select>
      <label class="chk"><input type="checkbox" id="activateChk" checked> Aktywuj od razu na TV</label>
    </div>
    <input type="file" id="skinFileInput" accept=".json,application/json">
    <textarea id="skinJsonBox" placeholder="Wklej zawartość skin_user.json / skin_userXX.json lub paczki enigma_skins_bundle.json..."></textarea>
    <div class="row">
      <button class="btn btn-green" onclick="uploadSkin()">Wyślij skórkę na wybrany slot</button>
      <button class="btn btn-purple" onclick="uploadBundle()">Wgraj paczkę wszystkich skórek</button>
    </div>
    <div id="skinMsg" class="msg"></div>
  </div>

<script>
document.getElementById('fileInput').addEventListener('change', function(ev) {
  const f = ev.target.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = function() { document.getElementById('jsonBox').value = r.result; };
  r.readAsText(f);
});

document.getElementById('skinFileInput').addEventListener('change', function(ev) {
  const f = ev.target.files[0];
  if (!f) return;
  const m = f.name.toLowerCase().match(/^skin_user(\d{2})\.json$/);
  if (m) {
    const num = parseInt(m[1], 10);
    if (num >= 1 && num <= 16) {
      document.getElementById('slotSelect').value = m[1];
    }
  } else if (f.name.toLowerCase() === 'skin_user.json') {
    document.getElementById('slotSelect').value = 'default';
  }
  const r = new FileReader();
  r.onload = function() { document.getElementById('skinJsonBox').value = r.result; };
  r.readAsText(f);
});

async function loadSkins() {
  const grid = document.getElementById('slotsGrid');
  const sel = document.getElementById('slotSelect');
  const prevSel = sel.value || 'default';
  try {
    const res = await fetch('/api/skins');
    const data = await res.json();
    grid.innerHTML = '';
    sel.innerHTML = '';
    for (const s of (data.slots || [])) {
      const opt = document.createElement('option');
      opt.value = s.slot;
      opt.textContent = s.filename + (s.exists ? (' — ' + (s.name || 'zapisany')) : ' (pusty)');
      sel.appendChild(opt);

      const div = document.createElement('div');
      div.className = 'slot-item' + (s.exists ? ' exists' : '');
      const meta = s.exists
        ? ((s.name || 'Własny motyw') + (s.infobar_style ? (' • Infobar: ' + s.infobar_style) : ''))
        : 'Brak pliku (można pobrać szablon)';
      const dlText = s.exists ? 'Pobierz JSON' : 'Pobierz szablon';
      const dlHref = '/skins/download?slot=' + encodeURIComponent(s.slot) + (s.exists ? '' : '&template=1');
      div.innerHTML =
        '<div class="slot-name">' + s.filename + '</div>' +
        '<div class="slot-meta">' + meta + '</div>' +
        '<div class="row"><a class="btn btn-sm" href="' + dlHref + '">' + dlText + '</a></div>';
      grid.appendChild(div);
    }
    sel.value = prevSel;
  } catch (e) {
    grid.textContent = 'Błąd odczytu listy skórek: ' + e;
  }
}

async function uploadCfg() {
  const msg = document.getElementById('msg');
  const txt = document.getElementById('jsonBox').value.trim();
  if (!txt) { msg.style.color = '#ff6b6b'; msg.textContent = 'Wklej JSON lub wybierz plik.'; return; }
  msg.style.color = '#5cc8ff'; msg.textContent = 'Wysyłanie ustawień na TV...';
  try {
    const res = await fetch('/import', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: txt });
    const data = await res.json();
    if (data.ok) {
      msg.style.color = '#52d9a0';
      msg.textContent = 'Zastosowano pomyślnie: ' + (data.message || 'OK');
    } else {
      msg.style.color = '#ff6b6b';
      msg.textContent = 'Błąd: ' + (data.error || 'nieznany');
    }
  } catch (e) {
    msg.style.color = '#ff6b6b';
    msg.textContent = 'Błąd połączenia: ' + e;
  }
}

async function uploadSkin() {
  const msg = document.getElementById('skinMsg');
  const txt = document.getElementById('skinJsonBox').value.trim();
  const slot = document.getElementById('slotSelect').value || 'default';
  const act = document.getElementById('activateChk').checked ? '1' : '0';
  if (!txt) { msg.style.color = '#ff6b6b'; msg.textContent = 'Wybierz plik skin_user*.json lub wklej JSON.'; return; }
  msg.style.color = '#5cc8ff'; msg.textContent = 'Wysyłanie skórki na TV...';
  try {
    const res = await fetch('/skins/upload?slot=' + encodeURIComponent(slot) + '&activate=' + act, {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: txt
    });
    const data = await res.json();
    if (data.ok) {
      msg.style.color = '#52d9a0';
      msg.textContent = data.message || 'Zapisano skórkę na TV!';
      loadSkins();
    } else {
      msg.style.color = '#ff6b6b';
      msg.textContent = 'Błąd: ' + (data.error || 'nieznany');
    }
  } catch (e) {
    msg.style.color = '#ff6b6b';
    msg.textContent = 'Błąd połączenia: ' + e;
  }
}

async function uploadBundle() {
  const msg = document.getElementById('skinMsg');
  const txt = document.getElementById('skinJsonBox').value.trim();
  if (!txt) { msg.style.color = '#ff6b6b'; msg.textContent = 'Wybierz plik paczki skórek (enigma_skins_bundle.json).'; return; }
  msg.style.color = '#5cc8ff'; msg.textContent = 'Wgrywanie paczki skórek na TV...';
  try {
    const res = await fetch('/skins/upload-bundle', {
      method: 'POST', headers: {'Content-Type': 'application/json'}, body: txt
    });
    const data = await res.json();
    if (data.ok) {
      msg.style.color = '#52d9a0';
      msg.textContent = data.message || 'Wgrano paczkę skórek!';
      loadSkins();
    } else {
      msg.style.color = '#ff6b6b';
      msg.textContent = 'Błąd: ' + (data.error || 'nieznany');
    }
  } catch (e) {
    msg.style.color = '#ff6b6b';
    msg.textContent = 'Błąd połączenia: ' + e;
  }
}

loadSkins();
</script>
</body>
</html>
"""


class ConfigLanServer:
    """Lekki serwer HTTP działający wyłącznie gdy otwarte jest okno transferu LAN/QR."""

    def __init__(self, get_payload_fn, on_import_fn, theme_manager=None,
                 backup_mgr=None, on_skin_uploaded_fn=None, preferred_port=DEFAULT_LAN_PORT):
        self.get_payload_fn = get_payload_fn
        self.on_import_fn = on_import_fn
        self.theme_manager = theme_manager
        self.backup_mgr = backup_mgr
        self.on_skin_uploaded_fn = on_skin_uploaded_fn
        self.preferred_port = int(preferred_port or DEFAULT_LAN_PORT)
        self._httpd = None
        self._thread = None
        self.port = 0
        self.url = ""

    @property
    def is_running(self):
        return self._httpd is not None

    def start(self):
        if self._httpd is not None:
            return self.url

        server_ref = self

        class _Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, fmt, *args):
                pass

            def _send(self, code, content_type, body_bytes, extra_headers=None):
                self.send_response(code)
                self.send_header("Content-Type", content_type)
                self.send_header("Content-Length", str(len(body_bytes)))
                self.send_header("Cache-Control", "no-store")
                if extra_headers:
                    for hk, hv in extra_headers.items():
                        self.send_header(hk, hv)
                self.end_headers()
                self.wfile.write(body_bytes)

            def _read_json_body(self, max_bytes=1048576):
                length = int(self.headers.get("Content-Length") or "0")
                if length <= 0 or length > max_bytes:
                    raise ValueError(f"Nieprawidłowy rozmiar danych (maks. {max_bytes // 1024} KB).")
                body = self.rfile.read(length).decode("utf-8", "replace")
                return json.loads(body)

            def do_GET(self):
                parsed_url = urllib.parse.urlsplit(self.path)
                path = parsed_url.path
                qs = urllib.parse.parse_qs(parsed_url.query)

                if path in ("/", "/index.html"):
                    self._send(200, "text/html; charset=utf-8", _WEB_UI_HTML.encode("utf-8"))
                elif path in ("/config.json", "/download"):
                    payload = server_ref.get_payload_fn()
                    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                    hdrs = {"Content-Disposition": f'attachment; filename="{BACKUP_FILENAME}"'} if path == "/download" else None
                    self._send(200, "application/json; charset=utf-8", raw, extra_headers=hdrs)
                elif path == "/api/skins":
                    tm = server_ref.theme_manager
                    found = tm.scan_available_user_skins() if tm is not None else {}
                    slots = []
                    for slot_key, _lbl in USER_SKIN_SLOTS:
                        info = found.get(slot_key)
                        slots.append({
                            "slot": slot_key,
                            "filename": user_skin_filename(slot_key),
                            "exists": bool(info),
                            "name": (info.get("name", "") if info else ""),
                            "infobar_style": (info.get("infobar_style", "") if info else ""),
                        })
                    out = json.dumps({"ok": True, "slots": slots}, ensure_ascii=False).encode("utf-8")
                    self._send(200, "application/json; charset=utf-8", out)
                elif path == "/skins/download":
                    tm = server_ref.theme_manager
                    if tm is None:
                        self._send(500, "application/json; charset=utf-8", b'{"ok":false,"error":"Brak ThemeManager"}')
                        return
                    slot_arg = (qs.get("slot") or ["default"])[0]
                    want_tpl = ((qs.get("template") or ["0"])[0] == "1")
                    raw_b, fname, _exists = tm.read_user_skin_raw_json(slot=slot_arg, fallback_template=want_tpl)
                    if raw_b is None:
                        raw_b, fname, _ = tm.read_user_skin_raw_json(slot=slot_arg, fallback_template=True)
                    hdrs = {"Content-Disposition": f'attachment; filename="{fname}"'}
                    self._send(200, "application/json; charset=utf-8", raw_b, extra_headers=hdrs)
                elif path == "/skins/download-all":
                    bm = server_ref.backup_mgr
                    tm = server_ref.theme_manager
                    payload = bm.build_skins_bundle_payload(tm) if bm is not None else {"skins": {}}
                    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                    hdrs = {"Content-Disposition": f'attachment; filename="{SKINS_BUNDLE_FILENAME}"'}
                    self._send(200, "application/json; charset=utf-8", raw, extra_headers=hdrs)
                else:
                    self._send(404, "text/plain; charset=utf-8", b"Not found")

            def do_POST(self):
                parsed_url = urllib.parse.urlsplit(self.path)
                path = parsed_url.path
                qs = urllib.parse.parse_qs(parsed_url.query)

                if path == "/import":
                    try:
                        parsed = self._read_json_body(max_bytes=262144)
                        cleaned = sanitize_imported_config(parsed)
                        if server_ref.on_import_fn:
                            Clock.schedule_once(lambda dt, c=cleaned: server_ref.on_import_fn(c, "LAN WWW"))
                        out = json.dumps({"ok": True, "message": "Konfiguracja zapisana i zastosowana na TV."}).encode("utf-8")
                        self._send(200, "application/json; charset=utf-8", out)
                    except Exception as e:
                        out = json.dumps({"ok": False, "error": str(e)}).encode("utf-8")
                        self._send(400, "application/json; charset=utf-8", out)
                elif path == "/skins/upload":
                    try:
                        tm = server_ref.theme_manager
                        if tm is None:
                            raise RuntimeError("Menedżer skórek niedostępny.")
                        slot_arg = normalize_user_skin_slot((qs.get("slot") or ["default"])[0])
                        activate = ((qs.get("activate") or ["1"])[0] == "1")
                        parsed = self._read_json_body(max_bytes=524288)
                        dest, warns = tm.save_uploaded_user_skin(parsed, slot=slot_arg)
                        fname = os.path.basename(dest)
                        if server_ref.on_skin_uploaded_fn:
                            Clock.schedule_once(
                                lambda dt, sl=slot_arg, dpth=dest, act=activate: server_ref.on_skin_uploaded_fn(sl, dpth, act)
                            )
                        w_txt = f" ({len(warns)} ostrz.)" if warns else ""
                        msg = f"Zapisano {fname} na TV{w_txt}" + (" i aktywowano." if activate else ".")
                        out = json.dumps({"ok": True, "filename": fname, "slot": slot_arg, "warnings": warns, "message": msg}, ensure_ascii=False).encode("utf-8")
                        self._send(200, "application/json; charset=utf-8", out)
                    except Exception as e:
                        out = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8")
                        self._send(400, "application/json; charset=utf-8", out)
                elif path == "/skins/upload-bundle":
                    try:
                        tm = server_ref.theme_manager
                        bm = server_ref.backup_mgr
                        if tm is None or bm is None:
                            raise RuntimeError("Menedżer skórek niedostępny.")
                        parsed = self._read_json_body(max_bytes=2097152)
                        saved = bm.import_skins_bundle(parsed, tm)
                        if not saved:
                            raise ValueError("Paczka nie zawierała żadnych skórek do zapisania.")
                        if server_ref.on_skin_uploaded_fn:
                            Clock.schedule_once(
                                lambda dt, cnt=len(saved): server_ref.on_skin_uploaded_fn("bundle", f"{cnt} plików", False)
                            )
                        msg = f"Wgrano {len(saved)} skórek: {', '.join(saved)}"
                        out = json.dumps({"ok": True, "saved": saved, "message": msg}, ensure_ascii=False).encode("utf-8")
                        self._send(200, "application/json; charset=utf-8", out)
                    except Exception as e:
                        out = json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False).encode("utf-8")
                        self._send(400, "application/json; charset=utf-8", out)
                else:
                    self._send(404, "application/json; charset=utf-8", b'{"ok":false,"error":"Not found"}')

        class _ReusableHTTPServer(http.server.ThreadingHTTPServer):
            allow_reuse_address = True
            daemon_threads = True

        httpd = None
        for port_try in (self.preferred_port, self.preferred_port + 1, 0):
            try:
                httpd = _ReusableHTTPServer(("0.0.0.0", port_try), _Handler)
                break
            except OSError:
                continue
        if httpd is None:
            raise OSError("Nie udało się uruchomić serwera HTTP w sieci LAN.")

        self._httpd = httpd
        self.port = httpd.server_address[1]
        ip = get_local_lan_ip()
        self.url = f"http://{ip}:{self.port}/"
        self._thread = threading.Thread(target=httpd.serve_forever, daemon=True)
        self._thread.start()
        return self.url

    def stop(self):
        httpd = self._httpd
        self._httpd = None
        self.url = ""
        self.port = 0
        if httpd is not None:
            def _killer():
                try:
                    httpd.shutdown()
                    httpd.server_close()
                except Exception:
                    pass
            threading.Thread(target=_killer, daemon=True).start()


# =============================================================================
# OKNO DIALOGOWE EKSPORTU / IMPORTU (JSON / QR / LAN + SKÓRKI skin_user01–16)
# =============================================================================
def _mk_lbl(text="", font_size=13.5, color=(0.95, 0.96, 0.98, 1), halign="left",
            valign="middle", bold=False, shorten=True, **kwargs):
    lbl = Label(
        text=text, font_size=sp(font_size), color=color, halign=halign, valign=valign,
        bold=bold, shorten=shorten, shorten_from="right", **kwargs
    )
    lbl.bind(size=lambda inst, val: setattr(inst, "text_size", val))
    return lbl


class _SyncBtn(ButtonBehavior, BoxLayout):
    def __init__(self, text, accent=(0.40, 0.78, 0.96, 1), font_size=13.5, frameless=False, **kwargs):
        super().__init__(padding=(dp(12), dp(4)), **kwargs)
        self._accent = accent
        self._frameless = bool(frameless)
        self._r = dp(2.5 if self._frameless else 7)
        with self.canvas.before:
            self._bg_col = Color(0.14, 0.18, 0.26, 0.36) if self._frameless else Color(0.07, 0.09, 0.13, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[self._r])
            self._bd_col = Color(0, 0, 0, 0) if self._frameless else Color(0.28, 0.34, 0.42, 0.70)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, self._r), width=0.01 if self._frameless else 1.0)
            self._acc_col = Color(*accent)
            self._acc_rect = Rectangle(pos=self.pos, size=(0, 0))
        self.bind(pos=self._redraw, size=self._redraw)
        self.lbl = _mk_lbl(text, font_size=font_size, halign="center", bold=True, shorten=False)
        self.add_widget(self.lbl)

    def set_focus(self, focused, danger=False):
        if focused:
            if self._frameless:
                self._bg_col.rgba = (0.56, 0.13, 0.15, 0.78) if danger else (0.22, 0.58, 0.86, 0.54)
                self._bd_col.rgba = (0, 0, 0, 0)
                self._bd_line.width = 0.01
            else:
                self._bg_col.rgba = (0.56, 0.13, 0.15, 0.98) if danger else (0.12, 0.34, 0.54, 0.98)
                self._bd_col.rgba = (0.95, 0.35, 0.35, 1) if danger else self._accent
                self._bd_line.width = 2.0
            self.lbl.color = (1, 1, 1, 1)
        else:
            if self._frameless:
                self._bg_col.rgba = (0.14, 0.18, 0.26, 0.34)
                self._bd_col.rgba = (0, 0, 0, 0)
                self._bd_line.width = 0.01
            else:
                self._bg_col.rgba = (0.07, 0.09, 0.13, 0.95)
                self._bd_col.rgba = (0.28, 0.34, 0.42, 0.65)
                self._bd_line.width = 1.0
            self.lbl.color = (0.92, 0.95, 0.98, 1)

    def _redraw(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, self._r)
        self._acc_rect.pos = (self.x + dp(3), self.y + dp(5))
        self._acc_rect.size = (dp(3), max(0, self.height - dp(10)))


class ConfigBackupModal(ModalView):
    """Okno Eksport/Import konfiguracji i skórek skin_user01–16 (JSON / Kod QR / Serwer LAN + TV->TV)."""

    PAD_KEYS = [
        ["1", "2", "3", "."],
        ["4", "5", "6", ":"],
        ["7", "8", "9", "⌫"],
        ["0", "WYCZYŚĆ", "POBIERZ", "WSTECZ"],
    ]

    def __init__(self, backup_mgr, get_config_fn, on_imported_fn, theme=None,
                 on_skin_uploaded_fn=None, **kwargs):
        super().__init__(
            size_hint=(0.84, 0.88),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.76),
            auto_dismiss=False,
            **kwargs,
        )
        self.backup_mgr = backup_mgr
        self.get_config_fn = get_config_fn
        self.on_imported_fn = on_imported_fn
        self.on_skin_uploaded_fn = on_skin_uploaded_fn
        self.theme = theme
        self.lan_server = ConfigLanServer(
            get_payload_fn=lambda: self.backup_mgr.build_export_payload(self.get_config_fn()),
            on_import_fn=self._handle_imported_config,
            theme_manager=theme,
            backup_mgr=backup_mgr,
            on_skin_uploaded_fn=self._handle_skin_uploaded,
        )

        self.sel_idx = 0
        self.pull_mode = False
        self.pull_ip = "192.168.1."
        self.pad_r = 0
        self.pad_c = 0
        self.pad_btns = []

        is_fl = bool(theme and theme.is_frameless())
        self._frameless = is_fl
        acc = theme.color("accent") if theme else (0.40, 0.78, 0.96, 1)
        acc2 = theme.color("accent_secondary") if theme else (0.34, 0.80, 0.62, 1)
        bg = (0.045, 0.065, 0.105, 0.92) if is_fl else (theme.color("bg_card") if theme else (0.030, 0.038, 0.056, 0.99))
        rad = dp(theme.metric("radius_panel", 14.0) if theme else 14.0)

        frame = BoxLayout(orientation="vertical", padding=(dp(20), dp(14)), spacing=dp(8))
        with frame.canvas.before:
            Color(*bg)
            self._f_rect = RoundedRectangle(pos=frame.pos, size=frame.size, radius=[rad])
            Color(0, 0, 0, 0) if is_fl else Color(*acc)
            self._f_line = Line(rounded_rectangle=(frame.x, frame.y, frame.width, frame.height, rad), width=0.01 if is_fl else 1.6)
        frame.bind(pos=self._redraw_frame, size=self._redraw_frame)
        self._frame = frame
        self._f_rad = rad

        frame.add_widget(_mk_lbl(
            "EKSPORT / IMPORT USTAWIEŃ I SKÓREK (JSON / QR / LAN)", 17.0, acc, halign="center", bold=True,
            size_hint_y=None, height=dp(26), shorten=False,
        ))

        body = BoxLayout(orientation="horizontal", spacing=dp(16))

        left = BoxLayout(orientation="vertical", size_hint_x=0.52, spacing=dp(8))
        self.btn_export = _SyncBtn("1. Eksportuj ustawienia do pliku JSON", accent=acc2, frameless=is_fl, size_hint_y=None, height=dp(44))
        self.btn_import = _SyncBtn("2. Importuj ustawienia z pliku JSON", accent=acc, frameless=is_fl, size_hint_y=None, height=dp(44))
        self.btn_lan = _SyncBtn("3. Serwer LAN + Kod QR (Ustawienia i Skórki)", accent=(0.94, 0.78, 0.20, 1), frameless=is_fl, size_hint_y=None, height=dp(44))
        self.btn_pull = _SyncBtn("4. Pobierz ustawienia i skórki z innego TV (IP)", accent=(0.76, 0.56, 1.0, 1), frameless=is_fl, size_hint_y=None, height=dp(44))
        self.btn_close = _SyncBtn("Zamknij", accent=(0.60, 0.65, 0.72, 1), frameless=is_fl, size_hint_y=None, height=dp(42))

        self.btn_export.bind(on_release=lambda *a: self._do_export_file())
        self.btn_import.bind(on_release=lambda *a: self._do_import_file())
        self.btn_lan.bind(on_release=lambda *a: self._toggle_lan_server())
        self.btn_pull.bind(on_release=lambda *a: self._enter_pull_mode())
        self.btn_close.bind(on_release=lambda *a: self.dismiss())

        self.menu_btns = [self.btn_export, self.btn_import, self.btn_lan, self.btn_pull, self.btn_close]
        for b in self.menu_btns:
            b.lbl.halign = "left" if b is not self.btn_close else "center"
            left.add_widget(b)

        self.status_lbl = _mk_lbl(
            "Serwer LAN + QR obsługuje kopię i wgrywanie ustawień oraz skórek skin_user.json i skin_user01–16.json.",
            12.5, (0.78, 0.84, 0.92, 1), valign="top", shorten=False, size_hint_y=1,
        )
        left.add_widget(self.status_lbl)
        body.add_widget(left)

        self.right_holder = BoxLayout(orientation="vertical", size_hint_x=0.48, spacing=dp(6))
        self._build_qr_view(acc, acc2)
        self._build_pull_view(acc, acc2)
        self.right_holder.add_widget(self.qr_box)
        body.add_widget(self.right_holder)

        frame.add_widget(body)
        frame.add_widget(_mk_lbl(
            "Góra/Dół wybór  •  OK zatwierdź  •  WSTECZ zamknij (automatycznie zatrzymuje serwer LAN)",
            11.5, (0.55, 0.60, 0.68, 1), halign="center", size_hint_y=None, height=dp(18), shorten=False,
        ))
        self.add_widget(frame)
        self.bind(on_dismiss=lambda *a: self.lan_server.stop())
        self._refresh_focus()

    def _redraw_frame(self, *args):
        f = self._frame
        self._f_rect.pos, self._f_rect.size = f.pos, f.size
        self._f_line.rounded_rectangle = (f.x, f.y, f.width, f.height, self._f_rad)

    def _build_qr_view(self, acc, acc2):
        self.qr_box = BoxLayout(orientation="vertical", spacing=dp(6), padding=(dp(8), dp(4)))
        self.qr_title_lbl = _mk_lbl(
            "Transfer LAN / Kod QR (wyłączony)", 13.5, acc, halign="center", bold=True,
            size_hint_y=None, height=dp(22), shorten=False,
        )
        self.qr_box.add_widget(self.qr_title_lbl)

        self.qr_img = Image(allow_stretch=True, keep_ratio=True, opacity=0.0, size_hint_y=1)
        self.qr_box.add_widget(self.qr_img)

        self.qr_url_lbl = _mk_lbl(
            "Uruchom opcję #3, aby wygenerować kod QR\ni zarządzać ustawieniami oraz skórkami z telefonu/PC.",
            12.8, acc2, halign="center", valign="top", bold=True, shorten=False,
            size_hint_y=None, height=dp(58),
        )
        self.qr_box.add_widget(self.qr_url_lbl)

    def _build_pull_view(self, acc, acc2):
        self.pull_box = BoxLayout(orientation="vertical", spacing=dp(6), padding=(dp(4), dp(2)))
        self.pull_box.add_widget(_mk_lbl(
            "Wpisz IP drugiego TV (z uruchomionym serwerem LAN):", 12.5, acc,
            halign="center", bold=True, size_hint_y=None, height=dp(22), shorten=False,
        ))
        self.pull_ip_lbl = _mk_lbl(
            self.pull_ip + "_", 16.5, (1, 1, 1, 1), halign="center", bold=True,
            size_hint_y=None, height=dp(32), shorten=False,
        )
        self.pull_box.add_widget(self.pull_ip_lbl)

        grid = GridLayout(cols=4, spacing=dp(5))
        self.pad_btns = []
        for r, row_keys in enumerate(self.PAD_KEYS):
            rb = []
            for c, kl in enumerate(row_keys):
                fs = 12 if len(kl) > 2 else 16
                btn = _SyncBtn(kl, accent=acc2 if kl == "POBIERZ" else acc, font_size=fs, frameless=self._frameless)
                btn.padding = (dp(2), dp(2))
                btn.bind(on_release=lambda *a, rr=r, cc=c: self._on_pad_key(rr, cc))
                grid.add_widget(btn)
                rb.append(btn)
            self.pad_btns.append(rb)
        self.pull_box.add_widget(grid)

    def _refresh_focus(self):
        for i, b in enumerate(self.menu_btns):
            b.set_focus((not self.pull_mode) and i == self.sel_idx, danger=(i == 4))
        if self.pull_mode:
            self.pull_ip_lbl.text = self.pull_ip + "_"
            for r, rb in enumerate(self.pad_btns):
                for c, btn in enumerate(rb):
                    btn.set_focus(r == self.pad_r and c == self.pad_c, danger=(self.PAD_KEYS[r][c] == "WSTECZ"))

    def _handle_imported_config(self, cleaned_cfg, source_label):
        self.status_lbl.color = (0.34, 0.88, 0.58, 1)
        self.status_lbl.text = f"Zaimportowano ustawienia ({source_label})! Zastosowano nową konfigurację."
        if self.on_imported_fn:
            self.on_imported_fn(cleaned_cfg, source_label)

    def _handle_skin_uploaded(self, slot, dest_or_info, activate):
        self.status_lbl.color = (0.34, 0.88, 0.58, 1)
        if slot == "bundle":
            self.status_lbl.text = f"Wgrano paczkę skórek przez LAN ({dest_or_info})!"
        else:
            fname = os.path.basename(dest_or_info)
            self.status_lbl.text = f"Wgrano skórkę {fname} przez LAN" + (" i aktywowano!" if activate else "!")
        if self.on_skin_uploaded_fn:
            self.on_skin_uploaded_fn(slot, dest_or_info, activate)

    def _do_export_file(self):
        try:
            dest = self.backup_mgr.export_to_file(self.get_config_fn())
            self.status_lbl.color = (0.34, 0.88, 0.58, 1)
            self.status_lbl.text = f"Zapisano kopię konfiguracji:\n{dest}"
        except Exception as e:
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = f"Błąd eksportu JSON: {e}"

    def _do_import_file(self):
        try:
            cleaned, src = self.backup_mgr.import_from_file()
            self._handle_imported_config(cleaned, os.path.basename(src))
        except Exception as e:
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = f"Błąd importu JSON: {e}"

    def _toggle_lan_server(self):
        if self.lan_server.is_running:
            self.lan_server.stop()
            self.btn_lan.lbl.text = "3. Serwer LAN + Kod QR (Ustawienia i Skórki)"
            self.qr_title_lbl.text = "Transfer LAN / Kod QR (zatrzymany)"
            self.qr_img.texture = None
            self.qr_img.opacity = 0.0
            self.qr_url_lbl.text = "Serwer LAN zatrzymany."
            self.status_lbl.color = (0.78, 0.84, 0.92, 1)
            self.status_lbl.text = "Zatrzymano serwer LAN."
            return
        try:
            url = self.lan_server.start()
            mat = encode_qr_matrix(url)
            tex = qr_matrix_to_kivy_texture(mat, scale=7, border=4)
            self.qr_img.texture = tex
            self.qr_img.opacity = 1.0 if tex else 0.0
            self.qr_title_lbl.text = "Zeskanuj kod QR telefonem lub otwórz:"
            self.qr_url_lbl.text = f"{url}\n(Ustawienia + skórki skin_user.json / 01–16)"
            self.btn_lan.lbl.text = "3. Zatrzymaj serwer LAN + QR"
            self.status_lbl.color = (0.34, 0.88, 0.58, 1)
            self.status_lbl.text = f"Serwer LAN aktywny pod {url}\nPobierz lub wgraj ustawienia i skórki skin_user01–16.json."
        except Exception as e:
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = f"Błąd startu serwera LAN: {e}"

    def _enter_pull_mode(self):
        self.pull_mode = True
        self.pad_r, self.pad_c = 0, 0
        self.right_holder.clear_widgets()
        self.right_holder.add_widget(self.pull_box)
        self._refresh_focus()

    def _exit_pull_mode(self):
        self.pull_mode = False
        self.right_holder.clear_widgets()
        self.right_holder.add_widget(self.qr_box)
        self._refresh_focus()

    def _start_lan_pull(self):
        target = self.pull_ip.strip()
        if not target:
            self.status_lbl.color = (0.95, 0.35, 0.35, 1)
            self.status_lbl.text = "Wpisz adres IP drugiego telewizora/boxa."
            return
        self.status_lbl.color = (0.40, 0.78, 0.96, 1)
        self.status_lbl.text = f"Pobieram konfigurację i skórki z {target}..."

        def _worker():
            try:
                cleaned, full_url = self.backup_mgr.import_from_lan_url(target, theme_manager=self.theme)
                Clock.schedule_once(lambda dt: self._on_pull_ok(cleaned, full_url))
            except Exception as e:
                err = f"Błąd pobierania z {target}: {e}"
                Clock.schedule_once(lambda dt, m=err: self._on_pull_err(m))

        threading.Thread(target=_worker, daemon=True).start()

    def _on_pull_ok(self, cleaned, full_url):
        self._exit_pull_mode()
        self._handle_imported_config(cleaned, full_url)

    def _on_pull_err(self, msg):
        self.status_lbl.color = (0.95, 0.35, 0.35, 1)
        self.status_lbl.text = msg

    def _on_pad_key(self, r, c):
        self.pad_r, self.pad_c = r, c
        kl = self.PAD_KEYS[r][c]
        if kl == "⌫":
            self.pull_ip = self.pull_ip[:-1]
        elif kl == "WYCZYŚĆ":
            self.pull_ip = ""
        elif kl == "WSTECZ":
            self._exit_pull_mode()
            return
        elif kl == "POBIERZ":
            self._start_lan_pull()
            return
        elif len(self.pull_ip) < 21:
            self.pull_ip += kl
        self._refresh_focus()

    def handle_key(self, key):
        if self.pull_mode:
            if key == 27:
                self._exit_pull_mode()
                return True
            if key == 8:
                self.pull_ip = self.pull_ip[:-1]
                self._refresh_focus()
                return True
            if key == 273:
                self.pad_r = (self.pad_r - 1) % len(self.PAD_KEYS)
                self._refresh_focus()
                return True
            if key == 274:
                self.pad_r = (self.pad_r + 1) % len(self.PAD_KEYS)
                self._refresh_focus()
                return True
            if key == 276:
                self.pad_c = (self.pad_c - 1) % len(self.PAD_KEYS[self.pad_r])
                self._refresh_focus()
                return True
            if key == 275:
                self.pad_c = (self.pad_c + 1) % len(self.PAD_KEYS[self.pad_r])
                self._refresh_focus()
                return True
            if key in (13, 271, 23):
                self._on_pad_key(self.pad_r, self.pad_c)
                return True
            return True

        if key == 27:
            self.dismiss()
            return True
        if key == 273:
            self.sel_idx = (self.sel_idx - 1) % len(self.menu_btns)
            self._refresh_focus()
            return True
        if key == 274:
            self.sel_idx = (self.sel_idx + 1) % len(self.menu_btns)
            self._refresh_focus()
            return True
        if key in (13, 271, 23, 275):
            if self.sel_idx == 0:
                self._do_export_file()
            elif self.sel_idx == 1:
                self._do_import_file()
            elif self.sel_idx == 2:
                self._toggle_lan_server()
            elif self.sel_idx == 3:
                self._enter_pull_mode()
            else:
                self.dismiss()
            return True
        return True
