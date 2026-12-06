# -*- coding: utf-8 -*-
"""
Enigma2 TV v2.7 — Eksport i import ustawień (JSON / QR / LAN).

Funkcje:
  - Atomowy eksport i import pełnej konfiguracji do/z pliku JSON (enigma_backup.json).
  - Lekki, tymczasowy serwer WWW w sieci lokalnej (LAN) do kopiowania ustawień przez
    przeglądarkę telefonu/PC lub bezpośrednio między dwoma urządzeniami Android TV.
  - Wbudowany generator kodów QR (ISO/IEC 18004, Byte mode, ECC-L, wersje 1–5)
    w czystym Pythonie (zero zewnętrznych bibliotek) z ostrym renderem na Texture Kivy.
  - Okno dialogowe ConfigBackupModal w pełni obsługiwane pilotem Android TV.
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

BACKUP_FILENAME = "enigma_backup.json"
DEFAULT_LAN_PORT = 8765

# Dozwolone klucze konfiguracji (zgodne z v2.5 i v2.7 — bez śmieciowych/niebezpiecznych pól)
ALLOWED_CONFIG_KEYS = {
    "ip", "web_port", "stream_port", "username", "password", "stream_auth",
    "backup_ip", "backup_web_port", "backup_stream_port",
    "backup_username", "backup_password", "backup_stream_auth",
    "picon_dir", "e2i_proxy_port", "video_engine", "pig_mode",
    "deinterlace_mode", "afr_mode", "auto_refresh_rate",
    "remote_mode", "custom_keymap",
    "skin_id", "hud_style", "hud_mode", "use_user_skin", "user_skin_slot",
    "zap_before_stream", "autostart_last_channel",
    "quick_zap_minibar", "long_ok_action",
    "last_sref", "last_bouquet_idx",
}


# =============================================================================
# CZYSTY GENERATOR KODÓW QR (ISO/IEC 18004, ECC-L, Wersje 1–5, do 106 bajtów)
# =============================================================================
_QR_VER_SPECS = [
    # (version, size, data_codewords, ecc_codewords, alignment_centers)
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
    # ECC-L = 01 (2 bity) + mask_id (3 bity) -> BCH(15, 5) XOR 0x5412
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
    # Run-length rows & cols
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
    # 2x2 blocks
    for r in range(n - 1):
        for c in range(n - 1):
            v = mat[r][c]
            if v == mat[r][c + 1] == mat[r + 1][c] == mat[r + 1][c + 1]:
                score += 3
    # Balance dark/light
    dark = sum(sum(row) for row in mat)
    pct = (dark * 100.0) / float(n * n)
    score += int(abs(pct - 50.0) // 5) * 10
    return score


def encode_qr_matrix(text):
    """Generuje macierz QR (lista wierszy 0/1) dla tekstu UTF-8 (do 106 bajtów)."""
    raw = str(text or "").encode("utf-8")
    spec = None
    for cand in _QR_VER_SPECS:
        # 4 bity trybu + 8 bitów długości + 8*N danych + do 4 bitów terminatora
        if len(raw) <= cand[2] - 2:
            spec = cand
            break
    if spec is None:
        raw = raw[:106]
        spec = _QR_VER_SPECS[-1]

    _ver, n, data_cw, ecc_cw, align_centers = spec

    # Strumień bitów (Byte mode 0100 + 8-bit length)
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

    # Konstrukcja macierzy wzorców stałych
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

    # Wzorce taktujące (timing patterns)
    for i in range(8, n - 8):
        _set_func(6, i, (i % 2) == 0)
        _set_func(i, 6, (i % 2) == 0)

    # Wzorce wyrównujące (alignment patterns)
    for ar in align_centers:
        for ac in align_centers:
            if is_func[ar][ac]:
                continue
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    dark = (max(abs(dr), abs(dc)) != 1)
                    _set_func(ar + dr, ac + dc, dark)

    # Rezerwacja pól formatu
    for i in range(9):
        if i != 6:
            _set_func(8, i, False)
            _set_func(i, 8, False)
    for i in range(8):
        _set_func(8, n - 1 - i, False)
    for i in range(7):
        _set_func(n - 1 - i, 8, False)

    # Ciemny moduł (dark module) — zawsze 1 na pozycji (n - 8, 8)
    _set_func(n - 8, 8, True)

    # Umieszczenie bitów danych zygzakiem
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

    # Wybór optymalnej maski (0..7)
    best_mat = None
    best_score = 10 ** 9
    for mask_id in range(8):
        cand = [row[:] for row in base]
        for r in range(n):
            for c in range(n):
                if not is_func[r][c] and _qr_mask_cond(mask_id, r, c):
                    cand[r][c] ^= 1
        fmt = _qr_format_bits_l(mask_id)
        # Wpisanie 15 bitów formatu (MSB = bit 14 -> pozycja 0)
        f_bits = [(fmt >> i) & 1 for i in range(15)]
        # Lewy górny
        coords1 = [
            (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), (8, 7), (8, 8),
            (7, 8), (5, 8), (4, 8), (3, 8), (2, 8), (1, 8), (0, 8),
        ]
        # Dolny lewy + prawy górny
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
    # Kivy Texture ma y=0 na dole — odwracamy wiersze, żeby góra QR była na górze ekranu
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
# POMOCNIKI SIECIOWE I MENEDŻER EKSPORTU/IMPORTU JSON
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

    for pk in ("web_port", "stream_port", "backup_web_port", "backup_stream_port"):
        if pk in cleaned:
            pv = str(cleaned[pk] or "").strip()
            if pv and not (pv.isascii() and pv.isdigit() and 1 <= int(pv) <= 65535):
                raise ValueError(f"Nieprawidłowy port ({pk}): {pv}")
            cleaned[pk] = pv

    return cleaned


class ConfigBackupManager:
    """Obsługuje zapis/odczyt pliku enigma_backup.json i import po LAN."""

    def __init__(self, user_data_dir="", app_version="2.7"):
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

    def import_from_lan_url(self, host_or_url, timeout=6.0):
        s = str(host_or_url or "").strip()
        if not s:
            raise ValueError("Podaj adres IP drugiego telewizora/boxa.")
        if not s.startswith(("http://", "https://")):
            if ":" not in s:
                s = f"http://{s}:{DEFAULT_LAN_PORT}/config.json"
            else:
                s = f"http://{s}/config.json"
        elif not s.rstrip("/").endswith(".json"):
            s = s.rstrip("/") + "/config.json"
        req = urllib.request.Request(s, headers={"User-Agent": "EnigmaTV-ConfigSync"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = json.loads(resp.read().decode("utf-8", "replace"))
        return sanitize_imported_config(raw), s


# =============================================================================
# TYMCZASOWY SERWER HTTP LAN (EKSORT / IMPORT PRZEZ TELEFON LUB TV->TV)
# =============================================================================
_WEB_UI_HTML = """<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Enigma2 TV — Transfer konfiguracji LAN</title>
<style>
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
         background: #0b101b; color: #eef3fa; margin: 0; padding: 18px; }
  .card { max-width: 680px; margin: 0 auto 16px auto; background: #131b2c;
          border: 1px solid #2b4466; border-radius: 12px; padding: 18px; }
  h1 { margin: 0 0 6px 0; font-size: 20px; color: #5cc8ff; }
  h2 { margin: 0 0 10px 0; font-size: 16px; color: #52d9a0; }
  p { color: #a8b7cc; font-size: 14px; line-height: 1.45; }
  .btn { display: inline-block; background: #1e6fa8; color: #fff; border: none;
         border-radius: 8px; padding: 11px 18px; font-size: 15px; font-weight: 600;
         text-decoration: none; cursor: pointer; margin-top: 8px; }
  .btn-green { background: #1d8a5c; }
  textarea { width: 100%; box-sizing: border-box; min-height: 180px; background: #090e18;
             color: #dce8f8; border: 1px solid #355070; border-radius: 8px; padding: 10px;
             font-family: monospace; font-size: 12px; }
  input[type=file] { color: #cfe0f5; margin: 8px 0; display: block; }
  #msg { margin-top: 10px; font-weight: 600; }
</style>
</head>
<body>
  <div class="card">
    <h1>Enigma2 TV — Kopia i transfer ustawień (LAN)</h1>
    <p>Pobierz bieżącą konfigurację z tego telewizora lub wyślij zapisany plik <b>enigma_backup.json</b>, aby przenieść ustawienia bez wpisywania pilotem.</p>
    <a class="btn" href="/download">Pobierz enigma_backup.json</a>
  </div>
  <div class="card">
    <h2>Wgraj konfigurację na ten telewizor</h2>
    <input type="file" id="fileInput" accept=".json,application/json">
    <textarea id="jsonBox" placeholder="Lub wklej tutaj zawartość pliku enigma_backup.json..."></textarea>
    <button class="btn btn-green" onclick="uploadCfg()">Wyślij i zastosuj na TV</button>
    <div id="msg"></div>
  </div>
<script>
document.getElementById('fileInput').addEventListener('change', function(ev) {
  const f = ev.target.files[0];
  if (!f) return;
  const r = new FileReader();
  r.onload = function() { document.getElementById('jsonBox').value = r.result; };
  r.readAsText(f);
});
async function uploadCfg() {
  const msg = document.getElementById('msg');
  const txt = document.getElementById('jsonBox').value.trim();
  if (!txt) { msg.style.color = '#ff6b6b'; msg.textContent = 'Wklej JSON lub wybierz plik.'; return; }
  msg.style.color = '#5cc8ff'; msg.textContent = 'Wysyłanie na TV...';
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
</script>
</body>
</html>
"""


class ConfigLanServer:
    """Lekki serwer HTTP działający wyłącznie gdy otwarte jest okno transferu LAN/QR."""

    def __init__(self, get_payload_fn, on_import_fn, preferred_port=DEFAULT_LAN_PORT):
        self.get_payload_fn = get_payload_fn
        self.on_import_fn = on_import_fn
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

            def do_GET(self):
                path = urllib.parse.urlsplit(self.path).path
                if path in ("/", "/index.html"):
                    self._send(200, "text/html; charset=utf-8", _WEB_UI_HTML.encode("utf-8"))
                elif path in ("/config.json", "/download"):
                    payload = server_ref.get_payload_fn()
                    raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
                    hdrs = {"Content-Disposition": f'attachment; filename="{BACKUP_FILENAME}"'} if path == "/download" else None
                    self._send(200, "application/json; charset=utf-8", raw, extra_headers=hdrs)
                else:
                    self._send(404, "text/plain; charset=utf-8", b"Not found")

            def do_POST(self):
                path = urllib.parse.urlsplit(self.path).path
                if path != "/import":
                    self._send(404, "application/json; charset=utf-8", b'{"ok":false,"error":"Not found"}')
                    return
                try:
                    length = int(self.headers.get("Content-Length") or "0")
                    if length <= 0 or length > 262144:
                        raise ValueError("Nieprawidłowy rozmiar danych (maks. 256 KB).")
                    body = self.rfile.read(length).decode("utf-8", "replace")
                    parsed = json.loads(body)
                    cleaned = sanitize_imported_config(parsed)
                    if server_ref.on_import_fn:
                        Clock.schedule_once(lambda dt, c=cleaned: server_ref.on_import_fn(c, "LAN WWW"))
                    out = json.dumps({"ok": True, "message": "Konfiguracja zapisana i zastosowana na TV."}).encode("utf-8")
                    self._send(200, "application/json; charset=utf-8", out)
                except Exception as e:
                    out = json.dumps({"ok": False, "error": str(e)}).encode("utf-8")
                    self._send(400, "application/json; charset=utf-8", out)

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
# OKNO DIALOGOWE EKSPORTU / IMPORTU (JSON / QR / LAN) DLA PILOTA ANDROID TV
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
    def __init__(self, text, accent=(0.40, 0.78, 0.96, 1), font_size=13.5, **kwargs):
        super().__init__(padding=(dp(12), dp(4)), **kwargs)
        self._accent = accent
        with self.canvas.before:
            self._bg_col = Color(0.07, 0.09, 0.13, 0.95)
            self._bg_rect = RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(7)])
            self._bd_col = Color(0.28, 0.34, 0.42, 0.70)
            self._bd_line = Line(rounded_rectangle=(self.x, self.y, self.width, self.height, dp(7)), width=1.0)
            self._acc_col = Color(*accent)
            self._acc_rect = Rectangle(pos=self.pos, size=(0, 0))
        self.bind(pos=self._redraw, size=self._redraw)
        self.lbl = _mk_lbl(text, font_size=font_size, halign="center", bold=True, shorten=False)
        self.add_widget(self.lbl)

    def set_focus(self, focused, danger=False):
        if focused:
            self._bg_col.rgba = (0.56, 0.13, 0.15, 0.98) if danger else (0.12, 0.34, 0.54, 0.98)
            self._bd_col.rgba = (0.95, 0.35, 0.35, 1) if danger else self._accent
            self._bd_line.width = 2.0
            self.lbl.color = (1, 1, 1, 1)
        else:
            self._bg_col.rgba = (0.07, 0.09, 0.13, 0.95)
            self._bd_col.rgba = (0.28, 0.34, 0.42, 0.65)
            self._bd_line.width = 1.0
            self.lbl.color = (0.92, 0.95, 0.98, 1)

    def _redraw(self, *args):
        self._bg_rect.pos = self.pos
        self._bg_rect.size = self.size
        self._bd_line.rounded_rectangle = (self.x, self.y, self.width, self.height, dp(7))
        self._acc_rect.pos = (self.x + dp(3), self.y + dp(5))
        self._acc_rect.size = (dp(3), max(0, self.height - dp(10)))


class ConfigBackupModal(ModalView):
    """Okno Eksport/Import konfiguracji (JSON / Kod QR / Serwer LAN + TV->TV pull)."""

    PAD_KEYS = [
        ["1", "2", "3", "."],
        ["4", "5", "6", ":"],
        ["7", "8", "9", "⌫"],
        ["0", "WYCZYŚĆ", "POBIERZ", "WSTECZ"],
    ]

    def __init__(self, backup_mgr, get_config_fn, on_imported_fn, theme=None, **kwargs):
        super().__init__(
            size_hint=(0.82, 0.88),
            pos_hint={"center_x": 0.5, "center_y": 0.5},
            background_color=(0, 0, 0, 0.76),
            auto_dismiss=False,
            **kwargs,
        )
        self.backup_mgr = backup_mgr
        self.get_config_fn = get_config_fn
        self.on_imported_fn = on_imported_fn
        self.theme = theme
        self.lan_server = ConfigLanServer(
            get_payload_fn=lambda: self.backup_mgr.build_export_payload(self.get_config_fn()),
            on_import_fn=self._handle_imported_config,
        )

        self.sel_idx = 0
        self.pull_mode = False
        self.pull_ip = "192.168.1."
        self.pad_r = 0
        self.pad_c = 0
        self.pad_btns = []

        acc = theme.color("accent") if theme else (0.40, 0.78, 0.96, 1)
        acc2 = theme.color("accent_secondary") if theme else (0.34, 0.80, 0.62, 1)
        bg = theme.color("bg_card") if theme else (0.030, 0.038, 0.056, 0.99)
        rad = dp(theme.metric("radius_panel", 14.0) if theme else 14.0)

        frame = BoxLayout(orientation="vertical", padding=(dp(20), dp(14)), spacing=dp(8))
        with frame.canvas.before:
            Color(*bg)
            self._f_rect = RoundedRectangle(pos=frame.pos, size=frame.size, radius=[rad])
            Color(*acc)
            self._f_line = Line(rounded_rectangle=(frame.x, frame.y, frame.width, frame.height, rad), width=1.6)
        frame.bind(pos=self._redraw_frame, size=self._redraw_frame)
        self._frame = frame
        self._f_rad = rad

        frame.add_widget(_mk_lbl(
            "EKSPORT / IMPORT USTAWIEŃ (JSON / QR / LAN)", 17.5, acc, halign="center", bold=True,
            size_hint_y=None, height=dp(26), shorten=False,
        ))

        body = BoxLayout(orientation="horizontal", spacing=dp(16))

        # Lewa kolumna: akcje pilota
        left = BoxLayout(orientation="vertical", size_hint_x=0.52, spacing=dp(8))
        self.btn_export = _SyncBtn("1. Eksportuj ustawienia do pliku JSON", accent=acc2, size_hint_y=None, height=dp(44))
        self.btn_import = _SyncBtn("2. Importuj ustawienia z pliku JSON", accent=acc, size_hint_y=None, height=dp(44))
        self.btn_lan = _SyncBtn("3. Udostępnij przez LAN + Kod QR", accent=(0.94, 0.78, 0.20, 1), size_hint_y=None, height=dp(44))
        self.btn_pull = _SyncBtn("4. Pobierz ustawienia z innego TV (IP)", accent=(0.76, 0.56, 1.0, 1), size_hint_y=None, height=dp(44))
        self.btn_close = _SyncBtn("Zamknij", accent=(0.60, 0.65, 0.72, 1), size_hint_y=None, height=dp(42))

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
            "Wybierz akcję pilotem. Serwer LAN/QR pozwala przesłać konfigurację z telefonu lub na drugi TV.",
            12.5, (0.78, 0.84, 0.92, 1), valign="top", shorten=False, size_hint_y=1,
        )
        left.add_widget(self.status_lbl)
        body.add_widget(left)

        # Prawa kolumna: QR/LAN panel albo mini-klawiatura IP do pobrania z innego TV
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
            "Uruchom opcję #3, aby wygenerować kod QR\ni adres WWW w domowej sieci Wi-Fi / LAN.",
            13, acc2, halign="center", valign="top", bold=True, shorten=False,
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
                btn = _SyncBtn(kl, accent=acc2 if kl == "POBIERZ" else acc, font_size=fs)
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
            self.btn_lan.lbl.text = "3. Udostępnij przez LAN + Kod QR"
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
            self.qr_url_lbl.text = f"{url}\n(Port {self.lan_server.port} — działa w tej samej sieci Wi-Fi/LAN)"
            self.btn_lan.lbl.text = "3. Zatrzymaj serwer LAN + QR"
            self.status_lbl.color = (0.34, 0.88, 0.58, 1)
            self.status_lbl.text = f"Serwer LAN aktywny pod {url}\nMożesz pobrać lub wysłać plik JSON z telefonu / innego TV."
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
        self.status_lbl.text = f"Pobieram konfigurację z {target}..."

        def _worker():
            try:
                cleaned, full_url = self.backup_mgr.import_from_lan_url(target)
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
