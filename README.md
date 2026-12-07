# Enigma2 TV

### Lekki klient dekoderów Enigma2 dla Android TV z natywnymi silnikami LibVLC i ExoPlayer (Media3)

[![Build & Release APK](https://img.shields.io/github/actions/workflow/status/Payti/EnigmaTVApp/build-apk.yml?style=flat-square&label=Build%20%26%20Release%20APK&logo=githubactions&logoColor=white)](https://github.com/Payti/EnigmaTVApp/actions/workflows/build-apk.yml)
[![Latest Release](https://img.shields.io/github/v/release/Payti/EnigmaTVApp?style=flat-square&label=Latest%20Release)](https://github.com/Payti/EnigmaTVApp/releases)
[![Last Commit](https://img.shields.io/github/last-commit/Payti/EnigmaTVApp?style=flat-square&label=Last%20Commit)](https://github.com/Payti/EnigmaTVApp/commits/main)
[![License: All Rights Reserved](https://img.shields.io/badge/license-All%20Rights%20Reserved-red?style=flat-square)](#licencja-i-prawa-autorskie)

Aplikacja **Enigma2 TV** zaprojektowana typowo pod **Android TV** i pełną obsługę zwykłym pilotem. Łączy się bezpośrednio z dekoderem w sieci lokalnej przez **OpenWebif API** (domyślnie port `80` + strumień na porcie `8001`), bez transkodowania po stronie tunera. Odtwarzanie realizują dwa natywne silniki do wyboru w Ustawieniach: **LibVLC 3.6.0** oraz **ExoPlayer (AndroidX Media3 — tryb HW i Tunneled)** ze sprzętowym dekodowaniem (H.264 / H.265 HEVC / MPEG-2) na bezpośredniej warstwie `SurfaceView` z automatycznym dopasowaniem odświeżania ekranu (**AFR 50/60 Hz**). Aplikacja obsługuje kanały **SD / HD / Full HD / 4K UHD** (w tym **HDR** i **Dolby Atmos** z natywną sygnalizacją na ekranie TV / Boxa), streamy IPTV z bukietów, **4 wbudowane skórki wizualne** (+ własne pliki `skin_user.json` oraz `skin_user01–16.json`), **4 niezależne style dolnego Infobaru** (w tym **`E2TV ZZPicon`** i **`E2TV MetrixHD`** z obsługą panoramicznych **zzpikon `400×170`**), **Pełny i Mini HUD z sygnałem SAT i wykresem bitrate 120 s**, **przeglądarkę nagrań (HDD/NAS) z menedżerem timerów** oraz **eksport i import ustawień i skórek (JSON / QR / LAN)**.

Przetestowano na: **Xiaomi Mi Box 4K**, **Philips 65PUS8536 (Android TV 11)**.

---

## Zrzuty ekranu

| Aplikacja w Android TV | Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV |
| :---: | :---: |
| ![Aplikacja Enigma2 TV](screenshots/01_app.png) | ![Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV](screenshots/02_ustawienia.png) |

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

| Ustawienia skórek i AFR | Rozbudowane menu bukietów (Nagrania, Timery, Skórka, Infobar) |
| :---: | :---: |
| ![Ustawienia skórek i AFR](screenshots/16_new_settings.png) | ![Rozbudowane menu bukietów](screenshots/17_new_menu_adds.png) |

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

| Odtwarzanie kanału 4K UHD (H.265/HEVC) |
| :---: |
| ![Odtwarzanie kanału 4K UHD](screenshots/07_4k.png) |

---

## Co nowego w v2.8

* **4 niezależne style dolnego Infobaru (spójne w LibVLC i ExoPlayer Media3):**
  * **`Podstawowy (Classic E2)`** — tradycyjny Infobar Enigma2 z pikoną `220×132`, bieżącą i następną audycją EPG oraz pełną linią diagnostyczną strumienia.
  * **`Minimalny (Compact)`** — odchudzony, 2-liniowy pasek bez ramki pikony i kolejnego EPG dla maksymalnej powierzchni obrazu.
  * **`E2TV ZZPicon (400×170)`** — klasyczny układ Enigma2 dostosowany do panoramicznych **zzpikon `400×170 px`** z powiększoną ramką logotypu.
  * **`E2TV MetrixHD (Flat OSD)`** — nowoczesny, płaski Infobar z górnym paskiem akcentu, dużym zegarem z sekundnikiem (`HH:MM:SS`) i datą w osobnym wierszu poniżej, możliwością wyboru **pikon standardowych (`220×132`)** lub **panoramicznych zzpikon (`400×170`)**, dolnym paskiem kolorowych odznak (`LIVE/REC`, `4K/FHD`, `16:9`, `H.264/HEVC`, `HDR`, `AC3/AAC`, `ATMOS`, `fps/@Hz`, `Mbps`, `EXO/VLC`, `DROP`, `SUB`, źródło) oraz dopasowaniem wizualnym górnego paska HUD.
  * Styl Infobaru można zmieniać w Ustawieniach (sekcja **WYGLĄD, SKÓRKI, INFOBAR I HUD (v2.8)**), bezpośrednio z **menu bukietów** (`Infobar: ... (zmień)`) albo w pliku `skin_user*.json`.
* **Niezależna obsługa ZZPikon (`400×170`) i osobny cache (`zzpicons_cache`):**
  * Nowe pole **Ścieżka zzpikon (`400×170`) w dekoderze** (domyślnie `/usr/share/enigma2/zzpicon`, szybkie presety pod `◄`: `/usr/share/enigma2/zzpicon`, `/media/hdd/zzpicon`, `/media/usb/zzpicon`, `/zzpicon`) z pełną obsługą dekodera zapasowego (Failover).
  * Zzpikony pobierane są do osobnego katalogu `zzpicons_cache` bez kolizji ze zwykłymi pikonami listy kanałów — przy pierwszym uruchomieniu kanału wyświetlany jest płynny fallback na standardową pikonę z cache, który automatycznie podmienia się po pobraniu zzpikony.
  * Dodano opcję **Czyszczenie zzpikon w cache** (z podglądem liczby plików i rozmiaru w MB) bezpośrednio pod *Czyszczeniem pikon w cache* w Ustawieniach oraz w menu bukietów.
* **Transfer i zarządzanie skórkami `skin_user01–16.json` przez serwer LAN / Kod QR:**
  * Rozszerzono panel WWW dostępny po zeskanowaniu kodu QR z telefonu lub komputera o pełną obsługę plików **`skin_user.json`** oraz **`skin_user01.json` – `skin_user16.json`** — w tym pobieranie szablonów, wgrywanie z natychmiastową aktywacją na ekranie TV, eksport/import **zbiorczej paczki wszystkich skórek (`enigma_skins_bundle.json`)** oraz automatyczne kopiowanie skórek podczas klonowania **TV ↔ TV**.
* **Rozszerzony format `skin_user*.json` o sekcję `"infobar"`:**
  * Pliki motywów użytkownika obsługują teraz dedykowany blok `"infobar"` (`style`, `picon_type`, `radius`, `alpha`, `margin_x`, `margin_bottom`, `accent_bar_dp`, `show_clock`, `show_next_epg`, `show_badges_bar`, `show_hint`, `hud_match_style`) z pełną walidacją i eksportem gotowego szablonu.
* **Aktualizacja OTA (`versionCode = 1024280`):**
  * Podbity `android.numeric_version = 1024280` zapewnia bezproblemową aktualizację z pilota nad wszystkimi poprzednimi wydaniami (`v1.4`–`v2.7`).

### Jak wgrać własny motyw `skin_user.json` / `skin_user01–16.json`

Aplikacja obsługuje zewnętrzne pliki **`skin_user.json`** oraz **`skin_user01.json` – `skin_user16.json`** (odpowiednik `skin_user.xml` z Enigma2), które pozwalają nadpisać kolory, przezroczystość, zaokrąglenia, skalę czcionek, marginesy ekranu (**overscan**), konfigurację dolnego **Infobaru**, zachowanie górnego paska HUD oraz widoczność poszczególnych odznak telemetrii. Błędne wartości lub uszkodzony plik nie blokują aplikacji — w razie błędu Enigma2 TV bezpiecznie wraca do skórki domyślnej.

**1. Najprostszy sposób (bez komputera i ADB) — przez Kod QR / Serwer LAN**

1. Wejdź w **Ustawienia (Konfiguracja dekodera Enigma2)** → sekcja **KOPIA ZAPASOWA, CACHE I AKTUALIZACJE** → **Eksport / Import ustawień i skórek (JSON / QR / LAN)**.
2. Uruchom opcję **3. Serwer LAN + Kod QR** i zeskanuj kod telefonem (lub otwórz podany adres w przeglądarce na komputerze w tej samej sieci Wi-Fi/LAN).
3. W sekcji **Skórki użytkownika** możesz pobrać gotowy szablon dla dowolnego slotu (`skin_user.json` lub `01`–`16`), wyedytować go i wgrać z powrotem — aplikacja może go od razu zapisać i aktywować na ekranie telewizora.

**2. Gdzie zapisywane są pliki `skin_user*.json` (Android TV)**

Domyślna lokalizacja (działa na Android TV 7–14 bez dodatkowych uprawnień):
`/sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user.json` *(lub `skin_user01.json` … `skin_user16.json`)*
*(pełna ścieżka: `/storage/emulated/0/Android/data/pl.dom.enigma.enigma2tv/files/`)*

Alternatywne lokalizacje sprawdzane automatycznie (w kolejności):
- `/sdcard/Download/Enigma2TV/`
- `/sdcard/`

**3. Alternatywnie: eksport szablonu z Ustawień i wgranie przez ADB**

1. Wejdź w **Ustawienia** → sekcja **WYGLĄD, SKÓRKI, INFOBAR I HUD (v2.8)**, wybierz skórkę bazową i numer pliku w polu **Wybór pliku skórki (`skin_user01–16.json`)**.
2. Najedź na **Szablon `skin_userXX.json` (eksport / przeładuj)** i naciśnij **OK** — aplikacja zapisze szablon na dysku TV.

```bash
# Pobranie wyeksportowanego szablonu z TV (np. skin_user01.json):
adb connect <IP_TELEWIZORA>:5555
adb -s <IP_TELEWIZORA>:5555 pull /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user01.json .

# Wgranie zmodyfikowanego pliku z powrotem na TV:
adb -s <IP_TELEWIZORA>:5555 push skin_user01.json /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user01.json
```

**4. Aktywacja i podgląd statusu**

1. W Ustawieniach upewnij się, że zaznaczona jest opcja **Własny motyw `skin_userXX.json`** (`WŁ`).
2. Wybierz numer pliku w polu **Wybór pliku skórki (`skin_user01–16.json`)** (dla istniejących plików pojawi się znacznik `[ZNALEZIONO — nazwa]`) i naciśnij **OK** (lub **◄** na polu szablonu), aby natychmiast załadować plik i zobaczyć status walidacji.
3. Zatwierdź przyciskiem **ZAPISZ**.
*(Uwaga: użycie opcji szybkiej zmiany skórki w menu bukietów wyłącza na czas zmiany nadpisanie z pliku użytkownika — aby wrócić do własnej skórki, wystarczy ponownie włączyć checkbox w Ustawieniach.)*

**5. Minimalny przykład `skin_user01.json` (wystarczą tylko te pola, które chcesz zmienić)**

```json
{
  "base_skin": "classic_e2",
  "name": "Mój motyw MetrixHD",
  "radius_panel": 10,
  "panel_alpha": 0.92,
  "infobar_alpha": 0.90,
  "font_scale": 1.0,
  "overscan_x": 16,
  "overscan_y": 10,
  "top_hud": "off",
  "infobar": {
    "style": "metrix",
    "picon_type": "zzpicon",
    "radius": 2,
    "accent_bar_dp": 3.0,
    "show_clock": true,
    "show_next_epg": true,
    "show_badges_bar": true,
    "show_hint": true,
    "hud_match_style": true
  },
  "colors": {
    "accent": "#00D4FF",
    "accent_secondary": "#52E5A0",
    "infobar_bg": "#080D16E6"
  },
  "badges": {
    "drop": true,
    "hz": true,
    "signal": true,
    "graph": true
  }
}
```

Dostępne wartości `base_skin`: `"classic_e2"`, `"modern_ott"`, `"compact_telemetry"`, `"picon_wall"`.
Dostępne wartości `infobar.style`: `"auto"`, `"classic"`, `"compact"`, `"zzpicon"`, `"metrix"`.
Dostępne wartości `infobar.picon_type`: `"picon"` (`220×132`), `"zzpicon"` (`400×170`).
Dostępne wartości `top_hud`: `"auto"`, `"off"`, `"on"`, `"mini"`, `"full"`.
Kolory można podawać w formacie `#RRGGBB` lub `#RRGGBBAA` (z kanałem przezroczystości).

<details>
<summary><strong>Historia wcześniejszych zmian (v1.0 – v2.7)</strong></summary>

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
* **Dwuwarstwowy system skórek (60 FPS) i 4 wbudowane style wizualne:**
  * **`Classic E2 FHD` (domyślna):** tradycyjny układ dekodera Enigma2 z pełnym dolnym Infobarem.
  * **`Modern OTT`:** odwrócony układ z listą kanałów po lewej stronie, większym oknem podglądu PIP po prawej, półprzezroczystymi kartami z zaokrągleniami i lekkim gradientem bez narzutu shaderów.
  * **`Compact / Telemetry`:** maksymalna gęstość listy kanałów (15/20 wierszy), smukły 2-liniowy Infobar oraz domyślnie aktywny górny pasek telemetrii HUD.
  * **`Picon Wall`:** siatka kafelkowa pikon (`4×3` na Android TV / `4×4` na PC) z pełną nawigacją 2D pilotem i paskami postępu EPG pod kafelkami.
  * Optymalizacja płynności: wspólny cache pikon, stałe pule widgetów oraz usypianie timerów warstwy UI Kivy podczas oglądania wideo na pełnym ekranie.
* **Własny plik motywu `skin_user.json`:** nadpisywanie kolorów, zaokrągleń, przezroczystości, skali czcionek, overscanu i odznak z walidacją oraz eksportem szablonu z Ustawień.
* **Rozbudowany Auto Frame Rate (AFR 50/60 Hz):** tryby `Wyłączony`, `Auto (50/60/24 Hz)` oraz `Wymuś 50 Hz (SAT/Sport)`, wsparcie 3-argumentowego `Surface.setFrameRate()` na Android 12+ (API 31+) oraz wskaźnik `@50Hz` / `@60Hz`.
* **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów:** obsługa `/api/movielist`, `/api/getlocations`, wolnego miejsca na HDD, zapamiętywania pozycji wznowienia, pauzy i przewijania (`±30 s` / `±5 min`), usuwania nagrań, zarządzania timerami (`/api/timerlist`), przełączania dekodera podstawowego/zapasowego (`Żółty`) oraz rozbudowanego okna dodawania timera w EPG (`REC / ZAP`, marginesy, katalog docelowy).

### v2.2
* **Dokładniejszy i okresowo weryfikowany pomiar FPS na Infobarze (ExoPlayer):**
  * Dodano fazę rozgrzewki po przełączeniu kanału (pomijanie początkowych klatek rozbiegu bufora) oraz zastąpiono średnią wykładniczą **medianą z okna przesuwnego**, co eliminuje fałszywe, skokowe odczyty klatkażu na starcie strumienia.
  * Wprowadzono **okresową weryfikację FPS w trakcie oglądania** (zarówno na podstawie znaczników PTS, jak i liczników dekodera w trybie `EXO TUNNELED`) oraz dopracowane pasma dla standardów TV (`23.976` / `24` / `25` / `29.97` / `30` / `50` / `59.94` / `60 fps`), z automatyczną aktualizacją Infobaru i synchronizacji odświeżania ekranu.
* **Stały wskaźnik przepływności (`0.0 Mbps`) na Infobarze:**
  * W obu silnikach wideo (**ExoPlayer Media3** oraz **LibVLC**) wskaźnik przepływności nie znika już z dolnej belki przy braku transferu — wyświetla wówczas czytelne **`0.0 Mbps`**.
* **Automatyczna obsługa kanałów SAT z opisem `#DESCRIPTION` (`::Nazwa kanału`) w bukietach:**
  * Dodano automatyczną normalizację referencji DVB/SAT dla list kanałów zawierających dopisaną nazwę po `::` (np. `1:0:19:3B67:12C:13E:820000:0:0:0::Eurosport 1 Poland`), dzięki czemu odtwarzanie, EPG, timery oraz pikony działają od razu bez ręcznej konfiguracji i bez wpływu na streamy IPTV.

### v2.1
* **Nowy silnik wideo ExoPlayer (AndroidX Media3):**
  * W Ustawieniach (sekcja **OPCJE WSPÓLNE I STEROWANIE**) dodano wybór silnika wideo: **`LibVLC 3.6 (domyślny)`**, **`ExoPlayer Media3 (HW)`** oraz **`ExoPlayer Media3 (Tunneled)`**.
  * Zintegrowany dekoder audio **FFmpeg** dla Media3 zapewnia obsługę ścieżek **AC3, E-AC3, DTS oraz MP2** (również na przystawkach bez sprzętowego dekodera MP2), przy zachowaniu sprzętowego DSP tam, gdzie jest dostępny.
  * Dopracowane okno podglądu **PIP** z naturalnymi proporcjami obrazu (`16:9` / `4:3`) i pełnym czarnym tłem bez prześwitywania warstwy interfejsu.
* **Obsługa HDR i Dolby Atmos:**
  * Gdy strumień niesie sygnał **HDR** (np. na kanałach 4K UHD) oraz dźwięk **Dolby Atmos**, aplikacja przekazuje je natywnie do sprzętowego toru wideo i audio telewizora lub przystawki — na ekranie TV / Boxa pojawia się wówczas systemowa informacja o aktywnym trybie **HDR / Dolby Atmos** i pełna sprzętowa obsługa tych formatów.
* **Realna diagnostyka strumienia na Infobarze (ExoPlayer):**
  * Ciągły pomiar przepływności sieciowej w oknie przesuwnym (zawsze aktualny bitrate od razu po wciśnięciu `OK`), rzeczywisty pomiar **FPS** (bez zawyżania lub sztywnego `25 fps` na kanałach `50p`), natychmiastowy licznik zgubionych klatek (**`Drop`**), pełne informacje o aktywnej ścieżce audio (w tym **`MP2`**) oraz nazwa aktywnego dekodera sprzętowego (`EXO HW` / `EXO TUNNELED`).
* **Dopasowanie odświeżania ekranu (`Auto 50/60 Hz`) dla obu silników:**
  * Automatyczne przełączanie trybu wyświetlania (`Display.Mode`) oraz raportowanie kadencji klatek (`Surface.setFrameRate` na Android 11+) działa teraz spójnie zarówno w **LibVLC**, jak i w **ExoPlayer Media3**.
* **Ulepszony failover i stabilne przełączanie kanałów SAT:**
  * Failover jest zapamiętywany **per-kanał**, dzięki czemu pojedynczy niedekodowany kanał SAT nie blokuje sprawnego dekodera podstawowego na 60 sekund dla pozostałych kanałów.
  * Dodano dwukierunkowy powrót z dekodera zapasowego na podstawowy, natychmiastowe zwalnianie gniazd HTTP i głowicy tunera przy zmianie kanału oraz automatyczne ponawianie startu strumienia.

### v1.95
* **Znacznie płynniejszy obraz bez mikro-przycięć (`SurfaceView` + synchronizacja PCR):**
  * Przeniesiono renderowanie wideo z `TextureView` na **`SurfaceView`** (`setZOrderMediaOverlay(true)`), dzięki czemu obraz trafia bezpośrednio do sprzętowej warstwy *Hardware Overlay* (`SurfaceFlinger` / VSync) z pominięciem kompozytora GPU aplikacji.
  * Usunięto flagę `--clock-jitter=0` (przywracając adaptacyjną kompensację dryfu zegara PCR w LibVLC) i zwiększono bufor live, eliminując szarpnięcia i resety bufora przy drobnych wahaniach sieci.
* **Automatyczne dopasowanie odświeżania ekranu (`Auto 50/60 Hz`):**
  * Na przystawkach obsługujących tryby `Display.Mode` (np. **Xiaomi Mi Box 4K**) aplikacja automatycznie przełącza wyjście HDMI na natywne **`50.0 Hz`** dla kanałów DVB `25/50 fps` (likwidując judder `50→60 Hz`) i utrzymuje ten tryb w ramach sesji bez mrugania ekranem przy zappingu, a po wyjściu przywraca tryb systemowy.
  * Na telewizorach z Android TV 11+ (np. **Philips Android TV**) przekazuje dokładną kadencję źródła do `SurfaceFlinger` przez **`Surface.setFrameRate()`**.
* **Pełne wsparcie konwersji 25i → 50p na przystawkach Amlogic (Mi Box 4K) i telewizorach MediaTek:**
  * Przy aktywnym trybie deinterlace (`Yadif 2x` / `Linear` / `Bob`) odtwarzacz jawnie uruchamia dekodowanie programowe FFmpeg (`avcodec`) zamiast sprzętowego `MediaCodec`, co usuwa narzut kopiowania ramek na Amlogic i przyspiesza start kanałów na MediaTek.
  * Poprawiono wyświetlanie znaczników na Infobarze (`25i→50p` oraz `DEINT 50p` / `SW+DEINT` / `SW`) — dla opcji `Wyłączony`, podglądu PIP oraz kanałów `4K UHD` nadal działa pełny tryb sprzętowy `HW`.
* **Łagodniejszy failover na dekoder zapasowy (odporny na Wi-Fi):**
  * Wydłużono czas oczekiwania na start strumienia oraz dodano czas karencji przy chwilowych błędach (`4,5 s` dla działającego strumienia, `2,5 s` podczas startu).

### v1.91
* **Konwersja 25i → 50p (deinterlace) w Ustawieniach:** cztery tryby (`Wyłączony`, `50p Yadif 2x`, `50p Linear`, `50p Bob`) wyłącznie na pełnym ekranie.
* **Dwustopniowa automatyczna ochrona kanałów 4K UHD** przed przełączeniem na deinterlace.
* **Czytelne wskaźniki konwersji na pasku Infobar** (`25i→50p YADIF2X` / `LINEAR` / `BOB`).
* **Poprawka aktualizacji OTA (`versionCode`).**

### v1.81
* **Bezpieczniejsze aktualizacje OTA i poprawione porównywanie wersji:** pełna weryfikacja TLS (`certifi`), walidacja zaufanych domen pobierania oraz kontrola sumy **SHA-256**.
* **Ciągły failover w trakcie oglądania i pamięć niedostępnego tunera.**
* **Cykliczne odświeżanie EPG** co `60 s`.
* **Zwalnianie strumienia w tle i blokada wygaszacza ekranu.**
* **Utwardzenie zabezpieczeń i stabilności** (maskowanie haseł w logach, atomowy zapis konfiguracji, wyłączenie `allowBackup`).

### v1.8
* **Niezależne dane logowania i porty dla dekodera podstawowego oraz zapasowego** (OpenWebif, port strumienia, HTTP Basic Auth).
* **Pełna obsługa dekodera zapasowego w przewodniku EPG** (Pojedynczy EPG, Multi EPG, podobne audycje i zdalne timery).

### v1.71
* **Trzy tryby sterowania pilotem:** `Android`, `Enigma2` oraz `Własne` (uczenie klawiszy pilota na żywo).
* **Obsługa dekodera zapasowego (automatyczny Failover).**
* **Przewijany ekran konfiguracji** oraz dynamiczny pasek podpowiedzi klawiszy.

### v1.4
* **Aktualizacja aplikacji (OTA) z GitHuba** ze stałym podpisem APK (zachowanie konfiguracji i cache pikon).
* **Wskaźnik aktywnego E2iPlayer** oraz **obsługa kanałów zakodowanych**.

### v1.3
* **Natychmiastowe okno EPG z animacją ładowania**, **logowanie HTTP Basic Auth**, **przełączana klawiatura ekranowa TV** (`123`/`abc`/`ABC`/`#@!`), fokus `2× ◄` na `EPG / MENU / EXIT` oraz poprawne dekodowanie encji HTML w EPG.

### v1.2
* **Dwa tryby podglądu PIP (PIG)** (*Enigma2* i *Auto*), kolorowe menu bukietów pod `◄`, baner Leanback, `2× Wstecz` do wyjścia oraz zapamiętywanie ostatniego kanału i bukietu.

### v1.1
* **Infobar w stylu Enigma2**, natywna nakładka wyboru Audio/Napisów, pełny przewodnik EPG oraz asynchroniczny cache pikon.

### v1.0
* Pierwsze wydanie klienta **Enigma2 TV** dla Android TV (Kivy/Python + LibVLC + OpenWebif API).

</details>

---

## Najważniejsze funkcje

- **Dwuwarstwowy system skórek (4 style + własne `skin_user01–16.json`)** — natychmiastowe przełączanie między **`Classic E2 FHD`**, **`Modern OTT`**, **`Compact / Telemetry`** oraz **`Picon Wall`** bez utraty płynności (60 FPS), z obsługą do 16 własnych plików motywów użytkownika (`skin_user.json` oraz `skin_user01–16.json`).
- **4 niezależne style Infobaru i obsługa ZZPikon (`400×170`)** — wybór między **`Podstawowy (Classic E2)`**, **`Minimalny (Compact)`**, **`E2TV ZZPicon (400×170)`** oraz **`E2TV MetrixHD (Flat OSD)`** (z pikonami `220×132` lub zzpikonami `400×170`, zegarem `HH:MM:SS` z datą, kolorowym paskiem odznak technicznych i dopasowanym HUD), z osobnym katalogiem i pamięcią podręczną `zzpicons_cache`.
- **Pełny i Mini HUD z sygnałem SAT i wykresem bitrate 120 s** — wybór stylu nakładki (*Pełny HUD* o szerokości dolnego Infobaru z odznakami `HDR`/`ATMOS`, buforem w `ms`, `Drop`, sygnałem `SNR`/`AGC`/`BER` z `/api/signal` i wykresem 120 s, albo kompaktowy *Mini HUD*) oraz szybkie włączanie i wyłączanie pilotem (`długie OK` / `INFO` / `h`).
- **Kontrola tunera, szybki zapping i Recall** — opcjonalne zapowanie tunera przed streamem (`/api/zap` dla odbiorników 1-głowicowych), autostart ostatniego kanału na pełnym ekranie, dyskretny mini-infobar przy przełączaniu `CH±`, zapping numeryczny (`1`–`9`), powrót na poprzedni kanał (`0` / `LAST_CH`) oraz konfigurowalna akcja długiego przytrzymania `OK`.
- **Eksport i import ustawień i skórek (JSON / Kod QR / Serwer LAN)** — kopia zapasowa do pliku `enigma_backup.json`, tymczasowy serwer WWW z kodem QR do pobierania i wgrywania ustawień oraz skórek `skin_user01–16.json` (i paczek `enigma_skins_bundle.json`) z telefonu/PC oraz bezpośrednie klonowanie konfiguracji i skórek między telewizorami/boxami w sieci LAN.
- **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów** — przeglądanie katalogów i wolnego miejsca na dysku dekodera, odtwarzanie nagrań z zapamiętywaniem pozycji wznowienia, pauza i przewijanie (`±30 s` / `±5 min`), zarządzanie timerami, planowanie nagrań REC/ZAP z marginesami z poziomu EPG oraz szybkie przełączanie widoku między dekoderem podstawowym i zapasowym.
- **Dwa silniki wideo do wyboru (`LibVLC 3.6` oraz `ExoPlayer Media3 HW / Tunneled`)** — przełączane bezpośrednio z pilota w Ustawieniach, z dekoderem audio FFmpeg (AC3, E-AC3, DTS, MP2) oraz pełną obsługą sprzętowego dekodowania wideo.
- **Obsługa HDR i Dolby Atmos** — jeśli strumień niesie sygnał **HDR** lub ścieżkę **Dolby Atmos**, telewizor / Android TV Box natywnie rozpoznaje i obsługuje te formaty, wyświetlając odpowiednią informację (badge HDR / Dolby Atmos) na ekranie oraz na nakładce HUD i w Infobarze `E2TV MetrixHD`.
- **Płynne odtwarzanie na `SurfaceView` i Auto Frame Rate (AFR 50/60 Hz)** — bezpośredni tor wideo do sprzętowego kompozytora `SurfaceFlinger` (VSync), tryby `Wyłączony` / `Auto (50/60/24 Hz)` / `Wymuś 50 Hz (SAT/Sport)` z obsługą `Display.Mode` (np. Mi Box 4K) oraz `Surface.setFrameRate()` na Android TV 11+ (np. Philips TV).
- **Konwersja 25i → 50p (deinterlace) z ochroną 4K UHD** — cztery tryby do wyboru w Ustawieniach dla LibVLC (*Wyłączony*, *50p Yadif 2x*, *50p Linear*, *50p Bob*) zwiększające płynność kanałów z przeplotem (`1080i`), z automatycznym zachowaniem pełnego trybu `HW` dla kanałów 4K UHD.
- **Trzy tryby sterowania pilotem** — *Android (domyślny)*, *Enigma2 (jak w dekoderze)* oraz *Własne (konfiguracja klawiszy)* z uczeniem przycisków pilota i zapisem ustawień.
- **Dekoder zapasowy (Failover) z własną konfiguracją** — opcjonalny drugi tuner Enigma2 z niezależnymi portami (`OpenWebif`, `strumień`) i danymi logowania (`HTTP Basic Auth` + autoryzacja strumienia). Przy błędzie startu, zerwaniu strumienia w trakcie oglądania lub braku odpowiedzi dekodera podstawowego aplikacja automatycznie przełącza strumień (pełny ekran i PIP), ładowanie bukietów, pikon/zzpikon oraz pełny przewodnik EPG na dekoder zapasowy.

> [!IMPORTANT]
> **Warunek działania dekodera zapasowego:** listy kanałów i bukiety na obu dekoderach (podstawowym i zapasowym) muszą być identyczne.

- **Dwa tryby podglądu PIP (PIG) na liście kanałów:**
  - *Enigma2 (ostatni oglądany)* — po uruchomieniu odtwarza ostatni oglądany kanał, a przeglądanie listy i bukietów nie przerywa podglądu.
  - *Auto (podąża za kursorem)* — automatycznie uruchamia podgląd po ok. 1 s postoju na wybranym kanale.
- **Infobar w stylu Enigma2 (`OK`)** — pikona `220×132` lub zzpikona `400×170`, aktualna i następna audycja EPG z paskiem postępu i czasem do końca, zegar z datą oraz diagnostyka strumienia na żywo: rozdzielczość (`4K UHD` / `FHD` / `HD` / `SD`), proporcje, weryfikowany na bieżąco FPS, realne odświeżanie `@Hz`, kodek wideo, aktywna ścieżka audio, liczba ścieżek napisów, bieżący bitrate (`Mbps` / `0.0 Mbps`), zgubione klatki (`Drop`) oraz tryb dekodowania (`HW` / `DEINT 50p` / `EXO HW` / `EXO TUNNELED`).
- **Wybór ścieżki Audio i Napisów z pilota** — natywna nakładka na pełnym ekranie z obsługą napisów DVB Sub i Teletext oraz możliwością ich wyłączenia.
- **Pełny przewodnik EPG** — Pojedynczy EPG, Multi EPG dla całego bukietu, okresowe odświeżanie `now/next`, szczegółowy opis z wyszukiwaniem podobnych audycji oraz zdalne planowanie timerów nagrywania.
- **Zarządzanie cache pikon/zzpikon i bezpieczne aktualizacje OTA z GitHuba** — osobne czyszczenie pamięci podręcznej pikon i zzpikon z poziomu Ustawień i menu oraz sprawdzanie, pobieranie z weryfikacją TLS i SHA-256 i instalowanie nowych wersji bezpośrednio pilotem bez utraty ustawień.

---

## Sterowanie pilotem

### Tryb `Android` (domyślny)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `►` / `CH-` / `CH+` | Przewijanie stroną (w `Picon Wall`: `◄`/`►` między kafelkami) |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | `◄` (pojedyncze) / **Czerwony** | Menu bukietów, Nagrania, Timery, zmiana skórki i Infobaru, cache pikon/zzpikon i PIP |
| | **`2× ◄` (szybko)** | Fokus na dolny pasek **`EPG` / `MENU` / `EXIT`** |
| | **Zielony** | Odśwież listę bukietów z dekodera |
| | **Żółty** | Podgląd PIP wybranego kanału |
| | **Niebieski** / `MENU` | Ustawienia IP, skórek, Infobaru, HUD, AFR, kopii zapasowej i PIP |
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
| **Pełny ekran (Nagrania VOD)** | `OK` | Pokaż / ukryj pasek postępu |
| | `PLAY / PAUSE` | Pauza / wznowienie odtwarzania |
| | `◄` / `►` | Przewijanie `-30 s` / `+30 s` |
| | `▲` / `▼` | Przewijanie `+5 min` / `-5 min` |
| | `AUDIO` / `SUB` / `INFO` | Audio, Napisy, Włącz / Wyłącz HUD |
| | `Wstecz` / `STOP` | Zapis pozycji wznowienia i powrót do listy nagrań |

### Tryb `Enigma2` (jak w dekoderze)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `◄` / `►` | Przewijanie stroną (w `Picon Wall`: lewy/prawy kafelek) |
| | `CH+` / `CH-` | Przełączanie bukietu |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | **Czerwony** (`Lista kanałów`) | Powrót do listy kanałów (bieżący kanał) |
| | **Zielony** (`Bukiety/Ustawienia`) | Menu bukietów, Nagrań, Timerów, skórek i Infobaru |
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

### Przeglądarka nagrań (HDD/NAS) i Timery

| Klawisze pilota | Akcja |
|---|---|
| `▲` / `▼` / `CH±` | Nawigacja po nagraniach / katalogach / timerach |
| `◄` / `►` | Przełączanie zakładek **NAGRANIA** ↔ **TIMERY** |
| `OK` | Odtwórz nagranie (z opcją wznowienia) / Otwórz katalog / Wł. lub Wył. timer |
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

### Instalacja przez ADB (zalecane na Android TV 11+, np. Philips 65PUS8536)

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
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-2.8-armeabi-v7a_arm64-v8a-debug.apk
adb disconnect <IP_TELEWIZORA>:5555
```

#### Krok 2b: Instalacja z komputera Windows (ADB / Platform-Tools)

1. Pobierz oficjalną paczkę **SDK Platform-Tools for Windows** ze strony Google: [platform-tools-latest-windows.zip](https://dl.google.com/android/repository/platform-tools-latest-windows.zip).
2. Rozpakuj archiwum do prostego katalogu, np. `C:\adb` (lub `C:\platform-tools`), i skopiuj do tego samego folderu pobrany plik `enigma2tv-2.8-armeabi-v7a_arm64-v8a-debug.apk`.
3. Otwórz **Wiersz poleceń (`cmd`)** w tym folderze (w pasku adresu Eksploratora Windows wpisz `cmd` i naciśnij `Enter`).
4. Połącz się z telewizorem:

```cmd
adb connect <IP_TELEWIZORA>:5555
```

5. Na ekranie telewizora zatwierdź monit **Zezwolić na debugowanie USB?** (*Zawsze zezwalaj z tego komputera → OK*).
6. Sprawdź połączenie i zainstaluj aplikację:

```cmd
adb devices
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-2.8-armeabi-v7a_arm64-v8a-debug.apk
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
5. Po zakończeniu uruchom aplikację ponownie — cała konfiguracja (`enigma_config.json`) i pamięć podręczna pikon (`picons_cache`, `zzpicons_cache`) zostaną zachowane, a tymczasowy plik `update.apk` usunie się automatycznie przy starcie nowej wersji.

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
