import re
import shutil
from pathlib import Path


TV_KEY_FIELDS = """
    // TV_KEY_FIELDS_V27_BEGIN
    public static final int TV_KEY_LONG_OK = 10023;
    private static final java.util.concurrent.ConcurrentLinkedQueue<Integer> tvKeyQueue =
            new java.util.concurrent.ConcurrentLinkedQueue<Integer>();
    private static volatile boolean tvKeyCaptureMode = false;
    private static volatile boolean tvLongOkEnabled = false;
    private static volatile boolean tvOkDownActive = false;
    private static volatile boolean tvOkLongFired = false;
    private static volatile int tvOkPendingKeyCode = android.view.KeyEvent.KEYCODE_DPAD_CENTER;
    private static final android.os.Handler tvLongOkHandler =
            new android.os.Handler(android.os.Looper.getMainLooper());
    private static final Runnable tvLongOkRunnable = new Runnable() {
        @Override
        public void run() {
            if (tvOkDownActive && !tvOkLongFired) {
                tvOkLongFired = true;
                tvOkDownActive = false;
                tvKeyQueue.offer(TV_KEY_LONG_OK);
            }
        }
    };
    private static final java.util.Set<Integer> customTvKeys =
            java.util.Collections.newSetFromMap(new java.util.concurrent.ConcurrentHashMap<Integer, Boolean>());

    public static int pollTvKey() {
        Integer v = tvKeyQueue.poll();
        return v == null ? -1 : v.intValue();
    }

    public static void setTvKeyCaptureMode(boolean enabled) {
        tvKeyCaptureMode = enabled;
        if (enabled) {
            tvOkDownActive = false;
            tvOkLongFired = false;
            tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
        }
    }

    public static void setTvLongOkEnabled(boolean enabled) {
        tvLongOkEnabled = enabled;
        if (!enabled) {
            tvOkDownActive = false;
            tvOkLongFired = false;
            tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
        }
    }

    public static void setCustomTvKeys(String csv) {
        customTvKeys.clear();
        if (csv == null || csv.trim().isEmpty()) {
            return;
        }
        for (String tok : csv.split(",")) {
            try {
                int kc = Integer.parseInt(tok.trim());
                if (kc > 0 && !isSystemReservedKey(kc)) {
                    customTvKeys.add(kc);
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static boolean isOkKeyCode(int keyCode) {
        return keyCode == android.view.KeyEvent.KEYCODE_DPAD_CENTER
                || keyCode == android.view.KeyEvent.KEYCODE_ENTER
                || keyCode == android.view.KeyEvent.KEYCODE_NUMPAD_ENTER;
    }

    private static boolean isSystemReservedKey(int keyCode) {
        switch (keyCode) {
            case android.view.KeyEvent.KEYCODE_HOME:
            case android.view.KeyEvent.KEYCODE_POWER:
            case android.view.KeyEvent.KEYCODE_SLEEP:
            case android.view.KeyEvent.KEYCODE_WAKEUP:
            case android.view.KeyEvent.KEYCODE_VOLUME_UP:
            case android.view.KeyEvent.KEYCODE_VOLUME_DOWN:
            case android.view.KeyEvent.KEYCODE_ASSIST:
            case android.view.KeyEvent.KEYCODE_VOICE_ASSIST:
                return true;
            default:
                return false;
        }
    }

    private static boolean isTvNavKey(int keyCode) {
        if (customTvKeys.contains(keyCode)) {
            return true;
        }
        switch (keyCode) {
            case android.view.KeyEvent.KEYCODE_DPAD_UP:
            case android.view.KeyEvent.KEYCODE_DPAD_DOWN:
            case android.view.KeyEvent.KEYCODE_DPAD_LEFT:
            case android.view.KeyEvent.KEYCODE_DPAD_RIGHT:
            case android.view.KeyEvent.KEYCODE_DPAD_CENTER:
            case android.view.KeyEvent.KEYCODE_ENTER:
            case android.view.KeyEvent.KEYCODE_NUMPAD_ENTER:
            case android.view.KeyEvent.KEYCODE_BACK:
            case android.view.KeyEvent.KEYCODE_MENU:
            case android.view.KeyEvent.KEYCODE_CHANNEL_UP:
            case android.view.KeyEvent.KEYCODE_CHANNEL_DOWN:
            case android.view.KeyEvent.KEYCODE_GUIDE:
            case android.view.KeyEvent.KEYCODE_INFO:
            case android.view.KeyEvent.KEYCODE_CAPTIONS:
            case android.view.KeyEvent.KEYCODE_MEDIA_AUDIO_TRACK:
            case android.view.KeyEvent.KEYCODE_PROG_RED:
            case android.view.KeyEvent.KEYCODE_PROG_GREEN:
            case android.view.KeyEvent.KEYCODE_PROG_YELLOW:
            case android.view.KeyEvent.KEYCODE_PROG_BLUE:
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY_PAUSE:
            case android.view.KeyEvent.KEYCODE_MEDIA_PLAY:
            case android.view.KeyEvent.KEYCODE_MEDIA_PAUSE:
            case android.view.KeyEvent.KEYCODE_MEDIA_STOP:
            case android.view.KeyEvent.KEYCODE_MEDIA_REWIND:
            case android.view.KeyEvent.KEYCODE_MEDIA_FAST_FORWARD:
            case android.view.KeyEvent.KEYCODE_MEDIA_NEXT:
            case android.view.KeyEvent.KEYCODE_MEDIA_PREVIOUS:
            case android.view.KeyEvent.KEYCODE_PAGE_UP:
            case android.view.KeyEvent.KEYCODE_PAGE_DOWN:
            case android.view.KeyEvent.KEYCODE_MUTE:
            case android.view.KeyEvent.KEYCODE_TV:
            case android.view.KeyEvent.KEYCODE_LAST_CHANNEL:
            case android.view.KeyEvent.KEYCODE_BOOKMARK:
            case android.view.KeyEvent.KEYCODE_STAR:
            case android.view.KeyEvent.KEYCODE_POUND:
            case android.view.KeyEvent.KEYCODE_DEL:
            case android.view.KeyEvent.KEYCODE_0:
            case android.view.KeyEvent.KEYCODE_1:
            case android.view.KeyEvent.KEYCODE_2:
            case android.view.KeyEvent.KEYCODE_3:
            case android.view.KeyEvent.KEYCODE_4:
            case android.view.KeyEvent.KEYCODE_5:
            case android.view.KeyEvent.KEYCODE_6:
            case android.view.KeyEvent.KEYCODE_7:
            case android.view.KeyEvent.KEYCODE_8:
            case android.view.KeyEvent.KEYCODE_9:
            case android.view.KeyEvent.KEYCODE_F1:
            case android.view.KeyEvent.KEYCODE_F2:
            case android.view.KeyEvent.KEYCODE_F3:
            case android.view.KeyEvent.KEYCODE_F4:
                return true;
            default:
                return false;
        }
    }
    // TV_KEY_FIELDS_V27_END
"""

TV_DISPATCH_BODY = """
        // TV_DISPATCH_V27_BEGIN
        int _tvKc = event.getKeyCode();
        if (tvKeyCaptureMode && !isSystemReservedKey(_tvKc)) {
            if (event.getAction() == android.view.KeyEvent.ACTION_DOWN && event.getRepeatCount() == 0) {
                tvKeyQueue.offer(_tvKc);
            }
            return true;
        }
        if (tvLongOkEnabled && isOkKeyCode(_tvKc)) {
            int _act = event.getAction();
            if (_act == android.view.KeyEvent.ACTION_DOWN) {
                if (event.getRepeatCount() == 0) {
                    tvOkDownActive = true;
                    tvOkLongFired = false;
                    tvOkPendingKeyCode = _tvKc;
                    tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
                    tvLongOkHandler.postDelayed(tvLongOkRunnable, 550L);
                }
            } else if (_act == android.view.KeyEvent.ACTION_UP) {
                tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
                if (tvOkDownActive && !tvOkLongFired) {
                    tvOkDownActive = false;
                    tvKeyQueue.offer(tvOkPendingKeyCode);
                } else {
                    tvOkDownActive = false;
                    tvOkLongFired = false;
                }
            }
            return true;
        }
        if (isTvNavKey(_tvKc)) {
            if (event.getAction() == android.view.KeyEvent.ACTION_DOWN) {
                boolean _allowRep = (_tvKc == android.view.KeyEvent.KEYCODE_DPAD_UP
                        || _tvKc == android.view.KeyEvent.KEYCODE_DPAD_DOWN
                        || _tvKc == android.view.KeyEvent.KEYCODE_DPAD_LEFT
                        || _tvKc == android.view.KeyEvent.KEYCODE_DPAD_RIGHT
                        || _tvKc == android.view.KeyEvent.KEYCODE_DEL);
                if (event.getRepeatCount() == 0 || _allowRep) {
                    tvKeyQueue.offer(_tvKc);
                }
            }
            return true;
        }
        // TV_DISPATCH_V27_END
"""

TV_VLC_CONTROLLER_JAVA = r"""package org.kivy.android;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextUtils;
import android.text.style.ForegroundColorSpan;
import android.util.DisplayMetrics;
import android.util.Log;
import android.util.TypedValue;
import android.view.Display;
import android.view.Gravity;
import android.view.Surface;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import org.json.JSONArray;
import org.json.JSONObject;

import org.videolan.libvlc.LibVLC;
import org.videolan.libvlc.Media;
import org.videolan.libvlc.MediaPlayer;
import org.videolan.libvlc.interfaces.IMedia;
import org.videolan.libvlc.interfaces.IVLCVout;

import java.io.File;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

public class TvVlcController {
    private static final String TAG = "TvVlcController";

    private static final String[] PL_DAYS_SHORT = {"", "ndz", "pon", "wt", "śr", "czw", "pt", "sob"};
    private static final String[] PL_MONTHS_SHORT = {"sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"};

    private static class BitrateGraphView extends View {
        private static final int CAPACITY = 120;
        private final float[] samples = new float[CAPACITY];
        private int count = 0;
        private int head = 0;
        private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint gridPaint = new Paint();
        private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path linePath = new Path();
        private final Path fillPath = new Path();
        private final float density;

        BitrateGraphView(Activity a) {
            super(a);
            density = Math.max(1f, a.getResources().getDisplayMetrics().density);
            linePaint.setStyle(Paint.Style.STROKE);
            linePaint.setStrokeWidth(Math.max(2f, dp(a, 1.5f)));
            fillPaint.setStyle(Paint.Style.FILL);
            gridPaint.setStyle(Paint.Style.STROKE);
            gridPaint.setStrokeWidth(1f);
            gridPaint.setColor(Color.argb(65, 180, 200, 220));
            textPaint.setColor(Color.argb(225, 214, 226, 242));
            textPaint.setTextSize(TypedValue.applyDimension(
                    TypedValue.COMPLEX_UNIT_SP, 10.0f, a.getResources().getDisplayMetrics()));
            setAccentColor(colAccent);
        }

        void setAccentColor(int color) {
            linePaint.setColor(color);
            fillPaint.setColor(Color.argb(68, Color.red(color), Color.green(color), Color.blue(color)));
            invalidate();
        }

        void pushSample(float mbps) {
            float v = (mbps < 0f || Float.isNaN(mbps) || Float.isInfinite(mbps)) ? 0f : mbps;
            samples[head] = v;
            head = (head + 1) % CAPACITY;
            if (count < CAPACITY) count++;
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        }

        void clearSamples() {
            count = 0;
            head = 0;
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            int w = getWidth();
            int h = getHeight();
            if (w <= 4 || h <= 4) return;

            Paint.FontMetrics fm = textPaint.getFontMetrics();
            float padL = 4f * density;
            float padR = 4f * density;
            float padB = 4f * density;
            float textBaseline = -fm.top + (1.5f * density);
            float padT = textBaseline + fm.bottom + (4f * density);
            float gw = Math.max(1f, w - padL - padR);
            float gh = Math.max(8f * density, h - padT - padB);

            canvas.drawLine(padL, padT, w - padR, padT, gridPaint);
            canvas.drawLine(padL, padT + gh * 0.5f, w - padR, padT + gh * 0.5f, gridPaint);
            canvas.drawLine(padL, h - padB, w - padR, h - padB, gridPaint);

            if (count <= 0) {
                canvas.drawText("Stabilność bitrate (120s): zbieranie danych...", padL + 2f * density, textBaseline, textPaint);
                return;
            }

            float maxVal = 0.5f;
            float sum = 0f;
            int start = (head - count + CAPACITY) % CAPACITY;
            for (int i = 0; i < count; i++) {
                float v = samples[(start + i) % CAPACITY];
                if (v > maxVal) maxVal = v;
                sum += v;
            }
            float avgVal = sum / (float) count;
            float scaleMax = Math.max(1.5f, maxVal * 1.15f);

            linePath.reset();
            fillPath.reset();
            float stepX = (CAPACITY > 1) ? (gw / (float) (CAPACITY - 1)) : gw;
            float offsetX = padL + (CAPACITY - count) * stepX;
            float baseY = h - padB;

            for (int i = 0; i < count; i++) {
                float v = samples[(start + i) % CAPACITY];
                float x = offsetX + i * stepX;
                float y = baseY - (Math.min(v, scaleMax) / scaleMax) * gh;
                if (i == 0) {
                    linePath.moveTo(x, y);
                    fillPath.moveTo(x, baseY);
                    fillPath.lineTo(x, y);
                } else {
                    linePath.lineTo(x, y);
                    fillPath.lineTo(x, y);
                }
            }
            float lastX = offsetX + (count - 1) * stepX;
            if (count == 1) {
                float firstY = baseY - (Math.min(samples[start], scaleMax) / scaleMax) * gh;
                float stubX = Math.max(padL, lastX - Math.max(3f, 2.5f * density));
                linePath.lineTo(stubX, firstY);
                fillPath.lineTo(stubX, firstY);
                fillPath.lineTo(stubX, baseY);
            }
            fillPath.lineTo(lastX, baseY);
            fillPath.close();

            canvas.drawPath(fillPath, fillPaint);
            canvas.drawPath(linePath, linePaint);

            String label = String.format(Locale.US, "Bitrate 120s  •  śr %.1f  /  max %.1f Mbps", avgVal, maxVal);
            canvas.drawText(label, padL + 2f * density, textBaseline, textPaint);
        }
    }

    private static class TrackItem {
        final int id;
        final String label;
        final boolean active;
        final boolean selectable;

        TrackItem(int id, String label, boolean active, boolean selectable) {
            this.id = id;
            this.label = label;
            this.active = active;
            this.selectable = selectable;
        }
    }

    private static LibVLC libVlc;
    private static MediaPlayer mediaPlayer;
    private static SurfaceView videoView;

    // Infobar Enigma2 (natywny Android overlay nad SurfaceView)
    private static LinearLayout infobar;
    private static TextView ibChannel;
    private static TextView ibDeintBadge;
    private static TextView ibLiveBadge;
    private static TextView ibClock;
    private static TextView ibNowTime;
    private static TextView ibNowTitle;
    private static TextView ibNowRem;
    private static View ibProgFill;
    private static View ibProgEmpty;
    private static TextView ibNextTime;
    private static TextView ibNextTitle;
    private static TextView ibNextDur;
    private static ImageView ibPicon;
    private static FrameLayout ibPiconWrap;
    private static TextView ibStreamInfo;
    private static TextView ibHint;
    private static volatile String ibHintText = "[◄ / MENU] Audio & Napisy   •   [►] EPG   •   [▲ ▼] Kanał   •   [OK] Pasek   •   [WSTECZ] Lista";

    // Nakładka wyboru ścieżki Audio i Napisów
    private static LinearLayout trackPanel;
    private static TextView trackTitleView;
    private static TextView tabAudioBtn;
    private static TextView tabSubBtn;
    private static ScrollView trackScroll;
    private static LinearLayout trackListBox;
    private static final List<TrackItem> audioItems = new ArrayList<TrackItem>();
    private static final List<TrackItem> subItems = new ArrayList<TrackItem>();
    private static final List<TextView> trackRowViews = new ArrayList<TextView>();
    private static volatile boolean trackMenuOpen = false;
    private static volatile boolean customAudioMode = false;
    private static volatile int pendingCustomAudioId = -1;
    private static int trackTab = 0;      // 0 = Audio, 1 = Napisy
    private static int trackSelIdx = 0;

    // Lekki górny toast (potwierdzenie zmiany audio/napisów/głośności)
    private static TextView topPill;

    // Skórki natywne v2.5 + Górny pasek HUD telemetrii + Tryb nagrań (VOD)
    private static View ibSep1View;
    private static View ibSep2View;
    private static LinearLayout ibNextRowView;
    private static LinearLayout ibProgBarView;
    private static View ibMetrixAccentBar;
    private static TextView ibClockSub;
    private static LinearLayout ibMetrixBadgesBar;
    private static TextView mxBadgeStatus;
    private static TextView mxBadgeRes;
    private static TextView mxBadgeAspect;
    private static TextView mxBadgeVCodec;
    private static TextView mxBadgeHdr;
    private static TextView mxBadgeAudio;
    private static TextView mxBadgeAtmos;
    private static TextView mxBadgeFpsHz;
    private static TextView mxBadgeBitrate;
    private static TextView mxBadgeEngine;
    private static TextView mxBadgeDrop;
    private static TextView mxBadgeSub;
    private static TextView mxBadgeSource;
    private static View topHudAccentBar;
    private static LinearLayout topHudBar;
    private static TextView topHudText;
    private static volatile String skinInfobarStyle = "classic";
    private static volatile String skinInfobarPiconType = "picon";
    private static volatile long skinInfobarTimeoutMs = 6000L;
    private static volatile boolean skinFrameless = false;
    private static volatile boolean skinHudMatchMetrix = false;
    private static volatile boolean skinHudMatchGlass = false;
    private static volatile float skinIbRadiusDp = -1f;
    private static volatile float skinIbMarginXDp = -1f;
    private static volatile float skinIbMarginBottomDp = -1f;
    private static volatile float skinIbAccentBarDp = 3.0f;
    private static volatile boolean skinIbShowClock = true;
    private static volatile boolean skinIbShowNextEpg = true;
    private static volatile boolean skinIbShowBadgesBar = true;
    private static volatile boolean skinIbShowHint = true;
    private static volatile String lastResBadge = "";
    private static volatile String lastAspectBadge = "";
    private static volatile String lastVCodecBadge = "";
    private static volatile String lastAudioBadge = "";
    private static volatile int lastSubCountBadge = 0;
    private static volatile boolean lastSubActiveBadge = false;
    private static volatile boolean skinTopHudWanted = false;
    private static volatile boolean topHudUserOverride = false;
    private static volatile boolean topHudUserState = false;
    private static volatile float skinRadiusDp = 12f;
    private static volatile float skinOverscanXDp = 0f;
    private static volatile float skinOverscanYDp = 0f;
    private static volatile float skinFontScale = 1.0f;
    private static volatile int colInfobarBg = Color.argb(232, 8, 13, 22);
    private static volatile int colInfobarBorder = Color.argb(175, 86, 196, 245);
    private static volatile int colHudBg = Color.argb(215, 6, 10, 17);
    private static volatile int colAccent = Color.rgb(102, 206, 250);
    private static volatile int colAccentSec = Color.rgb(88, 212, 160);
    private static volatile int colTextPrimary = Color.rgb(245, 248, 252);
    private static volatile int colTextSecondary = Color.rgb(184, 194, 208);
    private static volatile int colTextMuted = Color.rgb(132, 150, 170);
    private static volatile int colLiveDot = Color.rgb(76, 224, 138);
    private static volatile int colError = Color.rgb(225, 72, 72);
    private static volatile int colWarning = Color.rgb(240, 195, 65);
    private static volatile boolean badgePicon = true;
    private static volatile boolean badgeClock = true;
    private static volatile boolean badgeResolution = true;
    private static volatile boolean badgeFps = true;
    private static volatile boolean badgeHz = true;
    private static volatile boolean badgeCodec = true;
    private static volatile boolean badgeBitrate = true;
    private static volatile boolean badgeAudio = true;
    private static volatile boolean badgeDrop = true;
    private static volatile boolean badgeEngine = true;
    // Nakładka telemetrii v2.7 (0=Wył, 1=Mini, 2=Pełna diagnostyka + SNR + Wykres 60s) + Mini-Infobar Zappingu
    private static TextView topHudHealthText;
    private static TextView topHudSignalText;
    private static BitrateGraphView topHudGraph;
    private static volatile int skinHudLevel = 0;
    private static volatile int skinHudPreferredLevel = 2; // 1=Mini HUD, 2=Pełny HUD
    private static volatile int hudUserLevel = -1; // -1 = wg ustawienia startowego, 0=Wył, 1=Mini, 2=Pełna
    private static volatile boolean badgeHdr = true;
    private static volatile boolean badgeAtmos = true;
    private static volatile boolean badgeSignal = true;
    private static volatile boolean badgeBuffer = true;
    private static volatile boolean badgeGraph = true;

    private static volatile int sigSnrPct = -1;
    private static volatile String sigSnrDb = "";
    private static volatile int sigAgcPct = -1;
    private static volatile int sigBer = -1;
    private static volatile String sigTunerInfo = "";
    private static volatile String sigChannelTech = "";
    private static volatile String sigCaInfo = "";
    private static volatile boolean sigHasData = false;
    private static volatile String pingPrimaryIp = "";
    private static volatile int pingPrimaryMs = -2;
    private static volatile String pingBackupIp = "";
    private static volatile int pingBackupMs = -2;
    private static volatile String pingNasIp = "";
    private static volatile int pingNasMs = -2;

    private static volatile String lastHdrTag = "";
    private static volatile String lastAtmosTag = "";
    private static volatile float lastBitrateMbps = 0f;

    // Ujednolicony pomiar bitrate w oknie przesuwnym (jak TvExoController: 4 s SAT/pliki, 6 s IPTV/HLS)
    private static final int BITRATE_BUCKETS = 24;
    private static final long BITRATE_BUCKET_MS = 250L;
    private static final Object bitrateLock = new Object();
    private static final long[] brBucketBytes = new long[BITRATE_BUCKETS];
    private static final long[] brBucketSlot = new long[BITRATE_BUCKETS];
    private static volatile long streamStartElapsedMs = 0L;
    private static volatile boolean currentStreamBurst = false;
    private static volatile boolean currentStreamNfs = false;
    private static volatile boolean seenAnyBytes = false;
    private static volatile long prevStatReadBytesU32 = -1L;
    private static volatile long prevStatDemuxBytesU32 = -1L;

    // Cache refleksji dla IMedia.getStats() (odczyt co 250 ms bez alokacji refleksyjnych)
    private static volatile Method cachedGetStatsMethod = null;
    private static volatile Class<?> cachedStatsClass = null;
    private static volatile Field fStatReadBytes = null;
    private static volatile Field fStatDemuxReadBytes = null;
    private static volatile Field fStatInputBitrate = null;
    private static volatile Field fStatDemuxBitrate = null;
    private static volatile Field fStatLostPictures = null;

    private static LinearLayout quickZapBar;
    private static FrameLayout qzPiconWrap;
    private static ImageView qzPicon;
    private static TextView qzChannel;
    private static TextView qzRem;
    private static TextView qzNowTitle;
    private static View qzProgFill;
    private static View qzProgEmpty;
    private static String qzLoadedPiconPath = "";
    private static volatile int lastBufferingPct = 100;
    private static volatile int lastCacheMs = 1200;
    private static volatile int lastVlcLostPics = 0;

    private static volatile boolean vodMode = false;
    private static volatile String vodBadge = "REC";
    private static volatile boolean pausedState = false;
    private static volatile long pendingSeekMs = -1L;
    private static volatile long lastPosMs = 0L;
    private static volatile long lastDurMs = 0L;
    private static volatile String afrMode = "auto"; // "off", "auto", "force_50hz"
    private static volatile float currentDisplayHz = 0f;

    // Dane bieżącego infobaru i rozdzielczość z OnNewVideoLayoutListener / fresh tracks
    private static long ibNowBeginSec = 0L;
    private static long ibNowDurSec = 0L;
    private static String ibSourceTag = "ENIGMA2";
    private static String ibLoadedPiconPath = "";

    private static volatile int lastVideoW = 0;
    private static volatile int lastVideoH = 0;
    private static volatile int lastLayoutW = 0;
    private static volatile int lastLayoutH = 0;
    private static volatile int lastSarNum = 0;
    private static volatile int lastSarDen = 0;
    private static volatile double lastVideoFps = 0.0;
    private static volatile double measuredVideoFps = 0.0;
    private static volatile long firstPlayingElapsedMs = 0L;
    private static volatile long lastVlcFrameCount = -1L;
    private static volatile long lastVlcFrameMs = 0L;
    private static final int VLC_FPS_RING_SIZE = 5;
    private static final double[] vlcFpsRing = new double[VLC_FPS_RING_SIZE];
    private static int vlcFpsRingCount = 0;
    private static int vlcFpsRingPos = 0;

    // Konwersja 25i -> 50p (deinterlace) z automatyczną ochroną 4K UHD
    private static volatile String deinterlaceMode = "off"; // "off", "yadif2x", "linear", "bob"
    private static volatile boolean streamDeintPipeline = false;
    private static volatile String currentStreamDeintMode = "off";
    private static final Set<String> uhdStreamKeys = Collections.synchronizedSet(new HashSet<String>());

    // Synchronizacja odświeżania ekranu (Auto 50/60 Hz + Surface.setFrameRate na Android 11+)
    private static volatile boolean autoRefreshRate = true;
    private static volatile int appliedDisplayModeId = 0;
    private static volatile float appliedSurfaceFrameRate = 0f;

    private static volatile String currentUrl = "";
    private static volatile String lastStatus = "";
    private static volatile int playbackState = 0; // 0=idle, 1=connecting/buffering, 2=live, -1=error
    private static volatile int playbackGen = 0;
    private static volatile boolean active = false;
    private static volatile boolean inFullscreen = false;
    private static volatile int volume = 100;

    private static final Handler uiHandler = new Handler(Looper.getMainLooper());
    private static final Runnable hideInfobarRunnable = new Runnable() {
        @Override
        public void run() {
            if (infobar != null) {
                infobar.setVisibility(View.GONE);
            }
            uiHandler.removeCallbacks(infobarTickRunnable);
        }
    };
    private static final Runnable hideTopPillRunnable = new Runnable() {
        @Override
        public void run() {
            if (topPill != null) {
                topPill.setVisibility(View.GONE);
            }
        }
    };
    private static final Runnable infobarTickRunnable = new Runnable() {
        @Override
        public void run() {
            if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                refreshDynamicInfobarUi();
                uiHandler.postDelayed(this, 500L);
            }
        }
    };
    private static final Runnable hideQuickZapRunnable = new Runnable() {
        @Override
        public void run() {
            if (quickZapBar != null) {
                quickZapBar.setVisibility(View.GONE);
            }
        }
    };
    private static final Runnable vlcBitratePollRunnable = new Runnable() {
        @Override
        public void run() {
            if (active && !currentStreamNfs && mediaPlayer != null) {
                pollVlcStatsNow();
                uiHandler.postDelayed(this, BITRATE_BUCKET_MS);
            }
        }
    };
    private static final Runnable hudTickRunnable = new Runnable() {
        @Override
        public void run() {
            if (active && inFullscreen) {
                float mbps = sampleBitrateForGraph();
                if (topHudGraph != null) {
                    topHudGraph.pushSample(mbps);
                }
                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                    refreshTopHudUi();
                }
                uiHandler.postDelayed(this, 1000L);
            }
        }
    };

    private static final IVLCVout.OnNewVideoLayoutListener videoLayoutListener =
            new IVLCVout.OnNewVideoLayoutListener() {
                @Override
                public void onNewVideoLayout(IVLCVout vlcVout, int width, int height,
                                             int visibleWidth, int visibleHeight, int sarNum, int sarDen) {
                    int w = visibleWidth > 0 ? visibleWidth : width;
                    int h = normalizeHeight(visibleHeight > 0 ? visibleHeight : height);
                    if (w > 0 && h > 0) {
                        lastLayoutW = w;
                        lastLayoutH = h;
                        lastVideoW = w;
                        lastVideoH = h;
                        if (sarNum > 0 && sarDen > 0) {
                            lastSarNum = sarNum;
                            lastSarDen = sarDen;
                        }
                        final boolean isUhd = (h >= 2000 || w >= 3600);
                        final String uSnap = currentUrl;
                        final int genSnap = playbackGen;
                        if (isUhd && uSnap != null && !uSnap.isEmpty()) {
                            uhdStreamKeys.add(redactUrl(uSnap));
                        }
                        uiHandler.post(new Runnable() {
                            @Override
                            public void run() {
                                if (isUhd && streamDeintPipeline && active && inFullscreen
                                        && genSnap == playbackGen && uSnap != null && uSnap.equals(currentUrl)) {
                                    Log.i(TAG, "4K UHD detected (" + lastVideoW + "x" + lastVideoH
                                            + ") — switching to full HW direct rendering");
                                    playWithOptions(uSnap, 0.0, 0.0, 1.0, 1.0, true, false);
                                    showTopPillUi("4K UHD: pełny tryb HW (bez deinterlace)", 3000);
                                    return;
                                }
                                if (active && inFullscreen) {
                                    applyRefreshRateSyncUi(getActivity());
                                }
                                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                                    refreshDynamicInfobarUi();
                                }
                                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                                    refreshTopHudUi();
                                }
                            }
                        });
                    }
                }
            };

    private static MediaPlayer.EventListener createEventListener(final int gen) {
        return new MediaPlayer.EventListener() {
            @Override
            public void onEvent(MediaPlayer.Event event) {
                if (event == null || gen != playbackGen) {
                    return;
                }
                switch (event.type) {
                    case MediaPlayer.Event.Opening:
                        playbackState = 1;
                        lastStatus = "VLC: Łączenie ze strumieniem...";
                        break;
                    case MediaPlayer.Event.Buffering:
                        int pct = (int) event.getBuffering();
                        lastBufferingPct = Math.max(0, Math.min(100, pct));
                        if (pct >= 100) {
                            playbackState = 2;
                            if (firstPlayingElapsedMs <= 0L) {
                                firstPlayingElapsedMs = SystemClock.elapsedRealtime();
                            }
                            lastStatus = "VLC: LIVE";
                        } else {
                            if (playbackState != 2) playbackState = 1;
                            lastStatus = "VLC: Buforowanie " + pct + "%";
                        }
                        if (pct >= 100 && infobar != null && infobar.getVisibility() == View.VISIBLE) {
                            uiHandler.post(new Runnable() {
                                @Override
                                public void run() {
                                    refreshDynamicInfobarUi();
                                }
                            });
                        }
                        break;
                    case MediaPlayer.Event.Playing:
                    case MediaPlayer.Event.Vout:
                    case MediaPlayer.Event.ESAdded:
                    case MediaPlayer.Event.ESSelected:
                        playbackState = 2;
                        pausedState = false;
                        if (firstPlayingElapsedMs <= 0L) {
                            firstPlayingElapsedMs = SystemClock.elapsedRealtime();
                        }
                        lastStatus = vodMode ? ("VLC: " + vodBadge) : "VLC: LIVE";
                        uiHandler.post(new Runnable() {
                            @Override
                            public void run() {
                                if (pendingSeekMs > 0L && mediaPlayer != null) {
                                    final long targetMs = pendingSeekMs;
                                    pendingSeekMs = -1L;
                                    try {
                                        mediaPlayer.setTime(targetMs);
                                        lastPosMs = targetMs;
                                    } catch (Throwable ignored) {
                                    }
                                }
                                if (active && inFullscreen) {
                                    applyRefreshRateSyncUi(getActivity());
                                    syncTopHudVisibilityUi();
                                }
                                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                                    refreshDynamicInfobarUi();
                                }
                            }
                        });
                        break;
                    case MediaPlayer.Event.Paused:
                        pausedState = true;
                        lastStatus = "VLC: PAUZA";
                        uiHandler.post(new Runnable() {
                            @Override
                            public void run() {
                                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                                    refreshDynamicInfobarUi();
                                }
                            }
                        });
                        break;
                    case MediaPlayer.Event.EncounteredError:
                        playbackState = -1;
                        lastStatus = "VLC BŁĄD: nie można otworzyć strumienia";
                        Log.e(TAG, "VLC EncounteredError for url=" + redactUrl(currentUrl));
                        break;
                    case MediaPlayer.Event.EndReached:
                        playbackState = -1;
                        lastStatus = "VLC: Strumień zakończony";
                        break;
                    default:
                        break;
                }
            }
        };
    }

    private static boolean isHlsStreamUrl(String url) {
        if (url == null || url.isEmpty()) return false;
        return url.toLowerCase(Locale.ROOT).contains(".m3u8");
    }

    private static boolean isDirectEnigmaDvbUrl(String url) {
        if (url == null || url.isEmpty()) return false;
        String low = url.toLowerCase(Locale.ROOT);
        if (low.startsWith("e2nfs://") || low.contains(".m3u8")
                || low.contains("/stream?ref=") || low.contains("/stream/")
                || low.contains("/file?file=")) {
            return false;
        }
        try {
            Uri uri = Uri.parse(url);
            String path = uri.getPath();
            if (path != null) {
                return path.startsWith("/1:0:") || path.startsWith("/1:1:");
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    // Usuwa "user:haslo@" z adresu przed zapisaniem go do logcat
    private static String redactUrl(String url) {
        if (url == null) {
            return "";
        }
        return url.replaceFirst("//[^/@]*@", "//***@");
    }

    public static String getStatus() {
        return lastStatus == null ? "" : lastStatus;
    }

    public static int getPlaybackState() {
        return playbackState;
    }

    public static int getPlaybackGen() {
        return playbackGen;
    }

    public static String getStreamPmtInfo() {
        return "";
    }

    public static boolean isActive() {
        return active;
    }

    public static boolean isTrackMenuOpen() {
        return trackMenuOpen;
    }

    public static void setDeinterlaceMode(final String mode) {
        if ("yadif2x".equals(mode) || "linear".equals(mode) || "bob".equals(mode)) {
            deinterlaceMode = mode;
        } else {
            deinterlaceMode = "off";
        }
        Log.i(TAG, "setDeinterlaceMode: " + deinterlaceMode);
    }

    public static String getDeinterlaceMode() {
        return deinterlaceMode;
    }

    public static void setAutoRefreshRate(final boolean enabled) {
        setAfrMode(enabled ? "auto" : "off");
    }

    private static String fmtHmsMs(long ms) {
        long s = Math.max(0L, ms / 1000L);
        long h = s / 3600L;
        long m = (s % 3600L) / 60L;
        long r = s % 60L;
        if (h > 0L) {
            return String.format(Locale.ROOT, "%d:%02d:%02d", h, m, r);
        }
        return String.format(Locale.ROOT, "%02d:%02d", m, r);
    }

    private static int getEffectiveHudLevel() {
        if (hudUserLevel >= 0 && hudUserLevel <= 2) {
            return hudUserLevel;
        }
        return skinHudLevel;
    }

    private static boolean shouldShowTopHud() {
        return getEffectiveHudLevel() > 0;
    }

    public static int getHudLevel() {
        return getEffectiveHudLevel();
    }

    public static void setHudLevel(final int level) {
        final int clamped = Math.max(0, Math.min(2, level));
        hudUserLevel = clamped;
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    syncTopHudVisibilityUi();
                }
            });
        }
    }

    public static int toggleHudMode(final int targetLevel) {
        final int target = (targetLevel == 1 || targetLevel == 2) ? targetLevel : skinHudPreferredLevel;
        final int cur = getEffectiveHudLevel();
        final int next = (cur == target) ? 0 : target;
        hudUserLevel = next;
        final String label = (next == 0) ? "HUD: WYŁĄCZONY"
                : (next == 1 ? "Mini HUD: WŁĄCZONY" : "Pełny HUD: WŁĄCZONY");
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    syncTopHudVisibilityUi();
                    showTopPillUi(label, 1800);
                }
            });
        }
        return next;
    }

    public static int cycleHudMode() {
        return toggleHudMode(0);
    }

    public static void updateSignalInfo(final int snrPct, final String snrDb,
                                        final int agcPct, final int ber, final String tunerInfo) {
        updateSignalInfo(snrPct, snrDb, agcPct, ber, tunerInfo, "", "");
    }

    public static void updateSignalInfo(final int snrPct, final String snrDb,
                                        final int agcPct, final int ber, final String tunerInfo,
                                        final String channelTechInfo, final String caInfo) {
        sigSnrPct = snrPct;
        sigSnrDb = (snrDb != null) ? snrDb.trim() : "";
        sigAgcPct = agcPct;
        sigBer = ber;
        sigTunerInfo = (tunerInfo != null) ? tunerInfo.trim() : "";
        sigChannelTech = (channelTechInfo != null) ? channelTechInfo.trim() : "";
        sigCaInfo = (caInfo != null) ? caInfo.trim() : "";
        sigHasData = (snrPct >= 0 || !sigSnrDb.isEmpty() || agcPct >= 0
                || !sigTunerInfo.isEmpty() || !sigChannelTech.isEmpty() || !sigCaInfo.isEmpty());
        final Activity activity = getActivity();
        if (activity != null && topHudBar != null && topHudBar.getVisibility() == View.VISIBLE && getEffectiveHudLevel() == 2) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    refreshTopHudUi();
                }
            });
        }
    }

    public static void clearSignalInfo() {
        sigSnrPct = -1;
        sigSnrDb = "";
        sigAgcPct = -1;
        sigBer = -1;
        sigTunerInfo = "";
        sigChannelTech = "";
        sigCaInfo = "";
        sigHasData = false;
    }

    public static void updateDecoderPing(final String primaryIp, final int primaryMs,
                                         final String backupIp, final int backupMs) {
        updateDecoderPing(primaryIp, primaryMs, backupIp, backupMs, pingNasIp, pingNasMs);
    }

    public static void updateDecoderPing(final String primaryIp, final int primaryMs,
                                         final String backupIp, final int backupMs,
                                         final String nasIp, final int nasMs) {
        pingPrimaryIp = (primaryIp != null) ? primaryIp.trim() : "";
        pingPrimaryMs = primaryMs;
        pingBackupIp = (backupIp != null) ? backupIp.trim() : "";
        pingBackupMs = backupMs;
        pingNasIp = (nasIp != null) ? nasIp.trim() : "";
        pingNasMs = nasMs;
        final Activity activity = getActivity();
        if (activity != null && topHudBar != null && topHudBar.getVisibility() == View.VISIBLE && getEffectiveHudLevel() == 2) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    refreshTopHudUi();
                }
            });
        }
    }

    public static void clearDecoderPing() {
        pingPrimaryIp = "";
        pingPrimaryMs = -2;
        pingBackupIp = "";
        pingBackupMs = -2;
        pingNasIp = "";
        pingNasMs = -2;
    }

    private static void appendDecoderPingSpan(SpannableStringBuilder ssb, String label, String ip, int ms) {
        if (ip == null || ip.isEmpty()) return;
        String suffix;
        int col;
        if (ms >= 0) {
            suffix = ms + " ms";
            col = (ms < 30) ? colLiveDot : (ms <= 120 ? colWarning : colError);
        } else if (ms == -1) {
            suffix = "OFFLINE";
            col = colError;
        } else {
            suffix = "...";
            col = colTextMuted;
        }
        int start = ssb.length();
        ssb.append("● ").append(label).append(": ").append(ip).append(" (").append(suffix).append(")");
        ssb.setSpan(new ForegroundColorSpan(col), start, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private static void appendAllDecoderPings(SpannableStringBuilder ssb) {
        String pIp = pingPrimaryIp;
        String bIp = pingBackupIp;
        String nIp = pingNasIp;
        if ((pIp == null || pIp.isEmpty()) && (bIp == null || bIp.isEmpty()) && (nIp == null || nIp.isEmpty())) {
            return;
        }
        ssb.append("   |   ");
        boolean added = false;
        if (pIp != null && !pIp.isEmpty()) {
            appendDecoderPingSpan(ssb, "PODST", pIp, pingPrimaryMs);
            added = true;
        }
        if (bIp != null && !bIp.isEmpty()) {
            if (added) {
                ssb.append("  •  ");
            }
            appendDecoderPingSpan(ssb, "ZAPAS", bIp, pingBackupMs);
            added = true;
        }
        if (nIp != null && !nIp.isEmpty()) {
            if (added) {
                ssb.append("  •  ");
            }
            appendDecoderPingSpan(ssb, "NAS", nIp, pingNasMs);
        }
    }

    private static void buildTopHudUi(Activity a, FrameLayout content) {
        topHudBar = new LinearLayout(a);
        topHudBar.setOrientation(LinearLayout.VERTICAL);
        topHudBar.setBackground(makeRoundedBg(
                colHudBg,
                colInfobarBorder,
                Math.max(1, dp(a, 1.0f)),
                dp(a, Math.min(12f, skinRadiusDp))
        ));
        topHudBar.setPadding(dp(a, 16), dp(a, 6), dp(a, 16), dp(a, 6));
        topHudBar.setVisibility(View.GONE);

        topHudAccentBar = new View(a);
        topHudAccentBar.setBackgroundColor(colAccent);
        topHudAccentBar.setVisibility(View.GONE);
        LinearLayout.LayoutParams thaLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Math.max(2, dp(a, 2.5f)));
        thaLp.bottomMargin = dp(a, 4);
        topHudBar.addView(topHudAccentBar, thaLp);

        topHudText = makeTv(a, 12.0f, colTextPrimary, true);
        topHudText.setText("HUD: analiza strumienia...");
        topHudBar.addView(topHudText, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        topHudHealthText = makeTv(a, 10.8f, colTextSecondary, true);
        topHudHealthText.setSingleLine(false);
        topHudHealthText.setMaxLines(2);
        topHudHealthText.setVisibility(View.GONE);
        LinearLayout.LayoutParams hlLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hlLp.topMargin = dp(a, 2);
        topHudBar.addView(topHudHealthText, hlLp);

        topHudSignalText = makeTv(a, 10.6f, colLiveDot, true);
        topHudSignalText.setSingleLine(false);
        topHudSignalText.setMaxLines(2);
        topHudSignalText.setVisibility(View.GONE);
        LinearLayout.LayoutParams sgLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        sgLp.topMargin = dp(a, 2);
        topHudBar.addView(topHudSignalText, sgLp);

        topHudGraph = new BitrateGraphView(a);
        topHudGraph.setVisibility(View.GONE);
        LinearLayout.LayoutParams grLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 66));
        grLp.topMargin = dp(a, 4);
        topHudBar.addView(topHudGraph, grLp);

        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        boolean isModern = "modern".equals(skinInfobarStyle);
        int hudSideMargin = dp(a, (isModern ? 36f : 28f) + skinOverscanXDp);
        lp.leftMargin = hudSideMargin;
        lp.rightMargin = hudSideMargin;
        lp.topMargin = dp(a, 12f + skinOverscanYDp);
        content.addView(topHudBar, lp);

        buildQuickZapUi(a, content);
    }

    private static void buildQuickZapUi(Activity a, FrameLayout content) {
        quickZapBar = new LinearLayout(a);
        quickZapBar.setOrientation(LinearLayout.HORIZONTAL);
        quickZapBar.setGravity(Gravity.CENTER_VERTICAL);
        quickZapBar.setBackground(makeRoundedBg(
                colInfobarBg,
                colInfobarBorder,
                Math.max(1, dp(a, 1.2f)),
                dp(a, Math.max(8f, skinRadiusDp))
        ));
        quickZapBar.setPadding(dp(a, 14), dp(a, 9), dp(a, 16), dp(a, 9));
        quickZapBar.setVisibility(View.GONE);

        qzPiconWrap = new FrameLayout(a);
        qzPiconWrap.setBackground(makeRoundedBg(
                Color.argb(180, 14, 20, 32), Color.argb(110, 90, 115, 140), 1, 0f));
        qzPiconWrap.setPadding(dp(a, 4), dp(a, 3), dp(a, 4), dp(a, 3));
        qzPicon = new ImageView(a);
        qzPicon.setScaleType(ImageView.ScaleType.FIT_CENTER);
        qzPiconWrap.addView(qzPicon, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        LinearLayout.LayoutParams qplp = new LinearLayout.LayoutParams(dp(a, 74), dp(a, 44));
        qplp.rightMargin = dp(a, 12);
        quickZapBar.addView(qzPiconWrap, qplp);

        LinearLayout qCol = new LinearLayout(a);
        qCol.setOrientation(LinearLayout.VERTICAL);

        LinearLayout qTop = new LinearLayout(a);
        qTop.setOrientation(LinearLayout.HORIZONTAL);
        qTop.setGravity(Gravity.CENTER_VERTICAL);
        qzChannel = makeTv(a, 16.5f, colAccent, true);
        qTop.addView(qzChannel, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        qzRem = makeTv(a, 12.0f, colTextSecondary, true);
        qzRem.setGravity(Gravity.END);
        LinearLayout.LayoutParams qrLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        qrLp.leftMargin = dp(a, 10);
        qTop.addView(qzRem, qrLp);
        qCol.addView(qTop, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        qzNowTitle = makeTv(a, 13.5f, colTextPrimary, false);
        LinearLayout.LayoutParams qnLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        qnLp.topMargin = dp(a, 2);
        qCol.addView(qzNowTitle, qnLp);

        LinearLayout qProg = new LinearLayout(a);
        qProg.setOrientation(LinearLayout.HORIZONTAL);
        qProg.setWeightSum(1000f);
        qProg.setBackground(makeRoundedBg(Color.argb(170, 28, 36, 48), 0, 0, dp(a, 2)));
        qzProgFill = new View(a);
        GradientDrawable qGrad = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{Color.rgb(42, 148, 255), Color.rgb(48, 224, 210), Color.rgb(104, 232, 118)}
        );
        qGrad.setCornerRadius(dp(a, 2));
        qzProgFill.setBackground(qGrad);
        qzProgEmpty = new View(a);
        qzProgEmpty.setBackgroundColor(Color.TRANSPARENT);
        qProg.addView(qzProgFill, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
        qProg.addView(qzProgEmpty, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
        LinearLayout.LayoutParams qprLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 4));
        qprLp.topMargin = dp(a, 5);
        qCol.addView(qProg, qprLp);

        quickZapBar.addView(qCol, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        FrameLayout.LayoutParams qzLp = new FrameLayout.LayoutParams(
                dp(a, 540), ViewGroup.LayoutParams.WRAP_CONTENT);
        qzLp.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        qzLp.bottomMargin = dp(a, 22f + skinOverscanYDp);
        content.addView(quickZapBar, qzLp);
    }

    public static void showQuickZapBar(final String chTitle, final String nowTitle,
                                       final long nowBeginSec, final long nowDurSec,
                                       final String piconPath, final int durationMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (quickZapBar == null) return;
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    qzChannel.setText(chTitle == null ? "" : chTitle);
                    qzNowTitle.setText((nowTitle == null || nowTitle.isEmpty()) ? "Brak danych EPG" : nowTitle);

                    long nowSec = System.currentTimeMillis() / 1000L;
                    if (nowBeginSec > 0L && nowDurSec > 0L) {
                        long elapsed = Math.max(0L, nowSec - nowBeginSec);
                        long remSec = Math.max(0L, (nowBeginSec + nowDurSec) - nowSec);
                        int remMin = (int) ((remSec + 59L) / 60L);
                        float frac = Math.max(0f, Math.min(1f, (float) elapsed / (float) nowDurSec));
                        float wFill = frac * 1000f;
                        qzProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                        qzProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                        qzRem.setText("+" + remMin + " min");
                    } else {
                        qzProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                        qzProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                        qzRem.setText("");
                    }

                    if (badgePicon && piconPath != null && !piconPath.isEmpty()) {
                        if (!piconPath.equals(qzLoadedPiconPath) || qzPiconWrap.getVisibility() != View.VISIBLE) {
                            File pf = new File(piconPath);
                            Bitmap bmp = (pf.exists() && pf.isFile()) ? BitmapFactory.decodeFile(piconPath) : null;
                            if (bmp != null) {
                                qzLoadedPiconPath = piconPath;
                                qzPicon.setImageBitmap(bmp);
                                qzPiconWrap.setVisibility(View.VISIBLE);
                            } else {
                                qzPiconWrap.setVisibility(View.GONE);
                            }
                        }
                    } else {
                        qzLoadedPiconPath = "";
                        qzPiconWrap.setVisibility(View.GONE);
                    }

                    quickZapBar.setVisibility(View.VISIBLE);
                    quickZapBar.bringToFront();
                    uiHandler.removeCallbacks(hideQuickZapRunnable);
                    uiHandler.postDelayed(hideQuickZapRunnable, durationMs > 0 ? (long) durationMs : 2800L);
                } catch (Throwable t) {
                    Log.w(TAG, "showQuickZapBar failed", t);
                }
            }
        });
    }

    public static void hideQuickZapBar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideQuickZapRunnable);
                if (quickZapBar != null) {
                    quickZapBar.setVisibility(View.GONE);
                }
            }
        });
    }

    private static float resolveInfobarMarginXDp() {
        if (skinIbMarginXDp >= 0f) return skinIbMarginXDp;
        if ("glass".equals(skinInfobarStyle)) return 22f;
        if ("metrix".equals(skinInfobarStyle)) return 18f;
        if ("zzpicon".equals(skinInfobarStyle)) return 22f;
        if ("bigpicon".equals(skinInfobarStyle)) return 22f;
        if ("modern".equals(skinInfobarStyle)) return 36f;
        return 28f;
    }

    private static float resolveInfobarMarginBottomDp() {
        if (skinIbMarginBottomDp >= 0f) return skinIbMarginBottomDp;
        if ("glass".equals(skinInfobarStyle)) return 16f;
        if ("metrix".equals(skinInfobarStyle)) return 14f;
        if ("modern".equals(skinInfobarStyle)) return 24f;
        return 18f;
    }

    private static float resolveInfobarRadiusDp() {
        if (skinIbRadiusDp >= 0f) return skinIbRadiusDp;
        if ("glass".equals(skinInfobarStyle)) return 5.0f;
        if ("metrix".equals(skinInfobarStyle)) return 2f;
        if ("compact".equals(skinInfobarStyle)) return 6f;
        return Math.max(2f, skinRadiusDp);
    }

    private static void updateTopHudLayoutUi(Activity a, int lvl) {
        if (a == null || topHudBar == null) return;
        int mx = dp(a, resolveInfobarMarginXDp() + skinOverscanXDp);
        int mt = dp(a, ("metrix".equals(skinInfobarStyle) ? 10f : 12f) + skinOverscanYDp);
        FrameLayout.LayoutParams hlp = (FrameLayout.LayoutParams) topHudBar.getLayoutParams();
        if (hlp != null) {
            int desiredW = (lvl == 2)
                    ? ViewGroup.LayoutParams.MATCH_PARENT
                    : ViewGroup.LayoutParams.WRAP_CONTENT;
            if (hlp.width != desiredW || hlp.leftMargin != mx || hlp.rightMargin != mx || hlp.topMargin != mt) {
                hlp.width = desiredW;
                hlp.leftMargin = mx;
                hlp.rightMargin = mx;
                hlp.topMargin = mt;
                topHudBar.setLayoutParams(hlp);
            }
        }
        if (topHudText != null) {
            ViewGroup.LayoutParams tlp = topHudText.getLayoutParams();
            int desiredTw = (lvl == 2)
                    ? ViewGroup.LayoutParams.MATCH_PARENT
                    : ViewGroup.LayoutParams.WRAP_CONTENT;
            if (tlp != null && tlp.width != desiredTw) {
                tlp.width = desiredTw;
                topHudText.setLayoutParams(tlp);
            }
        }
    }

    private static void refreshTopHudUi() {
        if (topHudText == null || topHudBar == null) return;
        int lvl = getEffectiveHudLevel();
        if (lvl <= 0) {
            topHudBar.setVisibility(View.GONE);
            return;
        }
        updateTopHudLayoutUi(getActivity(), lvl);
        String clockPrefix = "";
        if (badgeClock) {
            Calendar cal = Calendar.getInstance();
            clockPrefix = String.format(Locale.ROOT, "%02d:%02d  |  ",
                    cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE));
        }

        if (lvl == 1) {
            topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.0f * skinFontScale);
            topHudText.setText(clockPrefix + buildMiniHudLine());
            if (topHudHealthText != null) topHudHealthText.setVisibility(View.GONE);
            if (topHudSignalText != null) topHudSignalText.setVisibility(View.GONE);
            if (topHudGraph != null) topHudGraph.setVisibility(View.GONE);
            return;
        }

        topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.8f * skinFontScale);
        topHudText.setText(clockPrefix + buildStreamDiagnostics());
        if (topHudHealthText != null) {
            topHudHealthText.setText(buildStreamHealthLine());
            topHudHealthText.setVisibility(View.VISIBLE);
        }
        if (topHudSignalText != null) {
            if (badgeSignal && !vodMode && sigHasData) {
                SpannableStringBuilder ssb = new SpannableStringBuilder();
                boolean hasSigMetrics = (sigSnrPct >= 0 || !sigSnrDb.isEmpty() || sigAgcPct >= 0);
                int sigCol = (sigSnrPct >= 70 || (sigSnrPct < 0 && hasSigMetrics))
                        ? colLiveDot
                        : (sigSnrPct >= 45 ? colWarning : colError);

                int prefixStart = ssb.length();
                ssb.append("SAT: ");
                if (hasSigMetrics) {
                    boolean firstMetric = true;
                    if (!sigSnrDb.isEmpty() && sigSnrPct >= 0) {
                        ssb.append("SNR ").append(sigSnrDb).append(" (").append(String.valueOf(sigSnrPct)).append("%)");
                        firstMetric = false;
                    } else if (!sigSnrDb.isEmpty()) {
                        ssb.append("SNR ").append(sigSnrDb);
                        firstMetric = false;
                    } else if (sigSnrPct >= 0) {
                        ssb.append("SNR ").append(String.valueOf(sigSnrPct)).append("%");
                        firstMetric = false;
                    }
                    if (sigAgcPct >= 0) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append("AGC ").append(String.valueOf(sigAgcPct)).append("%");
                        firstMetric = false;
                    }
                    if (sigBer >= 0) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append("BER ").append(String.valueOf(sigBer));
                        firstMetric = false;
                    }
                    if (!sigTunerInfo.isEmpty()) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append(sigTunerInfo);
                    }
                    ssb.setSpan(new ForegroundColorSpan(sigCol), prefixStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                } else {
                    ssb.setSpan(new ForegroundColorSpan(colAccent), prefixStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    if (!sigTunerInfo.isEmpty()) {
                        int stStart = ssb.length();
                        ssb.append(sigTunerInfo);
                        ssb.setSpan(new ForegroundColorSpan(colWarning), stStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                }

                boolean hasLeftPart = hasSigMetrics || !sigTunerInfo.isEmpty();
                if (!sigChannelTech.isEmpty()) {
                    if (hasLeftPart) {
                        int sepStart = ssb.length();
                        ssb.append(" • ");
                        ssb.setSpan(new ForegroundColorSpan(colTextMuted), sepStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                    int techStart = ssb.length();
                    ssb.append(sigChannelTech);
                    ssb.setSpan(new ForegroundColorSpan(colTextPrimary), techStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                if (!sigCaInfo.isEmpty()) {
                    if (hasLeftPart || !sigChannelTech.isEmpty()) {
                        ssb.append("  ");
                    }
                    int caStart = ssb.length();
                    ssb.append(sigCaInfo);
                    int caCol = sigCaInfo.contains("FTA") ? colAccentSec : colAccent;
                    ssb.setSpan(new ForegroundColorSpan(caCol), caStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                topHudSignalText.setText(ssb);
                topHudSignalText.setTextColor(colTextSecondary);
                topHudSignalText.setVisibility(View.VISIBLE);
            } else {
                topHudSignalText.setVisibility(View.GONE);
            }
        }
        if (topHudGraph != null) {
            topHudGraph.setVisibility(badgeGraph ? View.VISIBLE : View.GONE);
        }
    }

    private static void syncTopHudVisibilityUi() {
        if (topHudBar == null) return;
        uiHandler.removeCallbacks(hudTickRunnable);
        if (active && inFullscreen) {
            if (getEffectiveHudLevel() > 0) {
                refreshTopHudUi();
                topHudBar.setVisibility(View.VISIBLE);
                topHudBar.bringToFront();
            } else {
                topHudBar.setVisibility(View.GONE);
            }
            uiHandler.postDelayed(hudTickRunnable, 1000L);
        } else {
            topHudBar.setVisibility(View.GONE);
        }
    }

    private static double snapStandardFps(double rawFps) {
        if (rawFps <= 1.0 || rawFps >= 240.0) return 0.0;
        if (rawFps >= 23.85 && rawFps < 23.988) return 23.976;
        if (rawFps >= 23.988 && rawFps <= 24.30) return 24.0;
        if (rawFps >= 24.35 && rawFps <= 25.65) return 25.0;
        if (rawFps >= 29.80 && rawFps < 29.985) return 29.97;
        if (rawFps >= 29.985 && rawFps <= 30.55) return 30.0;
        if (rawFps >= 48.80 && rawFps <= 51.20) return 50.0;
        if (rawFps >= 59.50 && rawFps < 59.97) return 59.94;
        if (rawFps >= 59.97 && rawFps <= 61.20) return 60.0;
        return rawFps;
    }

    private static void resetVlcFpsMeter() {
        lastVideoFps = 0.0;
        measuredVideoFps = 0.0;
        firstPlayingElapsedMs = 0L;
        lastVlcFrameCount = -1L;
        lastVlcFrameMs = 0L;
        vlcFpsRingCount = 0;
        vlcFpsRingPos = 0;
    }

    private static void sampleVlcFpsFromStats(Object st) {
        if (st == null || playbackState != 2 || pausedState) return;
        long nowMs = SystemClock.elapsedRealtime();
        if (firstPlayingElapsedMs <= 0L) {
            firstPlayingElapsedMs = nowMs;
            return;
        }
        if ((nowMs - firstPlayingElapsedMs) < 1500L) return;
        int disp = readIntField(st, "displayedPictures");
        int lost = readIntField(st, "lostPictures");
        int dec = readIntField(st, "decodedVideo");
        long totalFrames = (disp > 0) ? ((long) disp + (long) Math.max(0, lost)) : (dec > 0 ? (long) dec : -1L);
        if (totalFrames <= 0L) return;
        if (lastVlcFrameCount < 0L || totalFrames < lastVlcFrameCount) {
            lastVlcFrameCount = totalFrames;
            lastVlcFrameMs = nowMs;
            return;
        }
        long dtMs = nowMs - lastVlcFrameMs;
        if (dtMs >= 1500L) {
            long dFrames = totalFrames - lastVlcFrameCount;
            lastVlcFrameCount = totalFrames;
            lastVlcFrameMs = nowMs;
            if (dFrames >= 10L) {
                double est = ((double) dFrames * 1000.0) / (double) dtMs;
                if (est >= 12.0 && est <= 125.0) {
                    vlcFpsRing[vlcFpsRingPos] = est;
                    vlcFpsRingPos = (vlcFpsRingPos + 1) % VLC_FPS_RING_SIZE;
                    if (vlcFpsRingCount < VLC_FPS_RING_SIZE) vlcFpsRingCount++;
                    double[] copy = new double[vlcFpsRingCount];
                    System.arraycopy(vlcFpsRing, 0, copy, 0, vlcFpsRingCount);
                    Arrays.sort(copy);
                    double med = (vlcFpsRingCount % 2 == 1)
                            ? copy[vlcFpsRingCount / 2]
                            : (copy[(vlcFpsRingCount / 2) - 1] + copy[vlcFpsRingCount / 2]) * 0.5;
                    double snapped = snapStandardFps(med);
                    if (snapped > 1.0) {
                        measuredVideoFps = snapped;
                    }
                }
            }
        }
    }

    private static double getDetectedVideoFps() {
        if (lastVideoFps > 1.0 && lastVideoFps < 240.0) return lastVideoFps;
        if (measuredVideoFps > 1.0 && measuredVideoFps < 240.0) return measuredVideoFps;
        return 0.0;
    }

    private static void resetBitrateMeter(boolean burstMode, boolean nfsMode) {
        synchronized (bitrateLock) {
            for (int i = 0; i < BITRATE_BUCKETS; i++) {
                brBucketBytes[i] = 0L;
                brBucketSlot[i] = -1L;
            }
            streamStartElapsedMs = 0L;
            currentStreamBurst = burstMode;
            currentStreamNfs = nfsMode;
            seenAnyBytes = false;
            prevStatReadBytesU32 = -1L;
            prevStatDemuxBytesU32 = -1L;
        }
        lastBitrateMbps = 0f;
    }

    private static void recordNetworkBytes(long bytes) {
        if (bytes <= 0L) return;
        long nowMs = SystemClock.elapsedRealtime();
        long slot = nowMs / BITRATE_BUCKET_MS;
        int idx = (int) (slot % BITRATE_BUCKETS);
        synchronized (bitrateLock) {
            if (streamStartElapsedMs <= 0L) {
                streamStartElapsedMs = nowMs;
            }
            if (brBucketSlot[idx] != slot) {
                brBucketSlot[idx] = slot;
                brBucketBytes[idx] = 0L;
            }
            brBucketBytes[idx] += bytes;
            seenAnyBytes = true;
        }
    }

    static void recordBridgeBytes(int bytes) {
        if (bytes > 0 && currentStreamNfs) {
            recordNetworkBytes((long) bytes);
        }
    }

    private static void ensureStatsReflection(Object st) {
        if (st == null) return;
        Class<?> cls = st.getClass();
        if (cls == cachedStatsClass) return;
        try { fStatReadBytes = cls.getField("readBytes"); } catch (Throwable ignored) { fStatReadBytes = null; }
        try { fStatDemuxReadBytes = cls.getField("demuxReadBytes"); } catch (Throwable ignored) { fStatDemuxReadBytes = null; }
        try { fStatInputBitrate = cls.getField("inputBitrate"); } catch (Throwable ignored) { fStatInputBitrate = null; }
        try { fStatDemuxBitrate = cls.getField("demuxBitrate"); } catch (Throwable ignored) { fStatDemuxBitrate = null; }
        try { fStatLostPictures = cls.getField("lostPictures"); } catch (Throwable ignored) { fStatLostPictures = null; }
        cachedStatsClass = cls;
    }

    private static Object fetchVlcStatsObj(IMedia m) {
        if (m == null) return null;
        try {
            Method gm = cachedGetStatsMethod;
            if (gm == null || !gm.getDeclaringClass().isAssignableFrom(m.getClass())) {
                gm = m.getClass().getMethod("getStats");
                cachedGetStatsMethod = gm;
            }
            return gm.invoke(m);
        } catch (Throwable ignored) {
            return null;
        }
    }

    private static long computeU32Delta(long curU32, long prevU32) {
        if (prevU32 < 0L) {
            return (curU32 > 0L && curU32 <= 64L * 1024L * 1024L) ? curU32 : 0L;
        }
        if (curU32 == prevU32) {
            return 0L;
        }
        if (curU32 > prevU32) {
            long d = curU32 - prevU32;
            return (d <= 128L * 1024L * 1024L) ? d : 0L;
        }
        // Zabezpieczenie przed zawinięciem 32-bitowego licznika (po 4 GiB) oraz resetem po rekonekcie
        if (prevU32 >= 0xF0000000L && curU32 < 0x10000000L) {
            long d = (0x100000000L - prevU32) + curU32;
            return (d <= 128L * 1024L * 1024L) ? d : 0L;
        }
        return (curU32 <= 64L * 1024L * 1024L) ? curU32 : 0L;
    }

    private static void ingestVlcStats(Object st) {
        if (st == null) return;
        ensureStatsReflection(st);
        try {
            if (fStatLostPictures != null) {
                int lost = fStatLostPictures.getInt(st);
                if (lost >= 0) lastVlcLostPics = lost;
            }
        } catch (Throwable ignored) {
        }
        if (!currentStreamNfs) {
            long delta = 0L;
            synchronized (bitrateLock) {
                boolean hasRead = false;
                long curReadU32 = 0L;
                if (fStatReadBytes != null) {
                    try {
                        curReadU32 = ((long) fStatReadBytes.getInt(st)) & 0xFFFFFFFFL;
                        hasRead = true;
                    } catch (Throwable ignored) {
                    }
                }
                if (hasRead && (curReadU32 > 0L || prevStatReadBytesU32 >= 0L)) {
                    delta = computeU32Delta(curReadU32, prevStatReadBytesU32);
                    prevStatReadBytesU32 = curReadU32;
                } else if (fStatDemuxReadBytes != null) {
                    try {
                        long curDemuxU32 = ((long) fStatDemuxReadBytes.getInt(st)) & 0xFFFFFFFFL;
                        if (curDemuxU32 > 0L || prevStatDemuxBytesU32 >= 0L) {
                            delta = computeU32Delta(curDemuxU32, prevStatDemuxBytesU32);
                            prevStatDemuxBytesU32 = curDemuxU32;
                        }
                    } catch (Throwable ignored) {
                    }
                }
            }
            if (delta > 0L) {
                recordNetworkBytes(delta);
            }
        }
    }

    private static Object pollVlcStatsNow() {
        if (mediaPlayer == null || !active) return null;
        IMedia m = null;
        try {
            m = mediaPlayer.getMedia();
            Object st = fetchVlcStatsObj(m);
            if (st != null) {
                ingestVlcStats(st);
            }
            return st;
        } catch (Throwable ignored) {
            return null;
        } finally {
            if (m != null) {
                try { m.release(); } catch (Throwable ignored) {}
            }
        }
    }

    private static float sampleMeasuredBitrateMbps(Object fallbackStats) {
        long nowMs = SystemClock.elapsedRealtime();
        long curSlot = nowMs / BITRATE_BUCKET_MS;
        long partialMs = nowMs - (curSlot * BITRATE_BUCKET_MS);
        long totalBytes = 0L;
        long spanMs = 0L;
        boolean hasByteSamples;
        synchronized (bitrateLock) {
            hasByteSamples = seenAnyBytes;
            if (hasByteSamples && streamStartElapsedMs > 0L) {
                long windowSlots = currentStreamBurst ? 24L : 16L;
                long minSlot = curSlot - windowSlots + 1L;
                for (int i = 0; i < BITRATE_BUCKETS; i++) {
                    long s = brBucketSlot[i];
                    if (s >= minSlot && s <= curSlot) {
                        totalBytes += brBucketBytes[i];
                    }
                }
                long coveredMs = (windowSlots - 1L) * BITRATE_BUCKET_MS + partialMs;
                long elapsedSinceStart = Math.max(0L, nowMs - streamStartElapsedMs);
                long minFloor = currentStreamBurst ? 1500L : 750L;
                spanMs = Math.min(coveredMs, Math.max(minFloor, elapsedSinceStart));
            }
        }
        if (hasByteSamples) {
            if (totalBytes <= 0L || spanMs <= 0L) {
                return 0f;
            }
            return (totalBytes * 8.0f) / ((spanMs / 1000.0f) * 1000000.0f);
        }
        if (fallbackStats != null) {
            ensureStatsReflection(fallbackStats);
            float br = 0f;
            try {
                if (fStatDemuxBitrate != null) br = fStatDemuxBitrate.getFloat(fallbackStats);
                if (br <= 0.0001f && fStatInputBitrate != null) br = fStatInputBitrate.getFloat(fallbackStats);
            } catch (Throwable ignored) {
                br = readFloatField(fallbackStats, "demuxBitrate");
                if (br <= 0.0001f) br = readFloatField(fallbackStats, "inputBitrate");
            }
            return (br > 0.0001f) ? (br * 8.0f) : 0.0f;
        }
        return 0f;
    }

    private static float sampleBitrateForGraph() {
        if (mediaPlayer == null || !active) return 0f;
        Object st = pollVlcStatsNow();
        if (st != null) {
            sampleVlcFpsFromStats(st);
        }
        float mbps = sampleMeasuredBitrateMbps(st);
        lastBitrateMbps = mbps;
        return mbps;
    }

    private static String buildMiniHudLine() {
        if (mediaPlayer != null && playbackState == 2 && (lastVideoW <= 0 || lastVCodecBadge.isEmpty())) {
            buildStreamDiagnostics();
        }
        StringBuilder sb = new StringBuilder();
        if (badgeResolution && lastVideoW > 0 && lastVideoH > 0) {
            String q = qualityTag(lastVideoW, lastVideoH);
            sb.append(lastVideoW).append("x").append(lastVideoH);
            if (!q.isEmpty()) sb.append(" ").append(q);
        }
        if (badgeHdr && !lastHdrTag.isEmpty()) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(lastHdrTag);
        }
        if (badgeAtmos && !lastAtmosTag.isEmpty()) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(lastAtmosTag);
        }
        double miniFps = getDetectedVideoFps();
        if (badgeFps && miniFps > 1.0 && miniFps < 240.0) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(Math.round(isConvertingTo50p() ? 50.0 : miniFps)).append(" fps");
        }
        if (badgeHz && currentDisplayHz > 10f) {
            sb.append(" @").append(Math.round(currentDisplayHz)).append("Hz");
        }
        float mbps = sampleMeasuredBitrateMbps(null);
        if (seenAnyBytes) lastBitrateMbps = mbps;
        if (badgeBitrate) {
            if (sb.length() > 0) sb.append("  •  ");
            if (lastBitrateMbps >= 1.0f) {
                sb.append(String.format(Locale.US, "%.1f Mbps", lastBitrateMbps));
            } else if (lastBitrateMbps >= 0.05f) {
                sb.append(String.format(Locale.US, "%.0f kbps", lastBitrateMbps * 1000.0f));
            } else {
                sb.append("0.0 Mbps");
            }
        }
        return sb.length() > 0 ? sb.toString() : (ibSourceTag + "  •  Łączenie...");
    }

    private static CharSequence buildStreamHealthLine() {
        if (seenAnyBytes) {
            lastBitrateMbps = sampleMeasuredBitrateMbps(null);
        }
        SpannableStringBuilder sb = new SpannableStringBuilder("ZDROWIE: ");
        if (lastBitrateMbps >= 1.0f) {
            sb.append(String.format(Locale.US, "%.1f Mbps", lastBitrateMbps));
        } else if (lastBitrateMbps >= 0.05f) {
            sb.append(String.format(Locale.US, "%.0f kbps", lastBitrateMbps * 1000.0f));
        } else {
            sb.append("0.0 Mbps");
        }
        if (badgeDrop) {
            sb.append(" • Drop: ").append(String.valueOf(lastVlcLostPics));
        }
        if (badgeBuffer) {
            int estBufMs = Math.round(lastCacheMs * (Math.max(0, Math.min(100, lastBufferingPct)) / 100.0f));
            sb.append(" • Bufor: ").append(String.valueOf(estBufMs)).append(" ms");
        }
        String decMode = isConvertingTo50p()
                ? ("SW+50p(" + deinterlaceShortTag() + ")")
                : (streamDeintPipeline ? "SW (VLC)" : "HW (VLC)");
        sb.append(" • ").append(decMode);
        sb.append(" • ").append(ibSourceTag);
        appendAllDecoderPings(sb);
        return sb;
    }

    private static TextView makeMetrixChip(Activity a, LinearLayout parent, String initText) {
        TextView tv = makeTv(a, 10.5f, colTextPrimary, true);
        tv.setText(initText);
        tv.setPadding(dp(a, 7), dp(a, 2), dp(a, 7), dp(a, 2));
        tv.setBackground(makeRoundedBg(
                Color.argb(185, 22, 32, 46),
                Color.argb(120, 96, 130, 165),
                Math.max(1, dp(a, 0.8f)),
                dp(a, 2)));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = dp(a, 5);
        tv.setVisibility(View.GONE);
        parent.addView(tv, lp);
        return tv;
    }

    private static void setMetrixChip(Activity a, TextView tv, String text, int fillCol, int borderCol, int txtCol, boolean show) {
        if (tv == null) return;
        if (!show || text == null || text.isEmpty()) {
            tv.setVisibility(View.GONE);
            return;
        }
        tv.setText(text);
        tv.setTextColor(txtCol);
        boolean glassChips = "glass".equals(skinInfobarStyle);
        float rad = (a != null) ? dp(a, glassChips ? 1.8f : 2f) : (glassChips ? 2f : 2f);
        int stPx = (glassChips || borderCol == 0) ? 0 : ((a != null) ? Math.max(1, dp(a, 0.9f)) : 1);
        tv.setBackground(makeRoundedBg(fillCol, stPx == 0 ? 0 : borderCol, stPx, rad));
        tv.setVisibility(View.VISIBLE);
    }

    private static void applySkinStyleUi(Activity a) {
        if (a == null) return;
        boolean isCompact = "compact".equals(skinInfobarStyle);
        boolean isModern = "modern".equals(skinInfobarStyle);
        boolean isPicon = "picon".equals(skinInfobarStyle);
        boolean isZZPicon = "zzpicon".equals(skinInfobarStyle);
        boolean isBigPicon = "bigpicon".equals(skinInfobarStyle);
        boolean isMetrix = "metrix".equals(skinInfobarStyle);
        boolean isGlass = "glass".equals(skinInfobarStyle);
        boolean isModernBar = isMetrix || isGlass;
        boolean usesZZ = isZZPicon || (isModernBar && "zzpicon".equals(skinInfobarPiconType));
        boolean usesBig = isBigPicon || (isModernBar && "bigpicon".equals(skinInfobarPiconType));
        boolean hudMetrix = isMetrix && skinHudMatchMetrix;
        boolean hudGlass = (isGlass || skinFrameless || skinHudMatchGlass) && !hudMetrix;
        boolean framelessOsd = isGlass || skinFrameless;

        if (infobar != null) {
            float rad = resolveInfobarRadiusDp();
            int strokePx = isGlass ? 0 : Math.max(1, dp(a, isMetrix ? 1.0f : (isModern ? 1.0f : 1.2f)));
            int bgCol = colInfobarBg;
            int bdCol = isGlass
                    ? 0
                    : (isMetrix
                        ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                        : colInfobarBorder);
            infobar.setBackground(makeRoundedBg(bgCol, bdCol, strokePx, dp(a, rad)));

            int padH = dp(a, isCompact ? 14f : (isGlass ? 20f : (isMetrix ? 18f : (isModern ? 20f : 16f))));
            int padTop = dp(a, isMetrix ? 0f : (isGlass ? 11f : (isCompact ? 7f : (isModern ? 13f : 10f))));
            int padBot = dp(a, isCompact ? 6f : (isGlass ? 10f : (isMetrix ? 9f : (isModern ? 11f : 8f))));
            infobar.setPadding(padH, padTop, padH, padBot);

            FrameLayout.LayoutParams ibLp = (FrameLayout.LayoutParams) infobar.getLayoutParams();
            if (ibLp != null) {
                int mx = dp(a, resolveInfobarMarginXDp() + skinOverscanXDp);
                int mb = dp(a, resolveInfobarMarginBottomDp() + skinOverscanYDp);
                ibLp.setMargins(mx, 0, mx, mb);
                infobar.setLayoutParams(ibLp);
            }

            if (ibMetrixAccentBar != null) {
                if (isMetrix && skinIbAccentBarDp > 0f) {
                    ibMetrixAccentBar.setBackgroundColor(colAccent);
                    LinearLayout.LayoutParams abLp = (LinearLayout.LayoutParams) ibMetrixAccentBar.getLayoutParams();
                    if (abLp != null) {
                        abLp.height = Math.max(2, dp(a, skinIbAccentBarDp));
                        abLp.leftMargin = -padH;
                        abLp.rightMargin = -padH;
                        abLp.bottomMargin = dp(a, 7f);
                        ibMetrixAccentBar.setLayoutParams(abLp);
                    }
                    ibMetrixAccentBar.setVisibility(View.VISIBLE);
                } else {
                    ibMetrixAccentBar.setVisibility(View.GONE);
                }
            }

            if (ibChannel != null) {
                ibChannel.setTextColor(colAccent);
                ibChannel.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (isModernBar ? 28.0f : (isCompact ? 17.5f : 20.0f)) * skinFontScale);
                ibChannel.setPadding(0, 0, isModernBar ? dp(a, 12f) : 0, 0);
            }
            if (ibClock != null) {
                ibClock.setTextColor(colTextPrimary);
                ibClock.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (isModernBar ? 23.5f : 16.5f) * skinFontScale);
                ibClock.setVisibility((badgeClock && skinIbShowClock) ? View.VISIBLE : View.GONE);
            }
            if (ibClockSub != null) {
                ibClockSub.setTextColor(colTextSecondary);
                ibClockSub.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f * skinFontScale);
                ibClockSub.setVisibility((isModernBar && badgeClock && skinIbShowClock) ? View.VISIBLE : View.GONE);
            }
            if (ibLiveBadge != null) {
                ibLiveBadge.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.GONE : View.VISIBLE);
            }
            if (ibNowTime != null) ibNowTime.setTextColor(colAccent);
            if (ibNowTitle != null) {
                ibNowTitle.setTextColor(colTextPrimary);
                ibNowTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, (isModernBar ? 16.5f : 16.0f) * skinFontScale);
            }
            if (ibNowRem != null) ibNowRem.setTextColor(colAccent);
            if (ibNextTime != null) ibNextTime.setTextColor(colTextSecondary);
            if (ibNextTitle != null) ibNextTitle.setTextColor(colAccentSec);
            if (ibNextDur != null) ibNextDur.setTextColor(colTextMuted);
            if (ibProgBarView != null) {
                ibProgBarView.setBackground(makeRoundedBg(
                        isGlass ? Color.argb(54, 255, 255, 255) : Color.argb(180, 28, 36, 48),
                        isGlass ? 0 : (isMetrix ? Color.argb(70, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent)) : Color.argb(100, 100, 120, 140)),
                        isGlass ? 0 : 1,
                        dp(a, (isMetrix || isGlass) ? 1f : 3f)));
            }
            if (ibStreamInfo != null) {
                ibStreamInfo.setTextColor(colTextSecondary);
                ibStreamInfo.setMaxLines(isCompact ? 1 : 2);
                ibStreamInfo.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.GONE : View.VISIBLE);
            }
            if (ibMetrixBadgesBar != null) {
                ibMetrixBadgesBar.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.VISIBLE : View.GONE);
            }
            if (ibHint != null) {
                ibHint.setTextColor(colTextMuted);
                ibHint.setVisibility((isCompact || !skinIbShowHint) ? View.GONE : View.VISIBLE);
            }
            if (ibSep1View != null) {
                ibSep1View.setBackgroundColor(isGlass
                        ? Color.argb(28, 255, 255, 255)
                        : (isMetrix
                            ? Color.argb(75, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                            : colInfobarBorder));
                ibSep1View.setVisibility(isCompact ? View.GONE : View.VISIBLE);
            }
            if (ibSep2View != null) {
                ibSep2View.setBackgroundColor(isGlass
                        ? Color.argb(22, 255, 255, 255)
                        : (isMetrix
                            ? Color.argb(65, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                            : Color.argb(70, 120, 145, 170)));
            }
            if (ibNextRowView != null) {
                ibNextRowView.setVisibility((isCompact || vodMode || !skinIbShowNextEpg) ? View.GONE : View.VISIBLE);
            }
            if (ibPiconWrap != null) {
                LinearLayout.LayoutParams plp = (LinearLayout.LayoutParams) ibPiconWrap.getLayoutParams();
                if (plp != null) {
                    if (isBigPicon) {
                        plp.width = dp(a, 180f);
                        plp.height = dp(a, 108f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (usesBig) {
                        plp.width = dp(a, 176f);
                        plp.height = dp(a, 106f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isZZPicon) {
                        plp.width = dp(a, 212f);
                        plp.height = dp(a, 90f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (usesZZ) {
                        plp.width = dp(a, 204f);
                        plp.height = dp(a, 87f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isModernBar) {
                        plp.width = dp(a, 132f);
                        plp.height = dp(a, 78f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isPicon) {
                        plp.width = dp(a, 146f);
                        plp.height = dp(a, 86f);
                        plp.rightMargin = dp(a, 14f);
                    } else if (isCompact) {
                        plp.width = dp(a, 86f);
                        plp.height = dp(a, 50f);
                        plp.rightMargin = dp(a, 12f);
                    } else {
                        plp.width = dp(a, 126f);
                        plp.height = dp(a, 74f);
                        plp.rightMargin = dp(a, 14f);
                    }
                    ibPiconWrap.setLayoutParams(plp);
                }
                ibPiconWrap.setBackground(makeRoundedBg(
                        isGlass ? Color.argb(24, 255, 255, 255) : (isMetrix ? Color.argb(150, 10, 16, 26) : Color.argb(190, 14, 20, 32)),
                        isGlass ? 0 : (isMetrix ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent)) : Color.argb(120, 90, 115, 140)),
                        isGlass ? 0 : 1,
                        0f));
                ibPiconWrap.setPadding(
                        dp(a, usesBig ? 3f : (usesZZ ? 4f : 6f)),
                        dp(a, usesBig ? 2f : (usesZZ ? 3f : 5f)),
                        dp(a, usesBig ? 3f : (usesZZ ? 4f : 6f)),
                        dp(a, usesBig ? 2f : (usesZZ ? 3f : 5f)));
                if (!badgePicon || isCompact) {
                    ibPiconWrap.setVisibility(View.GONE);
                }
            }
        }
        if (topHudBar != null) {
            float hudRad = hudMetrix ? resolveInfobarRadiusDp() : (hudGlass ? 3.5f : Math.min(12f, skinRadiusDp));
            int hudBgCol = hudMetrix ? colInfobarBg : colHudBg;
            int hudBdCol = hudGlass
                    ? 0
                    : (hudMetrix
                        ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                        : colInfobarBorder);
            int hudStroke = hudGlass ? 0 : Math.max(1, dp(a, 1.0f));
            topHudBar.setBackground(makeRoundedBg(hudBgCol, hudBdCol, hudStroke, dp(a, hudRad)));
            int hPadH = dp(a, (hudMetrix || hudGlass) ? 18f : 16f);
            topHudBar.setPadding(hPadH, hudMetrix ? 0 : dp(a, hudGlass ? 8f : 6f), hPadH, dp(a, hudGlass ? 8f : 6f));
            if (topHudAccentBar != null) {
                if (hudMetrix) {
                    topHudAccentBar.setBackgroundColor(colAccent);
                    LinearLayout.LayoutParams thaLp = (LinearLayout.LayoutParams) topHudAccentBar.getLayoutParams();
                    if (thaLp != null) {
                        thaLp.height = Math.max(2, dp(a, Math.min(3f, skinIbAccentBarDp > 0f ? skinIbAccentBarDp : 2.5f)));
                        thaLp.leftMargin = -hPadH;
                        thaLp.rightMargin = -hPadH;
                        thaLp.bottomMargin = dp(a, 5f);
                        topHudAccentBar.setLayoutParams(thaLp);
                    }
                    topHudAccentBar.setVisibility(View.VISIBLE);
                } else {
                    topHudAccentBar.setVisibility(View.GONE);
                }
            }
            updateTopHudLayoutUi(a, getEffectiveHudLevel());
            if (topHudText != null) {
                topHudText.setTextColor(colTextPrimary);
                topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (getEffectiveHudLevel() == 2 ? 10.8f : 12.0f) * skinFontScale);
            }
            if (topHudHealthText != null) {
                topHudHealthText.setTextColor(colTextSecondary);
                topHudHealthText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.6f * skinFontScale);
            }
            if (topHudSignalText != null) {
                topHudSignalText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.6f * skinFontScale);
            }
            if (topHudGraph != null) {
                topHudGraph.setAccentColor(colAccent);
            }
            syncTopHudVisibilityUi();
        }
        if (quickZapBar != null) {
            quickZapBar.setBackground(makeRoundedBg(
                    colInfobarBg,
                    framelessOsd ? 0 : colInfobarBorder,
                    framelessOsd ? 0 : Math.max(1, dp(a, 1.2f)),
                    dp(a, framelessOsd ? 4.0f : Math.max(8f, skinRadiusDp))));
            if (qzPiconWrap != null) {
                qzPiconWrap.setBackground(makeRoundedBg(
                        framelessOsd ? Color.argb(24, 255, 255, 255) : Color.argb(180, 14, 20, 32),
                        framelessOsd ? 0 : Color.argb(110, 90, 115, 140),
                        framelessOsd ? 0 : 1,
                        0f));
            }
            FrameLayout.LayoutParams qzLp = (FrameLayout.LayoutParams) quickZapBar.getLayoutParams();
            if (qzLp != null) {
                qzLp.bottomMargin = dp(a, 22f + skinOverscanYDp);
                quickZapBar.setLayoutParams(qzLp);
            }
            if (qzChannel != null) qzChannel.setTextColor(colAccent);
            if (qzNowTitle != null) qzNowTitle.setTextColor(colTextPrimary);
            if (qzRem != null) qzRem.setTextColor(colTextSecondary);
        }
        if (trackPanel != null) {
            int tpBg = framelessOsd ? Color.argb(205, 8, 12, 20) : colInfobarBg;
            trackPanel.setBackground(makeRoundedBg(
                    tpBg,
                    framelessOsd ? 0 : colAccent,
                    framelessOsd ? 0 : Math.max(2, dp(a, 1.5f)),
                    dp(a, framelessOsd ? 5.0f : Math.max(6f, skinRadiusDp))));
            if (trackTitleView != null) {
                trackTitleView.setTextColor(colAccent);
            }
        }
        if (topPill != null) {
            topPill.setBackground(makeRoundedBg(
                    framelessOsd ? Color.argb(202, 8, 13, 22) : colInfobarBg,
                    framelessOsd ? 0 : colAccentSec,
                    framelessOsd ? 0 : Math.max(2, dp(a, 1.2f)),
                    dp(a, framelessOsd ? 3.5f : Math.min(14f, Math.max(6f, skinRadiusDp)))));
            FrameLayout.LayoutParams plp = (FrameLayout.LayoutParams) topPill.getLayoutParams();
            if (plp != null) {
                plp.topMargin = dp(a, (shouldShowTopHud() ? 48f : 24f) + skinOverscanYDp);
                topPill.setLayoutParams(plp);
            }
        }
    }

    public static void applySkinConfig(final String skinJson) {
        if (skinJson == null || skinJson.trim().isEmpty()) return;
        try {
            JSONObject obj = new JSONObject(skinJson);
            skinFrameless = obj.optBoolean("frameless", false);
            skinInfobarStyle = obj.optString("infobar_style", "classic");
            skinInfobarPiconType = obj.optString("infobar_picon_type", "picon");
            skinInfobarTimeoutMs = Math.max(0L, obj.optLong("infobar_timeout_ms", 6000L));
            skinHudMatchMetrix = obj.optBoolean("hud_match_metrix", "metrix".equals(skinInfobarStyle));
            skinHudMatchGlass = obj.optBoolean("hud_match_glass", "glass".equals(skinInfobarStyle) || skinFrameless);
            JSONObject ibObj = obj.optJSONObject("infobar");
            if (ibObj != null) {
                skinIbRadiusDp = (float) ibObj.optDouble("radius_dp", -1.0);
                skinIbMarginXDp = (float) ibObj.optDouble("margin_x_dp", -1.0);
                skinIbMarginBottomDp = (float) ibObj.optDouble("margin_bottom_dp", -1.0);
                skinIbAccentBarDp = (float) ibObj.optDouble("accent_bar_dp", 3.0);
                skinIbShowClock = ibObj.optBoolean("show_clock", true);
                skinIbShowNextEpg = ibObj.optBoolean("show_next_epg", true);
                skinIbShowBadgesBar = ibObj.optBoolean("show_badges_bar", true);
                skinIbShowHint = ibObj.optBoolean("show_hint", true);
                if (ibObj.has("timeout_ms")) {
                    skinInfobarTimeoutMs = Math.max(0L, ibObj.optLong("timeout_ms", skinInfobarTimeoutMs));
                }
                skinHudMatchMetrix = ibObj.optBoolean("hud_match_style", true) && "metrix".equals(skinInfobarStyle);
                skinHudMatchGlass = ibObj.optBoolean("hud_match_style", true)
                        && ("glass".equals(skinInfobarStyle) || skinFrameless) && !skinHudMatchMetrix;
            } else {
                skinIbRadiusDp = -1f;
                skinIbMarginXDp = -1f;
                skinIbMarginBottomDp = -1f;
                skinIbAccentBarDp = 3.0f;
                skinIbShowClock = true;
                skinIbShowNextEpg = true;
                skinIbShowBadgesBar = true;
                skinIbShowHint = true;
            }
            skinTopHudWanted = obj.optBoolean("top_hud", false);
            skinHudLevel = obj.has("hud_level")
                    ? Math.max(0, Math.min(2, obj.optInt("hud_level", 0)))
                    : (skinTopHudWanted ? 1 : 0);
            int prefDef = (skinHudLevel > 0) ? skinHudLevel : 2;
            skinHudPreferredLevel = (obj.optInt("hud_preferred_level", prefDef) == 1) ? 1 : 2;
            hudUserLevel = -1;
            topHudUserOverride = false;
            skinRadiusDp = (float) obj.optDouble("radius_dp", 12.0);
            skinOverscanXDp = (float) obj.optDouble("overscan_x_dp", 0.0);
            skinOverscanYDp = (float) obj.optDouble("overscan_y_dp", 0.0);
            skinFontScale = Math.max(0.8f, Math.min(1.3f, (float) obj.optDouble("font_scale", 1.0)));

            JSONObject cols = obj.optJSONObject("colors");
            if (cols != null) {
                colInfobarBg = cols.optInt("infobar_bg", colInfobarBg);
                colInfobarBorder = cols.optInt("infobar_border", colInfobarBorder);
                colHudBg = cols.optInt("hud_bg", colHudBg);
                colAccent = cols.optInt("accent", colAccent);
                colAccentSec = cols.optInt("accent_secondary", colAccentSec);
                colTextPrimary = cols.optInt("text_primary", colTextPrimary);
                colTextSecondary = cols.optInt("text_secondary", colTextSecondary);
                colTextMuted = cols.optInt("text_muted", colTextMuted);
                colLiveDot = cols.optInt("live_dot", colLiveDot);
                colError = cols.optInt("error", colError);
                colWarning = cols.optInt("warning", colWarning);
            }
            JSONObject bd = obj.optJSONObject("badges");
            if (bd != null) {
                badgePicon = bd.optBoolean("picon", true);
                badgeClock = bd.optBoolean("clock", true);
                badgeResolution = bd.optBoolean("resolution", true);
                badgeFps = bd.optBoolean("fps", true);
                badgeHz = bd.optBoolean("hz", true);
                badgeCodec = bd.optBoolean("codec", true);
                badgeBitrate = bd.optBoolean("bitrate", true);
                badgeAudio = bd.optBoolean("audio", true);
                badgeDrop = bd.optBoolean("drop", true);
                badgeEngine = bd.optBoolean("engine", true);
                badgeHdr = bd.optBoolean("hdr", true);
                badgeAtmos = bd.optBoolean("atmos", true);
                badgeSignal = bd.optBoolean("signal", true);
                badgeBuffer = bd.optBoolean("buffer", true);
                badgeGraph = bd.optBoolean("graph", true);
            }
        } catch (Throwable t) {
            Log.w(TAG, "applySkinConfig parse error", t);
            return;
        }
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                applySkinStyleUi(activity);
            }
        });
    }

    public static boolean toggleTopHud() {
        return toggleHudMode(0) > 0;
    }

    public static boolean isTopHudVisible() {
        return topHudBar != null && topHudBar.getVisibility() == View.VISIBLE;
    }

    public static void setVodBadge(final String badge) {
        String clean = (badge != null) ? badge.trim().toUpperCase(Locale.ROOT) : "";
        vodBadge = clean.isEmpty() ? "REC" : clean;
    }

    public static void setVodMode(final boolean enabled) {
        vodMode = enabled;
        if (!enabled) {
            vodBadge = "REC";
            pausedState = false;
            pendingSeekMs = -1L;
        }
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (ibNextRowView != null) {
                        boolean isCompact = "compact".equals(skinInfobarStyle);
                        ibNextRowView.setVisibility((isCompact || vodMode) ? View.GONE : View.VISIBLE);
                    }
                }
            });
        }
    }

    public static boolean isPaused() {
        return pausedState;
    }

    public static void setAfrMode(final String mode) {
        if ("off".equals(mode) || "force_50hz".equals(mode)) {
            afrMode = mode;
        } else {
            afrMode = "auto";
        }
        autoRefreshRate = !"off".equals(afrMode);
        Log.i(TAG, "setAfrMode: " + afrMode);
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if ("off".equals(afrMode)) {
                    restoreDisplayRefreshRateUi(activity);
                } else if (active && inFullscreen) {
                    applyRefreshRateSyncUi(activity);
                }
            }
        });
    }

    public static long getPositionMs() {
        if (mediaPlayer != null && active) {
            try {
                long t = mediaPlayer.getTime();
                if (t >= 0L) lastPosMs = t;
            } catch (Throwable ignored) {
            }
        }
        return lastPosMs;
    }

    public static long getDurationMs() {
        if (mediaPlayer != null && active) {
            try {
                long d = mediaPlayer.getLength();
                if (d > 0L) lastDurMs = d;
            } catch (Throwable ignored) {
            }
        }
        return lastDurMs;
    }

    public static void seekToMs(final long posMs) {
        final long target = Math.max(0L, posMs);
        final Activity activity = getActivity();
        if (activity == null) {
            pendingSeekMs = target;
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (mediaPlayer != null && active && playbackState == 2) {
                    try {
                        mediaPlayer.setTime(target);
                        lastPosMs = target;
                        refreshDynamicInfobarUi();
                        return;
                    } catch (Throwable ignored) {
                    }
                }
                pendingSeekMs = target;
            }
        });
    }

    public static void seekByMs(final long deltaMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (mediaPlayer == null || !active) return;
                try {
                    long cur = Math.max(0L, mediaPlayer.getTime());
                    long dur = mediaPlayer.getLength();
                    long target = Math.max(0L, cur + deltaMs);
                    if (dur > 0L && target > dur - 1500L) {
                        target = Math.max(0L, dur - 1500L);
                    }
                    mediaPlayer.setTime(target);
                    lastPosMs = target;
                    long sec = Math.abs(deltaMs) / 1000L;
                    String sign = deltaMs >= 0 ? "+" : "-";
                    String step = (sec >= 60L && sec % 60L == 0L) ? ((sec / 60L) + " min") : (sec + " s");
                    showTopPillUi(sign + step + "  (" + fmtHmsMs(target) + ")", 2200);
                    refreshDynamicInfobarUi();
                } catch (Throwable t) {
                    Log.w(TAG, "seekByMs failed", t);
                }
            }
        });
    }

    public static boolean togglePause() {
        final boolean targetPause = !pausedState;
        pausedState = targetPause;
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (mediaPlayer == null || !active) return;
                    try {
                        if (targetPause) {
                            mediaPlayer.pause();
                            lastStatus = "VLC: PAUZA";
                            showTopPillUi("PAUZA  •  " + fmtHmsMs(getPositionMs()), 2600);
                        } else {
                            mediaPlayer.play();
                            lastStatus = vodMode ? ("VLC: " + vodBadge) : "VLC: LIVE";
                            showTopPillUi("WZNOWIONO", 1800);
                        }
                        refreshDynamicInfobarUi();
                    } catch (Throwable t) {
                        Log.w(TAG, "togglePause failed", t);
                    }
                }
            });
        }
        return targetPause;
    }

    private static void probeVideoFpsFromTracks() {
        if (mediaPlayer == null) {
            return;
        }
        IMedia m = null;
        try {
            IMedia.VideoTrack vt = null;
            m = mediaPlayer.getMedia();
            IMedia.Track[] freshTracks = getFreshTracks(m);
            if (freshTracks != null) {
                for (IMedia.Track tr : freshTracks) {
                    if (tr instanceof IMedia.VideoTrack) {
                        IMedia.VideoTrack cand = (IMedia.VideoTrack) tr;
                        if (vt == null || (vt.frameRateNum <= 0 && cand.frameRateNum > 0)) {
                            vt = cand;
                        }
                    }
                }
            }
            if (vt == null || vt.frameRateNum <= 0) {
                try {
                    IMedia.VideoTrack curVt = mediaPlayer.getCurrentVideoTrack();
                    if (curVt != null && curVt.frameRateNum > 0) {
                        vt = curVt;
                    }
                } catch (Throwable ignored) {
                }
            }
            if (vt != null && vt.frameRateNum > 0 && vt.frameRateDen > 0) {
                double fps = (double) vt.frameRateNum / (double) vt.frameRateDen;
                if (fps > 1.0 && fps < 240.0) {
                    lastVideoFps = fps;
                }
            }
        } catch (Throwable ignored) {
        } finally {
            if (m != null) {
                try {
                    m.release();
                } catch (Throwable ignored) {
                }
            }
        }
    }

    private static void applyRefreshRateSyncUi(Activity activity) {
        if (activity == null) {
            return;
        }
        if ("off".equals(afrMode) || !autoRefreshRate) {
            return;
        }
        boolean force50 = "force_50hz".equals(afrMode);
        if (lastVideoFps <= 0.0) {
            probeVideoFpsFromTracks();
        }
        float contentFps = isConvertingTo50p() ? 50.0f : (float) getDetectedVideoFps();
        if (!force50 && contentFps <= 1.0f) {
            return;
        }

        // Dla 25 fps, 50 fps lub trybu force_50hz docelowym trybem HDMI jest 50.0 Hz (bez judderu)
        float targetHz = force50 ? 50.0f : 0f;
        if (!force50) {
            if ((contentFps >= 48.0f && contentFps <= 52.0f) || (contentFps >= 24.5f && contentFps <= 25.5f)) {
                targetHz = 50.0f;
            } else if ((contentFps >= 58.0f && contentFps <= 61.0f) || (contentFps >= 29.5f && contentFps <= 30.5f)) {
                targetHz = 60.0f;
            } else if (contentFps >= 23.5f && contentFps <= 24.2f) {
                targetHz = contentFps;
            }
        }

        // [1] Przełączenie trybu wyświetlania HDMI (Display.Mode) na urządzeniach z obsługą 50 Hz (np. Mi Box 4K)
        if (inFullscreen && targetHz > 0f && Build.VERSION.SDK_INT >= 23) {
            try {
                Display disp = null;
                if (Build.VERSION.SDK_INT >= 30) {
                    try {
                        Method gd = Activity.class.getMethod("getDisplay");
                        disp = (Display) gd.invoke(activity);
                    } catch (Throwable ignored) {
                    }
                }
                if (disp == null && activity.getWindowManager() != null) {
                    disp = activity.getWindowManager().getDefaultDisplay();
                }
                if (disp != null) {
                    Display.Mode cur = disp.getMode();
                    if (cur != null) {
                        currentDisplayHz = cur.getRefreshRate();
                    }
                    Display.Mode[] modes = disp.getSupportedModes();
                    if (cur != null && modes != null && modes.length > 1) {
                        Display.Mode best = null;
                        float bestDiff = 999f;
                        for (Display.Mode dm : modes) {
                            if (dm.getPhysicalWidth() == cur.getPhysicalWidth()
                                    && dm.getPhysicalHeight() == cur.getPhysicalHeight()) {
                                float diff = Math.abs(dm.getRefreshRate() - targetHz);
                                if (diff < bestDiff) {
                                    bestDiff = diff;
                                    best = dm;
                                }
                            }
                        }
                        if (best != null && bestDiff <= 0.6f) {
                            int bestId = best.getModeId();
                            if (bestId != appliedDisplayModeId && bestId != cur.getModeId()) {
                                Window win = activity.getWindow();
                                if (win != null) {
                                    WindowManager.LayoutParams wlp = win.getAttributes();
                                    wlp.preferredDisplayModeId = bestId;
                                    win.setAttributes(wlp);
                                    appliedDisplayModeId = bestId;
                                    currentDisplayHz = best.getRefreshRate();
                                    Log.i(TAG, "DisplayMode -> id=" + bestId + " "
                                            + best.getPhysicalWidth() + "x" + best.getPhysicalHeight()
                                            + " @" + best.getRefreshRate() + "Hz (src=" + contentFps + "fps)");
                                }
                            }
                        }
                    }
                }
            } catch (Throwable t) {
                Log.w(TAG, "applyDisplayMode failed", t);
            }
        }

        // [2] Zgłoszenie kadencji klatek do SurfaceFlinger (Android 11 / API 30+, np. Philips TV)
        if (Build.VERSION.SDK_INT >= 30 && videoView != null && videoView.getHolder() != null) {
            try {
                Surface surf = videoView.getHolder().getSurface();
                float sfrVal = "force_50hz".equals(afrMode) ? 50.0f : contentFps;
                if (surf != null && surf.isValid() && sfrVal > 1.0f && Math.abs(sfrVal - appliedSurfaceFrameRate) > 0.2f) {
                    boolean invoked3 = false;
                    if (Build.VERSION.SDK_INT >= 31) {
                        try {
                            Method sfr3 = Surface.class.getMethod("setFrameRate", float.class, int.class, int.class);
                            // 1 = FRAME_RATE_COMPATIBILITY_FIXED_SOURCE, 1 = CHANGE_FRAME_RATE_ALWAYS
                            sfr3.invoke(surf, sfrVal, 1, 1);
                            invoked3 = true;
                        } catch (Throwable ignored3) {
                        }
                    }
                    if (!invoked3) {
                        Method sfr = Surface.class.getMethod("setFrameRate", float.class, int.class);
                        sfr.invoke(surf, sfrVal, 1);
                    }
                    appliedSurfaceFrameRate = sfrVal;
                    Log.i(TAG, "Surface.setFrameRate -> " + sfrVal + " fps (mode=" + afrMode + ", api31=" + invoked3 + ")");
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static void restoreDisplayRefreshRateUi(Activity activity) {
        if (appliedDisplayModeId != 0 && activity != null && Build.VERSION.SDK_INT >= 23) {
            try {
                Window win = activity.getWindow();
                if (win != null) {
                    WindowManager.LayoutParams wlp = win.getAttributes();
                    if (wlp.preferredDisplayModeId != 0) {
                        wlp.preferredDisplayModeId = 0;
                        win.setAttributes(wlp);
                        Log.i(TAG, "DisplayMode restored -> system default");
                    }
                }
            } catch (Throwable ignored) {
            }
            appliedDisplayModeId = 0;
        }
        if (appliedSurfaceFrameRate != 0f && Build.VERSION.SDK_INT >= 30
                && videoView != null && videoView.getHolder() != null) {
            try {
                Surface surf = videoView.getHolder().getSurface();
                if (surf != null && surf.isValid()) {
                    Method sfr = Surface.class.getMethod("setFrameRate", float.class, int.class);
                    sfr.invoke(surf, 0f, 0);
                }
            } catch (Throwable ignored) {
            }
            appliedSurfaceFrameRate = 0f;
        }
    }

    private static boolean isConvertingTo50p() {
        if (!streamDeintPipeline || "off".equals(currentStreamDeintMode)) {
            return false;
        }
        if (lastVideoH >= 2000 || lastVideoW >= 3600) {
            return false;
        }
        double f = getDetectedVideoFps();
        return f >= 20.0 && f <= 32.0;
    }

    private static String deinterlaceShortTag() {
        if ("yadif2x".equals(currentStreamDeintMode)) {
            return "YADIF2X";
        }
        if ("linear".equals(currentStreamDeintMode)) {
            return "LINEAR";
        }
        if ("bob".equals(currentStreamDeintMode)) {
            return "BOB";
        }
        return "";
    }

    private static Activity getActivity() {
        return PythonActivity.mActivity;
    }

    private static int dp(Activity a, float v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, a.getResources().getDisplayMetrics()));
    }

    private static GradientDrawable makeRoundedBg(int fillColor, int strokeColor, int strokePx, float radiusPx) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(fillColor);
        gd.setCornerRadius(radiusPx);
        if (strokePx > 0) {
            gd.setStroke(strokePx, strokeColor);
        }
        return gd;
    }

    private static TextView makeTv(Activity a, float spSize, int color, boolean bold) {
        TextView tv = new TextView(a);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, spSize);
        tv.setTextColor(color);
        if (bold) {
            tv.setTypeface(Typeface.DEFAULT_BOLD);
        }
        tv.setSingleLine(true);
        tv.setEllipsize(TextUtils.TruncateAt.END);
        return tv;
    }

    private static void buildInfobarUi(Activity a, FrameLayout content) {
        infobar = new LinearLayout(a);
        infobar.setOrientation(LinearLayout.VERTICAL);
        infobar.setBackground(makeRoundedBg(
                Color.argb(232, 8, 13, 22),
                Color.argb(175, 86, 196, 245),
                Math.max(2, dp(a, 1.2f)),
                dp(a, 12)
        ));
        infobar.setPadding(dp(a, 16), dp(a, 11), dp(a, 16), dp(a, 9));
        infobar.setVisibility(View.GONE);

        ibMetrixAccentBar = new View(a);
        ibMetrixAccentBar.setBackgroundColor(colAccent);
        ibMetrixAccentBar.setVisibility(View.GONE);
        infobar.addView(ibMetrixAccentBar, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Math.max(2, dp(a, 3f))));

        // === WIERSZ 1: NAZWA KANAŁU + STATUS + BIEŻĄCY CZAS ===
        LinearLayout topRow = new LinearLayout(a);
        topRow.setOrientation(LinearLayout.HORIZONTAL);
        topRow.setGravity(Gravity.CENTER_VERTICAL);

        ibChannel = makeTv(a, 20f, Color.rgb(102, 206, 250), true);
        LinearLayout.LayoutParams chLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        topRow.addView(ibChannel, chLp);

        ibDeintBadge = makeTv(a, 11.5f, Color.WHITE, true);
        ibDeintBadge.setBackground(makeRoundedBg(
                Color.rgb(26, 118, 182),
                Color.rgb(112, 210, 252),
                Math.max(1, dp(a, 1f)),
                dp(a, 5)
        ));
        ibDeintBadge.setPadding(dp(a, 8), dp(a, 2), dp(a, 8), dp(a, 2));
        ibDeintBadge.setText("25i→50p");
        ibDeintBadge.setVisibility(View.GONE);
        LinearLayout.LayoutParams deintLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        deintLp.setMargins(dp(a, 8), 0, 0, 0);
        topRow.addView(ibDeintBadge, deintLp);

        ibLiveBadge = makeTv(a, 11.5f, Color.rgb(12, 24, 18), true);
        ibLiveBadge.setBackground(makeRoundedBg(Color.rgb(76, 224, 138), 0, 0, dp(a, 5)));
        ibLiveBadge.setPadding(dp(a, 8), dp(a, 2), dp(a, 8), dp(a, 2));
        ibLiveBadge.setText("LIVE");
        LinearLayout.LayoutParams badgeLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        badgeLp.setMargins(dp(a, 8), 0, dp(a, 12), 0);
        topRow.addView(ibLiveBadge, badgeLp);

        LinearLayout clockWrap = new LinearLayout(a);
        clockWrap.setOrientation(LinearLayout.VERTICAL);
        clockWrap.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        ibClock = makeTv(a, 16.5f, Color.rgb(225, 240, 255), true);
        ibClock.setGravity(Gravity.END);
        clockWrap.addView(ibClock, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        ibClockSub = makeTv(a, 11.5f, Color.rgb(172, 188, 206), false);
        ibClockSub.setGravity(Gravity.END);
        ibClockSub.setVisibility(View.GONE);
        clockWrap.addView(ibClockSub, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        topRow.addView(clockWrap, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        infobar.addView(topRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        View sep1 = new View(a);
        ibSep1View = sep1;
        sep1.setBackgroundColor(Color.argb(90, 102, 200, 245));
        LinearLayout.LayoutParams sep1Lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, dp(a, 1)));
        sep1Lp.setMargins(0, dp(a, 6), 0, dp(a, 7));
        infobar.addView(sep1, sep1Lp);

        // === ŚRODEK: LEWO = PIKONA, PRAWO = 2 WIERSZE EPG + PASEK POSTĘPU ===
        LinearLayout midRow = new LinearLayout(a);
        midRow.setOrientation(LinearLayout.HORIZONTAL);
        midRow.setGravity(Gravity.CENTER_VERTICAL);

        ibPiconWrap = new FrameLayout(a);
        ibPiconWrap.setBackground(makeRoundedBg(
                Color.argb(190, 14, 20, 32),
                Color.argb(120, 90, 115, 140),
                1,
                0f
        ));
        ibPiconWrap.setPadding(dp(a, 6), dp(a, 5), dp(a, 6), dp(a, 5));

        ibPicon = new ImageView(a);
        ibPicon.setScaleType(ImageView.ScaleType.FIT_CENTER);
        ibPiconWrap.addView(ibPicon, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        LinearLayout.LayoutParams picLp = new LinearLayout.LayoutParams(dp(a, 126), dp(a, 74));
        picLp.setMargins(0, 0, dp(a, 14), 0);
        midRow.addView(ibPiconWrap, picLp);

        LinearLayout epgCol = new LinearLayout(a);
        epgCol.setOrientation(LinearLayout.VERTICAL);

        LinearLayout nowRow = new LinearLayout(a);
        nowRow.setOrientation(LinearLayout.HORIZONTAL);
        nowRow.setGravity(Gravity.CENTER_VERTICAL);

        ibNowTime = makeTv(a, 14.5f, Color.rgb(110, 208, 252), true);
        nowRow.addView(ibNowTime, new LinearLayout.LayoutParams(dp(a, 108), ViewGroup.LayoutParams.WRAP_CONTENT));

        ibNowTitle = makeTv(a, 16f, Color.rgb(245, 248, 252), true);
        LinearLayout.LayoutParams ntiLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        ntiLp.setMargins(dp(a, 6), 0, dp(a, 8), 0);
        nowRow.addView(ibNowTitle, ntiLp);

        ibNowRem = makeTv(a, 13.5f, Color.rgb(110, 208, 252), true);
        ibNowRem.setGravity(Gravity.END);
        nowRow.addView(ibNowRem, new LinearLayout.LayoutParams(dp(a, 78), ViewGroup.LayoutParams.WRAP_CONTENT));
        epgCol.addView(nowRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout progBar = new LinearLayout(a);
        ibProgBarView = progBar;
        progBar.setOrientation(LinearLayout.HORIZONTAL);
        progBar.setWeightSum(1000f);
        progBar.setBackground(makeRoundedBg(Color.argb(180, 28, 36, 48), Color.argb(100, 100, 120, 140), 1, dp(a, 3)));
        progBar.setPadding(1, 1, 1, 1);

        ibProgFill = new View(a);
        GradientDrawable progGrad = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{Color.rgb(42, 148, 255), Color.rgb(48, 224, 210), Color.rgb(104, 232, 118)}
        );
        progGrad.setCornerRadius(dp(a, 2));
        ibProgFill.setBackground(progGrad);
        ibProgEmpty = new View(a);
        ibProgEmpty.setBackgroundColor(Color.TRANSPARENT);

        progBar.addView(ibProgFill, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
        progBar.addView(ibProgEmpty, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
        LinearLayout.LayoutParams pbLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 6));
        pbLp.setMargins(0, dp(a, 5), 0, dp(a, 6));
        epgCol.addView(progBar, pbLp);

        LinearLayout nextRow = new LinearLayout(a);
        ibNextRowView = nextRow;
        nextRow.setOrientation(LinearLayout.HORIZONTAL);
        nextRow.setGravity(Gravity.CENTER_VERTICAL);

        ibNextTime = makeTv(a, 13.5f, Color.rgb(160, 174, 190), false);
        nextRow.addView(ibNextTime, new LinearLayout.LayoutParams(dp(a, 108), ViewGroup.LayoutParams.WRAP_CONTENT));

        ibNextTitle = makeTv(a, 14.5f, Color.rgb(88, 212, 160), false);
        LinearLayout.LayoutParams nxtiLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        nxtiLp.setMargins(dp(a, 6), 0, dp(a, 8), 0);
        nextRow.addView(ibNextTitle, nxtiLp);

        ibNextDur = makeTv(a, 13f, Color.rgb(150, 164, 180), false);
        ibNextDur.setGravity(Gravity.END);
        nextRow.addView(ibNextDur, new LinearLayout.LayoutParams(dp(a, 78), ViewGroup.LayoutParams.WRAP_CONTENT));
        epgCol.addView(nextRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        midRow.addView(epgCol, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        infobar.addView(midRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        View sep2 = new View(a);
        ibSep2View = sep2;
        sep2.setBackgroundColor(Color.argb(70, 120, 145, 170));
        LinearLayout.LayoutParams sep2Lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, dp(a, 1)));
        sep2Lp.setMargins(0, dp(a, 7), 0, dp(a, 5));
        infobar.addView(sep2, sep2Lp);

        // === DÓŁ: MAKSIMUM INFORMACJI O STRUMIENIU + PODPOWIEDŹ PILOTA ===
        ibStreamInfo = makeTv(a, 12.5f, Color.rgb(198, 214, 232), true);
        ibStreamInfo.setSingleLine(false);
        ibStreamInfo.setMaxLines(2);
        ibStreamInfo.setText("Analiza strumienia...");
        infobar.addView(ibStreamInfo, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        ibMetrixBadgesBar = new LinearLayout(a);
        ibMetrixBadgesBar.setOrientation(LinearLayout.HORIZONTAL);
        ibMetrixBadgesBar.setGravity(Gravity.CENTER_VERTICAL);
        ibMetrixBadgesBar.setVisibility(View.GONE);
        mxBadgeStatus = makeMetrixChip(a, ibMetrixBadgesBar, "LIVE");
        mxBadgeRes = makeMetrixChip(a, ibMetrixBadgesBar, "FHD");
        mxBadgeAspect = makeMetrixChip(a, ibMetrixBadgesBar, "16:9");
        mxBadgeVCodec = makeMetrixChip(a, ibMetrixBadgesBar, "H.264");
        mxBadgeHdr = makeMetrixChip(a, ibMetrixBadgesBar, "HDR");
        mxBadgeAudio = makeMetrixChip(a, ibMetrixBadgesBar, "AC3");
        mxBadgeAtmos = makeMetrixChip(a, ibMetrixBadgesBar, "ATMOS");
        mxBadgeFpsHz = makeMetrixChip(a, ibMetrixBadgesBar, "50fps");
        mxBadgeBitrate = makeMetrixChip(a, ibMetrixBadgesBar, "0.0 Mbps");
        mxBadgeEngine = makeMetrixChip(a, ibMetrixBadgesBar, "HW");
        mxBadgeDrop = makeMetrixChip(a, ibMetrixBadgesBar, "DROP 0");
        mxBadgeSub = makeMetrixChip(a, ibMetrixBadgesBar, "SUB");
        mxBadgeSource = makeMetrixChip(a, ibMetrixBadgesBar, "ENIGMA2");
        LinearLayout.LayoutParams mbLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        mbLp.topMargin = dp(a, 2);
        mbLp.bottomMargin = dp(a, 2);
        infobar.addView(ibMetrixBadgesBar, mbLp);

        ibHint = makeTv(a, 10.5f, Color.rgb(132, 150, 170), false);
        ibHint.setText(ibHintText);
        LinearLayout.LayoutParams hintLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hintLp.setMargins(0, dp(a, 3), 0, 0);
        infobar.addView(ibHint, hintLp);

        FrameLayout.LayoutParams ibLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        ibLp.gravity = Gravity.BOTTOM;
        ibLp.setMargins(dp(a, 28), 0, dp(a, 28), dp(a, 18));
        content.addView(infobar, ibLp);
        buildTopHudUi(a, content);
        applySkinStyleUi(a);
    }

    private static void buildTrackMenuUi(Activity a, FrameLayout content) {
        trackPanel = new LinearLayout(a);
        trackPanel.setOrientation(LinearLayout.VERTICAL);
        trackPanel.setBackground(makeRoundedBg(
                Color.argb(238, 9, 14, 24),
                Color.argb(215, 86, 196, 245),
                Math.max(2, dp(a, 1.5f)),
                dp(a, 14)
        ));
        trackPanel.setPadding(dp(a, 18), dp(a, 14), dp(a, 18), dp(a, 12));
        trackPanel.setVisibility(View.GONE);

        trackTitleView = makeTv(a, 17.5f, Color.rgb(102, 206, 250), true);
        trackTitleView.setText("AUDIO I NAPISY");
        trackPanel.addView(trackTitleView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout tabsRow = new LinearLayout(a);
        tabsRow.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams tabsLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tabsLp.setMargins(0, dp(a, 10), 0, dp(a, 10));

        tabAudioBtn = makeTv(a, 14.5f, Color.WHITE, true);
        tabAudioBtn.setGravity(Gravity.CENTER);
        tabAudioBtn.setPadding(dp(a, 10), dp(a, 8), dp(a, 10), dp(a, 8));
        LinearLayout.LayoutParams taLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        taLp.setMargins(0, 0, dp(a, 6), 0);
        tabsRow.addView(tabAudioBtn, taLp);

        tabSubBtn = makeTv(a, 14.5f, Color.WHITE, true);
        tabSubBtn.setGravity(Gravity.CENTER);
        tabSubBtn.setPadding(dp(a, 10), dp(a, 8), dp(a, 10), dp(a, 8));
        LinearLayout.LayoutParams tsLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        tsLp.setMargins(dp(a, 6), 0, 0, 0);
        tabsRow.addView(tabSubBtn, tsLp);

        trackPanel.addView(tabsRow, tabsLp);

        trackScroll = new ScrollView(a);
        trackListBox = new LinearLayout(a);
        trackListBox.setOrientation(LinearLayout.VERTICAL);
        trackScroll.addView(trackListBox, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        LinearLayout.LayoutParams scLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 245));
        trackPanel.addView(trackScroll, scLp);

        TextView footer = makeTv(a, 11.5f, Color.rgb(148, 164, 184), false);
        footer.setGravity(Gravity.CENTER);
        footer.setText("▲▼ Wybór   •   ◄► Zakładka   •   OK Zatwierdź   •   WSTECZ Zamknij");
        LinearLayout.LayoutParams ftLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        ftLp.setMargins(0, dp(a, 10), 0, 0);
        trackPanel.addView(footer, ftLp);

        FrameLayout.LayoutParams tpLp = new FrameLayout.LayoutParams(dp(a, 540), ViewGroup.LayoutParams.WRAP_CONTENT);
        tpLp.gravity = Gravity.CENTER;
        content.addView(trackPanel, tpLp);

        topPill = makeTv(a, 15.5f, Color.WHITE, true);
        topPill.setBackground(makeRoundedBg(
                Color.argb(232, 12, 24, 42),
                Color.argb(215, 76, 224, 138),
                Math.max(2, dp(a, 1.2f)),
                dp(a, 10)
        ));
        topPill.setPadding(dp(a, 20), dp(a, 10), dp(a, 20), dp(a, 10));
        topPill.setVisibility(View.GONE);
        FrameLayout.LayoutParams pillLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pillLp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        pillLp.topMargin = dp(a, 24);
        content.addView(topPill, pillLp);
    }

    private static void recreateMediaPlayerUi(int gen) {
        if (mediaPlayer != null) {
            try {
                mediaPlayer.setEventListener(null);
                mediaPlayer.stop();
                IVLCVout vout = mediaPlayer.getVLCVout();
                if (vout.areViewsAttached()) {
                    vout.detachViews();
                }
                mediaPlayer.release();
            } catch (Throwable ignored) {
            }
            mediaPlayer = null;
        }
        if (libVlc != null) {
            mediaPlayer = new MediaPlayer(libVlc);
            mediaPlayer.setEventListener(createEventListener(gen));
        }
    }

    private static void ensureInitUi(final Activity activity) {
        if (libVlc != null && videoView != null) {
            if (mediaPlayer == null) {
                recreateMediaPlayerUi(playbackGen);
            }
            return;
        }
        ArrayList<String> opts = new ArrayList<String>();
        opts.add("--network-caching=1200");
        opts.add("--live-caching=1200");
        opts.add("--http-reconnect");
        opts.add("--adaptive-logic=highest");

        libVlc = new LibVLC(activity, opts);
        recreateMediaPlayerUi(playbackGen);

        final FrameLayout content = (FrameLayout) activity.findViewById(android.R.id.content);
        videoView = new SurfaceView(activity);
        // Bezpośrednia warstwa HWC (SurfaceFlinger / VSync) nad Kivy SDL, ale pod Infobarem i menu Audio/Napisy
        videoView.setZOrderMediaOverlay(true);
        // Dopóki obraz jest widoczny, system nie wygasza ekranu ani nie włącza wygaszacza
        videoView.setKeepScreenOn(true);
        videoView.setVisibility(View.GONE);
        videoView.addOnLayoutChangeListener(new View.OnLayoutChangeListener() {
            @Override
            public void onLayoutChange(View v, int l, int t, int r, int b,
                                       int ol, int ot, int or, int ob) {
                int w = r - l;
                int h = b - t;
                if (w > 1 && h > 1 && mediaPlayer != null) {
                    try {
                        IVLCVout vout = mediaPlayer.getVLCVout();
                        if (vout.areViewsAttached()) {
                            vout.setWindowSize(w, h);
                        }
                    } catch (Throwable ignored) {
                    }
                }
            }
        });
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(2, 2);
        lp.gravity = Gravity.TOP | Gravity.LEFT;
        content.addView(videoView, lp);

        buildInfobarUi(activity, content);
        buildTrackMenuUi(activity, content);
        applySkinStyleUi(activity);
    }

    private static IMedia.Track[] getFreshTracks(IMedia m) {
        if (m == null) return null;
        try {
            Class<?> cls = m.getClass();
            while (cls != null && cls != Object.class) {
                for (Field f : cls.getDeclaredFields()) {
                    if (f.getType().isArray()) {
                        Class<?> comp = f.getType().getComponentType();
                        if (comp != null && IMedia.Track.class.isAssignableFrom(comp)) {
                            f.setAccessible(true);
                            f.set(m, null);
                        }
                    }
                }
                cls = cls.getSuperclass();
            }
        } catch (Throwable ignored) {
        }
        try {
            int tc = m.getTrackCount();
            if (tc > 0) {
                IMedia.Track[] out = new IMedia.Track[tc];
                for (int i = 0; i < tc; i++) {
                    out[i] = m.getTrack(i);
                }
                return out;
            }
        } catch (Throwable ignored) {
        }
        try {
            Class<?> cls = m.getClass();
            while (cls != null && cls != Object.class) {
                try {
                    Method nm = cls.getDeclaredMethod("nativeGetTracks");
                    nm.setAccessible(true);
                    Object res = nm.invoke(m);
                    if (res instanceof IMedia.Track[]) {
                        return (IMedia.Track[]) res;
                    }
                    break;
                } catch (NoSuchMethodException ignored) {
                    cls = cls.getSuperclass();
                }
            }
        } catch (Throwable ignored) {
        }
        return null;
    }

    private static String mapCodecName(String raw) {
        if (raw == null || raw.trim().isEmpty()) {
            return "";
        }
        String c = raw.trim().toLowerCase(Locale.ROOT);
        if (c.equals("h264") || c.equals("avc1") || c.contains("h264") || c.contains("mpeg-4 avc")) return "H.264";
        if (c.equals("hevc") || c.equals("h265") || c.equals("hvc1") || c.equals("hev1") || c.startsWith("dvhe") || c.startsWith("dvh1") || c.contains("dolby-vision") || c.contains("hevc") || c.contains("h.265") || c.contains("h265")) return "H.265/HEVC";
        if (c.equals("mpgv") || c.equals("mp2v") || c.equals("mpeg2") || c.contains("mpeg-1/2")) return "MPEG-2";
        if (c.equals("mp4v")) return "MPEG-4";
        if (c.equals("av01") || c.contains("av1")) return "AV1";
        if (c.equals("vp90") || c.equals("vp9")) return "VP9";
        if (c.equals("eac3") || c.equals("ec-3") || c.equals("ec+3") || c.contains("e-ac-3") || c.contains("eac3")) return "E-AC3";
        if (c.equals("a52 ") || c.equals("a52") || c.equals("ac-3") || c.contains("a52") || c.contains("ac-3")) return "AC3";
        if (c.equals("ac-4") || c.equals("ac4") || c.contains("ac-4")) return "AC-4";
        if (c.equals("mlpa") || c.contains("truehd") || c.contains("true-hd")) return "TrueHD";
        if (c.equals("mp4a") || c.equals("aac") || c.contains("aac")) return "AAC";
        if (c.equals("mpga") || c.equals("mp2a") || c.equals("mp3") || c.contains("mpeg audio")) return "MPEG";
        if (c.equals("dts ") || c.equals("dts")) return "DTS";
        if (c.equals("opus")) return "OPUS";
        if (c.equals("dvbs")) return "DVB Sub";
        if (c.equals("telx")) return "Teletext";
        return raw.trim().toUpperCase(Locale.ROOT);
    }

    private static int normalizeHeight(int h) {
        if (h == 1088) return 1080;
        if (h == 544) return 540;
        return h;
    }

    private static String qualityTag(int w, int h) {
        if (h >= 2000 || w >= 3600) return "4K UHD";
        if (h >= 1000 || w >= 1800) return "FHD";
        if (h >= 700 || w >= 1200) return "HD";
        if (h > 0) return "SD";
        return "";
    }

    private static String channelsTag(int ch) {
        if (ch == 1) return "1.0";
        if (ch == 2) return "2.0";
        if (ch == 6) return "5.1";
        if (ch == 8) return "7.1";
        return ch > 0 ? (ch + "ch") : "";
    }

    private static String aspectTag(int w, int h, int sarNum, int sarDen) {
        if (w <= 0 || h <= 0) return "";
        double dar = ((double) w / (double) h);
        if (sarNum > 0 && sarDen > 0) {
            dar = dar * ((double) sarNum / (double) sarDen);
        }
        if (Math.abs(dar - (16.0 / 9.0)) < 0.14) return "16:9";
        if (Math.abs(dar - (4.0 / 3.0)) < 0.14) return "4:3";
        if (dar > 2.15) return "21:9";
        return String.format(Locale.US, "%.2f:1", dar);
    }

    private static float readFloatField(Object obj, String name) {
        try {
            Field f = obj.getClass().getField(name);
            return f.getFloat(obj);
        } catch (Throwable ignored) {
            return 0f;
        }
    }

    private static int readIntField(Object obj, String name) {
        try {
            Field f = obj.getClass().getField(name);
            return f.getInt(obj);
        } catch (Throwable ignored) {
            return -1;
        }
    }

    // === ODCZYT I RENDEROWANIE MENU ŚCIEŻEK AUDIO / NAPISÓW ===
    private static void populateTrackListsUi() {
        audioItems.clear();
        subItems.clear();
        if (mediaPlayer == null) {
            return;
        }

        Map<Integer, IMedia.AudioTrack> audioMeta = new HashMap<Integer, IMedia.AudioTrack>();
        Map<Integer, IMedia.Track> subMeta = new HashMap<Integer, IMedia.Track>();
        IMedia m = null;
        try {
            m = mediaPlayer.getMedia();
            IMedia.Track[] freshTracks = getFreshTracks(m);
            if (freshTracks != null) {
                for (IMedia.Track tr : freshTracks) {
                    if (tr == null) continue;
                    if (tr instanceof IMedia.AudioTrack) {
                        audioMeta.put(tr.id, (IMedia.AudioTrack) tr);
                    } else if (tr.type == IMedia.Track.Type.Text) {
                        subMeta.put(tr.id, tr);
                    }
                }
            }
        } catch (Throwable ignored) {
        } finally {
            if (m != null) {
                try {
                    m.release();
                } catch (Throwable ignored) {
                }
            }
        }

        int curAudio = -1;
        try {
            curAudio = mediaPlayer.getAudioTrack();
        } catch (Throwable ignored) {
        }
        MediaPlayer.TrackDescription[] aTracks = null;
        try {
            aTracks = mediaPlayer.getAudioTracks();
        } catch (Throwable ignored) {
        }

        if (aTracks != null) {
            for (MediaPlayer.TrackDescription td : aTracks) {
                if (td == null || td.id == -1) continue;
                String base = (td.name != null && !td.name.trim().isEmpty()) ? td.name.trim() : ("Audio #" + td.id);
                IMedia.AudioTrack meta = audioMeta.get(td.id);
                if (meta != null) {
                    StringBuilder extra = new StringBuilder();
                    String ac = mapCodecName(meta.codec != null && !meta.codec.isEmpty() ? meta.codec : meta.originalCodec);
                    if (!ac.isEmpty()) extra.append(ac);
                    String ch = channelsTag(meta.channels);
                    if (!ch.isEmpty()) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(ch);
                    }
                    if (meta.bitrate > 0) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(meta.bitrate / 1000).append("k");
                    }
                    if (meta.language != null && !meta.language.trim().isEmpty()
                            && !base.toLowerCase(Locale.ROOT).contains(meta.language.trim().toLowerCase(Locale.ROOT))) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(meta.language.trim().toUpperCase(Locale.ROOT));
                    }
                    if (extra.length() > 0) {
                        base = base + "  (" + extra.toString() + ")";
                    }
                }
                audioItems.add(new TrackItem(td.id, base, td.id == curAudio, true));
            }
        }
        if (audioItems.isEmpty()) {
            audioItems.add(new TrackItem(-1, "Brak dodatkowych ścieżek audio", false, false));
        } else {
            audioItems.add(new TrackItem(-1, "Wyłącz dźwięk (brak ścieżki)", curAudio == -1, true));
        }

        int curSub = -1;
        try {
            curSub = mediaPlayer.getSpuTrack();
        } catch (Throwable ignored) {
        }
        MediaPlayer.TrackDescription[] sTracks = null;
        try {
            sTracks = mediaPlayer.getSpuTracks();
        } catch (Throwable ignored) {
        }

        List<TrackItem> foundSubs = new ArrayList<TrackItem>();
        if (sTracks != null) {
            for (MediaPlayer.TrackDescription td : sTracks) {
                if (td == null || td.id == -1) continue;
                String base = (td.name != null && !td.name.trim().isEmpty()) ? td.name.trim() : ("Napisy #" + td.id);
                IMedia.Track meta = subMeta.get(td.id);
                if (meta != null) {
                    StringBuilder extra = new StringBuilder();
                    String sc = mapCodecName(meta.codec != null && !meta.codec.isEmpty() ? meta.codec : meta.originalCodec);
                    if (!sc.isEmpty()) extra.append(sc);
                    if (meta.language != null && !meta.language.trim().isEmpty()
                            && !base.toLowerCase(Locale.ROOT).contains(meta.language.trim().toLowerCase(Locale.ROOT))) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(meta.language.trim().toUpperCase(Locale.ROOT));
                    }
                    if (extra.length() > 0) {
                        base = base + "  (" + extra.toString() + ")";
                    }
                }
                foundSubs.add(new TrackItem(td.id, base, td.id == curSub, true));
            }
        }
        if (foundSubs.isEmpty()) {
            subItems.add(new TrackItem(-1, "Brak ścieżek napisów w strumieniu", false, false));
        } else {
            subItems.add(new TrackItem(-1, "Wyłącz napisy", curSub == -1, true));
            subItems.addAll(foundSubs);
        }
    }

    private static void renderTrackMenuUi(Activity a) {
        if (trackPanel == null || trackListBox == null) return;

        int audioRealCount = 0;
        for (TrackItem it : audioItems) {
            if (it.selectable && it.id != -1) audioRealCount++;
        }
        int subRealCount = 0;
        for (TrackItem it : subItems) {
            if (it.selectable && it.id != -1) subRealCount++;
        }

        tabAudioBtn.setText("AUDIO (" + audioRealCount + ")");
        tabSubBtn.setText("NAPISY (" + subRealCount + ")");

        boolean framelessTrack = skinFrameless || "glass".equals(skinInfobarStyle);
        if (framelessTrack) {
            int activeAudioFill = Color.argb(82, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent));
            int activeSubFill = Color.argb(82, Color.red(colAccentSec), Color.green(colAccentSec), Color.blue(colAccentSec));
            int idleFill = Color.argb(26, 255, 255, 255);
            if (trackTab == 0) {
                tabAudioBtn.setBackground(makeRoundedBg(activeAudioFill, 0, 0, dp(a, 3)));
                tabAudioBtn.setTextColor(Color.WHITE);
                tabSubBtn.setBackground(makeRoundedBg(idleFill, 0, 0, dp(a, 3)));
                tabSubBtn.setTextColor(Color.rgb(175, 190, 208));
            } else {
                tabSubBtn.setBackground(makeRoundedBg(activeSubFill, 0, 0, dp(a, 3)));
                tabSubBtn.setTextColor(Color.WHITE);
                tabAudioBtn.setBackground(makeRoundedBg(idleFill, 0, 0, dp(a, 3)));
                tabAudioBtn.setTextColor(Color.rgb(175, 190, 208));
            }
        } else if (trackTab == 0) {
            tabAudioBtn.setBackground(makeRoundedBg(Color.rgb(24, 92, 148), Color.rgb(102, 206, 250), Math.max(2, dp(a, 1.3f)), dp(a, 8)));
            tabAudioBtn.setTextColor(Color.WHITE);
            tabSubBtn.setBackground(makeRoundedBg(Color.argb(180, 20, 26, 38), Color.argb(110, 80, 96, 118), 1, dp(a, 8)));
            tabSubBtn.setTextColor(Color.rgb(175, 190, 208));
        } else {
            tabSubBtn.setBackground(makeRoundedBg(Color.rgb(24, 112, 86), Color.rgb(76, 224, 138), Math.max(2, dp(a, 1.3f)), dp(a, 8)));
            tabSubBtn.setTextColor(Color.WHITE);
            tabAudioBtn.setBackground(makeRoundedBg(Color.argb(180, 20, 26, 38), Color.argb(110, 80, 96, 118), 1, dp(a, 8)));
            tabAudioBtn.setTextColor(Color.rgb(175, 190, 208));
        }

        List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
        if (trackSelIdx < 0 || trackSelIdx >= list.size()) {
            trackSelIdx = 0;
        }

        trackListBox.removeAllViews();
        trackRowViews.clear();
        for (int i = 0; i < list.size(); i++) {
            TrackItem item = list.get(i);
            TextView row = makeTv(a, 15f, Color.WHITE, item.active);
            String prefix = item.active ? "●  " : "○  ";
            if (!item.selectable) prefix = "    ";
            row.setText(prefix + item.label);
            row.setPadding(dp(a, 14), dp(a, 10), dp(a, 14), dp(a, 10));
            LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            rlp.setMargins(0, dp(a, 3), 0, dp(a, 3));
            trackListBox.addView(row, rlp);
            trackRowViews.add(row);
        }
        highlightTrackRowsUi(a);
    }

    private static void highlightTrackRowsUi(Activity a) {
        List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
        int accColor = (trackTab == 0) ? Color.rgb(102, 206, 250) : Color.rgb(76, 224, 138);
        int focBg = (trackTab == 0) ? Color.rgb(28, 86, 138) : Color.rgb(24, 104, 78);

        boolean framelessTrack = skinFrameless || "glass".equals(skinInfobarStyle);
        int glassAcc = (trackTab == 0) ? colAccent : colAccentSec;
        for (int i = 0; i < trackRowViews.size() && i < list.size(); i++) {
            TextView row = trackRowViews.get(i);
            TrackItem item = list.get(i);
            if (framelessTrack) {
                if (i == trackSelIdx) {
                    int gfoc = Color.argb(86, Color.red(glassAcc), Color.green(glassAcc), Color.blue(glassAcc));
                    row.setBackground(makeRoundedBg(gfoc, 0, 0, dp(a, 3)));
                    row.setTextColor(Color.WHITE);
                } else if (item.active) {
                    int gact = Color.argb(38, Color.red(glassAcc), Color.green(glassAcc), Color.blue(glassAcc));
                    row.setBackground(makeRoundedBg(gact, 0, 0, dp(a, 3)));
                    row.setTextColor(glassAcc);
                } else {
                    row.setBackground(makeRoundedBg(Color.argb(18, 255, 255, 255), 0, 0, dp(a, 3)));
                    row.setTextColor(item.selectable ? Color.rgb(214, 224, 236) : Color.rgb(138, 150, 166));
                }
            } else if (i == trackSelIdx) {
                row.setBackground(makeRoundedBg(focBg, accColor, Math.max(2, dp(a, 1.5f)), dp(a, 8)));
                row.setTextColor(Color.WHITE);
            } else if (item.active) {
                row.setBackground(makeRoundedBg(Color.argb(180, 18, 38, 52), Color.argb(150, 86, 185, 225), 1, dp(a, 8)));
                row.setTextColor(accColor);
            } else {
                row.setBackground(makeRoundedBg(Color.argb(150, 18, 22, 32), Color.argb(70, 70, 82, 100), 1, dp(a, 8)));
                row.setTextColor(item.selectable ? Color.rgb(210, 220, 232) : Color.rgb(130, 142, 158));
            }
        }
        if (trackScroll != null && trackSelIdx >= 0 && trackSelIdx < trackRowViews.size()) {
            final View target = trackRowViews.get(trackSelIdx);
            trackScroll.post(new Runnable() {
                @Override
                public void run() {
                    int y = Math.max(0, target.getTop() - 40);
                    trackScroll.smoothScrollTo(0, y);
                }
            });
        }
    }

    private static void showTopPillUi(String msg, int durationMs) {
        if (topPill == null || msg == null || msg.isEmpty()) return;
        Activity aPill = getActivity();
        if (aPill != null) {
            boolean flPill = skinFrameless || "glass".equals(skinInfobarStyle);
            topPill.setBackground(makeRoundedBg(
                    flPill ? Color.argb(202, 8, 13, 22) : colInfobarBg,
                    flPill ? 0 : colAccentSec,
                    flPill ? 0 : Math.max(2, dp(aPill, 1.2f)),
                    dp(aPill, flPill ? 3.5f : Math.min(14f, Math.max(6f, skinRadiusDp)))));
        }
        topPill.setText(msg);
        topPill.setVisibility(View.VISIBLE);
        topPill.bringToFront();
        uiHandler.removeCallbacks(hideTopPillRunnable);
        if (durationMs > 0) {
            uiHandler.postDelayed(hideTopPillRunnable, (long) durationMs);
        }
    }

    public static void openTrackMenu(final int startTab) {
        final Activity activity = getActivity();
        if (activity == null || mediaPlayer == null || !active) {
            return;
        }
        customAudioMode = false;
        pendingCustomAudioId = -1;
        trackMenuOpen = true;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureInitUi(activity);
                    if (mediaPlayer == null || !active) {
                        trackMenuOpen = false;
                        return;
                    }
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    if (topPill != null) {
                        topPill.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideTopPillRunnable);
                    }
                    if (trackTitleView != null) {
                        trackTitleView.setText("AUDIO I NAPISY");
                    }
                    populateTrackListsUi();
                    trackTab = (startTab == 1) ? 1 : 0;
                    List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
                    trackSelIdx = 0;
                    for (int i = 0; i < list.size(); i++) {
                        if (list.get(i).active) {
                            trackSelIdx = i;
                            break;
                        }
                    }
                    applySkinStyleUi(activity);
                    renderTrackMenuUi(activity);
                    trackPanel.setVisibility(View.VISIBLE);
                    trackPanel.bringToFront();
                } catch (Throwable t) {
                    trackMenuOpen = false;
                    Log.e(TAG, "openTrackMenu failed", t);
                }
            }
        });
    }

    public static void openCustomAudioMenu(final String titleText, final String itemsJson, final int currentId) {
        final Activity activity = getActivity();
        if (activity == null || mediaPlayer == null || !active || itemsJson == null || itemsJson.isEmpty()) {
            return;
        }
        customAudioMode = true;
        pendingCustomAudioId = -1;
        trackMenuOpen = true;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureInitUi(activity);
                    if (mediaPlayer == null || !active) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        return;
                    }
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    if (topPill != null) {
                        topPill.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideTopPillRunnable);
                    }
                    populateTrackListsUi();
                    audioItems.clear();
                    JSONArray arr = new JSONArray(itemsJson);
                    for (int i = 0; i < arr.length(); i++) {
                        JSONObject obj = arr.optJSONObject(i);
                        if (obj == null) continue;
                        int id = obj.optInt("id", i);
                        String lbl = obj.optString("label", "Audio #" + id);
                        audioItems.add(new TrackItem(id, lbl, id == currentId, true));
                    }
                    if (audioItems.isEmpty()) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        return;
                    }
                    if (trackTitleView != null) {
                        String t = (titleText != null && !titleText.trim().isEmpty()) ? titleText.trim() : "AUDIO I NAPISY";
                        trackTitleView.setText(t);
                    }
                    trackTab = 0;
                    trackSelIdx = 0;
                    for (int i = 0; i < audioItems.size(); i++) {
                        if (audioItems.get(i).active) {
                            trackSelIdx = i;
                            break;
                        }
                    }
                    applySkinStyleUi(activity);
                    renderTrackMenuUi(activity);
                    trackPanel.setVisibility(View.VISIBLE);
                    trackPanel.bringToFront();
                } catch (Throwable t) {
                    trackMenuOpen = false;
                    customAudioMode = false;
                    Log.e(TAG, "openCustomAudioMenu failed", t);
                }
            }
        });
    }

    public static int pollCustomAudioChoice() {
        int v = pendingCustomAudioId;
        pendingCustomAudioId = -1;
        return v;
    }

    public static void closeTrackMenu() {
        trackMenuOpen = false;
        customAudioMode = false;
        pendingCustomAudioId = -1;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (trackPanel != null) {
                    trackPanel.setVisibility(View.GONE);
                }
            }
        });
    }

    public static void moveTrackMenu(final int delta) {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
                if (list.isEmpty()) return;
                trackSelIdx = (trackSelIdx + delta) % list.size();
                if (trackSelIdx < 0) trackSelIdx += list.size();
                highlightTrackRowsUi(activity);
            }
        });
    }

    public static void stepTrackTab(final int delta) {
        toggleTrackTab();
    }

    public static void toggleTrackTab() {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                trackTab = (trackTab == 0) ? 1 : 0;
                List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
                trackSelIdx = 0;
                for (int i = 0; i < list.size(); i++) {
                    if (list.get(i).active) {
                        trackSelIdx = i;
                        break;
                    }
                }
                renderTrackMenuUi(activity);
            }
        });
    }

    public static void confirmTrackMenu() {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        final boolean wasCustomAudio = customAudioMode;
        trackMenuOpen = false;
        customAudioMode = false;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
                    if (mediaPlayer != null && trackSelIdx >= 0 && trackSelIdx < list.size()) {
                        TrackItem item = list.get(trackSelIdx);
                        if (item.selectable) {
                            if (trackTab == 0) {
                                if (wasCustomAudio) {
                                    if (item.id >= 0) {
                                        pendingCustomAudioId = item.id;
                                        showTopPillUi("AUDIO: " + item.label, 2800);
                                    }
                                } else {
                                    mediaPlayer.setAudioTrack(item.id);
                                    showTopPillUi("AUDIO: " + item.label, 2800);
                                }
                            } else {
                                mediaPlayer.setSpuTrack(item.id);
                                showTopPillUi("NAPISY: " + item.label, 2800);
                            }
                        }
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "confirmTrackMenu failed", t);
                } finally {
                    if (trackPanel != null) {
                        trackPanel.setVisibility(View.GONE);
                    }
                    refreshDynamicInfobarUi();
                }
            }
        });
    }

    private static String buildStreamDiagnostics() {
        if (mediaPlayer == null) {
            return ibSourceTag + "  •  Oczekiwanie na strumień...";
        }
        StringBuilder sb = new StringBuilder();
        IMedia m = null;
        try {
            m = mediaPlayer.getMedia();
            IMedia.Track[] freshTracks = getFreshTracks(m);

            IMedia.VideoTrack vt = null;
            IMedia.AudioTrack activeAt = null;
            IMedia.AudioTrack firstAt = null;
            int audioCount = 0;
            int subCount = 0;
            int selAudioId = -1;
            int selSubId = -1;
            int selVideoId = -1;
            try {
                selAudioId = mediaPlayer.getAudioTrack();
                selSubId = mediaPlayer.getSpuTrack();
                selVideoId = mediaPlayer.getVideoTrack();
            } catch (Throwable ignored) {
            }

            IMedia.VideoTrack curVt = null;
            try {
                curVt = mediaPlayer.getCurrentVideoTrack();
            } catch (Throwable ignored) {
            }
            IMedia.VideoTrack exactIdVt = null;
            IMedia.VideoTrack layoutMatchVt = null;
            IMedia.VideoTrack highestVt = null;
            IMedia.VideoTrack anyFpsVt = null;
            IMedia.VideoTrack anyCodecVt = null;
            if (freshTracks != null) {
                for (IMedia.Track tr : freshTracks) {
                    if (tr == null) continue;
                    if (tr instanceof IMedia.VideoTrack) {
                        IMedia.VideoTrack cand = (IMedia.VideoTrack) tr;
                        if (cand.id == selVideoId && selVideoId != -1 && cand.width > 0) {
                            exactIdVt = cand;
                        }
                        if (lastLayoutW > 0 && lastLayoutH > 0
                                && cand.width == lastLayoutW
                                && normalizeHeight(cand.height) == lastLayoutH) {
                            layoutMatchVt = cand;
                        }
                        if (highestVt == null
                                || ((long) cand.width * (long) cand.height > (long) highestVt.width * (long) highestVt.height)) {
                            highestVt = cand;
                        }
                        if (cand.frameRateNum > 0 && cand.frameRateDen > 0) {
                            if (anyFpsVt == null
                                    || ((long) cand.width * (long) cand.height > (long) anyFpsVt.width * (long) anyFpsVt.height)) {
                                anyFpsVt = cand;
                            }
                        }
                        if (anyCodecVt == null
                                && ((cand.codec != null && !cand.codec.isEmpty())
                                    || (cand.originalCodec != null && !cand.originalCodec.isEmpty()))) {
                            anyCodecVt = cand;
                        }
                    } else if (tr instanceof IMedia.AudioTrack) {
                        audioCount++;
                        IMedia.AudioTrack at = (IMedia.AudioTrack) tr;
                        if (firstAt == null) firstAt = at;
                        if (at.id == selAudioId) activeAt = at;
                    } else if (tr.type == IMedia.Track.Type.Text) {
                        subCount++;
                    }
                }
            }

            if (curVt != null && curVt.width > 0 && curVt.height > 0) {
                vt = curVt;
            } else if (layoutMatchVt != null && layoutMatchVt.width > 0) {
                vt = layoutMatchVt;
            } else if (exactIdVt != null) {
                vt = exactIdVt;
            } else if (highestVt != null) {
                vt = highestVt;
            } else {
                vt = curVt;
            }

            if (activeAt == null && selAudioId != -1) {
                activeAt = firstAt;
            }

            int vw = lastLayoutW;
            int vh = lastLayoutH;
            int sarN = lastSarNum;
            int sarD = lastSarDen;
            if (curVt != null && curVt.width > 0 && curVt.height > 0) {
                int cw = curVt.width;
                int ch = normalizeHeight(curVt.height);
                if (vw <= 0 || vh <= 0 || ((long) cw * (long) ch > (long) vw * (long) vh)) {
                    vw = cw;
                    vh = ch;
                }
            }
            if ((vw <= 0 || vh <= 0) && vt != null && vt.width > 0 && vt.height > 0) {
                vw = vt.width;
                vh = normalizeHeight(vt.height);
            }
            if (vt != null && vt.sarNum > 0 && vt.sarDen > 0 && (sarN <= 0 || sarD <= 0)) {
                sarN = vt.sarNum;
                sarD = vt.sarDen;
            }
            if (vw > 0 && vh > 0) {
                vh = normalizeHeight(vh);
                lastVideoW = vw;
                lastVideoH = vh;
            }

            // Odczyt FPS: najpierw aktywny track, potem pozostałe warianty z freshTracks, na końcu pomiar z IMedia.Stats
            IMedia.VideoTrack[] fpsCands = new IMedia.VideoTrack[]{vt, curVt, layoutMatchVt, exactIdVt, highestVt, anyFpsVt};
            for (IMedia.VideoTrack fc : fpsCands) {
                if (fc != null && fc.frameRateNum > 0 && fc.frameRateDen > 0) {
                    double candFps = (double) fc.frameRateNum / (double) fc.frameRateDen;
                    if (candFps > 1.0 && candFps < 240.0) {
                        lastVideoFps = candFps;
                        break;
                    }
                }
            }

            Object vlcStats = fetchVlcStatsObj(m);
            if (vlcStats != null) {
                ingestVlcStats(vlcStats);
                if (lastVideoFps <= 1.0) {
                    sampleVlcFpsFromStats(vlcStats);
                }
            }

            lastResBadge = "";
            lastAspectBadge = "";
            lastVCodecBadge = "";
            lastAudioBadge = "";
            lastSubCountBadge = subCount;
            lastSubActiveBadge = (selSubId != -1);
            if (vw > 0 && vh > 0) {
                String q = qualityTag(vw, vh);
                lastResBadge = !q.isEmpty() ? q : (vw + "x" + vh);
                sb.append(vw).append("x").append(vh);
                if (!q.isEmpty()) sb.append(" ").append(q);
                String ar = aspectTag(vw, vh, sarN, sarD);
                lastAspectBadge = ar;
                if (!ar.isEmpty()) sb.append(" ").append(ar);
            }

            double effFps = getDetectedVideoFps();
            if (effFps > 1.0 && effFps < 240.0) {
                if (sb.length() > 0) sb.append("  •  ");
                if (Math.abs(effFps - Math.rint(effFps)) < 0.05) {
                    sb.append(Math.round(effFps)).append(" fps");
                } else {
                    sb.append(String.format(Locale.US, "%.2f fps", effFps));
                }
            }

            IMedia.VideoTrack codecTrack = vt;
            if (codecTrack == null
                    || ((codecTrack.codec == null || codecTrack.codec.isEmpty())
                        && (codecTrack.originalCodec == null || codecTrack.originalCodec.isEmpty()))) {
                codecTrack = anyCodecVt != null ? anyCodecVt : codecTrack;
            }
            if (codecTrack != null) {
                String vc = mapCodecName(codecTrack.codec != null && !codecTrack.codec.isEmpty() ? codecTrack.codec : codecTrack.originalCodec);
                lastVCodecBadge = vc;
                if (!vc.isEmpty()) {
                    if (sb.length() > 0) sb.append("  •  ");
                    sb.append(vc);
                }
                String rawVc = (codecTrack.codec != null ? codecTrack.codec : "") + " " + (codecTrack.originalCodec != null ? codecTrack.originalCodec : "");
                String lowVc = rawVc.toLowerCase(Locale.ROOT);
                if (lowVc.contains("dvhe") || lowVc.contains("dvh1")) {
                    lastHdrTag = "Dolby Vision";
                } else if (lastHdrTag.isEmpty() && (vh >= 2000 || vw >= 3600) && vc.contains("HEVC")) {
                    lastHdrTag = "HDR";
                }
                if (badgeHdr && !lastHdrTag.isEmpty()) {
                    sb.append("  •  ").append(lastHdrTag);
                }
                int vbr = (vt != null && vt.bitrate > 0) ? vt.bitrate : codecTrack.bitrate;
                if (vbr > 0) {
                    sb.append(String.format(Locale.US, " (%.1f Mbps)", vbr / 1000000.0));
                }
            }

            if (activeAt != null) {
                StringBuilder ab = new StringBuilder();
                String ac = mapCodecName(activeAt.codec != null && !activeAt.codec.isEmpty() ? activeAt.codec : activeAt.originalCodec);
                if (!ac.isEmpty()) ab.append(ac);
                String ch = channelsTag(activeAt.channels);
                if (!ch.isEmpty()) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(ch);
                }
                if (activeAt.rate > 0) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(String.format(Locale.US, "%.0f kHz", activeAt.rate / 1000.0));
                }
                if (activeAt.bitrate > 0) {
                    ab.append(" ").append(activeAt.bitrate / 1000).append("k");
                }
                if (activeAt.language != null && !activeAt.language.trim().isEmpty()) {
                    ab.append(" [").append(activeAt.language.trim().toUpperCase(Locale.ROOT)).append("]");
                }
                if (audioCount > 1) {
                    ab.append(" (").append(audioCount).append(" aud)");
                }
                String rawAc = ((activeAt.codec != null ? activeAt.codec : "") + " "
                        + (activeAt.originalCodec != null ? activeAt.originalCodec : "") + " "
                        + (activeAt.description != null ? activeAt.description : "")).toLowerCase(Locale.ROOT);
                lastAtmosTag = (rawAc.contains("atmos") || rawAc.contains("joc") || rawAc.contains("ec+3")) ? "ATMOS" : "";
                if (badgeAtmos && !lastAtmosTag.isEmpty()) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(lastAtmosTag);
                }
                String aShort = (ac.isEmpty() ? "" : ac) + (ch.isEmpty() ? "" : (ac.isEmpty() ? ch : (" " + ch)));
                lastAudioBadge = aShort;
                if (ab.length() > 0) {
                    if (sb.length() > 0) sb.append("   |   ");
                    sb.append("AUDIO: ").append(ab);
                }
            } else if (selAudioId == -1 && audioCount > 0) {
                lastAtmosTag = "";
                lastAudioBadge = "WYŁ";
                if (sb.length() > 0) sb.append("   |   ");
                sb.append("AUDIO: WYŁ");
            } else {
                lastAtmosTag = "";
            }

            if (subCount > 0) {
                if (sb.length() > 0) sb.append("   |   ");
                sb.append("SUB: ").append(selSubId != -1 ? "WŁ/" : "").append(subCount);
            }

            if (vlcStats != null || seenAnyBytes) {
                float mbps = sampleMeasuredBitrateMbps(vlcStats);
                lastBitrateMbps = mbps;
                if (sb.length() > 0) sb.append("   |   ");
                if (mbps >= 1.0f) {
                    sb.append(String.format(Locale.US, "%.1f Mbps", mbps));
                } else if (mbps >= 0.05f) {
                    sb.append(String.format(Locale.US, "%.0f kbps", mbps * 1000.0f));
                } else {
                    sb.append("0.0 Mbps");
                }
                if (badgeDrop) {
                    if (sb.length() > 0) sb.append("  •  ");
                    sb.append("Drop: ").append(lastVlcLostPics);
                }
            }

            if (badgeHz && currentDisplayHz > 10f) {
                if (sb.length() > 0) sb.append("  •  ");
                sb.append("@").append(Math.round(currentDisplayHz)).append("Hz");
            }
            if (badgeEngine) {
            if (sb.length() > 0) sb.append("   |   ");
            if (isConvertingTo50p()) {
                sb.append("DEINT 50p (").append(deinterlaceShortTag()).append(")  •  ").append(ibSourceTag);
            } else if (streamDeintPipeline && !"off".equals(currentStreamDeintMode)) {
                String dtag = deinterlaceShortTag();
                if (getDetectedVideoFps() <= 0.0 && !dtag.isEmpty()) {
                    sb.append("SW+DEINT (").append(dtag).append(")  •  ").append(ibSourceTag);
                } else {
                    sb.append("SW  •  ").append(ibSourceTag);
                }
            } else {
                sb.append("HW  •  ").append(ibSourceTag);
            }
            }
        } catch (Throwable t) {
            Log.w(TAG, "buildStreamDiagnostics error", t);
        } finally {
            if (m != null) {
                try {
                    m.release();
                } catch (Throwable ignored) {
                }
            }
        }
        return sb.length() > 0 ? sb.toString() : (ibSourceTag + "  •  Analiza strumienia...");
    }

    private static void refreshDynamicInfobarUi() {
        if (infobar == null) return;

        Calendar cal = Calendar.getInstance();
        String dName = PL_DAYS_SHORT[cal.get(Calendar.DAY_OF_WEEK)];
        String mName = PL_MONTHS_SHORT[cal.get(Calendar.MONTH)];
        boolean isMetrixNow = "metrix".equals(skinInfobarStyle) || "glass".equals(skinInfobarStyle);
        if (ibClock != null) {
            if (isMetrixNow) {
                ibClock.setText(String.format(Locale.ROOT, "%02d:%02d:%02d",
                        cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE), cal.get(Calendar.SECOND)));
            } else {
                ibClock.setText(String.format(Locale.ROOT, "%02d:%02d:%02d  •  %s, %d %s",
                        cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE), cal.get(Calendar.SECOND),
                        dName, cal.get(Calendar.DAY_OF_MONTH), mName));
            }
        }
        if (ibClockSub != null && isMetrixNow) {
            ibClockSub.setText(String.format(Locale.ROOT, "%s, %d %s",
                    dName, cal.get(Calendar.DAY_OF_MONTH), mName));
        }

        if (ibLiveBadge != null) {
            float liveRad = (skinFrameless || "glass".equals(skinInfobarStyle)) ? 2.5f : 8f;
            String st = lastStatus != null ? lastStatus : "";
            if (st.contains("BŁĄD")) {
                ibLiveBadge.setText("BŁĄD");
                ibLiveBadge.setBackground(makeRoundedBg(colError, 0, 0, liveRad));
            } else if (pausedState) {
                ibLiveBadge.setText("PAUZA");
                ibLiveBadge.setBackground(makeRoundedBg(colWarning, 0, 0, liveRad));
            } else if (st.contains("Bufor") || st.contains("Łączenie")) {
                ibLiveBadge.setText("BUFOR");
                ibLiveBadge.setBackground(makeRoundedBg(colWarning, 0, 0, liveRad));
            } else if (vodMode) {
                ibLiveBadge.setText(vodBadge);
                ibLiveBadge.setBackground(makeRoundedBg(colAccent, 0, 0, liveRad));
            } else {
                ibLiveBadge.setText("LIVE");
                ibLiveBadge.setBackground(makeRoundedBg(colLiveDot, 0, 0, liveRad));
            }
        }

        if (vodMode) {
            long posMs = getPositionMs();
            long durMs = getDurationMs();
            if (durMs <= 0L && ibNowDurSec > 0L) {
                durMs = ibNowDurSec * 1000L;
            }
            if (ibNowTime != null) {
                ibNowTime.setText(fmtHmsMs(posMs));
            }
            if (durMs > 0L) {
                float frac = Math.max(0f, Math.min(1f, (float) posMs / (float) durMs));
                float wFill = frac * 1000f;
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText(fmtHmsMs(durMs));
                }
            } else {
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("");
                }
            }
        } else {
            long nowSec = System.currentTimeMillis() / 1000L;
            if (ibNowBeginSec > 0L && ibNowDurSec > 0L) {
                long elapsed = Math.max(0L, nowSec - ibNowBeginSec);
                long remSec = Math.max(0L, (ibNowBeginSec + ibNowDurSec) - nowSec);
                int remMin = (int) ((remSec + 59L) / 60L);
                float frac = Math.max(0f, Math.min(1f, (float) elapsed / (float) ibNowDurSec));
                float wFill = frac * 1000f;
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("+" + remMin + " min");
                }
            } else {
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("");
                }
            }
        }

        String diagText = buildStreamDiagnostics();
        if (ibStreamInfo != null) {
            ibStreamInfo.setText(diagText);
        }
        boolean showMetrixBadges = ("metrix".equals(skinInfobarStyle) || "glass".equals(skinInfobarStyle)) && skinIbShowBadgesBar;
        if (ibDeintBadge != null) {
            if (!showMetrixBadges && isConvertingTo50p()) {
                String tag = deinterlaceShortTag();
                ibDeintBadge.setText(tag.isEmpty() ? "25i→50p" : ("25i→50p " + tag));
                ibDeintBadge.setVisibility(View.VISIBLE);
            } else {
                ibDeintBadge.setVisibility(View.GONE);
            }
        }
        if (showMetrixBadges && ibMetrixBadgesBar != null) {
            Activity aRef = getActivity();
            String stTxt = lastStatus != null ? lastStatus : "";
            String stBadge = "LIVE";
            int stBg = colLiveDot;
            int stFg = Color.rgb(10, 22, 16);
            if (stTxt.contains("BŁĄD")) { stBadge = "BŁĄD"; stBg = colError; stFg = Color.WHITE; }
            else if (pausedState) { stBadge = "PAUZA"; stBg = colWarning; stFg = Color.rgb(20, 16, 6); }
            else if (stTxt.contains("Bufor") || stTxt.contains("Łączenie")) { stBadge = "BUFOR"; stBg = colWarning; stFg = Color.rgb(20, 16, 6); }
            else if (vodMode) { stBadge = vodBadge; stBg = colAccent; stFg = Color.rgb(8, 18, 28); }
            setMetrixChip(aRef, mxBadgeStatus, stBadge, stBg, 0, stFg, true);

            boolean isGlassNow = "glass".equals(skinInfobarStyle);
            int chipDark = isGlassNow ? Color.argb(30, 255, 255, 255) : Color.argb(190, 18, 28, 42);
            int chipAccBg = Color.argb(isGlassNow ? 58 : 65, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent));
            int chipSecBg = Color.argb(isGlassNow ? 54 : 60, Color.red(colAccentSec), Color.green(colAccentSec), Color.blue(colAccentSec));
            int chipSlateBd = isGlassNow ? 0 : Color.argb(115, 118, 146, 178);

            setMetrixChip(aRef, mxBadgeRes, lastResBadge, chipAccBg, colAccent, colTextPrimary, badgeResolution && !lastResBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeAspect, lastAspectBadge, chipDark, chipSlateBd, colTextSecondary, badgeResolution && !lastAspectBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeVCodec, lastVCodecBadge, chipSecBg, colAccentSec, colTextPrimary, badgeCodec && !lastVCodecBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeHdr, lastHdrTag, Color.argb(75, 250, 195, 45), colWarning, colWarning, badgeHdr && !lastHdrTag.isEmpty());
            setMetrixChip(aRef, mxBadgeAudio, lastAudioBadge, chipDark, chipSlateBd, colTextPrimary, badgeAudio && !lastAudioBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeAtmos, lastAtmosTag, Color.argb(80, 158, 92, 246), Color.rgb(186, 138, 255), Color.WHITE, badgeAtmos && !lastAtmosTag.isEmpty());

            double detFps = getDetectedVideoFps();
            String fpsHz = "";
            if (badgeFps && detFps > 1.0 && detFps < 240.0) {
                fpsHz = Math.round(isConvertingTo50p() ? 50.0 : detFps) + "fps";
            }
            if (badgeHz && currentDisplayHz > 10f) {
                fpsHz = fpsHz.isEmpty() ? ("@" + Math.round(currentDisplayHz) + "Hz") : (fpsHz + " @" + Math.round(currentDisplayHz) + "Hz");
            }
            setMetrixChip(aRef, mxBadgeFpsHz, fpsHz, chipDark, chipSlateBd, colTextSecondary, !fpsHz.isEmpty());

            String brStr = (lastBitrateMbps >= 1.0f)
                    ? String.format(Locale.US, "%.1f Mbps", lastBitrateMbps)
                    : (lastBitrateMbps >= 0.05f ? String.format(Locale.US, "%.0f kbps", lastBitrateMbps * 1000.0f) : "0.0 Mbps");
            setMetrixChip(aRef, mxBadgeBitrate, brStr, chipDark, colAccent, colAccent, badgeBitrate);

            String engTxt = isConvertingTo50p() ? ("DEINT 50p " + deinterlaceShortTag()).trim()
                    : (streamDeintPipeline ? "VLC SW" : "VLC HW");
            setMetrixChip(aRef, mxBadgeEngine, engTxt, chipAccBg, colAccent, Color.WHITE, badgeEngine);

            int dropCol = (lastVlcLostPics > 0) ? colWarning : colTextSecondary;
            int dropBd = (lastVlcLostPics > 0) ? colWarning : chipSlateBd;
            setMetrixChip(aRef, mxBadgeDrop, "DROP " + lastVlcLostPics, chipDark, dropBd, dropCol, badgeDrop);

            setMetrixChip(aRef, mxBadgeSub, lastSubActiveBadge ? "SUB ON" : ("SUB " + lastSubCountBadge),
                    lastSubActiveBadge ? chipSecBg : chipDark,
                    lastSubActiveBadge ? colLiveDot : chipSlateBd,
                    lastSubActiveBadge ? colLiveDot : colTextMuted,
                    lastSubCountBadge > 0);
            setMetrixChip(aRef, mxBadgeSource, ibSourceTag, chipDark, chipSlateBd, colTextSecondary, !ibSourceTag.isEmpty());
        }
        if (active && inFullscreen) {
            applyRefreshRateSyncUi(getActivity());
        }
    }

    private static void applyPiconUi(String piconPath) {
        if (ibPicon == null || ibPiconWrap == null) return;
        if (!badgePicon || "compact".equals(skinInfobarStyle) || piconPath == null || piconPath.isEmpty()) {
            ibLoadedPiconPath = "";
            ibPicon.setImageBitmap(null);
            ibPiconWrap.setVisibility(View.GONE);
            return;
        }
        if (piconPath.equals(ibLoadedPiconPath) && ibPiconWrap.getVisibility() == View.VISIBLE) {
            return;
        }
        File f = new File(piconPath);
        if (!f.exists() || !f.isFile()) {
            ibLoadedPiconPath = "";
            ibPicon.setImageBitmap(null);
            ibPiconWrap.setVisibility(View.GONE);
            return;
        }
        try {
            Bitmap bmp = BitmapFactory.decodeFile(piconPath);
            if (bmp != null) {
                ibLoadedPiconPath = piconPath;
                ibPicon.setImageBitmap(bmp);
                ibPiconWrap.setVisibility(View.VISIBLE);
            } else {
                ibPiconWrap.setVisibility(View.GONE);
            }
        } catch (Throwable ignored) {
            ibPiconWrap.setVisibility(View.GONE);
        }
    }

    private static int[] applyBoundsUi(final Activity activity, double fx, double fy, double fw, double fh, boolean fullscreen) {
        inFullscreen = fullscreen;
        FrameLayout content = (FrameLayout) activity.findViewById(android.R.id.content);
        int cw = content != null ? content.getWidth() : 0;
        int ch = content != null ? content.getHeight() : 0;
        if (cw <= 0 || ch <= 0) {
            DisplayMetrics dm = activity.getResources().getDisplayMetrics();
            cw = dm.widthPixels;
            ch = dm.heightPixels;
        }

        int left, top, w, h;
        FrameLayout.LayoutParams lp;
        if (fullscreen) {
            left = 0;
            top = 0;
            w = cw;
            h = ch;
            lp = new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT
            );
            lp.gravity = Gravity.TOP | Gravity.LEFT;
        } else {
            left = Math.max(0, (int) Math.round(fx * cw));
            top = Math.max(0, (int) Math.round(fy * ch));
            w = Math.max(2, (int) Math.round(fw * cw));
            h = Math.max(2, (int) Math.round(fh * ch));
            lp = new FrameLayout.LayoutParams(w, h);
            lp.gravity = Gravity.TOP | Gravity.LEFT;
            lp.leftMargin = left;
            lp.topMargin = top;
        }

        videoView.setLayoutParams(lp);
        videoView.setVisibility(View.VISIBLE);
        videoView.bringToFront();
        if (!fullscreen) {
            trackMenuOpen = false;
            customAudioMode = false;
            pendingCustomAudioId = -1;
            if (trackPanel != null) trackPanel.setVisibility(View.GONE);
            if (topPill != null) topPill.setVisibility(View.GONE);
            if (topHudBar != null) {
                topHudBar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hudTickRunnable);
            }
            if (quickZapBar != null) {
                quickZapBar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hideQuickZapRunnable);
            }
            if (infobar != null) {
                infobar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
            }
        } else {
            syncTopHudVisibilityUi();
            if (infobar != null) infobar.bringToFront();
            if (trackPanel != null && trackMenuOpen) trackPanel.bringToFront();
            if (topPill != null) topPill.bringToFront();
        }
        return new int[]{w, h};
    }

    public static void play(final String url, final double fx, final double fy, final double fw, final double fh, final boolean fullscreen) {
        playWithOptions(url, fx, fy, fw, fh, fullscreen, fullscreen);
    }

    public static void playWithOptions(final String url, final double fx, final double fy, final double fw, final double fh,
                                       final boolean fullscreen, final boolean allowDeinterlace) {
        final Activity activity = getActivity();
        if (activity == null || url == null || url.isEmpty()) {
            playbackState = -1;
            lastStatus = "VLC BŁĄD: brak aktywności lub URL";
            return;
        }
        final String reqMode = deinterlaceMode;
        final String uKey = redactUrl(url);
        final boolean wantDeint = fullscreen
                && allowDeinterlace
                && !"off".equals(reqMode)
                && !uhdStreamKeys.contains(uKey);
        final String targetDeintMode = wantDeint ? reqMode : "off";
        final boolean samePipeline = (streamDeintPipeline == wantDeint) && targetDeintMode.equals(currentStreamDeintMode);
        final boolean preSame = url.equals(currentUrl) && active && playbackState == 2 && samePipeline;
        final int reqGen = preSame ? playbackGen : ++playbackGen;
        if (!preSame) {
            playbackState = 1;
            lastStatus = "VLC: Łączenie...";
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (reqGen != playbackGen) {
                        return;
                    }
                    ensureInitUi(activity);
                    boolean samePlaying = url.equals(currentUrl)
                            && active
                            && mediaPlayer != null
                            && mediaPlayer.isPlaying()
                            && (streamDeintPipeline == wantDeint)
                            && targetDeintMode.equals(currentStreamDeintMode);
                    if (!samePlaying) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        pendingCustomAudioId = -1;
                        if (trackPanel != null) trackPanel.setVisibility(View.GONE);
                        if (ibDeintBadge != null) ibDeintBadge.setVisibility(View.GONE);
                        lastVideoW = 0;
                        lastVideoH = 0;
                        lastLayoutW = 0;
                        lastLayoutH = 0;
                        lastSarNum = 0;
                        lastSarDen = 0;
                        resetVlcFpsMeter();
                        lastHdrTag = "";
                        lastAtmosTag = "";
                        lastResBadge = "";
                        lastAspectBadge = "";
                        lastVCodecBadge = "";
                        lastAudioBadge = "";
                        lastSubCountBadge = 0;
                        lastSubActiveBadge = false;
                        lastBitrateMbps = 0f;
                        lastBufferingPct = 0;
                        lastVlcLostPics = 0;
                        clearSignalInfo();
                        if (topHudGraph != null) topHudGraph.clearSamples();
                        appliedSurfaceFrameRate = 0f;
                        playbackState = 1;
                        recreateMediaPlayerUi(reqGen);
                    }

                    int[] wh = applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);

                    IVLCVout vout = mediaPlayer.getVLCVout();
                    if (!vout.areViewsAttached()) {
                        vout.setVideoView(videoView);
                        vout.attachViews(videoLayoutListener);
                    }
                    vout.setWindowSize(wh[0], wh[1]);

                    if (!samePlaying) {
                        currentUrl = url;
                        streamDeintPipeline = wantDeint;
                        currentStreamDeintMode = targetDeintMode;
                        lastStatus = "VLC: Łączenie...";
                        String effectiveUrl = url;
                        boolean isNfsBridge = url.startsWith("e2nfs://");
                        boolean isE2iProxyPre = url.contains("/stream?ref=") || url.contains("/stream/");
                        boolean isHlsPre = isHlsStreamUrl(url);
                        boolean isDirectDvbPre = isDirectEnigmaDvbUrl(url);
                        boolean isVodFilePre = isNfsBridge || vodMode || url.contains("/file?file=");
                        boolean isBurstPre = !isVodFilePre && (isE2iProxyPre || isHlsPre || !isDirectDvbPre);
                        uiHandler.removeCallbacks(vlcBitratePollRunnable);
                        resetBitrateMeter(isBurstPre, isNfsBridge);
                        if (isNfsBridge) {
                            NfsHttpBridge.stopActiveStreams();
                            effectiveUrl = NfsHttpBridge.registerStream(url);
                            Log.i(TAG, "VLC NFS bridge -> " + effectiveUrl);
                        }
                        Media media = new Media(libVlc, Uri.parse(effectiveUrl));
                        if (wantDeint) {
                            // Jawne dekodowanie programowe (avcodec) + filtr deinterlace:
                            // zapewnia prawdziwe 25i->50p także na Amlogic (Mi Box 4K), gdzie OMX nie spada sam na SW.
                            media.setHWDecoderEnabled(false, false);
                            media.addOption(":no-mediacodec-dr");
                            media.addOption(":no-omxil-dr");
                            media.addOption(":deinterlace=1");
                            media.addOption(":deinterlace-mode=" + targetDeintMode);
                            Log.i(TAG, "playWithOptions: SW+DEINT mode=" + targetDeintMode + " fs=" + fullscreen);
                        } else {
                            media.setHWDecoderEnabled(true, false);
                            media.addOption(":mediacodec-dr");
                            media.addOption(":avcodec-fast");
                            Log.i(TAG, "playWithOptions: HW direct mode=" + reqMode + " allowDeint=" + allowDeinterlace + " fs=" + fullscreen);
                        }
                        boolean isE2iProxy = url.contains("/stream?ref=") || url.contains("/stream/");
                        boolean isHls = isHlsStreamUrl(url);
                        boolean isKnownUhd = uhdStreamKeys.contains(uKey);
                        int cacheMs = (isNfsBridge || vodMode) ? 12000 : (isHls ? 5000 : (isKnownUhd ? 4000 : (isE2iProxy ? 2500 : 1800)));
                        lastCacheMs = cacheMs;
                        media.addOption(":network-caching=" + cacheMs);
                        media.addOption(":live-caching=" + cacheMs);
                        if (isNfsBridge || vodMode) {
                            media.addOption(":file-caching=" + cacheMs);
                        }
                        if (isHls) {
                            media.addOption(":adaptive-logic=highest");
                            media.addOption(":http-reconnect");
                            media.addOption(":http-user-agent=Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36");
                        }
                        mediaPlayer.setMedia(media);
                        media.release();
                        mediaPlayer.setScale(0f);
                        mediaPlayer.setAspectRatio(null);
                        mediaPlayer.play();
                        mediaPlayer.setVolume(volume);
                        active = true;
                        if (!isNfsBridge) {
                            uiHandler.removeCallbacks(vlcBitratePollRunnable);
                            uiHandler.postDelayed(vlcBitratePollRunnable, BITRATE_BUCKET_MS);
                        }
                    }
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "VLC WYJĄTEK: " + t.getClass().getSimpleName() + ": " + t.getMessage();
                    Log.e(TAG, "play failed", t);
                }
            }
        });
    }

    public static void setBounds(final double fx, final double fy, final double fw, final double fh, final boolean fullscreen) {
        final Activity activity = getActivity();
        if (activity == null) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (videoView == null || mediaPlayer == null || !active) {
                        return;
                    }
                    int[] wh = applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);
                    IVLCVout vout = mediaPlayer.getVLCVout();
                    if (!vout.areViewsAttached()) {
                        vout.setVideoView(videoView);
                        vout.attachViews(videoLayoutListener);
                    }
                    vout.setWindowSize(wh[0], wh[1]);
                } catch (Throwable t) {
                    Log.e(TAG, "setBounds failed", t);
                }
            }
        });
    }

    public static void showInfobarRich(
            final String chTitle,
            final String nowTime,
            final String nowTitle,
            final long nowBeginSec,
            final long nowDurSec,
            final String nextTime,
            final String nextTitle,
            final String nextDurText,
            final String piconPath,
            final String sourceTag,
            final int durationMs
    ) {
        final Activity activity = getActivity();
        if (activity == null) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureInitUi(activity);
                    if (infobar == null) return;
                    ibNowBeginSec = nowBeginSec;
                    ibNowDurSec = nowDurSec;
                    ibSourceTag = (sourceTag == null || sourceTag.isEmpty()) ? "ENIGMA2" : sourceTag;

                    ibChannel.setText(chTitle == null ? "" : chTitle);
                    ibNowTime.setText(nowTime == null ? "" : nowTime);
                    ibNowTitle.setText((nowTitle == null || nowTitle.isEmpty()) ? "Brak danych EPG" : nowTitle);
                    ibNextTime.setText(nextTime == null ? "" : nextTime);
                    ibNextTitle.setText((nextTitle == null || nextTitle.isEmpty()) ? "Brak kolejnej audycji" : nextTitle);
                    ibNextDur.setText(nextDurText == null ? "" : nextDurText);

                    if (ibHint != null) {
                        ibHint.setText(ibHintText);
                    }
                    applyPiconUi(piconPath);
                    refreshDynamicInfobarUi();

                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    infobar.setVisibility(View.VISIBLE);
                    infobar.bringToFront();

                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    uiHandler.postDelayed(infobarTickRunnable, 500L);
                    if (durationMs > 0) {
                        uiHandler.postDelayed(hideInfobarRunnable, (long) durationMs);
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "showInfobarRich failed", t);
                }
            }
        });
    }

    public static void setInfobarHint(final String hintText) {
        if (hintText != null && !hintText.isEmpty()) {
            ibHintText = hintText;
        }
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (ibHint != null) {
                    ibHint.setText(ibHintText);
                }
            }
        });
    }

    public static void updateInfobarPicon(final String piconPath) {
        final Activity activity = getActivity();
        if (activity == null || piconPath == null || piconPath.isEmpty()) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                applyPiconUi(piconPath);
            }
        });
    }

    public static void showToast(final String title, final String subtitle, final int durationMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                String msg = (title != null && !title.isEmpty()) ? (title + ": " + (subtitle == null ? "" : subtitle)) : (subtitle == null ? "" : subtitle);
                showTopPillUi(msg, durationMs > 0 ? durationMs : 2200);
            }
        });
    }

    public static void hideInfobar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                if (infobar != null) {
                    infobar.setVisibility(View.GONE);
                }
            }
        });
    }

    public static void toggleInfobar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (infobar == null) return;
                if (infobar.getVisibility() == View.VISIBLE) {
                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    infobar.setVisibility(View.GONE);
                } else {
                    if (ibHint != null) {
                        ibHint.setText(ibHintText);
                    }
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    refreshDynamicInfobarUi();
                    infobar.setVisibility(View.VISIBLE);
                    infobar.bringToFront();
                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    uiHandler.postDelayed(infobarTickRunnable, 500L);
                    if (skinInfobarTimeoutMs > 0L) {
                        uiHandler.postDelayed(hideInfobarRunnable, skinInfobarTimeoutMs);
                    }
                }
            }
        });
    }

    public static void setVolume(final int vol) {
        volume = Math.max(0, Math.min(100, vol));
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (mediaPlayer != null) {
                    try {
                        mediaPlayer.setVolume(volume);
                    } catch (Throwable ignored) {
                    }
                }
            }
        });
    }

    public static void hide() {
        trackMenuOpen = false;
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                resetBitrateMeter(false, false);
                try {
                    NfsHttpBridge.stopActiveStreams();
                    if (mediaPlayer != null) {
                        mediaPlayer.stop();
                        IVLCVout vout = mediaPlayer.getVLCVout();
                        if (vout.areViewsAttached()) {
                            vout.detachViews();
                        }
                    }
                    if (videoView != null) videoView.setVisibility(View.GONE);
                    if (infobar != null) infobar.setVisibility(View.GONE);
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    if (topHudBar != null) topHudBar.setVisibility(View.GONE);
                    if (topHudGraph != null) topHudGraph.clearSamples();
                    clearSignalInfo();
                    if (ibDeintBadge != null) ibDeintBadge.setVisibility(View.GONE);
                    if (trackPanel != null) trackPanel.setVisibility(View.GONE);
                    if (topPill != null) topPill.setVisibility(View.GONE);
                } catch (Throwable t) {
                    Log.e(TAG, "hide failed", t);
                }
                active = false;
                inFullscreen = false;
                streamDeintPipeline = false;
                currentStreamDeintMode = "off";
                currentUrl = "";
                lastVideoW = 0;
                lastVideoH = 0;
                lastLayoutW = 0;
                lastLayoutH = 0;
                resetVlcFpsMeter();
                appliedSurfaceFrameRate = 0f;
                pausedState = false;
                pendingSeekMs = -1L;
                lastPosMs = 0L;
                lastDurMs = 0L;
            }
        });
    }

    public static void stopAndRelease() {
        trackMenuOpen = false;
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                resetBitrateMeter(false, false);
                try {
                    if (topHudBar != null) topHudBar.setVisibility(View.GONE);
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    if (topHudGraph != null) topHudGraph.clearSamples();
                    clearSignalInfo();
                    NfsHttpBridge.stopActiveStreams();
                    if (mediaPlayer != null) {
                        mediaPlayer.stop();
                        IVLCVout vout = mediaPlayer.getVLCVout();
                        if (vout.areViewsAttached()) {
                            vout.detachViews();
                        }
                        mediaPlayer.release();
                        mediaPlayer = null;
                    }
                    if (libVlc != null) {
                        libVlc.release();
                        libVlc = null;
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "stopAndRelease failed", t);
                }
                pausedState = false;
                pendingSeekMs = -1L;
                lastPosMs = 0L;
                lastDurMs = 0L;
                active = false;
                inFullscreen = false;
                streamDeintPipeline = false;
                currentStreamDeintMode = "off";
                currentUrl = "";
                lastVideoW = 0;
                lastVideoH = 0;
                lastLayoutW = 0;
                lastLayoutH = 0;
                resetVlcFpsMeter();
                restoreDisplayRefreshRateUi(activity);
            }
        });
    }

    public static void finishApp() {
        trackMenuOpen = false;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                uiHandler.removeCallbacks(hideQuickZapRunnable);
                resetBitrateMeter(false, false);
                try {
                    NfsHttpBridge.shutdown();
                    if (mediaPlayer != null) {
                        mediaPlayer.stop();
                        IVLCVout vout = mediaPlayer.getVLCVout();
                        if (vout.areViewsAttached()) {
                            vout.detachViews();
                        }
                        mediaPlayer.release();
                        mediaPlayer = null;
                    }
                    if (libVlc != null) {
                        libVlc.release();
                        libVlc = null;
                    }
                } catch (Throwable ignored) {
                }
                active = false;
                inFullscreen = false;
                currentUrl = "";
                restoreDisplayRefreshRateUi(activity);
                try {
                    activity.finishAndRemoveTask();
                } catch (Throwable t) {
                    try {
                        activity.finish();
                    } catch (Throwable ignored) {
                    }
                }
                uiHandler.postDelayed(new Runnable() {
                    @Override
                    public void run() {
                        android.os.Process.killProcess(android.os.Process.myPid());
                    }
                }, 120L);
            }
        });
    }
}
"""


TV_EXO_CONTROLLER_JAVA = r"""package org.kivy.android;

import android.app.Activity;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.MediaFormat;
import android.net.Uri;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.text.SpannableStringBuilder;
import android.text.Spanned;
import android.text.TextUtils;
import android.text.style.ForegroundColorSpan;
import android.util.Base64;
import android.util.DisplayMetrics;
import android.util.Log;
import android.util.TypedValue;
import android.view.Display;
import android.view.Gravity;
import android.view.Surface;
import android.view.SurfaceView;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowManager;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

import androidx.media3.common.AudioAttributes;
import androidx.media3.common.C;
import androidx.media3.common.ColorInfo;
import androidx.media3.common.DataReader;
import androidx.media3.common.Format;
import androidx.media3.common.util.ParsableByteArray;
import androidx.media3.common.MediaItem;
import androidx.media3.common.PlaybackException;
import androidx.media3.common.Player;
import androidx.media3.common.TrackGroup;
import androidx.media3.common.TrackSelectionOverride;
import androidx.media3.common.TrackSelectionParameters;
import androidx.media3.common.Tracks;
import androidx.media3.common.VideoSize;
import androidx.media3.common.text.CueGroup;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSpec;
import androidx.media3.datasource.DefaultDataSource;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.datasource.TransferListener;
import androidx.media3.exoplayer.DecoderCounters;
import androidx.media3.exoplayer.DefaultLoadControl;
import androidx.media3.exoplayer.DecoderReuseEvaluation;
import androidx.media3.exoplayer.DefaultRenderersFactory;
import androidx.media3.exoplayer.ExoPlayer;
import androidx.media3.exoplayer.analytics.AnalyticsListener;
import androidx.media3.exoplayer.video.VideoFrameMetadataListener;
import androidx.media3.exoplayer.hls.HlsMediaSource;
import androidx.media3.exoplayer.source.DefaultMediaSourceFactory;
import androidx.media3.exoplayer.source.ProgressiveMediaSource;
import androidx.media3.exoplayer.upstream.DefaultAllocator;
import androidx.media3.exoplayer.trackselection.DefaultTrackSelector;
import androidx.media3.extractor.DefaultExtractorsFactory;
import androidx.media3.extractor.Extractor;
import androidx.media3.extractor.ExtractorInput;
import androidx.media3.extractor.ExtractorOutput;
import androidx.media3.extractor.ExtractorsFactory;
import androidx.media3.extractor.PositionHolder;
import androidx.media3.extractor.SeekMap;
import androidx.media3.extractor.TrackOutput;
import androidx.media3.extractor.ts.DefaultTsPayloadReaderFactory;
import androidx.media3.ui.AspectRatioFrameLayout;
import androidx.media3.ui.SubtitleView;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.File;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.net.HttpURLConnection;
import java.nio.ByteBuffer;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeSet;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;

public class TvExoController {
    private static final String TAG = "TvExoController";

    private static final String[] PL_DAYS_SHORT = {"", "ndz", "pon", "wt", "śr", "czw", "pt", "sob"};
    private static final String[] PL_MONTHS_SHORT = {"sty", "lut", "mar", "kwi", "maj", "cze", "lip", "sie", "wrz", "paź", "lis", "gru"};

    private static class BitrateGraphView extends View {
        private static final int CAPACITY = 120;
        private final float[] samples = new float[CAPACITY];
        private int count = 0;
        private int head = 0;
        private final Paint linePaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint fillPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Paint gridPaint = new Paint();
        private final Paint textPaint = new Paint(Paint.ANTI_ALIAS_FLAG);
        private final Path linePath = new Path();
        private final Path fillPath = new Path();
        private final float density;

        BitrateGraphView(Activity a) {
            super(a);
            density = Math.max(1f, a.getResources().getDisplayMetrics().density);
            linePaint.setStyle(Paint.Style.STROKE);
            linePaint.setStrokeWidth(Math.max(2f, dp(a, 1.5f)));
            fillPaint.setStyle(Paint.Style.FILL);
            gridPaint.setStyle(Paint.Style.STROKE);
            gridPaint.setStrokeWidth(1f);
            gridPaint.setColor(Color.argb(65, 180, 200, 220));
            textPaint.setColor(Color.argb(225, 214, 226, 242));
            textPaint.setTextSize(TypedValue.applyDimension(
                    TypedValue.COMPLEX_UNIT_SP, 10.0f, a.getResources().getDisplayMetrics()));
            setAccentColor(colAccent);
        }

        void setAccentColor(int color) {
            linePaint.setColor(color);
            fillPaint.setColor(Color.argb(68, Color.red(color), Color.green(color), Color.blue(color)));
            invalidate();
        }

        void pushSample(float mbps) {
            float v = (mbps < 0f || Float.isNaN(mbps) || Float.isInfinite(mbps)) ? 0f : mbps;
            samples[head] = v;
            head = (head + 1) % CAPACITY;
            if (count < CAPACITY) count++;
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        }

        void clearSamples() {
            count = 0;
            head = 0;
            if (getVisibility() == View.VISIBLE) {
                invalidate();
            }
        }

        @Override
        protected void onDraw(Canvas canvas) {
            super.onDraw(canvas);
            int w = getWidth();
            int h = getHeight();
            if (w <= 4 || h <= 4) return;

            Paint.FontMetrics fm = textPaint.getFontMetrics();
            float padL = 4f * density;
            float padR = 4f * density;
            float padB = 4f * density;
            float textBaseline = -fm.top + (1.5f * density);
            float padT = textBaseline + fm.bottom + (4f * density);
            float gw = Math.max(1f, w - padL - padR);
            float gh = Math.max(8f * density, h - padT - padB);

            canvas.drawLine(padL, padT, w - padR, padT, gridPaint);
            canvas.drawLine(padL, padT + gh * 0.5f, w - padR, padT + gh * 0.5f, gridPaint);
            canvas.drawLine(padL, h - padB, w - padR, h - padB, gridPaint);

            if (count <= 0) {
                canvas.drawText("Stabilność bitrate (120s): zbieranie danych...", padL + 2f * density, textBaseline, textPaint);
                return;
            }

            float maxVal = 0.5f;
            float sum = 0f;
            int start = (head - count + CAPACITY) % CAPACITY;
            for (int i = 0; i < count; i++) {
                float v = samples[(start + i) % CAPACITY];
                if (v > maxVal) maxVal = v;
                sum += v;
            }
            float avgVal = sum / (float) count;
            float scaleMax = Math.max(1.5f, maxVal * 1.15f);

            linePath.reset();
            fillPath.reset();
            float stepX = (CAPACITY > 1) ? (gw / (float) (CAPACITY - 1)) : gw;
            float offsetX = padL + (CAPACITY - count) * stepX;
            float baseY = h - padB;

            for (int i = 0; i < count; i++) {
                float v = samples[(start + i) % CAPACITY];
                float x = offsetX + i * stepX;
                float y = baseY - (Math.min(v, scaleMax) / scaleMax) * gh;
                if (i == 0) {
                    linePath.moveTo(x, y);
                    fillPath.moveTo(x, baseY);
                    fillPath.lineTo(x, y);
                } else {
                    linePath.lineTo(x, y);
                    fillPath.lineTo(x, y);
                }
            }
            float lastX = offsetX + (count - 1) * stepX;
            if (count == 1) {
                float firstY = baseY - (Math.min(samples[start], scaleMax) / scaleMax) * gh;
                float stubX = Math.max(padL, lastX - Math.max(3f, 2.5f * density));
                linePath.lineTo(stubX, firstY);
                fillPath.lineTo(stubX, firstY);
                fillPath.lineTo(stubX, baseY);
            }
            fillPath.lineTo(lastX, baseY);
            fillPath.close();

            canvas.drawPath(fillPath, fillPaint);
            canvas.drawPath(linePath, linePaint);

            String label = String.format(Locale.US, "Bitrate 120s  •  śr %.1f  /  max %.1f Mbps", avgVal, maxVal);
            canvas.drawText(label, padL + 2f * density, textBaseline, textPaint);
        }
    }

    private static class TrackItem {
        final int groupIndex;
        final int trackIndex;
        final String label;
        final boolean active;
        final boolean selectable;

        TrackItem(int groupIndex, int trackIndex, String label, boolean active, boolean selectable) {
            this.groupIndex = groupIndex;
            this.trackIndex = trackIndex;
            this.label = label;
            this.active = active;
            this.selectable = selectable;
        }
    }

    private static ExoPlayer exoPlayer;
    private static DefaultTrackSelector trackSelector;
    private static FrameLayout videoContainer;
    private static AspectRatioFrameLayout aspectLayout;
    private static SurfaceView videoView;
    private static SubtitleView subtitleView;

    // Infobar Enigma2 (natywny Android overlay nad SurfaceView)
    private static LinearLayout infobar;
    private static TextView ibChannel;
    private static TextView ibEngineBadge;
    private static TextView ibLiveBadge;
    private static TextView ibClock;
    private static TextView ibNowTime;
    private static TextView ibNowTitle;
    private static TextView ibNowRem;
    private static View ibProgFill;
    private static View ibProgEmpty;
    private static TextView ibNextTime;
    private static TextView ibNextTitle;
    private static TextView ibNextDur;
    private static ImageView ibPicon;
    private static FrameLayout ibPiconWrap;
    private static TextView ibStreamInfo;
    private static TextView ibHint;
    private static volatile String ibHintText = "[◄ / MENU] Audio & Napisy   •   [►] EPG   •   [▲ ▼] Kanał   •   [OK] Pasek   •   [WSTECZ] Lista";

    // Nakładka wyboru ścieżki Audio i Napisów
    private static LinearLayout trackPanel;
    private static TextView trackTitleView;
    private static TextView tabAudioBtn;
    private static TextView tabSubBtn;
    private static TextView tabVideoBtn;
    private static ScrollView trackScroll;
    private static LinearLayout trackListBox;
    private static final List<TrackItem> audioItems = new ArrayList<TrackItem>();
    private static final List<TrackItem> subItems = new ArrayList<TrackItem>();
    private static final List<TrackItem> videoModeItems = new ArrayList<TrackItem>();
    private static final List<TextView> trackRowViews = new ArrayList<TextView>();
    private static volatile boolean trackMenuOpen = false;
    private static volatile boolean customAudioMode = false;
    private static volatile int pendingCustomAudioId = -1;
    private static int trackTab = 0;      // 0 = Audio, 1 = Napisy, 2 = Wideo (DV/HDR)
    private static int trackSelIdx = 0;
    private static volatile String hdrPlaybackMode = "auto";     // "auto" (DV/HDR) | "hdr10"
    private static volatile String audioDecodeMode = "auto";     // "auto" (Passthrough/Atmos) | "pcm_ffmpeg"
    private static volatile boolean currentStreamHasDv = false;
    private static volatile int currentStreamDvProfile = -1;
    private static volatile String pendingRestoreAudioId = null;
    private static volatile String pendingRestoreSubId = null;

    // Lekki górny toast
    private static TextView topPill;

    // Skórki natywne v2.5 + Górny pasek HUD telemetrii + Tryb nagrań (VOD)
    private static View ibSep1View;
    private static View ibSep2View;
    private static LinearLayout ibNextRowView;
    private static LinearLayout ibProgBarView;
    private static View ibMetrixAccentBar;
    private static TextView ibClockSub;
    private static LinearLayout ibMetrixBadgesBar;
    private static TextView mxBadgeStatus;
    private static TextView mxBadgeRes;
    private static TextView mxBadgeAspect;
    private static TextView mxBadgeVCodec;
    private static TextView mxBadgeHdr;
    private static TextView mxBadgeAudio;
    private static TextView mxBadgeAtmos;
    private static TextView mxBadgeFpsHz;
    private static TextView mxBadgeBitrate;
    private static TextView mxBadgeEngine;
    private static TextView mxBadgeDrop;
    private static TextView mxBadgeSub;
    private static TextView mxBadgeSource;
    private static View topHudAccentBar;
    private static LinearLayout topHudBar;
    private static TextView topHudText;
    private static volatile String skinInfobarStyle = "classic";
    private static volatile String skinInfobarPiconType = "picon";
    private static volatile long skinInfobarTimeoutMs = 6000L;
    private static volatile boolean skinFrameless = false;
    private static volatile boolean skinHudMatchMetrix = false;
    private static volatile boolean skinHudMatchGlass = false;
    private static volatile float skinIbRadiusDp = -1f;
    private static volatile float skinIbMarginXDp = -1f;
    private static volatile float skinIbMarginBottomDp = -1f;
    private static volatile float skinIbAccentBarDp = 3.0f;
    private static volatile boolean skinIbShowClock = true;
    private static volatile boolean skinIbShowNextEpg = true;
    private static volatile boolean skinIbShowBadgesBar = true;
    private static volatile boolean skinIbShowHint = true;
    private static volatile String lastResBadge = "";
    private static volatile String lastAspectBadge = "";
    private static volatile String lastVCodecBadge = "";
    private static volatile String lastAudioBadge = "";
    private static volatile int lastSubCountBadge = 0;
    private static volatile boolean lastSubActiveBadge = false;
    private static volatile boolean skinTopHudWanted = false;
    private static volatile boolean topHudUserOverride = false;
    private static volatile boolean topHudUserState = false;
    private static volatile float skinRadiusDp = 12f;
    private static volatile float skinOverscanXDp = 0f;
    private static volatile float skinOverscanYDp = 0f;
    private static volatile float skinFontScale = 1.0f;
    private static volatile int colInfobarBg = Color.argb(232, 8, 13, 22);
    private static volatile int colInfobarBorder = Color.argb(175, 86, 196, 245);
    private static volatile int colHudBg = Color.argb(215, 6, 10, 17);
    private static volatile int colAccent = Color.rgb(102, 206, 250);
    private static volatile int colAccentSec = Color.rgb(88, 212, 160);
    private static volatile int colTextPrimary = Color.rgb(245, 248, 252);
    private static volatile int colTextSecondary = Color.rgb(184, 194, 208);
    private static volatile int colTextMuted = Color.rgb(132, 150, 170);
    private static volatile int colLiveDot = Color.rgb(76, 224, 138);
    private static volatile int colError = Color.rgb(225, 72, 72);
    private static volatile int colWarning = Color.rgb(240, 195, 65);
    private static volatile boolean badgePicon = true;
    private static volatile boolean badgeClock = true;
    private static volatile boolean badgeResolution = true;
    private static volatile boolean badgeFps = true;
    private static volatile boolean badgeHz = true;
    private static volatile boolean badgeCodec = true;
    private static volatile boolean badgeBitrate = true;
    private static volatile boolean badgeAudio = true;
    private static volatile boolean badgeDrop = true;
    private static volatile boolean badgeEngine = true;
    // Nakładka telemetrii v2.7 (0=Wył, 1=Mini, 2=Pełna diagnostyka + SNR + Wykres 60s) + Mini-Infobar Zappingu
    private static TextView topHudHealthText;
    private static TextView topHudSignalText;
    private static BitrateGraphView topHudGraph;
    private static volatile int skinHudLevel = 0;
    private static volatile int skinHudPreferredLevel = 2; // 1=Mini HUD, 2=Pełny HUD
    private static volatile int hudUserLevel = -1; // -1 = wg ustawienia startowego, 0=Wył, 1=Mini, 2=Pełna
    private static volatile boolean badgeHdr = true;
    private static volatile boolean badgeAtmos = true;
    private static volatile boolean badgeSignal = true;
    private static volatile boolean badgeBuffer = true;
    private static volatile boolean badgeGraph = true;

    private static volatile int sigSnrPct = -1;
    private static volatile String sigSnrDb = "";
    private static volatile int sigAgcPct = -1;
    private static volatile int sigBer = -1;
    private static volatile String sigTunerInfo = "";
    private static volatile String sigChannelTech = "";
    private static volatile String sigCaInfo = "";
    private static volatile String streamPmtInfo = "";
    private static volatile boolean sigHasData = false;
    private static volatile String pingPrimaryIp = "";
    private static volatile int pingPrimaryMs = -2;
    private static volatile String pingBackupIp = "";
    private static volatile int pingBackupMs = -2;
    private static volatile String pingNasIp = "";
    private static volatile int pingNasMs = -2;

    private static volatile String lastHdrTag = "";
    private static volatile String lastAtmosTag = "";
    private static volatile String sniffedHdrTag = "";
    private static volatile String sniffedAtmosTag = "";
    private static final Set<String> sniffedAtmosTrackKeys = Collections.synchronizedSet(new HashSet<String>());
    private static volatile boolean sniffedBt2020 = false;
    private static volatile String mediaFormatHdrTag = "";
    private static volatile float lastBitrateMbps = 0f;

    private static LinearLayout quickZapBar;
    private static FrameLayout qzPiconWrap;
    private static ImageView qzPicon;
    private static TextView qzChannel;
    private static TextView qzRem;
    private static TextView qzNowTitle;
    private static View qzProgFill;
    private static View qzProgEmpty;
    private static String qzLoadedPiconPath = "";


    private static volatile boolean vodMode = false;
    private static volatile String vodBadge = "REC";
    private static volatile long vodLastProgressPosMs = -1L;
    private static volatile long vodStallSinceMs = 0L;
    private static volatile boolean vodTunnelFallbackUsed = false;
    private static volatile boolean pausedState = false;
    private static volatile long pendingSeekMs = -1L;
    private static volatile long lastPosMs = 0L;
    private static volatile long lastDurMs = 0L;
    private static volatile String afrMode = "auto"; // "off", "auto", "force_50hz"
    private static volatile float currentDisplayHz = 0f;

    // Dane bieżącego infobaru oraz statystyki wideo/audio/sieci
    private static long ibNowBeginSec = 0L;
    private static long ibNowDurSec = 0L;
    private static String ibSourceTag = "ENIGMA2";
    private static String ibLoadedPiconPath = "";

    private static volatile int lastVideoW = 0;
    private static volatile int lastVideoH = 0;
    private static volatile float lastPixelRatio = 1.0f;
    private static volatile double lastVideoFps = 0.0;
    private static volatile double measuredVideoFps = 0.0;
    private static volatile long firstReadyElapsedMs = 0L;
    private static volatile long lastPtsCallbackMs = 0L;
    private static final Object fpsLock = new Object();
    private static final int PTS_WARMUP_FRAMES = 10;
    private static final int PTS_RING_SIZE = 25;
    private static final long[] ptsDeltaRing = new long[PTS_RING_SIZE];
    private static int ptsRingCount = 0;
    private static int ptsRingPos = 0;
    private static int ptsWarmupSeen = 0;
    private static int ptsFramesSinceEval = 0;
    private static volatile long lastFramePtsUs = C.TIME_UNSET;
    private static final int COUNTER_FPS_RING_SIZE = 5;
    private static final double[] counterFpsRing = new double[COUNTER_FPS_RING_SIZE];
    private static int counterFpsCount = 0;
    private static int counterFpsPos = 0;
    private static volatile long lastRenderedSampleCount = -1L;
    private static volatile long lastRenderedSampleMs = 0L;
    private static volatile Format lastVideoFormat = null;
    private static volatile Format lastAudioFormat = null;
    private static volatile long droppedVideoFrames = 0L;
    private static volatile String activeVideoDecoder = "";
    private static volatile String activeAudioDecoder = "";

    // Ciągły pomiar przepływności w oknie przesuwnym (ring buffer 24 × 250 ms = 6 s)
    private static final int BITRATE_BUCKETS = 24;
    private static final long BITRATE_BUCKET_MS = 250L;
    private static final Object bitrateLock = new Object();
    private static final long[] brBucketBytes = new long[BITRATE_BUCKETS];
    private static final long[] brBucketSlot = new long[BITRATE_BUCKETS];
    private static volatile long streamStartElapsedMs = 0L;
    private static volatile boolean currentStreamBurst = false;

    // Śledzenie otwartych połączeń HTTP do natychmiastowego zwalniania tunera Enigma2 (port 8001)
    private static final Object activeSourcesLock = new Object();
    private static final List<DataSource> activeHttpSources = new ArrayList<DataSource>();

    // Tryb tunelowany (Tunneled Playback) oraz ochrona 4K UHD
    private static volatile boolean tunnelingPreferred = false;
    private static volatile boolean streamTunneled = false;
    private static volatile String deinterlaceMode = "off";
    private static final Set<String> uhdStreamKeys = Collections.synchronizedSet(new HashSet<String>());

    // Synchronizacja odświeżania ekranu (Auto 50/60 Hz + Surface.setFrameRate na Android 11+)
    private static volatile boolean autoRefreshRate = true;
    private static volatile int appliedDisplayModeId = 0;
    private static volatile float appliedSurfaceFrameRate = 0f;

    private static volatile String currentUrl = "";
    private static volatile String lastStatus = "";
    private static volatile int playbackState = 0; // 0=idle, 1=connecting/buffering, 2=live, -1=error
    private static volatile int playbackGen = 0;
    private static volatile int initRetryCount = 0;
    private static volatile boolean hasBeenReady = false;
    private static volatile boolean currentStreamHls = false;
    private static volatile boolean currentStreamE2i = false;
    private static volatile long bufferingSinceMs = 0L;
    private static volatile int hlsRecoveryCount = 0;
    private static volatile long hlsRecoveryResetMs = 0L;
    private static volatile int e2iRecoveryCount = 0;
    private static volatile long e2iRecoveryResetMs = 0L;
    private static volatile boolean active = false;
    private static volatile boolean inFullscreen = false;
    private static volatile int volume = 100;

    private static final Handler uiHandler = new Handler(Looper.getMainLooper());
    private static final Runnable hideInfobarRunnable = new Runnable() {
        @Override
        public void run() {
            if (infobar != null) {
                infobar.setVisibility(View.GONE);
            }
            uiHandler.removeCallbacks(infobarTickRunnable);
        }
    };
    private static final Runnable hideTopPillRunnable = new Runnable() {
        @Override
        public void run() {
            if (topPill != null) {
                topPill.setVisibility(View.GONE);
            }
        }
    };
    private static final Runnable infobarTickRunnable = new Runnable() {
        @Override
        public void run() {
            if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                refreshDynamicInfobarUi();
                uiHandler.postDelayed(this, 500L);
            }
        }
    };
    private static final Runnable hideQuickZapRunnable = new Runnable() {
        @Override
        public void run() {
            if (quickZapBar != null) {
                quickZapBar.setVisibility(View.GONE);
            }
        }
    };
    private static final Runnable hudTickRunnable = new Runnable() {
        @Override
        public void run() {
            if (active && inFullscreen) {
                float mbps = sampleBitrateForGraph();
                if (topHudGraph != null) {
                    topHudGraph.pushSample(mbps);
                }
                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                    refreshTopHudUi();
                }
                uiHandler.postDelayed(this, 1000L);
            }
        }
    };
    private static final Runnable fpsVerifyRunnable = new Runnable() {
        @Override
        public void run() {
            if (!active || exoPlayer == null) {
                return;
            }
            if (playbackState == 2) {
                long nowMs = SystemClock.elapsedRealtime();
                // W trybie Tunneled (lub gdy MediaCodec nie wywołuje VideoFrameMetadataListener) okresowo weryfikuj FPS z liczników
                if (nowMs - lastPtsCallbackMs > 2500L) {
                    sampleTunneledFpsFromCounters();
                }
            }
            uiHandler.postDelayed(this, 3000L);
        }
    };
    private static final Runnable hlsStallWatchdogRunnable = new Runnable() {
        @Override
        public void run() {
            if (!active || !currentStreamHls || exoPlayer == null || pausedState || vodMode) {
                bufferingSinceMs = 0L;
                return;
            }
            long nowMs = SystemClock.elapsedRealtime();
            int st = exoPlayer.getPlaybackState();
            if (st == Player.STATE_READY) {
                bufferingSinceMs = 0L;
                if (hlsRecoveryCount > 0 && hlsRecoveryResetMs > 0L && (nowMs - hlsRecoveryResetMs) > 30000L) {
                    hlsRecoveryCount = 0;
                }
            } else if (st == Player.STATE_BUFFERING && hasBeenReady) {
                if (bufferingSinceMs <= 0L) {
                    bufferingSinceMs = nowMs;
                } else if ((nowMs - bufferingSinceMs) >= 9500L) {
                    if (hlsRecoveryCount < 4) {
                        hlsRecoveryCount++;
                        bufferingSinceMs = nowMs;
                        if (hlsRecoveryCount == 1) {
                            Log.w(TAG, "HLS stall detected (>9.5s) -> seekToDefaultPosition + prepare");
                            try {
                                exoPlayer.seekToDefaultPosition();
                                exoPlayer.prepare();
                                exoPlayer.play();
                            } catch (Throwable ignored) {
                            }
                        } else {
                            Log.w(TAG, "HLS repeated stall (#" + hlsRecoveryCount + ") -> soft restart player");
                            scheduleHlsRecoveryUi(playbackGen, "HLS_STALL");
                            return;
                        }
                    }
                }
            }
            uiHandler.postDelayed(this, 2000L);
        }
    };
    private static final Runnable vodStallWatchdogRunnable = new Runnable() {
        @Override
        public void run() {
            if (!active || !vodMode || exoPlayer == null || pausedState) {
                vodStallSinceMs = 0L;
                vodLastProgressPosMs = -1L;
                return;
            }
            long nowMs = SystemClock.elapsedRealtime();
            int st = exoPlayer.getPlaybackState();
            if (st == Player.STATE_READY && hasBeenReady) {
                long posMs = Math.max(0L, exoPlayer.getCurrentPosition());
                long durMs = exoPlayer.getDuration();
                boolean nearEnd = (durMs != C.TIME_UNSET && durMs > 0L && posMs >= durMs - 2500L);
                if (!nearEnd && posMs == vodLastProgressPosMs) {
                    if (vodStallSinceMs <= 0L) {
                        vodStallSinceMs = nowMs;
                    } else if ((nowMs - vodStallSinceMs) >= 5500L) {
                        vodStallSinceMs = 0L;
                        if (streamTunneled && !vodTunnelFallbackUsed) {
                            vodTunnelFallbackUsed = true;
                            final int genSnap = playbackGen;
                            final String recUrl = currentUrl;
                            final long resumeMs = posMs;
                            Log.w(TAG, "VOD tunneled playback stalled at " + posMs + "ms -> switching to EXO HW");
                            showTopPillUi("EXO: Przełączam plik na EXO HW (stabilny)", 2800);
                            releaseExoPlayerUi();
                            streamTunneled = false;
                            pendingSeekMs = resumeMs;
                            uiHandler.postDelayed(new Runnable() {
                                @Override
                                public void run() {
                                    if (genSnap != playbackGen || !active || !recUrl.equals(currentUrl)) return;
                                    try {
                                        Activity act = getActivity();
                                        if (act == null) return;
                                        String[] ua = extractAuthAndCleanUrl(recUrl);
                                        resetFpsAndCounters();
                                        resetBitrateMeter(false);
                                        ExoPlayer p = createExoPlayerUi(act, genSnap, false, ua[1], false, false, false, ua[0]);
                                        p.setVideoSurfaceView(videoView);
                                        p.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                                        p.prepare();
                                        p.play();
                                    } catch (Throwable t) {
                                        playbackState = -1;
                                        lastStatus = "EXO BŁĄD: VOD_FALLBACK";
                                        Log.e(TAG, "VOD HW fallback failed", t);
                                    }
                                }
                            }, 250L);
                            return;
                        }
                    }
                } else {
                    vodLastProgressPosMs = posMs;
                    vodStallSinceMs = 0L;
                }
            } else {
                vodStallSinceMs = 0L;
            }
            uiHandler.postDelayed(this, 2000L);
        }
    };

    private static void resetBitrateMeter(boolean burstMode) {
        synchronized (bitrateLock) {
            for (int i = 0; i < BITRATE_BUCKETS; i++) {
                brBucketBytes[i] = 0L;
                brBucketSlot[i] = -1L;
            }
            streamStartElapsedMs = SystemClock.elapsedRealtime();
            currentStreamBurst = burstMode;
        }
    }

    private static void recordNetworkBytes(int bytes) {
        long nowMs = SystemClock.elapsedRealtime();
        long slot = nowMs / BITRATE_BUCKET_MS;
        int idx = (int) (slot % BITRATE_BUCKETS);
        synchronized (bitrateLock) {
            if (streamStartElapsedMs <= 0L) {
                streamStartElapsedMs = nowMs;
            }
            if (brBucketSlot[idx] != slot) {
                brBucketSlot[idx] = slot;
                brBucketBytes[idx] = 0L;
            }
            brBucketBytes[idx] += (long) bytes;
        }
    }

    private static int extractTargetSidFromUri(Uri uri) {
        if (uri == null) return -1;
        String path = uri.getPath();
        if (path == null) return -1;
        if (path.startsWith("/")) path = path.substring(1);
        String[] parts = path.split(":");
        if (parts.length >= 7) {
            try {
                return Integer.parseInt(parts[3].trim(), 16);
            } catch (Throwable ignored) {
            }
        }
        return -1;
    }

    private static byte[] stripHevcEpb(byte[] data, int off, int len) {
        byte[] tmp = new byte[Math.max(0, len)];
        int outLen = 0;
        int zeros = 0;
        int end = Math.min(data.length, off + len);
        for (int i = off; i < end; i++) {
            int b = data[i] & 0xFF;
            if (zeros >= 2 && b == 0x03) {
                zeros = 0;
                continue;
            }
            tmp[outLen++] = (byte) b;
            zeros = (b == 0) ? (zeros + 1) : 0;
        }
        return Arrays.copyOf(tmp, outLen);
    }

    private static class HevcBitReader {
        private final byte[] d;
        private int bitPos = 0;
        private final int totalBits;

        HevcBitReader(byte[] data) {
            this.d = data;
            this.totalBits = (data != null ? data.length : 0) * 8;
        }

        int readBits(int n) {
            if (n <= 0) return 0;
            if (bitPos + n > totalBits) throw new IllegalStateException("eof");
            int val = 0;
            for (int i = 0; i < n; i++) {
                int bi = bitPos >> 3;
                int shift = 7 - (bitPos & 7);
                val = (val << 1) | ((d[bi] >> shift) & 1);
                bitPos++;
            }
            return val;
        }

        void skipBits(int n) {
            if (n <= 0) return;
            if (bitPos + n > totalBits) throw new IllegalStateException("eof");
            bitPos += n;
        }

        int readUe() {
            int zeros = 0;
            while (readBits(1) == 0) {
                zeros++;
                if (zeros > 30) throw new IllegalStateException("ue");
            }
            if (zeros == 0) return 0;
            return ((1 << zeros) - 1) + readBits(zeros);
        }
    }

    private static int hdrPriority(String tag) {
        if (tag == null || tag.isEmpty()) return 0;
        if ("Dolby Vision".equals(tag)) return 5;
        if ("HDR10+".equals(tag)) return 4;
        if ("HDR10".equals(tag)) return 3;
        if ("HLG".equals(tag)) return 3;
        if ("HDR".equals(tag)) return 1;
        return 1;
    }

    private static void publishSniffedHdr(final int gen, final String tag) {
        if (gen != playbackGen || tag == null || tag.isEmpty()) return;
        if (hdrPriority(tag) <= hdrPriority(sniffedHdrTag)) return;
        sniffedHdrTag = tag;
        if (hdrPriority(tag) > hdrPriority(lastHdrTag)) {
            lastHdrTag = tag;
        }
        Log.i(TAG, "Live bitstream HDR detected: " + tag);
        uiHandler.post(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active) return;
                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                    refreshDynamicInfobarUi();
                }
                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                    refreshTopHudUi();
                }
            }
        });
    }

    private static String audioTrackAtmosSig(Format fmt) {
        if (fmt == null) return "";
        String mime = fmt.sampleMimeType != null ? fmt.sampleMimeType.trim().toLowerCase(Locale.ROOT) : "";
        String lang = (fmt.language != null && !"und".equalsIgnoreCase(fmt.language.trim()))
                ? fmt.language.trim().toLowerCase(Locale.ROOT) : "";
        return mime + "|" + fmt.channelCount + "|" + fmt.sampleRate + "|" + lang;
    }

    private static boolean isTrackSniffedAtmos(Format fmt) {
        if (fmt == null) return false;
        if (fmt.id != null && !fmt.id.isEmpty() && sniffedAtmosTrackKeys.contains("id:" + fmt.id)) {
            return true;
        }
        String sig = audioTrackAtmosSig(fmt);
        if (!sig.isEmpty() && sniffedAtmosTrackKeys.contains("sig:" + sig)) {
            return true;
        }
        return false;
    }

    private static void publishSniffedAtmos(final int gen) {
        publishSniffedAtmosForFormat(gen, null);
    }

    private static void publishSniffedAtmosForFormat(final int gen, final Format fmt) {
        if (gen != playbackGen) return;
        boolean added = false;
        if (fmt != null) {
            if (fmt.id != null && !fmt.id.isEmpty()) {
                if (sniffedAtmosTrackKeys.add("id:" + fmt.id)) added = true;
            }
            String sig = audioTrackAtmosSig(fmt);
            if (!sig.isEmpty()) {
                if (sniffedAtmosTrackKeys.add("sig:" + sig)) added = true;
            }
        } else {
            if (sniffedAtmosTag.isEmpty()) {
                sniffedAtmosTag = "ATMOS";
                added = true;
            }
        }
        if (!added) return;
        Log.i(TAG, "Live bitstream Dolby Atmos detected (track=" + (fmt != null ? (fmt.id + "/" + fmt.sampleMimeType) : "ts") + ")");
        uiHandler.post(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active) return;
                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                    refreshDynamicInfobarUi();
                }
                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                    refreshTopHudUi();
                }
            }
        });
    }

    private static String inspectHevcSpsForHdr(byte[] nal, int nalLen, int gen) {
        if (nalLen < 16) return "";
        try {
            byte[] rbsp = stripHevcEpb(nal, 2, nalLen - 2);
            HevcBitReader br = new HevcBitReader(rbsp);
            br.skipBits(4); // sps_video_parameter_set_id
            int maxSub = br.readBits(3);
            br.skipBits(1); // sps_temporal_id_nesting_flag

            // profile_tier_level(1, maxSub)
            br.skipBits(88);
            br.skipBits(8);
            boolean[] subProf = new boolean[maxSub];
            boolean[] subLvl = new boolean[maxSub];
            for (int i = 0; i < maxSub; i++) {
                subProf[i] = (br.readBits(1) != 0);
                subLvl[i] = (br.readBits(1) != 0);
            }
            if (maxSub > 0) {
                br.skipBits((8 - maxSub) * 2);
            }
            for (int i = 0; i < maxSub; i++) {
                if (subProf[i]) br.skipBits(88);
                if (subLvl[i]) br.skipBits(8);
            }

            br.readUe(); // sps_seq_parameter_set_id
            int chromaIdc = br.readUe();
            if (chromaIdc == 3) br.skipBits(1);
            br.readUe(); // width
            br.readUe(); // height
            if (br.readBits(1) != 0) { // conformance_window_flag
                br.readUe(); br.readUe(); br.readUe(); br.readUe();
            }
            int bitDepthLuma = br.readUe() + 8;
            br.readUe(); // bit_depth_chroma_minus8
            int log2MaxPoc = br.readUe() + 4;
            int subOrd = br.readBits(1);
            for (int i = (subOrd != 0 ? 0 : maxSub); i <= maxSub; i++) {
                br.readUe(); br.readUe(); br.readUe();
            }
            for (int i = 0; i < 6; i++) br.readUe();
            if (br.readBits(1) != 0) { // scaling_list_enabled_flag
                if (br.readBits(1) != 0) { // sps_scaling_list_data_present_flag
                    for (int sizeId = 0; sizeId < 4; sizeId++) {
                        int step = (sizeId == 3) ? 3 : 1;
                        for (int matrixId = 0; matrixId < 6; matrixId += step) {
                            if (br.readBits(1) == 0) {
                                br.readUe();
                            } else {
                                int coefNum = Math.min(64, 1 << (4 + (sizeId << 1)));
                                if (sizeId > 1) br.readUe();
                                for (int k = 0; k < coefNum; k++) br.readUe();
                            }
                        }
                    }
                }
            }
            br.skipBits(2); // amp + sao
            if (br.readBits(1) != 0) { // pcm_enabled_flag
                br.skipBits(8);
                br.readUe(); br.readUe();
                br.skipBits(1);
            }
            int numStRps = br.readUe();
            if (numStRps > 64) return "";
            int[] numNeg = new int[Math.max(1, numStRps)];
            int[] numPos = new int[Math.max(1, numStRps)];
            for (int i = 0; i < numStRps; i++) {
                boolean inter = (i != 0) && (br.readBits(1) != 0);
                if (inter) {
                    br.skipBits(1);
                    br.readUe();
                    int prev = numNeg[i - 1] + numPos[i - 1];
                    int nCnt = 0;
                    for (int j = 0; j <= prev; j++) {
                        int used = br.readBits(1);
                        if (used == 0) used = br.readBits(1);
                        if (used != 0) nCnt++;
                    }
                    numNeg[i] = nCnt;
                    numPos[i] = 0;
                } else {
                    int nn = br.readUe();
                    int np = br.readUe();
                    numNeg[i] = nn;
                    numPos[i] = np;
                    for (int j = 0; j < nn; j++) { br.readUe(); br.skipBits(1); }
                    for (int j = 0; j < np; j++) { br.readUe(); br.skipBits(1); }
                }
            }
            if (br.readBits(1) != 0) { // long_term_ref_pics_present_flag
                int nLt = br.readUe();
                if (nLt > 32) return "";
                for (int i = 0; i < nLt; i++) {
                    br.skipBits(log2MaxPoc + 1);
                }
            }
            br.skipBits(2); // temporal_mvp + strong_intra_smoothing
            if (br.readBits(1) == 0) return ""; // vui_parameters_present_flag
            if (br.readBits(1) != 0) { // aspect_ratio_info_present_flag
                int arIdc = br.readBits(8);
                if (arIdc == 255) br.skipBits(32);
            }
            if (br.readBits(1) != 0) br.skipBits(1); // overscan
            if (br.readBits(1) != 0) { // video_signal_type_present_flag
                br.skipBits(4); // video_format(3) + full_range(1)
                if (br.readBits(1) != 0) { // colour_description_present_flag
                    int cp = br.readBits(8);
                    int tc = br.readBits(8);
                    int mc = br.readBits(8);
                    if (cp == 9 && bitDepthLuma >= 10) {
                        sniffedBt2020 = true;
                    }
                    Log.i(TAG, "HEVC SPS VUI: bitDepth=" + bitDepthLuma + " cp=" + cp + " tc=" + tc + " mc=" + mc);
                    if (tc == 18) {
                        publishSniffedHdr(gen, "HLG");
                        return "HLG";
                    } else if (tc == 16) {
                        publishSniffedHdr(gen, "HDR10");
                        return "HDR10";
                    } else if (cp == 9 && (tc == 14 || tc == 15) && bitDepthLuma >= 10 && mc == 9) {
                        sniffedBt2020 = true;
                    }
                }
            }
        } catch (Throwable ignored) {
        }
        return "";
    }

    private static String inspectHevcSeiForHdr(byte[] nal, int nalLen, int gen) {
        if (nalLen < 5) return "";
        String best = "";
        try {
            byte[] rbsp = stripHevcEpb(nal, 2, nalLen - 2);
            int pos = 0;
            int n = rbsp.length;
            while (pos < n) {
                if ((rbsp[pos] & 0xFF) == 0x80 && pos == n - 1) break;
                int ptype = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) {
                    ptype += 255;
                    pos++;
                }
                if (pos >= n) break;
                ptype += (rbsp[pos++] & 0xFF);
                int psize = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) {
                    psize += 255;
                    pos++;
                }
                if (pos >= n) break;
                psize += (rbsp[pos++] & 0xFF);
                if (psize < 0 || pos + psize > n) break;

                if (ptype == 147 && psize >= 1) {
                    int prefTc = rbsp[pos] & 0xFF;
                    Log.i(TAG, "HEVC SEI 147 (alt_transfer): preferred_transfer_characteristics=" + prefTc);
                    if (prefTc == 18) {
                        publishSniffedHdr(gen, "HLG");
                        if (hdrPriority("HLG") > hdrPriority(best)) best = "HLG";
                    } else if (prefTc == 16) {
                        publishSniffedHdr(gen, "HDR10");
                        if (hdrPriority("HDR10") > hdrPriority(best)) best = "HDR10";
                    }
                } else if (ptype == 4 && psize >= 6) {
                    if ((rbsp[pos] & 0xFF) == 0xB5
                            && (rbsp[pos + 1] & 0xFF) == 0x00
                            && (rbsp[pos + 2] & 0xFF) == 0x3C
                            && (rbsp[pos + 3] & 0xFF) == 0x00
                            && (rbsp[pos + 4] & 0xFF) == 0x01) {
                        publishSniffedHdr(gen, "HDR10+");
                        if (hdrPriority("HDR10+") > hdrPriority(best)) best = "HDR10+";
                    }
                } else if (ptype == 137 || ptype == 144) {
                    Log.i(TAG, "HEVC SEI " + ptype + " (HDR10 static metadata, size=" + psize + ")");
                    publishSniffedHdr(gen, "HDR10");
                    if (hdrPriority("HDR10") > hdrPriority(best)) best = "HDR10";
                }
                pos += psize;
            }
        } catch (Throwable ignored) {
        }
        return best;
    }

    private static int parseDvProfile(String codecs) {
        if (codecs == null || codecs.isEmpty()) return -1;
        String low = codecs.trim().toLowerCase(Locale.ROOT);
        if (!(low.startsWith("dvhe.") || low.startsWith("dvh1.") || low.startsWith("dav1.")
                || low.startsWith("dvav.") || low.startsWith("dva1."))) {
            return -1;
        }
        String[] parts = low.split("\\.");
        if (parts.length >= 2) {
            try {
                return Integer.parseInt(parts[1]);
            } catch (Throwable ignored) {
            }
        }
        return -1;
    }

    private static boolean inspectEac3BufferForAtmos(byte[] buf, int len) {
        if (buf == null || len < 16) return false;
        int limit = len - 8;
        for (int i = 0; i <= limit; i++) {
            if ((buf[i] & 0xFF) == 0x0B && (buf[i + 1] & 0xFF) == 0x77) {
                int frmsiz = (((buf[i + 2] & 0x07) << 8) | (buf[i + 3] & 0xFF));
                int frameLen = (frmsiz + 1) * 2;
                int bsid = (buf[i + 5] >> 3) & 0x1F;
                if (bsid >= 11 && bsid <= 16 && frameLen >= 16 && frameLen <= 4096) {
                    int frameEnd = Math.min(len, i + frameLen);
                    // Skanowanie kontenera EMDF (0x5838 + OAMD/JOC payloadId 14/11) na wszystkich 8 przesunięciach bitowych
                    for (int j = i + 6; j + 6 <= frameEnd; j++) {
                        long b0 = buf[j] & 0xFFL;
                        long b1 = buf[j + 1] & 0xFFL;
                        long b2 = buf[j + 2] & 0xFFL;
                        long b3 = buf[j + 3] & 0xFFL;
                        long b4 = buf[j + 4] & 0xFFL;
                        long b5 = buf[j + 5] & 0xFFL;
                        long b6 = (j + 6 < frameEnd) ? (buf[j + 6] & 0xFFL) : 0L;
                        long w = (b0 << 48) | (b1 << 40) | (b2 << 32) | (b3 << 24) | (b4 << 16) | (b5 << 8) | b6;
                        int remBytes = frameEnd - j;
                        for (int s = 0; s < 8; s++) {
                            int sync = (int) ((w >>> (40 - s)) & 0xFFFFL);
                            if (sync == 0x5838) {
                                int cLen = (int) ((w >>> (24 - s)) & 0xFFFFL);
                                if (cLen >= 4 && cLen <= remBytes) {
                                    int v4 = (int) ((w >>> (16 - s)) & 0xFFL);
                                    int v5 = (int) ((w >>> (8 - s)) & 0xFFL);
                                    int emdfVer = (v4 >> 6) & 0x03;
                                    int keyId = (v4 >> 3) & 0x07;
                                    int payloadId = ((v4 & 0x07) << 2) | ((v5 >> 6) & 0x03);
                                    if (emdfVer == 0 && keyId == 0 && (payloadId == 14 || payloadId == 11)) {
                                        return true;
                                    }
                                }
                            }
                        }
                    }
                    i += Math.max(2, frameLen - 2);
                }
            }
        }
        return false;
    }

    private static boolean inspectTrueHdBufferForAtmos(byte[] buf, int len) {
        if (buf == null || len < 16) return false;
        int limit = len - 16;
        for (int i = 0; i <= limit; i++) {
            // FBA (Dolby TrueHD) major sync word: F8 72 6F BA, signature B7 52 at +8..+9
            if ((buf[i] & 0xFF) == 0xF8
                    && (buf[i + 1] & 0xFF) == 0x72
                    && (buf[i + 2] & 0xFF) == 0x6F
                    && (buf[i + 3] & 0xFF) == 0xBA
                    && (buf[i + 8] & 0xFF) == 0xB7
                    && (buf[i + 9] & 0xFF) == 0x52) {
                int numSubstreams = (buf[i + 13] >> 4) & 0x0F;
                int extSubInfo = buf[i + 14] & 0x03;
                int substreamInfo = buf[i + 15] & 0xFF;
                // TrueHD Atmos niesie 4 substreamy (16-ch FBA presentation) / extended substream info
                if (numSubstreams >= 4 || (numSubstreams >= 3 && (extSubInfo != 0 || (substreamInfo & 0x80) != 0))) {
                    return true;
                }
            }
        }
        return false;
    }

    private static class PmtSnifferDataSource implements DataSource {
        private final DataSource inner;
        private final int gen;
        private int targetSid = -1;
        private boolean pmtDone = false;
        private boolean allDone = false;
        private int bytesScanned = 0;
        // 6 MB = ~2 s strumienia nawet przy 4K UHD 25 Mbps (wcześniejsze 650 KB starczało tylko na ~200 ms!)
        private static final int MAX_SCAN_BYTES = 6000000;

        private final byte[] carry = new byte[188];
        private int carryLen = 0;

        private byte[] patBuf = null;
        private int patLen = 0;
        private int patFilled = 0;
        private final Map<Integer, Integer> pmtPids = new HashMap<Integer, Integer>();
        private int targetPmtPid = -1;

        private byte[] pmtBuf = null;
        private int pmtLen = 0;
        private int pmtFilled = 0;
        private int activePmtPid = -1;

        // Skaner HEVC (SPS/SEI/DV) i E-AC3 (Atmos JOC) z tego samego strumienia MPEG-TS
        private int hevcVideoPid = -1;
        private boolean hevcHdrDone = false;
        private int nalZeroRun = 0;
        private boolean collectingNal = false;
        private int curNalType = -1;
        private final byte[] nalBuf = new byte[1024];
        private int nalFilled = 0;

        private final Set<Integer> eac3AudioPids = new HashSet<Integer>();
        private boolean atmosDone = false;
        private final byte[] audioBuf = new byte[4096];
        private int audioFilled = 0;

        PmtSnifferDataSource(DataSource inner, int gen) {
            this.inner = inner;
            this.gen = gen;
        }

        private void resetState(Uri uri) {
            targetSid = extractTargetSidFromUri(uri);
            pmtDone = false;
            allDone = false;
            bytesScanned = 0;
            carryLen = 0;
            patBuf = null;
            patLen = 0;
            patFilled = 0;
            pmtPids.clear();
            targetPmtPid = -1;
            pmtBuf = null;
            pmtLen = 0;
            pmtFilled = 0;
            activePmtPid = -1;
            hevcVideoPid = -1;
            hevcHdrDone = false;
            nalZeroRun = 0;
            collectingNal = false;
            curNalType = -1;
            nalFilled = 0;
            eac3AudioPids.clear();
            atmosDone = false;
            audioFilled = 0;
        }

        @Override
        public void addTransferListener(TransferListener transferListener) {
            inner.addTransferListener(transferListener);
        }

        @Override
        public long open(DataSpec dataSpec) throws IOException {
            if (gen == playbackGen && dataSpec != null) {
                resetState(dataSpec.uri);
            }
            return inner.open(dataSpec);
        }

        @Override
        public int read(byte[] buffer, int offset, int length) throws IOException {
            int n = inner.read(buffer, offset, length);
            if (n > 0 && !allDone && gen == playbackGen) {
                try {
                    feedBytes(buffer, offset, n);
                } catch (Throwable ignored) {
                    allDone = true;
                }
            }
            return n;
        }

        @Override
        public Uri getUri() {
            return inner.getUri();
        }

        @Override
        public Map<String, List<String>> getResponseHeaders() {
            return inner.getResponseHeaders();
        }

        @Override
        public void close() throws IOException {
            inner.close();
        }

        private void checkAllDone() {
            if (!pmtDone) return;
            boolean needHevc = (hevcVideoPid >= 0 && !hevcHdrDone);
            boolean needAudio = (!eac3AudioPids.isEmpty() && !atmosDone);
            if (!needHevc && !needAudio) {
                allDone = true;
            }
        }

        private void feedBytes(byte[] buf, int off, int len) {
            bytesScanned += len;
            int pos = off;
            int end = off + len;

            if (carryLen > 0) {
                int need = 188 - carryLen;
                if (len < need) {
                    System.arraycopy(buf, off, carry, carryLen, len);
                    carryLen += len;
                    return;
                }
                System.arraycopy(buf, off, carry, carryLen, need);
                carryLen = 0;
                if ((carry[0] & 0xFF) == 0x47) {
                    processTsPacket(carry, 0);
                    pos = off + need;
                } else {
                    pos = off;
                }
            }

            while (!allDone && pos + 188 <= end) {
                if ((buf[pos] & 0xFF) != 0x47) {
                    pos++;
                    continue;
                }
                if (pos + 376 <= end && (buf[pos + 188] & 0xFF) != 0x47) {
                    pos++;
                    continue;
                }
                processTsPacket(buf, pos);
                pos += 188;
            }

            if (!allDone && pos < end) {
                int rem = end - pos;
                if (rem > 0 && rem < 188 && (buf[pos] & 0xFF) == 0x47) {
                    System.arraycopy(buf, pos, carry, 0, rem);
                    carryLen = rem;
                }
            }
            if (!allDone && bytesScanned >= MAX_SCAN_BYTES) {
                flushCurrentNal();
                allDone = true;
            }
        }

        private void processTsPacket(byte[] pkt, int p) {
            int pid = ((pkt[p + 1] & 0x1F) << 8) | (pkt[p + 2] & 0xFF);
            boolean pusi = (pkt[p + 1] & 0x40) != 0;
            int afc = (pkt[p + 3] >> 4) & 3;
            if ((afc & 1) == 0) return;
            int payOff = p + 4;
            if ((afc & 2) != 0) {
                int afLen = pkt[p + 4] & 0xFF;
                payOff = p + 5 + afLen;
            }
            int pktEnd = p + 188;
            if (payOff >= pktEnd) return;

            if (!pmtDone) {
                if (pid == 0 && pmtPids.isEmpty()) {
                    if (pusi) {
                        int ptr = pkt[payOff] & 0xFF;
                        int s = payOff + 1 + ptr;
                        if (s + 3 <= pktEnd && (pkt[s] & 0xFF) == 0x00) {
                            patLen = 3 + (((pkt[s + 1] & 0x0F) << 8) | (pkt[s + 2] & 0xFF));
                            if (patLen >= 12 && patLen <= 4096) {
                                patBuf = new byte[patLen];
                                int take = Math.min(patLen, pktEnd - s);
                                System.arraycopy(pkt, s, patBuf, 0, take);
                                patFilled = take;
                            }
                        }
                    } else if (patBuf != null && patFilled < patLen) {
                        int take = Math.min(patLen - patFilled, pktEnd - payOff);
                        System.arraycopy(pkt, payOff, patBuf, patFilled, take);
                        patFilled += take;
                    }
                    if (patBuf != null && patFilled >= patLen) {
                        parsePat(patBuf, patLen);
                        patBuf = null;
                        patLen = 0;
                        patFilled = 0;
                    }
                    return;
                }

                if (!pmtPids.isEmpty()) {
                    boolean pidMatches = (targetPmtPid >= 0) ? (pid == targetPmtPid) : pmtPids.containsKey(pid);
                    if (pidMatches) {
                        if (pusi) {
                            int ptr = pkt[payOff] & 0xFF;
                            int s = payOff + 1 + ptr;
                            if (s + 3 <= pktEnd && (pkt[s] & 0xFF) == 0x02) {
                                pmtLen = 3 + (((pkt[s + 1] & 0x0F) << 8) | (pkt[s + 2] & 0xFF));
                                if (pmtLen >= 16 && pmtLen <= 4096) {
                                    pmtBuf = new byte[pmtLen];
                                    activePmtPid = pid;
                                    int take = Math.min(pmtLen, pktEnd - s);
                                    System.arraycopy(pkt, s, pmtBuf, 0, take);
                                    pmtFilled = take;
                                }
                            }
                        } else if (pmtBuf != null && pid == activePmtPid && pmtFilled < pmtLen) {
                            int take = Math.min(pmtLen - pmtFilled, pktEnd - payOff);
                            System.arraycopy(pkt, payOff, pmtBuf, pmtFilled, take);
                            pmtFilled += take;
                        }

                        if (pmtBuf != null && pmtFilled >= pmtLen) {
                            parsePmt(pmtBuf, pmtLen);
                            pmtBuf = null;
                            pmtLen = 0;
                            pmtFilled = 0;
                        }
                        return;
                    }
                }
                return;
            }

            if (hevcVideoPid >= 0 && pid == hevcVideoPid && !hevcHdrDone) {
                int start = payOff;
                if (pusi && start + 9 <= pktEnd
                        && (pkt[start] & 0xFF) == 0x00
                        && (pkt[start + 1] & 0xFF) == 0x00
                        && (pkt[start + 2] & 0xFF) == 0x01) {
                    int pesHdrLen = pkt[start + 8] & 0xFF;
                    start += 9 + pesHdrLen;
                }
                if (start < pktEnd) {
                    feedHevcPayload(pkt, start, pktEnd);
                }
                return;
            }

            if (!atmosDone && eac3AudioPids.contains(pid)) {
                int start = payOff;
                if (pusi && start + 9 <= pktEnd
                        && (pkt[start] & 0xFF) == 0x00
                        && (pkt[start + 1] & 0xFF) == 0x00
                        && (pkt[start + 2] & 0xFF) == 0x01) {
                    int pesHdrLen = pkt[start + 8] & 0xFF;
                    start += 9 + pesHdrLen;
                }
                if (start < pktEnd) {
                    feedEac3Payload(pkt, start, pktEnd);
                }
            }
        }

        private void flushCurrentNal() {
            if (!collectingNal) return;
            collectingNal = false;
            if (nalFilled >= 3) {
                if (curNalType == 33) {
                    inspectHevcSpsForHdr(nalBuf, nalFilled, gen);
                } else if (curNalType == 39 || curNalType == 40) {
                    inspectHevcSeiForHdr(nalBuf, nalFilled, gen);
                }
                if (hdrPriority(sniffedHdrTag) >= 3) {
                    hevcHdrDone = true;
                    checkAllDone();
                }
            }
            nalFilled = 0;
            curNalType = -1;
        }

        private void feedHevcPayload(byte[] pkt, int start, int end) {
            for (int i = start; i < end && !hevcHdrDone; i++) {
                int b = pkt[i] & 0xFF;
                if (nalZeroRun >= 2 && b == 0x01) {
                    if (collectingNal) {
                        int trim = Math.min(nalFilled, nalZeroRun);
                        nalFilled -= trim;
                        flushCurrentNal();
                    }
                    nalZeroRun = 0;
                    if (i + 1 < end) {
                        int hdr0 = pkt[i + 1] & 0xFF;
                        int nalType = (hdr0 >> 1) & 0x3F;
                        if (nalType == 62) {
                            publishSniffedHdr(gen, "Dolby Vision");
                            hevcHdrDone = true;
                            checkAllDone();
                            return;
                        } else if (nalType == 33 || nalType == 39 || nalType == 40) {
                            collectingNal = true;
                            curNalType = nalType;
                            nalFilled = 0;
                        }
                    } else {
                        collectingNal = true;
                        curNalType = -2;
                        nalFilled = 0;
                    }
                    continue;
                }
                if (collectingNal) {
                    if (curNalType == -2) {
                        int nalType = (b >> 1) & 0x3F;
                        if (nalType == 62) {
                            publishSniffedHdr(gen, "Dolby Vision");
                            collectingNal = false;
                            hevcHdrDone = true;
                            checkAllDone();
                            return;
                        } else if (nalType == 33 || nalType == 39 || nalType == 40) {
                            curNalType = nalType;
                            nalBuf[nalFilled++] = (byte) b;
                        } else {
                            collectingNal = false;
                            curNalType = -1;
                        }
                    } else if (nalFilled < nalBuf.length) {
                        nalBuf[nalFilled++] = (byte) b;
                    } else {
                        flushCurrentNal();
                    }
                }
                if (b == 0) {
                    if (nalZeroRun < 3) nalZeroRun++;
                } else {
                    nalZeroRun = 0;
                }
            }
        }

        private void feedEac3Payload(byte[] pkt, int start, int end) {
            int take = Math.min(end - start, audioBuf.length - audioFilled);
            if (take > 0) {
                System.arraycopy(pkt, start, audioBuf, audioFilled, take);
                audioFilled += take;
            }
            if (audioFilled >= 2048 || take < (end - start)) {
                if (inspectEac3BufferForAtmos(audioBuf, audioFilled)) {
                    publishSniffedAtmos(gen);
                    atmosDone = true;
                    checkAllDone();
                } else {
                    int keep = Math.min(256, audioFilled);
                    System.arraycopy(audioBuf, audioFilled - keep, audioBuf, 0, keep);
                    audioFilled = keep;
                }
            }
        }

        private void parsePat(byte[] s, int len) {
            int limit = len - 4;
            for (int i = 8; i + 4 <= limit; i += 4) {
                int prog = ((s[i] & 0xFF) << 8) | (s[i + 1] & 0xFF);
                int ppid = ((s[i + 2] & 0x1F) << 8) | (s[i + 3] & 0xFF);
                if (prog != 0 && ppid > 0) {
                    pmtPids.put(ppid, prog);
                    if (targetSid > 0 && prog == targetSid) {
                        targetPmtPid = ppid;
                    }
                }
            }
            if (targetPmtPid < 0 && pmtPids.size() == 1) {
                targetPmtPid = pmtPids.keySet().iterator().next();
            }
        }

        private void scanCaDescriptors(byte[] d, int start, int end, Set<String> out) {
            int j = start;
            while (j + 2 <= end) {
                int tag = d[j] & 0xFF;
                int dlen = d[j + 1] & 0xFF;
                if (j + 2 + dlen > end) break;
                if (tag == 0x09 && dlen >= 4) {
                    int caid = ((d[j + 2] & 0xFF) << 8) | (d[j + 3] & 0xFF);
                    int ecmpid = ((d[j + 4] & 0x1F) << 8) | (d[j + 5] & 0xFF);
                    out.add(String.format(Locale.ROOT, "%04X:%04X", caid, ecmpid));
                }
                j += 2 + dlen;
            }
        }

        private boolean hasEsDescriptor(byte[] d, int start, int end, int targetTag) {
            int j = start;
            while (j + 2 <= end) {
                int tag = d[j] & 0xFF;
                int dlen = d[j + 1] & 0xFF;
                if (j + 2 + dlen > end) break;
                if (tag == targetTag) return true;
                j += 2 + dlen;
            }
            return false;
        }

        private void parsePmt(byte[] s, int len) {
            int progInfoLen = ((s[10] & 0x0F) << 8) | (s[11] & 0xFF);
            int limit = len - 4;
            if (12 + progInfoLen > limit) return;
            TreeSet<String> caPairs = new TreeSet<String>();
            scanCaDescriptors(s, 12, 12 + progInfoLen, caPairs);
            int i = 12 + progInfoLen;
            while (i + 5 <= limit) {
                int streamType = s[i] & 0xFF;
                int esPid = ((s[i + 1] & 0x1F) << 8) | (s[i + 2] & 0xFF);
                int esInfoLen = ((s[i + 3] & 0x0F) << 8) | (s[i + 4] & 0xFF);
                int esEnd = Math.min(limit, i + 5 + esInfoLen);
                scanCaDescriptors(s, i + 5, esEnd, caPairs);

                if (streamType == 0x24 && hevcVideoPid < 0) {
                    hevcVideoPid = esPid;
                    if (hasEsDescriptor(s, i + 5, esEnd, 0xB0)) {
                        publishSniffedHdr(gen, "Dolby Vision");
                        hevcHdrDone = true;
                    }
                } else if (streamType == 0x87
                        || (streamType == 0x06 && hasEsDescriptor(s, i + 5, esEnd, 0x7A))) {
                    eac3AudioPids.add(esPid);
                }
                i = i + 5 + esInfoLen;
            }
            if (gen == playbackGen) {
                if (caPairs.isEmpty()) {
                    streamPmtInfo = "FTA";
                } else {
                    StringBuilder sb = new StringBuilder();
                    for (String item : caPairs) {
                        if (sb.length() > 0) sb.append(",");
                        sb.append(item);
                    }
                    streamPmtInfo = sb.toString();
                }
                Log.i(TAG, "Live PMT detected (sid=" + targetSid + ", hevcPid=" + hevcVideoPid
                        + ", eac3Pids=" + eac3AudioPids.size() + "): " + streamPmtInfo);
            }
            pmtDone = true;
            checkAllDone();
        }
    }

    private static int hdrTagToColorTransfer(String tag) {
        if ("HLG".equals(tag)) return C.COLOR_TRANSFER_HLG;
        if ("HDR10".equals(tag) || "HDR10+".equals(tag) || "Dolby Vision".equals(tag)) return C.COLOR_TRANSFER_ST2084;
        return Format.NO_VALUE;
    }

    private static class HdrFixingExtractor implements Extractor {
        private final Extractor delegate;
        private final int gen;
        private final boolean allowVideoPatch;

        HdrFixingExtractor(Extractor delegate, int gen, boolean allowVideoPatch) {
            this.delegate = delegate;
            this.gen = gen;
            this.allowVideoPatch = allowVideoPatch;
        }

        @Override
        public boolean sniff(ExtractorInput input) throws IOException {
            return delegate.sniff(input);
        }

        @Override
        public void init(ExtractorOutput output) {
            delegate.init(new HdrFixingExtractorOutput(output, gen, allowVideoPatch));
        }

        @Override
        public int read(ExtractorInput input, PositionHolder seekPosition) throws IOException {
            return delegate.read(input, seekPosition);
        }

        @Override
        public void seek(long position, long timeUs) {
            delegate.seek(position, timeUs);
        }

        @Override
        public void release() {
            delegate.release();
        }

        @Override
        public Extractor getUnderlyingImplementation() {
            return delegate.getUnderlyingImplementation();
        }
    }

    private static class HdrFixingExtractorOutput implements ExtractorOutput {
        private final ExtractorOutput delegate;
        private final int gen;
        private final boolean allowVideoPatch;

        HdrFixingExtractorOutput(ExtractorOutput delegate, int gen, boolean allowVideoPatch) {
            this.delegate = delegate;
            this.gen = gen;
            this.allowVideoPatch = allowVideoPatch;
        }

        @Override
        public TrackOutput track(int id, int type) {
            TrackOutput out = delegate.track(id, type);
            if (type == C.TRACK_TYPE_VIDEO || type == C.TRACK_TYPE_AUDIO) {
                return new HdrFixingTrackOutput(out, type, gen, allowVideoPatch);
            }
            return out;
        }

        @Override
        public void endTracks() {
            delegate.endTracks();
        }

        @Override
        public void seekMap(SeekMap seekMap) {
            delegate.seekMap(seekMap);
        }
    }

    private static class HdrFixingTrackOutput implements TrackOutput {
        private final TrackOutput delegate;
        private final int trackType;
        private final int gen;
        private final boolean allowVideoPatch;
        private Format lastOriginalFormat = null;
        private boolean isHevcVideo = false;
        private boolean isEac3Audio = false;
        private boolean isTrueHdAudio = false;
        private int detectedTransfer = Format.NO_VALUE;
        private String detectedHdrTag = "";
        private boolean formatAlreadyHasHdr = false;
        private boolean formatUpgraded = false;
        private boolean pendingFormatUpgrade = false;
        private int videoFramesScanned = 0;
        private int audioFramesScanned = 0;
        private boolean scanStopped = false;

        private int zeroRun = 0;
        private boolean collectingNal = false;
        private int curNalType = -1;
        private final byte[] nalBuf = new byte[1024];
        private int nalFilled = 0;

        private final byte[] audioBuf = new byte[8192];
        private int audioFilled = 0;
        private final byte[] readScratch = new byte[4096];
        private final ParsableByteArray scratchPba = new ParsableByteArray();

        HdrFixingTrackOutput(TrackOutput delegate, int trackType, int gen, boolean allowVideoPatch) {
            this.delegate = delegate;
            this.trackType = trackType;
            this.gen = gen;
            this.allowVideoPatch = allowVideoPatch;
        }

        private Format buildUpgradedFormat(Format base, int transfer) {
            ColorInfo baseCi = base.colorInfo;
            ColorInfo.Builder cb = (baseCi != null) ? baseCi.buildUpon() : new ColorInfo.Builder();
            cb.setColorSpace(C.COLOR_SPACE_BT2020);
            if (baseCi == null || baseCi.colorRange == Format.NO_VALUE) {
                cb.setColorRange(C.COLOR_RANGE_LIMITED);
            }
            cb.setColorTransfer(transfer);
            return base.buildUpon().setColorInfo(cb.build()).build();
        }

        private void onLocalHdr(String tag) {
            if (tag == null || tag.isEmpty()) return;
            if (hdrPriority(tag) > hdrPriority(detectedHdrTag)) {
                detectedHdrTag = tag;
            }
            publishSniffedHdr(gen, tag);
            int tr = hdrTagToColorTransfer(tag);
            if (tr != Format.NO_VALUE) {
                if (detectedTransfer == Format.NO_VALUE
                        || (tr == C.COLOR_TRANSFER_ST2084 && ("HDR10+".equals(tag) || "Dolby Vision".equals(tag)))) {
                    detectedTransfer = tr;
                    if (!formatAlreadyHasHdr && !formatUpgraded) {
                        pendingFormatUpgrade = true;
                    }
                }
            }
        }

        private void flushNal() {
            if (!collectingNal) return;
            collectingNal = false;
            if (nalFilled >= 3) {
                String res = "";
                if (curNalType == 33) {
                    res = inspectHevcSpsForHdr(nalBuf, nalFilled, gen);
                } else if (curNalType == 39 || curNalType == 40) {
                    res = inspectHevcSeiForHdr(nalBuf, nalFilled, gen);
                }
                if (res != null && !res.isEmpty()) {
                    onLocalHdr(res);
                }
            }
            nalFilled = 0;
            curNalType = -1;
        }

        private void scanHevcAnnexB(byte[] arr, int start, int end) {
            for (int i = start; i < end && !scanStopped; i++) {
                int b = arr[i] & 0xFF;
                if (zeroRun >= 2 && b == 0x01) {
                    if (collectingNal) {
                        int trim = Math.min(nalFilled, zeroRun);
                        nalFilled -= trim;
                        flushNal();
                    }
                    zeroRun = 0;
                    if (i + 1 < end) {
                        int hdr0 = arr[i + 1] & 0xFF;
                        int nalType = (hdr0 >> 1) & 0x3F;
                        if (nalType == 62) {
                            onLocalHdr("Dolby Vision");
                            scanStopped = true;
                            return;
                        } else if (nalType == 33 || nalType == 39 || nalType == 40) {
                            collectingNal = true;
                            curNalType = nalType;
                            nalFilled = 0;
                        }
                    } else {
                        collectingNal = true;
                        curNalType = -2;
                        nalFilled = 0;
                    }
                    continue;
                }
                if (collectingNal) {
                    if (curNalType == -2) {
                        int nalType = (b >> 1) & 0x3F;
                        if (nalType == 62) {
                            onLocalHdr("Dolby Vision");
                            collectingNal = false;
                            scanStopped = true;
                            return;
                        } else if (nalType == 33 || nalType == 39 || nalType == 40) {
                            curNalType = nalType;
                            nalBuf[nalFilled++] = (byte) b;
                        } else {
                            collectingNal = false;
                            curNalType = -1;
                        }
                    } else if (nalFilled < nalBuf.length) {
                        nalBuf[nalFilled++] = (byte) b;
                    } else {
                        flushNal();
                    }
                }
                if (b == 0) {
                    if (zeroRun < 3) zeroRun++;
                } else {
                    zeroRun = 0;
                }
            }
        }

        private void scanAtmosAudio(byte[] arr, int start, int end) {
            int take = Math.min(end - start, audioBuf.length - audioFilled);
            if (take > 0) {
                System.arraycopy(arr, start, audioBuf, audioFilled, take);
                audioFilled += take;
            }
            if (audioFilled >= 1024 || take < (end - start)) {
                boolean found = isTrueHdAudio
                        ? inspectTrueHdBufferForAtmos(audioBuf, audioFilled)
                        : inspectEac3BufferForAtmos(audioBuf, audioFilled);
                if (found) {
                    publishSniffedAtmosForFormat(gen, lastOriginalFormat);
                    scanStopped = true;
                } else if (audioFilled >= 4096 || take < (end - start)) {
                    int keep = Math.min(512, audioFilled);
                    System.arraycopy(audioBuf, audioFilled - keep, audioBuf, 0, keep);
                    audioFilled = keep;
                }
            }
        }

        @Override
        public void format(Format format) {
            lastOriginalFormat = format;
            if (gen == playbackGen && format != null) {
                if (trackType == C.TRACK_TYPE_VIDEO) {
                    String mime = format.sampleMimeType != null ? format.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                    String codecs = format.codecs != null ? format.codecs.toLowerCase(Locale.ROOT) : "";
                    boolean isDvFormat = mime.contains("dolby-vision")
                            || codecs.startsWith("dvhe") || codecs.startsWith("dvh1")
                            || codecs.startsWith("dav1") || codecs.startsWith("dvav") || codecs.startsWith("dva1");
                    if (isDvFormat) {
                        currentStreamHasDv = true;
                        int dvProf = parseDvProfile(codecs);
                        if (dvProf > 0) {
                            currentStreamDvProfile = dvProf;
                        }
                        // Jeśli użytkownik wybrał wymuszenie HDR10 (dozwolone dla hybrydowych profili DV != 5),
                        // przepisujemy początkowy Format na bazowy HEVC/AV1/AVC + BT.2020/ST2084 przed pierwszą próbką
                        if ("hdr10".equals(hdrPlaybackMode) && currentStreamDvProfile != 5) {
                            String baseMime = "video/hevc";
                            if (codecs.startsWith("dav1")) baseMime = "video/av01";
                            else if (codecs.startsWith("dvav") || codecs.startsWith("dva1")) baseMime = "video/avc";
                            ColorInfo baseCi = format.colorInfo;
                            ColorInfo.Builder cb = (baseCi != null) ? baseCi.buildUpon() : new ColorInfo.Builder();
                            if (baseCi == null || baseCi.colorSpace == Format.NO_VALUE) cb.setColorSpace(C.COLOR_SPACE_BT2020);
                            if (baseCi == null || baseCi.colorRange == Format.NO_VALUE) cb.setColorRange(C.COLOR_RANGE_LIMITED);
                            if (baseCi == null || baseCi.colorTransfer == Format.NO_VALUE) cb.setColorTransfer(C.COLOR_TRANSFER_ST2084);
                            Format hdr10Fmt = format.buildUpon()
                                    .setSampleMimeType(baseMime)
                                    .setCodecs(null)
                                    .setColorInfo(cb.build())
                                    .build();
                            formatAlreadyHasHdr = true;
                            scanStopped = true;
                            Log.i(TAG, "HdrFixingTrackOutput: DV (profile=" + currentStreamDvProfile
                                    + ") forced to HDR10 -> mime=" + baseMime);
                            delegate.format(hdr10Fmt);
                            return;
                        }
                    }
                    isHevcVideo = mime.contains("hevc") || mime.contains("h265") || mime.contains("dolby-vision");
                    if (format.colorInfo != null) {
                        int ct = format.colorInfo.colorTransfer;
                        if (ct == C.COLOR_TRANSFER_HLG) {
                            formatAlreadyHasHdr = true;
                            publishSniffedHdr(gen, "HLG");
                        } else if (ct == C.COLOR_TRANSFER_ST2084) {
                            formatAlreadyHasHdr = true;
                            publishSniffedHdr(gen, "HDR10");
                        }
                        if (format.colorInfo.colorSpace == C.COLOR_SPACE_BT2020) {
                            sniffedBt2020 = true;
                        }
                    }
                    if (!allowVideoPatch || !isHevcVideo) {
                        scanStopped = true;
                    } else if (!formatAlreadyHasHdr) {
                        if (format.initializationData != null) {
                            for (byte[] csd : format.initializationData) {
                                if (csd != null && csd.length > 4) {
                                    scanHevcAnnexB(csd, 0, csd.length);
                                }
                            }
                            flushNal();
                        }
                        int targetTr = detectedTransfer;
                        if (targetTr == Format.NO_VALUE) {
                            targetTr = hdrTagToColorTransfer(sniffedHdrTag);
                        }
                        if (targetTr != Format.NO_VALUE) {
                            Format upgraded = buildUpgradedFormat(format, targetTr);
                            formatUpgraded = true;
                            pendingFormatUpgrade = false;
                            Log.i(TAG, "HdrFixingTrackOutput: patched initial HEVC Format -> colorTransfer="
                                    + targetTr + " (" + (detectedHdrTag.isEmpty() ? sniffedHdrTag : detectedHdrTag) + ")");
                            delegate.format(upgraded);
                            return;
                        }
                    }
                } else if (trackType == C.TRACK_TYPE_AUDIO) {
                    String mime = format.sampleMimeType != null ? format.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                    String codecs = format.codecs != null ? format.codecs.toLowerCase(Locale.ROOT) : "";
                    String lbl = format.label != null ? format.label.toLowerCase(Locale.ROOT) : "";
                    isEac3Audio = mime.contains("eac3");
                    isTrueHdAudio = mime.contains("true-hd") || codecs.startsWith("mlpa");
                    if (mime.contains("eac3-joc") || codecs.contains("ec+3") || codecs.contains("joc") || lbl.contains("atmos")) {
                        publishSniffedAtmosForFormat(gen, format);
                        scanStopped = true;
                    } else if (!isEac3Audio && !isTrueHdAudio) {
                        scanStopped = true;
                    }
                }
            }
            delegate.format(format);
        }

        @Override
        public int sampleData(DataReader input, int length, boolean allowEndOfInput, int sampleDataPart) throws IOException {
            if (!scanStopped && gen == playbackGen && trackType == C.TRACK_TYPE_AUDIO
                    && (isEac3Audio || isTrueHdAudio) && length > 0) {
                int toRead = Math.min(length, readScratch.length);
                int bytesRead = input.read(readScratch, 0, toRead);
                if (bytesRead == C.RESULT_END_OF_INPUT) {
                    if (allowEndOfInput) {
                        return C.RESULT_END_OF_INPUT;
                    }
                    throw new EOFException();
                }
                if (bytesRead > 0) {
                    scanAtmosAudio(readScratch, 0, bytesRead);
                    scratchPba.reset(readScratch, bytesRead);
                    delegate.sampleData(scratchPba, bytesRead, sampleDataPart);
                }
                return bytesRead;
            }
            return delegate.sampleData(input, length, allowEndOfInput, sampleDataPart);
        }

        @Override
        public void sampleData(ParsableByteArray data, int length, int sampleDataPart) {
            if (!scanStopped && gen == playbackGen && data != null && length > 0) {
                int pos = data.getPosition();
                byte[] arr = data.getData();
                int end = Math.min(arr.length, pos + length);
                if (trackType == C.TRACK_TYPE_VIDEO && allowVideoPatch && (isHevcVideo || lastOriginalFormat == null)) {
                    scanHevcAnnexB(arr, pos, end);
                } else if (trackType == C.TRACK_TYPE_AUDIO && (isEac3Audio || isTrueHdAudio)) {
                    scanAtmosAudio(arr, pos, end);
                }
            }
            delegate.sampleData(data, length, sampleDataPart);
        }

        @Override
        public void sampleMetadata(long timeUs, int flags, int size, int offset, CryptoData cryptoData) {
            if (gen == playbackGen) {
                if (trackType == C.TRACK_TYPE_VIDEO) {
                    if (!scanStopped) {
                        flushNal();
                        videoFramesScanned++;
                        if (formatAlreadyHasHdr && hdrPriority(detectedHdrTag) >= 4) {
                            scanStopped = true;
                        } else if (formatUpgraded && hdrPriority(detectedHdrTag) >= 3 && videoFramesScanned >= 15) {
                            scanStopped = true;
                        } else if (videoFramesScanned >= 180) {
                            scanStopped = true;
                        }
                    }
                    if (pendingFormatUpgrade && lastOriginalFormat != null && detectedTransfer != Format.NO_VALUE
                            && ((flags & C.BUFFER_FLAG_KEY_FRAME) != 0 || videoFramesScanned <= 1)) {
                        Format upgraded = buildUpgradedFormat(lastOriginalFormat, detectedTransfer);
                        formatUpgraded = true;
                        pendingFormatUpgrade = false;
                        Log.i(TAG, "HdrFixingTrackOutput: upgraded HEVC Format on keyframe -> colorTransfer="
                                + detectedTransfer + " (" + detectedHdrTag + ")");
                        delegate.format(upgraded);
                    }
                } else if (trackType == C.TRACK_TYPE_AUDIO && !scanStopped && (isEac3Audio || isTrueHdAudio)) {
                    audioFramesScanned++;
                    if (audioFramesScanned >= 90) {
                        scanStopped = true;
                    }
                }
            }
            delegate.sampleMetadata(timeUs, flags, size, offset, cryptoData);
        }
    }

    private static Extractor[] wrapExtractorsWithHdrFix(Extractor[] raw, int gen) {
        if (raw == null || raw.length == 0) return raw;
        Extractor[] wrapped = new Extractor[raw.length];
        for (int i = 0; i < raw.length; i++) {
            if (raw[i] == null) {
                wrapped[i] = null;
            } else {
                // Modyfikacja formatu wideo HEVC (BT.2020/HLG/PQ) dotyczy wyłącznie strumieni MPEG-TS;
                // kontenery VOD (MKV/MP4/AVI) mają kompletne metadane i w trybie Tunneled nie mogą mieć podmienianego Format na keyframe!
                String clsName = raw[i].getClass().getSimpleName();
                boolean isTsExt = clsName != null && clsName.toLowerCase(Locale.ROOT).contains("ts");
                boolean allowVideoPatch = (!vodMode) || isTsExt;
                wrapped[i] = new HdrFixingExtractor(raw[i], gen, allowVideoPatch);
            }
        }
        return wrapped;
    }

    private static TransferListener createNetworkTransferListener(final int gen) {
        return new TransferListener() {
            @Override
            public void onTransferInitializing(DataSource source, DataSpec dataSpec, boolean isNetwork) {
            }

            @Override
            public void onTransferStart(DataSource source, DataSpec dataSpec, boolean isNetwork) {
            }

            @Override
            public void onBytesTransferred(DataSource source, DataSpec dataSpec, boolean isNetwork, int bytesTransferred) {
                if (isNetwork && bytesTransferred > 0 && gen == playbackGen) {
                    recordNetworkBytes(bytesTransferred);
                }
            }

            @Override
            public void onTransferEnd(DataSource source, DataSpec dataSpec, boolean isNetwork) {
            }
        };
    }

    private static double snapStandardFps(double rawFps) {
        if (rawFps <= 1.0 || rawFps >= 240.0) {
            return 0.0;
        }
        if (rawFps >= 23.85 && rawFps < 23.988) return 23.976;
        if (rawFps >= 23.988 && rawFps <= 24.30) return 24.0;
        if (rawFps >= 24.35 && rawFps <= 25.65) return 25.0;
        if (rawFps >= 29.80 && rawFps < 29.985) return 29.97;
        if (rawFps >= 29.985 && rawFps <= 30.55) return 30.0;
        if (rawFps >= 48.80 && rawFps <= 51.20) return 50.0;
        if (rawFps >= 59.50 && rawFps < 59.97) return 59.94;
        if (rawFps >= 59.97 && rawFps <= 61.20) return 60.0;
        return rawFps;
    }

    private static void resetFpsAndCounters() {
        lastVideoFps = 0.0;
        measuredVideoFps = 0.0;
        firstReadyElapsedMs = 0L;
        lastPtsCallbackMs = 0L;
        lastFramePtsUs = C.TIME_UNSET;
        lastRenderedSampleCount = -1L;
        lastRenderedSampleMs = 0L;
        droppedVideoFrames = 0L;
        synchronized (fpsLock) {
            ptsRingCount = 0;
            ptsRingPos = 0;
            ptsWarmupSeen = 0;
            ptsFramesSinceEval = 0;
            counterFpsCount = 0;
            counterFpsPos = 0;
        }
    }

    private static void sampleTunneledFpsFromCounters() {
        if (exoPlayer == null || playbackState != 2) {
            return;
        }
        try {
            long nowMs = SystemClock.elapsedRealtime();
            // Pomiń pierwsze 1,5 s po STATE_READY, żeby skok startowy bufora nie zawyżał/zaniżał FPS
            if (firstReadyElapsedMs <= 0L || (nowMs - firstReadyElapsedMs) < 1500L) {
                return;
            }
            DecoderCounters dc = exoPlayer.getVideoDecoderCounters();
            if (dc == null) {
                return;
            }
            dc.ensureUpdated();
            long totalOut = (long) dc.renderedOutputBufferCount + (long) dc.droppedBufferCount;
            if (totalOut <= 0L) {
                return;
            }
            if (lastRenderedSampleCount < 0L || totalOut < lastRenderedSampleCount) {
                lastRenderedSampleCount = totalOut;
                lastRenderedSampleMs = nowMs;
                return;
            }
            long dtMs = nowMs - lastRenderedSampleMs;
            if (dtMs >= 2000L) {
                long dFrames = totalOut - lastRenderedSampleCount;
                lastRenderedSampleCount = totalOut;
                lastRenderedSampleMs = nowMs;
                if (dFrames >= 15L) {
                    double est = ((double) dFrames * 1000.0) / (double) dtMs;
                    if (est >= 12.0 && est <= 125.0) {
                        double verified;
                        synchronized (fpsLock) {
                            counterFpsRing[counterFpsPos] = est;
                            counterFpsPos = (counterFpsPos + 1) % COUNTER_FPS_RING_SIZE;
                            if (counterFpsCount < COUNTER_FPS_RING_SIZE) {
                                counterFpsCount++;
                            }
                            double[] copy = new double[counterFpsCount];
                            System.arraycopy(counterFpsRing, 0, copy, 0, counterFpsCount);
                            Arrays.sort(copy);
                            double med = (counterFpsCount % 2 == 1)
                                    ? copy[counterFpsCount / 2]
                                    : (copy[(counterFpsCount / 2) - 1] + copy[counterFpsCount / 2]) * 0.5;
                            verified = snapStandardFps(med);
                        }
                        if (verified > 1.0 && Math.abs(verified - measuredVideoFps) > 0.25) {
                            measuredVideoFps = verified;
                            if (active && inFullscreen && !streamTunneled) {
                                applyRefreshRateSyncUi(getActivity());
                            }
                            if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                                refreshDynamicInfobarUi();
                            }
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static long getCurrentDroppedVideoFrames() {
        long total = droppedVideoFrames;
        if (exoPlayer != null) {
            try {
                DecoderCounters dc = exoPlayer.getVideoDecoderCounters();
                if (dc != null) {
                    dc.ensureUpdated();
                    long fromCounters = (long) dc.droppedBufferCount + (long) dc.droppedInputBufferCount;
                    if (fromCounters > total) {
                        total = fromCounters;
                    }
                }
            } catch (Throwable ignored) {
            }
        }
        return total;
    }

    private static void trackActiveHttpSource(DataSource ds) {
        if (ds == null) {
            return;
        }
        synchronized (activeSourcesLock) {
            if (activeHttpSources.size() > 16) {
                activeHttpSources.clear();
            }
            activeHttpSources.add(ds);
        }
    }

    private static void abortActiveHttpSourcesAsync() {
        final List<DataSource> snapshot;
        synchronized (activeSourcesLock) {
            if (activeHttpSources.isEmpty()) {
                return;
            }
            snapshot = new ArrayList<DataSource>(activeHttpSources);
            activeHttpSources.clear();
        }
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                for (DataSource ds : snapshot) {
                    if (ds == null) continue;
                    if (ds instanceof NfsDataSource) {
                        try {
                            ((NfsDataSource) ds).abortNow();
                        } catch (Throwable ignored) {
                        }
                        continue;
                    }
                    if (ds instanceof BufferedReadAheadDataSource) {
                        try {
                            ((BufferedReadAheadDataSource) ds).abortNow();
                        } catch (Throwable ignored) {
                        }
                        continue;
                    }
                    try {
                        Class<?> cls = ds.getClass();
                        while (cls != null && cls != Object.class) {
                            for (Field f : cls.getDeclaredFields()) {
                                Class<?> ft = f.getType();
                                if (HttpURLConnection.class.isAssignableFrom(ft)
                                        || InputStream.class.isAssignableFrom(ft)) {
                                    try {
                                        f.setAccessible(true);
                                        Object val = f.get(ds);
                                        if (val instanceof HttpURLConnection) {
                                            ((HttpURLConnection) val).disconnect();
                                        } else if (val instanceof InputStream) {
                                            ((InputStream) val).close();
                                        }
                                    } catch (Throwable ignored) {
                                    }
                                }
                            }
                            cls = cls.getSuperclass();
                        }
                    } catch (Throwable ignored) {
                    }
                }
            }
        }, "ExoHttpAbort");
        t.setDaemon(true);
        t.start();
    }

    private static boolean isHlsStreamUrl(String url) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        return url.toLowerCase(Locale.ROOT).contains(".m3u8");
    }

    private static boolean isDirectEnigmaDvbUrl(String url) {
        if (url == null || url.isEmpty()) {
            return false;
        }
        String low = url.toLowerCase(Locale.ROOT);
        if (low.startsWith("e2nfs://") || low.contains(".m3u8") || low.contains("/stream?ref=") || low.contains("/stream/")) {
            return false;
        }
        try {
            Uri uri = Uri.parse(url);
            String path = uri.getPath();
            if (path != null) {
                return path.startsWith("/1:0:") || path.startsWith("/1:1:");
            }
        } catch (Throwable ignored) {
        }
        return false;
    }

    private static String extractHostPort(String url) {
        if (url == null || url.isEmpty()) {
            return "";
        }
        try {
            Uri u = Uri.parse(url);
            String h = u.getHost();
            if (h == null || h.isEmpty()) {
                return "";
            }
            return h.toLowerCase(Locale.ROOT) + ":" + u.getPort();
        } catch (Throwable ignored) {
            return "";
        }
    }

    private static String redactUrl(String url) {
        if (url == null) {
            return "";
        }
        return url.replaceFirst("//[^/@]*@", "//***@");
    }

    private static String[] extractAuthAndCleanUrl(String rawUrl) {
        if (rawUrl == null || rawUrl.isEmpty()) {
            return new String[]{"", ""};
        }
        try {
            Uri uri = Uri.parse(rawUrl);
            String userInfo = uri.getUserInfo();
            if (userInfo != null && !userInfo.isEmpty()) {
                String decodedCreds = Uri.decode(userInfo);
                String b64 = Base64.encodeToString(decodedCreds.getBytes("UTF-8"), Base64.NO_WRAP);
                String host = uri.getHost();
                int port = uri.getPort();
                String cleanAuthority = (host != null ? host : "") + (port != -1 ? (":" + port) : "");
                Uri cleanUri = uri.buildUpon().encodedAuthority(cleanAuthority).build();
                return new String[]{cleanUri.toString(), "Basic " + b64};
            }
        } catch (Throwable t) {
            Log.w(TAG, "extractAuthAndCleanUrl fallback", t);
        }
        return new String[]{rawUrl, ""};
    }

    public static String getStatus() {
        return lastStatus == null ? "" : lastStatus;
    }

    public static int getPlaybackState() {
        return playbackState;
    }

    public static int getPlaybackGen() {
        return playbackGen;
    }

    public static String getStreamPmtInfo() {
        return streamPmtInfo == null ? "" : streamPmtInfo;
    }

    public static boolean isActive() {
        return active;
    }

    public static boolean isTrackMenuOpen() {
        return trackMenuOpen;
    }

    public static void setTunnelingMode(final boolean enabled) {
        tunnelingPreferred = enabled;
        Log.i(TAG, "setTunnelingMode: " + enabled);
    }

    public static boolean isTunnelingMode() {
        return tunnelingPreferred;
    }

    public static void setDeinterlaceMode(final String mode) {
        deinterlaceMode = (mode != null) ? mode : "off";
    }

    public static String getDeinterlaceMode() {
        return deinterlaceMode;
    }

    public static void setAutoRefreshRate(final boolean enabled) {
        setAfrMode(enabled ? "auto" : "off");
    }

    private static String fmtHmsMs(long ms) {
        long s = Math.max(0L, ms / 1000L);
        long h = s / 3600L;
        long m = (s % 3600L) / 60L;
        long r = s % 60L;
        if (h > 0L) {
            return String.format(Locale.ROOT, "%d:%02d:%02d", h, m, r);
        }
        return String.format(Locale.ROOT, "%02d:%02d", m, r);
    }

    private static int getEffectiveHudLevel() {
        if (hudUserLevel >= 0 && hudUserLevel <= 2) {
            return hudUserLevel;
        }
        return skinHudLevel;
    }

    private static boolean shouldShowTopHud() {
        return getEffectiveHudLevel() > 0;
    }

    public static int getHudLevel() {
        return getEffectiveHudLevel();
    }

    public static void setHudLevel(final int level) {
        final int clamped = Math.max(0, Math.min(2, level));
        hudUserLevel = clamped;
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    syncTopHudVisibilityUi();
                }
            });
        }
    }

    public static int toggleHudMode(final int targetLevel) {
        final int target = (targetLevel == 1 || targetLevel == 2) ? targetLevel : skinHudPreferredLevel;
        final int cur = getEffectiveHudLevel();
        final int next = (cur == target) ? 0 : target;
        hudUserLevel = next;
        final String label = (next == 0) ? "HUD: WYŁĄCZONY"
                : (next == 1 ? "Mini HUD: WŁĄCZONY" : "Pełny HUD: WŁĄCZONY");
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    syncTopHudVisibilityUi();
                    showTopPillUi(label, 1800);
                }
            });
        }
        return next;
    }

    public static int cycleHudMode() {
        return toggleHudMode(0);
    }

    public static void updateSignalInfo(final int snrPct, final String snrDb,
                                        final int agcPct, final int ber, final String tunerInfo) {
        updateSignalInfo(snrPct, snrDb, agcPct, ber, tunerInfo, "", "");
    }

    public static void updateSignalInfo(final int snrPct, final String snrDb,
                                        final int agcPct, final int ber, final String tunerInfo,
                                        final String channelTechInfo, final String caInfo) {
        sigSnrPct = snrPct;
        sigSnrDb = (snrDb != null) ? snrDb.trim() : "";
        sigAgcPct = agcPct;
        sigBer = ber;
        sigTunerInfo = (tunerInfo != null) ? tunerInfo.trim() : "";
        sigChannelTech = (channelTechInfo != null) ? channelTechInfo.trim() : "";
        sigCaInfo = (caInfo != null) ? caInfo.trim() : "";
        sigHasData = (snrPct >= 0 || !sigSnrDb.isEmpty() || agcPct >= 0
                || !sigTunerInfo.isEmpty() || !sigChannelTech.isEmpty() || !sigCaInfo.isEmpty());
        final Activity activity = getActivity();
        if (activity != null && topHudBar != null && topHudBar.getVisibility() == View.VISIBLE && getEffectiveHudLevel() == 2) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    refreshTopHudUi();
                }
            });
        }
    }

    public static void clearSignalInfo() {
        sigSnrPct = -1;
        sigSnrDb = "";
        sigAgcPct = -1;
        sigBer = -1;
        sigTunerInfo = "";
        sigChannelTech = "";
        sigCaInfo = "";
        sigHasData = false;
    }

    public static void updateDecoderPing(final String primaryIp, final int primaryMs,
                                         final String backupIp, final int backupMs) {
        updateDecoderPing(primaryIp, primaryMs, backupIp, backupMs, pingNasIp, pingNasMs);
    }

    public static void updateDecoderPing(final String primaryIp, final int primaryMs,
                                         final String backupIp, final int backupMs,
                                         final String nasIp, final int nasMs) {
        pingPrimaryIp = (primaryIp != null) ? primaryIp.trim() : "";
        pingPrimaryMs = primaryMs;
        pingBackupIp = (backupIp != null) ? backupIp.trim() : "";
        pingBackupMs = backupMs;
        pingNasIp = (nasIp != null) ? nasIp.trim() : "";
        pingNasMs = nasMs;
        final Activity activity = getActivity();
        if (activity != null && topHudBar != null && topHudBar.getVisibility() == View.VISIBLE && getEffectiveHudLevel() == 2) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    refreshTopHudUi();
                }
            });
        }
    }

    public static void clearDecoderPing() {
        pingPrimaryIp = "";
        pingPrimaryMs = -2;
        pingBackupIp = "";
        pingBackupMs = -2;
        pingNasIp = "";
        pingNasMs = -2;
    }

    private static void appendDecoderPingSpan(SpannableStringBuilder ssb, String label, String ip, int ms) {
        if (ip == null || ip.isEmpty()) return;
        String suffix;
        int col;
        if (ms >= 0) {
            suffix = ms + " ms";
            col = (ms < 30) ? colLiveDot : (ms <= 120 ? colWarning : colError);
        } else if (ms == -1) {
            suffix = "OFFLINE";
            col = colError;
        } else {
            suffix = "...";
            col = colTextMuted;
        }
        int start = ssb.length();
        ssb.append("● ").append(label).append(": ").append(ip).append(" (").append(suffix).append(")");
        ssb.setSpan(new ForegroundColorSpan(col), start, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
    }

    private static void appendAllDecoderPings(SpannableStringBuilder ssb) {
        String pIp = pingPrimaryIp;
        String bIp = pingBackupIp;
        String nIp = pingNasIp;
        if ((pIp == null || pIp.isEmpty()) && (bIp == null || bIp.isEmpty()) && (nIp == null || nIp.isEmpty())) {
            return;
        }
        ssb.append("   |   ");
        boolean added = false;
        if (pIp != null && !pIp.isEmpty()) {
            appendDecoderPingSpan(ssb, "PODST", pIp, pingPrimaryMs);
            added = true;
        }
        if (bIp != null && !bIp.isEmpty()) {
            if (added) {
                ssb.append("  •  ");
            }
            appendDecoderPingSpan(ssb, "ZAPAS", bIp, pingBackupMs);
            added = true;
        }
        if (nIp != null && !nIp.isEmpty()) {
            if (added) {
                ssb.append("  •  ");
            }
            appendDecoderPingSpan(ssb, "NAS", nIp, pingNasMs);
        }
    }

    private static void buildTopHudUi(Activity a, FrameLayout content) {
        topHudBar = new LinearLayout(a);
        topHudBar.setOrientation(LinearLayout.VERTICAL);
        topHudBar.setBackground(makeRoundedBg(
                colHudBg,
                colInfobarBorder,
                Math.max(1, dp(a, 1.0f)),
                dp(a, Math.min(12f, skinRadiusDp))
        ));
        topHudBar.setPadding(dp(a, 16), dp(a, 6), dp(a, 16), dp(a, 6));
        topHudBar.setVisibility(View.GONE);

        topHudAccentBar = new View(a);
        topHudAccentBar.setBackgroundColor(colAccent);
        topHudAccentBar.setVisibility(View.GONE);
        LinearLayout.LayoutParams thaLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Math.max(2, dp(a, 2.5f)));
        thaLp.bottomMargin = dp(a, 4);
        topHudBar.addView(topHudAccentBar, thaLp);

        topHudText = makeTv(a, 12.0f, colTextPrimary, true);
        topHudText.setText("HUD: analiza strumienia...");
        topHudBar.addView(topHudText, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        topHudHealthText = makeTv(a, 10.8f, colTextSecondary, true);
        topHudHealthText.setSingleLine(false);
        topHudHealthText.setMaxLines(2);
        topHudHealthText.setVisibility(View.GONE);
        LinearLayout.LayoutParams hlLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hlLp.topMargin = dp(a, 2);
        topHudBar.addView(topHudHealthText, hlLp);

        topHudSignalText = makeTv(a, 10.6f, colLiveDot, true);
        topHudSignalText.setSingleLine(false);
        topHudSignalText.setMaxLines(2);
        topHudSignalText.setVisibility(View.GONE);
        LinearLayout.LayoutParams sgLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        sgLp.topMargin = dp(a, 2);
        topHudBar.addView(topHudSignalText, sgLp);

        topHudGraph = new BitrateGraphView(a);
        topHudGraph.setVisibility(View.GONE);
        LinearLayout.LayoutParams grLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 66));
        grLp.topMargin = dp(a, 4);
        topHudBar.addView(topHudGraph, grLp);

        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        boolean isModern = "modern".equals(skinInfobarStyle);
        int hudSideMargin = dp(a, (isModern ? 36f : 28f) + skinOverscanXDp);
        lp.leftMargin = hudSideMargin;
        lp.rightMargin = hudSideMargin;
        lp.topMargin = dp(a, 12f + skinOverscanYDp);
        content.addView(topHudBar, lp);

        buildQuickZapUi(a, content);
    }

    private static void buildQuickZapUi(Activity a, FrameLayout content) {
        quickZapBar = new LinearLayout(a);
        quickZapBar.setOrientation(LinearLayout.HORIZONTAL);
        quickZapBar.setGravity(Gravity.CENTER_VERTICAL);
        quickZapBar.setBackground(makeRoundedBg(
                colInfobarBg,
                colInfobarBorder,
                Math.max(1, dp(a, 1.2f)),
                dp(a, Math.max(8f, skinRadiusDp))
        ));
        quickZapBar.setPadding(dp(a, 14), dp(a, 9), dp(a, 16), dp(a, 9));
        quickZapBar.setVisibility(View.GONE);

        qzPiconWrap = new FrameLayout(a);
        qzPiconWrap.setBackground(makeRoundedBg(
                Color.argb(180, 14, 20, 32), Color.argb(110, 90, 115, 140), 1, 0f));
        qzPiconWrap.setPadding(dp(a, 4), dp(a, 3), dp(a, 4), dp(a, 3));
        qzPicon = new ImageView(a);
        qzPicon.setScaleType(ImageView.ScaleType.FIT_CENTER);
        qzPiconWrap.addView(qzPicon, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        LinearLayout.LayoutParams qplp = new LinearLayout.LayoutParams(dp(a, 74), dp(a, 44));
        qplp.rightMargin = dp(a, 12);
        quickZapBar.addView(qzPiconWrap, qplp);

        LinearLayout qCol = new LinearLayout(a);
        qCol.setOrientation(LinearLayout.VERTICAL);

        LinearLayout qTop = new LinearLayout(a);
        qTop.setOrientation(LinearLayout.HORIZONTAL);
        qTop.setGravity(Gravity.CENTER_VERTICAL);
        qzChannel = makeTv(a, 16.5f, colAccent, true);
        qTop.addView(qzChannel, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        qzRem = makeTv(a, 12.0f, colTextSecondary, true);
        qzRem.setGravity(Gravity.END);
        LinearLayout.LayoutParams qrLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        qrLp.leftMargin = dp(a, 10);
        qTop.addView(qzRem, qrLp);
        qCol.addView(qTop, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        qzNowTitle = makeTv(a, 13.5f, colTextPrimary, false);
        LinearLayout.LayoutParams qnLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        qnLp.topMargin = dp(a, 2);
        qCol.addView(qzNowTitle, qnLp);

        LinearLayout qProg = new LinearLayout(a);
        qProg.setOrientation(LinearLayout.HORIZONTAL);
        qProg.setWeightSum(1000f);
        qProg.setBackground(makeRoundedBg(Color.argb(170, 28, 36, 48), 0, 0, dp(a, 2)));
        qzProgFill = new View(a);
        GradientDrawable qGrad = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{Color.rgb(42, 148, 255), Color.rgb(48, 224, 210), Color.rgb(104, 232, 118)}
        );
        qGrad.setCornerRadius(dp(a, 2));
        qzProgFill.setBackground(qGrad);
        qzProgEmpty = new View(a);
        qzProgEmpty.setBackgroundColor(Color.TRANSPARENT);
        qProg.addView(qzProgFill, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
        qProg.addView(qzProgEmpty, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
        LinearLayout.LayoutParams qprLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 4));
        qprLp.topMargin = dp(a, 5);
        qCol.addView(qProg, qprLp);

        quickZapBar.addView(qCol, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));

        FrameLayout.LayoutParams qzLp = new FrameLayout.LayoutParams(
                dp(a, 540), ViewGroup.LayoutParams.WRAP_CONTENT);
        qzLp.gravity = Gravity.BOTTOM | Gravity.CENTER_HORIZONTAL;
        qzLp.bottomMargin = dp(a, 22f + skinOverscanYDp);
        content.addView(quickZapBar, qzLp);
    }

    public static void showQuickZapBar(final String chTitle, final String nowTitle,
                                       final long nowBeginSec, final long nowDurSec,
                                       final String piconPath, final int durationMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (quickZapBar == null) return;
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    qzChannel.setText(chTitle == null ? "" : chTitle);
                    qzNowTitle.setText((nowTitle == null || nowTitle.isEmpty()) ? "Brak danych EPG" : nowTitle);

                    long nowSec = System.currentTimeMillis() / 1000L;
                    if (nowBeginSec > 0L && nowDurSec > 0L) {
                        long elapsed = Math.max(0L, nowSec - nowBeginSec);
                        long remSec = Math.max(0L, (nowBeginSec + nowDurSec) - nowSec);
                        int remMin = (int) ((remSec + 59L) / 60L);
                        float frac = Math.max(0f, Math.min(1f, (float) elapsed / (float) nowDurSec));
                        float wFill = frac * 1000f;
                        qzProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                        qzProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                        qzRem.setText("+" + remMin + " min");
                    } else {
                        qzProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                        qzProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                        qzRem.setText("");
                    }

                    if (badgePicon && piconPath != null && !piconPath.isEmpty()) {
                        if (!piconPath.equals(qzLoadedPiconPath) || qzPiconWrap.getVisibility() != View.VISIBLE) {
                            File pf = new File(piconPath);
                            Bitmap bmp = (pf.exists() && pf.isFile()) ? BitmapFactory.decodeFile(piconPath) : null;
                            if (bmp != null) {
                                qzLoadedPiconPath = piconPath;
                                qzPicon.setImageBitmap(bmp);
                                qzPiconWrap.setVisibility(View.VISIBLE);
                            } else {
                                qzPiconWrap.setVisibility(View.GONE);
                            }
                        }
                    } else {
                        qzLoadedPiconPath = "";
                        qzPiconWrap.setVisibility(View.GONE);
                    }

                    quickZapBar.setVisibility(View.VISIBLE);
                    quickZapBar.bringToFront();
                    uiHandler.removeCallbacks(hideQuickZapRunnable);
                    uiHandler.postDelayed(hideQuickZapRunnable, durationMs > 0 ? (long) durationMs : 2800L);
                } catch (Throwable t) {
                    Log.w(TAG, "showQuickZapBar failed", t);
                }
            }
        });
    }

    public static void hideQuickZapBar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideQuickZapRunnable);
                if (quickZapBar != null) {
                    quickZapBar.setVisibility(View.GONE);
                }
            }
        });
    }

    private static float resolveInfobarMarginXDp() {
        if (skinIbMarginXDp >= 0f) return skinIbMarginXDp;
        if ("glass".equals(skinInfobarStyle)) return 22f;
        if ("metrix".equals(skinInfobarStyle)) return 18f;
        if ("zzpicon".equals(skinInfobarStyle)) return 22f;
        if ("bigpicon".equals(skinInfobarStyle)) return 22f;
        if ("modern".equals(skinInfobarStyle)) return 36f;
        return 28f;
    }

    private static float resolveInfobarMarginBottomDp() {
        if (skinIbMarginBottomDp >= 0f) return skinIbMarginBottomDp;
        if ("glass".equals(skinInfobarStyle)) return 16f;
        if ("metrix".equals(skinInfobarStyle)) return 14f;
        if ("modern".equals(skinInfobarStyle)) return 24f;
        return 18f;
    }

    private static float resolveInfobarRadiusDp() {
        if (skinIbRadiusDp >= 0f) return skinIbRadiusDp;
        if ("glass".equals(skinInfobarStyle)) return 5.0f;
        if ("metrix".equals(skinInfobarStyle)) return 2f;
        if ("compact".equals(skinInfobarStyle)) return 6f;
        return Math.max(2f, skinRadiusDp);
    }

    private static void updateTopHudLayoutUi(Activity a, int lvl) {
        if (a == null || topHudBar == null) return;
        int mx = dp(a, resolveInfobarMarginXDp() + skinOverscanXDp);
        int mt = dp(a, ("metrix".equals(skinInfobarStyle) ? 10f : 12f) + skinOverscanYDp);
        FrameLayout.LayoutParams hlp = (FrameLayout.LayoutParams) topHudBar.getLayoutParams();
        if (hlp != null) {
            int desiredW = (lvl == 2)
                    ? ViewGroup.LayoutParams.MATCH_PARENT
                    : ViewGroup.LayoutParams.WRAP_CONTENT;
            if (hlp.width != desiredW || hlp.leftMargin != mx || hlp.rightMargin != mx || hlp.topMargin != mt) {
                hlp.width = desiredW;
                hlp.leftMargin = mx;
                hlp.rightMargin = mx;
                hlp.topMargin = mt;
                topHudBar.setLayoutParams(hlp);
            }
        }
        if (topHudText != null) {
            ViewGroup.LayoutParams tlp = topHudText.getLayoutParams();
            int desiredTw = (lvl == 2)
                    ? ViewGroup.LayoutParams.MATCH_PARENT
                    : ViewGroup.LayoutParams.WRAP_CONTENT;
            if (tlp != null && tlp.width != desiredTw) {
                tlp.width = desiredTw;
                topHudText.setLayoutParams(tlp);
            }
        }
    }

    private static void refreshTopHudUi() {
        if (topHudText == null || topHudBar == null) return;
        int lvl = getEffectiveHudLevel();
        if (lvl <= 0) {
            topHudBar.setVisibility(View.GONE);
            return;
        }
        updateTopHudLayoutUi(getActivity(), lvl);
        String clockPrefix = "";
        if (badgeClock) {
            Calendar cal = Calendar.getInstance();
            clockPrefix = String.format(Locale.ROOT, "%02d:%02d  |  ",
                    cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE));
        }

        if (lvl == 1) {
            topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 12.0f * skinFontScale);
            topHudText.setText(clockPrefix + buildMiniHudLine());
            if (topHudHealthText != null) topHudHealthText.setVisibility(View.GONE);
            if (topHudSignalText != null) topHudSignalText.setVisibility(View.GONE);
            if (topHudGraph != null) topHudGraph.setVisibility(View.GONE);
            return;
        }

        topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.8f * skinFontScale);
        topHudText.setText(clockPrefix + buildStreamDiagnostics());
        if (topHudHealthText != null) {
            topHudHealthText.setText(buildStreamHealthLine());
            topHudHealthText.setVisibility(View.VISIBLE);
        }
        if (topHudSignalText != null) {
            if (badgeSignal && !vodMode && sigHasData) {
                SpannableStringBuilder ssb = new SpannableStringBuilder();
                boolean hasSigMetrics = (sigSnrPct >= 0 || !sigSnrDb.isEmpty() || sigAgcPct >= 0);
                int sigCol = (sigSnrPct >= 70 || (sigSnrPct < 0 && hasSigMetrics))
                        ? colLiveDot
                        : (sigSnrPct >= 45 ? colWarning : colError);

                int prefixStart = ssb.length();
                ssb.append("SAT: ");
                if (hasSigMetrics) {
                    boolean firstMetric = true;
                    if (!sigSnrDb.isEmpty() && sigSnrPct >= 0) {
                        ssb.append("SNR ").append(sigSnrDb).append(" (").append(String.valueOf(sigSnrPct)).append("%)");
                        firstMetric = false;
                    } else if (!sigSnrDb.isEmpty()) {
                        ssb.append("SNR ").append(sigSnrDb);
                        firstMetric = false;
                    } else if (sigSnrPct >= 0) {
                        ssb.append("SNR ").append(String.valueOf(sigSnrPct)).append("%");
                        firstMetric = false;
                    }
                    if (sigAgcPct >= 0) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append("AGC ").append(String.valueOf(sigAgcPct)).append("%");
                        firstMetric = false;
                    }
                    if (sigBer >= 0) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append("BER ").append(String.valueOf(sigBer));
                        firstMetric = false;
                    }
                    if (!sigTunerInfo.isEmpty()) {
                        if (!firstMetric) ssb.append(" • ");
                        ssb.append(sigTunerInfo);
                    }
                    ssb.setSpan(new ForegroundColorSpan(sigCol), prefixStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                } else {
                    ssb.setSpan(new ForegroundColorSpan(colAccent), prefixStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    if (!sigTunerInfo.isEmpty()) {
                        int stStart = ssb.length();
                        ssb.append(sigTunerInfo);
                        ssb.setSpan(new ForegroundColorSpan(colWarning), stStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                }

                boolean hasLeftPart = hasSigMetrics || !sigTunerInfo.isEmpty();
                if (!sigChannelTech.isEmpty()) {
                    if (hasLeftPart) {
                        int sepStart = ssb.length();
                        ssb.append(" • ");
                        ssb.setSpan(new ForegroundColorSpan(colTextMuted), sepStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                    }
                    int techStart = ssb.length();
                    ssb.append(sigChannelTech);
                    ssb.setSpan(new ForegroundColorSpan(colTextPrimary), techStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                if (!sigCaInfo.isEmpty()) {
                    if (hasLeftPart || !sigChannelTech.isEmpty()) {
                        ssb.append("  ");
                    }
                    int caStart = ssb.length();
                    ssb.append(sigCaInfo);
                    int caCol = sigCaInfo.contains("FTA") ? colAccentSec : colAccent;
                    ssb.setSpan(new ForegroundColorSpan(caCol), caStart, ssb.length(), Spanned.SPAN_EXCLUSIVE_EXCLUSIVE);
                }

                topHudSignalText.setText(ssb);
                topHudSignalText.setTextColor(colTextSecondary);
                topHudSignalText.setVisibility(View.VISIBLE);
            } else {
                topHudSignalText.setVisibility(View.GONE);
            }
        }
        if (topHudGraph != null) {
            topHudGraph.setVisibility(badgeGraph ? View.VISIBLE : View.GONE);
        }
    }

    private static void syncTopHudVisibilityUi() {
        if (topHudBar == null) return;
        uiHandler.removeCallbacks(hudTickRunnable);
        if (active && inFullscreen) {
            if (getEffectiveHudLevel() > 0) {
                refreshTopHudUi();
                topHudBar.setVisibility(View.VISIBLE);
                topHudBar.bringToFront();
            } else {
                topHudBar.setVisibility(View.GONE);
            }
            uiHandler.postDelayed(hudTickRunnable, 1000L);
        } else {
            topHudBar.setVisibility(View.GONE);
        }
    }

    private static float sampleBitrateForGraph() {
        if (exoPlayer == null || !active) return 0f;
        float mbps = sampleMeasuredBitrateMbps();
        lastBitrateMbps = mbps;
        return mbps;
    }

    private static long getBufferedDurationMs() {
        if (exoPlayer == null || !active) return 0L;
        try {
            return Math.max(0L, exoPlayer.getTotalBufferedDuration());
        } catch (Throwable ignored) {
            return 0L;
        }
    }

    private static String buildMiniHudLine() {
        if (exoPlayer != null && playbackState == 2 && (lastVCodecBadge.isEmpty() || lastHdrTag.isEmpty() || lastAtmosTag.isEmpty())) {
            buildStreamDiagnostics();
        }
        StringBuilder sb = new StringBuilder();
        if (badgeResolution && lastVideoW > 0 && lastVideoH > 0) {
            String q = qualityTag(lastVideoW, lastVideoH);
            sb.append(lastVideoW).append("x").append(lastVideoH);
            if (!q.isEmpty()) sb.append(" ").append(q);
        }
        if (badgeHdr && !lastHdrTag.isEmpty()) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(lastHdrTag);
        }
        if (badgeAtmos && !lastAtmosTag.isEmpty()) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(lastAtmosTag);
        }
        double fps = getDetectedVideoFps();
        if (badgeFps && fps > 1.0 && fps < 240.0) {
            if (sb.length() > 0) sb.append("  •  ");
            sb.append(Math.round(fps)).append(" fps");
        }
        if (badgeHz && currentDisplayHz > 10f) {
            sb.append(" @").append(Math.round(currentDisplayHz)).append("Hz");
        }
        float mbps = sampleMeasuredBitrateMbps();
        lastBitrateMbps = mbps;
        if (badgeBitrate) {
            if (sb.length() > 0) sb.append("  •  ");
            if (mbps >= 1.0f) {
                sb.append(String.format(Locale.US, "%.1f Mbps", mbps));
            } else if (mbps >= 0.05f) {
                sb.append(String.format(Locale.US, "%.0f kbps", mbps * 1000.0f));
            } else {
                sb.append("0.0 Mbps");
            }
        }
        return sb.length() > 0 ? sb.toString() : (ibSourceTag + "  •  Łączenie (Media3)...");
    }

    private static CharSequence buildStreamHealthLine() {
        float mbps = sampleMeasuredBitrateMbps();
        lastBitrateMbps = mbps;
        SpannableStringBuilder sb = new SpannableStringBuilder("ZDROWIE: ");
        if (mbps >= 1.0f) {
            sb.append(String.format(Locale.US, "%.1f Mbps", mbps));
        } else if (mbps >= 0.05f) {
            sb.append(String.format(Locale.US, "%.0f kbps", mbps * 1000.0f));
        } else {
            sb.append("0.0 Mbps");
        }
        if (badgeDrop) {
            sb.append(" • Drop: ").append(String.valueOf(getCurrentDroppedVideoFrames()));
        }
        if (badgeBuffer) {
            sb.append(" • Bufor: ").append(String.valueOf(getBufferedDurationMs())).append(" ms");
        }
        String lowDec = activeVideoDecoder != null ? activeVideoDecoder.toLowerCase(Locale.ROOT) : "";
        boolean isSw = lowDec.contains("google") || lowDec.contains("swcodec") || lowDec.contains("c2.android") || lowDec.contains("ffmpeg");
        String decShort = shortDecoderTag(activeVideoDecoder);
        sb.append(" • ").append(isSw ? "SW" : "HW").append("(")
                .append(streamTunneled ? "EXO TUN" : "EXO");
        if (!decShort.isEmpty()) sb.append("/").append(decShort);
        if ("pcm_ffmpeg".equals(audioDecodeMode)) sb.append("/PCM");
        sb.append(") • ").append(ibSourceTag);
        appendAllDecoderPings(sb);
        return sb;
    }

    private static TextView makeMetrixChip(Activity a, LinearLayout parent, String initText) {
        TextView tv = makeTv(a, 10.5f, colTextPrimary, true);
        tv.setText(initText);
        tv.setPadding(dp(a, 7), dp(a, 2), dp(a, 7), dp(a, 2));
        tv.setBackground(makeRoundedBg(
                Color.argb(185, 22, 32, 46),
                Color.argb(120, 96, 130, 165),
                Math.max(1, dp(a, 0.8f)),
                dp(a, 2)));
        LinearLayout.LayoutParams lp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        lp.rightMargin = dp(a, 5);
        tv.setVisibility(View.GONE);
        parent.addView(tv, lp);
        return tv;
    }

    private static void setMetrixChip(Activity a, TextView tv, String text, int fillCol, int borderCol, int txtCol, boolean show) {
        if (tv == null) return;
        if (!show || text == null || text.isEmpty()) {
            tv.setVisibility(View.GONE);
            return;
        }
        tv.setText(text);
        tv.setTextColor(txtCol);
        boolean glassChips = "glass".equals(skinInfobarStyle);
        float rad = (a != null) ? dp(a, glassChips ? 1.8f : 2f) : (glassChips ? 2f : 2f);
        int stPx = (glassChips || borderCol == 0) ? 0 : ((a != null) ? Math.max(1, dp(a, 0.9f)) : 1);
        tv.setBackground(makeRoundedBg(fillCol, stPx == 0 ? 0 : borderCol, stPx, rad));
        tv.setVisibility(View.VISIBLE);
    }

    private static void applySkinStyleUi(Activity a) {
        if (a == null) return;
        boolean isCompact = "compact".equals(skinInfobarStyle);
        boolean isModern = "modern".equals(skinInfobarStyle);
        boolean isPicon = "picon".equals(skinInfobarStyle);
        boolean isZZPicon = "zzpicon".equals(skinInfobarStyle);
        boolean isBigPicon = "bigpicon".equals(skinInfobarStyle);
        boolean isMetrix = "metrix".equals(skinInfobarStyle);
        boolean isGlass = "glass".equals(skinInfobarStyle);
        boolean isModernBar = isMetrix || isGlass;
        boolean usesZZ = isZZPicon || (isModernBar && "zzpicon".equals(skinInfobarPiconType));
        boolean usesBig = isBigPicon || (isModernBar && "bigpicon".equals(skinInfobarPiconType));
        boolean hudMetrix = isMetrix && skinHudMatchMetrix;
        boolean hudGlass = (isGlass || skinFrameless || skinHudMatchGlass) && !hudMetrix;
        boolean framelessOsd = isGlass || skinFrameless;

        if (infobar != null) {
            float rad = resolveInfobarRadiusDp();
            int strokePx = isGlass ? 0 : Math.max(1, dp(a, isMetrix ? 1.0f : (isModern ? 1.0f : 1.2f)));
            int bgCol = colInfobarBg;
            int bdCol = isGlass
                    ? 0
                    : (isMetrix
                        ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                        : colInfobarBorder);
            infobar.setBackground(makeRoundedBg(bgCol, bdCol, strokePx, dp(a, rad)));

            int padH = dp(a, isCompact ? 14f : (isGlass ? 20f : (isMetrix ? 18f : (isModern ? 20f : 16f))));
            int padTop = dp(a, isMetrix ? 0f : (isGlass ? 11f : (isCompact ? 7f : (isModern ? 13f : 10f))));
            int padBot = dp(a, isCompact ? 6f : (isGlass ? 10f : (isMetrix ? 9f : (isModern ? 11f : 8f))));
            infobar.setPadding(padH, padTop, padH, padBot);

            FrameLayout.LayoutParams ibLp = (FrameLayout.LayoutParams) infobar.getLayoutParams();
            if (ibLp != null) {
                int mx = dp(a, resolveInfobarMarginXDp() + skinOverscanXDp);
                int mb = dp(a, resolveInfobarMarginBottomDp() + skinOverscanYDp);
                ibLp.setMargins(mx, 0, mx, mb);
                infobar.setLayoutParams(ibLp);
            }

            if (ibMetrixAccentBar != null) {
                if (isMetrix && skinIbAccentBarDp > 0f) {
                    ibMetrixAccentBar.setBackgroundColor(colAccent);
                    LinearLayout.LayoutParams abLp = (LinearLayout.LayoutParams) ibMetrixAccentBar.getLayoutParams();
                    if (abLp != null) {
                        abLp.height = Math.max(2, dp(a, skinIbAccentBarDp));
                        abLp.leftMargin = -padH;
                        abLp.rightMargin = -padH;
                        abLp.bottomMargin = dp(a, 7f);
                        ibMetrixAccentBar.setLayoutParams(abLp);
                    }
                    ibMetrixAccentBar.setVisibility(View.VISIBLE);
                } else {
                    ibMetrixAccentBar.setVisibility(View.GONE);
                }
            }

            if (ibChannel != null) {
                ibChannel.setTextColor(colAccent);
                ibChannel.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (isModernBar ? 28.0f : (isCompact ? 17.5f : 20.0f)) * skinFontScale);
                ibChannel.setPadding(0, 0, isModernBar ? dp(a, 12f) : 0, 0);
            }
            if (ibClock != null) {
                ibClock.setTextColor(colTextPrimary);
                ibClock.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (isModernBar ? 23.5f : 16.5f) * skinFontScale);
                ibClock.setVisibility((badgeClock && skinIbShowClock) ? View.VISIBLE : View.GONE);
            }
            if (ibClockSub != null) {
                ibClockSub.setTextColor(colTextSecondary);
                ibClockSub.setTextSize(TypedValue.COMPLEX_UNIT_SP, 11.5f * skinFontScale);
                ibClockSub.setVisibility((isModernBar && badgeClock && skinIbShowClock) ? View.VISIBLE : View.GONE);
            }
            if (ibLiveBadge != null) {
                ibLiveBadge.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.GONE : View.VISIBLE);
            }
            if (ibNowTime != null) ibNowTime.setTextColor(colAccent);
            if (ibNowTitle != null) {
                ibNowTitle.setTextColor(colTextPrimary);
                ibNowTitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, (isModernBar ? 16.5f : 16.0f) * skinFontScale);
            }
            if (ibNowRem != null) ibNowRem.setTextColor(colAccent);
            if (ibNextTime != null) ibNextTime.setTextColor(colTextSecondary);
            if (ibNextTitle != null) ibNextTitle.setTextColor(colAccentSec);
            if (ibNextDur != null) ibNextDur.setTextColor(colTextMuted);
            if (ibProgBarView != null) {
                ibProgBarView.setBackground(makeRoundedBg(
                        isGlass ? Color.argb(54, 255, 255, 255) : Color.argb(180, 28, 36, 48),
                        isGlass ? 0 : (isMetrix ? Color.argb(70, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent)) : Color.argb(100, 100, 120, 140)),
                        isGlass ? 0 : 1,
                        dp(a, (isMetrix || isGlass) ? 1f : 3f)));
            }
            if (ibStreamInfo != null) {
                ibStreamInfo.setTextColor(colTextSecondary);
                ibStreamInfo.setMaxLines(isCompact ? 1 : 2);
                ibStreamInfo.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.GONE : View.VISIBLE);
            }
            if (ibMetrixBadgesBar != null) {
                ibMetrixBadgesBar.setVisibility((isModernBar && skinIbShowBadgesBar) ? View.VISIBLE : View.GONE);
            }
            if (ibHint != null) {
                ibHint.setTextColor(colTextMuted);
                ibHint.setVisibility((isCompact || !skinIbShowHint) ? View.GONE : View.VISIBLE);
            }
            if (ibSep1View != null) {
                ibSep1View.setBackgroundColor(isGlass
                        ? Color.argb(28, 255, 255, 255)
                        : (isMetrix
                            ? Color.argb(75, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                            : colInfobarBorder));
                ibSep1View.setVisibility(isCompact ? View.GONE : View.VISIBLE);
            }
            if (ibSep2View != null) {
                ibSep2View.setBackgroundColor(isGlass
                        ? Color.argb(22, 255, 255, 255)
                        : (isMetrix
                            ? Color.argb(65, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                            : Color.argb(70, 120, 145, 170)));
            }
            if (ibNextRowView != null) {
                ibNextRowView.setVisibility((isCompact || vodMode || !skinIbShowNextEpg) ? View.GONE : View.VISIBLE);
            }
            if (ibPiconWrap != null) {
                LinearLayout.LayoutParams plp = (LinearLayout.LayoutParams) ibPiconWrap.getLayoutParams();
                if (plp != null) {
                    if (isBigPicon) {
                        plp.width = dp(a, 180f);
                        plp.height = dp(a, 108f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (usesBig) {
                        plp.width = dp(a, 176f);
                        plp.height = dp(a, 106f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isZZPicon) {
                        plp.width = dp(a, 212f);
                        plp.height = dp(a, 90f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (usesZZ) {
                        plp.width = dp(a, 204f);
                        plp.height = dp(a, 87f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isModernBar) {
                        plp.width = dp(a, 132f);
                        plp.height = dp(a, 78f);
                        plp.rightMargin = dp(a, 16f);
                    } else if (isPicon) {
                        plp.width = dp(a, 146f);
                        plp.height = dp(a, 86f);
                        plp.rightMargin = dp(a, 14f);
                    } else if (isCompact) {
                        plp.width = dp(a, 86f);
                        plp.height = dp(a, 50f);
                        plp.rightMargin = dp(a, 12f);
                    } else {
                        plp.width = dp(a, 126f);
                        plp.height = dp(a, 74f);
                        plp.rightMargin = dp(a, 14f);
                    }
                    ibPiconWrap.setLayoutParams(plp);
                }
                ibPiconWrap.setBackground(makeRoundedBg(
                        isGlass ? Color.argb(24, 255, 255, 255) : (isMetrix ? Color.argb(150, 10, 16, 26) : Color.argb(190, 14, 20, 32)),
                        isGlass ? 0 : (isMetrix ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent)) : Color.argb(120, 90, 115, 140)),
                        isGlass ? 0 : 1,
                        0f));
                ibPiconWrap.setPadding(
                        dp(a, usesBig ? 3f : (usesZZ ? 4f : 6f)),
                        dp(a, usesBig ? 2f : (usesZZ ? 3f : 5f)),
                        dp(a, usesBig ? 3f : (usesZZ ? 4f : 6f)),
                        dp(a, usesBig ? 2f : (usesZZ ? 3f : 5f)));
                if (!badgePicon || isCompact) {
                    ibPiconWrap.setVisibility(View.GONE);
                }
            }
        }
        if (topHudBar != null) {
            float hudRad = hudMetrix ? resolveInfobarRadiusDp() : (hudGlass ? 3.5f : Math.min(12f, skinRadiusDp));
            int hudBgCol = hudMetrix ? colInfobarBg : colHudBg;
            int hudBdCol = hudGlass
                    ? 0
                    : (hudMetrix
                        ? Color.argb(95, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent))
                        : colInfobarBorder);
            int hudStroke = hudGlass ? 0 : Math.max(1, dp(a, 1.0f));
            topHudBar.setBackground(makeRoundedBg(hudBgCol, hudBdCol, hudStroke, dp(a, hudRad)));
            int hPadH = dp(a, (hudMetrix || hudGlass) ? 18f : 16f);
            topHudBar.setPadding(hPadH, hudMetrix ? 0 : dp(a, hudGlass ? 8f : 6f), hPadH, dp(a, hudGlass ? 8f : 6f));
            if (topHudAccentBar != null) {
                if (hudMetrix) {
                    topHudAccentBar.setBackgroundColor(colAccent);
                    LinearLayout.LayoutParams thaLp = (LinearLayout.LayoutParams) topHudAccentBar.getLayoutParams();
                    if (thaLp != null) {
                        thaLp.height = Math.max(2, dp(a, Math.min(3f, skinIbAccentBarDp > 0f ? skinIbAccentBarDp : 2.5f)));
                        thaLp.leftMargin = -hPadH;
                        thaLp.rightMargin = -hPadH;
                        thaLp.bottomMargin = dp(a, 5f);
                        topHudAccentBar.setLayoutParams(thaLp);
                    }
                    topHudAccentBar.setVisibility(View.VISIBLE);
                } else {
                    topHudAccentBar.setVisibility(View.GONE);
                }
            }
            updateTopHudLayoutUi(a, getEffectiveHudLevel());
            if (topHudText != null) {
                topHudText.setTextColor(colTextPrimary);
                topHudText.setTextSize(TypedValue.COMPLEX_UNIT_SP,
                        (getEffectiveHudLevel() == 2 ? 10.8f : 12.0f) * skinFontScale);
            }
            if (topHudHealthText != null) {
                topHudHealthText.setTextColor(colTextSecondary);
                topHudHealthText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.6f * skinFontScale);
            }
            if (topHudSignalText != null) {
                topHudSignalText.setTextSize(TypedValue.COMPLEX_UNIT_SP, 10.6f * skinFontScale);
            }
            if (topHudGraph != null) {
                topHudGraph.setAccentColor(colAccent);
            }
            syncTopHudVisibilityUi();
        }
        if (quickZapBar != null) {
            quickZapBar.setBackground(makeRoundedBg(
                    colInfobarBg,
                    framelessOsd ? 0 : colInfobarBorder,
                    framelessOsd ? 0 : Math.max(1, dp(a, 1.2f)),
                    dp(a, framelessOsd ? 4.0f : Math.max(8f, skinRadiusDp))));
            if (qzPiconWrap != null) {
                qzPiconWrap.setBackground(makeRoundedBg(
                        framelessOsd ? Color.argb(24, 255, 255, 255) : Color.argb(180, 14, 20, 32),
                        framelessOsd ? 0 : Color.argb(110, 90, 115, 140),
                        framelessOsd ? 0 : 1,
                        0f));
            }
            FrameLayout.LayoutParams qzLp = (FrameLayout.LayoutParams) quickZapBar.getLayoutParams();
            if (qzLp != null) {
                qzLp.bottomMargin = dp(a, 22f + skinOverscanYDp);
                quickZapBar.setLayoutParams(qzLp);
            }
            if (qzChannel != null) qzChannel.setTextColor(colAccent);
            if (qzNowTitle != null) qzNowTitle.setTextColor(colTextPrimary);
            if (qzRem != null) qzRem.setTextColor(colTextSecondary);
        }
        if (trackPanel != null) {
            int tpBg = framelessOsd ? Color.argb(205, 8, 12, 20) : colInfobarBg;
            trackPanel.setBackground(makeRoundedBg(
                    tpBg,
                    framelessOsd ? 0 : colAccent,
                    framelessOsd ? 0 : Math.max(2, dp(a, 1.5f)),
                    dp(a, framelessOsd ? 5.0f : Math.max(6f, skinRadiusDp))));
            if (trackTitleView != null) {
                trackTitleView.setTextColor(colAccent);
            }
        }
        if (topPill != null) {
            topPill.setBackground(makeRoundedBg(
                    framelessOsd ? Color.argb(202, 8, 13, 22) : colInfobarBg,
                    framelessOsd ? 0 : colAccentSec,
                    framelessOsd ? 0 : Math.max(2, dp(a, 1.2f)),
                    dp(a, framelessOsd ? 3.5f : Math.min(14f, Math.max(6f, skinRadiusDp)))));
            FrameLayout.LayoutParams plp = (FrameLayout.LayoutParams) topPill.getLayoutParams();
            if (plp != null) {
                plp.topMargin = dp(a, (shouldShowTopHud() ? 48f : 24f) + skinOverscanYDp);
                topPill.setLayoutParams(plp);
            }
        }
    }

    public static void applySkinConfig(final String skinJson) {
        if (skinJson == null || skinJson.trim().isEmpty()) return;
        try {
            JSONObject obj = new JSONObject(skinJson);
            skinFrameless = obj.optBoolean("frameless", false);
            skinInfobarStyle = obj.optString("infobar_style", "classic");
            skinInfobarPiconType = obj.optString("infobar_picon_type", "picon");
            skinInfobarTimeoutMs = Math.max(0L, obj.optLong("infobar_timeout_ms", 6000L));
            skinHudMatchMetrix = obj.optBoolean("hud_match_metrix", "metrix".equals(skinInfobarStyle));
            skinHudMatchGlass = obj.optBoolean("hud_match_glass", "glass".equals(skinInfobarStyle) || skinFrameless);
            JSONObject ibObj = obj.optJSONObject("infobar");
            if (ibObj != null) {
                skinIbRadiusDp = (float) ibObj.optDouble("radius_dp", -1.0);
                skinIbMarginXDp = (float) ibObj.optDouble("margin_x_dp", -1.0);
                skinIbMarginBottomDp = (float) ibObj.optDouble("margin_bottom_dp", -1.0);
                skinIbAccentBarDp = (float) ibObj.optDouble("accent_bar_dp", 3.0);
                skinIbShowClock = ibObj.optBoolean("show_clock", true);
                skinIbShowNextEpg = ibObj.optBoolean("show_next_epg", true);
                skinIbShowBadgesBar = ibObj.optBoolean("show_badges_bar", true);
                skinIbShowHint = ibObj.optBoolean("show_hint", true);
                if (ibObj.has("timeout_ms")) {
                    skinInfobarTimeoutMs = Math.max(0L, ibObj.optLong("timeout_ms", skinInfobarTimeoutMs));
                }
                skinHudMatchMetrix = ibObj.optBoolean("hud_match_style", true) && "metrix".equals(skinInfobarStyle);
                skinHudMatchGlass = ibObj.optBoolean("hud_match_style", true)
                        && ("glass".equals(skinInfobarStyle) || skinFrameless) && !skinHudMatchMetrix;
            } else {
                skinIbRadiusDp = -1f;
                skinIbMarginXDp = -1f;
                skinIbMarginBottomDp = -1f;
                skinIbAccentBarDp = 3.0f;
                skinIbShowClock = true;
                skinIbShowNextEpg = true;
                skinIbShowBadgesBar = true;
                skinIbShowHint = true;
            }
            skinTopHudWanted = obj.optBoolean("top_hud", false);
            skinHudLevel = obj.has("hud_level")
                    ? Math.max(0, Math.min(2, obj.optInt("hud_level", 0)))
                    : (skinTopHudWanted ? 1 : 0);
            int prefDef = (skinHudLevel > 0) ? skinHudLevel : 2;
            skinHudPreferredLevel = (obj.optInt("hud_preferred_level", prefDef) == 1) ? 1 : 2;
            hudUserLevel = -1;
            topHudUserOverride = false;
            skinRadiusDp = (float) obj.optDouble("radius_dp", 12.0);
            skinOverscanXDp = (float) obj.optDouble("overscan_x_dp", 0.0);
            skinOverscanYDp = (float) obj.optDouble("overscan_y_dp", 0.0);
            skinFontScale = Math.max(0.8f, Math.min(1.3f, (float) obj.optDouble("font_scale", 1.0)));

            JSONObject cols = obj.optJSONObject("colors");
            if (cols != null) {
                colInfobarBg = cols.optInt("infobar_bg", colInfobarBg);
                colInfobarBorder = cols.optInt("infobar_border", colInfobarBorder);
                colHudBg = cols.optInt("hud_bg", colHudBg);
                colAccent = cols.optInt("accent", colAccent);
                colAccentSec = cols.optInt("accent_secondary", colAccentSec);
                colTextPrimary = cols.optInt("text_primary", colTextPrimary);
                colTextSecondary = cols.optInt("text_secondary", colTextSecondary);
                colTextMuted = cols.optInt("text_muted", colTextMuted);
                colLiveDot = cols.optInt("live_dot", colLiveDot);
                colError = cols.optInt("error", colError);
                colWarning = cols.optInt("warning", colWarning);
            }
            JSONObject bd = obj.optJSONObject("badges");
            if (bd != null) {
                badgePicon = bd.optBoolean("picon", true);
                badgeClock = bd.optBoolean("clock", true);
                badgeResolution = bd.optBoolean("resolution", true);
                badgeFps = bd.optBoolean("fps", true);
                badgeHz = bd.optBoolean("hz", true);
                badgeCodec = bd.optBoolean("codec", true);
                badgeBitrate = bd.optBoolean("bitrate", true);
                badgeAudio = bd.optBoolean("audio", true);
                badgeDrop = bd.optBoolean("drop", true);
                badgeEngine = bd.optBoolean("engine", true);
                badgeHdr = bd.optBoolean("hdr", true);
                badgeAtmos = bd.optBoolean("atmos", true);
                badgeSignal = bd.optBoolean("signal", true);
                badgeBuffer = bd.optBoolean("buffer", true);
                badgeGraph = bd.optBoolean("graph", true);
            }
        } catch (Throwable t) {
            Log.w(TAG, "applySkinConfig parse error", t);
            return;
        }
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                applySkinStyleUi(activity);
            }
        });
    }

    public static boolean toggleTopHud() {
        return toggleHudMode(0) > 0;
    }

    public static boolean isTopHudVisible() {
        return topHudBar != null && topHudBar.getVisibility() == View.VISIBLE;
    }

    public static void setVodBadge(final String badge) {
        String clean = (badge != null) ? badge.trim().toUpperCase(Locale.ROOT) : "";
        vodBadge = clean.isEmpty() ? "REC" : clean;
    }

    public static void setVodMode(final boolean enabled) {
        vodMode = enabled;
        if (!enabled) {
            vodBadge = "REC";
            pausedState = false;
            pendingSeekMs = -1L;
        }
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (ibNextRowView != null) {
                        boolean isCompact = "compact".equals(skinInfobarStyle);
                        ibNextRowView.setVisibility((isCompact || vodMode) ? View.GONE : View.VISIBLE);
                    }
                }
            });
        }
    }

    public static boolean isPaused() {
        return pausedState;
    }

    public static void setAfrMode(final String mode) {
        if ("off".equals(mode) || "force_50hz".equals(mode)) {
            afrMode = mode;
        } else {
            afrMode = "auto";
        }
        autoRefreshRate = !"off".equals(afrMode);
        Log.i(TAG, "setAfrMode: " + afrMode);
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if ("off".equals(afrMode)) {
                    restoreDisplayRefreshRateUi(activity);
                } else if (active && inFullscreen) {
                    applyRefreshRateSyncUi(activity);
                }
            }
        });
    }

    public static long getPositionMs() {
        if (exoPlayer != null && active) {
            try {
                long p = exoPlayer.getCurrentPosition();
                if (p >= 0L) lastPosMs = p;
            } catch (Throwable ignored) {
            }
        }
        return lastPosMs;
    }

    public static long getDurationMs() {
        if (exoPlayer != null && active) {
            try {
                long d = exoPlayer.getDuration();
                if (d != C.TIME_UNSET && d > 0L) lastDurMs = d;
            } catch (Throwable ignored) {
            }
        }
        return lastDurMs;
    }

    public static void seekToMs(final long posMs) {
        final long target = Math.max(0L, posMs);
        final Activity activity = getActivity();
        if (activity == null) {
            pendingSeekMs = target;
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (exoPlayer != null && active && playbackState == 2) {
                    try {
                        exoPlayer.seekTo(target);
                        lastPosMs = target;
                        refreshDynamicInfobarUi();
                        return;
                    } catch (Throwable ignored) {
                    }
                }
                pendingSeekMs = target;
            }
        });
    }

    public static void seekByMs(final long deltaMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (exoPlayer == null || !active) return;
                try {
                    long cur = Math.max(0L, exoPlayer.getCurrentPosition());
                    long dur = exoPlayer.getDuration();
                    long target = Math.max(0L, cur + deltaMs);
                    if (dur != C.TIME_UNSET && dur > 0L && target > dur - 1500L) {
                        target = Math.max(0L, dur - 1500L);
                    }
                    exoPlayer.seekTo(target);
                    lastPosMs = target;
                    long sec = Math.abs(deltaMs) / 1000L;
                    String sign = deltaMs >= 0 ? "+" : "-";
                    String step = (sec >= 60L && sec % 60L == 0L) ? ((sec / 60L) + " min") : (sec + " s");
                    showTopPillUi(sign + step + "  (" + fmtHmsMs(target) + ")", 2200);
                    refreshDynamicInfobarUi();
                } catch (Throwable t) {
                    Log.w(TAG, "seekByMs failed", t);
                }
            }
        });
    }

    public static boolean togglePause() {
        final boolean targetPause = !pausedState;
        pausedState = targetPause;
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    if (exoPlayer == null || !active) return;
                    try {
                        if (targetPause) {
                            exoPlayer.pause();
                            lastStatus = "EXO: PAUZA";
                            showTopPillUi("PAUZA  •  " + fmtHmsMs(getPositionMs()), 2600);
                        } else {
                            exoPlayer.play();
                            lastStatus = vodMode ? ("EXO: " + vodBadge) : "EXO: LIVE";
                            showTopPillUi("WZNOWIONO", 1800);
                        }
                        refreshDynamicInfobarUi();
                    } catch (Throwable t) {
                        Log.w(TAG, "togglePause failed", t);
                    }
                }
            });
        }
        return targetPause;
    }

    private static double getDetectedVideoFps() {
        if (lastVideoFps <= 1.0 && exoPlayer != null) {
            try {
                Format vf = exoPlayer.getVideoFormat();
                if (vf != null && vf.frameRate > 1.0f && vf.frameRate < 240.0f) {
                    lastVideoFps = snapStandardFps((double) vf.frameRate);
                }
            } catch (Throwable ignored) {
            }
        }
        if (lastVideoFps > 1.0 && lastVideoFps < 240.0) {
            // Jeśli dekoder sprzętowy podwaja klatkaż (np. 25i -> 50p), pokaż realną liczbę klatek na wyjściu
            if (measuredVideoFps > 1.0 && Math.abs(measuredVideoFps - lastVideoFps * 2.0) <= 1.5) {
                return measuredVideoFps;
            }
            return lastVideoFps;
        }
        if (measuredVideoFps > 1.0 && measuredVideoFps < 240.0) {
            return measuredVideoFps;
        }
        sampleTunneledFpsFromCounters();
        if (measuredVideoFps > 1.0 && measuredVideoFps < 240.0) {
            return measuredVideoFps;
        }
        return 0.0;
    }

    private static double getRefreshRateTargetFps() {
        double detected = getDetectedVideoFps();
        if (detected > 1.0 && detected < 240.0) {
            return detected;
        }
        // Fallback wyłącznie dla europejskiego DVB live (nie dla plików VOD/MKV, które mają np. 23.976/24 fps)
        if (!vodMode && lastVideoW > 0 && lastVideoH > 0) {
            return 25.0;
        }
        return 0.0;
    }

    private static void applyRefreshRateSyncUi(Activity activity) {
        if (activity == null) {
            return;
        }
        if ("off".equals(afrMode) || !autoRefreshRate) {
            return;
        }
        // W trybie EXO TUNNELED późna zmiana trybu HDMI (>2.5s po starcie) potrafi zamrozić tunelowany potok A/V
        if (streamTunneled && hasBeenReady && firstReadyElapsedMs > 0L
                && (SystemClock.elapsedRealtime() - firstReadyElapsedMs) > 2500L) {
            return;
        }
        boolean force50 = "force_50hz".equals(afrMode);
        float contentFps = (float) getRefreshRateTargetFps();
        if (!force50 && contentFps <= 1.0f) {
            return;
        }

        // Dla 25 fps, 50 fps lub trybu force_50hz docelowym trybem HDMI jest 50.0 Hz (bez judderu)
        float targetHz = force50 ? 50.0f : 0f;
        if (!force50) {
            if ((contentFps >= 48.0f && contentFps <= 52.0f) || (contentFps >= 24.5f && contentFps <= 25.5f)) {
                targetHz = 50.0f;
            } else if ((contentFps >= 58.0f && contentFps <= 61.0f) || (contentFps >= 29.5f && contentFps <= 30.5f)) {
                targetHz = 60.0f;
            } else if (contentFps >= 23.5f && contentFps <= 24.2f) {
                targetHz = contentFps;
            }
        }

        // [1] Przełączenie trybu wyświetlania HDMI (Display.Mode) na urządzeniach z obsługą 50 Hz (np. Mi Box 4K)
        if (inFullscreen && targetHz > 0f && Build.VERSION.SDK_INT >= 23) {
            try {
                Display disp = null;
                if (Build.VERSION.SDK_INT >= 30) {
                    try {
                        Method gd = Activity.class.getMethod("getDisplay");
                        disp = (Display) gd.invoke(activity);
                    } catch (Throwable ignored) {
                    }
                }
                if (disp == null && activity.getWindowManager() != null) {
                    disp = activity.getWindowManager().getDefaultDisplay();
                }
                if (disp != null) {
                    Display.Mode cur = disp.getMode();
                    if (cur != null) {
                        currentDisplayHz = cur.getRefreshRate();
                    }
                    Display.Mode[] modes = disp.getSupportedModes();
                    if (cur != null && modes != null && modes.length > 1) {
                        Display.Mode best = null;
                        float bestDiff = 999f;
                        for (Display.Mode dm : modes) {
                            if (dm.getPhysicalWidth() == cur.getPhysicalWidth()
                                    && dm.getPhysicalHeight() == cur.getPhysicalHeight()) {
                                float diff = Math.abs(dm.getRefreshRate() - targetHz);
                                if (diff < bestDiff) {
                                    bestDiff = diff;
                                    best = dm;
                                }
                            }
                        }
                        if (best != null && bestDiff <= 0.6f) {
                            int bestId = best.getModeId();
                            if (bestId != appliedDisplayModeId && bestId != cur.getModeId()) {
                                Window win = activity.getWindow();
                                if (win != null) {
                                    WindowManager.LayoutParams wlp = win.getAttributes();
                                    wlp.preferredDisplayModeId = bestId;
                                    win.setAttributes(wlp);
                                    appliedDisplayModeId = bestId;
                                    currentDisplayHz = best.getRefreshRate();
                                    Log.i(TAG, "DisplayMode -> id=" + bestId + " "
                                            + best.getPhysicalWidth() + "x" + best.getPhysicalHeight()
                                            + " @" + best.getRefreshRate() + "Hz (src=" + contentFps + "fps)");
                                }
                            }
                        }
                    }
                }
            } catch (Throwable t) {
                Log.w(TAG, "applyDisplayMode failed", t);
            }
        }

        // [2] Zgłoszenie kadencji klatek do SurfaceFlinger (Android 11 / API 30+, np. Philips TV)
        if (Build.VERSION.SDK_INT >= 30 && videoView != null && videoView.getHolder() != null) {
            try {
                Surface surf = videoView.getHolder().getSurface();
                float sfrVal = "force_50hz".equals(afrMode) ? 50.0f : contentFps;
                if (surf != null && surf.isValid() && sfrVal > 1.0f && Math.abs(sfrVal - appliedSurfaceFrameRate) > 0.2f) {
                    boolean invoked3 = false;
                    if (Build.VERSION.SDK_INT >= 31) {
                        try {
                            Method sfr3 = Surface.class.getMethod("setFrameRate", float.class, int.class, int.class);
                            // 1 = FRAME_RATE_COMPATIBILITY_FIXED_SOURCE, 1 = CHANGE_FRAME_RATE_ALWAYS
                            sfr3.invoke(surf, sfrVal, 1, 1);
                            invoked3 = true;
                        } catch (Throwable ignored3) {
                        }
                    }
                    if (!invoked3) {
                        Method sfr = Surface.class.getMethod("setFrameRate", float.class, int.class);
                        sfr.invoke(surf, sfrVal, 1);
                    }
                    appliedSurfaceFrameRate = sfrVal;
                    Log.i(TAG, "Surface.setFrameRate -> " + sfrVal + " fps (mode=" + afrMode + ", api31=" + invoked3 + ")");
                }
            } catch (Throwable ignored) {
            }
        }
    }

    private static void restoreDisplayRefreshRateUi(Activity activity) {
        if (appliedDisplayModeId != 0 && activity != null && Build.VERSION.SDK_INT >= 23) {
            try {
                Window win = activity.getWindow();
                if (win != null) {
                    WindowManager.LayoutParams wlp = win.getAttributes();
                    if (wlp.preferredDisplayModeId != 0) {
                        wlp.preferredDisplayModeId = 0;
                        win.setAttributes(wlp);
                        Log.i(TAG, "DisplayMode restored -> system default");
                    }
                }
            } catch (Throwable ignored) {
            }
            appliedDisplayModeId = 0;
        }
        if (appliedSurfaceFrameRate != 0f && Build.VERSION.SDK_INT >= 30
                && videoView != null && videoView.getHolder() != null) {
            try {
                Surface surf = videoView.getHolder().getSurface();
                if (surf != null && surf.isValid()) {
                    Method sfr = Surface.class.getMethod("setFrameRate", float.class, int.class);
                    sfr.invoke(surf, 0f, 0);
                }
            } catch (Throwable ignored) {
            }
            appliedSurfaceFrameRate = 0f;
        }
    }

    private static Activity getActivity() {
        return PythonActivity.mActivity;
    }

    private static int dp(Activity a, float v) {
        return Math.round(TypedValue.applyDimension(
                TypedValue.COMPLEX_UNIT_DIP, v, a.getResources().getDisplayMetrics()));
    }

    private static GradientDrawable makeRoundedBg(int fillColor, int strokeColor, int strokePx, float radiusPx) {
        GradientDrawable gd = new GradientDrawable();
        gd.setColor(fillColor);
        gd.setCornerRadius(radiusPx);
        if (strokePx > 0) {
            gd.setStroke(strokePx, strokeColor);
        }
        return gd;
    }

    private static TextView makeTv(Activity a, float spSize, int color, boolean bold) {
        TextView tv = new TextView(a);
        tv.setTextSize(TypedValue.COMPLEX_UNIT_SP, spSize);
        tv.setTextColor(color);
        if (bold) {
            tv.setTypeface(Typeface.DEFAULT_BOLD);
        }
        tv.setSingleLine(true);
        tv.setEllipsize(TextUtils.TruncateAt.END);
        return tv;
    }

    private static void buildInfobarUi(Activity a, FrameLayout content) {
        infobar = new LinearLayout(a);
        infobar.setOrientation(LinearLayout.VERTICAL);
        infobar.setBackground(makeRoundedBg(
                Color.argb(232, 8, 13, 22),
                Color.argb(175, 86, 196, 245),
                Math.max(2, dp(a, 1.2f)),
                dp(a, 12)
        ));
        infobar.setPadding(dp(a, 16), dp(a, 11), dp(a, 16), dp(a, 9));
        infobar.setVisibility(View.GONE);

        ibMetrixAccentBar = new View(a);
        ibMetrixAccentBar.setBackgroundColor(colAccent);
        ibMetrixAccentBar.setVisibility(View.GONE);
        infobar.addView(ibMetrixAccentBar, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, Math.max(2, dp(a, 3f))));

        LinearLayout topRow = new LinearLayout(a);
        topRow.setOrientation(LinearLayout.HORIZONTAL);
        topRow.setGravity(Gravity.CENTER_VERTICAL);

        ibChannel = makeTv(a, 20f, Color.rgb(102, 206, 250), true);
        LinearLayout.LayoutParams chLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        topRow.addView(ibChannel, chLp);

        ibEngineBadge = makeTv(a, 11.5f, Color.WHITE, true);
        ibEngineBadge.setBackground(makeRoundedBg(
                Color.rgb(34, 108, 176),
                Color.rgb(112, 210, 252),
                Math.max(1, dp(a, 1f)),
                dp(a, 5)
        ));
        ibEngineBadge.setPadding(dp(a, 8), dp(a, 2), dp(a, 8), dp(a, 2));
        ibEngineBadge.setText("EXO HW");
        ibEngineBadge.setVisibility(View.GONE);
        LinearLayout.LayoutParams engLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        engLp.setMargins(dp(a, 8), 0, 0, 0);
        topRow.addView(ibEngineBadge, engLp);

        ibLiveBadge = makeTv(a, 11.5f, Color.rgb(12, 24, 18), true);
        ibLiveBadge.setBackground(makeRoundedBg(Color.rgb(76, 224, 138), 0, 0, dp(a, 5)));
        ibLiveBadge.setPadding(dp(a, 8), dp(a, 2), dp(a, 8), dp(a, 2));
        ibLiveBadge.setText("LIVE");
        LinearLayout.LayoutParams badgeLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        badgeLp.setMargins(dp(a, 8), 0, dp(a, 12), 0);
        topRow.addView(ibLiveBadge, badgeLp);

        LinearLayout clockWrap = new LinearLayout(a);
        clockWrap.setOrientation(LinearLayout.VERTICAL);
        clockWrap.setGravity(Gravity.END | Gravity.CENTER_VERTICAL);
        ibClock = makeTv(a, 16.5f, Color.rgb(225, 240, 255), true);
        ibClock.setGravity(Gravity.END);
        clockWrap.addView(ibClock, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        ibClockSub = makeTv(a, 11.5f, Color.rgb(172, 188, 206), false);
        ibClockSub.setGravity(Gravity.END);
        ibClockSub.setVisibility(View.GONE);
        clockWrap.addView(ibClockSub, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        topRow.addView(clockWrap, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        infobar.addView(topRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        View sep1 = new View(a);
        ibSep1View = sep1;
        sep1.setBackgroundColor(Color.argb(90, 102, 200, 245));
        LinearLayout.LayoutParams sep1Lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, dp(a, 1)));
        sep1Lp.setMargins(0, dp(a, 6), 0, dp(a, 7));
        infobar.addView(sep1, sep1Lp);

        LinearLayout midRow = new LinearLayout(a);
        midRow.setOrientation(LinearLayout.HORIZONTAL);
        midRow.setGravity(Gravity.CENTER_VERTICAL);

        ibPiconWrap = new FrameLayout(a);
        ibPiconWrap.setBackground(makeRoundedBg(
                Color.argb(190, 14, 20, 32),
                Color.argb(120, 90, 115, 140),
                1,
                0f
        ));
        ibPiconWrap.setPadding(dp(a, 6), dp(a, 5), dp(a, 6), dp(a, 5));

        ibPicon = new ImageView(a);
        ibPicon.setScaleType(ImageView.ScaleType.FIT_CENTER);
        ibPiconWrap.addView(ibPicon, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        LinearLayout.LayoutParams picLp = new LinearLayout.LayoutParams(dp(a, 126), dp(a, 74));
        picLp.setMargins(0, 0, dp(a, 14), 0);
        midRow.addView(ibPiconWrap, picLp);

        LinearLayout epgCol = new LinearLayout(a);
        epgCol.setOrientation(LinearLayout.VERTICAL);

        LinearLayout nowRow = new LinearLayout(a);
        nowRow.setOrientation(LinearLayout.HORIZONTAL);
        nowRow.setGravity(Gravity.CENTER_VERTICAL);

        ibNowTime = makeTv(a, 14.5f, Color.rgb(110, 208, 252), true);
        nowRow.addView(ibNowTime, new LinearLayout.LayoutParams(dp(a, 108), ViewGroup.LayoutParams.WRAP_CONTENT));

        ibNowTitle = makeTv(a, 16f, Color.rgb(245, 248, 252), true);
        LinearLayout.LayoutParams ntiLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        ntiLp.setMargins(dp(a, 6), 0, dp(a, 8), 0);
        nowRow.addView(ibNowTitle, ntiLp);

        ibNowRem = makeTv(a, 13.5f, Color.rgb(110, 208, 252), true);
        ibNowRem.setGravity(Gravity.END);
        nowRow.addView(ibNowRem, new LinearLayout.LayoutParams(dp(a, 78), ViewGroup.LayoutParams.WRAP_CONTENT));
        epgCol.addView(nowRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout progBar = new LinearLayout(a);
        ibProgBarView = progBar;
        progBar.setOrientation(LinearLayout.HORIZONTAL);
        progBar.setWeightSum(1000f);
        progBar.setBackground(makeRoundedBg(Color.argb(180, 28, 36, 48), Color.argb(100, 100, 120, 140), 1, dp(a, 3)));
        progBar.setPadding(1, 1, 1, 1);

        ibProgFill = new View(a);
        GradientDrawable progGrad = new GradientDrawable(
                GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{Color.rgb(42, 148, 255), Color.rgb(48, 224, 210), Color.rgb(104, 232, 118)}
        );
        progGrad.setCornerRadius(dp(a, 2));
        ibProgFill.setBackground(progGrad);
        ibProgEmpty = new View(a);
        ibProgEmpty.setBackgroundColor(Color.TRANSPARENT);

        progBar.addView(ibProgFill, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
        progBar.addView(ibProgEmpty, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
        LinearLayout.LayoutParams pbLp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 6));
        pbLp.setMargins(0, dp(a, 5), 0, dp(a, 6));
        epgCol.addView(progBar, pbLp);

        LinearLayout nextRow = new LinearLayout(a);
        ibNextRowView = nextRow;
        nextRow.setOrientation(LinearLayout.HORIZONTAL);
        nextRow.setGravity(Gravity.CENTER_VERTICAL);

        ibNextTime = makeTv(a, 13.5f, Color.rgb(160, 174, 190), false);
        nextRow.addView(ibNextTime, new LinearLayout.LayoutParams(dp(a, 108), ViewGroup.LayoutParams.WRAP_CONTENT));

        ibNextTitle = makeTv(a, 14.5f, Color.rgb(88, 212, 160), false);
        LinearLayout.LayoutParams nxtiLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        nxtiLp.setMargins(dp(a, 6), 0, dp(a, 8), 0);
        nextRow.addView(ibNextTitle, nxtiLp);

        ibNextDur = makeTv(a, 13f, Color.rgb(150, 164, 180), false);
        ibNextDur.setGravity(Gravity.END);
        nextRow.addView(ibNextDur, new LinearLayout.LayoutParams(dp(a, 78), ViewGroup.LayoutParams.WRAP_CONTENT));
        epgCol.addView(nextRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        midRow.addView(epgCol, new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f));
        infobar.addView(midRow, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        View sep2 = new View(a);
        ibSep2View = sep2;
        sep2.setBackgroundColor(Color.argb(70, 120, 145, 170));
        LinearLayout.LayoutParams sep2Lp = new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, Math.max(1, dp(a, 1)));
        sep2Lp.setMargins(0, dp(a, 7), 0, dp(a, 5));
        infobar.addView(sep2, sep2Lp);

        ibStreamInfo = makeTv(a, 12.5f, Color.rgb(198, 214, 232), true);
        ibStreamInfo.setSingleLine(false);
        ibStreamInfo.setMaxLines(2);
        ibStreamInfo.setText("Analiza strumienia (Media3)...");
        infobar.addView(ibStreamInfo, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        ibMetrixBadgesBar = new LinearLayout(a);
        ibMetrixBadgesBar.setOrientation(LinearLayout.HORIZONTAL);
        ibMetrixBadgesBar.setGravity(Gravity.CENTER_VERTICAL);
        ibMetrixBadgesBar.setVisibility(View.GONE);
        mxBadgeStatus = makeMetrixChip(a, ibMetrixBadgesBar, "LIVE");
        mxBadgeRes = makeMetrixChip(a, ibMetrixBadgesBar, "FHD");
        mxBadgeAspect = makeMetrixChip(a, ibMetrixBadgesBar, "16:9");
        mxBadgeVCodec = makeMetrixChip(a, ibMetrixBadgesBar, "H.264");
        mxBadgeHdr = makeMetrixChip(a, ibMetrixBadgesBar, "HDR");
        mxBadgeAudio = makeMetrixChip(a, ibMetrixBadgesBar, "AC3");
        mxBadgeAtmos = makeMetrixChip(a, ibMetrixBadgesBar, "ATMOS");
        mxBadgeFpsHz = makeMetrixChip(a, ibMetrixBadgesBar, "50fps");
        mxBadgeBitrate = makeMetrixChip(a, ibMetrixBadgesBar, "0.0 Mbps");
        mxBadgeEngine = makeMetrixChip(a, ibMetrixBadgesBar, "HW");
        mxBadgeDrop = makeMetrixChip(a, ibMetrixBadgesBar, "DROP 0");
        mxBadgeSub = makeMetrixChip(a, ibMetrixBadgesBar, "SUB");
        mxBadgeSource = makeMetrixChip(a, ibMetrixBadgesBar, "ENIGMA2");
        LinearLayout.LayoutParams mbLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        mbLp.topMargin = dp(a, 2);
        mbLp.bottomMargin = dp(a, 2);
        infobar.addView(ibMetrixBadgesBar, mbLp);

        ibHint = makeTv(a, 10.5f, Color.rgb(132, 150, 170), false);
        ibHint.setText(ibHintText);
        LinearLayout.LayoutParams hintLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        hintLp.setMargins(0, dp(a, 3), 0, 0);
        infobar.addView(ibHint, hintLp);

        FrameLayout.LayoutParams ibLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.WRAP_CONTENT
        );
        ibLp.gravity = Gravity.BOTTOM;
        ibLp.setMargins(dp(a, 28), 0, dp(a, 28), dp(a, 18));
        content.addView(infobar, ibLp);
        buildTopHudUi(a, content);
        applySkinStyleUi(a);
    }

    private static void buildTrackMenuUi(Activity a, FrameLayout content) {
        trackPanel = new LinearLayout(a);
        trackPanel.setOrientation(LinearLayout.VERTICAL);
        trackPanel.setBackground(makeRoundedBg(
                Color.argb(238, 9, 14, 24),
                Color.argb(215, 86, 196, 245),
                Math.max(2, dp(a, 1.5f)),
                dp(a, 14)
        ));
        trackPanel.setPadding(dp(a, 18), dp(a, 14), dp(a, 18), dp(a, 12));
        trackPanel.setVisibility(View.GONE);

        trackTitleView = makeTv(a, 17.5f, Color.rgb(102, 206, 250), true);
        trackTitleView.setText("AUDIO I NAPISY");
        trackPanel.addView(trackTitleView, new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        LinearLayout tabsRow = new LinearLayout(a);
        tabsRow.setOrientation(LinearLayout.HORIZONTAL);
        LinearLayout.LayoutParams tabsLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        tabsLp.setMargins(0, dp(a, 10), 0, dp(a, 10));

        tabAudioBtn = makeTv(a, 14.5f, Color.WHITE, true);
        tabAudioBtn.setGravity(Gravity.CENTER);
        tabAudioBtn.setPadding(dp(a, 10), dp(a, 8), dp(a, 10), dp(a, 8));
        LinearLayout.LayoutParams taLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        taLp.setMargins(0, 0, dp(a, 6), 0);
        tabsRow.addView(tabAudioBtn, taLp);

        tabSubBtn = makeTv(a, 14.5f, Color.WHITE, true);
        tabSubBtn.setGravity(Gravity.CENTER);
        tabSubBtn.setPadding(dp(a, 10), dp(a, 8), dp(a, 10), dp(a, 8));
        LinearLayout.LayoutParams tsLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        tsLp.setMargins(dp(a, 4), 0, dp(a, 4), 0);
        tabsRow.addView(tabSubBtn, tsLp);

        tabVideoBtn = makeTv(a, 14.0f, Color.WHITE, true);
        tabVideoBtn.setGravity(Gravity.CENTER);
        tabVideoBtn.setPadding(dp(a, 8), dp(a, 8), dp(a, 8), dp(a, 8));
        tabVideoBtn.setText("WIDEO (DV/HDR)");
        tabVideoBtn.setVisibility(View.GONE);
        LinearLayout.LayoutParams tvLp = new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.WRAP_CONTENT, 1f);
        tvLp.setMargins(dp(a, 4), 0, 0, 0);
        tabsRow.addView(tabVideoBtn, tvLp);

        trackPanel.addView(tabsRow, tabsLp);

        trackScroll = new ScrollView(a);
        trackListBox = new LinearLayout(a);
        trackListBox.setOrientation(LinearLayout.VERTICAL);
        trackScroll.addView(trackListBox, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));
        LinearLayout.LayoutParams scLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, dp(a, 245));
        trackPanel.addView(trackScroll, scLp);

        TextView footer = makeTv(a, 11.5f, Color.rgb(148, 164, 184), false);
        footer.setGravity(Gravity.CENTER);
        footer.setText("▲▼ Wybór   •   ◄► Zakładka   •   OK Zatwierdź   •   WSTECZ Zamknij");
        LinearLayout.LayoutParams ftLp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        ftLp.setMargins(0, dp(a, 10), 0, 0);
        trackPanel.addView(footer, ftLp);

        FrameLayout.LayoutParams tpLp = new FrameLayout.LayoutParams(dp(a, 600), ViewGroup.LayoutParams.WRAP_CONTENT);
        tpLp.gravity = Gravity.CENTER;
        content.addView(trackPanel, tpLp);

        topPill = makeTv(a, 15.5f, Color.WHITE, true);
        topPill.setBackground(makeRoundedBg(
                Color.argb(232, 12, 24, 42),
                Color.argb(215, 76, 224, 138),
                Math.max(2, dp(a, 1.2f)),
                dp(a, 10)
        ));
        topPill.setPadding(dp(a, 20), dp(a, 10), dp(a, 20), dp(a, 10));
        topPill.setVisibility(View.GONE);
        FrameLayout.LayoutParams pillLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        pillLp.gravity = Gravity.TOP | Gravity.CENTER_HORIZONTAL;
        pillLp.topMargin = dp(a, 24);
        content.addView(topPill, pillLp);
    }

    private static void ensureViewsUi(final Activity activity) {
        if (videoContainer != null && aspectLayout != null && videoView != null) {
            return;
        }
        final FrameLayout content = (FrameLayout) activity.findViewById(android.R.id.content);

        // Zewnętrzny FrameLayout zawsze przykrywa 100% okna PIP lub pełnego ekranu (brak prześwitywania pikony Kivy)
        videoContainer = new FrameLayout(activity);
        videoContainer.setBackgroundColor(Color.BLACK);
        videoContainer.setVisibility(View.GONE);

        aspectLayout = new AspectRatioFrameLayout(activity);
        aspectLayout.setResizeMode(AspectRatioFrameLayout.RESIZE_MODE_FIT);
        FrameLayout.LayoutParams arLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        );
        arLp.gravity = Gravity.CENTER;
        videoContainer.addView(aspectLayout, arLp);

        videoView = new SurfaceView(activity);
        videoView.setZOrderMediaOverlay(true);
        videoView.setKeepScreenOn(true);
        videoView.setVisibility(View.GONE);
        FrameLayout.LayoutParams svLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        );
        svLp.gravity = Gravity.CENTER;
        aspectLayout.addView(videoView, svLp);

        subtitleView = new SubtitleView(activity);
        subtitleView.setUserDefaultStyle();
        subtitleView.setUserDefaultTextSize();
        FrameLayout.LayoutParams subLp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT,
                ViewGroup.LayoutParams.MATCH_PARENT
        );
        aspectLayout.addView(subtitleView, subLp);

        FrameLayout.LayoutParams boxLp = new FrameLayout.LayoutParams(2, 2);
        boxLp.gravity = Gravity.TOP | Gravity.LEFT;
        content.addView(videoContainer, boxLp);

        buildInfobarUi(activity, content);
        buildTrackMenuUi(activity, content);
        applySkinStyleUi(activity);
    }

    private static void releaseExoPlayerUi() {
        uiHandler.removeCallbacks(fpsVerifyRunnable);
        uiHandler.removeCallbacks(hlsStallWatchdogRunnable);
        uiHandler.removeCallbacks(vodStallWatchdogRunnable);
        vodStallSinceMs = 0L;
        vodLastProgressPosMs = -1L;
        bufferingSinceMs = 0L;
        abortActiveHttpSourcesAsync();
        if (exoPlayer != null) {
            try {
                if (videoView != null) {
                    exoPlayer.clearVideoSurfaceView(videoView);
                }
                exoPlayer.stop();
                exoPlayer.release();
            } catch (Throwable ignored) {
            }
            exoPlayer = null;
        }
        trackSelector = null;
        if (subtitleView != null) {
            try {
                subtitleView.setCues(null);
            } catch (Throwable ignored) {
            }
        }
    }

    private static void setPlayerSourceUi(ExoPlayer player, String cleanUrl, boolean isHls, DataSource.Factory dataSourceFactory) {
        MediaItem item = MediaItem.fromUri(Uri.parse(cleanUrl));
        if (isHls) {
            HlsMediaSource hlsSource = new HlsMediaSource.Factory(dataSourceFactory)
                    .setAllowChunklessPreparation(false)
                    .createMediaSource(item);
            player.setMediaSource(hlsSource);
        } else {
            player.setMediaItem(item);
        }
    }

    private static void scheduleHlsRecoveryUi(final int gen, final String reasonTag) {
        if (gen != playbackGen || !active || !currentStreamHls || currentUrl == null || currentUrl.isEmpty()) {
            return;
        }
        final String recUrl = currentUrl;
        playbackState = 1;
        lastStatus = "EXO: Wznawiam HLS...";
        releaseExoPlayerUi();
        uiHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active || !recUrl.equals(currentUrl)) {
                    return;
                }
                try {
                    Activity act = getActivity();
                    if (act == null) return;
                    String[] ua = extractAuthAndCleanUrl(recUrl);
                    resetFpsAndCounters();
                    resetBitrateMeter(true);
                    ExoPlayer recPlayer = createExoPlayerUi(act, gen, false, ua[1], false, false, true, ua[0]);
                    recPlayer.setVideoSurfaceView(videoView);
                    recPlayer.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                    recPlayer.prepare();
                    recPlayer.play();
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "EXO BŁĄD: " + reasonTag;
                    Log.e(TAG, "HLS recovery failed", t);
                }
            }
        }, 900L);
    }

    private static void scheduleE2iRecoveryUi(final int gen, final boolean wantTunneled, final String reasonTag) {
        if (gen != playbackGen || !active || !currentStreamE2i || currentUrl == null || currentUrl.isEmpty()) {
            return;
        }
        final String recUrl = currentUrl;
        playbackState = 1;
        lastStatus = "EXO: Wznawiam strumień...";
        Log.w(TAG, "ExoPlayer E2iProxy recovery #" + e2iRecoveryCount + " (" + reasonTag + ") for url=" + redactUrl(recUrl));
        releaseExoPlayerUi();
        uiHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active || !recUrl.equals(currentUrl)) {
                    return;
                }
                try {
                    Activity act = getActivity();
                    if (act == null) return;
                    String[] ua = extractAuthAndCleanUrl(recUrl);
                    resetFpsAndCounters();
                    resetBitrateMeter(true);
                    ExoPlayer recPlayer = createExoPlayerUi(act, gen, wantTunneled, ua[1], true, false, false, ua[0]);
                    recPlayer.setVideoSurfaceView(videoView);
                    recPlayer.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                    recPlayer.prepare();
                    recPlayer.play();
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "EXO BŁĄD: " + reasonTag;
                    Log.e(TAG, "E2iProxy recovery failed", t);
                }
            }
        }, 650L);
    }

    private static boolean scheduleStartupRetryUi(final int gen, final boolean wantTunneled,
                                                  final String authHeader, final boolean isE2iProxy,
                                                  final boolean isDirectEnigmaDvb, final boolean isHls,
                                                  final String reasonTag) {
        if (hasBeenReady || initRetryCount >= 2 || !active || currentUrl == null || currentUrl.isEmpty()) {
            return false;
        }
        initRetryCount++;
        final long delayMs = (initRetryCount == 1) ? 500L : 1200L;
        final String retryUrl = currentUrl;
        playbackState = 1;
        lastStatus = "EXO: Ponawiam połączenie (" + initRetryCount + "/2)...";
        Log.w(TAG, "ExoPlayer startup " + reasonTag + " -> retry #" + initRetryCount
                + " in " + delayMs + "ms for url=" + redactUrl(retryUrl));
        releaseExoPlayerUi();
        uiHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active || !retryUrl.equals(currentUrl)) {
                    return;
                }
                try {
                    Activity act = getActivity();
                    if (act == null) return;
                    String[] ua = extractAuthAndCleanUrl(retryUrl);
                    resetFpsAndCounters();
                    resetBitrateMeter(isE2iProxy || isHls);
                    ExoPlayer retryPlayer = createExoPlayerUi(act, gen, wantTunneled, authHeader, isE2iProxy, isDirectEnigmaDvb, isHls, ua[0]);
                    retryPlayer.setVideoSurfaceView(videoView);
                    retryPlayer.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                    retryPlayer.prepare();
                    retryPlayer.play();
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "EXO BŁĄD: " + reasonTag;
                    Log.e(TAG, "ExoPlayer retry failed", t);
                }
            }
        }, delayMs);
        return true;
    }

    private static class BufferedReadAheadDataSource implements DataSource {
        private static final int CHUNK_SIZE = 262144; // 256 KB

        private static class Chunk {
            final byte[] data;
            final int len;
            final boolean eof;
            final IOException err;

            Chunk(byte[] data, int len, boolean eof, IOException err) {
                this.data = data;
                this.len = len;
                this.eof = eof;
                this.err = err;
            }
        }

        private final DataSource inner;
        private final int maxQueueChunks;
        private ArrayBlockingQueue<Chunk> queue;
        private ArrayBlockingQueue<byte[]> freePool;
        private volatile boolean closed = false;
        private volatile boolean readerStarted = false;
        private Thread readerThread = null;
        private Chunk curChunk = null;
        private int curOff = 0;

        BufferedReadAheadDataSource(DataSource inner) {
            this.inner = inner;
            long maxHeap = Runtime.getRuntime().maxMemory();
            long budget = Math.max(16L * 1024L * 1024L, Math.min(32L * 1024L * 1024L, (maxHeap * 6L) / 100L));
            this.maxQueueChunks = Math.max(48, Math.min(128, (int) (budget / CHUNK_SIZE)));
        }

        @Override
        public void addTransferListener(TransferListener transferListener) {
            inner.addTransferListener(transferListener);
        }

        @Override
        public long open(DataSpec dataSpec) throws IOException {
            stopReader();
            closed = false;
            curChunk = null;
            curOff = 0;
            queue = new ArrayBlockingQueue<Chunk>(maxQueueChunks);
            freePool = new ArrayBlockingQueue<byte[]>(maxQueueChunks + 2);
            return inner.open(dataSpec);
        }

        private void recycleBuffer(byte[] b) {
            ArrayBlockingQueue<byte[]> fp = this.freePool;
            if (b != null && fp != null && b.length == CHUNK_SIZE) {
                fp.offer(b);
            }
        }

        private void ensureReaderStarted() {
            if (readerStarted || closed) return;
            readerStarted = true;
            final ArrayBlockingQueue<Chunk> q = this.queue;
            final ArrayBlockingQueue<byte[]> fp = this.freePool;
            Thread t = new Thread(new Runnable() {
                @Override
                public void run() {
                    int allocated = 0;
                    int maxAlloc = maxQueueChunks + 2;
                    try {
                        while (!closed) {
                            byte[] buf = fp.poll();
                            if (buf == null) {
                                if (allocated < maxAlloc) {
                                    buf = new byte[CHUNK_SIZE];
                                    allocated++;
                                } else {
                                    buf = fp.poll(200L, TimeUnit.MILLISECONDS);
                                    if (buf == null) continue;
                                }
                            }
                            int filled = 0;
                            boolean hitEof = false;
                            while (filled < CHUNK_SIZE && !closed) {
                                int n = inner.read(buf, filled, CHUNK_SIZE - filled);
                                if (n == C.RESULT_END_OF_INPUT || n < 0) {
                                    hitEof = true;
                                    break;
                                }
                                if (n > 0) {
                                    filled += n;
                                    if (filled >= 65536 && q.isEmpty()) {
                                        break;
                                    }
                                }
                            }
                            if (filled > 0) {
                                Chunk c = new Chunk(buf, filled, false, null);
                                boolean pushed = false;
                                while (!closed) {
                                    if (q.offer(c, 200L, TimeUnit.MILLISECONDS)) {
                                        pushed = true;
                                        break;
                                    }
                                }
                                if (!pushed) {
                                    fp.offer(buf);
                                }
                            } else {
                                fp.offer(buf);
                            }
                            if (hitEof) {
                                Chunk eofC = new Chunk(null, 0, true, null);
                                while (!closed) {
                                    if (q.offer(eofC, 200L, TimeUnit.MILLISECONDS)) break;
                                }
                                break;
                            }
                        }
                    } catch (InterruptedException ignored) {
                    } catch (IOException ioe) {
                        if (!closed) {
                            q.offer(new Chunk(null, 0, false, ioe));
                        }
                    } catch (Throwable t) {
                        if (!closed) {
                            q.offer(new Chunk(null, 0, false, new IOException("Read-ahead error: " + t.getMessage(), t)));
                        }
                    }
                }
            }, "HttpVodReadAhead");
            t.setDaemon(true);
            this.readerThread = t;
            t.start();
        }

        @Override
        public int read(byte[] buffer, int offset, int length) throws IOException {
            if (length == 0) return 0;
            if (closed) return C.RESULT_END_OF_INPUT;
            ensureReaderStarted();
            while (curChunk == null || curOff >= curChunk.len) {
                if (curChunk != null) {
                    recycleBuffer(curChunk.data);
                    curChunk = null;
                    curOff = 0;
                }
                if (closed) return C.RESULT_END_OF_INPUT;
                Chunk next;
                try {
                    next = queue.poll(500L, TimeUnit.MILLISECONDS);
                } catch (InterruptedException ie) {
                    Thread.currentThread().interrupt();
                    throw new IOException("Read interrupted", ie);
                }
                if (next == null) {
                    if (closed) return C.RESULT_END_OF_INPUT;
                    continue;
                }
                if (next.err != null) {
                    throw next.err;
                }
                if (next.eof) {
                    return C.RESULT_END_OF_INPUT;
                }
                curChunk = next;
                curOff = 0;
            }
            int avail = curChunk.len - curOff;
            int take = Math.min(length, avail);
            System.arraycopy(curChunk.data, curOff, buffer, offset, take);
            curOff += take;
            if (curOff >= curChunk.len) {
                recycleBuffer(curChunk.data);
                curChunk = null;
                curOff = 0;
            }
            return take;
        }

        @Override
        public Uri getUri() {
            return inner.getUri();
        }

        @Override
        public Map<String, List<String>> getResponseHeaders() {
            return inner.getResponseHeaders();
        }

        private void stopReader() {
            closed = true;
            readerStarted = false;
            Thread t = this.readerThread;
            this.readerThread = null;
            if (t != null) {
                t.interrupt();
            }
            ArrayBlockingQueue<Chunk> q = this.queue;
            if (q != null) {
                q.clear();
            }
            ArrayBlockingQueue<byte[]> fp = this.freePool;
            if (fp != null) {
                fp.clear();
            }
            curChunk = null;
            curOff = 0;
        }

        public void abortNow() {
            stopReader();
            try {
                Class<?> cls = inner.getClass();
                while (cls != null && cls != Object.class) {
                    for (Field f : cls.getDeclaredFields()) {
                        Class<?> ft = f.getType();
                        if (HttpURLConnection.class.isAssignableFrom(ft)
                                || InputStream.class.isAssignableFrom(ft)) {
                            try {
                                f.setAccessible(true);
                                Object val = f.get(inner);
                                if (val instanceof HttpURLConnection) {
                                    ((HttpURLConnection) val).disconnect();
                                } else if (val instanceof InputStream) {
                                    ((InputStream) val).close();
                                }
                            } catch (Throwable ignored) {
                            }
                        }
                    }
                    cls = cls.getSuperclass();
                }
            } catch (Throwable ignored) {
            }
        }

        @Override
        public void close() throws IOException {
            stopReader();
            inner.close();
        }
    }

    private static ExoPlayer createExoPlayerUi(final Activity activity, final int gen,
                                               final boolean wantTunneled, final String authHeader,
                                               final boolean isE2iProxy, final boolean isDirectEnigmaDvb,
                                               final boolean isHls, final String cleanUrl) {
        releaseExoPlayerUi();

        trackSelector = new DefaultTrackSelector(activity);
        TrackSelectionParameters tsp = trackSelector.buildUponParameters()
                .setTunnelingEnabled(wantTunneled)
                .build();
        trackSelector.setParameters(tsp);

        int extAudioMode = "pcm_ffmpeg".equals(audioDecodeMode)
                ? DefaultRenderersFactory.EXTENSION_RENDERER_MODE_PREFER
                : DefaultRenderersFactory.EXTENSION_RENDERER_MODE_ON;
        DefaultRenderersFactory renderersFactory = new DefaultRenderersFactory(activity)
                .setExtensionRendererMode(extAudioMode)
                .setEnableDecoderFallback(true);

        int minBuf = vodMode ? 45000 : (isHls ? 6000 : (isE2iProxy ? 3500 : 1500));
        int maxBuf = vodMode ? 90000 : (isHls ? 30000 : (isE2iProxy ? 7500 : 10000));
        int playBuf = vodMode ? 4000 : (isHls ? 2000 : (isE2iProxy ? 1500 : 1000));
        int rebuf = vodMode ? 8000 : (isHls ? 2500 : (isE2iProxy ? 2000 : 1500));
        long maxHeap = Runtime.getRuntime().maxMemory();
        int vodTargetBytes = (int) Math.max(
                128L * 1024L * 1024L,
                Math.min(280L * 1024L * 1024L, (maxHeap * 54L) / 100L)
        );
        DefaultAllocator allocator = new DefaultAllocator(true, vodMode ? 131072 : C.DEFAULT_BUFFER_SEGMENT_SIZE);
        DefaultLoadControl.Builder lcBuilder = new DefaultLoadControl.Builder()
                .setAllocator(allocator)
                .setBufferDurationsMs(minBuf, maxBuf, playBuf, rebuf)
                .setTargetBufferBytes(vodMode ? vodTargetBytes : C.LENGTH_UNSET)
                .setPrioritizeTimeOverSizeThresholds(!vodMode);
        if (vodMode) {
            lcBuilder.setBackBuffer(0, false);
            Log.i(TAG, "VOD LoadControl: min=" + minBuf + "ms max=" + maxBuf + "ms play=" + playBuf
                    + "ms rebuf=" + rebuf + "ms targetBytes=" + (vodTargetBytes / (1024 * 1024))
                    + "MB alloc=128KB (maxHeap=" + (maxHeap / (1024 * 1024)) + "MB)");
        }
        DefaultLoadControl loadControl = lcBuilder.build();

        String uaStr = isHls
                ? "Mozilla/5.0 (Linux; Android 11) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
                : "EnigmaTV-ExoPlayer";
        final DefaultHttpDataSource.Factory httpFactory = new DefaultHttpDataSource.Factory()
                .setUserAgent(uaStr)
                .setConnectTimeoutMs(vodMode ? 15000 : (isE2iProxy ? 12000 : (isHls ? 10000 : 6000)))
                .setReadTimeoutMs(vodMode ? 30000 : (isE2iProxy ? 28000 : (isHls ? 15000 : 8000)))
                .setAllowCrossProtocolRedirects(true)
                .setTransferListener(createNetworkTransferListener(gen));
        Map<String, String> headers = new HashMap<String, String>();
        if (!vodMode && !isHls) {
            headers.put("Connection", "close");
        }
        if (authHeader != null && !authHeader.isEmpty()) {
            headers.put("Authorization", authHeader);
        }
        httpFactory.setDefaultRequestProperties(headers);

        final boolean isNfsStream = (cleanUrl != null && cleanUrl.startsWith("e2nfs://"));
        DataSource.Factory trackedHttpFactory = new DataSource.Factory() {
            @Override
            public DataSource createDataSource() {
                if (isNfsStream) {
                    NfsDataSource nds = new NfsDataSource();
                    nds.addTransferListener(createNetworkTransferListener(gen));
                    trackActiveHttpSource(nds);
                    return nds;
                }
                DefaultHttpDataSource ds = httpFactory.createDataSource();
                if (vodMode && !isHls) {
                    BufferedReadAheadDataSource bds = new BufferedReadAheadDataSource(ds);
                    trackActiveHttpSource(bds);
                    return bds;
                }
                trackActiveHttpSource(ds);
                if (isDirectEnigmaDvb) {
                    return new PmtSnifferDataSource(ds, gen);
                }
                return ds;
            }
        };
        DataSource.Factory dataSourceFactory = isNfsStream
                ? trackedHttpFactory
                : new DefaultDataSource.Factory(activity, trackedHttpFactory);

        final DefaultExtractorsFactory baseExtractorsFactory = new DefaultExtractorsFactory()
                .setTsExtractorFlags(
                        DefaultTsPayloadReaderFactory.FLAG_DETECT_ACCESS_UNITS
                        | DefaultTsPayloadReaderFactory.FLAG_ALLOW_NON_IDR_KEYFRAMES
                )
                .setTsExtractorTimestampSearchBytes(1500 * 188);

        ExtractorsFactory extractorsFactory = new ExtractorsFactory() {
            @Override
            public Extractor[] createExtractors() {
                return wrapExtractorsWithHdrFix(baseExtractorsFactory.createExtractors(), gen);
            }

            @Override
            public Extractor[] createExtractors(Uri uri, Map<String, List<String>> responseHeaders) {
                if (isDirectEnigmaDvb) {
                    Map<String, List<String>> forced = new HashMap<String, List<String>>();
                    if (responseHeaders != null) {
                        for (Map.Entry<String, List<String>> e : responseHeaders.entrySet()) {
                            String k = e.getKey();
                            if (k == null || !"content-type".equalsIgnoreCase(k)) {
                                forced.put(k, e.getValue());
                            }
                        }
                    }
                    forced.put("Content-Type", Collections.singletonList("video/mp2t"));
                    return wrapExtractorsWithHdrFix(baseExtractorsFactory.createExtractors(uri, forced), gen);
                }
                return wrapExtractorsWithHdrFix(baseExtractorsFactory.createExtractors(uri, responseHeaders), gen);
            }
        };

        DefaultMediaSourceFactory mediaSourceFactory =
                new DefaultMediaSourceFactory(dataSourceFactory, extractorsFactory);

        AudioAttributes audioAttrs = new AudioAttributes.Builder()
                .setUsage(C.USAGE_MEDIA)
                .setContentType(vodMode ? C.AUDIO_CONTENT_TYPE_MOVIE : C.AUDIO_CONTENT_TYPE_UNKNOWN)
                .build();

        ExoPlayer player = new ExoPlayer.Builder(activity)
                .setRenderersFactory(renderersFactory)
                .setTrackSelector(trackSelector)
                .setLoadControl(loadControl)
                .setMediaSourceFactory(mediaSourceFactory)
                .setAudioAttributes(audioAttrs, false)
                .build();

        if (vodMode && !isHls) {
            ProgressiveMediaSource progSource = new ProgressiveMediaSource.Factory(dataSourceFactory, extractorsFactory)
                    .setContinueLoadingCheckIntervalBytes(2 * 1024 * 1024)
                    .createMediaSource(MediaItem.fromUri(Uri.parse(cleanUrl)));
            player.setMediaSource(progSource);
        } else {
            setPlayerSourceUi(player, cleanUrl, isHls, dataSourceFactory);
        }

        player.addListener(new Player.Listener() {
            @Override
            public void onPlaybackStateChanged(int state) {
                if (gen != playbackGen) return;
                if (state == Player.STATE_BUFFERING) {
                    if (playbackState != 2) playbackState = 1;
                    if (isHls && hasBeenReady && bufferingSinceMs <= 0L) {
                        bufferingSinceMs = SystemClock.elapsedRealtime();
                    }
                    lastStatus = "EXO: Buforowanie...";
                } else if (state == Player.STATE_READY) {
                    hasBeenReady = true;
                    bufferingSinceMs = 0L;
                    long readyNowMs = SystemClock.elapsedRealtime();
                    hlsRecoveryResetMs = readyNowMs;
                    if (e2iRecoveryCount > 0 && e2iRecoveryResetMs > 0L && (readyNowMs - e2iRecoveryResetMs) > 30000L) {
                        e2iRecoveryCount = 0;
                    }
                    e2iRecoveryResetMs = readyNowMs;
                    if (firstReadyElapsedMs <= 0L) {
                        firstReadyElapsedMs = SystemClock.elapsedRealtime();
                    }
                    playbackState = 2;
                    lastStatus = pausedState ? "EXO: PAUZA" : (vodMode ? ("EXO: " + vodBadge) : "EXO: LIVE");
                    if (pendingSeekMs > 0L && exoPlayer != null) {
                        long targetMs = pendingSeekMs;
                        pendingSeekMs = -1L;
                        try {
                            exoPlayer.seekTo(targetMs);
                            lastPosMs = targetMs;
                        } catch (Throwable ignored) {
                        }
                    }
                    uiHandler.removeCallbacks(fpsVerifyRunnable);
                    uiHandler.postDelayed(fpsVerifyRunnable, 2000L);
                    if (isHls && !vodMode) {
                        uiHandler.removeCallbacks(hlsStallWatchdogRunnable);
                        uiHandler.postDelayed(hlsStallWatchdogRunnable, 2000L);
                    }
                    if (vodMode) {
                        uiHandler.removeCallbacks(vodStallWatchdogRunnable);
                        uiHandler.postDelayed(vodStallWatchdogRunnable, 2500L);
                    }
                    if (active && inFullscreen) {
                        applyRefreshRateSyncUi(getActivity());
                        syncTopHudVisibilityUi();
                    }
                    if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                        refreshDynamicInfobarUi();
                    }
                } else if (state == Player.STATE_ENDED) {
                    if (!hasBeenReady && scheduleStartupRetryUi(
                            gen, wantTunneled, authHeader, isE2iProxy, isDirectEnigmaDvb, isHls, "EMPTY_STREAM")) {
                        return;
                    }
                    if (isHls && !vodMode && hasBeenReady && hlsRecoveryCount < 4) {
                        hlsRecoveryCount++;
                        scheduleHlsRecoveryUi(gen, "HLS_ENDED");
                        return;
                    }
                    if (isE2iProxy && !vodMode && hasBeenReady && e2iRecoveryCount < 3) {
                        e2iRecoveryCount++;
                        scheduleE2iRecoveryUi(gen, wantTunneled, "E2I_ENDED");
                        return;
                    }
                    playbackState = -1;
                    lastStatus = "EXO: Strumień zakończony";
                }
            }

            @Override
            public void onIsPlayingChanged(boolean isPlaying) {
                if (gen != playbackGen) return;
                if (isPlaying) {
                    pausedState = false;
                    playbackState = 2;
                    lastStatus = vodMode ? ("EXO: " + vodBadge) : "EXO: LIVE";
                }
            }

            @Override
            public void onPlayerError(PlaybackException error) {
                if (gen != playbackGen) return;
                final String codeName = (error != null) ? error.getErrorCodeName() : "ERROR";
                final int errCode = (error != null) ? error.errorCode : 0;
                if (errCode == PlaybackException.ERROR_CODE_BEHIND_LIVE_WINDOW && exoPlayer != null) {
                    Log.w(TAG, "ExoPlayer BEHIND_LIVE_WINDOW -> seekToDefaultPosition + prepare");
                    try {
                        exoPlayer.seekToDefaultPosition();
                        exoPlayer.prepare();
                        exoPlayer.play();
                        return;
                    } catch (Throwable ignored) {
                    }
                }
                boolean retryableTransient = !hasBeenReady && (
                        errCode == PlaybackException.ERROR_CODE_PARSING_CONTAINER_UNSUPPORTED
                        || errCode == PlaybackException.ERROR_CODE_IO_UNSPECIFIED
                        || errCode == PlaybackException.ERROR_CODE_IO_BAD_HTTP_STATUS
                );
                if (retryableTransient && scheduleStartupRetryUi(
                        gen, wantTunneled, authHeader, isE2iProxy, isDirectEnigmaDvb, isHls, codeName)) {
                    return;
                }
                if (isHls && !vodMode && hasBeenReady && hlsRecoveryCount < 4
                        && (errCode == PlaybackException.ERROR_CODE_IO_UNSPECIFIED
                            || errCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_FAILED
                            || errCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT
                            || errCode == PlaybackException.ERROR_CODE_IO_BAD_HTTP_STATUS
                            || errCode == PlaybackException.ERROR_CODE_PARSING_MANIFEST_MALFORMED
                            || errCode == PlaybackException.ERROR_CODE_TIMEOUT)) {
                    hlsRecoveryCount++;
                    Log.w(TAG, "ExoPlayer HLS transient error (" + codeName + ") -> recovery #" + hlsRecoveryCount);
                    scheduleHlsRecoveryUi(gen, codeName);
                    return;
                }
                if (isE2iProxy && !vodMode && hasBeenReady && e2iRecoveryCount < 3
                        && (errCode == PlaybackException.ERROR_CODE_IO_UNSPECIFIED
                            || errCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_FAILED
                            || errCode == PlaybackException.ERROR_CODE_IO_NETWORK_CONNECTION_TIMEOUT
                            || errCode == PlaybackException.ERROR_CODE_TIMEOUT)) {
                    e2iRecoveryCount++;
                    scheduleE2iRecoveryUi(gen, wantTunneled, codeName);
                    return;
                }
                playbackState = -1;
                lastStatus = "EXO BŁĄD: " + codeName;
                Log.e(TAG, "ExoPlayer error (" + codeName + ") for url=" + redactUrl(currentUrl), error);
            }

            @Override
            public void onVideoSizeChanged(VideoSize videoSize) {
                if (gen != playbackGen || videoSize == null) return;
                int w = videoSize.width;
                int h = normalizeHeight(videoSize.height);
                if (w > 0 && h > 0) {
                    lastVideoW = w;
                    lastVideoH = h;
                    lastPixelRatio = videoSize.pixelWidthHeightRatio > 0f ? videoSize.pixelWidthHeightRatio : 1.0f;
                    if (aspectLayout != null) {
                        float dar = ((float) w / (float) h) * lastPixelRatio;
                        aspectLayout.setAspectRatio(dar);
                    }
                    if ((h >= 2000 || w >= 3600) && currentUrl != null && !currentUrl.isEmpty()) {
                        uhdStreamKeys.add(redactUrl(currentUrl));
                    }
                    if (active && inFullscreen) {
                        applyRefreshRateSyncUi(getActivity());
                    }
                    if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                        refreshDynamicInfobarUi();
                    }
                }
            }

            @Override
            public void onTracksChanged(Tracks tracks) {
                if (gen != playbackGen) return;
                if ((pendingRestoreAudioId != null || pendingRestoreSubId != null) && exoPlayer != null && tracks != null) {
                    String wantAudio = pendingRestoreAudioId;
                    String wantSub = pendingRestoreSubId;
                    pendingRestoreAudioId = null;
                    pendingRestoreSubId = null;
                    try {
                        TrackSelectionParameters.Builder b = exoPlayer.getTrackSelectionParameters().buildUpon();
                        boolean changed = false;
                        if (wantAudio != null) {
                            if ("__OFF__".equals(wantAudio)) {
                                b.clearOverridesOfType(C.TRACK_TYPE_AUDIO);
                                b.setTrackTypeDisabled(C.TRACK_TYPE_AUDIO, true);
                                changed = true;
                            } else if (!wantAudio.isEmpty()) {
                                for (Tracks.Group grp : tracks.getGroups()) {
                                    if (grp.getType() != C.TRACK_TYPE_AUDIO) continue;
                                    for (int tIdx = 0; tIdx < grp.length; tIdx++) {
                                        Format f = grp.getTrackFormat(tIdx);
                                        if (f != null && wantAudio.equals(f.id) && grp.isTrackSupported(tIdx)) {
                                            b.setTrackTypeDisabled(C.TRACK_TYPE_AUDIO, false);
                                            b.setOverrideForType(new TrackSelectionOverride(grp.getMediaTrackGroup(), tIdx));
                                            changed = true;
                                            break;
                                        }
                                    }
                                    if (changed) break;
                                }
                            }
                        }
                        if (wantSub != null) {
                            if ("__OFF__".equals(wantSub)) {
                                b.clearOverridesOfType(C.TRACK_TYPE_TEXT);
                                b.setTrackTypeDisabled(C.TRACK_TYPE_TEXT, true);
                                changed = true;
                            } else if (!wantSub.isEmpty()) {
                                for (Tracks.Group grp : tracks.getGroups()) {
                                    if (grp.getType() != C.TRACK_TYPE_TEXT) continue;
                                    for (int tIdx = 0; tIdx < grp.length; tIdx++) {
                                        Format f = grp.getTrackFormat(tIdx);
                                        if (f != null && wantSub.equals(f.id) && grp.isTrackSupported(tIdx)) {
                                            b.setTrackTypeDisabled(C.TRACK_TYPE_TEXT, false);
                                            b.setOverrideForType(new TrackSelectionOverride(grp.getMediaTrackGroup(), tIdx));
                                            changed = true;
                                            break;
                                        }
                                    }
                                }
                            }
                        }
                        if (changed) {
                            exoPlayer.setTrackSelectionParameters(b.build());
                        }
                    } catch (Throwable t) {
                        Log.w(TAG, "restore track overrides failed", t);
                    }
                }
                if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                    refreshDynamicInfobarUi();
                }
                if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                    refreshTopHudUi();
                }
            }

            @Override
            public void onCues(CueGroup cueGroup) {
                if (gen != playbackGen || subtitleView == null) return;
                subtitleView.setCues(cueGroup != null ? cueGroup.cues : null);
            }
        });

        player.addAnalyticsListener(new AnalyticsListener() {
            @Override
            public void onDroppedVideoFrames(EventTime eventTime, int droppedFrames, long elapsedMs) {
                if (gen == playbackGen && droppedFrames > 0) {
                    droppedVideoFrames += (long) droppedFrames;
                }
            }

            @Override
            public void onVideoInputFormatChanged(EventTime eventTime, Format format, DecoderReuseEvaluation decoderReuseEvaluation) {
                if (gen == playbackGen && format != null) {
                    lastVideoFormat = format;
                    if (format.frameRate > 1.0f && format.frameRate < 240.0f) {
                        lastVideoFps = snapStandardFps((double) format.frameRate);
                        if (active && inFullscreen) {
                            applyRefreshRateSyncUi(getActivity());
                        }
                    }
                    if (format.width > 0 && format.height > 0 && lastVideoW <= 0) {
                        lastVideoW = format.width;
                        lastVideoH = normalizeHeight(format.height);
                    }
                    if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                        refreshDynamicInfobarUi();
                    }
                }
            }

            @Override
            public void onVideoDecoderInitialized(EventTime eventTime, String decoderName,
                                                  long initializedTimestampMs, long initializationDurationMs) {
                if (gen == playbackGen && decoderName != null) {
                    activeVideoDecoder = decoderName;
                    Log.i(TAG, "Video decoder: " + decoderName + " (tunneled=" + wantTunneled + ")");
                    if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                        refreshDynamicInfobarUi();
                    }
                }
            }

            @Override
            public void onAudioInputFormatChanged(EventTime eventTime, Format format, DecoderReuseEvaluation decoderReuseEvaluation) {
                if (gen == playbackGen && format != null) {
                    lastAudioFormat = format;
                    if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                        refreshDynamicInfobarUi();
                    }
                    if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) {
                        refreshTopHudUi();
                    }
                }
            }

            @Override
            public void onAudioDecoderInitialized(EventTime eventTime, String decoderName,
                                                  long initializedTimestampMs, long initializationDurationMs) {
                if (gen == playbackGen && decoderName != null) {
                    activeAudioDecoder = decoderName;
                    Log.i(TAG, "Audio decoder: " + decoderName);
                }
            }
        });

        player.setVideoFrameMetadataListener(new VideoFrameMetadataListener() {
            @Override
            public void onVideoFrameAboutToBeRendered(long presentationTimeUs, long releaseTimeNs,
                                                      Format format, MediaFormat mediaFormat) {
                if (gen != playbackGen) {
                    return;
                }
                lastPtsCallbackMs = SystemClock.elapsedRealtime();
                if (mediaFormat != null && hdrPriority(mediaFormatHdrTag) < 4) {
                    try {
                        String mfHdr = "";
                        if (Build.VERSION.SDK_INT >= 29 && mediaFormat.containsKey("hdr10-plus-info")) {
                            mfHdr = "HDR10+";
                        } else if (Build.VERSION.SDK_INT >= 24 && mediaFormat.containsKey(MediaFormat.KEY_COLOR_TRANSFER)) {
                            int ct = mediaFormat.getInteger(MediaFormat.KEY_COLOR_TRANSFER);
                            if (ct == MediaFormat.COLOR_TRANSFER_ST2084) mfHdr = "HDR10";
                            else if (ct == MediaFormat.COLOR_TRANSFER_HLG) mfHdr = "HLG";
                        }
                        if (mfHdr.isEmpty() && Build.VERSION.SDK_INT >= 24 && mediaFormat.containsKey(MediaFormat.KEY_HDR_STATIC_INFO)) {
                            ByteBuffer bb = mediaFormat.getByteBuffer(MediaFormat.KEY_HDR_STATIC_INFO);
                            if (bb != null && bb.remaining() >= 25) {
                                int startPos = bb.position();
                                boolean nonZero = false;
                                for (int bi = 1; bi < 25; bi++) {
                                    if (bb.get(startPos + bi) != 0) {
                                        nonZero = true;
                                        break;
                                    }
                                }
                                if (nonZero) {
                                    mfHdr = "HDR10";
                                }
                            }
                        }
                        if (!mfHdr.isEmpty() && hdrPriority(mfHdr) > hdrPriority(mediaFormatHdrTag)) {
                            mediaFormatHdrTag = mfHdr;
                            if (hdrPriority(mfHdr) > hdrPriority(lastHdrTag)) {
                                lastHdrTag = mfHdr;
                                uiHandler.post(new Runnable() {
                                    @Override
                                    public void run() {
                                        if (gen != playbackGen || !active) return;
                                        if (infobar != null && infobar.getVisibility() == View.VISIBLE) refreshDynamicInfobarUi();
                                        if (topHudBar != null && topHudBar.getVisibility() == View.VISIBLE) refreshTopHudUi();
                                    }
                                });
                            }
                        }
                    } catch (Throwable ignored) {
                    }
                }
                if (format != null && format.frameRate > 1.0f && format.frameRate < 240.0f) {
                    lastVideoFps = snapStandardFps((double) format.frameRate);
                } else if (mediaFormat != null && mediaFormat.containsKey(MediaFormat.KEY_FRAME_RATE)) {
                    double mfFps = 0.0;
                    try {
                        mfFps = (double) mediaFormat.getFloat(MediaFormat.KEY_FRAME_RATE);
                    } catch (Throwable ignored) {
                        try {
                            mfFps = (double) mediaFormat.getInteger(MediaFormat.KEY_FRAME_RATE);
                        } catch (Throwable ignored2) {
                        }
                    }
                    if (mfFps > 1.0 && mfFps < 240.0) {
                        lastVideoFps = snapStandardFps(mfFps);
                    }
                }
                long prevPts = lastFramePtsUs;
                lastFramePtsUs = presentationTimeUs;
                if (prevPts != C.TIME_UNSET && presentationTimeUs > prevPts) {
                    long deltaUs = presentationTimeUs - prevPts;
                    if (deltaUs >= 4000L && deltaUs <= 120000L) {
                        double verifiedFps = 0.0;
                        synchronized (fpsLock) {
                            if (ptsWarmupSeen < PTS_WARMUP_FRAMES) {
                                ptsWarmupSeen++;
                                return;
                            }
                            ptsDeltaRing[ptsRingPos] = deltaUs;
                            ptsRingPos = (ptsRingPos + 1) % PTS_RING_SIZE;
                            if (ptsRingCount < PTS_RING_SIZE) {
                                ptsRingCount++;
                            }
                            ptsFramesSinceEval++;
                            boolean needEval = (ptsRingCount >= 15 && measuredVideoFps <= 0.0)
                                    || (ptsRingCount >= PTS_RING_SIZE && ptsFramesSinceEval >= 25);
                            if (needEval) {
                                ptsFramesSinceEval = 0;
                                long[] copy = new long[ptsRingCount];
                                System.arraycopy(ptsDeltaRing, 0, copy, 0, ptsRingCount);
                                Arrays.sort(copy);
                                double medUs = (ptsRingCount % 2 == 1)
                                        ? (double) copy[ptsRingCount / 2]
                                        : ((double) copy[(ptsRingCount / 2) - 1] + (double) copy[ptsRingCount / 2]) * 0.5;
                                if (medUs > 0.0) {
                                    verifiedFps = snapStandardFps(1000000.0 / medUs);
                                }
                            }
                        }
                        if (verifiedFps > 1.0 && Math.abs(verifiedFps - measuredVideoFps) > 0.25) {
                            measuredVideoFps = verifiedFps;
                            uiHandler.post(new Runnable() {
                                @Override
                                public void run() {
                                    if (gen == playbackGen && active && inFullscreen) {
                                        applyRefreshRateSyncUi(getActivity());
                                        if (infobar != null && infobar.getVisibility() == View.VISIBLE) {
                                            refreshDynamicInfobarUi();
                                        }
                                    }
                                }
                            });
                        }
                    }
                }
            }
        });

        exoPlayer = player;
        return player;
    }

    private static String mapMimeCodec(String mime, String codecs) {
        String m = mime != null ? mime.trim().toLowerCase(Locale.ROOT) : "";
        String c = codecs != null ? codecs.trim().toLowerCase(Locale.ROOT) : "";
        if (m.contains("dolby-vision") || c.startsWith("dvhe") || c.startsWith("dvh1")
                || c.startsWith("dav1") || c.startsWith("dvav") || c.startsWith("dva1")) {
            if (c.startsWith("dav1")) return "AV1";
            if (c.startsWith("dvav") || c.startsWith("dva1")) return "H.264";
            return "H.265/HEVC";
        }
        if (m.contains("avc") || c.startsWith("avc")) return "H.264";
        if (m.contains("hevc") || c.startsWith("hvc") || c.startsWith("hev")) return "H.265/HEVC";
        if (m.contains("mp2v") || m.contains("mpeg2")) return "MPEG-2";
        if (m.contains("mp4v") || m.contains("xvid") || m.contains("divx")) return "MPEG-4";
        if (m.contains("av01")) return "AV1";
        if (m.contains("vp9")) return "VP9";
        if (m.equals("audio/ac3") || c.startsWith("ac-3")) return "AC3";
        if (m.equals("audio/eac3") || m.equals("audio/eac3-joc") || c.startsWith("ec-3") || c.startsWith("ec+3")) return "E-AC3";
        if (m.equals("audio/ac4") || c.startsWith("ac-4")) return "AC-4";
        if (m.equals("audio/true-hd") || c.startsWith("mlpa")) return "TrueHD";
        if (m.equals("audio/mpeg-l2")) return "MP2";
        if (m.equals("audio/mpeg-l1")) return "MP1";
        if (m.equals("audio/mpeg")) return "MPEG";
        if (m.contains("mp4a") || m.contains("aac")) return "AAC";
        if (m.contains("dts")) return "DTS";
        if (m.contains("opus")) return "OPUS";
        if (m.contains("flac")) return "FLAC";
        if (m.contains("dvbsubs")) return "DVB Sub";
        if (m.contains("subrip")) return "SRT";
        if (m.contains("x-ssa") || m.contains("ass")) return "ASS/SSA";
        if (m.contains("pgs")) return "PGS";
        if (m.contains("vobsub")) return "VobSub";
        if (m.contains("vtt")) return "WebVTT";
        if (m.contains("ttml")) return "TTML";
        if (m.contains("cea")) return "CC";
        if (!m.isEmpty() && m.contains("/")) {
            return m.substring(m.indexOf('/') + 1).toUpperCase(Locale.ROOT);
        }
        return "";
    }

    private static int normalizeHeight(int h) {
        if (h == 1088) return 1080;
        if (h == 544) return 540;
        return h;
    }

    private static String qualityTag(int w, int h) {
        if (h >= 2000 || w >= 3600) return "4K UHD";
        if (h >= 1000 || w >= 1800) return "FHD";
        if (h >= 700 || w >= 1200) return "HD";
        if (h > 0) return "SD";
        return "";
    }

    private static String channelsTag(int ch) {
        if (ch == 1) return "1.0";
        if (ch == 2) return "2.0";
        if (ch == 6) return "5.1";
        if (ch == 8) return "7.1";
        return ch > 0 ? (ch + "ch") : "";
    }

    private static String aspectTag(int w, int h, float pixelRatio) {
        if (w <= 0 || h <= 0) return "";
        double dar = ((double) w / (double) h) * (pixelRatio > 0f ? (double) pixelRatio : 1.0);
        if (Math.abs(dar - (16.0 / 9.0)) < 0.14) return "16:9";
        if (Math.abs(dar - (4.0 / 3.0)) < 0.14) return "4:3";
        if (dar > 2.15) return "21:9";
        return String.format(Locale.US, "%.2f:1", dar);
    }

    private static String shortDecoderTag(String raw) {
        if (raw == null || raw.isEmpty()) return "";
        String low = raw.toLowerCase(Locale.ROOT);
        if (low.contains("mtk")) return "MTK";
        if (low.contains("amlogic")) return "Amlogic";
        if (low.contains("google") || low.contains("swcodec")) return "SW";
        int dot = raw.lastIndexOf('.');
        return dot >= 0 && dot + 1 < raw.length() ? raw.substring(dot + 1) : raw;
    }

    private static void populateTrackListsUi() {
        audioItems.clear();
        subItems.clear();
        if (exoPlayer == null) {
            return;
        }
        Tracks tracks;
        try {
            tracks = exoPlayer.getCurrentTracks();
        } catch (Throwable t) {
            return;
        }
        if (tracks == null) {
            return;
        }

        boolean anyAudioSelected = false;
        boolean anySubSelected = false;
        List<TrackItem> foundSubs = new ArrayList<TrackItem>();

        List<Tracks.Group> groups = tracks.getGroups();
        for (int gIdx = 0; gIdx < groups.size(); gIdx++) {
            Tracks.Group grp = groups.get(gIdx);
            int type = grp.getType();
            if (type != C.TRACK_TYPE_AUDIO && type != C.TRACK_TYPE_TEXT) {
                continue;
            }
            for (int tIdx = 0; tIdx < grp.length; tIdx++) {
                Format fmt = grp.getTrackFormat(tIdx);
                boolean isSel = grp.isTrackSelected(tIdx);
                boolean isSup = grp.isTrackSupported(tIdx);
                if (type == C.TRACK_TYPE_AUDIO) {
                    if (isSel) anyAudioSelected = true;
                    StringBuilder lbl = new StringBuilder();
                    if (fmt.label != null && !fmt.label.trim().isEmpty()) {
                        lbl.append(fmt.label.trim());
                    } else if (fmt.language != null && !fmt.language.trim().isEmpty() && !"und".equalsIgnoreCase(fmt.language)) {
                        lbl.append(fmt.language.trim().toUpperCase(Locale.ROOT));
                    } else {
                        lbl.append("Audio #").append(audioItems.size() + 1);
                    }
                    StringBuilder extra = new StringBuilder();
                    String ac = mapMimeCodec(fmt.sampleMimeType, fmt.codecs);
                    if (!ac.isEmpty()) extra.append(ac);
                    String aM = fmt.sampleMimeType != null ? fmt.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                    String aC = fmt.codecs != null ? fmt.codecs.toLowerCase(Locale.ROOT) : "";
                    String aL = fmt.label != null ? fmt.label.toLowerCase(Locale.ROOT) : "";
                    if (aM.contains("eac3-joc") || aC.contains("ec+3") || aC.contains("joc")
                            || aL.contains("atmos") || isTrackSniffedAtmos(fmt)) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append("Atmos");
                    }
                    String ch = channelsTag(fmt.channelCount);
                    if (!ch.isEmpty()) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(ch);
                    }
                    if (fmt.bitrate > 0) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append(fmt.bitrate / 1000).append("k");
                    }
                    if (!isSup) {
                        if (extra.length() > 0) extra.append(" ");
                        extra.append("brak dekodera");
                    }
                    if (extra.length() > 0) {
                        lbl.append("  (").append(extra.toString()).append(")");
                    }
                    audioItems.add(new TrackItem(gIdx, tIdx, lbl.toString(), isSel, isSup));
                } else {
                    if (isSel) anySubSelected = true;
                    StringBuilder lbl = new StringBuilder();
                    if (fmt.label != null && !fmt.label.trim().isEmpty()) {
                        lbl.append(fmt.label.trim());
                    } else if (fmt.language != null && !fmt.language.trim().isEmpty() && !"und".equalsIgnoreCase(fmt.language)) {
                        lbl.append(fmt.language.trim().toUpperCase(Locale.ROOT));
                    } else {
                        lbl.append("Napisy #").append(foundSubs.size() + 1);
                    }
                    String sc = mapMimeCodec(fmt.sampleMimeType, fmt.codecs);
                    if (!sc.isEmpty()) {
                        lbl.append("  (").append(sc).append(")");
                    }
                    foundSubs.add(new TrackItem(gIdx, tIdx, lbl.toString(), isSel, isSup));
                }
            }
        }

        if (audioItems.isEmpty()) {
            audioItems.add(new TrackItem(-1, -1, "Brak dodatkowych ścieżek audio", false, false));
        } else {
            audioItems.add(new TrackItem(-1, -1, "Wyłącz dźwięk (brak ścieżki)", !anyAudioSelected, true));
        }
        if (!customAudioMode) {
            boolean isPcm = "pcm_ffmpeg".equals(audioDecodeMode);
            audioItems.add(new TrackItem(-100, 0, "[TRYB] Audio: Auto (Passthrough / Atmos)", !isPcm, true));
            audioItems.add(new TrackItem(-100, 1, "[TRYB] Audio: PCM (FFmpeg — bez Atmos)", isPcm, true));
        }

        if (foundSubs.isEmpty()) {
            subItems.add(new TrackItem(-1, -1, "Brak ścieżek napisów w strumieniu", false, false));
        } else {
            subItems.add(new TrackItem(-1, -1, "Wyłącz napisy", !anySubSelected, true));
            subItems.addAll(foundSubs);
        }

        videoModeItems.clear();
        if (currentStreamHasDv) {
            if (currentStreamDvProfile == 5) {
                videoModeItems.add(new TrackItem(-200, 0, "Auto — Dolby Vision (Profil 5)", true, true));
                videoModeItems.add(new TrackItem(-200, -1, "HDR10 niedostępny (Profil 5 bez warstwy HDR10)", false, false));
            } else {
                boolean isHdr10 = "hdr10".equals(hdrPlaybackMode);
                String profTag = (currentStreamDvProfile > 0) ? (" (Profil " + currentStreamDvProfile + ")") : "";
                videoModeItems.add(new TrackItem(-200, 0, "Auto — Dolby Vision" + profTag, !isHdr10, true));
                videoModeItems.add(new TrackItem(-200, 1, "Wymuś HDR10 (HEVC 10-bit — bez RPU DV)", isHdr10, true));
            }
        }
    }

    private static boolean hasVideoModeTab() {
        return !customAudioMode && currentStreamHasDv && !videoModeItems.isEmpty();
    }

    private static List<TrackItem> getActiveTrackList() {
        if (trackTab == 1) return subItems;
        if (trackTab == 2 && hasVideoModeTab()) return videoModeItems;
        return audioItems;
    }

    private static void captureCurrentTrackIdsForRestore() {
        pendingRestoreAudioId = null;
        pendingRestoreSubId = null;
        if (exoPlayer == null) return;
        try {
            TrackSelectionParameters tsp = exoPlayer.getTrackSelectionParameters();
            boolean audDis = tsp.disabledTrackTypes.contains(C.TRACK_TYPE_AUDIO);
            boolean subDis = tsp.disabledTrackTypes.contains(C.TRACK_TYPE_TEXT);
            if (audDis) pendingRestoreAudioId = "__OFF__";
            if (subDis) pendingRestoreSubId = "__OFF__";
            Tracks trks = exoPlayer.getCurrentTracks();
            if (trks != null) {
                for (Tracks.Group grp : trks.getGroups()) {
                    if (grp.getType() == C.TRACK_TYPE_AUDIO && !audDis && pendingRestoreAudioId == null) {
                        for (int i = 0; i < grp.length; i++) {
                            if (grp.isTrackSelected(i)) {
                                Format f = grp.getTrackFormat(i);
                                if (f != null && f.id != null) pendingRestoreAudioId = f.id;
                                break;
                            }
                        }
                    } else if (grp.getType() == C.TRACK_TYPE_TEXT && !subDis && pendingRestoreSubId == null) {
                        for (int i = 0; i < grp.length; i++) {
                            if (grp.isTrackSelected(i)) {
                                Format f = grp.getTrackFormat(i);
                                if (f != null && f.id != null) pendingRestoreSubId = f.id;
                                break;
                            }
                        }
                    }
                }
            }
        } catch (Throwable ignored) {
        }
    }

    private static void reopenCurrentStreamInPlaceUi(final String toastMsg) {
        if (!active || currentUrl == null || currentUrl.isEmpty()) return;
        final String recUrl = currentUrl;
        final long resumeMs = vodMode ? Math.max(0L, getPositionMs()) : -1L;
        final boolean savedHasDv = currentStreamHasDv;
        final int savedDvProf = currentStreamDvProfile;
        captureCurrentTrackIdsForRestore();

        final int newGen = ++playbackGen;
        releaseExoPlayerUi();

        lastVideoFormat = null;
        lastAudioFormat = null;
        activeVideoDecoder = "";
        activeAudioDecoder = "";
        lastHdrTag = "";
        lastAtmosTag = "";
        sniffedHdrTag = "";
        mediaFormatHdrTag = "";
        currentStreamHasDv = savedHasDv;
        currentStreamDvProfile = savedDvProf;

        final String[] ua = extractAuthAndCleanUrl(recUrl);
        final String cleanUrl = ua[0];
        final String authHeader = ua[1];
        final boolean isE2iProxy = recUrl.contains("/stream?ref=") || recUrl.contains("/stream/");
        final boolean isDirectEnigmaDvb = isDirectEnigmaDvbUrl(cleanUrl);
        final boolean isHls = isHlsStreamUrl(cleanUrl);
        final boolean wantTunneled = inFullscreen && tunnelingPreferred && !isHls
                && !"pcm_ffmpeg".equals(audioDecodeMode) && !vodTunnelFallbackUsed;

        streamTunneled = wantTunneled;
        pendingSeekMs = (resumeMs >= 1000L) ? resumeMs : -1L;
        hasBeenReady = false;
        playbackState = 1;
        lastStatus = "EXO: Przełączanie trybu...";
        if (toastMsg != null && !toastMsg.isEmpty()) {
            showTopPillUi(toastMsg, 2800);
        }

        uiHandler.postDelayed(new Runnable() {
            @Override
            public void run() {
                if (newGen != playbackGen || !active || !recUrl.equals(currentUrl)) return;
                try {
                    Activity act = getActivity();
                    if (act == null) return;
                    resetFpsAndCounters();
                    resetBitrateMeter(isE2iProxy || isHls);
                    ExoPlayer p = createExoPlayerUi(act, newGen, wantTunneled, authHeader, isE2iProxy, isDirectEnigmaDvb, isHls, cleanUrl);
                    p.setVideoSurfaceView(videoView);
                    p.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                    p.prepare();
                    p.play();
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "EXO BŁĄD: REOPEN_MODE";
                    Log.e(TAG, "reopenCurrentStreamInPlaceUi failed", t);
                }
            }
        }, 160L);
    }

    private static void renderTrackMenuUi(Activity a) {
        if (trackPanel == null || trackListBox == null) return;

        int audioRealCount = 0;
        for (TrackItem it : audioItems) {
            if (it.groupIndex >= 0) audioRealCount++;
        }
        int subRealCount = 0;
        for (TrackItem it : subItems) {
            if (it.groupIndex >= 0) subRealCount++;
        }

        boolean showVideoTab = hasVideoModeTab();
        if (!showVideoTab && trackTab == 2) {
            trackTab = 0;
        }

        tabAudioBtn.setText("AUDIO (" + audioRealCount + ")");
        tabSubBtn.setText("NAPISY (" + subRealCount + ")");
        if (tabVideoBtn != null) {
            tabVideoBtn.setVisibility(showVideoTab ? View.VISIBLE : View.GONE);
            tabVideoBtn.setText("hdr10".equals(hdrPlaybackMode) ? "WIDEO (HDR10)" : "WIDEO (DV/HDR)");
        }
        if (trackTitleView != null && !customAudioMode) {
            trackTitleView.setText(showVideoTab ? "AUDIO, NAPISY I WIDEO (DV / HDR)" : "AUDIO I NAPISY");
        }

        boolean framelessTrack = skinFrameless || "glass".equals(skinInfobarStyle);
        int idleFillGlass = Color.argb(26, 255, 255, 255);
        int idleFillClassic = Color.argb(180, 20, 26, 38);
        int idleBdClassic = Color.argb(110, 80, 96, 118);
        int idleTxt = Color.rgb(175, 190, 208);

        TextView[] tabs = new TextView[]{tabAudioBtn, tabSubBtn, tabVideoBtn};
        int[] glassFills = new int[]{
                Color.argb(82, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent)),
                Color.argb(82, Color.red(colAccentSec), Color.green(colAccentSec), Color.blue(colAccentSec)),
                Color.argb(86, 240, 185, 50)
        };
        int[] classicFills = new int[]{Color.rgb(24, 92, 148), Color.rgb(24, 112, 86), Color.rgb(148, 102, 18)};
        int[] classicBds = new int[]{Color.rgb(102, 206, 250), Color.rgb(76, 224, 138), Color.rgb(250, 205, 72)};

        for (int ti = 0; ti < tabs.length; ti++) {
            TextView tb = tabs[ti];
            if (tb == null) continue;
            boolean isAct = (trackTab == ti);
            if (framelessTrack) {
                tb.setBackground(makeRoundedBg(isAct ? glassFills[ti] : idleFillGlass, 0, 0, dp(a, 3)));
                tb.setTextColor(isAct ? Color.WHITE : idleTxt);
            } else {
                tb.setBackground(makeRoundedBg(
                        isAct ? classicFills[ti] : idleFillClassic,
                        isAct ? classicBds[ti] : idleBdClassic,
                        isAct ? Math.max(2, dp(a, 1.3f)) : 1,
                        dp(a, 8)));
                tb.setTextColor(isAct ? Color.WHITE : idleTxt);
            }
        }

        List<TrackItem> list = getActiveTrackList();
        if (trackSelIdx < 0 || trackSelIdx >= list.size()) {
            trackSelIdx = 0;
        }

        trackListBox.removeAllViews();
        trackRowViews.clear();
        for (int i = 0; i < list.size(); i++) {
            TrackItem item = list.get(i);
            TextView row = makeTv(a, 15f, Color.WHITE, item.active);
            String prefix = item.active ? "●  " : "○  ";
            if (!item.selectable) prefix = "    ";
            row.setText(prefix + item.label);
            row.setPadding(dp(a, 14), dp(a, 10), dp(a, 14), dp(a, 10));
            LinearLayout.LayoutParams rlp = new LinearLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT);
            rlp.setMargins(0, dp(a, 3), 0, dp(a, 3));
            trackListBox.addView(row, rlp);
            trackRowViews.add(row);
        }
        highlightTrackRowsUi(a);
    }

    private static void highlightTrackRowsUi(Activity a) {
        List<TrackItem> list = getActiveTrackList();
        int accColor = (trackTab == 0) ? Color.rgb(102, 206, 250)
                : (trackTab == 1 ? Color.rgb(76, 224, 138) : Color.rgb(250, 205, 72));
        int focBg = (trackTab == 0) ? Color.rgb(28, 86, 138)
                : (trackTab == 1 ? Color.rgb(24, 104, 78) : Color.rgb(132, 92, 18));

        boolean framelessTrack = skinFrameless || "glass".equals(skinInfobarStyle);
        int glassAcc = (trackTab == 0) ? colAccent : (trackTab == 1 ? colAccentSec : colWarning);
        for (int i = 0; i < trackRowViews.size() && i < list.size(); i++) {
            TextView row = trackRowViews.get(i);
            TrackItem item = list.get(i);
            if (framelessTrack) {
                if (i == trackSelIdx) {
                    int gfoc = Color.argb(86, Color.red(glassAcc), Color.green(glassAcc), Color.blue(glassAcc));
                    row.setBackground(makeRoundedBg(gfoc, 0, 0, dp(a, 3)));
                    row.setTextColor(Color.WHITE);
                } else if (item.active) {
                    int gact = Color.argb(38, Color.red(glassAcc), Color.green(glassAcc), Color.blue(glassAcc));
                    row.setBackground(makeRoundedBg(gact, 0, 0, dp(a, 3)));
                    row.setTextColor(glassAcc);
                } else {
                    row.setBackground(makeRoundedBg(Color.argb(18, 255, 255, 255), 0, 0, dp(a, 3)));
                    row.setTextColor(item.selectable ? Color.rgb(214, 224, 236) : Color.rgb(138, 150, 166));
                }
            } else if (i == trackSelIdx) {
                row.setBackground(makeRoundedBg(focBg, accColor, Math.max(2, dp(a, 1.5f)), dp(a, 8)));
                row.setTextColor(Color.WHITE);
            } else if (item.active) {
                row.setBackground(makeRoundedBg(Color.argb(180, 18, 38, 52), Color.argb(150, 86, 185, 225), 1, dp(a, 8)));
                row.setTextColor(accColor);
            } else {
                row.setBackground(makeRoundedBg(Color.argb(150, 18, 22, 32), Color.argb(70, 70, 82, 100), 1, dp(a, 8)));
                row.setTextColor(item.selectable ? Color.rgb(210, 220, 232) : Color.rgb(130, 142, 158));
            }
        }
        if (trackScroll != null && trackSelIdx >= 0 && trackSelIdx < trackRowViews.size()) {
            final View target = trackRowViews.get(trackSelIdx);
            trackScroll.post(new Runnable() {
                @Override
                public void run() {
                    int y = Math.max(0, target.getTop() - 40);
                    trackScroll.smoothScrollTo(0, y);
                }
            });
        }
    }

    private static void showTopPillUi(String msg, int durationMs) {
        if (topPill == null || msg == null || msg.isEmpty()) return;
        Activity aPill = getActivity();
        if (aPill != null) {
            boolean flPill = skinFrameless || "glass".equals(skinInfobarStyle);
            topPill.setBackground(makeRoundedBg(
                    flPill ? Color.argb(202, 8, 13, 22) : colInfobarBg,
                    flPill ? 0 : colAccentSec,
                    flPill ? 0 : Math.max(2, dp(aPill, 1.2f)),
                    dp(aPill, flPill ? 3.5f : Math.min(14f, Math.max(6f, skinRadiusDp)))));
        }
        topPill.setText(msg);
        topPill.setVisibility(View.VISIBLE);
        topPill.bringToFront();
        uiHandler.removeCallbacks(hideTopPillRunnable);
        if (durationMs > 0) {
            uiHandler.postDelayed(hideTopPillRunnable, (long) durationMs);
        }
    }

    public static void openTrackMenu(final int startTab) {
        final Activity activity = getActivity();
        if (activity == null || exoPlayer == null || !active) {
            return;
        }
        customAudioMode = false;
        pendingCustomAudioId = -1;
        trackMenuOpen = true;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureViewsUi(activity);
                    if (exoPlayer == null || !active) {
                        trackMenuOpen = false;
                        return;
                    }
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    if (topPill != null) {
                        topPill.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideTopPillRunnable);
                    }
                    if (trackTitleView != null) {
                        trackTitleView.setText("AUDIO I NAPISY");
                    }
                    populateTrackListsUi();
                    if (startTab == 2 && hasVideoModeTab()) trackTab = 2;
                    else if (startTab == 1) trackTab = 1;
                    else trackTab = 0;
                    List<TrackItem> list = getActiveTrackList();
                    trackSelIdx = 0;
                    for (int i = 0; i < list.size(); i++) {
                        if (list.get(i).active) {
                            trackSelIdx = i;
                            break;
                        }
                    }
                    applySkinStyleUi(activity);
                    renderTrackMenuUi(activity);
                    trackPanel.setVisibility(View.VISIBLE);
                    trackPanel.bringToFront();
                } catch (Throwable t) {
                    trackMenuOpen = false;
                    Log.e(TAG, "openTrackMenu failed", t);
                }
            }
        });
    }

    public static void openCustomAudioMenu(final String titleText, final String itemsJson, final int currentId) {
        final Activity activity = getActivity();
        if (activity == null || exoPlayer == null || !active || itemsJson == null || itemsJson.isEmpty()) {
            return;
        }
        customAudioMode = true;
        pendingCustomAudioId = -1;
        trackMenuOpen = true;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureViewsUi(activity);
                    if (exoPlayer == null || !active) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        return;
                    }
                    if (infobar != null) {
                        infobar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideInfobarRunnable);
                        uiHandler.removeCallbacks(infobarTickRunnable);
                    }
                    if (topPill != null) {
                        topPill.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideTopPillRunnable);
                    }
                    populateTrackListsUi();
                    audioItems.clear();
                    JSONArray arr = new JSONArray(itemsJson);
                    for (int i = 0; i < arr.length(); i++) {
                        JSONObject obj = arr.optJSONObject(i);
                        if (obj == null) continue;
                        int id = obj.optInt("id", i);
                        String lbl = obj.optString("label", "Audio #" + id);
                        audioItems.add(new TrackItem(id, 0, lbl, id == currentId, true));
                    }
                    if (audioItems.isEmpty()) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        return;
                    }
                    if (trackTitleView != null) {
                        String t = (titleText != null && !titleText.trim().isEmpty()) ? titleText.trim() : "AUDIO I NAPISY";
                        trackTitleView.setText(t);
                    }
                    trackTab = 0;
                    trackSelIdx = 0;
                    for (int i = 0; i < audioItems.size(); i++) {
                        if (audioItems.get(i).active) {
                            trackSelIdx = i;
                            break;
                        }
                    }
                    applySkinStyleUi(activity);
                    renderTrackMenuUi(activity);
                    trackPanel.setVisibility(View.VISIBLE);
                    trackPanel.bringToFront();
                } catch (Throwable t) {
                    trackMenuOpen = false;
                    customAudioMode = false;
                    Log.e(TAG, "openCustomAudioMenu failed", t);
                }
            }
        });
    }

    public static int pollCustomAudioChoice() {
        int v = pendingCustomAudioId;
        pendingCustomAudioId = -1;
        return v;
    }

    public static void closeTrackMenu() {
        trackMenuOpen = false;
        customAudioMode = false;
        pendingCustomAudioId = -1;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (trackPanel != null) {
                    trackPanel.setVisibility(View.GONE);
                }
            }
        });
    }

    public static void moveTrackMenu(final int delta) {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                List<TrackItem> list = getActiveTrackList();
                if (list.isEmpty()) return;
                trackSelIdx = (trackSelIdx + delta) % list.size();
                if (trackSelIdx < 0) trackSelIdx += list.size();
                highlightTrackRowsUi(activity);
            }
        });
    }

    public static void stepTrackTab(final int delta) {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                int tabCount = hasVideoModeTab() ? 3 : 2;
                int step = (delta < 0) ? -1 : 1;
                trackTab = (trackTab + step) % tabCount;
                if (trackTab < 0) trackTab += tabCount;
                List<TrackItem> list = getActiveTrackList();
                trackSelIdx = 0;
                for (int i = 0; i < list.size(); i++) {
                    if (list.get(i).active) {
                        trackSelIdx = i;
                        break;
                    }
                }
                renderTrackMenuUi(activity);
            }
        });
    }

    public static void toggleTrackTab() {
        stepTrackTab(1);
    }

    public static void confirmTrackMenu() {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        final boolean wasCustomAudio = customAudioMode;
        trackMenuOpen = false;
        customAudioMode = false;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                boolean reopened = false;
                try {
                    List<TrackItem> list = getActiveTrackList();
                    if (exoPlayer != null && trackSelIdx >= 0 && trackSelIdx < list.size()) {
                        TrackItem item = list.get(trackSelIdx);
                        if (item.selectable) {
                            if (item.groupIndex == -100) {
                                String newAudioMode = (item.trackIndex == 1) ? "pcm_ffmpeg" : "auto";
                                if (!newAudioMode.equals(audioDecodeMode)) {
                                    audioDecodeMode = newAudioMode;
                                    reopened = true;
                                    reopenCurrentStreamInPlaceUi(
                                            "pcm_ffmpeg".equals(newAudioMode)
                                                    ? "AUDIO: PCM (FFmpeg — bez Atmos)"
                                                    : "AUDIO: Auto (Passthrough / Atmos)");
                                } else {
                                    showTopPillUi("TRYB AUDIO: już aktywny", 1800);
                                }
                            } else if (item.groupIndex == -200) {
                                String newHdrMode = (item.trackIndex == 1) ? "hdr10" : "auto";
                                if (!newHdrMode.equals(hdrPlaybackMode)) {
                                    hdrPlaybackMode = newHdrMode;
                                    reopened = true;
                                    reopenCurrentStreamInPlaceUi(
                                            "hdr10".equals(newHdrMode)
                                                    ? "WIDEO: Wymuszono HDR10 (HEVC 10-bit)"
                                                    : "WIDEO: Auto (Dolby Vision)");
                                } else {
                                    showTopPillUi("WIDEO: ten tryb jest już aktywny", 1800);
                                }
                            } else if (trackTab == 0 && wasCustomAudio) {
                                if (item.groupIndex >= 0) {
                                    pendingCustomAudioId = item.groupIndex;
                                    showTopPillUi("AUDIO: " + item.label, 2800);
                                }
                            } else if (trackSelector != null) {
                                int trackType = (trackTab == 0) ? C.TRACK_TYPE_AUDIO : C.TRACK_TYPE_TEXT;
                                TrackSelectionParameters.Builder b = exoPlayer.getTrackSelectionParameters().buildUpon();
                                if (item.groupIndex < 0) {
                                    b.clearOverridesOfType(trackType);
                                    b.setTrackTypeDisabled(trackType, true);
                                    if (trackType == C.TRACK_TYPE_TEXT && subtitleView != null) {
                                        subtitleView.setCues(null);
                                    }
                                } else {
                                    Tracks tracks = exoPlayer.getCurrentTracks();
                                    List<Tracks.Group> groups = tracks.getGroups();
                                    if (item.groupIndex < groups.size()) {
                                        TrackGroup tg = groups.get(item.groupIndex).getMediaTrackGroup();
                                        b.setTrackTypeDisabled(trackType, false);
                                        b.setOverrideForType(new TrackSelectionOverride(tg, item.trackIndex));
                                    }
                                }
                                if (trackType == C.TRACK_TYPE_AUDIO) {
                                    lastAudioFormat = null;
                                    lastAtmosTag = "";
                                }
                                exoPlayer.setTrackSelectionParameters(b.build());
                                showTopPillUi((trackTab == 0 ? "AUDIO: " : "NAPISY: ") + item.label, 2800);
                            }
                        }
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "confirmTrackMenu failed", t);
                } finally {
                    if (trackPanel != null) {
                        trackPanel.setVisibility(View.GONE);
                    }
                    if (!reopened) {
                        refreshDynamicInfobarUi();
                    }
                }
            }
        });
    }

    private static float sampleMeasuredBitrateMbps() {
        long nowMs = SystemClock.elapsedRealtime();
        long curSlot = nowMs / BITRATE_BUCKET_MS;
        long partialMs = nowMs - (curSlot * BITRATE_BUCKET_MS);
        long totalBytes = 0L;
        long spanMs;
        synchronized (bitrateLock) {
            if (streamStartElapsedMs <= 0L) {
                return 0f;
            }
            long windowSlots = currentStreamBurst ? 24L : 16L;
            long minSlot = curSlot - windowSlots + 1L;
            for (int i = 0; i < BITRATE_BUCKETS; i++) {
                long s = brBucketSlot[i];
                if (s >= minSlot && s <= curSlot) {
                    totalBytes += brBucketBytes[i];
                }
            }
            long coveredMs = (windowSlots - 1L) * BITRATE_BUCKET_MS + partialMs;
            long elapsedSinceStart = Math.max(0L, nowMs - streamStartElapsedMs);
            long minFloor = currentStreamBurst ? 1500L : 750L;
            spanMs = Math.min(coveredMs, Math.max(minFloor, elapsedSinceStart));
        }
        if (totalBytes <= 0L || spanMs <= 0L) {
            return 0f;
        }
        return (totalBytes * 8.0f) / ((spanMs / 1000.0f) * 1000000.0f);
    }

    private static String buildStreamDiagnostics() {
        if (exoPlayer == null) {
            return ibSourceTag + "  •  Oczekiwanie na strumień (Media3)...";
        }
        StringBuilder sb = new StringBuilder();
        try {
            Format vf = exoPlayer.getVideoFormat();
            if (vf == null) {
                vf = lastVideoFormat;
            }
            Format af = exoPlayer.getAudioFormat();

            Format trackVf = null;
            Format trackAf = null;
            int audioCount = 0;
            boolean audioSelected = false;
            boolean audioDisabled = false;
            int subCount = 0;
            boolean subActive = false;
            try {
                audioDisabled = exoPlayer.getTrackSelectionParameters().disabledTrackTypes.contains(C.TRACK_TYPE_AUDIO);
            } catch (Throwable ignored) {
            }
            try {
                Tracks tracks = exoPlayer.getCurrentTracks();
                for (Tracks.Group grp : tracks.getGroups()) {
                    if (grp.getType() == C.TRACK_TYPE_VIDEO) {
                        for (int tIdx = 0; tIdx < grp.length; tIdx++) {
                            Format cand = grp.getTrackFormat(tIdx);
                            if (trackVf == null || grp.isTrackSelected(tIdx)) {
                                trackVf = cand;
                            }
                        }
                    } else if (grp.getType() == C.TRACK_TYPE_AUDIO) {
                        audioCount += grp.length;
                        for (int tIdx = 0; tIdx < grp.length; tIdx++) {
                            if (grp.isTrackSelected(tIdx)) {
                                audioSelected = true;
                                trackAf = grp.getTrackFormat(tIdx);
                            }
                        }
                    } else if (grp.getType() == C.TRACK_TYPE_TEXT) {
                        subCount += grp.length;
                        if (grp.isSelected()) subActive = true;
                    }
                }
            } catch (Throwable ignored) {
            }
            if (vf == null) {
                vf = trackVf;
            }

            int vw = lastVideoW > 0 ? lastVideoW : (vf != null ? vf.width : (trackVf != null ? trackVf.width : 0));
            int vh = lastVideoH > 0 ? lastVideoH : (vf != null ? normalizeHeight(vf.height) : (trackVf != null ? normalizeHeight(trackVf.height) : 0));
            float pr = (vf != null && vf.pixelWidthHeightRatio > 0f) ? vf.pixelWidthHeightRatio : lastPixelRatio;

            lastResBadge = "";
            lastAspectBadge = "";
            lastVCodecBadge = "";
            lastAudioBadge = "";
            lastSubCountBadge = subCount;
            lastSubActiveBadge = subActive;
            if (vw > 0 && vh > 0) {
                String q = qualityTag(vw, vh);
                lastResBadge = !q.isEmpty() ? q : (vw + "x" + vh);
                sb.append(vw).append("x").append(vh);
                if (!q.isEmpty()) sb.append(" ").append(q);
                String ar = aspectTag(vw, vh, pr);
                lastAspectBadge = ar;
                if (!ar.isEmpty()) sb.append(" ").append(ar);
            }

            if (vf != null && vf.frameRate > 1.0f && vf.frameRate < 240.0f) {
                lastVideoFps = snapStandardFps((double) vf.frameRate);
            } else if (trackVf != null && trackVf.frameRate > 1.0f && trackVf.frameRate < 240.0f) {
                lastVideoFps = snapStandardFps((double) trackVf.frameRate);
            }
            double fps = getDetectedVideoFps();
            if (fps > 1.0 && fps < 240.0) {
                if (sb.length() > 0) sb.append("  •  ");
                if (Math.abs(fps - Math.rint(fps)) < 0.05) {
                    sb.append(Math.round(fps)).append(" fps");
                } else {
                    sb.append(String.format(Locale.US, "%.2f fps", fps));
                }
            }

            String vc = "";
            if (vf != null) {
                vc = mapMimeCodec(vf.sampleMimeType, vf.codecs);
            }
            if (vc.isEmpty() && trackVf != null) {
                vc = mapMimeCodec(trackVf.sampleMimeType, trackVf.codecs);
            }
            if (vc.isEmpty() && activeVideoDecoder != null && !activeVideoDecoder.isEmpty()) {
                String decLow = activeVideoDecoder.toLowerCase(Locale.ROOT);
                if (decLow.contains("avc") || decLow.contains("h264")) vc = "H.264";
                else if (decLow.contains("hevc") || decLow.contains("h265")) vc = "H.265/HEVC";
                else if (decLow.contains("mpeg2") || decLow.contains("mp2v")) vc = "MPEG-2";
                else if (decLow.contains("vp9")) vc = "VP9";
                else if (decLow.contains("av01") || decLow.contains("av1")) vc = "AV1";
            }
            lastVCodecBadge = vc;
            if (!vc.isEmpty()) {
                if (sb.length() > 0) sb.append("  •  ");
                sb.append(vc);
                int vBitrate = (vf != null && vf.bitrate > 0) ? vf.bitrate : (trackVf != null ? trackVf.bitrate : 0);
                if (vBitrate > 0) {
                    sb.append(String.format(Locale.US, " (%.1f Mbps)", vBitrate / 1000000.0));
                }
            }
            String detHdr = "";
            Format[] hdrCands = new Format[]{vf, lastVideoFormat, trackVf};
            boolean isBt2020 = sniffedBt2020;
            for (Format hf : hdrCands) {
                if (hf == null) continue;
                String vCodecs = (hf.codecs != null) ? hf.codecs.toLowerCase(Locale.ROOT) : "";
                String vMime = (hf.sampleMimeType != null) ? hf.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                if (vCodecs.startsWith("dvhe") || vCodecs.startsWith("dvh1") || vCodecs.startsWith("dav1") || vMime.contains("dolby-vision")) {
                    currentStreamHasDv = true;
                    int dvP = parseDvProfile(hf.codecs);
                    if (dvP > 0) currentStreamDvProfile = dvP;
                    if (hdrPriority("Dolby Vision") > hdrPriority(detHdr)) detHdr = "Dolby Vision";
                }
                if (hf.colorInfo != null) {
                    int tr = hf.colorInfo.colorTransfer;
                    if (tr == C.COLOR_TRANSFER_ST2084 && hdrPriority("HDR10") > hdrPriority(detHdr)) {
                        detHdr = "HDR10";
                    } else if (tr == C.COLOR_TRANSFER_HLG && hdrPriority("HLG") > hdrPriority(detHdr)) {
                        detHdr = "HLG";
                    }
                    if (hf.colorInfo.hdrStaticInfo != null && hf.colorInfo.hdrStaticInfo.length > 0 && hdrPriority("HDR10") > hdrPriority(detHdr)) {
                        detHdr = "HDR10";
                    }
                    if (hf.colorInfo.colorSpace == C.COLOR_SPACE_BT2020) {
                        isBt2020 = true;
                    }
                }
            }
            if (hdrPriority(mediaFormatHdrTag) > hdrPriority(detHdr)) {
                detHdr = mediaFormatHdrTag;
            }
            if (hdrPriority(sniffedHdrTag) > hdrPriority(detHdr)) {
                detHdr = sniffedHdrTag;
            }
            if (detHdr.isEmpty() && isBt2020 && (vh >= 2000 || vw >= 3600)) {
                detHdr = "HDR";
            }
            lastHdrTag = detHdr;
            if (badgeHdr && !detHdr.isEmpty()) {
                if (sb.length() > 0) sb.append("  •  ");
                sb.append(detHdr);
            }

            Format effAf = audioDisabled ? null : (af != null ? af : (lastAudioFormat != null ? lastAudioFormat : trackAf));
            if (effAf != null) {
                StringBuilder ab = new StringBuilder();
                String ac = mapMimeCodec(effAf.sampleMimeType, effAf.codecs);
                if (ac.isEmpty() && trackAf != null) {
                    ac = mapMimeCodec(trackAf.sampleMimeType, trackAf.codecs);
                }
                if (!ac.isEmpty()) ab.append(ac);
                int aCh = effAf.channelCount > 0 ? effAf.channelCount : (trackAf != null ? trackAf.channelCount : 0);
                String ch = channelsTag(aCh);
                if (!ch.isEmpty()) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(ch);
                }
                int aRate = effAf.sampleRate > 0 ? effAf.sampleRate : (trackAf != null ? trackAf.sampleRate : 0);
                if (aRate > 0) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(String.format(Locale.US, "%.0f kHz", aRate / 1000.0));
                }
                int aBitrate = effAf.bitrate > 0 ? effAf.bitrate : (trackAf != null ? trackAf.bitrate : 0);
                if (aBitrate > 0) {
                    ab.append(" ").append(aBitrate / 1000).append("k");
                }
                String aLang = effAf.language;
                if ((aLang == null || aLang.trim().isEmpty() || "und".equalsIgnoreCase(aLang)) && trackAf != null) {
                    aLang = trackAf.language;
                }
                if (aLang != null && !aLang.trim().isEmpty() && !"und".equalsIgnoreCase(aLang)) {
                    ab.append(" [").append(aLang.trim().toUpperCase(Locale.ROOT)).append("]");
                }
                if (audioCount > 1) {
                    ab.append(" (").append(audioCount).append(" aud)");
                }
                boolean isAtmos = false;
                Format[] aCands = (trackAf != null)
                        ? new Format[]{trackAf, af}
                        : new Format[]{af, lastAudioFormat};
                for (Format candAf : aCands) {
                    if (candAf == null) continue;
                    String aMime = (candAf.sampleMimeType != null) ? candAf.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                    String aCodecs = (candAf.codecs != null) ? candAf.codecs.toLowerCase(Locale.ROOT) : "";
                    String aLabel = (candAf.label != null) ? candAf.label.toLowerCase(Locale.ROOT) : "";
                    if (aMime.contains("eac3-joc") || aCodecs.contains("ec+3") || aCodecs.contains("joc")
                            || aLabel.contains("atmos") || isTrackSniffedAtmos(candAf)) {
                        isAtmos = true;
                        break;
                    }
                }
                if (!isAtmos && !vodMode && !sniffedAtmosTag.isEmpty()
                        && ("E-AC3".equals(ac) || "AC-4".equals(ac) || "TrueHD".equals(ac))) {
                    isAtmos = true;
                }
                boolean pcmForced = "pcm_ffmpeg".equals(audioDecodeMode);
                if (pcmForced) {
                    isAtmos = false;
                }
                lastAtmosTag = isAtmos ? "ATMOS" : "";
                if (badgeAtmos && isAtmos) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append("ATMOS");
                } else if (pcmForced) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append("PCM");
                }
                String aShort = (ac.isEmpty() ? "" : ac) + (ch.isEmpty() ? "" : (ac.isEmpty() ? ch : (" " + ch)))
                        + (pcmForced ? " PCM" : "");
                lastAudioBadge = aShort;
                if (ab.length() > 0) {
                    if (sb.length() > 0) sb.append("   |   ");
                    sb.append("AUDIO: ").append(ab);
                }
            } else if (audioCount > 0 && (audioDisabled || (!audioSelected && playbackState == 2))) {
                lastAtmosTag = "";
                lastAudioBadge = "WYŁ";
                if (sb.length() > 0) sb.append("   |   ");
                sb.append("AUDIO: WYŁ");
            } else {
                lastAtmosTag = "";
            }

            if (subCount > 0) {
                if (sb.length() > 0) sb.append("   |   ");
                sb.append("SUB: ").append(subActive ? "WŁ/" : "").append(subCount);
            }

            float mbps = sampleMeasuredBitrateMbps();
            if (sb.length() > 0) sb.append("   |   ");
            if (mbps >= 1.0f) {
                sb.append(String.format(Locale.US, "%.1f Mbps", mbps));
            } else if (mbps >= 0.05f) {
                sb.append(String.format(Locale.US, "%.0f kbps", mbps * 1000.0f));
            } else {
                sb.append("0.0 Mbps");
            }

            if (badgeDrop) {
                if (sb.length() > 0) sb.append("  •  ");
                sb.append("Drop: ").append(getCurrentDroppedVideoFrames());
            }
            if (badgeHz && currentDisplayHz > 10f) {
                if (sb.length() > 0) sb.append("  •  ");
                sb.append("@").append(Math.round(currentDisplayHz)).append("Hz");
            }
            if (badgeEngine) {
                sb.append("   |   ");
                String decShort = shortDecoderTag(activeVideoDecoder);
                sb.append(streamTunneled ? "EXO TUNNELED" : "EXO HW");
                if (!decShort.isEmpty()) {
                    sb.append(" (").append(decShort).append(")");
                }
                sb.append("  •  ").append(ibSourceTag);
            }
        } catch (Throwable t) {
            Log.w(TAG, "buildStreamDiagnostics error", t);
        }
        return sb.length() > 0 ? sb.toString() : (ibSourceTag + "  •  Analiza strumienia (Media3)...");
    }

    private static void refreshDynamicInfobarUi() {
        if (infobar == null) return;

        Calendar cal = Calendar.getInstance();
        String dName = PL_DAYS_SHORT[cal.get(Calendar.DAY_OF_WEEK)];
        String mName = PL_MONTHS_SHORT[cal.get(Calendar.MONTH)];
        boolean isMetrixNow = "metrix".equals(skinInfobarStyle) || "glass".equals(skinInfobarStyle);
        if (ibClock != null) {
            if (isMetrixNow) {
                ibClock.setText(String.format(Locale.ROOT, "%02d:%02d:%02d",
                        cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE), cal.get(Calendar.SECOND)));
            } else {
                ibClock.setText(String.format(Locale.ROOT, "%02d:%02d:%02d  •  %s, %d %s",
                        cal.get(Calendar.HOUR_OF_DAY), cal.get(Calendar.MINUTE), cal.get(Calendar.SECOND),
                        dName, cal.get(Calendar.DAY_OF_MONTH), mName));
            }
        }
        if (ibClockSub != null && isMetrixNow) {
            ibClockSub.setText(String.format(Locale.ROOT, "%s, %d %s",
                    dName, cal.get(Calendar.DAY_OF_MONTH), mName));
        }

        if (ibLiveBadge != null) {
            float liveRad = (skinFrameless || "glass".equals(skinInfobarStyle)) ? 2.5f : 8f;
            String st = lastStatus != null ? lastStatus : "";
            if (st.contains("BŁĄD")) {
                ibLiveBadge.setText("BŁĄD");
                ibLiveBadge.setBackground(makeRoundedBg(colError, 0, 0, liveRad));
            } else if (pausedState) {
                ibLiveBadge.setText("PAUZA");
                ibLiveBadge.setBackground(makeRoundedBg(colWarning, 0, 0, liveRad));
            } else if (st.contains("Bufor") || st.contains("Łączenie")) {
                ibLiveBadge.setText("BUFOR");
                ibLiveBadge.setBackground(makeRoundedBg(colWarning, 0, 0, liveRad));
            } else if (vodMode) {
                ibLiveBadge.setText(vodBadge);
                ibLiveBadge.setBackground(makeRoundedBg(colAccent, 0, 0, liveRad));
            } else {
                ibLiveBadge.setText("LIVE");
                ibLiveBadge.setBackground(makeRoundedBg(colLiveDot, 0, 0, liveRad));
            }
        }

        if (vodMode) {
            long posMs = getPositionMs();
            long durMs = getDurationMs();
            if (durMs <= 0L && ibNowDurSec > 0L) {
                durMs = ibNowDurSec * 1000L;
            }
            if (ibNowTime != null) {
                ibNowTime.setText(fmtHmsMs(posMs));
            }
            if (durMs > 0L) {
                float frac = Math.max(0f, Math.min(1f, (float) posMs / (float) durMs));
                float wFill = frac * 1000f;
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText(fmtHmsMs(durMs));
                }
            } else {
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("");
                }
            }
        } else {
            long nowSec = System.currentTimeMillis() / 1000L;
            if (ibNowBeginSec > 0L && ibNowDurSec > 0L) {
                long elapsed = Math.max(0L, nowSec - ibNowBeginSec);
                long remSec = Math.max(0L, (ibNowBeginSec + ibNowDurSec) - nowSec);
                int remMin = (int) ((remSec + 59L) / 60L);
                float frac = Math.max(0f, Math.min(1f, (float) elapsed / (float) ibNowDurSec));
                float wFill = frac * 1000f;
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, wFill));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f - wFill));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("+" + remMin + " min");
                }
            } else {
                if (ibProgFill != null && ibProgEmpty != null) {
                    ibProgFill.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 0f));
                    ibProgEmpty.setLayoutParams(new LinearLayout.LayoutParams(0, ViewGroup.LayoutParams.MATCH_PARENT, 1000f));
                }
                if (ibNowRem != null) {
                    ibNowRem.setText("");
                }
            }
        }

        String diagText = buildStreamDiagnostics();
        if (ibStreamInfo != null) {
            ibStreamInfo.setText(diagText);
        }
        boolean showMetrixBadges = ("metrix".equals(skinInfobarStyle) || "glass".equals(skinInfobarStyle)) && skinIbShowBadgesBar;
        if (ibEngineBadge != null) {
            if (!showMetrixBadges && inFullscreen) {
                ibEngineBadge.setText(streamTunneled ? "EXO TUNNELED" : "EXO HW");
                ibEngineBadge.setVisibility(View.VISIBLE);
            } else {
                ibEngineBadge.setVisibility(View.GONE);
            }
        }
        if (showMetrixBadges && ibMetrixBadgesBar != null) {
            Activity aRef = getActivity();
            String stTxt = lastStatus != null ? lastStatus : "";
            String stBadge = "LIVE";
            int stBg = colLiveDot;
            int stFg = Color.rgb(10, 22, 16);
            if (stTxt.contains("BŁĄD")) { stBadge = "BŁĄD"; stBg = colError; stFg = Color.WHITE; }
            else if (pausedState) { stBadge = "PAUZA"; stBg = colWarning; stFg = Color.rgb(20, 16, 6); }
            else if (stTxt.contains("Bufor") || stTxt.contains("Łączenie")) { stBadge = "BUFOR"; stBg = colWarning; stFg = Color.rgb(20, 16, 6); }
            else if (vodMode) { stBadge = vodBadge; stBg = colAccent; stFg = Color.rgb(8, 18, 28); }
            setMetrixChip(aRef, mxBadgeStatus, stBadge, stBg, 0, stFg, true);

            boolean isGlassNow = "glass".equals(skinInfobarStyle);
            int chipDark = isGlassNow ? Color.argb(30, 255, 255, 255) : Color.argb(190, 18, 28, 42);
            int chipAccBg = Color.argb(isGlassNow ? 58 : 65, Color.red(colAccent), Color.green(colAccent), Color.blue(colAccent));
            int chipSecBg = Color.argb(isGlassNow ? 54 : 60, Color.red(colAccentSec), Color.green(colAccentSec), Color.blue(colAccentSec));
            int chipSlateBd = isGlassNow ? 0 : Color.argb(115, 118, 146, 178);

            setMetrixChip(aRef, mxBadgeRes, lastResBadge, chipAccBg, colAccent, colTextPrimary, badgeResolution && !lastResBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeAspect, lastAspectBadge, chipDark, chipSlateBd, colTextSecondary, badgeResolution && !lastAspectBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeVCodec, lastVCodecBadge, chipSecBg, colAccentSec, colTextPrimary, badgeCodec && !lastVCodecBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeHdr, lastHdrTag, Color.argb(75, 250, 195, 45), colWarning, colWarning, badgeHdr && !lastHdrTag.isEmpty());
            setMetrixChip(aRef, mxBadgeAudio, lastAudioBadge, chipDark, chipSlateBd, colTextPrimary, badgeAudio && !lastAudioBadge.isEmpty());
            setMetrixChip(aRef, mxBadgeAtmos, lastAtmosTag, Color.argb(80, 158, 92, 246), Color.rgb(186, 138, 255), Color.WHITE, badgeAtmos && !lastAtmosTag.isEmpty());

            double detFps = getDetectedVideoFps();
            String fpsHz = "";
            if (badgeFps && detFps > 1.0 && detFps < 240.0) {
                fpsHz = Math.round(detFps) + "fps";
            }
            if (badgeHz && currentDisplayHz > 10f) {
                fpsHz = fpsHz.isEmpty() ? ("@" + Math.round(currentDisplayHz) + "Hz") : (fpsHz + " @" + Math.round(currentDisplayHz) + "Hz");
            }
            setMetrixChip(aRef, mxBadgeFpsHz, fpsHz, chipDark, chipSlateBd, colTextSecondary, !fpsHz.isEmpty());

            float curBr = sampleMeasuredBitrateMbps();
            lastBitrateMbps = curBr;
            String brStr = (curBr >= 1.0f)
                    ? String.format(Locale.US, "%.1f Mbps", curBr)
                    : (curBr >= 0.05f ? String.format(Locale.US, "%.0f kbps", curBr * 1000.0f) : "0.0 Mbps");
            setMetrixChip(aRef, mxBadgeBitrate, brStr, chipDark, colAccent, colAccent, badgeBitrate);

            String engTxt = streamTunneled ? "EXO TUNNELED" : "EXO HW";
            setMetrixChip(aRef, mxBadgeEngine, engTxt, chipAccBg, colAccent, Color.WHITE, badgeEngine);

            long dropCnt = getCurrentDroppedVideoFrames();
            int dropCol = (dropCnt > 0L) ? colWarning : colTextSecondary;
            int dropBd = (dropCnt > 0L) ? colWarning : chipSlateBd;
            setMetrixChip(aRef, mxBadgeDrop, "DROP " + dropCnt, chipDark, dropBd, dropCol, badgeDrop);

            setMetrixChip(aRef, mxBadgeSub, lastSubActiveBadge ? "SUB ON" : ("SUB " + lastSubCountBadge),
                    lastSubActiveBadge ? chipSecBg : chipDark,
                    lastSubActiveBadge ? colLiveDot : chipSlateBd,
                    lastSubActiveBadge ? colLiveDot : colTextMuted,
                    lastSubCountBadge > 0);
            setMetrixChip(aRef, mxBadgeSource, ibSourceTag, chipDark, chipSlateBd, colTextSecondary, !ibSourceTag.isEmpty());
        }
        if (active && inFullscreen) {
            applyRefreshRateSyncUi(getActivity());
        }
    }

    private static void applyPiconUi(String piconPath) {
        if (ibPicon == null || ibPiconWrap == null) return;
        if (!badgePicon || "compact".equals(skinInfobarStyle) || piconPath == null || piconPath.isEmpty()) {
            ibLoadedPiconPath = "";
            ibPicon.setImageBitmap(null);
            ibPiconWrap.setVisibility(View.GONE);
            return;
        }
        if (piconPath.equals(ibLoadedPiconPath) && ibPiconWrap.getVisibility() == View.VISIBLE) {
            return;
        }
        File f = new File(piconPath);
        if (!f.exists() || !f.isFile()) {
            ibLoadedPiconPath = "";
            ibPicon.setImageBitmap(null);
            ibPiconWrap.setVisibility(View.GONE);
            return;
        }
        try {
            Bitmap bmp = BitmapFactory.decodeFile(piconPath);
            if (bmp != null) {
                ibLoadedPiconPath = piconPath;
                ibPicon.setImageBitmap(bmp);
                ibPiconWrap.setVisibility(View.VISIBLE);
            } else {
                ibPiconWrap.setVisibility(View.GONE);
            }
        } catch (Throwable ignored) {
            ibPiconWrap.setVisibility(View.GONE);
        }
    }

    private static void applyBoundsUi(final Activity activity, double fx, double fy, double fw, double fh, boolean fullscreen) {
        inFullscreen = fullscreen;
        FrameLayout content = (FrameLayout) activity.findViewById(android.R.id.content);
        int cw = content != null ? content.getWidth() : 0;
        int ch = content != null ? content.getHeight() : 0;
        if (cw <= 0 || ch <= 0) {
            DisplayMetrics dm = activity.getResources().getDisplayMetrics();
            cw = dm.widthPixels;
            ch = dm.heightPixels;
        }

        FrameLayout.LayoutParams lp;
        if (fullscreen) {
            lp = new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT
            );
            lp.gravity = Gravity.TOP | Gravity.LEFT;
        } else {
            int left = Math.max(0, (int) Math.round(fx * cw));
            int top = Math.max(0, (int) Math.round(fy * ch));
            int w = Math.max(2, (int) Math.round(fw * cw));
            int h = Math.max(2, (int) Math.round(fh * ch));
            lp = new FrameLayout.LayoutParams(w, h);
            lp.gravity = Gravity.TOP | Gravity.LEFT;
            lp.leftMargin = left;
            lp.topMargin = top;
        }

        if (aspectLayout != null) {
            aspectLayout.setResizeMode(AspectRatioFrameLayout.RESIZE_MODE_FIT);
            if (lastVideoW > 0 && lastVideoH > 0) {
                float dar = ((float) lastVideoW / (float) lastVideoH)
                        * (lastPixelRatio > 0f ? lastPixelRatio : 1.0f);
                aspectLayout.setAspectRatio(dar);
            }
            aspectLayout.requestLayout();
        }
        if (subtitleView != null) {
            subtitleView.setVisibility(fullscreen ? View.VISIBLE : View.GONE);
        }
        videoContainer.setLayoutParams(lp);
        videoContainer.setVisibility(View.VISIBLE);
        videoView.setVisibility(View.VISIBLE);
        videoContainer.bringToFront();
        videoContainer.requestLayout();

        if (!fullscreen) {
            trackMenuOpen = false;
            customAudioMode = false;
            pendingCustomAudioId = -1;
            if (trackPanel != null) trackPanel.setVisibility(View.GONE);
            if (topPill != null) topPill.setVisibility(View.GONE);
            if (topHudBar != null) {
                topHudBar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hudTickRunnable);
            }
            if (quickZapBar != null) {
                quickZapBar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hideQuickZapRunnable);
            }
            if (infobar != null) {
                infobar.setVisibility(View.GONE);
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
            }
        } else {
            syncTopHudVisibilityUi();
            if (infobar != null) infobar.bringToFront();
            if (trackPanel != null && trackMenuOpen) trackPanel.bringToFront();
            if (topPill != null) topPill.bringToFront();
        }
    }

    public static void play(final String url, final double fx, final double fy, final double fw, final double fh, final boolean fullscreen) {
        playWithOptions(url, fx, fy, fw, fh, fullscreen, false);
    }

    public static void playWithOptions(final String url, final double fx, final double fy, final double fw, final double fh,
                                       final boolean fullscreen, final boolean allowDeinterlace) {
        final Activity activity = getActivity();
        if (activity == null || url == null || url.isEmpty()) {
            playbackState = -1;
            lastStatus = "EXO BŁĄD: brak aktywności lub URL";
            return;
        }
        // Tunneled playback na pełnym ekranie dla DVB/E2iProxy; dla HLS (.m3u8) używamy stabilnego EXO HW
        final boolean isHlsStream = isHlsStreamUrl(url);
        final boolean wantTunneled = fullscreen && tunnelingPreferred && !isHlsStream && !"pcm_ffmpeg".equals(audioDecodeMode);
        final boolean samePipeline = (streamTunneled == wantTunneled);
        final boolean preSame = url.equals(currentUrl) && active && playbackState == 2 && samePipeline;
        final int reqGen = preSame ? playbackGen : ++playbackGen;
        if (!preSame) {
            playbackState = 1;
            lastStatus = "EXO: Łączenie...";
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (reqGen != playbackGen) {
                        return;
                    }
                    ensureViewsUi(activity);
                    boolean samePlaying = url.equals(currentUrl)
                            && active
                            && exoPlayer != null
                            && exoPlayer.isPlaying()
                            && (streamTunneled == wantTunneled);

                    applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);

                    if (!samePlaying) {
                        trackMenuOpen = false;
                        customAudioMode = false;
                        pendingCustomAudioId = -1;
                        if (trackPanel != null) trackPanel.setVisibility(View.GONE);
                        if (ibEngineBadge != null) ibEngineBadge.setVisibility(View.GONE);
                        if (subtitleView != null) subtitleView.setCues(null);
                        if (aspectLayout != null) aspectLayout.setAspectRatio(0f);

                        lastVideoW = 0;
                        lastVideoH = 0;
                        lastPixelRatio = 1.0f;
                        resetFpsAndCounters();
                        lastVideoFormat = null;
                        lastAudioFormat = null;
                        activeVideoDecoder = "";
                        activeAudioDecoder = "";
                        lastHdrTag = "";
                        lastAtmosTag = "";
                        sniffedHdrTag = "";
                        sniffedAtmosTag = "";
                        sniffedAtmosTrackKeys.clear();
                        currentStreamHasDv = false;
                        currentStreamDvProfile = -1;
                        hdrPlaybackMode = "auto";
                        audioDecodeMode = "auto";
                        pendingRestoreAudioId = null;
                        pendingRestoreSubId = null;
                        vodTunnelFallbackUsed = false;
                        vodStallSinceMs = 0L;
                        vodLastProgressPosMs = -1L;
                        sniffedBt2020 = false;
                        mediaFormatHdrTag = "";
                        streamPmtInfo = "";
                        lastResBadge = "";
                        lastAspectBadge = "";
                        lastVCodecBadge = "";
                        lastAudioBadge = "";
                        lastSubCountBadge = 0;
                        lastSubActiveBadge = false;
                        lastBitrateMbps = 0f;
                        clearSignalInfo();
                        if (topHudGraph != null) topHudGraph.clearSamples();
                        appliedSurfaceFrameRate = 0f;
                        initRetryCount = 0;
                        hasBeenReady = false;
                        playbackState = 1;

                        final String prevUrl = currentUrl;
                        final boolean prevWasActive = active && exoPlayer != null;
                        final String[] urlAndAuth = extractAuthAndCleanUrl(url);
                        final String cleanUrl = urlAndAuth[0];
                        final String authHeader = urlAndAuth[1];
                        final boolean isE2iProxy = url.contains("/stream?ref=") || url.contains("/stream/");
                        final boolean isDirectEnigmaDvb = isDirectEnigmaDvbUrl(cleanUrl);
                        final boolean isHls = isHlsStreamUrl(cleanUrl);
                        final boolean isBurstStream = isE2iProxy || isHls;
                        final boolean needTunerSettle = prevWasActive
                                && isDirectEnigmaDvb
                                && prevUrl != null
                                && !prevUrl.isEmpty()
                                && !prevUrl.equals(url)
                                && extractHostPort(prevUrl).equals(extractHostPort(url));
                        final boolean needProxySettle = prevWasActive
                                && isE2iProxy
                                && prevUrl != null
                                && !prevUrl.isEmpty()
                                && extractHostPort(prevUrl).equals(extractHostPort(url));

                        releaseExoPlayerUi();
                        resetBitrateMeter(isBurstStream);
                        currentUrl = url;
                        currentStreamHls = isHls;
                        currentStreamE2i = isE2iProxy;
                        bufferingSinceMs = 0L;
                        hlsRecoveryCount = 0;
                        hlsRecoveryResetMs = 0L;
                        e2iRecoveryCount = 0;
                        e2iRecoveryResetMs = 0L;
                        streamTunneled = wantTunneled;
                        lastStatus = "EXO: Łączenie...";
                        active = true;

                        Runnable startPlayerTask = new Runnable() {
                            @Override
                            public void run() {
                                if (reqGen != playbackGen || !active || !url.equals(currentUrl)) {
                                    return;
                                }
                                try {
                                    ExoPlayer player = createExoPlayerUi(
                                            activity, reqGen, wantTunneled, authHeader, isE2iProxy, isDirectEnigmaDvb, isHls, cleanUrl);
                                    player.setVideoSurfaceView(videoView);
                                    player.setVolume(Math.max(0, Math.min(100, volume)) / 100.0f);
                                    player.prepare();
                                    player.play();
                                    Log.i(TAG, "playWithOptions: " + (wantTunneled ? "EXO TUNNELED" : "EXO HW")
                                            + " fs=" + fullscreen + " dvb=" + isDirectEnigmaDvb + " hls=" + isHls
                                            + " settle=" + needTunerSettle + " url=" + redactUrl(url));
                                } catch (Throwable t) {
                                    playbackState = -1;
                                    lastStatus = "EXO WYJĄTEK: " + t.getClass().getSimpleName() + ": " + t.getMessage();
                                    Log.e(TAG, "play start task failed", t);
                                }
                            }
                        };
                        if (needProxySettle) {
                            uiHandler.postDelayed(startPlayerTask, 280L);
                        } else if (needTunerSettle) {
                            uiHandler.postDelayed(startPlayerTask, 180L);
                        } else {
                            startPlayerTask.run();
                        }
                    }
                } catch (Throwable t) {
                    playbackState = -1;
                    lastStatus = "EXO WYJĄTEK: " + t.getClass().getSimpleName() + ": " + t.getMessage();
                    Log.e(TAG, "play failed", t);
                }
            }
        });
    }

    public static void setBounds(final double fx, final double fy, final double fw, final double fh, final boolean fullscreen) {
        final Activity activity = getActivity();
        if (activity == null) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (videoContainer == null || videoView == null || exoPlayer == null || !active) {
                        return;
                    }
                    applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);
                } catch (Throwable t) {
                    Log.e(TAG, "setBounds failed", t);
                }
            }
        });
    }

    public static void showInfobarRich(
            final String chTitle,
            final String nowTime,
            final String nowTitle,
            final long nowBeginSec,
            final long nowDurSec,
            final String nextTime,
            final String nextTitle,
            final String nextDurText,
            final String piconPath,
            final String sourceTag,
            final int durationMs
    ) {
        final Activity activity = getActivity();
        if (activity == null) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureViewsUi(activity);
                    if (infobar == null) return;
                    ibNowBeginSec = nowBeginSec;
                    ibNowDurSec = nowDurSec;
                    ibSourceTag = (sourceTag == null || sourceTag.isEmpty()) ? "ENIGMA2" : sourceTag;

                    ibChannel.setText(chTitle == null ? "" : chTitle);
                    ibNowTime.setText(nowTime == null ? "" : nowTime);
                    ibNowTitle.setText((nowTitle == null || nowTitle.isEmpty()) ? "Brak danych EPG" : nowTitle);
                    ibNextTime.setText(nextTime == null ? "" : nextTime);
                    ibNextTitle.setText((nextTitle == null || nextTitle.isEmpty()) ? "Brak kolejnej audycji" : nextTitle);
                    ibNextDur.setText(nextDurText == null ? "" : nextDurText);

                    if (ibHint != null) {
                        ibHint.setText(ibHintText);
                    }
                    applyPiconUi(piconPath);
                    refreshDynamicInfobarUi();

                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    infobar.setVisibility(View.VISIBLE);
                    infobar.bringToFront();

                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    uiHandler.postDelayed(infobarTickRunnable, 500L);
                    if (durationMs > 0) {
                        uiHandler.postDelayed(hideInfobarRunnable, (long) durationMs);
                    }
                } catch (Throwable t) {
                    Log.e(TAG, "showInfobarRich failed", t);
                }
            }
        });
    }

    public static void setInfobarHint(final String hintText) {
        if (hintText != null && !hintText.isEmpty()) {
            ibHintText = hintText;
        }
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (ibHint != null) {
                    ibHint.setText(ibHintText);
                }
            }
        });
    }

    public static void updateInfobarPicon(final String piconPath) {
        final Activity activity = getActivity();
        if (activity == null || piconPath == null || piconPath.isEmpty()) {
            return;
        }
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                applyPiconUi(piconPath);
            }
        });
    }

    public static void showToast(final String title, final String subtitle, final int durationMs) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                String msg = (title != null && !title.isEmpty()) ? (title + ": " + (subtitle == null ? "" : subtitle)) : (subtitle == null ? "" : subtitle);
                showTopPillUi(msg, durationMs > 0 ? durationMs : 2200);
            }
        });
    }

    public static void hideInfobar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                if (infobar != null) {
                    infobar.setVisibility(View.GONE);
                }
            }
        });
    }

    public static void toggleInfobar() {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (infobar == null) return;
                if (infobar.getVisibility() == View.VISIBLE) {
                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    infobar.setVisibility(View.GONE);
                } else {
                    if (ibHint != null) {
                        ibHint.setText(ibHintText);
                    }
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    refreshDynamicInfobarUi();
                    infobar.setVisibility(View.VISIBLE);
                    infobar.bringToFront();
                    uiHandler.removeCallbacks(hideInfobarRunnable);
                    uiHandler.removeCallbacks(infobarTickRunnable);
                    uiHandler.postDelayed(infobarTickRunnable, 500L);
                    if (skinInfobarTimeoutMs > 0L) {
                        uiHandler.postDelayed(hideInfobarRunnable, skinInfobarTimeoutMs);
                    }
                }
            }
        });
    }

    public static void setVolume(final int vol) {
        volume = Math.max(0, Math.min(100, vol));
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                if (exoPlayer != null) {
                    try {
                        exoPlayer.setVolume(volume / 100.0f);
                    } catch (Throwable ignored) {
                    }
                }
            }
        });
    }

    public static void hide() {
        trackMenuOpen = false;
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                try {
                    releaseExoPlayerUi();
                    if (aspectLayout != null) aspectLayout.setAspectRatio(0f);
                    if (videoView != null) videoView.setVisibility(View.GONE);
                    if (videoContainer != null) videoContainer.setVisibility(View.GONE);
                    if (infobar != null) infobar.setVisibility(View.GONE);
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    if (topHudBar != null) topHudBar.setVisibility(View.GONE);
                    if (topHudGraph != null) topHudGraph.clearSamples();
                    clearSignalInfo();
                    if (ibEngineBadge != null) ibEngineBadge.setVisibility(View.GONE);
                    if (trackPanel != null) trackPanel.setVisibility(View.GONE);
                    if (topPill != null) topPill.setVisibility(View.GONE);
                } catch (Throwable t) {
                    Log.e(TAG, "hide failed", t);
                }
                active = false;
                inFullscreen = false;
                streamTunneled = false;
                currentStreamHls = false;
                currentStreamE2i = false;
                bufferingSinceMs = 0L;
                hlsRecoveryCount = 0;
                e2iRecoveryCount = 0;
                currentUrl = "";
                lastVideoW = 0;
                lastVideoH = 0;
                resetFpsAndCounters();
                resetBitrateMeter(false);
                lastVideoFormat = null;
                lastAudioFormat = null;
                lastHdrTag = "";
                lastAtmosTag = "";
                sniffedHdrTag = "";
                sniffedAtmosTag = "";
                sniffedAtmosTrackKeys.clear();
                currentStreamHasDv = false;
                currentStreamDvProfile = -1;
                hdrPlaybackMode = "auto";
                audioDecodeMode = "auto";
                pendingRestoreAudioId = null;
                pendingRestoreSubId = null;
                vodTunnelFallbackUsed = false;
                sniffedBt2020 = false;
                mediaFormatHdrTag = "";
                streamPmtInfo = "";
                appliedSurfaceFrameRate = 0f;
                pausedState = false;
                pendingSeekMs = -1L;
                lastPosMs = 0L;
                lastDurMs = 0L;
            }
        });
    }

    public static void stopAndRelease() {
        trackMenuOpen = false;
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                try {
                    releaseExoPlayerUi();
                    if (aspectLayout != null) aspectLayout.setAspectRatio(0f);
                    if (videoView != null) videoView.setVisibility(View.GONE);
                    if (videoContainer != null) videoContainer.setVisibility(View.GONE);
                    if (infobar != null) infobar.setVisibility(View.GONE);
                    if (quickZapBar != null) {
                        quickZapBar.setVisibility(View.GONE);
                        uiHandler.removeCallbacks(hideQuickZapRunnable);
                    }
                    if (topHudBar != null) topHudBar.setVisibility(View.GONE);
                    if (topHudGraph != null) topHudGraph.clearSamples();
                    clearSignalInfo();
                    if (ibEngineBadge != null) ibEngineBadge.setVisibility(View.GONE);
                    if (trackPanel != null) trackPanel.setVisibility(View.GONE);
                    if (topPill != null) topPill.setVisibility(View.GONE);
                } catch (Throwable t) {
                    Log.e(TAG, "stopAndRelease failed", t);
                }
                pausedState = false;
                pendingSeekMs = -1L;
                lastPosMs = 0L;
                lastDurMs = 0L;
                active = false;
                inFullscreen = false;
                streamTunneled = false;
                currentStreamHls = false;
                currentStreamE2i = false;
                bufferingSinceMs = 0L;
                hlsRecoveryCount = 0;
                e2iRecoveryCount = 0;
                currentUrl = "";
                lastVideoW = 0;
                lastVideoH = 0;
                resetFpsAndCounters();
                resetBitrateMeter(false);
                lastVideoFormat = null;
                lastAudioFormat = null;
                lastHdrTag = "";
                lastAtmosTag = "";
                sniffedHdrTag = "";
                sniffedAtmosTag = "";
                sniffedAtmosTrackKeys.clear();
                currentStreamHasDv = false;
                currentStreamDvProfile = -1;
                hdrPlaybackMode = "auto";
                audioDecodeMode = "auto";
                pendingRestoreAudioId = null;
                pendingRestoreSubId = null;
                vodTunnelFallbackUsed = false;
                sniffedBt2020 = false;
                mediaFormatHdrTag = "";
                streamPmtInfo = "";
                restoreDisplayRefreshRateUi(activity);
            }
        });
    }

    public static void finishApp() {
        trackMenuOpen = false;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(hideQuickZapRunnable);
                try {
                    releaseExoPlayerUi();
                } catch (Throwable ignored) {
                }
                active = false;
                inFullscreen = false;
                currentUrl = "";
                restoreDisplayRefreshRateUi(activity);
                try {
                    activity.finishAndRemoveTask();
                } catch (Throwable t) {
                    try {
                        activity.finish();
                    } catch (Throwable ignored) {
                    }
                }
                uiHandler.postDelayed(new Runnable() {
                    @Override
                    public void run() {
                        android.os.Process.killProcess(android.os.Process.myPid());
                    }
                }, 120L);
            }
        });
    }
}
"""

def _patch_manifest(manifest_file):
    text = manifest_file.read_text(encoding="utf-8")

    if 'android:hardwareAccelerated="false"' in text:
        text = text.replace('android:hardwareAccelerated="false"', 'android:hardwareAccelerated="true"')

    extras = []
    if "usesCleartextTraffic" not in text:
        extras.append('android:usesCleartextTraffic="true"')
    if "hardwareAccelerated" not in text:
        extras.append('android:hardwareAccelerated="true"')
    if "largeHeap" not in text:
        extras.append('android:largeHeap="true"')
    if "android:banner=" not in text:
        extras.append('android:banner="@drawable/banner"')
    if extras:
        text = text.replace("<application ", f"<application {' '.join(extras)} ", 1)

    if "android.software.leanback" not in text:
        features = (
            '    <uses-feature android:name="android.software.leanback" android:required="false" />\n'
            '    <uses-feature android:name="android.hardware.touchscreen" android:required="false" />\n'
        )
        text = text.replace("<application ", f"{features}    <application ", 1)

    if "<activity " in text and 'android:banner="@drawable/banner"' not in text.split("<activity ", 1)[1]:
        text = text.replace("<activity ", '<activity android:banner="@drawable/banner" ', 1)

    if "LEANBACK_LAUNCHER" not in text:
        text = re.sub(
            r'(<category\s+android:name="android\.intent\.category\.LAUNCHER"\s*/>)',
            r'\1\n                <category android:name="android.intent.category.LEANBACK_LAUNCHER" />',
            text,
            count=1,
        )

    if "androidx.core.content.FileProvider" not in text:
        provider_xml = '''
    <provider
        android:name="androidx.core.content.FileProvider"
        android:authorities="${applicationId}.fileprovider"
        android:exported="false"
        android:grantUriPermissions="true">
        <meta-data
            android:name="android.support.FILE_PROVIDER_PATHS"
            android:resource="@xml/file_paths" />
    </provider>
'''
        text = text.replace("</application>", provider_xml + "</application>")

    manifest_file.write_text(text, encoding="utf-8")
    print(f"[HOOK] Zaktualizowano manifest dla Android TV + APK Update: {manifest_file}")



NFS_V3_CLIENT_JAVA = r'''package org.kivy.android;

import android.net.Uri;
import android.os.SystemClock;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.io.BufferedOutputStream;
import java.io.ByteArrayOutputStream;
import java.io.DataInputStream;
import java.io.DataOutputStream;
import java.io.EOFException;
import java.io.IOException;
import java.io.InputStream;
import java.net.DatagramPacket;
import java.net.DatagramSocket;
import java.net.InetAddress;
import java.net.InetSocketAddress;
import java.net.Socket;
import java.net.SocketTimeoutException;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicInteger;

/**
 * Enigma2 TV v3.3 — Lekki natywny klient NFSv3 (ONC RPC v2 / XDR over TCP, RFC 1813 / 1831 / 1833).
 * Zero zewnętrznych zależności Gradle; używany przez NfsDataSource (ExoPlayer), NfsHttpBridge (LibVLC)
 * oraz przeglądarkę plików NAS (pyjnius).
 */
public class NfsV3Client {
    private static final String TAG = "NfsV3Client";

    private static final int RPC_CALL = 0;
    private static final int RPC_REPLY = 1;
    private static final int RPC_VERSION = 2;
    private static final int AUTH_NONE = 0;
    private static final int AUTH_UNIX = 1;

    private static final int PROG_PORTMAP = 100000;
    private static final int VERS_PORTMAP = 2;
    private static final int PMAPPROC_GETPORT = 3;
    private static final int IPPROTO_TCP = 6;

    private static final int PROG_MOUNT = 100005;
    private static final int VERS_MOUNT3 = 3;
    private static final int MOUNTPROC3_MNT = 1;
    private static final int MOUNTPROC3_EXPORT = 5;

    private static final int PROG_NFS = 100003;
    private static final int VERS_NFS3 = 3;
    private static final int NFSPROC3_GETATTR = 1;
    private static final int NFSPROC3_LOOKUP = 3;
    private static final int NFSPROC3_READ = 6;
    private static final int NFSPROC3_READDIR = 16;
    private static final int NFSPROC3_READDIRPLUS = 17;
    private static final int NFSPROC3_FSINFO = 19;

    public static final int NF3REG = 1;
    public static final int NF3DIR = 2;
    public static final int NF3LNK = 5;

    private static final int NFS3_OK = 0;
    private static final int NFS3ERR_NOENT = 2;
    private static final int NFS3ERR_ACCES = 13;
    private static final int NFS3ERR_NOTDIR = 20;
    private static final int NFS3ERR_STALE = 70;
    private static final int NFS3ERR_NOTSUPP = 10004;

    private static final int CONNECT_TIMEOUT_MS = 6000;
    private static final int READ_TIMEOUT_MS = 14000;
    private static final long MOUNT_CACHE_TTL_MS = 600000L; // 10 min

    private static final AtomicInteger xidGen = new AtomicInteger((int) (System.currentTimeMillis() & 0x3FFFFFFF) + 100);
    private static final Map<String, MountInfo> mountCache = new ConcurrentHashMap<String, MountInfo>();
    private static final Map<String, CachedFileInfo> fileCache = new ConcurrentHashMap<String, CachedFileInfo>();
    private static final long FILE_CACHE_TTL_MS = 15000L;

    private static class CachedFileInfo {
        final byte[] fh;
        final long size;
        final long cachedAtMs;

        CachedFileInfo(byte[] fh, long size) {
            this.fh = fh;
            this.size = size;
            this.cachedAtMs = SystemClock.elapsedRealtime();
        }
    }

    public static class NfsException extends IOException {
        public final String code;

        public NfsException(String code, String message) {
            super(message);
            this.code = code != null ? code : "ERR";
        }

        public NfsException(String code, String message, Throwable cause) {
            super(message, cause);
            this.code = code != null ? code : "ERR";
        }
    }

    public static class ParsedNfsUri {
        public final String host;
        public final int nfsPort;
        public final String exportPath;
        public final String relPath;
        public final int uid;
        public final int gid;
        public final String fileName;

        ParsedNfsUri(String host, int nfsPort, String exportPath, String relPath, int uid, int gid, String fileName) {
            this.host = host;
            this.nfsPort = nfsPort;
            this.exportPath = exportPath;
            this.relPath = relPath;
            this.uid = uid;
            this.gid = gid;
            this.fileName = fileName;
        }
    }

    public static class Fattr3 {
        public int type;
        public long size;
        public long mtimeSec;
        public long fileid;
    }

    public static class DirEntry {
        public final String name;
        public final int type;
        public final long size;
        public final long mtimeSec;

        DirEntry(String name, int type, long size, long mtimeSec) {
            this.name = name;
            this.type = type;
            this.size = size;
            this.mtimeSec = mtimeSec;
        }
    }

    private static class MountInfo {
        final int nfsPort;
        final int mountPort;
        final byte[] rootFh;
        final int readChunk;
        final long cachedAtMs;

        MountInfo(int nfsPort, int mountPort, byte[] rootFh, int readChunk) {
            this.nfsPort = nfsPort;
            this.mountPort = mountPort;
            this.rootFh = rootFh;
            this.readChunk = readChunk;
            this.cachedAtMs = SystemClock.elapsedRealtime();
        }
    }

    private static class LookupResult {
        final byte[] fh;
        final Fattr3 attr;

        LookupResult(byte[] fh, Fattr3 attr) {
            this.fh = fh;
            this.attr = attr;
        }
    }

    // === LEKKI KODEK XDR (BIG-ENDIAN, WYRÓWNANIE 4-BAJTOWE) ===
    private static class XdrWriter {
        private final ByteArrayOutputStream bos;
        private final DataOutputStream dos;

        XdrWriter(int cap) {
            bos = new ByteArrayOutputStream(cap);
            dos = new DataOutputStream(bos);
        }

        void writeInt(int v) {
            try {
                dos.writeInt(v);
            } catch (IOException ignored) {
            }
        }

        void writeLong(long v) {
            try {
                dos.writeLong(v);
            } catch (IOException ignored) {
            }
        }

        void writeRawFixed(byte[] data) {
            try {
                dos.write(data);
                int pad = (4 - (data.length & 3)) & 3;
                for (int i = 0; i < pad; i++) dos.writeByte(0);
            } catch (IOException ignored) {
            }
        }

        void writeOpaque(byte[] data) {
            if (data == null) {
                writeInt(0);
                return;
            }
            writeInt(data.length);
            writeRawFixed(data);
        }

        void writeString(String s) {
            try {
                byte[] b = (s != null ? s : "").getBytes("UTF-8");
                writeOpaque(b);
            } catch (Exception ignored) {
                writeInt(0);
            }
        }

        byte[] toByteArray() {
            return bos.toByteArray();
        }
    }

    private static class XdrReader {
        private final byte[] buf;
        private int pos;
        private final int end;

        XdrReader(byte[] data) {
            this(data, data != null ? data.length : 0);
        }

        XdrReader(byte[] data, int len) {
            this.buf = data != null ? data : new byte[0];
            this.pos = 0;
            this.end = Math.max(0, Math.min(len, this.buf.length));
        }

        private void ensure(int n) throws NfsException {
            if (n < 0 || pos + n > end) {
                throw new NfsException("PROTO", "Niekompletna odpowiedź RPC/XDR z serwera NAS.");
            }
        }

        int readInt() throws NfsException {
            ensure(4);
            int v = ((buf[pos] & 0xFF) << 24)
                    | ((buf[pos + 1] & 0xFF) << 16)
                    | ((buf[pos + 2] & 0xFF) << 8)
                    | (buf[pos + 3] & 0xFF);
            pos += 4;
            return v;
        }

        long readLong() throws NfsException {
            long hi = readInt() & 0xFFFFFFFFL;
            long lo = readInt() & 0xFFFFFFFFL;
            return (hi << 32) | lo;
        }

        boolean readBool() throws NfsException {
            return readInt() != 0;
        }

        void skipBytes(int n) throws NfsException {
            ensure(n);
            pos += n;
        }

        byte[] readFixedOpaque(int len) throws NfsException {
            ensure(len);
            byte[] out = new byte[len];
            System.arraycopy(buf, pos, out, 0, len);
            pos += len;
            int pad = (4 - (len & 3)) & 3;
            if (pad > 0) skipBytes(pad);
            return out;
        }

        byte[] readOpaque() throws NfsException {
            int len = readInt();
            if (len < 0 || len > 8 * 1024 * 1024) {
                throw new NfsException("PROTO", "Nieprawidłowa długość bloku XDR: " + len);
            }
            return readFixedOpaque(len);
        }

        void skipOpaque() throws NfsException {
            int len = readInt();
            if (len < 0 || len > 8 * 1024 * 1024) {
                throw new NfsException("PROTO", "Nieprawidłowa długość bloku XDR: " + len);
            }
            int pad = (4 - (len & 3)) & 3;
            skipBytes(len + pad);
        }

        byte[] getBackingArray() {
            return buf;
        }

        int[] readOpaqueSlice() throws NfsException {
            int len = readInt();
            if (len < 0 || len > 8 * 1024 * 1024) {
                throw new NfsException("PROTO", "Nieprawidłowa długość bloku XDR: " + len);
            }
            ensure(len);
            int startOff = pos;
            pos += len;
            int pad = (4 - (len & 3)) & 3;
            if (pad > 0) skipBytes(pad);
            return new int[]{startOff, len};
        }

        String readString() throws NfsException {
            byte[] b = readOpaque();
            try {
                return new String(b, "UTF-8");
            } catch (Exception e) {
                return new String(b);
            }
        }
    }

    private static class RpcRecord {
        final byte[] data;
        final int len;
        final boolean pooled;

        RpcRecord(byte[] data, int len, boolean pooled) {
            this.data = data;
            this.len = len;
            this.pooled = pooled;
        }
    }

    // === POŁĄCZENIE ONC RPC / TCP (ZERO-COPY DIRECT READ + PIPELINING) ===
    private static class RpcTcpConn {
        private Socket socket;
        private InputStream rawIn;
        private BufferedOutputStream out;
        private final byte[] hdr4 = new byte[4];

        void connect(String host, int port, int connectTimeoutMs, int readTimeoutMs) throws NfsException {
            close();
            try {
                Socket s = new Socket();
                s.setTcpNoDelay(true);
                try {
                    s.setReceiveBufferSize(2 * 1024 * 1024);
                    s.setSendBufferSize(128 * 1024);
                } catch (Throwable ignored) {
                }
                s.connect(new InetSocketAddress(host, port), connectTimeoutMs);
                s.setSoTimeout(readTimeoutMs);
                this.socket = s;
                this.rawIn = s.getInputStream();
                this.out = new BufferedOutputStream(s.getOutputStream(), 16384);
            } catch (SocketTimeoutException e) {
                throw new NfsException("TIMEOUT", "Przekroczono czas połączenia z NAS " + host + ":" + port + ".", e);
            } catch (IOException e) {
                throw new NfsException("CONN", "Nie można połączyć się z NAS " + host + ":" + port + " (" + e.getMessage() + ").", e);
            }
        }

        boolean isOpen() {
            return socket != null && !socket.isClosed() && socket.isConnected();
        }

        void writeRawFrame(byte[] frame, int len, boolean flushNow) throws NfsException {
            BufferedOutputStream o = this.out;
            if (!isOpen() || o == null) {
                throw new NfsException("CONN", "Połączenie RPC z serwerem NAS jest zamknięte.");
            }
            try {
                o.write(frame, 0, len);
                if (flushNow) {
                    o.flush();
                }
            } catch (SocketTimeoutException e) {
                close();
                throw new NfsException("TIMEOUT", "Serwer NAS nie odpowiedział w wyznaczonym czasie.", e);
            } catch (IOException e) {
                close();
                throw new NfsException("CONN", "Błąd wysyłania RPC do NAS: " + e.getMessage(), e);
            }
        }

        int sendCallAsync(int prog, int vers, int proc, int uid, int gid, byte[] args, boolean flushNow) throws NfsException {
            BufferedOutputStream o = this.out;
            if (!isOpen() || o == null) {
                throw new NfsException("CONN", "Połączenie RPC z serwerem NAS jest zamknięte.");
            }
            int xid = xidGen.incrementAndGet();
            byte[] payload = buildRpcCallPacket(xid, prog, vers, proc, uid, gid, args);
            int rm = 0x80000000 | payload.length;
            try {
                o.write((rm >>> 24) & 0xFF);
                o.write((rm >>> 16) & 0xFF);
                o.write((rm >>> 8) & 0xFF);
                o.write(rm & 0xFF);
                o.write(payload);
                if (flushNow) {
                    o.flush();
                }
                return xid;
            } catch (SocketTimeoutException e) {
                close();
                throw new NfsException("TIMEOUT", "Serwer NAS nie odpowiedział w wyznaczonym czasie.", e);
            } catch (IOException e) {
                close();
                throw new NfsException("CONN", "Błąd wysyłania RPC do NAS: " + e.getMessage(), e);
            }
        }

        void flushOut() throws NfsException {
            BufferedOutputStream o = this.out;
            if (o == null) return;
            try {
                o.flush();
            } catch (IOException e) {
                close();
                throw new NfsException("CONN", "Błąd transmisji z serwerem NAS: " + e.getMessage(), e);
            }
        }

        RpcRecord readRecordInto(byte[] targetPoolBuf) throws NfsException {
            InputStream in = this.rawIn;
            if (!isOpen() || in == null) {
                throw new NfsException("CONN", "Połączenie RPC z serwerem NAS jest zamknięte.");
            }
            try {
                return readRpcTcpRecordInto(in, hdr4, targetPoolBuf);
            } catch (NfsException e) {
                throw e;
            } catch (SocketTimeoutException e) {
                close();
                throw new NfsException("TIMEOUT", "Serwer NAS nie odpowiedział w wyznaczonym czasie.", e);
            } catch (EOFException e) {
                close();
                throw new NfsException("CONN", "Serwer NAS zamknął połączenie (sprawdź opcję 'insecure' w NFS).", e);
            } catch (IOException e) {
                close();
                throw new NfsException("CONN", "Błąd transmisji z serwerem NAS: " + e.getMessage(), e);
            }
        }

        synchronized XdrReader call(int prog, int vers, int proc, int uid, int gid, byte[] args) throws NfsException {
            int xid = sendCallAsync(prog, vers, proc, uid, gid, args, true);
            RpcRecord rec = readRecordInto(null);
            int[] rxXid = new int[1];
            XdrReader r = parseRpcReplyHeaderAny(rec.data, rec.len, rxXid);
            if (rxXid[0] != xid) {
                throw new NfsException("PROTO", "Niezgodny nagłówek odpowiedzi RPC (xid=" + rxXid[0] + ").");
            }
            return r;
        }

        void close() {
            Socket s = this.socket;
            this.socket = null;
            this.rawIn = null;
            this.out = null;
            if (s != null) {
                try {
                    s.close();
                } catch (Throwable ignored) {
                }
            }
        }
    }

    private static byte[] buildRpcCallPacket(int xid, int prog, int vers, int proc, int uid, int gid, byte[] args) {
        XdrWriter w = new XdrWriter(96 + (args != null ? args.length : 0));
        w.writeInt(xid);
        w.writeInt(RPC_CALL);
        w.writeInt(RPC_VERSION);
        w.writeInt(prog);
        w.writeInt(vers);
        w.writeInt(proc);

        if (prog == PROG_PORTMAP) {
            w.writeInt(AUTH_NONE);
            w.writeInt(0);
        } else {
            XdrWriter auth = new XdrWriter(48);
            auth.writeInt((int) (System.currentTimeMillis() / 1000L));
            auth.writeString("enigma2tv");
            auth.writeInt(uid);
            auth.writeInt(gid);
            auth.writeInt(1); // liczba grup dodatkowych
            auth.writeInt(gid);
            w.writeInt(AUTH_UNIX);
            w.writeOpaque(auth.toByteArray());
        }
        w.writeInt(AUTH_NONE);
        w.writeInt(0);

        if (args != null && args.length > 0) {
            try {
                w.dos.write(args);
            } catch (IOException ignored) {
            }
        }
        return w.toByteArray();
    }

    private static void readExact(InputStream in, byte[] dst, int off, int len) throws IOException {
        int pos = 0;
        while (pos < len) {
            int n = in.read(dst, off + pos, len - pos);
            if (n < 0) {
                throw new EOFException("EOF podczas odczytu z gniazda NFS");
            }
            pos += n;
        }
    }

    private static RpcRecord readRpcTcpRecordInto(InputStream in, byte[] hdr4, byte[] targetPoolBuf) throws IOException {
        ByteArrayOutputStream full = null;
        int totalInPool = 0;
        while (true) {
            readExact(in, hdr4, 0, 4);
            int hdr = ((hdr4[0] & 0xFF) << 24)
                    | ((hdr4[1] & 0xFF) << 16)
                    | ((hdr4[2] & 0xFF) << 8)
                    | (hdr4[3] & 0xFF);
            boolean last = (hdr & 0x80000000) != 0;
            int fragLen = hdr & 0x7FFFFFFF;
            if (fragLen < 0 || fragLen > 8 * 1024 * 1024) {
                throw new NfsException("PROTO", "Nieprawidłowy rozmiar fragmentu RPC: " + fragLen);
            }
            if (full == null && targetPoolBuf != null && (totalInPool + fragLen) <= targetPoolBuf.length) {
                if (fragLen > 0) {
                    readExact(in, targetPoolBuf, totalInPool, fragLen);
                    totalInPool += fragLen;
                }
                if (last) {
                    return new RpcRecord(targetPoolBuf, totalInPool, true);
                }
                continue;
            }
            if (full == null) {
                if (last && totalInPool == 0) {
                    byte[] single = new byte[fragLen];
                    if (fragLen > 0) {
                        readExact(in, single, 0, fragLen);
                    }
                    return new RpcRecord(single, fragLen, false);
                }
                full = new ByteArrayOutputStream(Math.max(4096, totalInPool + fragLen * 2));
                if (totalInPool > 0 && targetPoolBuf != null) {
                    full.write(targetPoolBuf, 0, totalInPool);
                }
            }
            if (fragLen > 0) {
                byte[] chunk = new byte[fragLen];
                readExact(in, chunk, 0, fragLen);
                full.write(chunk);
            }
            if (last) {
                byte[] out = full.toByteArray();
                return new RpcRecord(out, out.length, false);
            }
        }
    }

    private static XdrReader parseRpcReplyHeaderAny(byte[] replyBytes, int replyLen, int[] outXid) throws NfsException {
        XdrReader r = new XdrReader(replyBytes, replyLen);
        int xid = r.readInt();
        if (outXid != null && outXid.length > 0) {
            outXid[0] = xid;
        }
        int msgType = r.readInt();
        if (msgType != RPC_REPLY) {
            throw new NfsException("PROTO", "Niezgodny typ odpowiedzi RPC (msgType=" + msgType + ").");
        }
        int replyStat = r.readInt();
        if (replyStat != 0) {
            int rejectStat = r.readInt();
            if (rejectStat == 1) {
                int authStat = r.readInt();
                throw new NfsException("INSECURE",
                        "Serwer NAS odrzucił autoryzację RPC (kod=" + authStat
                                + "). Włącz na NAS opcję 'insecure' (porty > 1024) i sprawdź uprawnienia IP.");
            }
            throw new NfsException("PROTO", "Serwer NAS odrzucił zapytanie RPC (reject=" + rejectStat + ").");
        }
        // Pomiń verifier (flavor + opaque)
        r.readInt();
        r.skipOpaque();
        int acceptStat = r.readInt();
        if (acceptStat != 0) {
            if (acceptStat == 1 || acceptStat == 2) {
                throw new NfsException("PROTO", "Usługa NFSv3 nie jest aktywna lub ma inną wersję na serwerze NAS (stat=" + acceptStat + ").");
            }
            throw new NfsException("PROTO", "Błąd wykonania RPC na serwerze NAS (accept=" + acceptStat + ").");
        }
        return r;
    }

    private static XdrReader parseRpcReplyHeader(byte[] replyBytes, int expectedXid) throws NfsException {
        int[] rx = new int[1];
        XdrReader r = parseRpcReplyHeaderAny(replyBytes, replyBytes != null ? replyBytes.length : 0, rx);
        if (rx[0] != expectedXid) {
            throw new NfsException("PROTO", "Niezgodny nagłówek odpowiedzi RPC (xid=" + rx[0] + ").");
        }
        return r;
    }

    private static Fattr3 readFattr3(XdrReader r) throws NfsException {
        Fattr3 a = new Fattr3();
        a.type = r.readInt();       // 4
        r.skipBytes(16);            // mode(4), nlink(4), uid(4), gid(4)
        a.size = r.readLong();      // 8
        r.skipBytes(24);            // used(8), rdev(8), fsid(8)
        a.fileid = r.readLong();    // 8
        r.skipBytes(8);             // atime(8)
        a.mtimeSec = r.readInt() & 0xFFFFFFFFL; // mtime.sec(4)
        r.skipBytes(12);            // mtime.nsec(4), ctime(8)
        return a;
    }

    private static Fattr3 readPostOpAttr(XdrReader r) throws NfsException {
        boolean present = r.readBool();
        return present ? readFattr3(r) : null;
    }

    // === PORTMAPPER (TCP 111 + FALLBACK UDP 111) ===
    private static int queryPortmap(String host, int prog, int vers) throws NfsException {
        XdrWriter args = new XdrWriter(16);
        args.writeInt(prog);
        args.writeInt(vers);
        args.writeInt(IPPROTO_TCP);
        args.writeInt(0);
        byte[] argBytes = args.toByteArray();

        // 1. Próba przez TCP port 111
        RpcTcpConn conn = new RpcTcpConn();
        try {
            conn.connect(host, 111, 3500, 4500);
            XdrReader r = conn.call(PROG_PORTMAP, VERS_PORTMAP, PMAPPROC_GETPORT, 0, 0, argBytes);
            int port = r.readInt();
            if (port > 0 && port <= 65535) {
                return port;
            }
            return 0;
        } catch (NfsException tcpErr) {
            // 2. Fallback na UDP port 111 (np. starszy portmap / BusyBox)
            DatagramSocket ds = null;
            try {
                int xid = xidGen.incrementAndGet();
                byte[] pkt = buildRpcCallPacket(xid, PROG_PORTMAP, VERS_PORTMAP, PMAPPROC_GETPORT, 0, 0, argBytes);
                ds = new DatagramSocket();
                ds.setSoTimeout(3000);
                InetAddress addr = InetAddress.getByName(host);
                ds.send(new DatagramPacket(pkt, pkt.length, addr, 111));
                byte[] rbuf = new byte[512];
                DatagramPacket resp = new DatagramPacket(rbuf, rbuf.length);
                ds.receive(resp);
                byte[] exact = new byte[resp.getLength()];
                System.arraycopy(rbuf, 0, exact, 0, exact.length);
                XdrReader r = parseRpcReplyHeader(exact, xid);
                int port = r.readInt();
                return (port > 0 && port <= 65535) ? port : 0;
            } catch (Throwable udpErr) {
                throw tcpErr;
            } finally {
                if (ds != null) {
                    try { ds.close(); } catch (Throwable ignored) {}
                }
            }
        } finally {
            conn.close();
        }
    }

    private static List<String> fetchExportsInternal(String host, int mountPort) {
        List<String> out = new ArrayList<String>();
        RpcTcpConn conn = new RpcTcpConn();
        try {
            int mp = (mountPort > 0) ? mountPort : queryPortmap(host, PROG_MOUNT, VERS_MOUNT3);
            if (mp <= 0) return out;
            conn.connect(host, mp, 3500, 5000);
            XdrReader r = conn.call(PROG_MOUNT, VERS_MOUNT3, MOUNTPROC3_EXPORT, 0, 0, null);
            int guard = 0;
            while (r.readBool() && guard < 128) {
                guard++;
                String dir = r.readString();
                if (dir != null && !dir.isEmpty()) {
                    out.add(dir);
                }
                int gGuard = 0;
                while (r.readBool() && gGuard < 64) {
                    gGuard++;
                    r.readString();
                }
            }
        } catch (Throwable ignored) {
        } finally {
            conn.close();
        }
        return out;
    }

    private static String normalizeExportPath(String path) {
        String p = (path != null) ? path.trim().replace('\\', '/') : "";
        while (p.contains("//")) p = p.replace("//", "/");
        if (!p.startsWith("/")) p = "/" + p;
        if (p.length() > 1 && p.endsWith("/")) p = p.substring(0, p.length() - 1);
        return p;
    }

    private static String normalizeRelPath(String path) {
        String p = (path != null) ? path.trim().replace('\\', '/') : "";
        while (p.contains("//")) p = p.replace("//", "/");
        while (p.startsWith("/")) p = p.substring(1);
        while (p.endsWith("/")) p = p.substring(0, p.length() - 1);
        return p;
    }

    private static String mountCacheKey(String host, int nfsPort, String exportPath, int uid, int gid) {
        return host.trim().toLowerCase(Locale.ROOT) + "|" + nfsPort + "|" + normalizeExportPath(exportPath) + "|" + uid + "|" + gid;
    }

    public static void clearMountCache() {
        mountCache.clear();
        fileCache.clear();
    }

    private static MountInfo ensureMounted(String host, int requestedNfsPort, String exportPath, int uid, int gid, boolean forceRefresh) throws NfsException {
        if (host == null || host.trim().isEmpty()) {
            throw new NfsException("BAD_CFG", "Brak skonfigurowanego adresu IP serwera NAS (NFS) w Ustawieniach.");
        }
        String cleanHost = host.trim();
        String normExp = normalizeExportPath(exportPath);
        if (exportPath == null || exportPath.trim().isEmpty() || "/".equals(normExp) && (exportPath == null || exportPath.trim().isEmpty())) {
            throw new NfsException("BAD_CFG", "Brak ścieżki udziału NFS w Ustawieniach (np. /volume1/Filmy).");
        }
        String key = mountCacheKey(cleanHost, requestedNfsPort, normExp, uid, gid);
        if (!forceRefresh) {
            MountInfo cached = mountCache.get(key);
            if (cached != null && (SystemClock.elapsedRealtime() - cached.cachedAtMs) < MOUNT_CACHE_TTL_MS) {
                return cached;
            }
        }

        int mountPort = queryPortmap(cleanHost, PROG_MOUNT, VERS_MOUNT3);
        if (mountPort <= 0) {
            throw new NfsException("CONN", "Serwer NAS (" + cleanHost + ") nie udostępnia usługi MOUNTv3 (sprawdź czy włączono NFSv3).");
        }

        int nfsPort = requestedNfsPort;
        if (nfsPort <= 0 || nfsPort == 2049) {
            try {
                int pmNfs = queryPortmap(cleanHost, PROG_NFS, VERS_NFS3);
                nfsPort = (pmNfs > 0) ? pmNfs : 2049;
            } catch (Throwable ignored) {
                nfsPort = 2049;
            }
        }

        byte[] rootFh;
        RpcTcpConn mConn = new RpcTcpConn();
        try {
            mConn.connect(cleanHost, mountPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
            XdrWriter args = new XdrWriter(64);
            args.writeString(normExp);
            XdrReader r = mConn.call(PROG_MOUNT, VERS_MOUNT3, MOUNTPROC3_MNT, uid, gid, args.toByteArray());
            int status = r.readInt();
            if (status != 0) {
                if (status == 13) {
                    throw new NfsException("INSECURE",
                            "Odmowa montowania udziału '" + normExp + "' (MNT3ERR_ACCES). "
                                    + "Na NAS włącz opcję 'insecure' (porty > 1024) i dodaj adres IP telewizora do uprawnień NFS.");
                } else if (status == 2) {
                    List<String> exps = fetchExportsInternal(cleanHost, mountPort);
                    String hint = exps.isEmpty() ? "" : (" Dostępne udziały: " + joinList(exps, ", "));
                    throw new NfsException("NOENT", "Udział NFS '" + normExp + "' nie istnieje na serwerze " + cleanHost + "." + hint);
                }
                throw new NfsException("MOUNT_ERR", "Błąd montowania udziału NFS '" + normExp + "' (kod MOUNT=" + status + ").");
            }
            rootFh = r.readOpaque();
            if (rootFh == null || rootFh.length == 0) {
                throw new NfsException("PROTO", "Serwer NAS zwrócił pusty uchwyt udziału NFS.");
            }
        } finally {
            mConn.close();
        }

        // Odczytaj optymalny rozmiar bloku READ z FSINFO (max 256 KB — zero alokacji w Large Object Space ART)
        int readChunk = 262144;
        RpcTcpConn nConn = new RpcTcpConn();
        try {
            nConn.connect(cleanHost, nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
            XdrWriter fsArgs = new XdrWriter(72);
            fsArgs.writeOpaque(rootFh);
            XdrReader fr = nConn.call(PROG_NFS, VERS_NFS3, NFSPROC3_FSINFO, uid, gid, fsArgs.toByteArray());
            int st = fr.readInt();
            readPostOpAttr(fr);
            if (st == NFS3_OK) {
                int rtmax = fr.readInt();
                int rtpref = fr.readInt();
                int cand = (rtpref >= 65536 && rtpref <= 262144) ? rtpref : ((rtmax > 0) ? Math.min(262144, rtmax) : 262144);
                if (cand >= 8192) {
                    readChunk = Math.max(32768, Math.min(262144, cand));
                }
                if (rtmax > 0 && readChunk > rtmax) {
                    readChunk = Math.max(4096, rtmax);
                }
            }
        } catch (Throwable ignored) {
        } finally {
            nConn.close();
        }

        MountInfo mi = new MountInfo(nfsPort, mountPort, rootFh, readChunk);
        mountCache.put(key, mi);
        Log.i(TAG, "Mounted NFSv3 " + cleanHost + ":" + nfsPort + normExp + " (mountPort=" + mountPort + ", chunk=" + readChunk + ")");
        return mi;
    }

    private static String joinList(List<String> items, String sep) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < items.size(); i++) {
            if (i > 0) sb.append(sep);
            sb.append(items.get(i));
        }
        return sb.toString();
    }

    private static String mapNfsStatusMessage(int status, String context) {
        if (status == NFS3ERR_ACCES || status == 1) {
            return "Brak uprawnień dostępu do " + context + " (NFS3ERR_ACCES). Sprawdź UID/GID oraz opcję 'insecure' na NAS.";
        }
        if (status == NFS3ERR_NOENT) {
            return "Nie znaleziono zasobu na NAS: " + context + " (NFS3ERR_NOENT).";
        }
        if (status == NFS3ERR_NOTDIR) {
            return "Wskazana ścieżka nie jest katalogiem: " + context + ".";
        }
        if (status == NFS3ERR_STALE) {
            return "Uchwyt NFS wygasł (NFS3ERR_STALE) — odśwież listę.";
        }
        return "Błąd NFSv3 (kod=" + status + ") dla: " + context;
    }

    private static Fattr3 nfsGetAttr(RpcTcpConn conn, byte[] fh, int uid, int gid) throws NfsException {
        XdrWriter w = new XdrWriter(72);
        w.writeOpaque(fh);
        XdrReader r = conn.call(PROG_NFS, VERS_NFS3, NFSPROC3_GETATTR, uid, gid, w.toByteArray());
        int st = r.readInt();
        if (st != NFS3_OK) {
            throw new NfsException(st == NFS3ERR_ACCES ? "ACCES" : (st == NFS3ERR_STALE ? "STALE" : "NFS_ERR"),
                    mapNfsStatusMessage(st, "GETATTR"));
        }
        return readFattr3(r);
    }

    private static LookupResult nfsLookupSegment(RpcTcpConn conn, byte[] dirFh, String name, int uid, int gid) throws NfsException {
        XdrWriter w = new XdrWriter(80 + name.length() * 3);
        w.writeOpaque(dirFh);
        w.writeString(name);
        XdrReader r = conn.call(PROG_NFS, VERS_NFS3, NFSPROC3_LOOKUP, uid, gid, w.toByteArray());
        int st = r.readInt();
        if (st != NFS3_OK) {
            String code = (st == NFS3ERR_NOENT) ? "NOENT"
                    : (st == NFS3ERR_ACCES ? "ACCES" : (st == NFS3ERR_STALE ? "STALE" : "NFS_ERR"));
            throw new NfsException(code, mapNfsStatusMessage(st, name));
        }
        byte[] objFh = r.readOpaque();
        Fattr3 objAttr = readPostOpAttr(r);
        if (objAttr == null) {
            objAttr = nfsGetAttr(conn, objFh, uid, gid);
        }
        return new LookupResult(objFh, objAttr);
    }

    private static LookupResult resolvePath(RpcTcpConn conn, byte[] rootFh, String relPath, int uid, int gid) throws NfsException {
        String norm = normalizeRelPath(relPath);
        if (norm.isEmpty()) {
            Fattr3 attr = nfsGetAttr(conn, rootFh, uid, gid);
            return new LookupResult(rootFh, attr);
        }
        byte[] curFh = rootFh;
        Fattr3 curAttr = null;
        String[] parts = norm.split("/");
        for (int i = 0; i < parts.length; i++) {
            String seg = parts[i];
            if (seg == null || seg.isEmpty() || ".".equals(seg)) continue;
            LookupResult lr = nfsLookupSegment(conn, curFh, seg, uid, gid);
            curFh = lr.fh;
            curAttr = lr.attr;
        }
        if (curAttr == null) {
            curAttr = nfsGetAttr(conn, curFh, uid, gid);
        }
        return new LookupResult(curFh, curAttr);
    }

    private static List<DirEntry> readDirEntries(RpcTcpConn conn, byte[] dirFh, int uid, int gid) throws NfsException {
        List<DirEntry> entries = new ArrayList<DirEntry>();
        long cookie = 0L;
        byte[] cookieVerf = new byte[8];
        boolean usePlus = true;
        int pages = 0;

        while (pages < 120 && entries.size() < 2500) {
            pages++;
            if (usePlus) {
                XdrWriter w = new XdrWriter(96);
                w.writeOpaque(dirFh);
                w.writeLong(cookie);
                w.writeRawFixed(cookieVerf);
                w.writeInt(16384);
                w.writeInt(65536);
                XdrReader r = conn.call(PROG_NFS, VERS_NFS3, NFSPROC3_READDIRPLUS, uid, gid, w.toByteArray());
                int st = r.readInt();
                readPostOpAttr(r);
                if (st == NFS3ERR_NOTSUPP) {
                    usePlus = false;
                    cookie = 0L;
                    cookieVerf = new byte[8];
                    entries.clear();
                    pages = 0;
                    continue;
                }
                if (st != NFS3_OK) {
                    String code = (st == NFS3ERR_ACCES) ? "ACCES" : (st == NFS3ERR_STALE ? "STALE" : "NFS_ERR");
                    throw new NfsException(code, mapNfsStatusMessage(st, "READDIRPLUS"));
                }
                cookieVerf = r.readFixedOpaque(8);
                int guard = 0;
                while (r.readBool() && guard < 1000) {
                    guard++;
                    r.readLong(); // fileid
                    String name = r.readString();
                    cookie = r.readLong();
                    Fattr3 attr = readPostOpAttr(r);
                    boolean hasFh = r.readBool();
                    if (hasFh) {
                        r.skipOpaque();
                    }
                    if (name == null || name.isEmpty() || ".".equals(name) || "..".equals(name)) {
                        continue;
                    }
                    if (attr == null) {
                        try {
                            attr = nfsLookupSegment(conn, dirFh, name, uid, gid).attr;
                        } catch (Throwable ignored) {
                        }
                    }
                    if (attr != null) {
                        entries.add(new DirEntry(name, attr.type, attr.size, attr.mtimeSec));
                    }
                }
                boolean eof = r.readBool();
                if (eof || guard == 0) break;
            } else {
                XdrWriter w = new XdrWriter(96);
                w.writeOpaque(dirFh);
                w.writeLong(cookie);
                w.writeRawFixed(cookieVerf);
                w.writeInt(32768);
                XdrReader r = conn.call(PROG_NFS, VERS_NFS3, NFSPROC3_READDIR, uid, gid, w.toByteArray());
                int st = r.readInt();
                readPostOpAttr(r);
                if (st != NFS3_OK) {
                    String code = (st == NFS3ERR_ACCES) ? "ACCES" : (st == NFS3ERR_STALE ? "STALE" : "NFS_ERR");
                    throw new NfsException(code, mapNfsStatusMessage(st, "READDIR"));
                }
                cookieVerf = r.readFixedOpaque(8);
                List<String> pageNames = new ArrayList<String>();
                int guard = 0;
                while (r.readBool() && guard < 1000) {
                    guard++;
                    r.readLong(); // fileid
                    String name = r.readString();
                    cookie = r.readLong();
                    if (name != null && !name.isEmpty() && !".".equals(name) && !"..".equals(name)) {
                        pageNames.add(name);
                    }
                }
                boolean eof = r.readBool();
                for (String name : pageNames) {
                    try {
                        Fattr3 attr = nfsLookupSegment(conn, dirFh, name, uid, gid).attr;
                        if (attr != null) {
                            entries.add(new DirEntry(name, attr.type, attr.size, attr.mtimeSec));
                        }
                    } catch (Throwable ignored) {
                    }
                }
                if (eof || guard == 0) break;
            }
        }
        return entries;
    }

    // === PUBLICZNY INTERFEJS DLA PYTHONA (PYJNIUS) ===
    public static String buildNfsUri(String host, int nfsPort, String exportPath, String relPath, int uid, int gid) {
        try {
            String h = host != null ? host.trim() : "";
            int p = (nfsPort > 0 && nfsPort <= 65535) ? nfsPort : 2049;
            String normExp = normalizeExportPath(exportPath);
            String normRel = normalizeRelPath(relPath);
            String baseName = normRel;
            int slash = baseName.lastIndexOf('/');
            if (slash >= 0) baseName = baseName.substring(slash + 1);
            if (baseName.isEmpty()) baseName = "stream.mkv";
            String encName = URLEncoder.encode(baseName, "UTF-8").replace("+", "%20");
            String encExp = URLEncoder.encode(normExp, "UTF-8");
            String encPath = URLEncoder.encode(normRel, "UTF-8");
            return "e2nfs://" + h + ":" + p + "/" + encName
                    + "?export=" + encExp + "&path=" + encPath + "&uid=" + uid + "&gid=" + gid;
        } catch (Throwable t) {
            return "";
        }
    }

    public static ParsedNfsUri parseNfsUri(String rawUrl) throws NfsException {
        if (rawUrl == null || !rawUrl.startsWith("e2nfs://")) {
            throw new NfsException("BAD_CFG", "Nieprawidłowy adres e2nfs://");
        }
        Uri uri = Uri.parse(rawUrl);
        String host = uri.getHost();
        if (host == null || host.trim().isEmpty()) {
            throw new NfsException("BAD_CFG", "Brak adresu IP serwera NAS w adresie e2nfs://.");
        }
        int port = uri.getPort();
        if (port <= 0 || port > 65535) port = 2049;
        String exp = uri.getQueryParameter("export");
        String rel = uri.getQueryParameter("path");
        int uid = 0;
        int gid = 0;
        try {
            String uStr = uri.getQueryParameter("uid");
            if (uStr != null && !uStr.isEmpty()) uid = Integer.parseInt(uStr.trim());
        } catch (Throwable ignored) {
        }
        try {
            String gStr = uri.getQueryParameter("gid");
            if (gStr != null && !gStr.isEmpty()) gid = Integer.parseInt(gStr.trim());
        } catch (Throwable ignored) {
        }
        String fname = "";
        String uPath = uri.getPath();
        if (uPath != null && uPath.length() > 1) {
            fname = uPath.substring(1);
        }
        return new ParsedNfsUri(host.trim(), port, normalizeExportPath(exp), normalizeRelPath(rel), uid, gid, fname);
    }

    public static String listDirectoryJson(String host, int nfsPort, String exportPath, String subPath, int uid, int gid) {
        JSONObject out = new JSONObject();
        RpcTcpConn conn = new RpcTcpConn();
        try {
            MountInfo mi = ensureMounted(host, nfsPort, exportPath, uid, gid, false);
            conn.connect(host.trim(), mi.nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
            LookupResult dirRes;
            try {
                dirRes = resolvePath(conn, mi.rootFh, subPath, uid, gid);
            } catch (NfsException staleEx) {
                if ("STALE".equals(staleEx.code)) {
                    mi = ensureMounted(host, nfsPort, exportPath, uid, gid, true);
                    conn.connect(host.trim(), mi.nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
                    dirRes = resolvePath(conn, mi.rootFh, subPath, uid, gid);
                } else {
                    throw staleEx;
                }
            }
            if (dirRes.attr != null && dirRes.attr.type != NF3DIR) {
                throw new NfsException("NOTDIR", "Wskazana ścieżka na NAS nie jest katalogiem.");
            }
            List<DirEntry> entries = readDirEntries(conn, dirRes.fh, uid, gid);
            Collections.sort(entries, new Comparator<DirEntry>() {
                @Override
                public int compare(DirEntry a, DirEntry b) {
                    boolean aDir = (a.type == NF3DIR);
                    boolean bDir = (b.type == NF3DIR);
                    if (aDir != bDir) return aDir ? -1 : 1;
                    return a.name.compareToIgnoreCase(b.name);
                }
            });
            JSONArray arr = new JSONArray();
            for (DirEntry e : entries) {
                if (e.type != NF3DIR && e.type != NF3REG) continue;
                JSONObject jo = new JSONObject();
                jo.put("name", e.name);
                jo.put("type", e.type == NF3DIR ? "dir" : "file");
                jo.put("size", e.size);
                jo.put("mtime", e.mtimeSec);
                arr.put(jo);
            }
            out.put("ok", true);
            out.put("export", normalizeExportPath(exportPath));
            out.put("path", normalizeRelPath(subPath));
            out.put("nfs_port", mi.nfsPort);
            out.put("mount_port", mi.mountPort);
            out.put("chunk_size", mi.readChunk);
            out.put("entries", arr);
        } catch (NfsException e) {
            try {
                out.put("ok", false);
                out.put("code", e.code);
                out.put("error", e.getMessage());
            } catch (Throwable ignored) {
            }
        } catch (Throwable t) {
            try {
                out.put("ok", false);
                out.put("code", "ERR");
                out.put("error", "Błąd odczytu NAS (NFS): " + t.getMessage());
            } catch (Throwable ignored) {
            }
        } finally {
            conn.close();
        }
        return out.toString();
    }

    public static String listExportsJson(String host) {
        JSONObject out = new JSONObject();
        try {
            if (host == null || host.trim().isEmpty()) {
                throw new NfsException("BAD_CFG", "Brak adresu IP serwera NAS.");
            }
            String cleanHost = host.trim();
            int mp = queryPortmap(cleanHost, PROG_MOUNT, VERS_MOUNT3);
            if (mp <= 0) {
                throw new NfsException("CONN", "Usługa MOUNTv3 nie odpowiada na serwerze " + cleanHost + ".");
            }
            List<String> exps = fetchExportsInternal(cleanHost, mp);
            JSONArray arr = new JSONArray();
            for (String e : exps) arr.put(e);
            out.put("ok", true);
            out.put("exports", arr);
        } catch (NfsException e) {
            try {
                out.put("ok", false);
                out.put("code", e.code);
                out.put("error", e.getMessage());
            } catch (Throwable ignored) {
            }
        } catch (Throwable t) {
            try {
                out.put("ok", false);
                out.put("code", "ERR");
                out.put("error", "Błąd odczytu udziałów NAS: " + t.getMessage());
            } catch (Throwable ignored) {
            }
        }
        return out.toString();
    }

    // === ZERO-GC ASYNCHRONICZNY ODCZYT NFSv3 (6x PIPELINING TCP, PULA BUFORÓW 256 KB, READ-AHEAD 24-36 MB) ===
    public static class NfsFileStream {
        private static final int MAX_IN_FLIGHT = 6;
        private static final int RPC_HDR_SLACK = 1024;

        private static class PendingReq {
            final long fileOffset;
            final int reqLen;

            PendingReq(long fileOffset, int reqLen) {
                this.fileOffset = fileOffset;
                this.reqLen = reqLen;
            }
        }

        private static class ReadChunk {
            final byte[] data;
            final int off;
            final int len;
            final int reqLen;
            final long fileStart;
            final boolean eof;
            final boolean pooled;
            final IOException err;

            ReadChunk(byte[] data, int off, int len, int reqLen, long fileStart, boolean eof, boolean pooled, IOException err) {
                this.data = data;
                this.off = off;
                this.len = len;
                this.reqLen = reqLen;
                this.fileStart = fileStart;
                this.eof = eof;
                this.pooled = pooled;
                this.err = err;
            }
        }

        private final ParsedNfsUri info;
        private final RpcTcpConn conn = new RpcTcpConn();
        private byte[] fileFh;
        private long fileSize = -1L;
        private int nfsPort = 2049;
        private int chunkSize = 262144;
        private int poolBufSize = 262144 + RPC_HDR_SLACK;
        private long filePos = 0L;

        private ArrayBlockingQueue<ReadChunk> queue = null;
        private ArrayBlockingQueue<byte[]> freePool = null;
        private final Object spaceLock = new Object();
        private int maxQueueChunks = 96;
        private volatile boolean closed = false;
        private volatile boolean prefetchRunning = false;
        private volatile boolean prefetchStop = false;
        private Thread prefetchThread = null;
        private ReadChunk curChunk = null;

        public NfsFileStream(ParsedNfsUri info) {
            this.info = info;
        }

        private static void putIntBE(byte[] b, int off, int v) {
            b[off] = (byte) ((v >>> 24) & 0xFF);
            b[off + 1] = (byte) ((v >>> 16) & 0xFF);
            b[off + 2] = (byte) ((v >>> 8) & 0xFF);
            b[off + 3] = (byte) (v & 0xFF);
        }

        private static void putLongBE(byte[] b, int off, long v) {
            b[off] = (byte) ((v >>> 56) & 0xFF);
            b[off + 1] = (byte) ((v >>> 48) & 0xFF);
            b[off + 2] = (byte) ((v >>> 40) & 0xFF);
            b[off + 3] = (byte) ((v >>> 32) & 0xFF);
            b[off + 4] = (byte) ((v >>> 24) & 0xFF);
            b[off + 5] = (byte) ((v >>> 16) & 0xFF);
            b[off + 6] = (byte) ((v >>> 8) & 0xFF);
            b[off + 7] = (byte) (v & 0xFF);
        }

        private byte[] buildReadRequestTemplate() {
            XdrWriter args = new XdrWriter(84);
            args.writeOpaque(fileFh);
            args.writeLong(0L);
            args.writeInt(0);
            byte[] payload = buildRpcCallPacket(0, PROG_NFS, VERS_NFS3, NFSPROC3_READ, info.uid, info.gid, args.toByteArray());
            byte[] frame = new byte[4 + payload.length];
            putIntBE(frame, 0, 0x80000000 | payload.length);
            System.arraycopy(payload, 0, frame, 4, payload.length);
            return frame;
        }

        public void open(long startOffset) throws NfsException {
            stopPrefetcher(false);
            closed = false;
            MountInfo mi = ensureMounted(info.host, info.nfsPort, info.exportPath, info.uid, info.gid, false);
            this.nfsPort = mi.nfsPort;
            this.chunkSize = Math.max(32768, Math.min(262144, mi.readChunk));
            this.poolBufSize = this.chunkSize + RPC_HDR_SLACK;
            conn.connect(info.host, this.nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);

            String fKey = info.host + ":" + this.nfsPort + "|" + info.exportPath + "|" + info.relPath + "|" + info.uid + ":" + info.gid;
            CachedFileInfo cfi = fileCache.get(fKey);
            if (cfi != null && (SystemClock.elapsedRealtime() - cfi.cachedAtMs) < FILE_CACHE_TTL_MS) {
                this.fileFh = cfi.fh;
                this.fileSize = cfi.size;
            } else {
                LookupResult res;
                try {
                    res = resolvePath(conn, mi.rootFh, info.relPath, info.uid, info.gid);
                } catch (NfsException staleEx) {
                    if ("STALE".equals(staleEx.code)) {
                        fileCache.remove(fKey);
                        mi = ensureMounted(info.host, info.nfsPort, info.exportPath, info.uid, info.gid, true);
                        this.nfsPort = mi.nfsPort;
                        this.chunkSize = Math.max(32768, Math.min(262144, mi.readChunk));
                        this.poolBufSize = this.chunkSize + RPC_HDR_SLACK;
                        conn.connect(info.host, this.nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
                        res = resolvePath(conn, mi.rootFh, info.relPath, info.uid, info.gid);
                    } else {
                        throw staleEx;
                    }
                }
                if (res.attr == null || res.attr.type != NF3REG) {
                    throw new NfsException("NOTFILE", "Wskazany obiekt na NAS nie jest plikiem.");
                }
                this.fileFh = res.fh;
                this.fileSize = Math.max(0L, res.attr.size);
                if (fileCache.size() > 32) {
                    fileCache.clear();
                }
                fileCache.put(fKey, new CachedFileInfo(this.fileFh, this.fileSize));
            }
            this.filePos = Math.max(0L, Math.min(startOffset, this.fileSize));
            this.curChunk = null;

            long maxHeap = Runtime.getRuntime().maxMemory();
            long raBudget = Math.max(18L * 1024L * 1024L, Math.min(36L * 1024L * 1024L, (maxHeap * 8L) / 100L));
            this.maxQueueChunks = Math.max(48, Math.min(144, (int) (raBudget / (long) this.chunkSize)));
            Log.i(TAG, "NfsFileStream open: size=" + (this.fileSize / (1024 * 1024))
                    + "MB chunk=" + (this.chunkSize / 1024) + "KB raQueue=" + this.maxQueueChunks
                    + " (" + ((long) this.maxQueueChunks * this.chunkSize / (1024 * 1024)) + "MB)");
        }

        public long getFileSize() {
            return fileSize;
        }

        private void recycleChunk(ReadChunk c) {
            if (c != null && c.pooled && c.data != null) {
                ArrayBlockingQueue<byte[]> fp = this.freePool;
                if (fp != null && c.data.length == poolBufSize) {
                    fp.offer(c.data);
                }
            }
        }

        private void notifySpace() {
            synchronized (spaceLock) {
                spaceLock.notifyAll();
            }
        }

        public void seek(long newPos) {
            long target = Math.max(0L, Math.min(newPos, fileSize >= 0L ? fileSize : newPos));
            ReadChunk c = this.curChunk;
            if (c != null && !c.eof && c.err == null
                    && target >= c.fileStart && target < (c.fileStart + c.len)) {
                this.filePos = target;
                return;
            }
            stopPrefetcher(true);
            recycleChunk(this.curChunk);
            this.curChunk = null;
            this.filePos = target;
        }

        private void stopPrefetcher(boolean closeConnForRestart) {
            prefetchStop = true;
            prefetchRunning = false;
            notifySpace();
            Thread t = this.prefetchThread;
            this.prefetchThread = null;
            if (closeConnForRestart) {
                conn.close();
            }
            if (t != null) {
                t.interrupt();
                try {
                    t.join(400L);
                } catch (InterruptedException ignored) {
                    Thread.currentThread().interrupt();
                }
            }
            ArrayBlockingQueue<ReadChunk> q = this.queue;
            if (q != null) {
                q.clear();
            }
            ArrayBlockingQueue<byte[]> fp = this.freePool;
            if (fp != null) {
                fp.clear();
            }
            this.queue = null;
            this.freePool = null;
        }

        private void ensurePrefetcherStarted() {
            if (prefetchRunning || closed) return;
            prefetchStop = false;
            prefetchRunning = true;
            final long startOff = this.filePos;
            final ArrayBlockingQueue<ReadChunk> q = new ArrayBlockingQueue<ReadChunk>(maxQueueChunks + MAX_IN_FLIGHT + 2);
            final ArrayBlockingQueue<byte[]> fp = new ArrayBlockingQueue<byte[]>(maxQueueChunks + MAX_IN_FLIGHT + 4);
            this.queue = q;
            this.freePool = fp;
            Thread t = new Thread(new Runnable() {
                @Override
                public void run() {
                    runPrefetchLoop(startOff, q, fp);
                }
            }, "NfsPrefetch");
            t.setDaemon(true);
            this.prefetchThread = t;
            t.start();
        }

        private void runPrefetchLoop(long startOffset, ArrayBlockingQueue<ReadChunk> q, ArrayBlockingQueue<byte[]> fp) {
            long deliverOffset = startOffset;
            long sendOffset = startOffset;
            int activeChunk = this.chunkSize;
            int chunkSeq = 0;
            int reconnectAttempts = 0;
            int allocatedPoolBufs = 0;
            int maxPoolBufs = maxQueueChunks + MAX_IN_FLIGHT + 2;
            byte[] reqFrame = buildReadRequestTemplate();
            int offPos = reqFrame.length - 12;
            int cntPos = reqFrame.length - 4;

            HashMap<Integer, PendingReq> inFlight = new HashMap<Integer, PendingReq>(16);
            TreeMap<Long, ReadChunk> reorder = new TreeMap<Long, ReadChunk>();
            int[] rxXid = new int[1];

            try {
                while (!closed && !prefetchStop) {
                    if (fileSize >= 0L && deliverOffset >= fileSize) {
                        q.offer(new ReadChunk(null, 0, 0, 0, deliverOffset, true, false, null));
                        return;
                    }

                    try {
                        if (!conn.isOpen()) {
                            conn.connect(info.host, nfsPort, CONNECT_TIMEOUT_MS, READ_TIMEOUT_MS);
                        }

                        // Szybki rozbieg (64 KB -> 128 KB -> 6x 256 KB równolegle w locie)
                        int windowLimit = (chunkSeq == 0) ? 1 : (chunkSeq == 1 ? 2 : MAX_IN_FLIGHT);
                        boolean sentAny = false;
                        while (!closed && !prefetchStop
                                && inFlight.size() < windowLimit
                                && (q.size() + reorder.size() + inFlight.size()) < maxQueueChunks
                                && (fileSize < 0L || sendOffset < fileSize)) {
                            int wantSize = (chunkSeq == 0)
                                    ? Math.min(65536, activeChunk)
                                    : (chunkSeq == 1 ? Math.min(131072, activeChunk) : activeChunk);
                            if (fileSize >= 0L) {
                                long rem = fileSize - sendOffset;
                                if (rem <= 0L) break;
                                if (rem < (long) wantSize) wantSize = (int) rem;
                            }
                            int xid = xidGen.incrementAndGet();
                            putIntBE(reqFrame, 4, xid);
                            putLongBE(reqFrame, offPos, sendOffset);
                            putIntBE(reqFrame, cntPos, wantSize);
                            conn.writeRawFrame(reqFrame, reqFrame.length, false);
                            inFlight.put(xid, new PendingReq(sendOffset, wantSize));
                            sendOffset += (long) wantSize;
                            chunkSeq++;
                            sentAny = true;
                        }
                        if (sentAny) {
                            conn.flushOut();
                        }

                        if (inFlight.isEmpty()) {
                            synchronized (spaceLock) {
                                if (!closed && !prefetchStop
                                        && (q.size() + reorder.size()) >= maxQueueChunks) {
                                    spaceLock.wait(80L);
                                }
                            }
                            continue;
                        }

                        byte[] targetBuf = fp.poll();
                        if (targetBuf == null && allocatedPoolBufs < maxPoolBufs) {
                            targetBuf = new byte[poolBufSize];
                            allocatedPoolBufs++;
                        }
                        RpcRecord rec = conn.readRecordInto(targetBuf);
                        if (targetBuf != null && rec.data != targetBuf) {
                            fp.offer(targetBuf);
                        }

                        XdrReader r = parseRpcReplyHeaderAny(rec.data, rec.len, rxXid);
                        PendingReq req = inFlight.remove(rxXid[0]);
                        if (req == null) {
                            if (rec.pooled) fp.offer(rec.data);
                            continue;
                        }
                        int st = r.readInt();
                        readPostOpAttr(r);
                        if (st != NFS3_OK) {
                            if (rec.pooled) fp.offer(rec.data);
                            if (st == 70) {
                                clearMountCache();
                            }
                            throw new NfsException("NFS_ERR", mapNfsStatusMessage(st, info.fileName));
                        }
                        r.readInt(); // count
                        boolean isEof = r.readBool();
                        int[] slice = r.readOpaqueSlice();
                        int dataOff = slice[0];
                        int dataLen = slice[1];
                        reconnectAttempts = 0;

                        ReadChunk rc = new ReadChunk(r.getBackingArray(), dataOff, dataLen, req.reqLen, req.fileOffset, isEof, rec.pooled, null);
                        reorder.put(req.fileOffset, rc);

                        boolean shortNonEof = false;
                        int adaptedLen = activeChunk;
                        while (!closed && !prefetchStop && reorder.containsKey(deliverOffset)) {
                            ReadChunk next = reorder.remove(deliverOffset);
                            if (next.len > 0) {
                                ReadChunk outC = new ReadChunk(next.data, next.off, next.len, next.reqLen, next.fileStart, false, next.pooled, null);
                                if (!q.offer(outC)) {
                                    recycleChunk(outC);
                                }
                                deliverOffset += (long) next.len;
                            } else {
                                recycleChunk(next);
                            }
                            if (next.eof || (next.len == 0)) {
                                q.offer(new ReadChunk(null, 0, 0, 0, deliverOffset, true, false, null));
                                for (ReadChunk leftover : reorder.values()) {
                                    recycleChunk(leftover);
                                }
                                reorder.clear();
                                return;
                            }
                            if (next.len < next.reqLen && (fileSize < 0L || deliverOffset < fileSize)) {
                                shortNonEof = true;
                                adaptedLen = Math.max(32768, Math.min(activeChunk, next.len));
                                break;
                            }
                        }

                        if (shortNonEof) {
                            // Serwer obciął blok READ — natychmiast dostosuj activeChunk, aby już nigdy nie marnować pasma!
                            if (adaptedLen < activeChunk) {
                                activeChunk = adaptedLen;
                                this.chunkSize = adaptedLen;
                                Log.i(TAG, "NfsFileStream adapted chunkSize -> " + (activeChunk / 1024) + "KB");
                            }
                            while (!inFlight.isEmpty() && !closed && !prefetchStop) {
                                byte[] tmpB = fp.poll();
                                RpcRecord disc = conn.readRecordInto(tmpB);
                                int[] dXid = new int[1];
                                try {
                                    parseRpcReplyHeaderAny(disc.data, disc.len, dXid);
                                    inFlight.remove(dXid[0]);
                                } catch (Throwable ignored) {
                                    inFlight.clear();
                                }
                                if (disc.pooled) {
                                    fp.offer(disc.data);
                                } else if (tmpB != null) {
                                    fp.offer(tmpB);
                                }
                            }
                            for (ReadChunk leftover : reorder.values()) {
                                recycleChunk(leftover);
                            }
                            reorder.clear();
                            sendOffset = deliverOffset;
                        }
                    } catch (NfsException ne) {
                        if (!closed && !prefetchStop && reconnectAttempts < 2
                                && ("CONN".equals(ne.code) || "TIMEOUT".equals(ne.code))) {
                            reconnectAttempts++;
                            conn.close();
                            inFlight.clear();
                            for (ReadChunk leftover : reorder.values()) {
                                recycleChunk(leftover);
                            }
                            reorder.clear();
                            sendOffset = deliverOffset;
                            continue;
                        }
                        if (!closed && !prefetchStop) {
                            q.offer(new ReadChunk(null, 0, 0, 0, deliverOffset, false, false, ne));
                        }
                        return;
                    }
                }
            } catch (InterruptedException ignored) {
            } catch (Throwable t) {
                if (!closed && !prefetchStop) {
                    q.offer(new ReadChunk(null, 0, 0, 0, deliverOffset, false, false,
                            new IOException("Błąd odczytu NFSv3: " + t.getMessage(), t)));
                }
            } finally {
                prefetchRunning = false;
            }
        }

        public int read(byte[] dst, int offset, int length) throws IOException {
            if (closed) return -1;
            if (length <= 0) return 0;
            if (fileSize >= 0L && filePos >= fileSize) return -1;

            ReadChunk c = this.curChunk;
            if (c != null && !c.eof && c.err == null
                    && filePos >= c.fileStart && filePos < (c.fileStart + c.len)) {
                int rel = (int) (filePos - c.fileStart);
                int avail = c.len - rel;
                int take = Math.min(length, avail);
                System.arraycopy(c.data, c.off + rel, dst, offset, take);
                filePos += take;
                if (filePos >= c.fileStart + c.len) {
                    recycleChunk(c);
                    this.curChunk = null;
                    notifySpace();
                }
                return take;
            }

            if (c != null) {
                recycleChunk(c);
                this.curChunk = null;
                notifySpace();
            }
            ensurePrefetcherStarted();
            ArrayBlockingQueue<ReadChunk> q = this.queue;
            if (q == null) return -1;

            while (!closed) {
                ReadChunk next;
                try {
                    next = q.poll(500L, TimeUnit.MILLISECONDS);
                } catch (InterruptedException ie) {
                    Thread.currentThread().interrupt();
                    throw new IOException("Przerwano odczyt NFSv3", ie);
                }
                if (next == null) {
                    if (closed) return -1;
                    if (!prefetchRunning && q.isEmpty()) {
                        return -1;
                    }
                    continue;
                }
                if (next.err != null) {
                    recycleChunk(next);
                    throw next.err;
                }
                if (next.eof || next.len <= 0) {
                    recycleChunk(next);
                    return -1;
                }
                int rel = (int) Math.max(0L, filePos - next.fileStart);
                if (rel >= next.len) {
                    recycleChunk(next);
                    notifySpace();
                    continue;
                }
                int take = Math.min(length, next.len - rel);
                System.arraycopy(next.data, next.off + rel, dst, offset, take);
                filePos += take;
                if (filePos >= next.fileStart + next.len) {
                    recycleChunk(next);
                    this.curChunk = null;
                    notifySpace();
                } else {
                    this.curChunk = next;
                }
                return take;
            }
            return -1;
        }

        public void close() {
            closed = true;
            stopPrefetcher(true);
            curChunk = null;
        }
    }

    public static NfsFileStream openFile(String e2nfsUrl, long startOffset) throws NfsException {
        ParsedNfsUri parsed = parseNfsUri(e2nfsUrl);
        NfsFileStream stream = new NfsFileStream(parsed);
        stream.open(startOffset);
        return stream;
    }
}
'''

NFS_DATA_SOURCE_JAVA = r'''package org.kivy.android;

import android.net.Uri;

import androidx.media3.common.C;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSpec;
import androidx.media3.datasource.TransferListener;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;

/**
 * Enigma2 TV v3.3 — Natywny DataSource Media3 (ExoPlayer HW i Tunneled) czytający bezpośrednio z NfsV3Client.
 */
public class NfsDataSource implements DataSource {
    private final List<TransferListener> listeners = new ArrayList<TransferListener>();
    private NfsV3Client.NfsFileStream stream = null;
    private DataSpec activeSpec = null;
    private Uri activeUri = null;
    private long bytesRemaining = C.LENGTH_UNSET;
    private boolean opened = false;

    @Override
    public void addTransferListener(TransferListener transferListener) {
        if (transferListener != null && !listeners.contains(transferListener)) {
            listeners.add(transferListener);
        }
    }

    @Override
    public long open(DataSpec dataSpec) throws IOException {
        close();
        if (dataSpec == null || dataSpec.uri == null) {
            throw new IOException("Brak adresu URI dla NfsDataSource.");
        }
        this.activeSpec = dataSpec;
        this.activeUri = dataSpec.uri;
        for (int i = 0; i < listeners.size(); i++) {
            listeners.get(i).onTransferInitializing(this, dataSpec, true);
        }

        long pos = Math.max(0L, dataSpec.position);
        NfsV3Client.NfsFileStream fs = NfsV3Client.openFile(dataSpec.uri.toString(), pos);
        this.stream = fs;
        long totalSize = fs.getFileSize();
        long available = (totalSize >= 0L) ? Math.max(0L, totalSize - pos) : C.LENGTH_UNSET;
        if (dataSpec.length != C.LENGTH_UNSET) {
            this.bytesRemaining = (available == C.LENGTH_UNSET)
                    ? dataSpec.length
                    : Math.min(available, dataSpec.length);
        } else {
            this.bytesRemaining = available;
        }
        this.opened = true;
        for (int i = 0; i < listeners.size(); i++) {
            listeners.get(i).onTransferStart(this, dataSpec, true);
        }
        return this.bytesRemaining;
    }

    @Override
    public int read(byte[] buffer, int offset, int length) throws IOException {
        if (length == 0) {
            return 0;
        }
        if (bytesRemaining == 0L) {
            return C.RESULT_END_OF_INPUT;
        }
        NfsV3Client.NfsFileStream fs = this.stream;
        if (fs == null) {
            return C.RESULT_END_OF_INPUT;
        }
        int toRead = length;
        if (bytesRemaining != C.LENGTH_UNSET && bytesRemaining < (long) toRead) {
            toRead = (int) bytesRemaining;
        }
        int n = fs.read(buffer, offset, toRead);
        if (n <= 0) {
            return C.RESULT_END_OF_INPUT;
        }
        if (bytesRemaining != C.LENGTH_UNSET) {
            bytesRemaining -= (long) n;
        }
        DataSpec spec = this.activeSpec;
        if (spec != null) {
            for (int i = 0; i < listeners.size(); i++) {
                listeners.get(i).onBytesTransferred(this, spec, true, n);
            }
        }
        return n;
    }

    @Override
    public Uri getUri() {
        return activeUri;
    }

    @Override
    public Map<String, List<String>> getResponseHeaders() {
        return Collections.emptyMap();
    }

    public void abortNow() {
        NfsV3Client.NfsFileStream fs = this.stream;
        if (fs != null) {
            try {
                fs.close();
            } catch (Throwable ignored) {
            }
        }
    }

    @Override
    public void close() throws IOException {
        NfsV3Client.NfsFileStream fs = this.stream;
        this.stream = null;
        if (fs != null) {
            try {
                fs.close();
            } catch (Throwable ignored) {
            }
        }
        DataSpec spec = this.activeSpec;
        boolean wasOpened = this.opened;
        this.opened = false;
        this.activeSpec = null;
        this.activeUri = null;
        this.bytesRemaining = C.LENGTH_UNSET;
        if (wasOpened && spec != null) {
            for (int i = 0; i < listeners.size(); i++) {
                listeners.get(i).onTransferEnd(this, spec, true);
            }
        }
    }
}
'''

NFS_HTTP_BRIDGE_JAVA = r'''package org.kivy.android;

import android.util.Log;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URLEncoder;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

/**
 * Enigma2 TV v3.3 — Ultralekki lokalny most HTTP (127.0.0.1, Range 206) w 100% w Javie
 * udostępniający strumień z NfsV3Client dla silnika LibVLC 3.6 (bez narzutu Pythona).
 */
public class NfsHttpBridge {
    private static final String TAG = "NfsHttpBridge";

    private static final Object lock = new Object();
    private static ServerSocket serverSocket = null;
    private static volatile int listenPort = 0;
    private static volatile boolean running = false;
    private static final AtomicInteger tokenGen = new AtomicInteger(1);
    private static final AtomicLong totalBytesServed = new AtomicLong(0L);
    private static volatile String activeToken = "";
    private static final Map<String, String> tokenToNfsUrl = new ConcurrentHashMap<String, String>();
    private static final List<Socket> activeClients = Collections.synchronizedList(new ArrayList<Socket>());

    public static long getTotalBytesServed() {
        return totalBytesServed.get();
    }

    public static void resetByteCounter() {
        totalBytesServed.set(0L);
    }

    private static void ensureStarted() throws IOException {
        synchronized (lock) {
            if (running && serverSocket != null && !serverSocket.isClosed() && listenPort > 0) {
                return;
            }
            ServerSocket ss = new ServerSocket(0, 12, InetAddress.getByName("127.0.0.1"));
            serverSocket = ss;
            listenPort = ss.getLocalPort();
            running = true;
            Thread acceptThread = new Thread(new Runnable() {
                @Override
                public void run() {
                    acceptLoop(ss);
                }
            }, "NfsHttpBridgeAccept");
            acceptThread.setDaemon(true);
            acceptThread.start();
            Log.i(TAG, "Started local NFS HTTP bridge on 127.0.0.1:" + listenPort);
        }
    }

    public static String registerStream(String e2nfsUrl) throws IOException {
        ensureStarted();
        String tok = "s" + tokenGen.incrementAndGet();
        if (tokenToNfsUrl.size() > 16) {
            tokenToNfsUrl.clear();
        }
        tokenToNfsUrl.put(tok, e2nfsUrl);
        activeToken = tok;
        totalBytesServed.set(0L);
        String fname = "stream.mkv";
        try {
            NfsV3Client.ParsedNfsUri parsed = NfsV3Client.parseNfsUri(e2nfsUrl);
            if (parsed.fileName != null && !parsed.fileName.isEmpty()) {
                fname = parsed.fileName;
            }
        } catch (Throwable ignored) {
        }
        String encName = URLEncoder.encode(fname, "UTF-8").replace("+", "%20");
        return "http://127.0.0.1:" + listenPort + "/nfs/" + tok + "/" + encName;
    }

    public static void stopActiveStreams() {
        activeToken = "";
        List<Socket> snap;
        synchronized (activeClients) {
            snap = new ArrayList<Socket>(activeClients);
            activeClients.clear();
        }
        for (Socket s : snap) {
            try {
                s.close();
            } catch (Throwable ignored) {
            }
        }
    }

    public static void shutdown() {
        stopActiveStreams();
        synchronized (lock) {
            running = false;
            listenPort = 0;
            if (serverSocket != null) {
                try {
                    serverSocket.close();
                } catch (Throwable ignored) {
                }
                serverSocket = null;
            }
            tokenToNfsUrl.clear();
        }
    }

    private static void acceptLoop(ServerSocket ss) {
        while (running && !ss.isClosed()) {
            try {
                final Socket client = ss.accept();
                activeClients.add(client);
                Thread worker = new Thread(new Runnable() {
                    @Override
                    public void run() {
                        handleClient(client);
                    }
                }, "NfsHttpClient");
                worker.setDaemon(true);
                worker.start();
            } catch (Throwable t) {
                if (running) {
                    Log.w(TAG, "acceptLoop error", t);
                }
            }
        }
    }

    private static String guessMimeType(String fname) {
        String low = (fname != null) ? fname.toLowerCase(Locale.ROOT) : "";
        if (low.endsWith(".mkv")) return "video/x-matroska";
        if (low.endsWith(".mp4") || low.endsWith(".m4v")) return "video/mp4";
        if (low.endsWith(".ts") || low.endsWith(".m2ts")) return "video/mp2t";
        if (low.endsWith(".avi")) return "video/x-msvideo";
        if (low.endsWith(".mov")) return "video/quicktime";
        if (low.endsWith(".webm")) return "video/webm";
        return "application/octet-stream";
    }

    private static void handleClient(Socket client) {
        NfsV3Client.NfsFileStream nfsStream = null;
        try {
            client.setTcpNoDelay(true);
            try {
                client.setSendBufferSize(1024 * 1024);
            } catch (Throwable ignored) {
            }
            client.setSoTimeout(20000);
            BufferedReader br = new BufferedReader(new InputStreamReader(client.getInputStream(), "US-ASCII"));
            OutputStream out = client.getOutputStream();

            String reqLine = br.readLine();
            if (reqLine == null || reqLine.isEmpty()) return;
            String[] parts = reqLine.split(" ");
            if (parts.length < 2) return;
            String method = parts[0].toUpperCase(Locale.ROOT);
            String path = parts[1];

            String rangeHeader = null;
            String hdr;
            int hdrGuard = 0;
            while ((hdr = br.readLine()) != null && !hdr.isEmpty() && hdrGuard < 64) {
                hdrGuard++;
                int col = hdr.indexOf(':');
                if (col > 0) {
                    String k = hdr.substring(0, col).trim().toLowerCase(Locale.ROOT);
                    if ("range".equals(k)) {
                        rangeHeader = hdr.substring(col + 1).trim();
                    }
                }
            }

            // /nfs/<token>/<filename>
            String token = "";
            if (path.startsWith("/nfs/")) {
                String rest = path.substring(5);
                int sl = rest.indexOf('/');
                token = (sl >= 0) ? rest.substring(0, sl) : rest;
            }
            String e2nfsUrl = tokenToNfsUrl.get(token);
            if (e2nfsUrl == null || e2nfsUrl.isEmpty()) {
                out.write("HTTP/1.1 404 Not Found\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".getBytes("US-ASCII"));
                out.flush();
                return;
            }

            NfsV3Client.ParsedNfsUri parsed = NfsV3Client.parseNfsUri(e2nfsUrl);
            nfsStream = new NfsV3Client.NfsFileStream(parsed);
            nfsStream.open(0L);
            long totalSize = nfsStream.getFileSize();

            long rangeStart = 0L;
            long rangeEnd = (totalSize > 0L) ? (totalSize - 1L) : 0L;
            boolean isPartial = false;

            if (rangeHeader != null && rangeHeader.toLowerCase(Locale.ROOT).startsWith("bytes=") && totalSize > 0L) {
                String spec = rangeHeader.substring(6).trim();
                int comma = spec.indexOf(',');
                if (comma >= 0) spec = spec.substring(0, comma).trim();
                int dash = spec.indexOf('-');
                if (dash >= 0) {
                    String s1 = spec.substring(0, dash).trim();
                    String s2 = spec.substring(dash + 1).trim();
                    if (!s1.isEmpty()) {
                        rangeStart = Long.parseLong(s1);
                        if (!s2.isEmpty()) {
                            rangeEnd = Math.min(totalSize - 1L, Long.parseLong(s2));
                        }
                    } else if (!s2.isEmpty()) {
                        long suffixLen = Long.parseLong(s2);
                        rangeStart = Math.max(0L, totalSize - suffixLen);
                    }
                    isPartial = true;
                }
            }

            if (totalSize > 0L && (rangeStart < 0L || rangeStart >= totalSize || rangeEnd < rangeStart)) {
                String resp416 = "HTTP/1.1 416 Range Not Satisfiable\r\n"
                        + "Content-Range: bytes */" + totalSize + "\r\n"
                        + "Content-Length: 0\r\nConnection: close\r\n\r\n";
                out.write(resp416.getBytes("US-ASCII"));
                out.flush();
                return;
            }

            long contentLen = (totalSize > 0L) ? (rangeEnd - rangeStart + 1L) : 0L;
            StringBuilder respHdr = new StringBuilder();
            if (isPartial) {
                respHdr.append("HTTP/1.1 206 Partial Content\r\n");
                respHdr.append("Content-Range: bytes ").append(rangeStart).append("-").append(rangeEnd)
                        .append("/").append(totalSize).append("\r\n");
            } else {
                respHdr.append("HTTP/1.1 200 OK\r\n");
            }
            respHdr.append("Accept-Ranges: bytes\r\n");
            respHdr.append("Content-Type: ").append(guessMimeType(parsed.fileName)).append("\r\n");
            respHdr.append("Content-Length: ").append(contentLen).append("\r\n");
            respHdr.append("Connection: close\r\n\r\n");
            out.write(respHdr.toString().getBytes("US-ASCII"));
            out.flush();

            if ("HEAD".equals(method) || contentLen <= 0L) {
                return;
            }

            if (rangeStart > 0L) {
                nfsStream.seek(rangeStart);
            }
            byte[] buf = new byte[262144];
            long remaining = contentLen;
            while (remaining > 0L && !client.isClosed()) {
                int toRead = (int) Math.min((long) buf.length, remaining);
                int n = nfsStream.read(buf, 0, toRead);
                if (n <= 0) break;
                out.write(buf, 0, n);
                if (token.equals(activeToken)) {
                    totalBytesServed.addAndGet((long) n);
                    TvVlcController.recordBridgeBytes(n);
                }
                remaining -= (long) n;
            }
            out.flush();
        } catch (Throwable ignored) {
        } finally {
            activeClients.remove(client);
            if (nfsStream != null) {
                try { nfsStream.close(); } catch (Throwable ignored) {}
            }
            try { client.close(); } catch (Throwable ignored) {}
        }
    }
}
'''

def _create_file_paths(dist_dir):
    xml_dir = dist_dir / "src" / "main" / "res" / "xml"
    xml_dir.mkdir(parents=True, exist_ok=True)
    file_paths = xml_dir / "file_paths.xml"
    content = '''<?xml version="1.0" encoding="utf-8"?>
<paths>
    <files-path name="updates" path="updates/" />
</paths>
'''
    file_paths.write_text(content, encoding="utf-8")
    print(f"[HOOK] Utworzono plik ścieżek dla FileProvider: {file_paths}")


def _copy_banner(dist_dir):
    banner_src = Path(__file__).resolve().parent / "banner.png"
    if banner_src.exists():
        for bucket in ("drawable", "drawable-xhdpi", "drawable-nodpi"):
            drawable_dir = dist_dir / "src" / "main" / "res" / bucket
            drawable_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(banner_src, drawable_dir / "banner.png")
        print("[HOOK] Skopiowano baner do drawable / drawable-xhdpi / drawable-nodpi")


def _patch_python_activity(dist_dir):
    pa = dist_dir / "src" / "main" / "java" / "org" / "kivy" / "android" / "PythonActivity.java"
    if not pa.exists():
        print(f"[HOOK] UWAGA: nie znaleziono {pa}")
        return
    text = pa.read_text(encoding="utf-8")
    if "TV_KEY_FIELDS_V27_BEGIN" in text and "TV_DISPATCH_V27_BEGIN" in text:
        print("[HOOK] PythonActivity.java już ma obsługę pilota Android TV v2.7 (Long-OK)")
        return

    # Usuń poprzednią wersję patcha (v1.7-v2.5) jeśli istnieje w reużywanym dist
    if "TV_KEY_FIELDS_V17_BEGIN" in text:
        text = re.sub(
            r"\s*// TV_KEY_FIELDS_V17_BEGIN.*?// TV_KEY_FIELDS_V17_END\s*",
            "\n",
            text,
            count=1,
            flags=re.DOTALL,
        )
    if "TV_DISPATCH_V17_BEGIN" in text:
        text = re.sub(
            r"\s*// TV_DISPATCH_V17_BEGIN.*?// TV_DISPATCH_V17_END\s*",
            "\n",
            text,
            count=1,
            flags=re.DOTALL,
        )

    # Jeśli istniejący dist ma bardzo starą wersję patcha (v1.4-v1.6)
    if "pollTvKey()" in text:
        text = re.sub(
            r"\s*private static final java\.util\.concurrent\.ConcurrentLinkedQueue<Integer> tvKeyQueue =.*?default:\s*return false;\s*\}\s*\}\s*",
            "\n",
            text,
            count=1,
            flags=re.DOTALL,
        )
        text = re.sub(
            r"\s*int _tvKc = event\.getKeyCode\(\);\s*if \(isTvNavKey\(_tvKc\)\) \{.*?return true;\s*\}\s*",
            "\n",
            text,
            count=1,
            flags=re.DOTALL,
        )

    if re.search(r"public\s+boolean\s+dispatchKeyEvent\s*\([^)]*\)\s*\{", text):
        text = re.sub(
            r"(public\s+class\s+PythonActivity\s+extends\s+\w+\s*\{)",
            r"\1" + TV_KEY_FIELDS,
            text,
            count=1,
        )
        text = re.sub(
            r"(public\s+boolean\s+dispatchKeyEvent\s*\([^)]*\)\s*\{)",
            r"\1" + TV_DISPATCH_BODY,
            text,
            count=1,
        )
    else:
        dispatch_method = (
            "\n    @Override\n"
            "    public boolean dispatchKeyEvent(android.view.KeyEvent event) {"
            + TV_DISPATCH_BODY
            + "        return super.dispatchKeyEvent(event);\n    }\n"
        )
        text = re.sub(
            r"(public\s+class\s+PythonActivity\s+extends\s+\w+\s*\{)",
            r"\1" + TV_KEY_FIELDS + dispatch_method,
            text,
            count=1,
        )

    if "TV_KEY_FIELDS_V27_BEGIN" not in text or "TV_DISPATCH_V27_BEGIN" not in text:
        raise RuntimeError(f"[HOOK] Nie udało się wstawić obsługi pilota Android TV v2.7 do {pa}")

    pa.write_text(text, encoding="utf-8")
    print(f"[HOOK] Dodano przechwytywanie pilota Android TV v2.7 (Long-OK) do: {pa}")


def _write_tv_vlc_controller(dist_dir):
    java_dir = dist_dir / "src" / "main" / "java" / "org" / "kivy" / "android"
    java_dir.mkdir(parents=True, exist_ok=True)
    target = java_dir / "TvVlcController.java"
    target.write_text(TV_VLC_CONTROLLER_JAVA, encoding="utf-8")
    print(f"[HOOK] Zapisano natywny odtwarzacz LibVLC v3.3 (Skórki + HUD + NFSv3 + AFR 50Hz + VOD/Nagrania + Deinterlace + Failover): {target}")


def _write_nfs_v3_classes(dist_dir):
    java_dir = dist_dir / "src" / "main" / "java" / "org" / "kivy" / "android"
    java_dir.mkdir(parents=True, exist_ok=True)
    for fname, content in (
        ("NfsV3Client.java", NFS_V3_CLIENT_JAVA),
        ("NfsDataSource.java", NFS_DATA_SOURCE_JAVA),
        ("NfsHttpBridge.java", NFS_HTTP_BRIDGE_JAVA),
    ):
        target = java_dir / fname
        target.write_text(content, encoding="utf-8")
    print(f"[HOOK] Zapisano natywny klient NFSv3 (NfsV3Client + NfsDataSource + NfsHttpBridge): {java_dir}")


def _write_tv_exo_controller(dist_dir):
    java_dir = dist_dir / "src" / "main" / "java" / "org" / "kivy" / "android"
    java_dir.mkdir(parents=True, exist_ok=True)
    target = java_dir / "TvExoController.java"
    target.write_text(TV_EXO_CONTROLLER_JAVA, encoding="utf-8")
    print(f"[HOOK] Zapisano natywny odtwarzacz AndroidX Media3 / ExoPlayer v3.3 (HW + Tunneled + NFSv3 + DV/HDR10 + Atmos + HUD): {target}")


def _slim_gradle(dist_dir):
    gradle_file = dist_dir / "build.gradle"
    if not gradle_file.exists():
        return
    g = gradle_file.read_text(encoding="utf-8")

    # Zapewnia compileSdk >= 34 także przy reużyciu istniejącego dist (zbudowanego wcześniej pod API 33)
    def _bump_compile_sdk(match):
        prefix, ver_str = match.group(1), match.group(2)
        ver = int(ver_str)
        return f"{prefix}{max(ver, 34)}"

    g = re.sub(
        r"(?m)^([ \t]*compileSdk(?:Version)?\s*(?:=\s*)?)(\d+)\b",
        _bump_compile_sdk,
        g,
    )

    if "allprojects" in g:
        ap_idx = g.index("allprojects")
        if "mavenCentral()" not in g[ap_idx:]:
            head, tail = g[:ap_idx], g[ap_idx:]
            if re.search(r"(?m)^([ \t]*)repositories\s*\{", tail):
                tail = re.sub(
                    r"(?m)^([ \t]*repositories\s*\{)",
                    r"\1\n        mavenCentral()",
                    tail,
                    count=1,
                )
            else:
                tail += "\nallprojects {\n    repositories {\n        mavenCentral()\n    }\n}\n"
            g = head + tail
    elif "mavenCentral()" not in g:
        if re.search(r"(?m)^([ \t]*)repositories\s*\{", g):
            g = re.sub(
                r"(?m)^([ \t]*repositories\s*\{)",
                r"\1\n        mavenCentral()",
                g,
            )
        else:
            g += "\nallprojects {\n    repositories {\n        google()\n        mavenCentral()\n    }\n}\n"

    if "abiFilters" not in g:
        g = re.sub(
            r"(?m)^([ \t]*)defaultConfig\s*\{",
            r"\1defaultConfig {\n\1    ndk {\n\1        abiFilters 'armeabi-v7a'\n\1    }",
            g,
            count=1,
        )

    if "useLegacyPackaging" not in g:
        g = re.sub(
            r"(?m)^android\s*\{",
            "android {\n    packaging {\n        jniLibs {\n            useLegacyPackaging = true\n        }\n    }",
            g,
            count=1,
        )

    if "compileOptions" not in g:
        g = re.sub(
            r"(?m)^android\s*\{",
            "android {\n    compileOptions {\n        coreLibraryDesugaringEnabled true\n        sourceCompatibility JavaVersion.VERSION_1_8\n        targetCompatibility JavaVersion.VERSION_1_8\n    }",
            g,
            count=1,
        )
    elif "coreLibraryDesugaringEnabled" not in g:
        g = re.sub(
            r"(?m)^([ \t]*compileOptions\s*\{)",
            r"\1\n        coreLibraryDesugaringEnabled true",
            g,
            count=1,
        )

    if "desugar_jdk_libs" not in g:
        g += "\ndependencies {\n    coreLibraryDesugaring 'com.android.tools:desugar_jdk_libs:2.0.4'\n}\n"

    gradle_file.write_text(g, encoding="utf-8")
    print(f"[HOOK] Zaktualizowano build.gradle (mavenCentral + desugaring + armeabi-v7a + kompresja .so + Java 1.8): {gradle_file}")


def before_apk_build(toolchain):
    dist_dir = Path(toolchain._dist.dist_dir)
    _create_file_paths(dist_dir)
    for rel in ("templates/AndroidManifest.tmpl.xml", "src/main/AndroidManifest.xml"):
        mf = dist_dir / rel
        if mf.exists():
            _patch_manifest(mf)
    _copy_banner(dist_dir)


def before_apk_assemble(toolchain):
    dist_dir = Path(toolchain._dist.dist_dir)
    _create_file_paths(dist_dir)
    mf = dist_dir / "src" / "main" / "AndroidManifest.xml"
    if mf.exists():
        _patch_manifest(mf)
    _copy_banner(dist_dir)
    _patch_python_activity(dist_dir)
    _write_nfs_v3_classes(dist_dir)
    _write_tv_vlc_controller(dist_dir)
    _write_tv_exo_controller(dist_dir)
    _slim_gradle(dist_dir)

    assets_dir = dist_dir / "src" / "main" / "assets"
    if assets_dir.exists():
        for item in assets_dir.glob("*arm64*"):
            if item.is_dir():
                shutil.rmtree(item)
            else:
                item.unlink()
            print(f"[HOOK] Usunięto zbędny pakiet 64-bit z assets: {item.name}")
