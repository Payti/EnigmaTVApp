# Enigma2 TV

### Lekki klient dekoderów Enigma2 dla Android TV z natywnymi silnikami LibVLC i ExoPlayer (Media3) oraz odtwarzaczem NAS (NFSv3) i Blu-ray 4K UHD (BDMV / ISO)

[![Build & Release APK](https://img.shields.io/github/actions/workflow/status/Payti/EnigmaTVApp/build-apk.yml?style=flat-square&label=Build%20%26%20Release%20APK&logo=githubactions&logoColor=white)](https://github.com/Payti/EnigmaTVApp/actions/workflows/build-apk.yml)
[![Latest Release](https://img.shields.io/github/v/release/Payti/EnigmaTVApp?style=flat-square&label=Latest%20Release)](https://github.com/Payti/EnigmaTVApp/releases)
[![Last Commit](https://img.shields.io/github/last-commit/Payti/EnigmaTVApp?style=flat-square&label=Last%20Commit)](https://github.com/Payti/EnigmaTVApp/commits/main)
[![License: All Rights Reserved](https://img.shields.io/badge/license-All%20Rights%20Reserved-red?style=flat-square)](#licencja-i-prawa-autorskie)

Aplikacja **Enigma2 TV** zaprojektowana typowo pod **Android TV** i pełną obsługę zwykłym pilotem. Łączy się bezpośrednio z dekoderem w sieci lokalnej przez **OpenWebif API** (domyślnie port `80` + strumień na porcie `8001`), bez transkodowania po stronie tunera, oraz bezpośrednio z serwerem **NAS przez natywny klient NFSv3** (bez pośrednictwa dekodera), umożliwiając również natywne odtwarzanie pełnych płyt **Blu-ray 4K UHD / HD** (foldery **`BDMV`** oraz obrazy **`ISO UDF 2.50`**, w tym wielosegmentowe płyty **Seamless Branching** z wyborem wersji montażowej i rozdziałów). Odtwarzanie realizują dwa natywne silniki do wyboru w Ustawieniach: **LibVLC 3.6.0** oraz **ExoPlayer (AndroidX Media3 — tryb HW i Tunneled)** ze sprzętowym dekodowaniem (H.264 / H.265 HEVC / MPEG-2) na bezpośredniej warstwie `SurfaceView` z automatycznym dopasowaniem odświeżania ekranu (**AFR / Safe AFR 50/60/24 Hz**). Aplikacja obsługuje kanały **SD / HD / Full HD / 4K UHD** (w tym **HDR10 / HDR10+ / HLG / Dolby Vision** z konwersją **Profil 7 → Profil 8.1** w locie dla MKV i płyt Blu-ray oraz **Dolby Atmos / DTS / TrueHD** passthrough z trybami **Auto ARC / HD eARC / PCM**), streamy IPTV z bukietów, **5 wbudowanych skórek wizualnych** (w tym bezramkową **`Frameless Glass`** + własne pliki `skin_user.json` oraz `skin_user01–16.json`), **6 niezależnych stylów dolnego Infobaru** (w tym **`E2TV ZZPicon`**, **`E2TV BIG Picon`**, **`E2TV MetrixHD`** i **`E2TV Frameless Glass`** z obsługą pikon `220×132`, panoramicznych **zzpikon `400×170`** oraz **BIG pikon `400×240`**), **Pełny i Mini HUD z sygnałem SAT, parametrami transpondera, statusem FTA/CA, pingiem dekoderów i NAS oraz wykresem bitrate 120 s**, **przeglądarkę nagrań (HDD/NAS), bezpośrednią przeglądarkę udziałów NAS (NFSv3) i menedżer timerów** oraz **eksport i import ustawień i skórek (JSON / QR / LAN)**.

Przetestowano na: **Philips 65OLED806 (Android TV 11)**, **Philips 65PUS8536 (Android TV 11)**, **NVIDIA Shield TV 2017**, **Xiaomi Mi Box 4K**.

---

## Zrzuty ekranu

| NAS (NFSv3) — Wykrywanie folderów `BDMV` i obrazów `Blu-ray ISO` | Blu-ray 4K UHD — Wybór tytułu / wersji montażowej (`.mpls`) i rozdziałów |
| :---: | :---: |
| ![Blu-ray BDMV i ISO na NAS NFSv3](screenshots/bd01.png) | ![Blu-ray wybór tytułu mpls i rozdziałów](screenshots/bd02.png) |

| Blu-ray 4K UHD — Odtwarzanie `Dolby Vision` (`P7 → P8.1`) + Infobar / HUD | Blu-ray 4K UHD — Menu wyboru ścieżek `AUDIO` (`AC3 Core / TrueHD / DTS` + tryb ARC/eARC) |
| :---: | :---: |
| ![Blu-ray 4K UHD odtwarzanie z NAS](screenshots/bd03.png) | ![Blu-ray menu ścieżek Audio i tryby ARC eARC](screenshots/bd04.png) |

| Blu-ray 4K UHD — Menu `NAPISY (PGS)` i zakładka `WIDEO (DV / HDR10)` | Blu-ray 4K UHD — Seamless Branching (`HDR10+ / DTS-HD MA`) z Pełnym HUD |
| :---: | :---: |
| ![Blu-ray napisy PGS i zakładka Wideo DV HDR](screenshots/bd05.png) | ![Blu-ray 4K UHD Seamless Branching i HUD](screenshots/bd06.png) |

| Konfiguracja serwera NAS (NFSv3) w Ustawieniach | Przeglądarka katalogów i plików NAS (NFSv3) |
| :---: | :---: |
| ![Konfiguracja serwera NAS NFSv3](screenshots/nas01.png) | ![Przeglądarka plików NAS NFSv3](screenshots/nas02.png) |

| Wybór pliku 4K UHD bezpośrednio z udziału NAS | Odtwarzanie 4K UHD 100+ Mbps z NAS (NFSv3) + Pełny HUD i ping NAS |
| :---: | :---: |
| ![Wybór pliku 4K z NAS](screenshots/nas03.png) | ![Odtwarzanie 4K UHD z NAS i Pełny HUD](screenshots/nas04.png) |

| NAS VOD — Menu `AUDIO` (`Dolby Atmos` + przełącznik `Auto / PCM FFmpeg`) | NAS VOD — Zakładka `WIDEO (DV/HDR)` (`Dolby Vision` ↔ `HDR10`) |
| :---: | :---: |
| ![Menu AUDIO Atmos i PCM FFmpeg](screenshots/mkv_04.png) | ![Zakładka WIDEO DV i HDR10](screenshots/mkv_05.png) |

| NAS VOD — MKV w trybie `Dolby Vision` + `E-AC3 5.1 ATMOS` | NAS VOD — Ten sam plik po przełączeniu na `HDR10` |
| :---: | :---: |
| ![MKV Dolby Vision i Atmos](screenshots/mkv_06.png) | ![MKV wymuszony HDR10](screenshots/mkv_07.png) |

| NAS VOD — Odtwarzanie `MKV` 4K UHD `Dolby Vision` (`EXO TUNNELED`) | NAS VOD — `MKV` 4K UHD z wysokim bitrate i napisami |
| :---: | :---: |
| ![Odtwarzanie MKV 4K UHD z NAS](screenshots/mkv_01.png) | ![MKV 4K UHD z napisami](screenshots/mkv_02.png) |

| NAS VOD — Odtwarzanie pliku `MP4` z dynamiczną odznaką formatu |
| :---: |
| ![Odtwarzanie MP4 z NAS](screenshots/mp4_03.png) |

| `Frameless Glass` — Infobar (`ZZPicon`) + Pełny HUD | `Frameless Glass` — Lista kanałów z PIP i pikonami |
| :---: | :---: |
| ![Frameless Glass Infobar i HUD](screenshots/30_framelessglass_infobar_hud.png) | ![Frameless Glass Lista kanałów](screenshots/31_framelessglass_chann_list.png) |

| `Frameless Glass` — Przewodnik EPG | `Frameless Glass` — Nagrania (HDD/NAS) i Timery |
| :---: | :---: |
| ![Frameless Glass EPG](screenshots/32_framelessglass_epg.png) | ![Frameless Glass Nagrania i Timery](screenshots/33_framelessglass_recordings.png) |

| `Frameless Glass` — Ekran Ustawień (bezramkowy) | Aplikacja w Android TV |
| :---: | :---: |
| ![Frameless Glass Ustawienia](screenshots/34_framelessglass_settings.png) | ![Aplikacja Enigma2 TV](screenshots/01_app.png) |

| Lista kanałów z podglądem PIP (`Classic E2 FHD`) | Pełny ekran z Infobarem Enigma2 (`OK`) |
| :---: | :---: |
| ![Lista kanałów z podglądem PIP](screenshots/03_lista.png) | ![Infobar Enigma2 z pikoną i parametrami strumienia](screenshots/04_infobar.png) |

| Infobar `E2TV MetrixHD` (ZZPicon `400×170` + pasek odznak) | Infobar `E2TV ZZPicon` (`400×170`) |
| :---: | :---: |
| ![Infobar E2TV MetrixHD z ZZPikoną](screenshots/28_zzpicon_new_infobar.png) | ![Infobar E2TV ZZPicon 400x170](screenshots/29_zzpicon_classic.png) |

| Pełny HUD diagnostyczny (sygnał SAT + zdrowie + wykres 120 s) | Ustawienia HUD, tunera, `skin_user01–16.json`, cache i backupu |
| :---: | :---: |
| ![Pełny HUD diagnostyczny](screenshots/24_full_hud.png) | ![Ustawienia HUD, tunera i kopii zapasowej](screenshots/25_new_sets.png) |

| Eksport / Import ustawień i skórek (JSON / Kod QR / Serwer LAN) | Panel WWW kopii i transferu konfiguracji na telefonie |
| :---: | :---: |
| ![Eksport i import ustawień JSON QR LAN](screenshots/26_backup_json.png) | ![Panel WWW kopii konfiguracji na telefonie](screenshots/27_backup_phone.jpg) |

| Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV | Rozbudowane menu bukietów (Nagrania, Timery, Skórka, Infobar) |
| :---: | :---: |
| ![Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV](screenshots/02_ustawienia.png) | ![Rozbudowane menu bukietów](screenshots/17_new_menu_adds.png) |

| Skórka `Modern OTT` | Skórka `Compact / Telemetry` |
| :---: | :---: |
| ![Skórka Modern OTT](screenshots/20_modern_ott.png) | ![Skórka Compact / Telemetry](screenshots/21_compact_telemetry.png) |

| Mini HUD telemetrii (`Compact / Telemetry`) | Skórka `Picon Wall` (siatka kafelkowa 2D) |
| :---: | :---: |
| ![Mini HUD telemetrii](screenshots/22_compact_telemetry_hud.png) | ![Skórka Picon Wall](screenshots/23_picon_wall.png) |

| Przeglądarka nagrań (HDD / NAS) | Menedżer zaplanowanych Timerów |
| :---: | :---: |
| ![Przeglądarka nagrań HDD/NAS](screenshots/18_recordings.png) | ![Menedżer zaplanowanych Timerów](screenshots/19_timers.png) |

| Wybór ścieżki Audio i Napisów | Przewodnik EPG (Pojedynczy / Multi EPG) |
| :---: | :---: |
| ![Wybór ścieżki Audio i Napisów](screenshots/05_audio_sub.png) | ![Przewodnik EPG](screenshots/06_epg.png) |

| Wskaźnik E2iPlayer | Obsługa zaszyfrowanego stream'a |
| :---: | :---: |
| ![Wskaźnik E2iPlayer](screenshots/08_e2iplayer.png) | ![Kanał zakodowany](screenshots/09_encrypted.png) |

| Dekoder podstawowy i zapasowy (Failover) | Autoryzacja i porty dekodera zapasowego |
| :---: | :---: |
| ![Dekoder podstawowy i zapasowy](screenshots/10_decoder_failover.png) | ![Autoryzacja i porty dekodera zapasowego](screenshots/13_failover_auth.png) |

| Sterowanie pilotem: tryb Enigma2 | Konfiguracja własnych klawiszy pilota |
| :---: | :---: |
| ![Sterowanie pilotem: tryb Enigma2](screenshots/11_sterowanie_pilot_e2.png) | ![Konfiguracja własnych klawiszy pilota](screenshots/12_sterowanie_pilot_user.png) |

| Konwersja 25i → 50p (Ustawienia) | Infobar ze znacznikiem 25i→50p |
| :---: | :---: |
| ![Konwersja 25i na 50p](screenshots/14_convert_25i_50p.png) | ![Infobar ze znacznikiem 25i na 50p](screenshots/15_convert_25i_50p_infobar.png) |

| Ustawienia skórek i AFR | Odtwarzanie kanału 4K UHD (H.265/HEVC) |
| :---: | :---: |
| ![Ustawienia skórek i AFR](screenshots/16_new_settings.png) | ![Odtwarzanie kanału 4K UHD](screenshots/07_4k.png) |

---

## Co nowego w v3.5

* **Natywne odtwarzanie płyt Blu-ray 4K UHD / HD prosto z NAS (`NFSv3`) — foldery `BDMV` i obrazy `ISO` (`UDF 2.50`):**
  * Wbudowany, bezdodatkowy parser systemu plików **`UDF 2.50`** (*Metadata Partition*, pliki wieloekstentowe i obrazy 90+ GB czytane bezpośrednio po NFSv3 bez rozpakowywania i montowania) oraz pełny inspektor struktury **`BDMV`** (`index.bdmv`, metadane tytułu `bdmt_*.xml`, playlisty `.mpls`, informacje o klipach `.clpi`, tabele **STN** i indeksy klatek kluczowych **`EP_map`**).
  * Automatyczne rozpoznawanie folderów Blu-ray oraz obrazów `.iso` w przeglądarce **NAS (NFS)** z odznakami `[BDMV]` / `[BD ISO]`, dedykowanym oknem **wyboru tytułu / wersji montażowej (`.mpls`)** (np. *Theatrical Cut* vs *Director's Cut* z rozdzielczością, HDR/DV, liczbą segmentów, rozdziałów, ścieżek audio i napisów `PGS`) oraz **listą rozdziałów** umożliwiającą start od wybranej sceny lub wznowienie od ostatniej pozycji.
  * Pełna obsługa płyt wielosegmentowych (**Seamless Branching**, np. *Alien 4K* — 31 segmentów `.m2ts`) zarówno w **ExoPlayer Media3** (`ConcatenatingMediaSource2` + `BdM2tsDataSource`), jak i w **LibVLC 3.6** (ciągły remux TS w `NfsHttpBridge` z zachowaniem pełnej tabeli PMT/STN).
* **Dolby Vision Profil 7 → Profil 8.1 w locie na płytach Blu-ray (`ExoPlayer Media3`):**
  * Natywny `BdTsPayloadReaderFactory` + **`BdDvMerger`** ekstrahuje w locie metadane RPU z wtórnego PID wideo `0x1015` (warstwa EL), konwertuje je z **Profilu 7 do Profilu 8.1** i łączy z warstwą bazową HEVC (`0x1011`), uruchamiając natywne **Dolby Vision** na telewizorach z obsługą DV (np. **Philips OLED**).
  * Zakładka **`WIDEO (DV/HDR)`** działa także na płytach Blu-ray (`Auto` ↔ `Wymuś DV P7→P8.1` ↔ `Wymuś HDR10`), a na urządzeniach bez wsparcia DV (np. **NVIDIA Shield TV 2017**, **Xiaomi Mi Box 4K**) opcja wymuszania DV jest automatycznie blokowana i materiał odtwarza się jako czyste **`HDR10`** (z pominięciem PID `0x1015`).
* **Pełna obsługa ścieżek audio Blu-ray, napisów `PGS` i natychmiastowego przewijania `EP_map`:**
  * Rozdzielanie ścieżek BDAV **`Dolby TrueHD + AC-3 Core`** (`0x83`) na dwie niezależne ścieżki — w trybie **`Auto ARC`** odtwarzacz domyślnie startuje od **`AC3 Core 5.1`** (zero ciszy i błędów na połączeniu TV → ARC → amplituner), a w trybie **`HD Bitstream (eARC)`** wybiera pełne **`TrueHD 5.1 / 7.1 Atmos`** oraz **`DTS-HD MA`**. Ścieżki **DTS-HD MA** po ARC automatycznie grają jako **DTS 5.1**.
  * Pełne wsparcie graficznych napisów **`PGS`** (filtrowanych dokładnie według tabeli STN wybranej playlisty `.mpls`) oraz błyskawiczne przewijanie i start z rozdziałów po tablicy **`EP_map`** bez skanowania gigabajtowych plików (z bezpośrednim `seekTo` przed `prepare()` w ExoPlayerze eliminującym podwójne otwieranie segmentu 0).
* **Spójne tryby Audio (`Auto ARC` / `HD Bitstream eARC` / `PCM`), `Safe AFR` w ExoPlayerze i poprawki pod `Mi Box 4K`:**
  * Ujednolicone 3 tryby wyjścia audio w menu **`AUDIO`** obu silników (**ExoPlayer Media3** i **LibVLC 3.6**) z własnym `buildAudioSink()` w `TvExoController` filtrującym formaty HBR w trybie ARC oraz automatycznym bezpiecznikiem błędów `AudioSink` / `AudioCodec`.
  * **`Safe AFR` i Pre-AFR w `ExoPlayer Media3`:** dla płyt Blu-ray odświeżanie `Display.Mode` (`23.976 Hz`) przełącza się jeszcze przed otwarciem `AudioTrack`, a zmiana Hz podczas odtwarzania czeka na sygnał `ACTION_HDMI_AUDIO_PLUG`, eliminując błąd `AudioTrack write failed: -6` na **NVIDIA Shield TV 2017**, oraz normalizacja `Surface.setFrameRate` do standardowych kadencji.
  * **Poprawki pod `Xiaomi Mi Box 4K` (`LibVLC`):** respektowanie jawnego EDID `PCM-only` (`edid_pcm_only`, bez wymuszania passthrough na telewizorach obsługujących wyłącznie PCM) oraz usunięcie pętli przełączania `Safe AFR` (`24.0 Hz` ↔ `23.976 Hz`) na plikach MKV z zachowaniem pozycji wznowienia.

### Co oznacza prefiks `#` przy ścieżkach audio i napisach na Blu-ray?

Na płytach Blu-ray tabela strumieni (**STN** w pliku `.mpls`) przechowuje wyłącznie **język, kodek i liczbę kanałów** — w przeciwieństwie do kontenerów MKV nie zawiera opisów tekstowych typu *„Main Mix”*, *„Commentary”*, *„Isolated Score”* ani *„Forced / SDH”*.

Gdy płyta zawiera **wiele ścieżek o identycznych parametrach** (np. w *Alien 4K* dwie ścieżki `ENG • DTS-HD MA 5.1`, dwie `ENG • AC3 5.1` albo kilka zestawów napisów `ENG (PGS)` / `POL (PGS)` — pełne dialogi, wymuszone *Forced*, napisy dla niesłyszących *SDH* lub komentarz reżysera), aplikacja automatycznie dopisuje z przodu prefiks **`#N`** (np. `#1 ENG • DTS-HD MA 5.1`, `#2 ENG • DTS-HD MA 5.1`, `#13 ENG • AC3 5.1`, `#14 ENG • AC3 5.1`, `#1 POL (PGS)`, `#15 POL (PGS)`).

* **`#N`** oznacza **numer porządkowy danej ścieżki w tabeli STN wybranej playlisty `.mpls` płyty Blu-ray** (liczony od `#1`).
* Pozwala łatwo odróżnić i zapamiętać właściwą ścieżkę, gdy dwie lub więcej mają ten sam język i kodek (najczęściej **`#1`** to główna ścieżka filmu, a kolejne numery to alternatywne miksy, komentarze lub ścieżki z audiodeskrypcją; przy napisach najniższy numer to zazwyczaj pełne napisy dialogowe, a wyższe to napisy *Forced* lub komentarzowe).
* Jeśli dana kombinacja (dla audio: *język + kodek + kanały*, dla napisów: *język*) występuje na płycie **tylko raz**, prefiks `#N` jest pomijany dla zachowania czytelności listy.

---

## Kopia zapasowa ustawień (`enigma_backup.json`) i własne skórki (`skin_user*.json`)

Aplikacja umożliwia pełny eksport i import konfiguracji (**`enigma_backup.json`**) oraz własnych plików motywów (**`skin_user.json`** i 16 numerowanych slotów **`skin_user01.json` – `skin_user16.json`** — odpowiednik `skin_user.xml` z Enigma2). Błędne wartości lub uszkodzony plik JSON nigdy nie blokują aplikacji — Enigma2 TV bezpiecznie wraca do wartości domyślnych.

### 1. Najprostszy sposób (bez komputera i ADB) — Serwer LAN + Kod QR

1. Wejdź w **Ustawienia (Konfiguracja dekodera Enigma2)** → sekcja **KOPIA ZAPASOWA, CACHE I AKTUALIZACJE** → **Eksport / Import ustawień i skórek (JSON / QR / LAN)**.
2. Wybierz opcję **3. Serwer LAN + Kod QR (Ustawienia i Skórki)** i zeskanuj kod QR telefonem (lub wpisz podany adres `http://<IP_TV>:8765/` w przeglądarce na PC w tej samej sieci Wi-Fi/LAN).
3. W panelu WWW możesz:
   - **Pobrać** aktualną kopię ustawień (`enigma_backup.json`) lub **wgrać** zapisany wcześniej plik backupu (zmiany zapisują się i stosują na TV natychmiast).
   - **Pobrać** dowolny slot skórki `skin_user.json` / `skin_user01–16.json` (dla pustego slotu pobierany jest gotowy szablon do edycji) lub **wgrać** własny plik skórki — nazwa pliku `skin_userXX.json` automatycznie wybiera właściwy slot, a zaznaczenie **Aktywuj od razu na TV** natychmiast włącza motyw.
   - **Pobrać lub wgrać zbiorczą paczkę wszystkich skórek (`enigma_skins_bundle.json`)** jednym kliknięciem.
4. **Klonowanie TV ↔ TV:** na drugim telewizorze/boxie wybierz opcję **4. Pobierz ustawienia i skórki z innego TV (IP)** i wpisz adres IP pierwszego urządzenia (z uruchomionym serwerem LAN) — pobrane zostaną zarówno ustawienia, jak i wszystkie pliki `skin_user*.json`.
5. Po zamknięciu okna dialogowego serwer LAN zatrzymuje się automatycznie.

### 2. Lokalny zapis/odczyt pliku i ścieżki na Android TV

W tym samym oknie możesz użyć opcji **1. Eksportuj ustawienia do pliku JSON** oraz **2. Importuj ustawienia z pliku JSON** (a w sekcji *WYGLĄD, SKÓRKI, INFOBAR I HUD* zapisać szablon skórki klawiszem **OK** na polu **Szablon `skin_userXX.json`**).

Domyślna lokalizacja zapisu i odczytu (działa na Android TV 7–14 bez dodatkowych uprawnień):
`/sdcard/Android/data/pl.dom.enigma.enigma2tv/files/`
*(pełna ścieżka: `/storage/emulated/0/Android/data/pl.dom.enigma.enigma2tv/files/`)*

Alternatywne lokalizacje przeszukiwane automatycznie podczas importu `enigma_backup.json` i ładowania `skin_user*.json`:
- `/sdcard/Download/Enigma2TV/`
- `/sdcard/`

### 3. Wgrywanie i pobieranie plików przez ADB

```bash
adb connect <IP_TELEWIZORA>:5555

# Kopia zapasowa ustawień (enigma_backup.json):
adb -s <IP_TELEWIZORA>:5555 pull /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/enigma_backup.json .
adb -s <IP_TELEWIZORA>:5555 push enigma_backup.json /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/enigma_backup.json

# Własna skórka (np. skin_user01.json):
adb -s <IP_TELEWIZORA>:5555 pull /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user01.json .
adb -s <IP_TELEWIZORA>:5555 push skin_user01.json /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user01.json
```

Po wgraniu pliku przez ADB:
- dla **`enigma_backup.json`**: otwórz w Ustawieniach **Eksport / Import ustawień i skórek** → **2. Importuj ustawienia z pliku JSON**;
- dla **`skin_userXX.json`**: w Ustawieniach włącz **Własny motyw `skin_userXX.json`** (`WŁ`), wybierz właściwy numer w polu **Wybór pliku skórki (`skin_user01–16.json`)** (pojawi się znacznik `[ZNALEZIONO — nazwa]`), naciśnij **OK** (lub **◄** na polu szablonu), a następnie **ZAPISZ**.

*(Uwaga: użycie szybkiej zmiany skórki w menu bukietów tymczasowo wyłącza nadpisanie z pliku użytkownika — aby wrócić do własnej skórki, wystarczy ponownie włączyć checkbox w Ustawieniach.)*

### 4. Minimalny przykład `skin_user01.json` (wystarczą tylko te pola, które chcesz zmienić)

```json
{
  "base_skin": "frameless_glass",
  "name": "Mój motyw Frameless",
  "radius_panel": 5,
  "radius_item": 3,
  "border_width": 0.0,
  "panel_alpha": 0.34,
  "infobar_alpha": 0.78,
  "font_scale": 1.0,
  "overscan_x": 0,
  "overscan_y": 0,
  "top_hud": "off",
  "infobar": {
    "style": "glass",
    "picon_type": "zzpicon",
    "radius": 5,
    "alpha": 0.78,
    "show_clock": true,
    "show_next_epg": true,
    "show_badges_bar": true,
    "show_hint": true,
    "hud_match_style": true
  },
  "colors": {
    "accent": "#66D4FF",
    "accent_secondary": "#57E0AB",
    "infobar_bg": "#070B13C7"
  },
  "badges": {
    "drop": true,
    "hz": true,
    "signal": true,
    "graph": true
  }
}
```

- Dostępne wartości `base_skin`: `"classic_e2"`, `"modern_ott"`, `"compact_telemetry"`, `"picon_wall"`, `"frameless_glass"`.
- Dostępne wartości `infobar.style`: `"auto"`, `"classic"`, `"compact"`, `"zzpicon"`, `"bigpicon"`, `"metrix"`, `"glass"`.
- Dostępne wartości `infobar.picon_type`: `"picon"` (`220×132`), `"zzpicon"` (`400×170`), `"bigpicon"` (`400×240`).
- Dostępne wartości `top_hud`: `"auto"`, `"off"`, `"on"`, `"mini"`, `"full"`.
- Kolory można podawać w formacie `#RRGGBB` lub `#RRGGBBAA` (z kanałem przezroczystości).

<details>
<summary><strong>Historia wcześniejszych zmian (v1.0 – v3.4)</strong></summary>

### v3.4
* **Konwersja Dolby Vision Profil 7 → Profil 8.1 w locie (`ExoPlayer Media3`):**
  * Zgodny bit-w-bit konwerter RPU (ETSI GS CCM 001 / `dovi_tool -m 2`, z pełnym wsparciem metadanych **DM v1** oraz **CMv4.0**) wraz z usuwaniem warstwy rozszerzającej EL (NAL 63) dla remuxów UHD Blu-Ray Profilu 7.
  * Na telewizorach **Philips / MediaTek** konwersja P7 → P8.1 uruchamia się automatycznie już w trybie **`Auto`**, odpalając natywne **Dolby Vision** od razu przy starcie filmu bez wchodzenia w menu.
  * Świeży reset `SurfaceView` przy przełączaniu trybów w zakładce **`WIDEO (DV/HDR)`** (`Auto` ↔ `Wymuś DV` ↔ `Wymuś HDR10`) eliminuje blokowanie potoku tunelowanego w MediaTek DV HAL i zapewnia przełączenie trybu za pierwszym razem.
* **Inteligentna obsługa HDR dopasowana do sprzętu (`Display.HdrCapabilities`):**
  * Automatyczny fallback hybrydowych plików **DV P7/P8** oraz **HDR10+** do czystego **HDR10** na urządzeniach bez sprzętowego wsparcia DV / HDR10+ (np. **NVIDIA Shield TV 2017**).
  * Czytelne oznaczenie **`HLG (SDR)`** dla kanałów satelitarnych HLG na sprzęcie bez sprzętowego wyjścia HLG (np. NVIDIA Shield TV), przy zachowaniu pełnego `HLG` na telewizorach wspierających HLG (np. Philips OLED).
  * Poprawiona obsługa plakietki **`HDR10+`** na telewizorach Philips Android TV 11.
* **Zaawansowany Passthrough Audio i Safe AFR w `LibVLC 3.6`:**
  * Sonda EDID + `AudioTrack.isDirectPlaybackSupported` (API 29+) z trzema trybami w menu **`AUDIO`**: **`Auto ARC (AC3 / E-AC3 / DTS Core)`**, **`HD Bitstream (eARC: +DTS-HD / TrueHD)`** oraz **`PCM (dekodowanie SW)`** — pełny passthrough Dolby Atmos (`E-AC3 JOC` 192 kHz), DTS i AC3 na TV oraz boxach Android TV.
  * **Safe AFR** — bezpieczne zatrzymanie `AudioTrack` przed przełączeniem odświeżania HDMI (`23.976 / 24 / 50 / 60 Hz`) i wznowienie po ponownym podpięciu EDID (eliminuje błędy audio przy zmianie Hz na NVIDIA Shield TV).
  * Sonda **Media3** dla plików VOD w LibVLC (dokładne etykiety ścieżek audio/napisów, detekcja `Dolby Atmos`, `HDR10+`, `Dolby Vision`, stabilny odczyt `FPS` z `Format.frameRate` / mediany PTS oraz automatyczne wznowienie po Safe AFR) i mostek `TsLiveSniffer` dla kanałów SAT (żywe PMT/CA, HLG/HDR i Atmos).
* **Rozszerzona obsługa pilota i zaktualizowane grafiki aplikacji:**
  * Wsparcie dla długiego przytrzymania **`Long-OK`**, **`Long-UP`** i **`Long-DOWN`** w `PythonActivity` z automatycznym obejściem przy otwartym menu ścieżek Audio / Napisów / Wideo.
  * Zaktualizowany baner Android TV (`banner.png`) oraz ekran startowy (`presplash.png`) z oznaczeniem **`SAT • IPTV • EPG • NAS`**.

### v3.3
* **Natywny klient NFSv3 — bezpośrednie odtwarzanie z serwera NAS (bez dekodera):**
  * Wbudowany, lekki klient **NFSv3** (`NfsV3Client` — ONC RPC v2 / XDR over TCP) w czystej Javie, bez zewnętrznych zależności, z obsługą `Portmap` (TCP/UDP 111), `MOUNTv3` oraz `NFSv3` (`LOOKUP`, `READ`, `READDIRPLUS`/`READDIR`, `FSINFO`).
  * Natywny **`NfsDataSource`** dla **ExoPlayer (Media3 — HW i Tunneled)** oraz ultralekki lokalny most HTTP **`NfsHttpBridge`** (`127.0.0.1`, Range 206) dla **LibVLC 3.6**.
  * **Konfiguracja i przeglądarka NAS:** nowe pola w Ustawieniach (IP serwera NAS, port NFS, ścieżka udziału z automatycznym listowaniem eksportów, UID/GID), pełny zapis i odtwarzanie w kopii zapasowej `enigma_backup.json` oraz bezpośrednia zakładka **NAS (NFS)** w przeglądarce nagrań z obsługą podkatalogów i zapamiętywaniem pozycji wznowienia.
  * **Ping serwera NAS w Pełnym HUD:** w linii zdrowia strumienia obok opóźnień `PODST` i `ZAPAS` wyświetlany jest bieżący ping TCP serwera `NAS`.
* **Wydajność Zero-GC pod ciężkie materiały 4K UHD (100+ Mbps):**
  * 6-krotne potokowanie zapytań `NFSPROC3_READ` w oknie TCP, automatyczna adaptacja rozmiaru bloku (`chunkSize` do `256 KB`), pula buforów read-ahead (`18–36 MB`) bez alokacji GC w trakcie odtwarzania oraz 15-sekundowy cache uchwytów plików przyspieszający przewijanie.
  * Rozszerzony bufor VOD w **ExoPlayer Media3** (`45–90 s`, `128–280 MB` zależnie od sterty JVM, segmenty `128 KB`, `backBuffer = 0 ms`) oraz pulowany `BufferedReadAheadDataSource` (`256 KB`) dla plików HTTP z dekodera.
* **Ujednolicony pomiar bitrate i wykres 120 s w LibVLC (`TvVlcController`):** bufor kołowy `24 × 250 ms` (`4 s` SAT/VOD, `6 s` IPTV/HLS) oraz 64-bitowe zliczanie bajtów w `NfsHttpBridge`.
* **Poprawki interfejsu:** komunikaty i okna dialogowe NAS na liście kanałów nie nachodzą na aktywne okno podglądu PIP.

### v3.2
* **Rozbudowana obsługa plików VOD z NAS / dysku dekodera (`MKV`, `MP4`, `AVI`, `XviD`, `DivX`, `TS`):**
  * Dynamiczna odznaka formatu na Infobarze i w statusie odtwarzacza — `REC` dla nagrań `.ts` z domyślnego katalogu dekodera oraz właściwa etykieta pliku (`MKV`, `MP4`, `AVI`, `XVID`, `DIVX`, `TS`) dla materiałów z NAS.
  * Stabilne odtwarzanie plików z NAS w **`ExoPlayer Media3 (Tunneled)`** z dedykowanym buforem VOD, dłuższymi timeoutom HTTP, wczesnym dopasowaniem AFR oraz automatycznym watchdogiem zastoju przełączającym plik na `EXO HW` dokładnie w bieżącej sekundzie.
  * Czytelne oznaczenia formatów napisów w kontenerach MKV (`SRT`, `ASS/SSA`, `PGS`, `VobSub`, `WebVTT`, `TTML`).
* **Zakładka `WIDEO (DV/HDR)` — przełączanie `Dolby Vision` ↔ `HDR10` w locie:**
  * Dla hybrydowych plików MKV (**Dolby Vision Profile 7 / 8.1 + HDR10**) w oknie wyboru ścieżek (*Audio / Napisy*) dodano trzecią zakładkę **`WIDEO (DV/HDR)`** umożliwiającą przełączanie między **`Auto — Dolby Vision`** a **`Wymuś HDR10 (HEVC 10-bit — bez RPU DV)`** z automatycznym wznowieniem w tym samym miejscu i zachowaniem wybranej ścieżki audio oraz napisów, wraz z ochroną plików **Dolby Vision Profile 5**.
* **Precyzyjne wykrywanie `Dolby Atmos` w MKV oraz przełącznik trybu Audio (`Auto` vs `PCM FFmpeg`):**
  * Per-track analiza ramek audio (`E-AC3 JOC` i `TrueHD Atmos`) dla kontenerów MKV oraz przełącznik trybu dekodowania **`Auto (Passthrough / Atmos)`** ↔ **`PCM (FFmpeg — bez Atmos)`**.
* **Uporządkowane backupy projektu (`_backup/`):** automatyczne kopie wersji w `_backup/backup_v<WERSJA>` wykluczone z paczki APK i repozytorium Git.

### v3.1
* **Ścisła separacja ścieżek pikon listy kanałów (`220×132`) od `zzpicon` i `BIG picon`:**
  * Lista kanałów (niezależnie od wybranej skórki), nagłówek listy, EPG oraz nagrania pobierają teraz pikony wyłącznie ze ścieżki ustawionej w polu **Ścieżka pikon (lista 220×132) w dekoderze** (np. `/usr/share/enigma2/picon`), bez przypadkowego nadpisywania ich przez duże pikony z dysku.
  * Automatyczne czyszczenie starej pamięci podręcznej (`picons_cache`) przy zmianie ścieżki w Ustawieniach oraz automatyczne skalowanie w dół zbyt dużych pikon listy dla utrzymania płynności interfejsu.
* **Stabilniejsze odtwarzanie strumieni sieciowych / IPTV i podglądu PIP w ExoPlayer (Media3):**
  * Zoptymalizowane progi buforowania oraz podniesione limity czasu połączenia i odczytu dla strumieni sieciowych, eliminujące przedwczesne zrywanie podglądu PIP (`Strumień zakończony`) podczas szybkiego poruszania się po liście kanałów.
  * Automatyczne wznawianie strumienia (`auto-recovery`) po niespodziewanym zakończeniu (`EOF`) lub przejściowym błędzie sieci zanim uruchomi się przełączenie na dekoder zapasowy, a także krótkie wyciszenie połączenia przy przełączaniu kanałów na tym samym hoście.
  * Usprawniony podgląd PIP w trybie *Auto* — brak zbędnego przeładowywania aktualnie grającego kanału oraz łagodniejsze opóźnienie startu podczas przewijania listy.

### v3.0
* **Rozbudowany Pełny HUD — parametry transpondera, status `FTA` / `CA` oraz ping dekoderów:**
  * **Parametry techniczne kanału z `lamedb` / `lamedb5`:** wyświetlanie dostawcy, standardu (`DVB-S2` / `DVB-S` / `DVB-C` / `DVB-T2`), pozycji orbitalnej (np. `13.0E`), częstotliwości, polaryzacji, SR, FEC, modulacji i roll-off bezpośrednio w linii `SAT:`.
  * **Precyzyjna detekcja `| FTA |` i `| CA: CAID (czas ECM) |` z żywego strumienia MPEG-TS (PMT):** analiza tablicy PMT w czasie rzeczywistym (w ExoPlayer Media3 w locie bez dodatkowych połączeń, w LibVLC z pamięcią podręczną) całkowicie eliminuje błędne wskazania ze starych wpisów w `lamedb`. Dopasowanie `/tmp/ecm*.info` po parze `(CAID, ECM_PID)` zapobiega mieszaniu informacji CA z drugiego tunera.
  * **Kaskadowy odczyt sygnału SAT i czytelne statusy tunera:** automatyczne wsparcie `/api/tunersignal` → `/api/signal` → `/web/signal` (w tym starsze obrazy OpenATV 6.4) oraz wyraźne komunikaty **`SAT: Standby`** (dekoder w czuwaniu) i **`SAT: Inny kanał na TV`** (gdy na wyjściu HDMI dekodera odtwarzany jest inny kanał niż w aplikacji).
  * **Ping dekoderów w czasie rzeczywistym:** w linii zdrowia strumienia wyświetlane są opóźnienia TCP (`ms`) oraz status `OFFLINE` dla dekodera podstawowego (`PODST`) i zapasowego (`ZAPAS`), odpytywane równolegle z telemetrią sygnału.
* **Nowy 6. styl dolnego Infobaru — `E2TV BIG Picon (400×240)` + osobny cache:**
  * Obsługa dużych pikon `400×240` w nowym stylu Infobaru oraz jako opcja wyboru w **`E2TV MetrixHD`** i **`E2TV Frameless Glass`**, z własną ścieżką katalogu w Ustawieniach, presetami i niezależnym czyszczeniem pamięci podręcznej (`bigpicons_cache`).
* **Konfigurowalny czas wyświetlania Infobaru:**
  * Nowe pole w Ustawieniach (**Czas wyświetlania infobara**) pozwalające ustawić czas automatycznego ukrywania dolnego paska (domyślnie lub wybrane interwały / bez autoukrywania) oraz możliwość nadpisania go w `skin_user*.json`.

### v2.9
* **Nowa 5. skórka wizualna `Frameless Glass`:** całkowicie bezramkowy, półprzezroczysty interfejs (`border_width = 0.0`) w całej aplikacji (lista kanałów, EPG, Nagrania i Timery, Ustawienia, okna dialogowe i nakładki OSD) oraz prostokątne obwódki pikon i zzpikon (`radius = 0`).
* **Nowy styl dolnego Infobaru `E2TV Frameless Glass`** z dopasowanymi bezramkowymi nakładkami OSD (Pełny/Mini HUD, Quick-Zap, Audio/Napisy, powiadomienia) w obu silnikach (LibVLC i ExoPlayer Media3).
* **Pikony stacji w przeglądarce Nagrań (HDD/NAS) i Timerów** oraz rozszerzona walidacja `skin_user*.json` dla motywów bezramkowych.

### v2.8
* **4 niezależne style dolnego Infobaru (spójne w LibVLC i ExoPlayer Media3):** `Podstawowy (Classic E2)`, `Minimalny (Compact)`, `E2TV ZZPicon (400×170)` oraz `E2TV MetrixHD (Flat OSD)` z wyborem pikon `220×132` lub zzpikon `400×170`, dolnym paskiem kolorowych odznak telemetrii i dopasowanym HUD.
* **Niezależna obsługa ZZPikon (`400×170`) i osobny cache (`zzpicons_cache`):** dedykowana ścieżka w Ustawieniach (z presetami i obsługą failover), płynny fallback na standardową pikonę z cache oraz osobne czyszczenie cache zzpikon.
* **Transfer i zarządzanie skórkami `skin_user01–16.json` przez serwer LAN / Kod QR** (w tym paczka `enigma_skins_bundle.json` i klonowanie TV ↔ TV) oraz sekcja `"infobar"` w plikach `skin_user*.json`.

### v2.7
* **Pełny HUD i Mini HUD dla wszystkich skórek (z bezpośrednim przełączaniem WŁ / WYŁ):**
  * **Pełny HUD** o szerokości dolnego Infobaru z odznakami **`HDR10` / `HLG` / `Dolby Vision`** oraz **`ATMOS`**, linią zdrowia strumienia (`Mbps`, `Drop`, `Bufor ms`, dekoder), sygnałem satelitarnym i **wykresem stabilności bitrate'u 120 s** — spójnie w obu silnikach (**LibVLC** oraz **ExoPlayer Media3**).
  * **Mini HUD** jako lekki, wyśrodkowany pasek z kluczowymi parametrami strumienia.
  * Rozdzielenie konfiguracji na **Styl nakładki HUD** (`Pełny` / `Mini`) oraz **HUD przy starcie pełnego ekranu** (`Wyłączony` / `Włączony` / `Auto`).
* **Sygnał satelitarny z dekodera w czasie rzeczywistym (`/api/signal`):** `SNR (dB / %)` z kolorowaniem jakości, `AGC (%)`, `BER` i nazwa aktywnego tunera (również dla dekodera zapasowego).
* **Kontrola tunera przy starcie i wyjściu:** opcjonalne zapowanie tunera przed streamem (`/api/zap` dla odbiorników 1-głowicowych) oraz autostart ostatniego kanału na pełnym ekranie.
* **Szybki zapping, Recall i długie przytrzymanie `OK`:** dyskretny mini-infobar przy `CH±` (z debounce `240 ms`), zapping numeryczny (`1`–`9`), Recall (`0` / `LAST_CH` / `DEL`) oraz konfigurowalna akcja długiego `OK` (`550 ms`).
* **Eksport i import ustawień (JSON / Kod QR / Serwer LAN):** kopia `enigma_backup.json`, tymczasowy serwer WWW z kodem QR oraz klonowanie ustawień **TV ↔ TV** po sieci LAN.
* **Czyszczenie pikon w cache** oraz **16 numerowanych slotów skórek użytkownika (`skin_user01.json` – `skin_user16.json`)**.

### v2.5
* **Dwuwarstwowy system skórek (60 FPS) i 4 wbudowane style wizualne:** `Classic E2 FHD`, `Modern OTT`, `Compact / Telemetry` oraz `Picon Wall`.
* **Własny plik motywu `skin_user.json`:** nadpisywanie kolorów, zaokrągleń, przezroczystości, skali czcionek, overscanu i odznak z walidacją oraz eksportem szablonu z Ustawień.
* **Rozbudowany Auto Frame Rate (AFR 50/60 Hz):** tryby `Wyłączony`, `Auto (50/60/24 Hz)` oraz `Wymuś 50 Hz (SAT/Sport)`, wsparcie 3-argumentowego `Surface.setFrameRate()` na Android 12+ (API 31+) oraz wskaźnik `@50Hz` / `@60Hz`.
* **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów:** obsługa `/api/movielist`, `/api/getlocations`, wolnego miejsca na HDD, zapamiętywania pozycji wznowienia, pauzy i przewijania (`±30 s` / `±5 min`), usuwania nagrań, zarządzania timerami (`/api/timerlist`), przełączania dekodera podstawowego/zapasowego (`Żółty`) oraz rozbudowanego okna dodawania timera w EPG (`REC / ZAP`, marginesy, katalog docelowy).

### v2.2
* **Dokładniejszy i okresowo weryfikowany pomiar FPS na Infobarze (ExoPlayer):** faza rozgrzewki, mediana z okna przesuwnego oraz okresowa weryfikacja FPS (PTS i liczniki `EXO TUNNELED`).
* **Stały wskaźnik przepływności (`0.0 Mbps`) na Infobarze** w obu silnikach wideo.
* **Automatyczna obsługa kanałów SAT z opisem `#DESCRIPTION` (`::Nazwa kanału`) w bukietach.**

### v2.1
* **Nowy silnik wideo ExoPlayer (AndroidX Media3):** `LibVLC 3.6`, `ExoPlayer Media3 (HW)` oraz `ExoPlayer Media3 (Tunneled)` ze zintegrowanym dekoderem audio **FFmpeg** (AC3, E-AC3, DTS, MP2).
* **Obsługa HDR i Dolby Atmos**, realna diagnostyka strumienia na Infobarze, dopasowanie odświeżania `Auto 50/60 Hz` dla obu silników oraz ulepszony failover per-kanał.

### v1.95
* **Płynniejszy obraz bez mikro-przycięć (`SurfaceView` + synchronizacja PCR)**, **Auto 50/60 Hz** (`Display.Mode` i `Surface.setFrameRate()`), pełne wsparcie **25i → 50p** na Amlogic/MediaTek oraz łagodniejszy failover.

### v1.91
* **Konwersja 25i → 50p (deinterlace)** z dwustopniową ochroną kanałów 4K UHD i znacznikami `25i→50p` na Infobarze.

### v1.81
* **Bezpieczniejsze aktualizacje OTA** (TLS `certifi`, zaufane domeny, kontrola SHA-256), ciągły failover, cykliczne odświeżanie EPG co `60 s` oraz zwalnianie strumienia w tle.

### v1.8
* **Niezależne dane logowania i porty dla dekodera podstawowego oraz zapasowego** oraz pełna obsługa dekodera zapasowego w EPG.

### v1.71
* **Trzy tryby sterowania pilotem (`Android`, `Enigma2`, `Własne`)**, obsługa dekodera zapasowego (Failover) i przewijany ekran konfiguracji.

### v1.4
* **Aktualizacja aplikacji (OTA) z GitHuba**, wskaźnik aktywnego E2iPlayer oraz obsługa kanałów zakodowanych.

### v1.3
* **Natychmiastowe okno EPG z animacją ładowania**, logowanie HTTP Basic Auth, przełączana klawiatura ekranowa TV oraz dekodowanie encji HTML w EPG.

### v1.2
* **Dwa tryby podglądu PIP (PIG)** (*Enigma2* i *Auto*), kolorowe menu bukietów pod `◄`, baner Leanback, `2× Wstecz` do wyjścia oraz zapamiętywanie ostatniego kanału i bukietu.

### v1.1
* **Infobar w stylu Enigma2**, natywna nakładka wyboru Audio/Napisów, pełny przewodnik EPG oraz asynchroniczny cache pikon.

### v1.0
* Pierwsze wydanie klienta **Enigma2 TV** dla Android TV (Kivy/Python + LibVLC + OpenWebif API).

</details>

---

## Najważniejsze funkcje

- **Natywny odtwarzacz Blu-ray 4K UHD / HD prosto z NAS (`BDMV` + `ISO UDF 2.50`)** — bezpośredni odczyt struktur `BDMV` i obrazów `.iso` (`UDF 2.50` Metadata Partition) po **NFSv3**, wybór wersji montażowej (`.mpls`) i rozdziałów, obsługa płyt wielosegmentowych (**Seamless Branching**), natychmiastowe przewijanie po **`EP_map`**, **Dolby Vision Profil 7 → Profil 8.1** w locie (`BdDvMerger`), napisy graficzne **`PGS`** oraz rozdzielone ścieżki **`TrueHD` + `AC3 Core`** i **`DTS-HD MA`**.
- **Natywny klient NFSv3 — bezpośrednie odtwarzanie z serwera NAS** — własna implementacja ONC RPC v2 / NFSv3 w Javie z 6-krotnym potokowaniem TCP i pulą buforów Zero-GC (obsługująca płynnie pliki 4K UHD `100+ Mbps` zarówno w **ExoPlayer Media3**, jak i **LibVLC 3.6**), z przeglądarką katalogów NAS, zapamiętywaniem pozycji wznowienia oraz pingiem `NAS` w HUD.
- **Dwuwarstwowy system skórek (5 stylów + własne `skin_user01–16.json`)** — natychmiastowe przełączanie między **`Classic E2 FHD`**, **`Modern OTT`**, **`Compact / Telemetry`**, **`Picon Wall`** oraz bezramkową **`Frameless Glass`** bez utraty płynności (60 FPS), z obsługą do 16 własnych plików motywów użytkownika (`skin_user.json` oraz `skin_user01–16.json`).
- **6 niezależnych stylów Infobaru i obsługa ZZPikon (`400×170`) oraz BIG Pikon (`400×240`)** — wybór między **`Podstawowy (Classic E2)`**, **`Minimalny (Compact)`**, **`E2TV ZZPicon (400×170)`**, **`E2TV BIG Picon (400×240)`**, **`E2TV MetrixHD (Flat OSD)`** oraz **`E2TV Frameless Glass`** (z pikonami `220×132`, zzpikonami `400×170` lub BIG pikonami `400×240` w prostokątnej oprawie, zegarem `HH:MM:SS` z datą, paskiem odznak technicznych, konfigurowalnym czasem wyświetlania i dopasowanym HUD), z osobnymi katalogami i pamięcią podręczną (`picons_cache`, `zzpicons_cache`, `bigpicons_cache`).
- **Pełny i Mini HUD z sygnałem SAT, transponderem, FTA/CA, pingiem i wykresem bitrate 120 s** — wybór stylu nakładki (*Pełny HUD* o szerokości dolnego Infobaru z odznakami `HDR`/`ATMOS`, buforem w `ms`, `Drop`, pingiem dekoderów `PODST`/`ZAPAS` oraz serwera `NAS`, sygnałem `SNR`/`AGC`/`BER` z kaskadą OpenWebif, parametrami transpondera z `lamedb`, żywą detekcją `| FTA |` / `| CA: ... |` z PMT + ECM oraz ujednoliconym wykresem 120 s w obu silnikach, albo kompaktowy *Mini HUD*) oraz szybkie włączanie i wyłączanie pilotem (`długie OK` / `INFO` / `h`).
- **Kontrola tunera, szybki zapping i Recall** — opcjonalne zapowanie tunera przed streamem (`/api/zap` dla odbiorników 1-głowicowych), autostart ostatniego kanału na pełnym ekranie, dyskretny mini-infobar przy przełączaniu `CH±`, zapping numeryczny (`1`–`9`), powrót na poprzedni kanał (`0` / `LAST_CH`) oraz konfigurowalna akcja długiego przytrzymania `OK`.
- **Eksport i import ustawień i skórek (JSON / Kod QR / Serwer LAN)** — kopia zapasowa do pliku `enigma_backup.json` (w tym konfiguracja NAS NFSv3), tymczasowy serwer WWW z kodem QR do pobierania i wgrywania ustawień oraz skórek `skin_user01–16.json` (i paczek `enigma_skins_bundle.json`) z telefonu/PC oraz bezpośrednie klonowanie konfiguracji i skórek między telewizorami/boxami w sieci LAN.
- **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów** — przeglądanie katalogów i wolnego miejsca na dysku dekodera, bezpośrednia zakładka udziałów NAS (NFSv3) z obsługą plików wideo oraz płyt **Blu-ray (`BDMV` / `ISO`)**, wyświetlanie pikon stacji przy nagraniach i timerach, odtwarzanie nagrań i plików VOD z zapamiętywaniem pozycji wznowienia, pauza i przewijanie (`±30 s` / `±5 min`), zarządzanie timerami, planowanie nagrań REC/ZAP z marginesami z poziomu EPG oraz szybkie przełączanie widoku między dekoderem podstawowym i zapasowym.
- **Dwa silniki wideo do wyboru (`LibVLC 3.6` oraz `ExoPlayer Media3 HW / Tunneled`)** — przełączane bezpośrednio z pilota w Ustawieniach, z dekoderem audio FFmpeg (AC3, E-AC3, DTS, TrueHD, MP2) oraz pełną obsługą passthrough HDMI/ARC/eARC (`Auto ARC`, `HD Bitstream`, `PCM`) i automatycznym wykrywaniem urządzeń PCM-only.
- **Obsługa HDR10 / HDR10+ / HLG / Dolby Vision (P7 → P8.1) i Dolby Atmos** — natywna obsługa wszystkich formatów HDR z automatyczną konwersją **Dolby Vision Profil 7 → Profil 8.1** na TV Philips/MediaTek (zarówno dla MKV, jak i płyt Blu-ray `BDMV`/`ISO`), automatycznym fallbackiem do **HDR10** na sprzęcie bez DV (np. NVIDIA Shield TV 2017, Mi Box 4K), wyborem **`Auto` / `Wymuś DV` / `Wymuś HDR10`** (zakładka `WIDEO (DV/HDR)`) oraz wykrywaniem **Dolby Atmos** (`E-AC3 JOC` i `TrueHD Atmos`).
- **Płynne odtwarzanie na `SurfaceView` i Auto Frame Rate (AFR / Safe AFR)** — bezpośredni tor wideo do sprzętowego kompozytora `SurfaceFlinger` (VSync), tryby `Wyłączony` / `Auto (50/60/24 Hz)` / `Wymuś 50 Hz (SAT/Sport)` z ochroną `Safe AFR` i Pre-AFR dla Blu-ray (`Display.Mode` na Shield TV / Mi Box 4K oraz `Surface.setFrameRate()` na Android TV 11+, np. Philips TV).
- **Konwersja 25i → 50p (deinterlace) z ochroną 4K UHD** — cztery tryby do wyboru w Ustawieniach dla LibVLC (*Wyłączony*, *50p Yadif 2x*, *50p Linear*, *50p Bob*) zwiększające płynność kanałów z przeplotem (`1080i`), z automatycznym zachowaniem pełnego trybu `HW` dla kanałów 4K UHD.
- **Trzy tryby sterowania pilotem** — *Android (domyślny)*, *Enigma2 (jak w dekoderze)* oraz *Własne (konfiguracja klawiszy)* z uczeniem przycisków pilota i zapisem ustawień.
- **Dekoder zapasowy (Failover) z własną konfiguracją** — opcjonalny drugi tuner Enigma2 z niezależnymi portami (`OpenWebif`, `strumień`) i danymi logowania (`HTTP Basic Auth` + autoryzacja strumienia). Przy błędzie startu, zerwaniu strumienia w trakcie oglądania lub braku odpowiedzi dekodera podstawowego aplikacja automatycznie przełącza strumień (pełny ekran i PIP), ładowanie bukietów, pikon/zzpikon/BIG pikon oraz pełny przewodnik EPG na dekoder zapasowy.

> [!IMPORTANT]
> **Warunek działania dekodera zapasowego:** listy kanałów i bukiety na obu dekoderach (podstawowym i zapasowym) muszą być identyczne.

- **Dwa tryby podglądu PIP (PIG) na liście kanałów:**
  - *Enigma2 (ostatni oglądany)* — po uruchomieniu odtwarza ostatni oglądany kanał, a przeglądanie listy i bukietów nie przerywa podglądu.
  - *Auto (podąża za kursorem)* — automatycznie uruchamia podgląd po krótkim postoju na wybranym kanale.
- **Infobar w stylu Enigma2 (`OK`)** — pikona `220×132`, zzpikona `400×170` lub BIG pikona `400×240`, aktualna i następna audycja EPG z paskiem postępu i czasem do końca, zegar z datą oraz diagnostyka strumienia na żywo: rozdzielczość (`4K UHD` / `FHD` / `HD` / `SD`), proporcje, weryfikowany na bieżąco FPS, realne odświeżanie `@Hz`, kodek wideo, aktywna ścieżka audio, liczba ścieżek napisów, bieżący bitrate (`Mbps` / `0.0 Mbps`), zgubione klatki (`Drop`) oraz tryb dekodowania (`HW` / `DEINT 50p` / `EXO HW` / `EXO TUNNELED`).
- **Wybór ścieżki Audio i Napisów z pilota** — natywna nakładka na pełnym ekranie z obsługą napisów DVB Sub, Teletext, SRT/ASS/VobSub i **Blu-ray PGS** oraz możliwością ich wyłączenia.
- **Pełny przewodnik EPG** — Pojedynczy EPG, Multi EPG dla całego bukietu, okresowe odświeżanie `now/next`, szczegółowy opis z wyszukiwaniem podobnych audycji oraz zdalne planowanie timerów nagrywania.
- **Zarządzanie cache pikon i bezpieczne aktualizacje OTA z GitHuba** — osobne czyszczenie pamięci podręcznej pikon, zzpikon i BIG pikon z poziomu Ustawień i menu oraz sprawdzanie, pobieranie z weryfikacją TLS i SHA-256 i instalowanie nowych wersji bezpośrednio pilotem bez utraty ustawień.

---

## Sterowanie pilotem

### Tryb `Android` (domyślny)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `►` / `CH-` / `CH+` | Przewijanie stroną (w `Picon Wall`: `◄`/`►` między kafelkami) |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | `◄` (pojedyncze) / **Czerwony** | Menu bukietów, Nagrania, NAS (NFS), Timery, zmiana skórki i Infobaru, cache pikon i PIP |
| | **`2× ◄` (szybko)** | Fokus na dolny pasek **`EPG` / `MENU` / `EXIT`** |
| | **Zielony** | Odśwież listę bukietów z dekodera |
| | **Żółty** | Podgląd PIP wybranego kanału |
| | **Niebieski** / `MENU` | Ustawienia IP, NAS (NFS), skórek, Infobaru, HUD, AFR, kopii zapasowej i PIP |
| | `2× Wstecz` | Zamknięcie aplikacji |
| **Pełny ekran (Live TV)** | `OK` (krótkie) | Pokaż / ukryj Infobar |
| | **`OK` (przytrzymanie)** | Akcja z Ustawień (domyślnie: Włącz / Wyłącz wybrany HUD) |
| | `INFO` / `h` | Włącz / Wyłącz wybrany HUD (Pełny lub Mini) |
| | `▲` / `▼` | Szybki zapping kanałów (z mini-infobarem) |
| | `1`–`9` | Bezpośredni wybór numeru kanału |
| | `0` / `LAST_CH` / `DEL` | Powrót na poprzedni kanał (Recall) |
| | `◄` / `MENU` / `AUDIO` / `SUB` | Wybór ścieżki Audio i Napisów |
| | `►` / `EPG` | Otwórz przewodnik EPG |
| | `Wstecz` | Powrót do listy kanałów |
| **Pełny ekran (Nagrania / NAS VOD / Blu-ray)** | `OK` | Pokaż / ukryj pasek postępu |
| | `PLAY / PAUSE` | Pauza / wznowienie odtwarzania |
| | `◄` / `►` | Przewijanie `-30 s` / `+30 s` |
| | `▲` / `▼` | Przewijanie `+5 min` / `-5 min` |
| | `AUDIO` / **Żółty** / `SUB` / `INFO` | Audio (`Auto ARC` / `HD eARC` / `PCM`), Napisy (`PGS`/`SRT`), Wideo (`DV`/`HDR10`), Włącz / Wyłącz HUD |
| | `Wstecz` / `STOP` | Zapis pozycji wznowienia i powrót do listy nagrań / NAS / Blu-ray |

### Tryb `Enigma2` (jak w dekoderze)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `◄` / `►` | Przewijanie stroną (w `Picon Wall`: lewy/prawy kafelek) |
| | `CH+` / `CH-` | Przełączanie bukietu |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | **Czerwony** (`Lista kanałów`) | Powrót do listy kanałów (bieżący kanał) |
| | **Zielony** (`Bukiety/Ustawienia`) | Menu bukietów, Nagrań, NAS (NFS), Timerów, skórek i Infobaru |
| | **Żółty** (`Menu`) / `MENU` | Konfiguracja dekodera Enigma2 |
| | **Niebieski** (`Odśwież listę`) | Odświeżanie listy kanałów i EPG |
| | `EPG` / `INFO` | Pełny przewodnik EPG |
| | `2× Wstecz` | Zamknięcie aplikacji |
| **Pełny ekran (Live TV)** | `OK` (krótkie) | Pokaż / ukryj Infobar |
| | **`OK` (przytrzymanie)** | Akcja z Ustawień (domyślnie: Włącz / Wyłącz wybrany HUD) |
| | `INFO` / `h` | Włącz / Wyłącz wybrany HUD (Pełny lub Mini) |
| | `▲` / `▼` / **Czerwony** / `Wstecz` | Powrót do listy kanałów |
| | `◄` / `►` / `CH-` / `CH+` | Szybki zapping kanałów (z mini-infobarem) |
| | `1`–`9` / `0` (`LAST_CH`) | Wybór numeru kanału / Powrót na poprzedni kanał (Recall) |
| | `AUDIO` / **Żółty** | Wybór ścieżki Audio i Napisów |
| | `SUB` | Wybór Napisów |
| | `EPG` | Otwórz przewodnik EPG |
| | `MENU` | Konfiguracja dekodera Enigma2 |
| | **Zielony** | Menu bukietów i ustawień |
| | **Niebieski** | Odświeżenie listy kanałów |

### Przeglądarka nagrań (HDD / NAS NFS / Blu-ray) i Timery

| Klawisze pilota | Akcja |
|---|---|
| `▲` / `▼` / `CH±` | Nawigacja po nagraniach / plikach NAS / katalogach / płytach Blu-ray / timerach |
| `◄` / `►` | Przełączanie zakładek **NAGRANIA** ↔ **NAS (NFS)** ↔ **TIMERY** |
| `OK` | Odtwórz nagranie lub plik NAS (z opcją wznowienia) / Otwórz katalog lub wybór tytułu i rozdziałów **Blu-ray (`BDMV` / `ISO`)** / Wł. lub Wył. timer |
| **Czerwony** | Usuń nagranie lub timer (z potwierdzeniem) |
| **Zielony** | Zmień katalog nagrań (`/api/getlocations`) / Wyczyść zakończone timery |
| **Żółty** | Przełącz aktywny dekoder (**Podstawowy ↔ Zapasowy**) |
| **Niebieski** | Odśwież listę i odczyt wolnego miejsca HDD |
| `Wstecz` | Katalog wyżej lub powrót do TV |

### Przewodnik EPG (wspólny dla wszystkich trybów)

| Klawisze pilota | Akcja |
|---|---|
| `▲` / `▼` | Nawigacja po audycjach / kanałach |
| `◄` / `►` | Przełączanie trybu (Pojedynczy / Multi / Info) |
| **`2× ◄` (szybko)** | Fokus na przyciski **`EPG` / `MENU` / `EXIT`** |
| `OK` | Opis audycji lub przełączenie kanału (w Multi EPG) |
| **Czerwony / Zielony / Żółty / Niebieski** | Info / Zaplanuj timer (REC/ZAP + marginesy) / Pojedynczy EPG / Multi EPG |
| `Wstecz` | Powrót |

### Jak przypisać własne klawisze pilota (Tryb `Własne`)

1. Wejdź w **Konfiguracja dekodera Enigma2** (Menu / Ustawienia), przejdź do opcji **Tryb sterowania pilotem**.
2. Przełącz wartość na **Własne (konfiguracja klawiszy)** i naciśnij **OK** — otworzy się okno **WŁASNE STEROWANIE PILOTEM** podzielone na sekcje *Pełny ekran (oglądanie TV)* oraz *Lista kanałów*.
3. *(Opcjonalnie)* Na dole okna możesz wczytać gotowy szablon startowy przyciskiem **Baza: Android** lub **Baza: Enigma2**, a następnie zmienić tylko wybrane skróty.
4. Najedź na wybraną funkcję i naciśnij **OK** — wiersz podświetli się na żółto z komunikatem `[NACIŚNIJ KLAWISZ...]`.
5. Naciśnij docelowy przycisk na pilocie Android TV (z wyłączeniem klawiszy systemowych takich jak Power, Home, Głośność czy Asystent).
   - Jeśli dany klawisz był już użyty przez inną funkcję w tej samej sekcji, aplikacja automatycznie go przeniesie i poinformuje o tym na górnym pasku.
   - Klawisz **Wstecz** podczas nasłuchiwania anuluje przypisywanie; klawisz **DEL / Backspace** na zaznaczonej funkcji czyści jej przypisanie.
   - Do zapisania mapy wymagany jest co najmniej jeden klawisz otwierający *Konfigurację dekodera* lub *Bukiety i Ustawienia* (dodatkowo klawisz `MENU` działa awaryjnie, jeśli nie przypisano go do innej akcji).
6. Po zakończeniu zjedź na dolny pasek okna, wybierz **ZAPISZ**, a następnie zatwierdź głównym przyciskiem **ZAPISZ** w ustawieniach dekodera.

---

## Instalacja

Gotowe paczki `.apk` są dostępne w zakładce [**Releases**](https://github.com/Payti/EnigmaTVApp/releases).

### Instalacja przez ADB (zalecane na Android TV 11+, np. Philips 65OLED806 / 65PUS8536)

> [!NOTE]
> Telewizory z Android TV 11+ często blokują instalację plików `.apk` bezpośrednio z pendrive'a. Instalacja po sieci przez **ADB** omija to ograniczenie, a flaga `-r` zachowuje zapisaną konfigurację IP i cache pikon podczas aktualizacji.

#### Krok 1: Włączenie debugowania na telewizorze / przystawce Android TV

1. Wejdź w **Ustawienia Androida → Ustawienia urządzenia → Informacje → Kompilacja** i naciśnij **OK** 7 razy, aż pojawi się komunikat o włączeniu trybu programisty.
2. Wróć do **Ustawienia urządzenia → Opcje programisty** i włącz **Debugowanie USB** (jeśli jest dostępna opcja *Weryfikuj aplikacje przez USB*, wyłącz ją).
3. Sprawdź adres IP telewizora w ustawieniach sieci (np. `192.168.1.50`).

#### Krok 2a: Instalacja z komputera Linux (Ubuntu)

```bash
sudo apt update && sudo apt install -y adb
adb connect <IP_TELEWIZORA>:5555
```

Zaakceptuj na ekranie telewizora komunikat **Zezwolić na debugowanie USB?** (*Zawsze zezwalaj z tego komputera → OK*), a następnie zainstaluj plik APK:

```bash
adb devices
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-3.5-armeabi-v7a_arm64-v8a-debug.apk
adb disconnect <IP_TELEWIZORA>:5555
```

#### Krok 2b: Instalacja z komputera Windows (ADB / Platform-Tools)

1. Pobierz oficjalną paczkę **SDK Platform-Tools for Windows** ze strony Google: [platform-tools-latest-windows.zip](https://dl.google.com/android/repository/platform-tools-latest-windows.zip).
2. Rozpakuj archiwum do prostego katalogu, np. `C:\adb` (lub `C:\platform-tools`), i skopiuj do tego samego folderu pobrany plik `enigma2tv-3.5-armeabi-v7a_arm64-v8a-debug.apk`.
3. Otwórz **Wiersz poleceń (`cmd`)** w tym folderze (w pasku adresu Eksploratora Windows wpisz `cmd` i naciśnij `Enter`).
4. Połącz się z telewizorem:

```cmd
adb connect <IP_TELEWIZORA>:5555
```

5. Na ekranie telewizora zatwierdź monit **Zezwolić na debugowanie USB?** (*Zawsze zezwalaj z tego komputera → OK*).
6. Sprawdź połączenie i zainstaluj aplikację:

```cmd
adb devices
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-3.5-armeabi-v7a_arm64-v8a-debug.apk
adb disconnect <IP_TELEWIZORA>:5555
```

*(W PowerShell zamiast `adb` użyj `.\adb`. Po pojawieniu się komunikatu `Success` aplikacja **Enigma2 TV** będzie gotowa do uruchomienia na ekranie Android TV.)*

---

### Aktualizacja aplikacji z poziomu pilota (OTA)

Po zainstalowaniu wersji **v1.4 lub nowszej** nie trzeba już używać komputera ani `adb` — kolejne wydania można instalować bezpośrednio z ekranu telewizora:

1. Otwórz menu (lub Ustawienia) w aplikacji **Enigma2 TV** i wybierz **Aktualizacja aplikacji z GitHub**.
2. Jeśli na GitHubie jest nowsze wydanie, potwierdź pobranie i poczekaj, aż pasek postępu dojdzie do `100%`.
3. **Jednorazowe uprawnienie (przy pierwszej aktualizacji):** Android TV poprosi o zgodę na instalowanie aplikacji z nieznanych źródeł. Wybierz **Ustawienia** (lub ręcznie: *Ustawienia → Aplikacje → Specjalny dostęp do aplikacji → Instalowanie nieznanych aplikacji*), włącz przełącznik dla **Enigma2 TV** i wróć do instalatora.
4. W systemowym oknie instalatora Android TV zatwierdź **Zainstaluj** (lub **Aktualizuj**).
5. Po zakończeniu uruchom aplikację ponownie — cała konfiguracja (`enigma_config.json`) i pamięć podręczna pikon (`picons_cache`, `zzpicons_cache`, `bigpicons_cache`) zostaną zachowane, a tymczasowy plik `update.apk` usunie się automatycznie przy starcie nowej wersji.

> [!NOTE]
> Aplikację ze starszej wersji (poniżej v1.4) należy zaktualizować przez ADB. Od wersji v1.4 wszystkie kolejne wydania instalują się już automatycznie przez OTA bez odinstalowywania.

---

## Budowanie ze źródeł

Projekt buduje się automatycznie w **GitHub Actions** (`.github/workflows/build-apk.yml`) po wypchnięciu tagu `v*` lub ręcznym uruchomieniu workflow, a także lokalnie przez Buildozer:

```bash
python3 -m py_compile main.py theme_manager.py config_sync.py recordings_screen.py p4a_hook.py
buildozer -v android debug
```

---

## Licencja i prawa autorskie

**Wszelkie prawa zastrzeżone (All Rights Reserved).**

Od wersji **v2.5** aplikacja **Enigma2 TV** oraz jej kod źródłowy nie są udostępniane na licencji MIT. Jakakolwiek **dystrybucja, kopiowanie, publikowanie, modyfikowanie oraz tworzenie przeróbek** (w całości lub we fragmentach) jest dozwolone **wyłącznie za uprzednią, wyraźną zgodą autora**.

---

## Dotacja

Projekt **Enigma2 TV** jest darmowy do użytku prywatnego i rozwijany hobbystycznie. Jeśli aplikacja jest dla Ciebie przydatna i chcesz wesprzeć jej dalszy rozwój, możesz przekazać dobrowolną dotację przez PayPal — **zebrane środki zostaną przeznaczone na testy aplikacji na nowych urządzeniach z Android TV**.

[![PayPal](https://img.shields.io/badge/PayPal-Wesprzyj%20projekt-00457C?style=flat-square&logo=paypal&logoColor=white)](https://www.paypal.com/paypalme/Payti)
