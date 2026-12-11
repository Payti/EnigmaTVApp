#!/usr/bin/env bash
set -euo pipefail

APP_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
VENV_ACTIVATE="$APP_DIR/venv/bin/activate"
E_DRIVE="${E_DRIVE:-/media/sf_E_DRIVE}"
SPEC_FILE="$APP_DIR/buildozer.spec"
BACKUP_ROOT_NAME="_backup"
BACKUP_ROOT="$APP_DIR/$BACKUP_ROOT_NAME"

cd "$APP_DIR"

# Opcjonalna zmiana wersji: ./build_and_backup.sh 3.3
if [[ -n "${1:-}" ]]; then
    NEW_VER="$1"
    sed -i "s/^version = .*/version = ${NEW_VER}/" "$SPEC_FILE"
    echo "[INFO] Ustawiono wersję w buildozer.spec na: ${NEW_VER}"
fi

VER="$(awk -F'=' '/^version[[:space:]]*=/{gsub(/[[:space:]]/, "", $2); print $2; exit}' "$SPEC_FILE")"
if [[ -z "$VER" ]]; then
    echo "[BŁĄD] Nie udało się odczytać wersji z $SPEC_FILE"
    exit 1
fi

BNAME="backup_v${VER}"
BDIR="$BACKUP_ROOT/$BNAME"

echo "============================================================"
echo " Enigma2 TV — budowanie i backup wersji v${VER}"
echo " Katalog projektu: $APP_DIR"
echo " Katalog backupu:  $BDIR"
echo "============================================================"

# 1. Sprawdź wolne miejsce na partycji projektu
FREE_MB="$(df -Pm "$APP_DIR" | awk 'NR==2 {print $4}')"
echo "[INFO] Wolne miejsce na dysku: ${FREE_MB} MB"
if (( FREE_MB < 1200 )); then
    echo "[UWAGA] Mało miejsca na dysku (poniżej 1200 MB) — Gradle może zgłosić brak miejsca!"
fi

# 2. Aktywuj venv i sprawdź składnię Pythona przed budowaniem
if [[ ! -f "$VENV_ACTIVATE" ]]; then
    echo "[BŁĄD] Brak środowiska venv w $APP_DIR/venv — utwórz je poleceniem: python3 -m venv venv"
    exit 1
fi
# shellcheck disable=SC1090
source "$VENV_ACTIVATE"
shopt -s nullglob
PY_FILES=("$APP_DIR"/*.py)
shopt -u nullglob
if (( ${#PY_FILES[@]} == 0 )); then
    echo "[BŁĄD] Brak plików *.py w $APP_DIR"
    exit 1
fi
echo "[1/5] Sprawdzanie składni plików Pythona (${#PY_FILES[@]}): ${PY_FILES[*]##*/}"
python3 -m py_compile "${PY_FILES[@]}"

# 3. Wyklucz _backup z buildozer.spec i .gitignore (oraz usuń stare wpisy backup_v*)
echo "[2/5] Aktualizacja wykluczeń ($BACKUP_ROOT_NAME) w buildozer.spec i .gitignore..."
python3 - "$SPEC_FILE" "$BACKUP_ROOT_NAME" << 'PYEOF'
import re
import sys
from pathlib import Path

spec_path = Path(sys.argv[1])
backup_root = sys.argv[2]
text = spec_path.read_text(encoding="utf-8")

m = re.search(r"(?m)^source\.exclude_dirs\s*=\s*(.*)$", text)
if m:
    dirs = [
        d.strip()
        for d in m.group(1).split(",")
        if d.strip() and not d.strip().startswith("backup_v")
    ]
    for req in ("venv", "tests", "bin", ".buildozer", ".git", backup_root, "__pycache__"):
        if req not in dirs:
            dirs.append(req)
    text = text[:m.start()] + "source.exclude_dirs = " + ", ".join(dirs) + text[m.end():]
elif re.search(r"(?m)^#\s*source\.exclude_dirs\s*=", text):
    text = re.sub(
        r"(?m)^#\s*source\.exclude_dirs\s*=.*",
        f"source.exclude_dirs = venv, tests, bin, .buildozer, .git, {backup_root}, screenshots, .github, __pycache__",
        text,
        count=1,
    )
else:
    text += f"\nsource.exclude_dirs = venv, tests, bin, .buildozer, .git, {backup_root}, screenshots, .github, __pycache__\n"

spec_path.write_text(text, encoding="utf-8")
PYEOF

touch "$APP_DIR/.gitignore"
grep -qxF "${BACKUP_ROOT_NAME}/" "$APP_DIR/.gitignore" || echo "${BACKUP_ROOT_NAME}/" >> "$APP_DIR/.gitignore"
grep -qxF "backup_v*/" "$APP_DIR/.gitignore" || echo "backup_v*/" >> "$APP_DIR/.gitignore"

# 4. Zbuduj APK
echo "[3/5] Budowanie APK (buildozer -v android debug)..."
buildozer -v android debug

APK_PATH="$(ls -t "$APP_DIR/bin"/enigma2tv-"${VER}"-*-debug.apk 2>/dev/null | head -n 1 || true)"
if [[ -z "$APK_PATH" || ! -f "$APK_PATH" ]]; then
    echo "[BŁĄD] Nie znaleziono zbudowanego pliku bin/enigma2tv-${VER}-*-debug.apk"
    exit 1
fi
APK_NAME="$(basename "$APK_PATH")"
echo "[OK] Zbudowano: $APK_PATH"

# 5. Utwórz wersjonowany backup w katalogu _backup/backup_v<VER>
echo "[4/5] Tworzenie backupu w $BDIR..."
mkdir -p "$BACKUP_ROOT"
rm -rf "$BDIR"
mkdir -p "$BDIR/p4a_patches"

for f in "${PY_FILES[@]}"; do
    [[ -f "$f" ]] && cp -a "$f" "$BDIR/"
done

for f in buildozer.spec icon.png banner.png presplash.png build_and_backup.sh README.md; do
    [[ -f "$APP_DIR/$f" ]] && cp -a "$APP_DIR/$f" "$BDIR/"
done

P4A_BUILD_PY="$APP_DIR/.buildozer/android/platform/python-for-android/pythonforandroid/build.py"
[[ -f "$P4A_BUILD_PY" ]] && cp -a "$P4A_BUILD_PY" "$BDIR/p4a_patches/build.py"
[[ -f "$HOME/.gradle/gradle.properties" ]] && cp -a "$HOME/.gradle/gradle.properties" "$BDIR/p4a_patches/"

cp -a "$APK_PATH" "$BDIR/$APK_NAME"

TMP_TAR="/tmp/EnigmaTVApp_src_v${VER}_$$.tar.gz"
tar --exclude='*.apk' --exclude='*.tar.gz' -czf "$TMP_TAR" -C "$BACKUP_ROOT" "$BNAME"
mv -f "$TMP_TAR" "$BDIR/EnigmaTVApp_src_v${VER}.tar.gz"

# 6. Opcjonalne kopiowanie na dysk zewnętrzny / folder współdzielony
echo "[5/5] Kopiowanie zewnętrzne ($E_DRIVE)..."
if [[ -d "$E_DRIVE" ]]; then
    if [[ -w "$E_DRIVE" ]]; then
        CP_CMD=(cp)
        MKDIR_CMD=(mkdir)
        LS_CMD=(ls)
    else
        CP_CMD=(sudo cp)
        MKDIR_CMD=(sudo mkdir)
        LS_CMD=(sudo ls)
    fi
    "${CP_CMD[@]}" -a "$APK_PATH" "$E_DRIVE/$APK_NAME"
    "${MKDIR_CMD[@]}" -p "$E_DRIVE/EnigmaTVApp_v${VER}"
    "${CP_CMD[@]}" -a "$BDIR/EnigmaTVApp_src_v${VER}.tar.gz" "$BDIR/$APK_NAME" "$E_DRIVE/EnigmaTVApp_v${VER}/"
else
    echo "[INFO] Katalog $E_DRIVE nie istnieje — pominięto kopiowanie zewnętrzne (backup jest w $BDIR)."
fi

echo ""
echo "============================================================"
echo " GOTOWE (v${VER})"
echo "============================================================"
ls -lh "$BDIR"
if [[ -d "$E_DRIVE" ]]; then
    "${LS_CMD[@]}" -lh "$E_DRIVE/$APK_NAME" "$E_DRIVE/EnigmaTVApp_v${VER}/"
fi
