# Enigma2 TV

### Lekki klient dekoderów Enigma2 dla Android TV z natywnymi silnikami LibVLC i ExoPlayer (Media3)

[![Build & Release APK](https://img.shields.io/github/actions/workflow/status/Payti/EnigmaTVApp/build-apk.yml?style=flat-square&label=Build%20%26%20Release%20APK&logo=githubactions&logoColor=white)](https://github.com/Payti/EnigmaTVApp/actions/workflows/build-apk.yml)
[![Latest Release](https://img.shields.io/github/v/release/Payti/EnigmaTVApp?style=flat-square&label=Latest%20Release)](https://github.com/Payti/EnigmaTVApp/releases)
[![Last Commit](https://img.shields.io/github/last-commit/Payti/EnigmaTVApp?style=flat-square&label=Last%20Commit)](https://github.com/Payti/EnigmaTVApp/commits/main)
[![License: All Rights Reserved](https://img.shields.io/badge/license-All%20Rights%20Reserved-red?style=flat-square)](#licencja-i-prawa-autorskie)

Aplikacja **Enigma2 TV** zaprojektowana typowo pod **Android TV** i pełną obsługę zwykłym pilotem. Łączy się bezpośrednio z dekoderem w sieci lokalnej przez **OpenWebif API** (domyślnie port `80` + strumień na porcie `8001`), bez transkodowania po stronie tunera. Odtwarzanie realizują dwa natywne silniki do wyboru w Ustawieniach: **LibVLC 3.6.0** oraz **ExoPlayer (AndroidX Media3 — tryb HW i Tunneled)** ze sprzętowym dekodowaniem (H.264 / H.265 HEVC / MPEG-2) na bezpośredniej warstwie `SurfaceView` z automatycznym dopasowaniem odświeżania ekranu (**AFR 50/60 Hz**). Aplikacja obsługuje kanały **SD / HD / Full HD / 4K UHD** (w tym **HDR** i **Dolby Atmos** z natywną sygnalizacją na ekranie TV / Boxa), streamy IPTV z bukietów, **4 wbudowane skórki wizualne** (+ własny plik `skin_user.json`) oraz **przeglądarkę nagrań (HDD/NAS) i menedżer timerów**.

Przetestowano na: **Xiaomi Mi Box 4K**, **Philips 65PUS8536 (Android TV 11)**.

---

## Zrzuty ekranu

| Aplikacja w Android TV | Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV |
| :---: | :---: |
| ![Aplikacja Enigma2 TV](screenshots/01_app.png) | ![Ustawienia IP, logowania OpenWebif, pikon, PIP i klawiatura TV](screenshots/02_ustawienia.png) |

| Lista kanałów z podglądem PIP (`Classic E2 FHD`) | Pełny ekran z Infobarem Enigma2 (`OK`) |
| :---: | :---: |
| ![Lista kanałów z podglądem PIP](screenshots/03_lista.png) | ![Infobar Enigma2 z pikoną i parametrami strumienia](screenshots/04_infobar.png) |

| Nowe ustawienia v2.5 (Skórki, HUD, AFR, `skin_user.json`) | Rozbudowane menu bukietów (Nagrania, Timery, Skórka) |
| :---: | :---: |
| ![Nowe ustawienia v2.5](screenshots/16_new_settings.png) | ![Rozbudowane menu bukietów](screenshots/17_new_menu_adds.png) |

| Skórka `Modern OTT` | Skórka `Compact / Telemetry` |
| :---: | :---: |
| ![Skórka Modern OTT](screenshots/20_modern_ott.png) | ![Skórka Compact / Telemetry](screenshots/21_compact_telemetry.png) |

| Górny pasek telemetrii HUD (`Compact / Telemetry`) | Skórka `Picon Wall` (siatka kafelkowa 2D) |
| :---: | :---: |
| ![Górny pasek telemetrii HUD](screenshots/22_compact_telemetry_hud.png) | ![Skórka Picon Wall](screenshots/23_picon_wall.png) |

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

## Co nowego w v2.5

* **Dwuwarstwowy system skórek (60 FPS) i 4 wbudowane style wizualne:**
  * **`Classic E2 FHD` (domyślna):** tradycyjny układ dekodera Enigma2 z pełnym dolnym Infobarem.
  * **`Modern OTT`:** odwrócony układ z listą kanałów po lewej stronie, większym oknem podglądu PIP po prawej, półprzezroczystymi kartami z zaokrągleniami i lekkim gradientem bez narzutu shaderów.
  * **`Compact / Telemetry`:** maksymalna gęstość listy kanałów (15/20 wierszy), smukły 2-liniowy Infobar oraz domyślnie aktywny **górny pasek telemetrii HUD** (`rozdzielczość`, `FPS`, `@Hz`, `kodek`, `bitrate`, `Drop`, `silnik`) przełączany klawiszem `INFO` / `h`.
  * **`Picon Wall`:** siatka kafelkowa pikon (`4×3` na Android TV / `4×4` na PC) z pełną nawigacją 2D pilotem i paskami postępu EPG pod kafelkami.
  * Optymalizacja płynności: wspólny cache pikon, stałe pule widgetów oraz usypianie timerów warstwy UI Kivy podczas oglądania wideo na pełnym ekranie.
* **Własny plik motywu `skin_user.json`:**
  * Możliwość nadpisania kolorów, zaokrągleń, przezroczystości paneli i Infobaru, skali czcionek, marginesów bezpieczeństwa ekranu (**overscan**) oraz widoczności odznak telemetrii z pliku `skin_user.json` w pamięci urządzenia — z pełną walidacją, bezpiecznym fallbackiem i opcją eksportu gotowego szablonu bezpośrednio z Ustawień.
* **Rozbudowany Auto Frame Rate (AFR 50/60 Hz):**
  * Trzy tryby do wyboru w Ustawieniach: **`Wyłączony`**, **`Auto (50/60/24 Hz)`** oraz **`Wymuś 50 Hz (SAT/Sport)`** (idealny dla transmisji satelitarnych i sportowych).
  * Wsparcie 3-argumentowego `Surface.setFrameRate()` (`CHANGE_FRAME_RATE_ALWAYS`) na Android 12+ (API 31+) oraz wskaźnik realnego odświeżania matrycy **`@50Hz` / `@60Hz`** w telemetrii Infobaru i HUD.
* **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów:**
  * Nowy ekran dostępny z menu bukietów: przeglądanie nagrań z dysku i udziałów sieciowych (`/api/movielist`, `/api/getlocations`), podgląd wolnego miejsca na HDD, **zapamiętywanie pozycji wznowienia** (*Wznów / Od początku*), sterowanie odtwarzaniem nagrań (`PLAY/PAUSE`, `◄/► ±30 s`, `▲/▼ ±5 min`), usuwanie nagrań oraz zarządzanie timerami (`/api/timerlist`: włącz/wyłącz, usuń, wyczyść zakończone).
  * Kolorowe przyciski zgodne z fizycznym pilotem (**Czerwony** – Usuń, **Zielony** – Katalog / Wyczyść, **Żółty** – przełączanie między dekoderem **podstawowym i zapasowym**, **Niebieski** – Odśwież).
  * Rozbudowane okno planowania timera w przewodniku EPG (**REC / ZAP**, margines przed/po oraz wybór katalogu docelowego).
* **Aktualizacja OTA (`versionCode = 1024250`):**
  * Podbity `android.numeric_version = 1024250` zapewnia bezproblemową aktualizację z pilota nad wszystkimi poprzednimi wydaniami (`v1.4`–`v2.2`).

### ** Jak wgrać własny motyw skin_user.json (od wersji v2.5) **

Aplikacja obsługuje zewnętrzny plik skin_user.json (odpowiednik skin_user.xml z Enigma2), który pozwala nadpisać kolory, przezroczystość, zaokrąglenia, skalę czcionek, marginesy ekranu (overscan), tryb górnego paska HUD oraz widoczność poszczególnych odznak telemetrii. Błędne wartości lub uszkodzony plik nie blokują aplikacji – w razie błędu Enigma2 TV bezpiecznie wraca do skórki domyślnej.

**1. Gdzie wrzucić plik skin_user.json (Android TV)**

Najlepiej i najpewniej (działa na Android TV 7–14 bez dodatkowych uprawnień):
/sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user.json
(pełna ścieżka: /storage/emulated/0/Android/data/pl.dom.enigma.enigma2tv/files/skin_user.json)

Alternatywne lokalizacje sprawdzane automatycznie (w kolejności):
- /sdcard/Download/Enigma2TV/skin_user.json
- /sdcard/skin_user.json

**2. Najprostszy sposób – wygenerowanie szablonu prosto z aplikacji**

1) Wejdź w Ustawienia (Konfiguracja dekodera Enigma2) -> sekcja WYGLĄD, SKÓRKI I HUD (v2.5).
2) Wybierz skórkę bazową (np. Classic E2 FHD lub Modern OTT).
3) Najedź na pole "Plik skin_user.json (eksport / przeładuj)" i naciśnij OK – aplikacja zapisze gotowy, pełny plik skin_user.json w katalogu aplikacji i wyświetli na dole dokładną ścieżkę.
4) Zgraj plik na komputer, edytuj wybrane wartości i wrzuć go z powrotem.

**3. Wgranie pliku na TV / Boxa przez ADB (z komputera)**

Pobranie wyeksportowanego szablonu z TV:
adb connect <IP_TELEWIZORA>:5555
adb -s <IP_TELEWIZORA>:5555 pull /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user.json .

Wgranie zmodyfikowanego pliku z powrotem na TV:
adb -s <IP_TELEWIZORA>:5555 push skin_user.json /sdcard/Android/data/pl.dom.enigma.enigma2tv/files/skin_user.json

Plik można też skopiować bez ADB przez menedżer plików na Android TV (np. X-plore, File Manager+) lub aplikację Send Files to TV.

**4. Aktywacja i podgląd statusu**

1) W Ustawieniach upewnij się, że zaznaczona jest opcja "Własny motyw skin_user.json" (WŁ).
2) Na polu "Plik skin_user.json (eksport / przeładuj)" naciśnij LEWO – aplikacja natychmiast przeładuje plik i pokaże status (albo ewentualny komunikat o błędzie składni JSON).
3) Zatwierdź przyciskiem ZAPISZ.
(Uwaga: użycie opcji szybkiej zmiany skórki w menu bukietów wyłącza na czas zmiany nadpisanie z skin_user.json – aby wrócić do własnego pliku, wystarczy ponownie włączyć checkbox w Ustawieniach.)

**5. Minimalny przykład skin_user.json (nie trzeba wpisywać wszystkich pól – wystarczą tylko te, które chcesz zmienić)**

```
{
  "base_skin": "modern_ott",
  "name": "Mój motyw",
  "radius_panel": 14,
  "panel_alpha": 0.88,
  "infobar_alpha": 0.85,
  "font_scale": 1.05,
  "overscan_x": 16,
  "overscan_y": 10,
  "top_hud": "always",
  "colors": {
    "accent": "#00D4FF",
    "accent_secondary": "#52E5A0",
    "infobar_bg": "#0A101CE0"
  },
  "badges": {
    "drop": true,
    "hz": true
  }
}
```

Dostępne wartości base_skin: "classic_e2", "modern_ott", "compact_telemetry", "picon_wall".
Dostępne wartości top_hud: "auto", "always", "off".
Kolory można podawać w formacie #RRGGBB lub #RRGGBBAA (z kanałem przezroczystości).

<details>
<summary><strong>Historia wcześniejszych zmian (v1.0 – v2.2)</strong></summary>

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

- **Dwuwarstwowy system skórek (4 style + własny `skin_user.json`)** — natychmiastowe przełączanie między **`Classic E2 FHD`**, **`Modern OTT`**, **`Compact / Telemetry`** oraz **`Picon Wall`** bez utraty płynności (60 FPS), z opcjonalnym własnym plikiem `skin_user.json` (kolory, zaokrąglenia, przezroczystość, skala czcionek, overscan, odznaki).
- **Przeglądarka nagrań (HDD / NAS) i Menedżer Timerów** — przeglądanie katalogów i wolnego miejsca na dysku dekodera, odtwarzanie nagrań z zapamiętywaniem pozycji wznowienia, pauza i przewijanie (`±30 s` / `±5 min`), zarządzanie timerami, planowanie nagrań REC/ZAP z marginesami z poziomu EPG oraz szybkie przełączanie widoku między dekoderem podstawowym i zapasowym.
- **Dwa silniki wideo do wyboru (`LibVLC 3.6` oraz `ExoPlayer Media3 HW / Tunneled`)** — przełączane bezpośrednio z pilota w Ustawieniach, z dekoderem audio FFmpeg (AC3, E-AC3, DTS, MP2) oraz pełną obsługą sprzętowego dekodowania wideo.
- **Obsługa HDR i Dolby Atmos** — jeśli strumień niesie sygnał **HDR** lub ścieżkę **Dolby Atmos**, telewizor / Android TV Box natywnie rozpoznaje i obsługuje te formaty, wyświetlając odpowiednią informację (badge HDR / Dolby Atmos) na ekranie.
- **Płynne odtwarzanie na `SurfaceView` i Auto Frame Rate (AFR 50/60 Hz)** — bezpośredni tor wideo do sprzętowego kompozytora `SurfaceFlinger` (VSync), tryby `Wyłączony` / `Auto (50/60/24 Hz)` / `Wymuś 50 Hz (SAT/Sport)` z obsługą `Display.Mode` (np. Mi Box 4K) oraz `Surface.setFrameRate()` na Android TV 11+ (np. Philips TV).
- **Konwersja 25i → 50p (deinterlace) z ochroną 4K UHD** — cztery tryby do wyboru w Ustawieniach dla LibVLC (*Wyłączony*, *50p Yadif 2x*, *50p Linear*, *50p Bob*) zwiększające płynność kanałów z przeplotem (`1080i`), z automatycznym zachowaniem pełnego trybu `HW` dla kanałów 4K UHD.
- **Trzy tryby sterowania pilotem** — *Android (domyślny)*, *Enigma2 (jak w dekoderze)* oraz *Własne (konfiguracja klawiszy)* z uczeniem przycisków pilota i zapisem ustawień.
- **Dekoder zapasowy (Failover) z własną konfiguracją** — opcjonalny drugi tuner Enigma2 z niezależnymi portami (`OpenWebif`, `strumień`) i danymi logowania (`HTTP Basic Auth` + autoryzacja strumienia). Przy błędzie startu, zerwaniu strumienia w trakcie oglądania lub braku odpowiedzi dekodera podstawowego aplikacja automatycznie przełącza strumień (pełny ekran i PIP), ładowanie bukietów oraz pełny przewodnik EPG na dekoder zapasowy.

> [!IMPORTANT]
> **Warunek działania dekodera zapasowego:** listy kanałów i bukiety na obu dekoderach (podstawowym i zapasowym) muszą być identyczne.

- **Dwa tryby podglądu PIP (PIG) na liście kanałów:**
  - *Enigma2 (ostatni oglądany)* — po uruchomieniu odtwarza ostatni oglądany kanał, a przeglądanie listy i bukietów nie przerywa podglądu.
  - *Auto (podąża za kursorem)* — automatycznie uruchamia podgląd po ok. 1 s postoju na wybranym kanale.
- **Infobar w stylu Enigma2 (`OK`) oraz górny pasek HUD (`INFO` / `h`)** — pikona kanału, aktualna i następna audycja EPG z paskiem postępu i czasem do końca, zegar z datą oraz diagnostyka strumienia na żywo: rozdzielczość (`4K UHD` / `FHD` / `HD` / `SD`), proporcje, weryfikowany na bieżąco FPS, realne odświeżanie `@Hz`, kodek wideo, aktywna ścieżka audio, liczba ścieżek napisów, bieżący bitrate (`Mbps` / `0.0 Mbps`), zgubione klatki (`Drop`) oraz tryb dekodowania (`HW` / `DEINT 50p` / `EXO HW` / `EXO TUNNELED`).
- **Wybór ścieżki Audio i Napisów z pilota** — natywna nakładka na pełnym ekranie z obsługą napisów DVB Sub i Teletext oraz możliwością ich wyłączenia.
- **Pełny przewodnik EPG** — Pojedynczy EPG, Multi EPG dla całego bukietu, okresowe odświeżanie `now/next`, szczegółowy opis z wyszukiwaniem podobnych audycji oraz zdalne planowanie timerów nagrywania.
- **Bezpieczne aktualizacje OTA z GitHuba** — sprawdzanie, pobieranie z weryfikacją TLS i SHA-256 oraz instalowanie nowych wersji bezpośrednio pilotem bez utraty ustawień.

---

## Sterowanie pilotem

### Tryb `Android` (domyślny)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `►` / `CH-` / `CH+` | Przewijanie stroną (w `Picon Wall`: `◄`/`►` między kafelkami) |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | `◄` (pojedyncze) / **Czerwony** | Menu bukietów, Nagrania, Timery, zmiana skórki i PIP |
| | **`2× ◄` (szybko)** | Fokus na dolny pasek **`EPG` / `MENU` / `EXIT`** |
| | **Zielony** | Odśwież listę bukietów z dekodera |
| | **Żółty** | Podgląd PIP wybranego kanału |
| | **Niebieski** / `MENU` | Ustawienia IP, skórek, AFR, pikon i PIP |
| | `2× Wstecz` | Zamknięcie aplikacji |
| **Pełny ekran (Live TV)** | `OK` | Pokaż / ukryj Infobar |
| | `INFO` / `h` | Pokaż / ukryj górny pasek telemetrii HUD |
| | `▲` / `▼` | Przełączanie kanałów |
| | `◄` / `MENU` / `AUDIO` / `SUB` | Wybór ścieżki Audio i Napisów |
| | `►` / `EPG` | Otwórz przewodnik EPG |
| | `Wstecz` | Powrót do listy kanałów |
| **Pełny ekran (Nagrania VOD)** | `OK` | Pokaż / ukryj pasek postępu |
| | `PLAY / PAUSE` | Pauza / wznowienie odtwarzania |
| | `◄` / `►` | Przewijanie `-30 s` / `+30 s` |
| | `▲` / `▼` | Przewijanie `+5 min` / `-5 min` |
| | `AUDIO` / `SUB` / `INFO` | Audio, Napisy, pasek HUD |
| | `Wstecz` / `STOP` | Zapis pozycji wznowienia i powrót do listy nagrań |

### Tryb `Enigma2` (jak w dekoderze)

| Ekran | Klawisze pilota | Akcja |
|---|---|---|
| **Lista kanałów** | `▲` / `▼` | Zmiana kanału (w `Picon Wall`: wiersz w górę/dół) |
| | `◄` / `►` | Przewijanie stroną (w `Picon Wall`: lewy/prawy kafelek) |
| | `CH+` / `CH-` | Przełączanie bukietu |
| | `OK` | Odtwarzanie na pełnym ekranie |
| | **Czerwony** (`Lista kanałów`) | Powrót do listy kanałów (bieżący kanał) |
| | **Zielony** (`Bukiety/Ustawienia`) | Menu bukietów, Nagrań, Timerów i skórek |
| | **Żółty** (`Menu`) / `MENU` | Konfiguracja dekodera Enigma2 |
| | **Niebieski** (`Odśwież listę`) | Odświeżanie listy kanałów i EPG |
| | `EPG` / `INFO` | Pełny przewodnik EPG |
| | `2× Wstecz` | Zamknięcie aplikacji |
| **Pełny ekran (Live TV)** | `OK` | Pokaż / ukryj Infobar |
| | `INFO` / `h` | Pokaż / ukryj górny pasek telemetrii HUD |
| | `▲` / `▼` / **Czerwony** / `Wstecz` | Powrót do listy kanałów |
| | `◄` / `►` / `CH-` / `CH+` | Przełączanie kanałów |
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
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-2.5-armeabi-v7a_arm64-v8a-debug.apk
adb disconnect <IP_TELEWIZORA>:5555
```

#### Krok 2b: Instalacja z komputera Windows (ADB / Platform-Tools)

1. Pobierz oficjalną paczkę **SDK Platform-Tools for Windows** ze strony Google: [platform-tools-latest-windows.zip](https://dl.google.com/android/repository/platform-tools-latest-windows.zip).
2. Rozpakuj archiwum do prostego katalogu, np. `C:\adb` (lub `C:\platform-tools`), i skopiuj do tego samego folderu pobrany plik `enigma2tv-2.5-armeabi-v7a_arm64-v8a-debug.apk`.
3. Otwórz **Wiersz poleceń (`cmd`)** w tym folderze (w pasku adresu Eksploratora Windows wpisz `cmd` i naciśnij `Enter`).
4. Połącz się z telewizorem:

```cmd
adb connect <IP_TELEWIZORA>:5555
```

5. Na ekranie telewizora zatwierdź monit **Zezwolić na debugowanie USB?** (*Zawsze zezwalaj z tego komputera → OK*).
6. Sprawdź połączenie i zainstaluj aplikację:

```cmd
adb devices
adb -s <IP_TELEWIZORA>:5555 install -r enigma2tv-2.5-armeabi-v7a_arm64-v8a-debug.apk
adb disconnect <IP_TELEWIZORA>:5555
```

*(W PowerShell zamiast `adb` użyj `.\adb`. Po pojawieniu się komunikatu `Success` aplikacja **Enigma2 TV** będzie gotowa do uruchomienia na ekranie Android TV.)*

---

### Aktualizacja aplikacji z poziomu pilota (OTA)

Po zainstalowaniu wersji **v1.4 lub nowszej** nie trzeba już używać komputera ani `adb` — kolejne wydania można instalować bezpośrednio z ekranu telewizora:

1. Otwórz menu w aplikacji **Enigma2 TV** i wybierz **Aktualizacja aplikacji z GitHub**.
2. Jeśli na GitHubie jest nowsze wydanie, potwierdź pobranie i poczekaj, aż pasek postępu dojdzie do `100%`.
3. **Jednorazowe uprawnienie (przy pierwszej aktualizacji):** Android TV poprosi o zgodę na instalowanie aplikacji z nieznanych źródeł. Wybierz **Ustawienia** (lub ręcznie: *Ustawienia → Aplikacje → Specjalny dostęp do aplikacji → Instalowanie nieznanych aplikacji*), włącz przełącznik dla **Enigma2 TV** i wróć do instalatora.
4. W systemowym oknie instalatora Android TV zatwierdź **Zainstaluj** (lub **Aktualizuj**).
5. Po zakończeniu uruchom aplikację ponownie — cała konfiguracja (`enigma_config.json`) i pamięć podręczna pikon (`picons_cache`) zostaną zachowane, a tymczasowy plik `update.apk` usunie się automatycznie przy starcie nowej wersji.

> [!NOTE]
> Aplikację ze starszej wersji (poniżej v1.4) należy zaktualizować przez ADB. Od wersji v1.4 wszystkie kolejne wydania instalują się już automatycznie przez OTA bez odinstalowywania.

---

## Budowanie ze źródeł

Projekt buduje się automatycznie w **GitHub Actions** (`.github/workflows/build-apk.yml`) po wypchnięciu tagu `v*` lub ręcznym uruchomieniu workflow, a także lokalnie przez Buildozer:

```bash
python3 -m py_compile main.py theme_manager.py recordings_screen.py p4a_hook.py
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
