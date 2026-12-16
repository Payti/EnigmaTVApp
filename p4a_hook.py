import re
import shutil
from pathlib import Path


TV_KEY_FIELDS = """
    // TV_KEY_FIELDS_V34C_BEGIN
    public static final int TV_KEY_LONG_OK = 10023;
    public static final int TV_KEY_LONG_UP = 10019;
    public static final int TV_KEY_LONG_DOWN = 10020;
    private static final java.util.concurrent.ConcurrentLinkedQueue<Integer> tvKeyQueue =
            new java.util.concurrent.ConcurrentLinkedQueue<Integer>();
    private static volatile boolean tvKeyCaptureMode = false;
    private static volatile boolean tvTrackMenuBypass = false;
    private static volatile boolean tvLongOkEnabled = false;
    private static volatile boolean tvOkDownActive = false;
    private static volatile boolean tvOkLongFired = false;
    private static volatile int tvOkPendingKeyCode = android.view.KeyEvent.KEYCODE_DPAD_CENTER;
    private static volatile boolean tvLongUpEnabled = false;
    private static volatile boolean tvUpDownActive = false;
    private static volatile boolean tvUpLongFired = false;
    private static volatile boolean tvLongDownEnabled = false;
    private static volatile boolean tvDownDownActive = false;
    private static volatile boolean tvDownLongFired = false;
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
    private static final Runnable tvLongUpRunnable = new Runnable() {
        @Override
        public void run() {
            if (tvUpDownActive && !tvUpLongFired) {
                tvUpLongFired = true;
                tvUpDownActive = false;
                tvKeyQueue.offer(TV_KEY_LONG_UP);
            }
        }
    };
    private static final Runnable tvLongDownRunnable = new Runnable() {
        @Override
        public void run() {
            if (tvDownDownActive && !tvDownLongFired) {
                tvDownLongFired = true;
                tvDownDownActive = false;
                tvKeyQueue.offer(TV_KEY_LONG_DOWN);
            }
        }
    };
    private static final java.util.Set<Integer> customTvKeys =
            java.util.Collections.newSetFromMap(new java.util.concurrent.ConcurrentHashMap<Integer, Boolean>());

    public static int pollTvKey() {
        Integer v = tvKeyQueue.poll();
        return v == null ? -1 : v.intValue();
    }

    private static void resetAllLongPressStates() {
        tvOkDownActive = false;
        tvOkLongFired = false;
        tvUpDownActive = false;
        tvUpLongFired = false;
        tvDownDownActive = false;
        tvDownLongFired = false;
        tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
        tvLongOkHandler.removeCallbacks(tvLongUpRunnable);
        tvLongOkHandler.removeCallbacks(tvLongDownRunnable);
    }

    private static boolean isAnyTrackMenuOpen() {
        try {
            if (TvVlcController.isTrackMenuOpen()) return true;
        } catch (Throwable ignored) {
        }
        try {
            if (TvExoController.isTrackMenuOpen()) return true;
        } catch (Throwable ignored) {
        }
        return false;
    }

    public static void setTvTrackMenuBypass(boolean open) {
        tvTrackMenuBypass = open;
        if (open) {
            tvOkDownActive = false;
            tvUpDownActive = false;
            tvDownDownActive = false;
            tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
            tvLongOkHandler.removeCallbacks(tvLongUpRunnable);
            tvLongOkHandler.removeCallbacks(tvLongDownRunnable);
        } else {
            tvOkLongFired = false;
            tvUpLongFired = false;
            tvDownLongFired = false;
        }
    }

    public static void setTvKeyCaptureMode(boolean enabled) {
        tvKeyCaptureMode = enabled;
        if (enabled) {
            resetAllLongPressStates();
        }
    }

    public static void setTvLongOkEnabled(boolean enabled) {
        tvLongOkEnabled = enabled;
        tvTrackMenuBypass = false;
        tvOkDownActive = false;
        tvOkLongFired = false;
        tvLongOkHandler.removeCallbacks(tvLongOkRunnable);
        android.util.Log.i("TvKeyDispatch", "setTvLongOkEnabled=" + enabled);
    }

    public static void setTvLongUpEnabled(boolean enabled) {
        tvLongUpEnabled = enabled;
        tvTrackMenuBypass = false;
        tvUpDownActive = false;
        tvUpLongFired = false;
        tvLongOkHandler.removeCallbacks(tvLongUpRunnable);
        android.util.Log.i("TvKeyDispatch", "setTvLongUpEnabled=" + enabled);
    }

    public static void setTvLongDownEnabled(boolean enabled) {
        tvLongDownEnabled = enabled;
        tvTrackMenuBypass = false;
        tvDownDownActive = false;
        tvDownLongFired = false;
        tvLongOkHandler.removeCallbacks(tvLongDownRunnable);
        android.util.Log.i("TvKeyDispatch", "setTvLongDownEnabled=" + enabled);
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
    // TV_KEY_FIELDS_V34C_END
"""

TV_DISPATCH_BODY = """
        // TV_DISPATCH_V34C_BEGIN
        int _tvKc = event.getKeyCode();
        if (tvKeyCaptureMode && !isSystemReservedKey(_tvKc)) {
            if (event.getAction() == android.view.KeyEvent.ACTION_DOWN && event.getRepeatCount() == 0) {
                tvKeyQueue.offer(_tvKc);
            }
            return true;
        }
        boolean _trackOpen = isAnyTrackMenuOpen();
        if (_trackOpen) {
            int _act = event.getAction();
            if (tvOkLongFired && isOkKeyCode(_tvKc)) {
                if (_act == android.view.KeyEvent.ACTION_UP) {
                    tvOkLongFired = false;
                    tvOkDownActive = false;
                }
                return true;
            }
            if (tvUpLongFired && _tvKc == android.view.KeyEvent.KEYCODE_DPAD_UP) {
                if (_act == android.view.KeyEvent.ACTION_UP) {
                    tvUpLongFired = false;
                    tvUpDownActive = false;
                }
                return true;
            }
            if (tvDownLongFired && _tvKc == android.view.KeyEvent.KEYCODE_DPAD_DOWN) {
                if (_act == android.view.KeyEvent.ACTION_UP) {
                    tvDownLongFired = false;
                    tvDownDownActive = false;
                }
                return true;
            }
        }
        if (!_trackOpen && tvLongOkEnabled && isOkKeyCode(_tvKc)) {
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
        if (!_trackOpen && tvLongUpEnabled && _tvKc == android.view.KeyEvent.KEYCODE_DPAD_UP) {
            int _act = event.getAction();
            if (_act == android.view.KeyEvent.ACTION_DOWN) {
                if (event.getRepeatCount() == 0) {
                    tvUpDownActive = true;
                    tvUpLongFired = false;
                    tvLongOkHandler.removeCallbacks(tvLongUpRunnable);
                    tvLongOkHandler.postDelayed(tvLongUpRunnable, 550L);
                }
            } else if (_act == android.view.KeyEvent.ACTION_UP) {
                tvLongOkHandler.removeCallbacks(tvLongUpRunnable);
                if (tvUpDownActive && !tvUpLongFired) {
                    tvUpDownActive = false;
                    tvKeyQueue.offer(android.view.KeyEvent.KEYCODE_DPAD_UP);
                } else {
                    tvUpDownActive = false;
                    tvUpLongFired = false;
                }
            }
            return true;
        }
        if (!_trackOpen && tvLongDownEnabled && _tvKc == android.view.KeyEvent.KEYCODE_DPAD_DOWN) {
            int _act = event.getAction();
            if (_act == android.view.KeyEvent.ACTION_DOWN) {
                if (event.getRepeatCount() == 0) {
                    tvDownDownActive = true;
                    tvDownLongFired = false;
                    tvLongOkHandler.removeCallbacks(tvLongDownRunnable);
                    tvLongOkHandler.postDelayed(tvLongDownRunnable, 550L);
                }
            } else if (_act == android.view.KeyEvent.ACTION_UP) {
                tvLongOkHandler.removeCallbacks(tvLongDownRunnable);
                if (tvDownDownActive && !tvDownLongFired) {
                    tvDownDownActive = false;
                    tvKeyQueue.offer(android.view.KeyEvent.KEYCODE_DPAD_DOWN);
                } else {
                    tvDownDownActive = false;
                    tvDownLongFired = false;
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
        // TV_DISPATCH_V34C_END
"""

TV_VLC_CONTROLLER_JAVA = r"""package org.kivy.android;

import android.app.Activity;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.content.IntentFilter;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.Path;
import android.graphics.PixelFormat;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.media.AudioAttributes;
import android.media.AudioDeviceInfo;
import android.media.AudioFormat;
import android.media.AudioManager;
import android.media.AudioTrack;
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

import org.json.JSONArray;
import org.json.JSONObject;

import org.videolan.libvlc.LibVLC;
import org.videolan.libvlc.Media;
import org.videolan.libvlc.MediaPlayer;
import org.videolan.libvlc.interfaces.IMedia;
import org.videolan.libvlc.interfaces.IVLCVout;

import androidx.media3.common.C;
import androidx.media3.common.ColorInfo;
import androidx.media3.common.DataReader;
import androidx.media3.common.Format;
import androidx.media3.common.util.ParsableByteArray;
import androidx.media3.datasource.DataSource;
import androidx.media3.datasource.DataSpec;
import androidx.media3.datasource.DefaultHttpDataSource;
import androidx.media3.extractor.DefaultExtractorInput;
import androidx.media3.extractor.DefaultExtractorsFactory;
import androidx.media3.extractor.Extractor;
import androidx.media3.extractor.ExtractorInput;
import androidx.media3.extractor.ExtractorOutput;
import androidx.media3.extractor.PositionHolder;
import androidx.media3.extractor.SeekMap;
import androidx.media3.extractor.TrackOutput;

import java.io.EOFException;
import java.io.File;
import java.io.IOException;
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
import java.util.TreeSet;
import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;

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

    private static class ProbedTrack {
        final int type;
        volatile String label = "";
        volatile String language = "";
        volatile String codec = "";
        volatile int channels = 0;
        volatile int bitrate = 0;
        volatile boolean isAtmos = false;

        ProbedTrack(int type) {
            this.type = type;
        }
    }

    private static LibVLC libVlc;
    private static MediaPlayer mediaPlayer;
    private static FrameLayout videoContainer;
    private static SurfaceView videoView;
    private static SurfaceView subtitlesView;
    private static volatile int boxW = 0;
    private static volatile int boxH = 0;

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
    private static volatile String audioOutputMode = "auto";      // "auto" (ARC: AC3/E-AC3/DTS) | "hd" (eARC: +DTS-HD/TrueHD) | "pcm"
    private static volatile String currentStreamAudioMode = "";
    private static volatile int pendingRestoreAudioTrack = -2;
    private static volatile int pendingRestoreSubTrack = -2;
    private static volatile List<ProbedTrack> probedAudioTracks = Collections.emptyList();
    private static volatile List<ProbedTrack> probedSubTracks = Collections.emptyList();
    private static volatile String probedVideoHdrTag = "";
    private static volatile double probedVideoFps = 0.0;
    private static volatile boolean vodProbeCompleted = false;
    private static volatile DataSource activeProbeDataSource = null;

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
    private static volatile String sniffedHdrTag = "";
    private static volatile String sniffedAtmosTag = "";
    private static volatile boolean sniffedBt2020 = false;
    private static volatile boolean sniffedSdrConfirmed = false;
    private static volatile boolean currentStreamHasDv = false;
    private static volatile boolean currentStreamHasHdr10Plus = false;
    private static volatile int currentStreamDvProfile = -1;
    private static volatile String streamPmtInfo = "";
    private static volatile boolean displayHdrCapsKnown = false;
    private static volatile boolean displaySupportsDv = false;
    private static volatile boolean displaySupportsHlg = false;
    private static volatile boolean displaySupportsHdr10 = false;
    private static volatile boolean displaySupportsHdr10Plus = false;
    private static volatile String lastDisplayHdrCapsSig = "";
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
    private static volatile boolean hdmiPlugReceiverRegistered = false;
    private static volatile boolean hdmiAudioPlugged = true;
    private static volatile int[] lastPlugEncodings = null;
    private static volatile boolean afrWaitingForHdmi = false;
    private static volatile boolean afrSawHdmiUnplug = false;
    private static volatile int afrPendingGen = 0;
    private static volatile String afrPendingUrl = "";
    private static volatile boolean afrPendingDeint = false;
    private static volatile long afrPendingResumeMs = 0L;
    private static volatile boolean forceReopenOnce = false;
    private static volatile CountDownLatch activeCleanupLatch = null;

    private static final View.OnLayoutChangeListener videoLayoutChangeListener =
            new View.OnLayoutChangeListener() {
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
            };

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

    private static final Runnable afrResumeRunnable = new Runnable() {
        @Override
        public void run() {
            if (!afrWaitingForHdmi) {
                return;
            }
            afrWaitingForHdmi = false;
            afrSawHdmiUnplug = false;
            if (afrPendingGen != playbackGen || !active
                    || afrPendingUrl == null || afrPendingUrl.isEmpty()) {
                return;
            }
            final String resumeUrl = afrPendingUrl;
            final boolean resumeDeint = afrPendingDeint;
            final long resumePos = afrPendingResumeMs;
            afrPendingUrl = "";
            afrPendingResumeMs = 0L;
            if (vodMode && resumePos >= 1000L) {
                pendingSeekMs = resumePos;
            }
            forceReopenOnce = true;
            Log.i(TAG, "Safe AFR HDMI settled -> resuming playback (vodSeekMs=" + pendingSeekMs + ")");
            playWithOptions(resumeUrl, 0.0, 0.0, 1.0, 1.0, true, resumeDeint);
        }
    };

    private static final BroadcastReceiver hdmiPlugReceiver = new BroadcastReceiver() {
        @Override
        public void onReceive(Context context, Intent intent) {
            if (intent == null || !AudioManager.ACTION_HDMI_AUDIO_PLUG.equals(intent.getAction())) {
                return;
            }
            int st = intent.getIntExtra(AudioManager.EXTRA_AUDIO_PLUG_STATE, -1);
            int[] encs = intent.getIntArrayExtra(AudioManager.EXTRA_ENCODINGS);
            if (st == 0) {
                hdmiAudioPlugged = false;
                if (afrWaitingForHdmi) {
                    afrSawHdmiUnplug = true;
                    // Wydłuż timeout bezpieczeństwa, żeby nie wznowić w trakcie luki bez HDMI
                    uiHandler.removeCallbacks(afrResumeRunnable);
                    uiHandler.postDelayed(afrResumeRunnable, 2200L);
                }
                Log.i(TAG, "HDMI audio plug -> UNPLUGGED (afrWait=" + afrWaitingForHdmi + ")");
            } else if (st == 1) {
                hdmiAudioPlugged = true;
                if (encs != null && encs.length > 0) {
                    lastPlugEncodings = encs;
                }
                Log.i(TAG, "HDMI audio plug -> PLUGGED encs=" + Arrays.toString(encs)
                        + " (afrWait=" + afrWaitingForHdmi + ", sawUnplug=" + afrSawHdmiUnplug + ")");
                if (afrWaitingForHdmi && afrSawHdmiUnplug) {
                    uiHandler.removeCallbacks(afrResumeRunnable);
                    // 450 ms marginesu po podpięciu HDMI na zakończenie sondowania EDID przez AudioPolicyManager
                    uiHandler.postDelayed(afrResumeRunnable, 450L);
                }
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
                                if (active) {
                                    updateVideoSurfaceLayoutUi();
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
                                if (gen != playbackGen || !active || afrWaitingForHdmi) {
                                    return;
                                }
                                if (pendingSeekMs > 0L && mediaPlayer != null) {
                                    final long targetMs = pendingSeekMs;
                                    pendingSeekMs = -1L;
                                    try {
                                        mediaPlayer.setTime(targetMs);
                                        lastPosMs = targetMs;
                                    } catch (Throwable ignored) {
                                    }
                                }
                                if (mediaPlayer != null && pendingRestoreAudioTrack != -2) {
                                    try {
                                        int wantAud = pendingRestoreAudioTrack;
                                        int curA = mediaPlayer.getAudioTrack();
                                        if (curA == wantAud) {
                                            pendingRestoreAudioTrack = -2;
                                        } else if (wantAud == -1) {
                                            mediaPlayer.setAudioTrack(-1);
                                            pendingRestoreAudioTrack = -2;
                                        } else {
                                            MediaPlayer.TrackDescription[] aList = mediaPlayer.getAudioTracks();
                                            if (aList != null) {
                                                for (MediaPlayer.TrackDescription td : aList) {
                                                    if (td != null && td.id == wantAud) {
                                                        mediaPlayer.setAudioTrack(wantAud);
                                                        pendingRestoreAudioTrack = -2;
                                                        break;
                                                    }
                                                }
                                            }
                                        }
                                    } catch (Throwable ignored) {
                                    }
                                }
                                if (mediaPlayer != null && pendingRestoreSubTrack != -2) {
                                    try {
                                        int wantSub = pendingRestoreSubTrack;
                                        int curS = mediaPlayer.getSpuTrack();
                                        if (curS == wantSub) {
                                            pendingRestoreSubTrack = -2;
                                        } else if (wantSub == -1) {
                                            mediaPlayer.setSpuTrack(-1);
                                            pendingRestoreSubTrack = -2;
                                        } else {
                                            MediaPlayer.TrackDescription[] sList = mediaPlayer.getSpuTracks();
                                            if (sList != null) {
                                                for (MediaPlayer.TrackDescription td : sList) {
                                                    if (td != null && td.id == wantSub) {
                                                        mediaPlayer.setSpuTrack(wantSub);
                                                        pendingRestoreSubTrack = -2;
                                                        break;
                                                    }
                                                }
                                            }
                                        }
                                    } catch (Throwable ignored) {
                                    }
                                }
                                if (active && inFullscreen) {
                                    applyRefreshRateSyncUi(getActivity());
                                    if (afrWaitingForHdmi) {
                                        return;
                                    }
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
        return streamPmtInfo == null ? "" : streamPmtInfo;
    }

    public static boolean isActive() {
        return active;
    }

    public static boolean isTrackMenuOpen() {
        return trackMenuOpen;
    }

    private static void setTrackMenuOpenState(boolean open) {
        trackMenuOpen = open;
        try {
            PythonActivity.setTvTrackMenuBypass(open);
        } catch (Throwable ignored) {
        }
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

    public static void setAudioOutputMode(final String mode) {
        if ("pcm".equalsIgnoreCase(mode)) {
            audioOutputMode = "pcm";
        } else if ("hd".equalsIgnoreCase(mode)) {
            audioOutputMode = "hd";
        } else {
            audioOutputMode = "auto";
        }
        Log.i(TAG, "setAudioOutputMode: " + audioOutputMode);
    }

    public static String getAudioOutputMode() {
        return audioOutputMode;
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
                    boolean isStd = Math.abs(snapped - 23.976) < 0.01
                            || Math.abs(snapped - 24.0) < 0.01
                            || Math.abs(snapped - 25.0) < 0.01
                            || Math.abs(snapped - 29.97) < 0.01
                            || Math.abs(snapped - 30.0) < 0.01
                            || Math.abs(snapped - 50.0) < 0.01
                            || Math.abs(snapped - 59.94) < 0.01
                            || Math.abs(snapped - 60.0) < 0.01;
                    if (snapped > 1.0 && (isStd || vlcFpsRingCount >= 3)) {
                        measuredVideoFps = snapped;
                    }
                }
            }
        }
    }

    private static double getDetectedVideoFps() {
        if (lastVideoFps > 1.0 && lastVideoFps < 240.0) return lastVideoFps;
        if (probedVideoFps > 1.0 && probedVideoFps < 240.0) return probedVideoFps;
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
        String audOutTag = "pcm".equals(audioOutputMode) ? "PCM" : ("hd".equals(audioOutputMode) ? "PASSTHROUGH HD" : "PASSTHROUGH ARC");
        sb.append(" • ").append(decMode).append(" • ").append(audOutTag);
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
        final float contentFps = isConvertingTo50p() ? 50.0f : (float) getDetectedVideoFps();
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

        // [1] Przełączenie trybu wyświetlania HDMI (Display.Mode) z ochroną przed resetem HDMI AudioTrack w LibVLC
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
                            final int bestId = best.getModeId();
                            final float bestHz = best.getRefreshRate();
                            final int bestW = best.getPhysicalWidth();
                            final int bestH = best.getPhysicalHeight();
                            if (bestId != appliedDisplayModeId && bestId != cur.getModeId()) {
                                if (active && inFullscreen && mediaPlayer != null
                                        && currentUrl != null && !currentUrl.isEmpty() && !afrWaitingForHdmi) {
                                    // Bezpieczny AFR: zamknij AudioTrack/MediaPlayer ZANIM zmiana Hz zresetuje łącze HDMI
                                    // (eliminuje SIGABRT w libvlc.so: AudioTrack.write on null object)
                                    final String recUrl = currentUrl;
                                    final boolean savedDeint = streamDeintPipeline;
                                    long rMs = 0L;
                                    if (vodMode) {
                                        try {
                                            long t = mediaPlayer.getTime();
                                            if (t > 0L) rMs = t;
                                        } catch (Throwable ignored) {
                                        }
                                        if (rMs <= 0L && pendingSeekMs > 0L) {
                                            rMs = pendingSeekMs;
                                        }
                                    }
                                    final int afrGen = ++playbackGen;
                                    final String hzText = (Math.abs(bestHz - Math.rint(bestHz)) < 0.08f)
                                            ? (Math.round(bestHz) + " Hz")
                                            : String.format(Locale.US, "%.2f Hz", bestHz);
                                    playbackState = 1;
                                    lastStatus = "VLC: AFR " + hzText + "...";
                                    afrPendingGen = afrGen;
                                    afrPendingUrl = recUrl;
                                    afrPendingDeint = savedDeint;
                                    afrPendingResumeMs = rMs;
                                    afrWaitingForHdmi = true;
                                    afrSawHdmiUnplug = false;
                                    appliedDisplayModeId = bestId;
                                    currentDisplayHz = bestHz;
                                    appliedSurfaceFrameRate = 0f;
                                    uiHandler.removeCallbacks(afrResumeRunnable);
                                    uiHandler.removeCallbacks(vlcBitratePollRunnable);
                                    showTopPillUi("AFR: przełączam HDMI na " + hzText + "...", 2400);

                                    final CountDownLatch stopLatch = detachAndStopPlayerAsyncUi(recUrl.startsWith("e2nfs://") || (!vodMode && isDirectEnigmaDvbUrl(recUrl)));
                                    Thread afrThread = new Thread(new Runnable() {
                                        @Override
                                        public void run() {
                                            try {
                                                stopLatch.await(900L, TimeUnit.MILLISECONDS);
                                            } catch (Throwable ignored) {
                                            }
                                            uiHandler.post(new Runnable() {
                                                @Override
                                                public void run() {
                                                    if (afrGen != playbackGen || !active || !afrWaitingForHdmi) {
                                                        return;
                                                    }
                                                    Activity actNow = getActivity();
                                                    if (actNow != null) {
                                                        try {
                                                            Window win = actNow.getWindow();
                                                            if (win != null) {
                                                                WindowManager.LayoutParams wlp = win.getAttributes();
                                                                wlp.preferredDisplayModeId = bestId;
                                                                win.setAttributes(wlp);
                                                                Log.i(TAG, "Safe AFR DisplayMode -> id=" + bestId + " "
                                                                        + bestW + "x" + bestH + " @" + bestHz
                                                                        + "Hz (src=" + contentFps + "fps)");
                                                            }
                                                        } catch (Throwable t) {
                                                            Log.w(TAG, "Safe AFR setAttributes failed", t);
                                                        }
                                                    }
                                                    uiHandler.removeCallbacks(afrResumeRunnable);
                                                    uiHandler.postDelayed(afrResumeRunnable, 2200L);
                                                }
                                            });
                                        }
                                    }, "VlcSafeAfr");
                                    afrThread.setDaemon(true);
                                    afrThread.start();
                                    return;
                                }
                                Window win = activity.getWindow();
                                if (win != null) {
                                    WindowManager.LayoutParams wlp = win.getAttributes();
                                    wlp.preferredDisplayModeId = bestId;
                                    win.setAttributes(wlp);
                                    appliedDisplayModeId = bestId;
                                    currentDisplayHz = bestHz;
                                    Log.i(TAG, "DisplayMode -> id=" + bestId + " "
                                            + bestW + "x" + bestH
                                            + " @" + bestHz + "Hz (src=" + contentFps + "fps)");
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
                double snappedSfr = "force_50hz".equals(afrMode) ? 50.0 : snapStandardFps(contentFps);
                boolean trustedFps = "force_50hz".equals(afrMode)
                        || (lastVideoFps > 1.0)
                        || (probedVideoFps > 1.0)
                        || Math.abs(snappedSfr - 23.976) < 0.01
                        || Math.abs(snappedSfr - 24.0) < 0.01
                        || Math.abs(snappedSfr - 25.0) < 0.01
                        || Math.abs(snappedSfr - 29.97) < 0.01
                        || Math.abs(snappedSfr - 30.0) < 0.01
                        || Math.abs(snappedSfr - 50.0) < 0.01
                        || Math.abs(snappedSfr - 59.94) < 0.01
                        || Math.abs(snappedSfr - 60.0) < 0.01;
                float sfrVal = (float) snappedSfr;
                if (trustedFps && surf != null && surf.isValid() && sfrVal > 1.0f && Math.abs(sfrVal - appliedSurfaceFrameRate) > 0.2f) {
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

    private static void ensureHdmiPlugReceiverUi(Activity activity) {
        if (hdmiPlugReceiverRegistered || activity == null) {
            return;
        }
        try {
            Context appCtx = activity.getApplicationContext();
            IntentFilter f = new IntentFilter(AudioManager.ACTION_HDMI_AUDIO_PLUG);
            Intent sticky;
            if (Build.VERSION.SDK_INT >= 33) {
                sticky = appCtx.registerReceiver(hdmiPlugReceiver, f, Context.RECEIVER_EXPORTED);
            } else {
                sticky = appCtx.registerReceiver(hdmiPlugReceiver, f);
            }
            hdmiPlugReceiverRegistered = true;
            if (sticky != null) {
                int st = sticky.getIntExtra(AudioManager.EXTRA_AUDIO_PLUG_STATE, 1);
                hdmiAudioPlugged = (st != 0);
                int[] encs = sticky.getIntArrayExtra(AudioManager.EXTRA_ENCODINGS);
                if (encs != null && encs.length > 0) {
                    lastPlugEncodings = encs;
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "ensureHdmiPlugReceiverUi failed", t);
        }
    }

    private static boolean isAllowedPassthroughEncoding(int enc, boolean allowHdBitstream) {
        // Formaty HDMI/ARC bez HBR 192kHz (przepuszczane tylko jeśli faktycznie są w EDID odbiornika):
        // AC3(5), E-AC3(6), DTS Core(7), AAC_LC(10), AAC_HE_V1(11), AAC_HE_V2(12), AAC_ELD(15),
        // AAC_XHE(16), AC4(17), E-AC3-JOC/Atmos(18), OPUS(20), MPEG-H 3D(23..26), DRA(28), AC4_L4(32)
        if (enc == 5 || enc == 6 || enc == 7 || enc == 18
                || enc == 10 || enc == 11 || enc == 12 || enc == 15 || enc == 16
                || enc == 17 || enc == 32
                || enc == 20 || (enc >= 23 && enc <= 26) || enc == 28) {
            return true;
        }
        // Formaty HBR 192 kHz wymagające eARC lub bezpośredniego HDMI do amplitunera:
        // DTS-HD(8), TrueHD(14), DTS-UHD P1(27), DTS-HD MA(29), DTS-UHD P2(30)
        // W trybie "auto" (ARC) pomijamy je — LibVLC wysyła wtedy DTS Core 5.1 48kHz ze ścieżki DTS-HD MA!
        return allowHdBitstream && (enc == 8 || enc == 14 || enc == 27 || enc == 29 || enc == 30);
    }

    private static boolean probeDirectPlaybackEncodingApi29(int enc, AudioAttributes attrs) {
        if (Build.VERSION.SDK_INT < 29) {
            return false;
        }
        int[] masks = (enc == 8 || enc == 14 || enc == 27 || enc == 29 || enc == 30)
                ? new int[]{AudioFormat.CHANNEL_OUT_7POINT1_SURROUND, AudioFormat.CHANNEL_OUT_5POINT1, AudioFormat.CHANNEL_OUT_STEREO}
                : new int[]{AudioFormat.CHANNEL_OUT_5POINT1, AudioFormat.CHANNEL_OUT_STEREO};
        for (int mask : masks) {
            try {
                AudioFormat af = new AudioFormat.Builder()
                        .setEncoding(enc)
                        .setSampleRate(48000)
                        .setChannelMask(mask)
                        .build();
                if (AudioTrack.isDirectPlaybackSupported(af, attrs)) {
                    return true;
                }
            } catch (Throwable ignored) {
            }
        }
        return false;
    }

    private static int[] detectHdmiPassthroughEncodings(Activity activity, boolean allowHdBitstream) {
        List<Integer> rawAll = new ArrayList<Integer>();
        List<Integer> directHits = new ArrayList<Integer>();
        Set<Integer> filtered = new HashSet<Integer>();
        StringBuilder devLog = new StringBuilder();
        String probeSource = "edid";

        // [Tier 1a] Cyfrowe wyjścia zewnętrzne AudioDeviceInfo (HDMI / ARC / eARC / SPDIF / BUS / AUX)
        AudioDeviceInfo[] outs = null;
        try {
            if (activity != null && Build.VERSION.SDK_INT >= 23) {
                AudioManager am = (AudioManager) activity.getSystemService(Context.AUDIO_SERVICE);
                if (am != null) {
                    outs = am.getDevices(AudioManager.GET_DEVICES_OUTPUTS);
                    if (outs != null) {
                        for (AudioDeviceInfo dev : outs) {
                            if (dev == null) continue;
                            int t = dev.getType();
                            int[] encs = dev.getEncodings();
                            if (devLog.length() > 0) devLog.append(", ");
                            devLog.append("t").append(t).append("=").append(Arrays.toString(encs));
                            // TYPE_HDMI=9, TYPE_HDMI_ARC=10, TYPE_HDMI_EARC=29, TYPE_LINE_DIGITAL=5, TYPE_AUX_LINE=19, TYPE_BUS=21
                            if (t == AudioDeviceInfo.TYPE_HDMI
                                    || t == AudioDeviceInfo.TYPE_HDMI_ARC
                                    || t == 29
                                    || t == AudioDeviceInfo.TYPE_LINE_DIGITAL
                                    || t == AudioDeviceInfo.TYPE_AUX_LINE
                                    || t == 21) {
                                if (encs != null) {
                                    for (int e : encs) {
                                        rawAll.add(e);
                                        if (isAllowedPassthroughEncoding(e, allowHdBitstream)) {
                                            filtered.add(e);
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "AudioManager.getDevices EDID probe failed", t);
        }

        // Czy znaleziono dedykowane wyjście zewnętrzne HDMI/ARC/SPDIF (np. NVIDIA Shield TV)?
        boolean foundExternalDigital = !filtered.isEmpty();

        // [Tier 1b] Na telewizorach Android TV (np. Philips/MediaTek) wyjście TV/ARC raportuje się pod TYPE_BUILTIN_SPEAKER (t2)
        if (!foundExternalDigital && outs != null) {
            for (AudioDeviceInfo dev : outs) {
                if (dev == null) continue;
                int[] encs = dev.getEncodings();
                if (encs != null) {
                    for (int e : encs) {
                        if (isAllowedPassthroughEncoding(e, allowHdBitstream)) {
                            rawAll.add(e);
                            filtered.add(e);
                            probeSource = "dev_all";
                        }
                    }
                }
            }
        }

        // [Tier 2] Android 10+ (API 29+): AudioTrack.isDirectPlaybackSupported — identycznie jak ExoPlayer/Media3!
        // Gdy brak zewnętrznego wyjścia HDMI-OUT (telewizory Android TV jak Philips OLED), ZAWSZE dopisujemy wyniki
        // sondy HAL do Tier 1b, bo t2=[5, 6, 18] pomija DTS (7), który HAL obsługuje jako Direct (0xb000000)!
        if (!foundExternalDigital && Build.VERSION.SDK_INT >= 29) {
            try {
                AudioAttributes attrs = new AudioAttributes.Builder()
                        .setUsage(AudioAttributes.USAGE_MEDIA)
                        .setContentType(AudioAttributes.CONTENT_TYPE_UNKNOWN)
                        .build();
                int[] candidates = new int[]{
                        5, 6, 7, 18, 8, 14, 17, 10, 11, 12, 15, 16, 20, 23, 24, 25, 26, 27, 28, 29, 30, 32
                };
                boolean anyDirect = false;
                for (int enc : candidates) {
                    if (!isAllowedPassthroughEncoding(enc, allowHdBitstream)) {
                        continue;
                    }
                    if (probeDirectPlaybackEncodingApi29(enc, attrs)) {
                        directHits.add(enc);
                        filtered.add(enc);
                        anyDirect = true;
                    }
                }
                if (anyDirect) {
                    probeSource = "dev_all".equals(probeSource) ? "dev_all+direct_api29" : "direct_api29";
                }
            } catch (Throwable t) {
                Log.w(TAG, "AudioTrack.isDirectPlaybackSupported probe failed", t);
            }
        }

        // [Tier 3] Sticky ACTION_HDMI_AUDIO_PLUG broadcast (fallback dla starszych boxów API < 29)
        if (filtered.isEmpty()) {
            int[] plugEncs = lastPlugEncodings;
            if ((plugEncs == null || plugEncs.length == 0) && activity != null) {
                try {
                    Intent sticky = activity.getApplicationContext().registerReceiver(
                            null, new IntentFilter(AudioManager.ACTION_HDMI_AUDIO_PLUG));
                    if (sticky != null && sticky.getIntExtra(AudioManager.EXTRA_AUDIO_PLUG_STATE, 0) == 1) {
                        plugEncs = sticky.getIntArrayExtra(AudioManager.EXTRA_ENCODINGS);
                        if (plugEncs != null && plugEncs.length > 0) {
                            lastPlugEncodings = plugEncs;
                        }
                    }
                } catch (Throwable ignored) {
                }
            }
            if (plugEncs != null) {
                for (int e : plugEncs) {
                    rawAll.add(e);
                    if (isAllowedPassthroughEncoding(e, allowHdBitstream)) {
                        filtered.add(e);
                        probeSource = "hdmi_plug";
                    }
                }
            }
        }

        // [Tier 4] Bezpieczny fallback dla wbudowanych telewizorów Android TV (Leanback), gdy HAL ukrywa EDID/DirectProbe
        if (filtered.isEmpty() && activity != null) {
            boolean isTvDevice = false;
            try {
                isTvDevice = activity.getPackageManager().hasSystemFeature("android.software.leanback");
            } catch (Throwable ignored) {
            }
            if (isTvDevice) {
                filtered.add(5);  // AC-3
                filtered.add(6);  // E-AC3
                filtered.add(7);  // DTS Core
                filtered.add(18); // E-AC3-JOC / Atmos
                if (allowHdBitstream) {
                    filtered.add(8);  // DTS-HD
                    filtered.add(14); // TrueHD
                }
                probeSource = "tv_arc_fallback";
            }
        }

        if (filtered.contains(18)) {
            filtered.add(6);
        }
        int[] out = new int[filtered.size()];
        int idx = 0;
        for (int e : filtered) {
            out[idx++] = e;
        }
        Arrays.sort(out);
        Log.i(TAG, "HDMI EDID audio probe (hd=" + allowHdBitstream + ", src=" + probeSource
                + "): raw=" + rawAll + " direct=" + directHits
                + " devs=[" + devLog + "] -> passthrough=" + Arrays.toString(out));
        return out;
    }

    private static void applyAudioOutputModeUi(MediaPlayer mp) {
        if (mp == null) return;
        boolean wantDigital = !"pcm".equals(audioOutputMode);
        if (!wantDigital) {
            try {
                mp.setAudioDigitalOutputEnabled(false);
            } catch (Throwable ignored) {
            }
            try {
                mp.setAudioOutputDevice("pcm");
            } catch (Throwable ignored) {
            }
            Log.i(TAG, "LibVLC audio output -> PCM (SW decode) [android_audiotrack, device=pcm]");
            return;
        }

        boolean allowHd = "hd".equals(audioOutputMode);
        int[] edidEncs = detectHdmiPassthroughEncodings(getActivity(), allowHd);
        if (edidEncs.length == 0) {
            try {
                mp.setAudioDigitalOutputEnabled(false);
            } catch (Throwable ignored) {
            }
            try {
                mp.setAudioOutputDevice("pcm");
            } catch (Throwable ignored) {
            }
            Log.i(TAG, "LibVLC audio output -> AUTO (EDID brak kodeków passthrough -> PCM)");
            return;
        }

        boolean applied = false;
        try {
            Method mForce = mp.getClass().getMethod("forceAudioDigitalEncodings", int[].class);
            Object res = mForce.invoke(mp, (Object) edidEncs);
            applied = !(res instanceof Boolean) || ((Boolean) res).booleanValue();
            Log.i(TAG, "LibVLC audio output -> " + (allowHd ? "HD BITSTREAM" : "AUTO ARC")
                    + " (EDID forceAudioDigitalEncodings="
                    + Arrays.toString(edidEncs) + ", ok=" + applied + ")");
        } catch (Throwable t) {
            Log.w(TAG, "forceAudioDigitalEncodings unavailable, falling back to encoded:<mask>", t);
        }

        if (!applied) {
            long mask = 0L;
            for (int e : edidEncs) {
                if (e >= 0 && e < 62) {
                    mask |= (1L << e);
                }
            }
            try {
                mp.setAudioOutputDevice("encoded:" + mask);
                applied = true;
                Log.i(TAG, "LibVLC audio output -> AUTO (EDID device=encoded:" + mask + ")");
            } catch (Throwable t) {
                Log.w(TAG, "setAudioOutputDevice(encoded:" + mask + ") failed", t);
            }
        }

        if (!applied) {
            try {
                boolean ok = mp.setAudioDigitalOutputEnabled(true);
                Log.i(TAG, "LibVLC audio output -> AUTO fallback digital=true ok=" + ok);
            } catch (Throwable t) {
                Log.w(TAG, "setAudioDigitalOutputEnabled(true) fallback failed", t);
            }
        }
    }

    private static CountDownLatch detachAndStopPlayerAsyncUi(final boolean stopNfs) {
        return detachAndStopPlayerAsyncUi(stopNfs, null);
    }

    private static CountDownLatch detachAndStopPlayerAsyncUi(final boolean stopNfs, final LibVLC libToRelease) {
        final MediaPlayer oldMp = mediaPlayer;
        mediaPlayer = null;
        if (oldMp != null) {
            try {
                oldMp.setEventListener(null);
            } catch (Throwable ignored) {
            }
            try {
                IVLCVout vout = oldMp.getVLCVout();
                if (vout.areViewsAttached()) {
                    vout.detachViews();
                }
            } catch (Throwable ignored) {
            }
        }
        final CountDownLatch latch = new CountDownLatch(1);
        activeCleanupLatch = latch;
        if (oldMp == null && libToRelease == null && !stopNfs) {
            latch.countDown();
            return latch;
        }
        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (stopNfs) {
                        try {
                            NfsHttpBridge.stopActiveStreams();
                        } catch (Throwable ignored) {
                        }
                    }
                    if (oldMp != null) {
                        try {
                            oldMp.stop();
                        } catch (Throwable ignored) {
                        }
                        try {
                            oldMp.release();
                        } catch (Throwable ignored) {
                        }
                    }
                    if (libToRelease != null) {
                        try {
                            libToRelease.release();
                        } catch (Throwable ignored) {
                        }
                    }
                } finally {
                    latch.countDown();
                }
            }
        }, "VlcStopRelease");
        t.setDaemon(true);
        t.start();
        return latch;
    }

    private static void buildSurfacesInContainerUi(Activity activity) {
        if (activity == null || videoContainer == null) return;
        videoContainer.removeAllViews();

        videoView = new SurfaceView(activity);
        // Bezpośrednia warstwa HWC (SurfaceFlinger / VSync) dla android_display + HDR10, pod Infobarem/HUD
        videoView.setZOrderMediaOverlay(true);
        videoView.setKeepScreenOn(true);
        videoView.setVisibility(View.GONE);
        videoView.addOnLayoutChangeListener(videoLayoutChangeListener);
        FrameLayout.LayoutParams vlp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
        vlp.gravity = Gravity.CENTER;
        videoContainer.addView(videoView, vlp);

        // Druga warstwa dla napisów (TRANSLUCENT) — wymagana przez android_display, aby LibVLC
        // NIE spadał na gles2/SurfaceTexture i przekazywał 10-bitowe bufory PQ HDR10 prosto do hwcomposer
        subtitlesView = new SurfaceView(activity);
        subtitlesView.setZOrderMediaOverlay(true);
        subtitlesView.getHolder().setFormat(PixelFormat.TRANSLUCENT);
        subtitlesView.setVisibility(View.GONE);
        FrameLayout.LayoutParams slp = new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT);
        slp.gravity = Gravity.CENTER;
        videoContainer.addView(subtitlesView, slp);
    }

    private static int[] updateVideoSurfaceLayoutUi() {
        int sw = Math.max(2, boxW);
        int sh = Math.max(2, boxH);
        if (videoView == null || subtitlesView == null || boxW <= 1 || boxH <= 1) {
            return new int[]{sw, sh};
        }
        if (lastLayoutW > 0 && lastLayoutH > 0) {
            double dar = (double) lastLayoutW / (double) lastLayoutH;
            if (lastSarNum > 0 && lastSarDen > 0) {
                dar = dar * ((double) lastSarNum / (double) lastSarDen);
            }
            double boxAr = (double) boxW / (double) boxH;
            if (dar > 0.2 && dar < 5.0) {
                if (boxAr < dar) {
                    sh = Math.max(2, (int) Math.round(boxW / dar));
                } else {
                    sw = Math.max(2, (int) Math.round(boxH * dar));
                }
            }
        }
        FrameLayout.LayoutParams vlp = new FrameLayout.LayoutParams(sw, sh);
        vlp.gravity = Gravity.CENTER;
        videoView.setLayoutParams(vlp);
        FrameLayout.LayoutParams slp = new FrameLayout.LayoutParams(sw, sh);
        slp.gravity = Gravity.CENTER;
        subtitlesView.setLayoutParams(slp);
        if (mediaPlayer != null) {
            try {
                IVLCVout vout = mediaPlayer.getVLCVout();
                if (vout.areViewsAttached()) {
                    vout.setWindowSize(sw, sh);
                }
            } catch (Throwable ignored) {
            }
        }
        return new int[]{sw, sh};
    }

    private static void recreateVideoSurfaceViewUi(Activity activity) {
        if (activity == null || videoContainer == null) return;
        buildSurfacesInContainerUi(activity);
        Log.w(TAG, "Recreated fresh Video+Subtitles SurfaceViews after slow previous LibVLC stop");
    }

    private static void createFreshMediaPlayerUi(int gen) {
        if (libVlc != null) {
            mediaPlayer = new MediaPlayer(libVlc);
            applyAudioOutputModeUi(mediaPlayer);
            mediaPlayer.setEventListener(createEventListener(gen));
        }
    }

    private static void refreshDisplayHdrCapabilitiesUi(Activity activity) {
        if (activity == null || Build.VERSION.SDK_INT < 24) {
            return;
        }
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
                Display.HdrCapabilities caps = disp.getHdrCapabilities();
                int[] types = (caps != null) ? caps.getSupportedHdrTypes() : null;
                boolean dv = false, hdr10 = false, hlg = false, hdr10p = false;
                if (types != null) {
                    for (int t : types) {
                        if (t == 1) dv = true;
                        else if (t == 2) hdr10 = true;
                        else if (t == 3) hlg = true;
                        else if (t == 4) hdr10p = true;
                    }
                }
                displaySupportsDv = dv;
                displaySupportsHdr10 = hdr10;
                displaySupportsHlg = hlg;
                displaySupportsHdr10Plus = hdr10p;
                displayHdrCapsKnown = true;
                String sig = Arrays.toString(types);
                if (!sig.equals(lastDisplayHdrCapsSig)) {
                    lastDisplayHdrCapsSig = sig;
                    Log.i(TAG, "Display HDR capabilities: types=" + sig
                            + " (DV=" + dv + ", HDR10=" + hdr10 + ", HLG=" + hlg + ", HDR10+=" + hdr10p + ")");
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "refreshDisplayHdrCapabilitiesUi failed", t);
        }
    }

    private static void ensureInitUi(final Activity activity) {
        ensureHdmiPlugReceiverUi(activity);
        refreshDisplayHdrCapabilitiesUi(activity);
        if (libVlc != null && videoContainer != null && videoView != null && subtitlesView != null) {
            return;
        }
        ArrayList<String> opts = new ArrayList<String>();
        opts.add("--aout=android_audiotrack");
        opts.add("--ts-es-id-pid");
        opts.add("--network-caching=1200");
        opts.add("--live-caching=1200");
        opts.add("--http-reconnect");
        opts.add("--adaptive-logic=highest");

        libVlc = new LibVLC(activity, opts);

        final FrameLayout content = (FrameLayout) activity.findViewById(android.R.id.content);
        videoContainer = new FrameLayout(activity);
        videoContainer.setBackgroundColor(Color.BLACK);
        videoContainer.setVisibility(View.GONE);
        FrameLayout.LayoutParams lp = new FrameLayout.LayoutParams(2, 2);
        lp.gravity = Gravity.TOP | Gravity.LEFT;
        content.addView(videoContainer, lp);
        buildSurfacesInContainerUi(activity);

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
        if (c.equals("h264") || c.equals("avc1") || c.contains("h264") || c.contains("mpeg-4 avc") || c.contains("video/avc")) return "H.264";
        if (c.equals("hevc") || c.equals("h265") || c.equals("hvc1") || c.equals("hev1") || c.startsWith("dvhe") || c.startsWith("dvh1") || c.contains("dolby-vision") || c.contains("hevc") || c.contains("h.265") || c.contains("h265")) return "H.265/HEVC";
        if (c.equals("mpgv") || c.equals("mp2v") || c.equals("mpeg2") || c.contains("mpeg-1/2")) return "MPEG-2";
        if (c.equals("mp4v") || c.contains("xvid") || c.contains("divx")) return "MPEG-4";
        if (c.equals("av01") || c.contains("av1")) return "AV1";
        if (c.equals("vp90") || c.equals("vp9")) return "VP9";
        if (c.equals("vp80") || c.equals("vp8")) return "VP8";
        if (c.equals("wvc1") || c.equals("vc-1") || c.contains("vc1")) return "VC-1";
        if (c.equals("eac3") || c.equals("ec-3") || c.equals("ec+3") || c.contains("e-ac-3") || c.contains("eac3")) return "E-AC3";
        if (c.equals("a52") || c.equals("ac-3") || c.equals("ac3") || c.contains("a52") || c.contains("ac-3") || c.equals("audio/ac3")) return "AC3";
        if (c.equals("ac-4") || c.equals("ac4") || c.contains("ac-4") || c.equals("audio/ac4")) return "AC-4";
        if (c.equals("trhd") || c.equals("mlp") || c.equals("mlpa") || c.contains("truehd") || c.contains("true-hd")) return "TrueHD";
        if (c.equals("dtsx") || c.contains("dts-x") || c.contains("dts:x") || c.contains("dts.uhd")) return "DTS:X";
        if (c.equals("dtsh") || c.equals("dtse") || c.equals("dtsl") || c.equals("dts+") || c.contains("dts-hd") || c.contains("dts.hd")) return "DTS-HD";
        if (c.equals("dts") || c.equals("dca") || c.contains("dts")) return "DTS";
        if (c.equals("mha1") || c.equals("mhm1") || c.equals("mhm2") || c.contains("mpegh") || c.contains("mpeg-h")) return "MPEG-H 3D";
        if (c.equals("aacp") || c.equals("heac") || c.contains("he-aac") || c.contains("mp4a.40.5") || c.contains("mp4a.40.29")) return "HE-AAC";
        if (c.equals("latm") || c.equals("loas") || c.contains("latm")) return "AAC-LATM";
        if (c.equals("mp4a") || c.equals("aac") || c.contains("aac")) return "AAC";
        if (c.equals("mp1a") || c.equals("audio/mpeg-l1")) return "MP1";
        if (c.equals("mp2a") || c.equals("mp2") || c.equals("audio/mpeg-l2")) return "MP2";
        if (c.equals("mp3") || c.equals("mp3a")) return "MP3";
        if (c.equals("mpga") || c.contains("mpeg audio") || c.equals("audio/mpeg")) return "MPEG";
        if (c.equals("dra1") || c.equals("dra") || c.equals("audio/dra")) return "DRA";
        if (c.equals("opus") || c.contains("opus")) return "OPUS";
        if (c.equals("flac") || c.contains("flac")) return "FLAC";
        if (c.equals("vorb") || c.contains("vorbis")) return "Vorbis";
        if (c.equals("alac") || c.contains("alac")) return "ALAC";
        if (c.startsWith("wma") || c.contains("x-ms-wma")) return "WMA";
        if (c.equals("samr") || c.equals("sawb") || c.contains("amr")) return "AMR";
        if (c.equals("lpcm") || c.equals("twos") || c.equals("sowt") || c.equals("araw")
                || c.equals("s16l") || c.equals("s24l") || c.equals("s32l") || c.equals("f32l") || c.contains("pcm")) return "PCM";
        if (c.equals("dvbs") || c.contains("dvbsub")) return "DVB Sub";
        if (c.equals("telx") || c.contains("teletext")) return "Teletext";
        if (c.equals("subt") || c.equals("srt") || c.equals("utf8") || c.contains("subrip")) return "SRT";
        if (c.equals("ssa") || c.equals("ass") || c.contains("x-ssa") || c.contains("ass")) return "ASS/SSA";
        if (c.equals("bdpg") || c.equals("pgs") || c.equals("hdmv") || c.contains("pgs")) return "PGS";
        if (c.equals("spu") || c.equals("vobs") || c.contains("vobsub")) return "VobSub";
        if (c.equals("wvtt") || c.equals("vtt") || c.contains("vtt")) return "WebVTT";
        if (c.equals("ttml") || c.contains("ttml")) return "TTML";
        if (c.equals("tx3g") || c.contains("tx3g")) return "TX3G";
        if (c.equals("c608") || c.equals("c708") || c.contains("cea")) return "CC";
        if (c.contains("/")) {
            return c.substring(c.indexOf('/') + 1).toUpperCase(Locale.ROOT);
        }
        return raw.trim().toUpperCase(Locale.ROOT);
    }

    private static String mapMedia3MimeCodec(String mime, String codecs) {
        String c = (codecs != null) ? codecs.trim() : "";
        String cl = c.toLowerCase(Locale.ROOT);
        String m = (mime != null) ? mime.trim() : "";
        if (cl.startsWith("mp4a.40.5") || cl.startsWith("mp4a.40.29")) {
            return "HE-AAC";
        }
        String byM = mapCodecName(m);
        if (!byM.isEmpty() && !byM.equals("RAW")) {
            if ("DTS".equals(byM) && cl.contains("dts")) {
                if (cl.contains("x") || cl.contains("uhd")) return "DTS:X";
                if (cl.contains("h") || cl.contains("l") || cl.contains("e")) return "DTS-HD";
            }
            return byM;
        }
        return mapCodecName(c);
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
        if (ch == 3) return "2.1";
        if (ch == 4) return "4.0";
        if (ch == 5) return "5.0";
        if (ch == 6) return "5.1";
        if (ch == 7) return "6.1";
        if (ch == 8) return "7.1";
        return ch > 0 ? (ch + "ch") : "";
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
            if ((buf[i] & 0xFF) == 0xF8
                    && (buf[i + 1] & 0xFF) == 0x72
                    && (buf[i + 2] & 0xFF) == 0x6F
                    && (buf[i + 3] & 0xFF) == 0xBA
                    && (buf[i + 8] & 0xFF) == 0xB7
                    && (buf[i + 9] & 0xFF) == 0x52) {
                int numSubstreams = (buf[i + 13] >> 4) & 0x0F;
                int extSubInfo = buf[i + 14] & 0x03;
                int substreamInfo = buf[i + 15] & 0xFF;
                if (numSubstreams >= 4 || (numSubstreams >= 3 && (extSubInfo != 0 || (substreamInfo & 0x80) != 0))) {
                    return true;
                }
            }
        }
        return false;
    }

    private static int hdrPriority(String tag) {
        if (tag == null || tag.isEmpty()) return 0;
        if ("Dolby Vision".equals(tag)) return 5;
        if ("HDR10+".equals(tag)) return 4;
        if ("HLG".equals(tag) || "HLG (SDR)".equals(tag)) return 3;
        if ("HDR10".equals(tag)) return 3;
        if ("HDR".equals(tag)) return 1;
        return 1;
    }

    // Na telewizorach Philips/TPV tryb Auto dla hybrydy DV + HDR10+ uruchamia HDR10+ Adaptive;
    // na NVIDIA Shield TV (brak HDR10+) hybryda DV + HDR10+ gra jako Dolby Vision.
    private static boolean prefersHdr10PlusOverDvInAuto() {
        String mfg = Build.MANUFACTURER != null ? Build.MANUFACTURER.toLowerCase(Locale.ROOT) : "";
        String brand = Build.BRAND != null ? Build.BRAND.toLowerCase(Locale.ROOT) : "";
        String model = Build.MODEL != null ? Build.MODEL.toLowerCase(Locale.ROOT) : "";
        return mfg.contains("tpv") || mfg.contains("philips")
                || brand.contains("philips") || model.contains("philips");
    }

    private static int parseDvProfile(String codecs) {
        if (codecs == null || codecs.isEmpty()) return -1;
        String low = codecs.trim().toLowerCase(Locale.ROOT);
        boolean dvPrefix = low.startsWith("dvhe.") || low.startsWith("dvh1.") || low.startsWith("dav1.")
                || low.startsWith("dvav.") || low.startsWith("dva1.");
        boolean hevcDvPrefix = low.startsWith("hev1.") || low.startsWith("hvc1.");
        if (!dvPrefix && !hevcDvPrefix) return -1;
        String[] parts = low.split("\\.");
        if (parts.length >= 2) {
            try {
                if (hevcDvPrefix && (parts.length != 3 || parts[1].length() != 2)) return -1;
                int prof = Integer.parseInt(parts[1]);
                if (prof >= 1 && prof <= 20) return prof;
            } catch (Throwable ignored) {
            }
        }
        return -1;
    }

    private static String resolveEffectiveHdrTag(String rawDetHdr) {
        String tag = (rawDetHdr != null) ? rawDetHdr : "";
        boolean noDvCap = displayHdrCapsKnown && !displaySupportsDv;
        boolean noHdr10PlusCap = displayHdrCapsKnown && !displaySupportsHdr10Plus && !prefersHdr10PlusOverDvInAuto();

        if (currentStreamHasDv) {
            if (currentStreamHasHdr10Plus && prefersHdr10PlusOverDvInAuto() && !noHdr10PlusCap) {
                return "HDR10+";
            }
            if (noDvCap && currentStreamDvProfile != 5) {
                if (currentStreamHasHdr10Plus && !noHdr10PlusCap) {
                    return "HDR10+";
                }
                return "HDR10";
            }
            return "Dolby Vision";
        }
        if (currentStreamHasHdr10Plus) {
            if (noHdr10PlusCap) {
                return "HDR10";
            }
            if (hdrPriority("HDR10+") > hdrPriority(tag)) {
                return "HDR10+";
            }
        }
        if ("HDR10+".equals(tag) && noHdr10PlusCap) {
            return "HDR10";
        }
        if ("HLG".equals(tag) && displayHdrCapsKnown && !displaySupportsHlg) {
            return "HLG (SDR)";
        }
        return tag;
    }

    private static boolean containsHdr10PlusAppSig(byte[] arr, int off, int len) {
        if (arr == null || len < 6) return false;
        int end = Math.min(arr.length, off + len) - 5;
        for (int i = off; i < end; i++) {
            if ((arr[i] & 0xFF) == 0xB5
                    && (arr[i + 1] & 0xFF) == 0x00
                    && (arr[i + 2] & 0xFF) == 0x3C
                    && (arr[i + 3] & 0xFF) == 0x00
                    && (arr[i + 4] & 0xFF) == 0x01
                    && (arr[i + 5] & 0xFF) == 0x04) {
                return true;
            }
        }
        return false;
    }

    private static void publishSniffedHdr(final int gen, final String tag) {
        if (gen != playbackGen || tag == null || tag.isEmpty()) return;
        boolean hdr10pOverride = "HDR10+".equals(tag) && currentStreamHasHdr10Plus;
        if (!hdr10pOverride && hdrPriority(tag) <= hdrPriority(sniffedHdrTag)) return;
        if (hdrPriority(tag) > hdrPriority(sniffedHdrTag)) {
            sniffedHdrTag = tag;
        }
        String baseTag = (hdrPriority(tag) > hdrPriority(lastHdrTag)) ? tag : lastHdrTag;
        lastHdrTag = resolveEffectiveHdrTag(baseTag);
        Log.i(TAG, "Live bitstream HDR detected: " + tag + " (effective=" + lastHdrTag + ")"
                + ("HLG".equals(tag) && !displaySupportsHlg ? " [sprzet nie raportuje HDR_TYPE_HLG w Display.HdrCapabilities]" : ""));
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

    private static void publishSniffedAtmos(final int gen) {
        if (gen != playbackGen || !sniffedAtmosTag.isEmpty()) return;
        sniffedAtmosTag = "ATMOS";
        Log.i(TAG, "Live SAT bitstream Dolby Atmos detected");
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

    private static int extractTargetSidFromUrl(String rawUrl) {
        if (rawUrl == null || rawUrl.isEmpty()) return -1;
        try {
            Uri uri = Uri.parse(rawUrl);
            String path = uri.getPath();
            if (path == null) return -1;
            if (path.startsWith("/")) path = path.substring(1);
            String[] parts = path.split(":");
            if (parts.length >= 7) {
                return Integer.parseInt(parts[3].trim(), 16);
            }
        } catch (Throwable ignored) {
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

    private static String inspectHevcSpsForHdr(byte[] nal, int nalLen, int gen) {
        if (nalLen < 16) return "";
        try {
            byte[] rbsp = stripHevcEpb(nal, 2, nalLen - 2);
            HevcBitReader br = new HevcBitReader(rbsp);
            br.skipBits(4); // sps_video_parameter_set_id
            int maxSub = br.readBits(3);
            br.skipBits(1); // sps_temporal_id_nesting_flag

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
            if (br.readBits(1) != 0) {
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
            if (br.readBits(1) != 0) {
                if (br.readBits(1) != 0) {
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
            br.skipBits(2);
            if (br.readBits(1) != 0) {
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
            if (br.readBits(1) != 0) {
                int nLt = br.readUe();
                if (nLt > 32) return "";
                for (int i = 0; i < nLt; i++) {
                    br.skipBits(log2MaxPoc + 1);
                }
            }
            br.skipBits(2);
            if (br.readBits(1) == 0) return "";
            if (br.readBits(1) != 0) {
                int arIdc = br.readBits(8);
                if (arIdc == 255) br.skipBits(32);
            }
            if (br.readBits(1) != 0) br.skipBits(1);
            if (br.readBits(1) != 0) {
                br.skipBits(4);
                if (br.readBits(1) != 0) {
                    int cp = br.readBits(8);
                    int tc = br.readBits(8);
                    int mc = br.readBits(8);
                    if (cp == 9 && bitDepthLuma >= 10) {
                        sniffedBt2020 = true;
                    } else if (cp == 1 && tc == 1) {
                        sniffedSdrConfirmed = true;
                    }
                    Log.i(TAG, "VLC HEVC SPS VUI: bitDepth=" + bitDepthLuma + " cp=" + cp + " tc=" + tc + " mc=" + mc);
                    if (tc == 18) {
                        publishSniffedHdr(gen, "HLG");
                        return "HLG";
                    } else if (tc == 16) {
                        publishSniffedHdr(gen, "HDR10");
                        return "HDR10";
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
                    Log.i(TAG, "VLC HEVC SEI 147 (alt_transfer): preferred_transfer_characteristics=" + prefTc);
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
                        if (gen == playbackGen) currentStreamHasHdr10Plus = true;
                        publishSniffedHdr(gen, "HDR10+");
                        if (hdrPriority("HDR10+") > hdrPriority(best)) best = "HDR10+";
                    }
                } else if (ptype == 137 || ptype == 144) {
                    Log.i(TAG, "VLC HEVC SEI " + ptype + " (HDR10 static metadata, size=" + psize + ")");
                    publishSniffedHdr(gen, "HDR10");
                    if (hdrPriority("HDR10") > hdrPriority(best)) best = "HDR10";
                }
                pos += psize;
            }
        } catch (Throwable ignored) {
        }
        return best;
    }

    private static String scanHevcCsdForHdr(byte[] csd, int gen) {
        if (csd == null || csd.length < 6) return "";
        String best = "";
        try {
            boolean isAnnexB = (csd[0] == 0 && csd[1] == 0
                    && (csd[2] == 1 || (csd[2] == 0 && csd[3] == 1)));
            if (isAnnexB) {
                int i = 0;
                int n = csd.length;
                while (i + 3 < n) {
                    int scLen = 0;
                    if (csd[i] == 0 && csd[i + 1] == 0) {
                        if (csd[i + 2] == 1) scLen = 3;
                        else if (csd[i + 2] == 0 && i + 3 < n && csd[i + 3] == 1) scLen = 4;
                    }
                    if (scLen == 0) { i++; continue; }
                    int ns = i + scLen;
                    int j = ns;
                    while (j + 3 < n) {
                        if (csd[j] == 0 && csd[j + 1] == 0 && (csd[j + 2] == 1 || (csd[j + 2] == 0 && csd[j + 3] == 1))) {
                            break;
                        }
                        j++;
                    }
                    int ne = (j + 3 < n) ? j : n;
                    int nl = ne - ns;
                    if (nl >= 3) {
                        int nt = ((csd[ns] & 0xFF) >> 1) & 0x3F;
                        if (nt == 33 || nt == 39 || nt == 40) {
                            byte[] copy = Arrays.copyOfRange(csd, ns, ne);
                            String r = (nt == 33) ? inspectHevcSpsForHdr(copy, nl, gen) : inspectHevcSeiForHdr(copy, nl, gen);
                            if (hdrPriority(r) > hdrPriority(best)) best = r;
                        }
                    }
                    i = ne;
                }
            } else if (csd.length >= 23 && (csd[0] & 0xFF) == 1) {
                int numArrays = csd[22] & 0xFF;
                int p = 23;
                for (int a = 0; a < numArrays && p + 3 <= csd.length; a++) {
                    int nt = csd[p] & 0x3F;
                    int numNalus = ((csd[p + 1] & 0xFF) << 8) | (csd[p + 2] & 0xFF);
                    p += 3;
                    for (int u = 0; u < numNalus && p + 2 <= csd.length; u++) {
                        int nl = ((csd[p] & 0xFF) << 8) | (csd[p + 1] & 0xFF);
                        p += 2;
                        if (nl <= 0 || p + nl > csd.length) break;
                        if ((nt == 33 || nt == 39 || nt == 40) && nl >= 3) {
                            byte[] copy = Arrays.copyOfRange(csd, p, p + nl);
                            String r = (nt == 33) ? inspectHevcSpsForHdr(copy, nl, gen) : inspectHevcSeiForHdr(copy, nl, gen);
                            if (hdrPriority(r) > hdrPriority(best)) best = r;
                        }
                        p += nl;
                    }
                }
            }
        } catch (Throwable ignored) {
        }
        return best;
    }

    static class TsLiveSniffer {
        private final int gen;
        private final int targetSid;
        private boolean pmtDone = false;
        private boolean allDone = false;
        private int bytesScanned = 0;
        private static final int MAX_SCAN_BYTES = 8000000;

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

        TsLiveSniffer(String rawUrl, int gen) {
            this.gen = gen;
            this.targetSid = extractTargetSidFromUrl(rawUrl);
        }

        boolean isDone() {
            return allDone || gen != playbackGen;
        }

        void feedBytes(byte[] buf, int off, int len) {
            if (isDone() || len <= 0) return;
            try {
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
            } catch (Throwable ignored) {
                allDone = true;
            }
        }

        private void checkAllDone() {
            if (!pmtDone) return;
            boolean needHevc = (hevcVideoPid >= 0 && !hevcHdrDone);
            boolean needAudio = (!eac3AudioPids.isEmpty() && !atmosDone);
            if (!needHevc && !needAudio) {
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
                int prio = hdrPriority(sniffedHdrTag);
                if (prio >= 4
                        || (prio >= 3 && ("HLG".equals(sniffedHdrTag) || bytesScanned >= 2000000))
                        || (prio == 0 && sniffedSdrConfirmed && bytesScanned >= 512000)) {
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
                Log.i(TAG, "VLC Live PMT detected (sid=" + targetSid + ", hevcPid=" + hevcVideoPid
                        + ", eac3Pids=" + eac3AudioPids.size() + "): " + streamPmtInfo);
            }
            pmtDone = true;
            checkAllDone();
        }
    }

    private static void abortActiveProbe() {
        DataSource ds = activeProbeDataSource;
        activeProbeDataSource = null;
        if (ds instanceof NfsDataSource) {
            try {
                ((NfsDataSource) ds).abortNow();
            } catch (Throwable ignored) {
            }
        }
    }

    private static void publishProbeResultsAsync(final int gen, final List<ProbedTrack> audList,
                                                 final List<ProbedTrack> subList, final String hdrTag) {
        if (gen != playbackGen || !active) return;
        probedAudioTracks = new ArrayList<ProbedTrack>(audList);
        probedSubTracks = new ArrayList<ProbedTrack>(subList);
        String effHdr = resolveEffectiveHdrTag(hdrTag);
        if (!effHdr.isEmpty()) {
            probedVideoHdrTag = effHdr;
            lastHdrTag = effHdr;
        } else if (sniffedSdrConfirmed && "HDR".equals(lastHdrTag)) {
            lastHdrTag = "";
        }
        uiHandler.post(new Runnable() {
            @Override
            public void run() {
                if (gen != playbackGen || !active) return;
                Activity act = getActivity();
                if (trackMenuOpen && !customAudioMode && act != null && trackPanel != null
                        && trackPanel.getVisibility() == View.VISIBLE) {
                    int prevSel = trackSelIdx;
                    populateTrackListsUi();
                    List<TrackItem> curList = (trackTab == 0) ? audioItems : subItems;
                    trackSelIdx = Math.max(0, Math.min(prevSel, Math.max(0, curList.size() - 1)));
                    renderTrackMenuUi(act);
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

    private static String[] splitBasicAuthUrl(String rawUrl) {
        if (rawUrl == null || rawUrl.isEmpty()) return new String[]{"", ""};
        try {
            Uri uri = Uri.parse(rawUrl);
            String ui = uri.getUserInfo();
            if (ui != null && !ui.isEmpty()) {
                String dec = Uri.decode(ui);
                String b64 = Base64.encodeToString(dec.getBytes("UTF-8"), Base64.NO_WRAP);
                String host = uri.getHost();
                int port = uri.getPort();
                String cleanAuth = (host != null ? host : "") + (port != -1 ? (":" + port) : "");
                Uri cleanUri = uri.buildUpon().encodedAuthority(cleanAuth).build();
                return new String[]{cleanUri.toString(), "Basic " + b64};
            }
        } catch (Throwable ignored) {
        }
        return new String[]{rawUrl, ""};
    }

    private static void startVodTrackProbeAsync(final String url, final int gen) {
        if (url == null || url.isEmpty()) return;
        final boolean isNfs = url.startsWith("e2nfs://");
        final boolean isHttpVod = !isNfs && vodMode && (url.startsWith("http://") || url.startsWith("https://"));
        if (!isNfs && !isHttpVod) return;

        Thread t = new Thread(new Runnable() {
            @Override
            public void run() {
                DataSource ds = null;
                Extractor matched = null;
                try {
                    if (gen != playbackGen || !active) return;
                    final Uri uri;
                    if (isNfs) {
                        uri = Uri.parse(url);
                        ds = new NfsDataSource();
                    } else {
                        String[] ua = splitBasicAuthUrl(url);
                        uri = Uri.parse(ua[0]);
                        DefaultHttpDataSource.Factory hf = new DefaultHttpDataSource.Factory()
                                .setConnectTimeoutMs(3500)
                                .setReadTimeoutMs(3500)
                                .setAllowCrossProtocolRedirects(true);
                        if (!ua[1].isEmpty()) {
                            Map<String, String> hdrs = new HashMap<String, String>();
                            hdrs.put("Authorization", ua[1]);
                            hf.setDefaultRequestProperties(hdrs);
                        }
                        ds = hf.createDataSource();
                    }
                    activeProbeDataSource = ds;

                    long openedLen = ds.open(new DataSpec(uri));
                    final long totalLen = (openedLen >= 0L) ? openedLen : C.LENGTH_UNSET;
                    ExtractorInput input = new DefaultExtractorInput(ds, 0L, totalLen);

                    DefaultExtractorsFactory ef = new DefaultExtractorsFactory();
                    Extractor[] cands = ef.createExtractors(uri, Collections.<String, List<String>>emptyMap());
                    for (Extractor cand : cands) {
                        if (gen != playbackGen || !active) return;
                        if (cand == null) continue;
                        try {
                            if (cand.sniff(input)) {
                                matched = cand;
                                break;
                            }
                        } catch (Throwable ignored) {
                        } finally {
                            input.resetPeekPosition();
                        }
                    }
                    if (matched == null || gen != playbackGen || !active) {
                        return;
                    }

                    final List<ProbedTrack> audList = new ArrayList<ProbedTrack>();
                    final List<ProbedTrack> subList = new ArrayList<ProbedTrack>();
                    final String[] detectedHdr = new String[]{""};
                    final boolean[] tracksEnded = new boolean[]{false};
                    final int[] pendingAtmosTracks = new int[]{0};
                    final int[] pendingVideoHdr = new int[]{0};
                    final byte[] discardBuf = new byte[4096];

                    matched.init(new ExtractorOutput() {
                        @Override
                        public TrackOutput track(int id, final int type) {
                            final ProbedTrack pt = (type == C.TRACK_TYPE_AUDIO || type == C.TRACK_TYPE_TEXT)
                                    ? new ProbedTrack(type) : null;
                            if (type == C.TRACK_TYPE_AUDIO) {
                                audList.add(pt);
                            } else if (type == C.TRACK_TYPE_TEXT) {
                                subList.add(pt);
                            }
                            return new TrackOutput() {
                                private boolean isEac3 = false;
                                private boolean isTrueHd = false;
                                private boolean atmosScanDone = true;
                                private byte[] audioBuf = null;
                                private int audioFilled = 0;
                                private int bytesExamined = 0;
                                private int packetsExamined = 0;

                                // Sonda HDR10+ (ST 2094-40), SPS/SEI oraz FPS z PTS na pierwszych klatkach VOD
                                private boolean videoHdrProbeActive = false;
                                private int videoFramesProbed = 0;
                                private final long[] probeVidPts = new long[12];
                                private int probeVidPtsCount = 0;
                                private final byte[] hdr10pCarry = new byte[5];
                                private int hdr10pCarryLen = 0;
                                private int nalZeroRun = 0;
                                private boolean collectingNal = false;
                                private int curNalType = -1;
                                private final byte[] nalBuf = new byte[1024];
                                private int nalFilled = 0;

                                private void finishAtmosScan() {
                                    if (!atmosScanDone) {
                                        atmosScanDone = true;
                                        if (pendingAtmosTracks[0] > 0) pendingAtmosTracks[0]--;
                                    }
                                }

                                private void finishVideoHdrProbe() {
                                    if (videoHdrProbeActive) {
                                        videoHdrProbeActive = false;
                                        if (pendingVideoHdr[0] > 0) pendingVideoHdr[0]--;
                                    }
                                }

                                private void onProbeHdr10PlusFound() {
                                    if (gen == playbackGen && !currentStreamHasHdr10Plus) {
                                        currentStreamHasHdr10Plus = true;
                                        if (hdrPriority("HDR10+") > hdrPriority(detectedHdr[0])) {
                                            detectedHdr[0] = "HDR10+";
                                        }
                                        Log.i(TAG, "VLC Media3 probe: HDR10+ dynamic metadata detected (ST 2094-40)");
                                        publishSniffedHdr(gen, "HDR10+");
                                    }
                                    finishVideoHdrProbe();
                                }

                                private void scanBytesForHdr10PlusProbe(byte[] data, int off, int len) {
                                    if (!videoHdrProbeActive || currentStreamHasHdr10Plus || data == null || len <= 0 || gen != playbackGen) return;
                                    int end = Math.min(data.length, off + len);
                                    if (hdr10pCarryLen > 0) {
                                        int take = Math.min(5, end - off);
                                        byte[] comb = new byte[hdr10pCarryLen + take];
                                        System.arraycopy(hdr10pCarry, 0, comb, 0, hdr10pCarryLen);
                                        System.arraycopy(data, off, comb, hdr10pCarryLen, take);
                                        if (containsHdr10PlusAppSig(comb, 0, comb.length)) {
                                            onProbeHdr10PlusFound();
                                            return;
                                        }
                                    }
                                    if (containsHdr10PlusAppSig(data, off, end - off)) {
                                        onProbeHdr10PlusFound();
                                        return;
                                    }
                                    int avail = end - off;
                                    if (avail >= 5) {
                                        System.arraycopy(data, end - 5, hdr10pCarry, 0, 5);
                                        hdr10pCarryLen = 5;
                                    } else {
                                        int keepOld = Math.min(hdr10pCarryLen, 5 - avail);
                                        if (keepOld > 0 && keepOld < hdr10pCarryLen) {
                                            System.arraycopy(hdr10pCarry, hdr10pCarryLen - keepOld, hdr10pCarry, 0, keepOld);
                                        }
                                        System.arraycopy(data, off, hdr10pCarry, keepOld, avail);
                                        hdr10pCarryLen = keepOld + avail;
                                    }
                                }

                                private void flushProbeNal() {
                                    if (!collectingNal) return;
                                    collectingNal = false;
                                    if (nalFilled >= 3 && gen == playbackGen) {
                                        String r = "";
                                        if (curNalType == 33) {
                                            r = inspectHevcSpsForHdr(nalBuf, nalFilled, gen);
                                        } else if (curNalType == 39 || curNalType == 40) {
                                            r = inspectHevcSeiForHdr(nalBuf, nalFilled, gen);
                                        }
                                        if (!r.isEmpty() && hdrPriority(r) > hdrPriority(detectedHdr[0])) {
                                            detectedHdr[0] = r;
                                        }
                                    }
                                    nalFilled = 0;
                                    curNalType = -1;
                                }

                                private void scanProbeHevcAnnexB(byte[] data, int off, int len) {
                                    if (data == null || len <= 0 || gen != playbackGen) return;
                                    int end = Math.min(data.length, off + len);
                                    for (int i = off; i < end; i++) {
                                        int b = data[i] & 0xFF;
                                        if (nalZeroRun >= 2 && b == 0x01) {
                                            if (collectingNal) {
                                                int trim = Math.min(nalFilled, nalZeroRun);
                                                nalFilled -= trim;
                                                flushProbeNal();
                                            }
                                            nalZeroRun = 0;
                                            if (i + 1 < end) {
                                                int nt = ((data[i + 1] & 0xFF) >> 1) & 0x3F;
                                                if (nt == 33 || nt == 39 || nt == 40) {
                                                    collectingNal = true;
                                                    curNalType = nt;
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
                                                int nt = (b >> 1) & 0x3F;
                                                if (nt == 33 || nt == 39 || nt == 40) {
                                                    curNalType = nt;
                                                    nalBuf[nalFilled++] = (byte) b;
                                                } else {
                                                    collectingNal = false;
                                                    curNalType = -1;
                                                }
                                            } else if (nalFilled < nalBuf.length) {
                                                nalBuf[nalFilled++] = (byte) b;
                                            } else {
                                                flushProbeNal();
                                            }
                                        }
                                        if (b == 0) {
                                            if (nalZeroRun < 3) nalZeroRun++;
                                        } else {
                                            nalZeroRun = 0;
                                        }
                                    }
                                }

                                private void feedAudioForAtmos(byte[] arr, int off, int len) {
                                    if (atmosScanDone || pt == null || len <= 0) return;
                                    if (audioBuf == null) audioBuf = new byte[8192];
                                    int pos = off;
                                    int rem = len;
                                    while (rem > 0 && !atmosScanDone) {
                                        int take = Math.min(rem, audioBuf.length - audioFilled);
                                        System.arraycopy(arr, pos, audioBuf, audioFilled, take);
                                        audioFilled += take;
                                        pos += take;
                                        rem -= take;
                                        bytesExamined += take;
                                        if (audioFilled >= 1024 || rem == 0) {
                                            boolean found = isTrueHd
                                                    ? inspectTrueHdBufferForAtmos(audioBuf, audioFilled)
                                                    : inspectEac3BufferForAtmos(audioBuf, audioFilled);
                                            if (found) {
                                                pt.isAtmos = true;
                                                finishAtmosScan();
                                                return;
                                            }
                                            if (audioFilled >= 4096) {
                                                int keep = Math.min(512, audioFilled);
                                                System.arraycopy(audioBuf, audioFilled - keep, audioBuf, 0, keep);
                                                audioFilled = keep;
                                            }
                                        }
                                        if (bytesExamined >= 32768) {
                                            finishAtmosScan();
                                            return;
                                        }
                                    }
                                }

                                @Override
                                public void format(Format fmt) {
                                    if (fmt == null) return;
                                    String mime = fmt.sampleMimeType != null ? fmt.sampleMimeType.toLowerCase(Locale.ROOT) : "";
                                    String codecs = fmt.codecs != null ? fmt.codecs.toLowerCase(Locale.ROOT) : "";
                                    String lbl = fmt.label != null ? fmt.label.trim() : "";
                                    String lang = (fmt.language != null && !"und".equalsIgnoreCase(fmt.language.trim()))
                                            ? fmt.language.trim() : "";

                                    if (type == C.TRACK_TYPE_VIDEO) {
                                        if (fmt.frameRate > 1.0f && fmt.frameRate < 240.0f && gen == playbackGen) {
                                            double sf = snapStandardFps(fmt.frameRate);
                                            if (sf > 1.0) probedVideoFps = sf;
                                        }
                                        boolean isDvFormat = mime.contains("dolby-vision")
                                                || codecs.startsWith("dvhe") || codecs.startsWith("dvh1")
                                                || codecs.startsWith("dav1") || codecs.startsWith("dvav") || codecs.startsWith("dva1");
                                        if (isDvFormat) {
                                            if (gen == playbackGen) {
                                                currentStreamHasDv = true;
                                                int dvp = parseDvProfile(codecs);
                                                if (dvp > 0) currentStreamDvProfile = dvp;
                                            }
                                            detectedHdr[0] = "Dolby Vision";
                                        } else if (fmt.colorInfo != null) {
                                            if (fmt.colorInfo.colorTransfer == C.COLOR_TRANSFER_HLG && detectedHdr[0].isEmpty()) {
                                                detectedHdr[0] = "HLG";
                                            } else if ((fmt.colorInfo.colorTransfer == C.COLOR_TRANSFER_ST2084
                                                    || (fmt.colorInfo.hdrStaticInfo != null && fmt.colorInfo.hdrStaticInfo.length > 0))
                                                    && detectedHdr[0].isEmpty()) {
                                                detectedHdr[0] = "HDR10";
                                            }
                                            if (fmt.colorInfo.colorSpace == C.COLOR_SPACE_BT2020 && gen == playbackGen) {
                                                sniffedBt2020 = true;
                                            }
                                        }
                                        boolean isHevcVid = mime.contains("hevc") || mime.contains("h265")
                                                || mime.contains("dolby-vision")
                                                || codecs.startsWith("hev") || codecs.startsWith("hvc")
                                                || codecs.startsWith("dvhe") || codecs.startsWith("dvh1");
                                        if (isHevcVid) {
                                            if (fmt.initializationData != null) {
                                                for (byte[] csd : fmt.initializationData) {
                                                    if (csd == null || csd.length < 6) continue;
                                                    String csdHdr = scanHevcCsdForHdr(csd, gen);
                                                    if (hdrPriority(csdHdr) > hdrPriority(detectedHdr[0])) {
                                                        detectedHdr[0] = csdHdr;
                                                    }
                                                    if (!currentStreamHasHdr10Plus && containsHdr10PlusAppSig(csd, 0, csd.length)) {
                                                        if (gen == playbackGen) currentStreamHasHdr10Plus = true;
                                                        if (hdrPriority("HDR10+") > hdrPriority(detectedHdr[0])) {
                                                            detectedHdr[0] = "HDR10+";
                                                        }
                                                    }
                                                }
                                            }
                                            if (!currentStreamHasHdr10Plus && !sniffedSdrConfirmed && !videoHdrProbeActive) {
                                                videoHdrProbeActive = true;
                                                videoFramesProbed = 0;
                                                hdr10pCarryLen = 0;
                                                pendingVideoHdr[0]++;
                                            }
                                        }
                                        return;
                                    }
                                    if (pt == null) return;
                                    pt.label = lbl;
                                    pt.language = lang;
                                    pt.codec = mapMedia3MimeCodec(fmt.sampleMimeType, fmt.codecs);
                                    if (type == C.TRACK_TYPE_AUDIO) {
                                        if (fmt.channelCount > 0) pt.channels = fmt.channelCount;
                                        if (fmt.bitrate > 0) pt.bitrate = fmt.bitrate;
                                        String lowLbl = lbl.toLowerCase(Locale.ROOT);
                                        if (mime.contains("eac3-joc") || codecs.contains("ec+3")
                                                || codecs.contains("joc") || lowLbl.contains("atmos")) {
                                            pt.isAtmos = true;
                                            finishAtmosScan();
                                        } else if (mime.contains("eac3") || mime.contains("true-hd") || codecs.startsWith("mlpa")) {
                                            isEac3 = mime.contains("eac3");
                                            isTrueHd = mime.contains("true-hd") || codecs.startsWith("mlpa");
                                            if (atmosScanDone) {
                                                atmosScanDone = false;
                                                pendingAtmosTracks[0]++;
                                            }
                                        }
                                    }
                                }

                                @Override
                                public int sampleData(DataReader inReader, int length, boolean allowEndOfInput, int part) throws IOException {
                                    int toRead = Math.min(length, discardBuf.length);
                                    int n = inReader.read(discardBuf, 0, toRead);
                                    if (n == C.RESULT_END_OF_INPUT) {
                                        if (allowEndOfInput) return C.RESULT_END_OF_INPUT;
                                        throw new EOFException();
                                    }
                                    if (n > 0) {
                                        if (!atmosScanDone) {
                                            feedAudioForAtmos(discardBuf, 0, n);
                                        } else if (videoHdrProbeActive && part == SAMPLE_DATA_PART_MAIN) {
                                            scanBytesForHdr10PlusProbe(discardBuf, 0, n);
                                            if (videoHdrProbeActive && !currentStreamHasDv
                                                    && hdrPriority(detectedHdr[0]) < 3 && !sniffedSdrConfirmed
                                                    && videoFramesProbed < 2) {
                                                scanProbeHevcAnnexB(discardBuf, 0, n);
                                            }
                                        }
                                    }
                                    return n;
                                }

                                @Override
                                public void sampleData(ParsableByteArray data, int length, int part) {
                                    if (data == null || length <= 0) return;
                                    if (!atmosScanDone || (videoHdrProbeActive && part == SAMPLE_DATA_PART_MAIN)) {
                                        int pos = data.getPosition();
                                        byte[] arr = data.getData();
                                        int safeLen = Math.min(length, Math.max(0, arr.length - pos));
                                        if (safeLen > 0) {
                                            if (!atmosScanDone) {
                                                feedAudioForAtmos(arr, pos, safeLen);
                                            } else if (videoHdrProbeActive) {
                                                scanBytesForHdr10PlusProbe(arr, pos, safeLen);
                                                if (videoHdrProbeActive && !currentStreamHasDv
                                                        && hdrPriority(detectedHdr[0]) < 3 && !sniffedSdrConfirmed
                                                        && videoFramesProbed < 2) {
                                                    scanProbeHevcAnnexB(arr, pos, safeLen);
                                                }
                                            }
                                        }
                                    }
                                    data.skipBytes(length);
                                }

                                @Override
                                public void sampleMetadata(long timeUs, int flags, int size, int offset, CryptoData cryptoData) {
                                    if (!atmosScanDone) {
                                        packetsExamined++;
                                        if (packetsExamined >= 32) {
                                            finishAtmosScan();
                                        }
                                    }
                                    if (type == C.TRACK_TYPE_VIDEO && probedVideoFps <= 1.0
                                            && timeUs != C.TIME_UNSET && probeVidPtsCount < probeVidPts.length) {
                                        probeVidPts[probeVidPtsCount++] = timeUs;
                                        if (probeVidPtsCount >= 6) {
                                            long[] sortedPts = Arrays.copyOf(probeVidPts, probeVidPtsCount);
                                            Arrays.sort(sortedPts);
                                            long[] deltas = new long[probeVidPtsCount - 1];
                                            int dn = 0;
                                            for (int di = 1; di < probeVidPtsCount; di++) {
                                                long d = sortedPts[di] - sortedPts[di - 1];
                                                if (d > 4000L && d < 100000L) deltas[dn++] = d;
                                            }
                                            if (dn >= 3) {
                                                Arrays.sort(deltas, 0, dn);
                                                long medUs = deltas[dn / 2];
                                                double est = snapStandardFps(1000000.0 / (double) medUs);
                                                if (est > 1.0 && gen == playbackGen) {
                                                    probedVideoFps = est;
                                                }
                                            }
                                        }
                                    }
                                    if (videoHdrProbeActive) {
                                        if (collectingNal) {
                                            flushProbeNal();
                                        }
                                        hdr10pCarryLen = 0;
                                        videoFramesProbed++;
                                        if (videoFramesProbed >= 6 || ((currentStreamHasHdr10Plus || sniffedSdrConfirmed) && probedVideoFps > 1.0)) {
                                            finishVideoHdrProbe();
                                        }
                                    }
                                }
                            };
                        }

                        @Override
                        public void endTracks() {
                            tracksEnded[0] = true;
                        }

                        @Override
                        public void seekMap(SeekMap seekMap) {
                        }
                    });

                    PositionHolder posHolder = new PositionHolder();
                    long deadlineMs = SystemClock.elapsedRealtime() + 2400L;
                    long totalBytesMoved = 0L;
                    long lastInputPos = 0L;
                    int seeks = 0;
                    boolean publishedHeader = false;

                    while (gen == playbackGen && active && SystemClock.elapsedRealtime() < deadlineMs) {
                        int res = matched.read(input, posHolder);
                        long curPos = input.getPosition();
                        if (curPos > lastInputPos) {
                            totalBytesMoved += (curPos - lastInputPos);
                        }
                        lastInputPos = curPos;

                        if (tracksEnded[0] && !publishedHeader) {
                            publishedHeader = true;
                            publishProbeResultsAsync(gen, audList, subList, resolveEffectiveHdrTag(detectedHdr[0]));
                            if (pendingAtmosTracks[0] <= 0 && pendingVideoHdr[0] <= 0) {
                                break;
                            }
                        }
                        if (tracksEnded[0] && pendingAtmosTracks[0] <= 0 && pendingVideoHdr[0] <= 0) {
                            break;
                        }
                        if (res == Extractor.RESULT_END_OF_INPUT) {
                            break;
                        }
                        if (res == Extractor.RESULT_SEEK) {
                            seeks++;
                            if (seeks > 8) break;
                            long targetPos = Math.max(0L, posHolder.position);
                            ds.close();
                            ds.open(new DataSpec.Builder().setUri(uri).setPosition(targetPos).build());
                            input = new DefaultExtractorInput(ds, targetPos, totalLen);
                            lastInputPos = targetPos;
                        }
                        if (totalBytesMoved > 8L * 1024L * 1024L) {
                            break;
                        }
                    }

                    if (gen == playbackGen && active) {
                        vodProbeCompleted = true;
                        String finalHdr = resolveEffectiveHdrTag(detectedHdr[0]);
                        if (!audList.isEmpty() || !subList.isEmpty() || !finalHdr.isEmpty() || sniffedSdrConfirmed || probedVideoFps > 1.0) {
                            publishProbeResultsAsync(gen, audList, subList, finalHdr);
                            Log.i(TAG, "VLC Media3 probe done: audio=" + audList.size()
                                    + " sub=" + subList.size() + " hdr=" + finalHdr
                                    + " (dv=" + currentStreamHasDv + (currentStreamDvProfile > 0 ? ("/P" + currentStreamDvProfile) : "")
                                    + ", hdr10+=" + currentStreamHasHdr10Plus
                                    + ", sdr=" + sniffedSdrConfirmed
                                    + (probedVideoFps > 1.0 ? String.format(Locale.US, ", fps=%.3f", probedVideoFps) : "")
                                    + ") readKB=" + (totalBytesMoved / 1024L));
                        }
                    }
                } catch (Throwable t) {
                    Log.w(TAG, "VLC Media3 track probe skipped/stopped: " + t.getMessage());
                } finally {
                    if (matched != null) {
                        try { matched.release(); } catch (Throwable ignored) {}
                    }
                    if (ds != null) {
                        try { ds.close(); } catch (Throwable ignored) {}
                    }
                    if (activeProbeDataSource == ds) {
                        activeProbeDataSource = null;
                    }
                }
            }
        }, "VlcMetaProbe");
        t.setDaemon(true);
        t.start();
    }

    private static boolean containsLangHint(String text, String lang) {
        if (text == null || text.isEmpty() || lang == null || lang.trim().isEmpty()) return false;
        String low = text.toLowerCase(Locale.ROOT);
        String lg = lang.trim().toLowerCase(Locale.ROOT);
        if (low.contains(lg)) return true;
        if (lg.equals("pl") || lg.equals("pol")) {
            return low.contains("pol") || low.contains("polish") || low.contains("[pl]") || low.endsWith(" pl");
        }
        if (lg.equals("en") || lg.equals("eng")) {
            return low.contains("eng") || low.contains("ang") || low.contains("[en]") || low.endsWith(" en");
        }
        if (lg.equals("de") || lg.equals("deu") || lg.equals("ger")) {
            return low.contains("deu") || low.contains("ger") || low.contains("niem");
        }
        if (lg.equals("fr") || lg.equals("fra") || lg.equals("fre")) {
            return low.contains("fra") || low.contains("fre") || low.contains("fran");
        }
        if (lg.equals("es") || lg.equals("spa")) {
            return low.contains("spa") || low.contains("esp") || low.contains("hisz");
        }
        if (lg.equals("it") || lg.equals("ita")) {
            return low.contains("ita") || low.contains("wło");
        }
        if (lg.equals("ru") || lg.equals("rus")) {
            return low.contains("rus") || low.contains("ros");
        }
        if (lg.equals("uk") || lg.equals("ukr")) {
            return low.contains("ukr");
        }
        if (lg.equals("cs") || lg.equals("ces") || lg.equals("cze")) {
            return low.contains("cze") || low.contains("ces");
        }
        return false;
    }

    private static String cleanVlcTrackName(String rawName) {
        if (rawName == null) return "";
        String s = rawName.trim();
        if (s.isEmpty()) return "";
        // VLC często zwraca "Track 1 - [Polski]" lub "Lektor PL - [Polski]"
        int sep = s.indexOf(" - [");
        if (sep > 0 && s.endsWith("]")) {
            String left = s.substring(0, sep).trim();
            String inner = s.substring(sep + 4, s.length() - 1).trim();
            String lowLeft = left.toLowerCase(Locale.ROOT);
            boolean genericLeft = lowLeft.startsWith("track ") || lowLeft.startsWith("ścieżka ") || lowLeft.startsWith("sciezka ");
            if (genericLeft && !inner.isEmpty()) {
                return inner;
            }
            if (!inner.isEmpty() && !containsLangHint(left, inner)) {
                return left + " [" + inner + "]";
            }
            return left;
        }
        String low = s.toLowerCase(Locale.ROOT);
        if (low.matches("^(track|ścieżka|sciezka)\\s+\\d+$")) {
            return "";
        }
        return s;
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

        Map<Integer, IMedia.AudioTrack> audioMetaById = new HashMap<Integer, IMedia.AudioTrack>();
        List<IMedia.AudioTrack> audioMetaList = new ArrayList<IMedia.AudioTrack>();
        Map<Integer, IMedia.Track> subMetaById = new HashMap<Integer, IMedia.Track>();
        List<IMedia.Track> subMetaList = new ArrayList<IMedia.Track>();
        IMedia m = null;
        try {
            m = mediaPlayer.getMedia();
            IMedia.Track[] freshTracks = getFreshTracks(m);
            if (freshTracks != null) {
                for (IMedia.Track tr : freshTracks) {
                    if (tr == null) continue;
                    if (tr instanceof IMedia.AudioTrack) {
                        IMedia.AudioTrack at = (IMedia.AudioTrack) tr;
                        audioMetaList.add(at);
                        if (tr.id >= 0 && !audioMetaById.containsKey(tr.id)) {
                            audioMetaById.put(tr.id, at);
                        }
                    } else if (tr.type == IMedia.Track.Type.Text) {
                        subMetaList.add(tr);
                        if (tr.id >= 0 && !subMetaById.containsKey(tr.id)) {
                            subMetaById.put(tr.id, tr);
                        }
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

        List<ProbedTrack> pAudSnap = probedAudioTracks;
        List<ProbedTrack> pSubSnap = probedSubTracks;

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
            int audioPos = 0;
            for (MediaPlayer.TrackDescription td : aTracks) {
                if (td == null || td.id == -1) continue;
                IMedia.AudioTrack meta = (td.id >= 0) ? audioMetaById.get(td.id) : null;
                if (meta == null && audioPos < audioMetaList.size()) {
                    meta = audioMetaList.get(audioPos);
                }
                ProbedTrack pm = (pAudSnap != null && audioPos < pAudSnap.size()) ? pAudSnap.get(audioPos) : null;

                String lang = (pm != null && !pm.language.isEmpty()) ? pm.language
                        : ((meta != null && meta.language != null && !meta.language.trim().isEmpty()
                            && !"und".equalsIgnoreCase(meta.language.trim())) ? meta.language.trim() : "");
                String cleanTd = cleanVlcTrackName(td.name);
                String metaDesc = (meta != null && meta.description != null) ? meta.description.trim() : "";

                String base;
                if (pm != null && !pm.label.isEmpty()) {
                    base = pm.label;
                } else if (!metaDesc.isEmpty()) {
                    base = metaDesc;
                } else if (!cleanTd.isEmpty()) {
                    base = cleanTd;
                } else if (!lang.isEmpty()) {
                    base = lang.toUpperCase(Locale.ROOT);
                } else {
                    base = "Audio #" + (audioPos + 1);
                }

                String ac = "";
                if (meta != null) {
                    ac = mapCodecName(meta.codec != null && !meta.codec.isEmpty() ? meta.codec : meta.originalCodec);
                }
                if (pm != null && !pm.codec.isEmpty()) {
                    if (ac.isEmpty() || ("DTS".equals(ac) && "DTS-HD".equals(pm.codec))) {
                        ac = pm.codec;
                    }
                }

                String rawAtmosCheck = ((td.name != null ? td.name : "") + " "
                        + (meta != null && meta.codec != null ? meta.codec : "") + " "
                        + (meta != null && meta.originalCodec != null ? meta.originalCodec : "") + " "
                        + metaDesc + " " + base).toLowerCase(Locale.ROOT);
                boolean isAtmos = (pm != null && pm.isAtmos)
                        || rawAtmosCheck.contains("atmos")
                        || rawAtmosCheck.contains("joc")
                        || rawAtmosCheck.contains("ec+3");

                int chCount = (meta != null && meta.channels > 0) ? meta.channels : (pm != null ? pm.channels : 0);
                int br = (meta != null && meta.bitrate > 0) ? meta.bitrate : (pm != null ? pm.bitrate : 0);

                StringBuilder extra = new StringBuilder();
                if (!ac.isEmpty()) extra.append(ac);
                if (isAtmos) {
                    if (extra.length() > 0) extra.append(" ");
                    extra.append("Atmos");
                }
                String ch = channelsTag(chCount);
                if (!ch.isEmpty()) {
                    if (extra.length() > 0) extra.append(" ");
                    extra.append(ch);
                }
                if (br > 0) {
                    if (extra.length() > 0) extra.append(" ");
                    extra.append(br / 1000).append("k");
                }
                if (!lang.isEmpty() && !containsLangHint(base, lang)) {
                    if (extra.length() > 0) extra.append(" ");
                    extra.append(lang.toUpperCase(Locale.ROOT));
                }
                if (extra.length() > 0) {
                    base = base + "  (" + extra.toString() + ")";
                }
                audioItems.add(new TrackItem(td.id, base, td.id == curAudio, true));
                audioPos++;
            }
        }
        if (audioItems.isEmpty()) {
            audioItems.add(new TrackItem(-1, "Brak dodatkowych ścieżek audio", false, false));
        } else {
            audioItems.add(new TrackItem(-1, "Wyłącz dźwięk (brak ścieżki)", curAudio == -1, true));
        }
        if (!customAudioMode) {
            boolean isPcm = "pcm".equals(audioOutputMode);
            boolean isHd = "hd".equals(audioOutputMode);
            audioItems.add(new TrackItem(-100, "[TRYB] Audio: Auto ARC (AC3 / E-AC3 / DTS Core)", !isPcm && !isHd, true));
            audioItems.add(new TrackItem(-102, "[TRYB] Audio: HD Bitstream (eARC: +DTS-HD / TrueHD)", isHd, true));
            audioItems.add(new TrackItem(-101, "[TRYB] Audio: PCM (dekodowanie SW)", isPcm, true));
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
            int subPos = 0;
            for (MediaPlayer.TrackDescription td : sTracks) {
                if (td == null || td.id == -1) continue;
                IMedia.Track meta = (td.id >= 0) ? subMetaById.get(td.id) : null;
                if (meta == null && subPos < subMetaList.size()) {
                    meta = subMetaList.get(subPos);
                }
                ProbedTrack pm = (pSubSnap != null && subPos < pSubSnap.size()) ? pSubSnap.get(subPos) : null;

                String lang = (pm != null && !pm.language.isEmpty()) ? pm.language
                        : ((meta != null && meta.language != null && !meta.language.trim().isEmpty()
                            && !"und".equalsIgnoreCase(meta.language.trim())) ? meta.language.trim() : "");
                String cleanTd = cleanVlcTrackName(td.name);
                String metaDesc = (meta != null && meta.description != null) ? meta.description.trim() : "";

                String base;
                if (pm != null && !pm.label.isEmpty()) {
                    base = pm.label;
                } else if (!metaDesc.isEmpty()) {
                    base = metaDesc;
                } else if (!cleanTd.isEmpty()) {
                    base = cleanTd;
                } else if (!lang.isEmpty()) {
                    base = lang.toUpperCase(Locale.ROOT);
                } else {
                    base = "Napisy #" + (subPos + 1);
                }

                String sc = "";
                if (meta != null) {
                    sc = mapCodecName(meta.codec != null && !meta.codec.isEmpty() ? meta.codec : meta.originalCodec);
                }
                if (sc.isEmpty() && pm != null && !pm.codec.isEmpty()) {
                    sc = pm.codec;
                }

                StringBuilder extra = new StringBuilder();
                if (!sc.isEmpty()) extra.append(sc);
                if (!lang.isEmpty() && !containsLangHint(base, lang)) {
                    if (extra.length() > 0) extra.append(" ");
                    extra.append(lang.toUpperCase(Locale.ROOT));
                }
                if (extra.length() > 0) {
                    base = base + "  (" + extra.toString() + ")";
                }
                foundSubs.add(new TrackItem(td.id, base, td.id == curSub, true));
                subPos++;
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
            if (it.selectable && it.id >= 0) audioRealCount++;
        }
        int subRealCount = 0;
        for (TrackItem it : subItems) {
            if (it.selectable && it.id >= 0) subRealCount++;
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
        setTrackMenuOpenState(true);
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureInitUi(activity);
                    if (mediaPlayer == null || !active) {
                        setTrackMenuOpenState(false);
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
                        if (list.get(i).active && list.get(i).id >= -1) {
                            trackSelIdx = i;
                            break;
                        }
                    }
                    applySkinStyleUi(activity);
                    renderTrackMenuUi(activity);
                    trackPanel.setVisibility(View.VISIBLE);
                    trackPanel.bringToFront();
                } catch (Throwable t) {
                    setTrackMenuOpenState(false);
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
        setTrackMenuOpenState(true);
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureInitUi(activity);
                    if (mediaPlayer == null || !active) {
                        setTrackMenuOpenState(false);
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
                        setTrackMenuOpenState(false);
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
                    setTrackMenuOpenState(false);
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
        setTrackMenuOpenState(false);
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
                    if (list.get(i).active && list.get(i).id >= -1) {
                        trackSelIdx = i;
                        break;
                    }
                }
                renderTrackMenuUi(activity);
            }
        });
    }

    private static void reopenCurrentStreamUi(final int overrideAudioTrack, final String toastMsg) {
        final String recUrl = currentUrl;
        if (recUrl == null || recUrl.isEmpty() || !active) {
            return;
        }
        long resumeMs = 0L;
        if (vodMode && mediaPlayer != null) {
            try {
                long cur = mediaPlayer.getTime();
                if (cur > 0L) resumeMs = cur;
            } catch (Throwable ignored) {
            }
        }
        int curAud = -2;
        int curSub = -2;
        if (mediaPlayer != null) {
            try { curAud = mediaPlayer.getAudioTrack(); } catch (Throwable ignored) {}
            try { curSub = mediaPlayer.getSpuTrack(); } catch (Throwable ignored) {}
        }
        pendingRestoreAudioTrack = (overrideAudioTrack != -2) ? overrideAudioTrack : ((curAud >= -1) ? curAud : -2);
        pendingRestoreSubTrack = (curSub >= -1) ? curSub : -2;
        pendingSeekMs = (resumeMs >= 1000L) ? resumeMs : -1L;
        forceReopenOnce = true;
        currentStreamAudioMode = "";
        final boolean savedFs = inFullscreen;
        final boolean savedDeint = streamDeintPipeline;
        if (toastMsg != null && !toastMsg.isEmpty()) {
            showTopPillUi(toastMsg, 2800);
        }
        playWithOptions(recUrl, 0.0, 0.0, 1.0, 1.0, savedFs, savedDeint);
    }

    public static void confirmTrackMenu() {
        final Activity activity = getActivity();
        if (activity == null || !trackMenuOpen) return;
        final boolean wasCustomAudio = customAudioMode;
        setTrackMenuOpenState(false);
        customAudioMode = false;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                boolean reopened = false;
                try {
                    List<TrackItem> list = (trackTab == 0) ? audioItems : subItems;
                    if (mediaPlayer != null && trackSelIdx >= 0 && trackSelIdx < list.size()) {
                        TrackItem item = list.get(trackSelIdx);
                        if (item.selectable) {
                            if (trackTab == 0) {
                                if (item.id == -100 || item.id == -101 || item.id == -102) {
                                    String newMode = (item.id == -101) ? "pcm" : ((item.id == -102) ? "hd" : "auto");
                                    if (!newMode.equals(audioOutputMode)) {
                                        audioOutputMode = newMode;
                                        reopened = true;
                                        String toastTxt = "pcm".equals(newMode)
                                                ? "AUDIO: PCM (dekodowanie SW)"
                                                : ("hd".equals(newMode)
                                                    ? "AUDIO: HD Bitstream (eARC: +DTS-HD / TrueHD)"
                                                    : "AUDIO: Auto ARC (AC3 / E-AC3 / DTS Core)");
                                        reopenCurrentStreamUi(-2, toastTxt);
                                    } else {
                                        showTopPillUi("TRYB AUDIO: już aktywny", 1800);
                                    }
                                } else if (wasCustomAudio) {
                                    if (item.id >= 0) {
                                        pendingCustomAudioId = item.id;
                                        showTopPillUi("AUDIO: " + item.label, 2800);
                                    }
                                } else {
                                    int curAud = -2;
                                    try { curAud = mediaPlayer.getAudioTrack(); } catch (Throwable ignored) {}
                                    if (item.id == curAud) {
                                        showTopPillUi("AUDIO: już aktywna", 1600);
                                    } else if (!"pcm".equals(audioOutputMode) && item.id >= 0) {
                                        // Czysty restart strumienia z :audio-track-id=X zapobiega rozjazdowi A/V
                                        // przy przejściu PCM <-> AC-3 5.1 passthrough (SAT) oraz 10s przycięciu AudioTrack w MKV
                                        reopened = true;
                                        reopenCurrentStreamUi(item.id, "AUDIO: " + item.label);
                                    } else {
                                        mediaPlayer.setAudioTrack(item.id);
                                        showTopPillUi("AUDIO: " + item.label, 2800);
                                    }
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
                    if (!reopened) {
                        refreshDynamicInfobarUi();
                    }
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
            List<IMedia.AudioTrack> diagAudioList = new ArrayList<IMedia.AudioTrack>();
            int audioCount = 0;
            int subCount = 0;
            int selAudioId = -1;
            int selAudioPos = -1;
            int selSubId = -1;
            int selVideoId = -1;
            try {
                selAudioId = mediaPlayer.getAudioTrack();
                selSubId = mediaPlayer.getSpuTrack();
                selVideoId = mediaPlayer.getVideoTrack();
                if (selAudioId != -1) {
                    MediaPlayer.TrackDescription[] aDesc = mediaPlayer.getAudioTracks();
                    if (aDesc != null) {
                        int p = 0;
                        for (MediaPlayer.TrackDescription td : aDesc) {
                            if (td == null || td.id == -1) continue;
                            if (td.id == selAudioId) {
                                selAudioPos = p;
                                break;
                            }
                            p++;
                        }
                    }
                }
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
                        diagAudioList.add(at);
                        if (firstAt == null) firstAt = at;
                        if (at.id >= 0 && at.id == selAudioId) activeAt = at;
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
                if (selAudioPos >= 0 && selAudioPos < diagAudioList.size()) {
                    activeAt = diagAudioList.get(selAudioPos);
                } else {
                    activeAt = firstAt;
                }
            }
            List<ProbedTrack> pAudDiag = probedAudioTracks;
            ProbedTrack activePm = null;
            if (selAudioId != -1 && pAudDiag != null && !pAudDiag.isEmpty()) {
                int pmIdx = (selAudioPos >= 0 && selAudioPos < pAudDiag.size()) ? selAudioPos : 0;
                activePm = pAudDiag.get(pmIdx);
                if (audioCount < pAudDiag.size()) audioCount = pAudDiag.size();
            }
            List<ProbedTrack> pSubDiag = probedSubTracks;
            if (pSubDiag != null && subCount < pSubDiag.size()) {
                subCount = pSubDiag.size();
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
                String bestHdr = "";
                if (lowVc.contains("dvhe") || lowVc.contains("dvh1")) {
                    currentStreamHasDv = true;
                    bestHdr = "Dolby Vision";
                }
                if (hdrPriority(probedVideoHdrTag) > hdrPriority(bestHdr)) {
                    bestHdr = probedVideoHdrTag;
                }
                if (hdrPriority(sniffedHdrTag) > hdrPriority(bestHdr)) {
                    bestHdr = sniffedHdrTag;
                }
                if (bestHdr.isEmpty() && !sniffedSdrConfirmed && sniffedBt2020 && (vh >= 2000 || vw >= 3600) && vc.contains("HEVC")) {
                    bestHdr = "HDR";
                }
                bestHdr = resolveEffectiveHdrTag(bestHdr);
                lastHdrTag = bestHdr;
                if (badgeHdr && !lastHdrTag.isEmpty()) {
                    sb.append("  •  ").append(lastHdrTag);
                }
                int vbr = (vt != null && vt.bitrate > 0) ? vt.bitrate : codecTrack.bitrate;
                if (vbr > 0) {
                    sb.append(String.format(Locale.US, " (%.1f Mbps)", vbr / 1000000.0));
                }
            }

            if (activeAt != null || activePm != null) {
                StringBuilder ab = new StringBuilder();
                String ac = (activeAt != null)
                        ? mapCodecName(activeAt.codec != null && !activeAt.codec.isEmpty() ? activeAt.codec : activeAt.originalCodec)
                        : "";
                if (activePm != null && !activePm.codec.isEmpty()) {
                    if (ac.isEmpty() || ("DTS".equals(ac) && "DTS-HD".equals(activePm.codec))) {
                        ac = activePm.codec;
                    }
                }
                if (!ac.isEmpty()) ab.append(ac);
                int chCnt = (activeAt != null && activeAt.channels > 0) ? activeAt.channels : (activePm != null ? activePm.channels : 0);
                String ch = channelsTag(chCnt);
                if (!ch.isEmpty()) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(ch);
                }
                if (activeAt != null && activeAt.rate > 0) {
                    if (ab.length() > 0) ab.append(" ");
                    ab.append(String.format(Locale.US, "%.0f kHz", activeAt.rate / 1000.0));
                }
                int aBr = (activeAt != null && activeAt.bitrate > 0) ? activeAt.bitrate : (activePm != null ? activePm.bitrate : 0);
                if (aBr > 0) {
                    ab.append(" ").append(aBr / 1000).append("k");
                }
                String aLang = (activeAt != null && activeAt.language != null && !activeAt.language.trim().isEmpty())
                        ? activeAt.language.trim() : (activePm != null ? activePm.language : "");
                if (aLang != null && !aLang.isEmpty() && !"und".equalsIgnoreCase(aLang)) {
                    ab.append(" [").append(aLang.toUpperCase(Locale.ROOT)).append("]");
                }
                if (audioCount > 1) {
                    ab.append(" (").append(audioCount).append(" aud)");
                }
                String rawAc = ((activeAt != null && activeAt.codec != null ? activeAt.codec : "") + " "
                        + (activeAt != null && activeAt.originalCodec != null ? activeAt.originalCodec : "") + " "
                        + (activeAt != null && activeAt.description != null ? activeAt.description : "") + " "
                        + (activePm != null ? activePm.label : "")).toLowerCase(Locale.ROOT);
                boolean isAtmos = (activePm != null && activePm.isAtmos)
                        || (!sniffedAtmosTag.isEmpty() && ("E-AC3".equals(ac) || "TrueHD".equals(ac)))
                        || rawAc.contains("atmos") || rawAc.contains("joc") || rawAc.contains("ec+3");
                lastAtmosTag = isAtmos ? "ATMOS" : "";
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

        boxW = w;
        boxH = h;
        videoContainer.setLayoutParams(lp);
        videoContainer.setVisibility(View.VISIBLE);
        videoView.setVisibility(View.VISIBLE);
        if (subtitlesView != null) {
            subtitlesView.setVisibility(View.VISIBLE);
            subtitlesView.bringToFront();
        }
        int[] fitWh = updateVideoSurfaceLayoutUi();
        videoContainer.bringToFront();
        if (!fullscreen) {
            setTrackMenuOpenState(false);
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
        return fitWh;
    }

    public static void play(final String url, final double fx, final double fy, final double fw, final double fh, final boolean fullscreen) {
        playWithOptions(url, fx, fy, fw, fh, fullscreen, fullscreen);
    }

    private static void startPlaybackNowUi(final Activity activity, final int reqGen,
                                           final String url, final String uKey, final String reqMode,
                                           final double fx, final double fy, final double fw, final double fh,
                                           final boolean fullscreen, final boolean allowDeinterlace,
                                           final boolean wantDeint, final String targetDeintMode,
                                           final String targetAudioMode) {
        try {
            if (reqGen != playbackGen) {
                return;
            }
            ensureInitUi(activity);
            createFreshMediaPlayerUi(reqGen);
            if (mediaPlayer == null) {
                playbackState = -1;
                lastStatus = "VLC BŁĄD: brak instancji MediaPlayer";
                return;
            }

            int[] wh = applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);
            IVLCVout vout = mediaPlayer.getVLCVout();
            if (!vout.areViewsAttached()) {
                vout.setVideoView(videoView);
                if (subtitlesView != null) {
                    vout.setSubtitlesView(subtitlesView);
                }
                vout.attachViews(videoLayoutListener);
            }
            vout.setWindowSize(wh[0], wh[1]);

            currentUrl = url;
            streamDeintPipeline = wantDeint;
            currentStreamDeintMode = targetDeintMode;
            currentStreamAudioMode = targetAudioMode;
            lastStatus = "VLC: Łączenie...";
            String effectiveUrl = url;
            boolean isNfsBridge = url.startsWith("e2nfs://");
            boolean isE2iProxyPre = url.contains("/stream?ref=") || url.contains("/stream/");
            boolean isHlsPre = isHlsStreamUrl(url);
            boolean isDirectDvbPre = isDirectEnigmaDvbUrl(url);
            boolean isVodFilePre = isNfsBridge || vodMode || url.contains("/file?file=");
            boolean isBurstPre = !isVodFilePre && (isE2iProxyPre || isHlsPre || !isDirectDvbPre);
            uiHandler.removeCallbacks(vlcBitratePollRunnable);
            boolean isTsBridge = false;
            if (isNfsBridge) {
                NfsHttpBridge.stopActiveStreams();
                effectiveUrl = NfsHttpBridge.registerStream(url);
                Log.i(TAG, "VLC NFS bridge -> " + effectiveUrl);
            } else if (isDirectDvbPre && !vodMode) {
                try {
                    NfsHttpBridge.stopActiveStreams();
                    effectiveUrl = NfsHttpBridge.registerLiveTsStream(url, reqGen);
                    isTsBridge = true;
                    Log.i(TAG, "VLC DVB TS sniffer bridge -> " + effectiveUrl);
                } catch (Throwable bt) {
                    Log.w(TAG, "VLC DVB TS bridge fallback to direct URL", bt);
                    effectiveUrl = url;
                }
            }
            boolean isBridged = isNfsBridge || isTsBridge;
            resetBitrateMeter(isBurstPre, isBridged);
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
            if (pendingRestoreAudioTrack >= 0) {
                media.addOption(":audio-track-id=" + pendingRestoreAudioTrack);
                Log.i(TAG, "Opening stream with initial :audio-track-id=" + pendingRestoreAudioTrack);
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
            if ("pcm".equals(targetAudioMode) || volume != 100) {
                mediaPlayer.setVolume(volume);
            }
            active = true;
            if (!isBridged) {
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                uiHandler.postDelayed(vlcBitratePollRunnable, BITRATE_BUCKET_MS);
            }
            if ((isNfsBridge || vodMode) && !vodProbeCompleted) {
                startVodTrackProbeAsync(url, reqGen);
            }
        } catch (Throwable t) {
            playbackState = -1;
            lastStatus = "VLC WYJĄTEK: " + t.getClass().getSimpleName() + ": " + t.getMessage();
            Log.e(TAG, "play failed", t);
        }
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
        final String targetAudioMode = audioOutputMode;
        final boolean forceReopen = forceReopenOnce;
        forceReopenOnce = false;
        final boolean samePipeline = !forceReopen
                && (streamDeintPipeline == wantDeint)
                && targetDeintMode.equals(currentStreamDeintMode)
                && targetAudioMode.equals(currentStreamAudioMode);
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
                    afrWaitingForHdmi = false;
                    afrSawHdmiUnplug = false;
                    uiHandler.removeCallbacks(afrResumeRunnable);
                    ensureInitUi(activity);
                    boolean sameUrl = url.equals(currentUrl);
                    boolean samePlaying = !forceReopen
                            && sameUrl
                            && active
                            && mediaPlayer != null
                            && mediaPlayer.isPlaying()
                            && (streamDeintPipeline == wantDeint)
                            && targetDeintMode.equals(currentStreamDeintMode)
                            && targetAudioMode.equals(currentStreamAudioMode);
                    if (samePlaying) {
                        int[] wh = applyBoundsUi(activity, fx, fy, fw, fh, fullscreen);
                        IVLCVout vout = mediaPlayer.getVLCVout();
                        if (!vout.areViewsAttached()) {
                            vout.setVideoView(videoView);
                            if (subtitlesView != null) {
                                vout.setSubtitlesView(subtitlesView);
                            }
                            vout.attachViews(videoLayoutListener);
                        }
                        vout.setWindowSize(wh[0], wh[1]);
                        return;
                    }

                    if (!sameUrl) {
                        abortActiveProbe();
                        probedAudioTracks = Collections.emptyList();
                        probedSubTracks = Collections.emptyList();
                        probedVideoHdrTag = "";
                        probedVideoFps = 0.0;
                        vodProbeCompleted = false;
                        sniffedHdrTag = "";
                        sniffedAtmosTag = "";
                        sniffedBt2020 = false;
                        sniffedSdrConfirmed = false;
                        currentStreamHasDv = false;
                        currentStreamHasHdr10Plus = false;
                        currentStreamDvProfile = -1;
                        streamPmtInfo = "";
                        pendingRestoreAudioTrack = -2;
                        pendingRestoreSubTrack = -2;
                    }
                    setTrackMenuOpenState(false);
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
                    active = true;

                    boolean prevWasBridged = currentUrl != null
                            && (currentUrl.startsWith("e2nfs://") || isDirectEnigmaDvbUrl(currentUrl));
                    final CountDownLatch waitLatch = (mediaPlayer != null)
                            ? detachAndStopPlayerAsyncUi(prevWasBridged)
                            : activeCleanupLatch;
                    if (waitLatch != null && waitLatch.getCount() > 0L) {
                        Thread waiter = new Thread(new Runnable() {
                            @Override
                            public void run() {
                                boolean cleanStop = true;
                                try {
                                    cleanStop = waitLatch.await(1100L, TimeUnit.MILLISECONDS);
                                } catch (Throwable ignored) {
                                }
                                final boolean needFreshSurface = !cleanStop;
                                uiHandler.post(new Runnable() {
                                    @Override
                                    public void run() {
                                        if (reqGen != playbackGen) {
                                            return;
                                        }
                                        Activity actNow = getActivity();
                                        if (actNow == null) return;
                                        if (needFreshSurface) {
                                            recreateVideoSurfaceViewUi(actNow);
                                        }
                                        startPlaybackNowUi(actNow, reqGen, url, uKey, reqMode,
                                                fx, fy, fw, fh, fullscreen, allowDeinterlace,
                                                wantDeint, targetDeintMode, targetAudioMode);
                                    }
                                });
                            }
                        }, "VlcStartWait");
                        waiter.setDaemon(true);
                        waiter.start();
                    } else {
                        startPlaybackNowUi(activity, reqGen, url, uKey, reqMode,
                                fx, fy, fw, fh, fullscreen, allowDeinterlace,
                                wantDeint, targetDeintMode, targetAudioMode);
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
                        if (subtitlesView != null) {
                            vout.setSubtitlesView(subtitlesView);
                        }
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
        setTrackMenuOpenState(false);
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                afrWaitingForHdmi = false;
                afrSawHdmiUnplug = false;
                afrPendingUrl = "";
                uiHandler.removeCallbacks(afrResumeRunnable);
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                resetBitrateMeter(false, false);
                try {
                    detachAndStopPlayerAsyncUi(true);
                    if (videoContainer != null) videoContainer.setVisibility(View.GONE);
                    if (videoView != null) videoView.setVisibility(View.GONE);
                    if (subtitlesView != null) subtitlesView.setVisibility(View.GONE);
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
                abortActiveProbe();
                probedAudioTracks = Collections.emptyList();
                probedSubTracks = Collections.emptyList();
                probedVideoHdrTag = "";
                probedVideoFps = 0.0;
                vodProbeCompleted = false;
                sniffedHdrTag = "";
                sniffedAtmosTag = "";
                sniffedBt2020 = false;
                sniffedSdrConfirmed = false;
                currentStreamHasDv = false;
                currentStreamHasHdr10Plus = false;
                currentStreamDvProfile = -1;
                streamPmtInfo = "";
                currentStreamAudioMode = "";
                pendingRestoreAudioTrack = -2;
                pendingRestoreSubTrack = -2;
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
        setTrackMenuOpenState(false);
        playbackGen++;
        playbackState = 0;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                afrWaitingForHdmi = false;
                afrSawHdmiUnplug = false;
                afrPendingUrl = "";
                uiHandler.removeCallbacks(afrResumeRunnable);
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
                    final LibVLC oldLib = libVlc;
                    libVlc = null;
                    detachAndStopPlayerAsyncUi(true, oldLib);
                    if (videoContainer != null) videoContainer.setVisibility(View.GONE);
                    if (videoView != null) videoView.setVisibility(View.GONE);
                    if (subtitlesView != null) subtitlesView.setVisibility(View.GONE);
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
                abortActiveProbe();
                probedAudioTracks = Collections.emptyList();
                probedSubTracks = Collections.emptyList();
                probedVideoHdrTag = "";
                probedVideoFps = 0.0;
                vodProbeCompleted = false;
                sniffedHdrTag = "";
                sniffedAtmosTag = "";
                sniffedBt2020 = false;
                sniffedSdrConfirmed = false;
                currentStreamHasDv = false;
                currentStreamHasHdr10Plus = false;
                currentStreamDvProfile = -1;
                streamPmtInfo = "";
                currentStreamAudioMode = "";
                pendingRestoreAudioTrack = -2;
                pendingRestoreSubTrack = -2;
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
        setTrackMenuOpenState(false);
        playbackGen++;
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                afrWaitingForHdmi = false;
                afrSawHdmiUnplug = false;
                afrPendingUrl = "";
                uiHandler.removeCallbacks(afrResumeRunnable);
                uiHandler.removeCallbacks(hideInfobarRunnable);
                uiHandler.removeCallbacks(infobarTickRunnable);
                uiHandler.removeCallbacks(hideTopPillRunnable);
                uiHandler.removeCallbacks(hudTickRunnable);
                uiHandler.removeCallbacks(vlcBitratePollRunnable);
                uiHandler.removeCallbacks(hideQuickZapRunnable);
                resetBitrateMeter(false, false);
                try {
                    abortActiveProbe();
                    final LibVLC oldLib = libVlc;
                    libVlc = null;
                    detachAndStopPlayerAsyncUi(true, oldLib);
                    Thread sh = new Thread(new Runnable() {
                        @Override
                        public void run() {
                            try { NfsHttpBridge.shutdown(); } catch (Throwable ignored) {}
                        }
                    }, "NfsShutdown");
                    sh.setDaemon(true);
                    sh.start();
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
                }, 180L);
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
    private static volatile String hdrPlaybackMode = "auto";     // "auto" (DV/HDR10+) | "dv_only" (usuń HDR10+ SEI) | "hdr10" (HEVC bez DV)
    private static volatile String audioDecodeMode = "auto";     // "auto" (Passthrough/Atmos) | "pcm_ffmpeg"
    private static volatile boolean currentStreamHasDv = false;
    private static volatile boolean currentStreamHasHdr10Plus = false;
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
    private static volatile boolean displayHdrCapsKnown = false;
    private static volatile boolean displaySupportsDv = false;
    private static volatile boolean displaySupportsHdr10 = false;
    private static volatile boolean displaySupportsHlg = false;
    private static volatile boolean displaySupportsHdr10Plus = false;
    private static volatile String lastDisplayHdrCapsSig = "";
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
        if ("HLG".equals(tag) || "HLG (SDR)".equals(tag)) return 3;
        if ("HDR".equals(tag)) return 1;
        return 1;
    }

    private static void refreshDisplayHdrCapabilitiesUi(Activity activity) {
        if (activity == null || Build.VERSION.SDK_INT < 24) {
            return;
        }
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
                Display.HdrCapabilities caps = disp.getHdrCapabilities();
                int[] types = (caps != null) ? caps.getSupportedHdrTypes() : null;
                boolean dv = false, hdr10 = false, hlg = false, hdr10p = false;
                if (types != null) {
                    for (int t : types) {
                        if (t == 1) dv = true;
                        else if (t == 2) hdr10 = true;
                        else if (t == 3) hlg = true;
                        else if (t == 4) hdr10p = true;
                    }
                }
                displaySupportsDv = dv;
                displaySupportsHdr10 = hdr10;
                displaySupportsHlg = hlg;
                displaySupportsHdr10Plus = hdr10p;
                displayHdrCapsKnown = true;
                String sig = Arrays.toString(types);
                if (!sig.equals(lastDisplayHdrCapsSig)) {
                    lastDisplayHdrCapsSig = sig;
                    Log.i(TAG, "Display HDR capabilities: types=" + sig
                            + " (DV=" + dv + ", HDR10=" + hdr10 + ", HLG=" + hlg + ", HDR10+=" + hdr10p + ")");
                }
            }
        } catch (Throwable t) {
            Log.w(TAG, "refreshDisplayHdrCapabilitiesUi failed", t);
        }
    }

    // Telewizory Philips / TPV (procesor P5 / MediaTek) w trybie Auto dla hybrydowych plików DV + HDR10+
    // zawsze przełączają panel na HDR10+ Adaptive zamiast Dolby Vision
    private static boolean prefersHdr10PlusOverDvInAuto() {
        String mfg = Build.MANUFACTURER != null ? Build.MANUFACTURER.toLowerCase(Locale.ROOT) : "";
        String brand = Build.BRAND != null ? Build.BRAND.toLowerCase(Locale.ROOT) : "";
        String model = Build.MODEL != null ? Build.MODEL.toLowerCase(Locale.ROOT) : "";
        return mfg.contains("tpv") || mfg.contains("philips")
                || brand.contains("philips") || model.contains("philips");
    }

    private static String resolveEffectiveHdrTag(String rawDetHdr) {
        String tag = (rawDetHdr != null) ? rawDetHdr : "";
        boolean noDvCap = displayHdrCapsKnown && !displaySupportsDv;
        boolean noHdr10PlusCap = displayHdrCapsKnown && !displaySupportsHdr10Plus && !prefersHdr10PlusOverDvInAuto();

        if ("hdr10".equals(hdrPlaybackMode) && currentStreamDvProfile != 5) {
            if ((currentStreamHasHdr10Plus || "HDR10+".equals(tag)) && !noHdr10PlusCap) {
                return "HDR10+";
            }
            return "HDR10";
        }
        if ("dv_only".equals(hdrPlaybackMode) && currentStreamHasDv) {
            return "Dolby Vision";
        }
        if ("auto".equals(hdrPlaybackMode) && currentStreamHasDv) {
            if (noDvCap && currentStreamDvProfile != 5) {
                if (currentStreamHasHdr10Plus && !noHdr10PlusCap) {
                    return "HDR10+";
                }
                return "HDR10";
            }
            if (currentStreamDvProfile != 7 && currentStreamHasHdr10Plus && prefersHdr10PlusOverDvInAuto() && !noHdr10PlusCap) {
                return "HDR10+";
            }
            return "Dolby Vision";
        }
        if (currentStreamHasHdr10Plus) {
            if (noHdr10PlusCap) {
                return "HDR10";
            }
            if (hdrPriority("HDR10+") > hdrPriority(tag)) {
                return "HDR10+";
            }
        }
        if ("HDR10+".equals(tag) && noHdr10PlusCap) {
            return "HDR10";
        }
        if ("HLG".equals(tag) && displayHdrCapsKnown && !displaySupportsHlg) {
            return "HLG (SDR)";
        }
        return tag;
    }

    private static void publishSniffedHdr(final int gen, final String tag) {
        if (gen != playbackGen || tag == null || tag.isEmpty()) return;
        boolean hdr10pOverride = "HDR10+".equals(tag) && currentStreamHasHdr10Plus;
        if (!hdr10pOverride && hdrPriority(tag) <= hdrPriority(sniffedHdrTag)) return;
        if (hdrPriority(tag) > hdrPriority(sniffedHdrTag)) {
            sniffedHdrTag = tag;
        }
        String baseTag = (hdrPriority(tag) > hdrPriority(lastHdrTag)) ? tag : lastHdrTag;
        lastHdrTag = resolveEffectiveHdrTag(baseTag);
        Log.i(TAG, "Live bitstream HDR detected: " + tag + " (effective=" + lastHdrTag + ")");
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
                        if (gen == playbackGen) currentStreamHasHdr10Plus = true;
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

    private static String scanHevcCsdForHdr(byte[] csd, int gen) {
        if (csd == null || csd.length < 6) return "";
        String best = "";
        try {
            boolean isAnnexB = (csd[0] == 0 && csd[1] == 0
                    && (csd[2] == 1 || (csd[2] == 0 && csd[3] == 1)));
            if (isAnnexB) {
                int i = 0;
                int n = csd.length;
                while (i + 3 < n) {
                    int scLen = 0;
                    if (csd[i] == 0 && csd[i + 1] == 0) {
                        if (csd[i + 2] == 1) scLen = 3;
                        else if (csd[i + 2] == 0 && i + 3 < n && csd[i + 3] == 1) scLen = 4;
                    }
                    if (scLen == 0) { i++; continue; }
                    int ns = i + scLen;
                    int j = ns;
                    while (j + 3 < n) {
                        if (csd[j] == 0 && csd[j + 1] == 0 && (csd[j + 2] == 1 || (csd[j + 2] == 0 && csd[j + 3] == 1))) {
                            break;
                        }
                        j++;
                    }
                    int ne = (j + 3 < n) ? j : n;
                    int nl = ne - ns;
                    if (nl >= 3) {
                        int nt = ((csd[ns] & 0xFF) >> 1) & 0x3F;
                        if (nt == 33 || nt == 39 || nt == 40) {
                            byte[] copy = Arrays.copyOfRange(csd, ns, ne);
                            String r = (nt == 33) ? inspectHevcSpsForHdr(copy, nl, gen) : inspectHevcSeiForHdr(copy, nl, gen);
                            if (hdrPriority(r) > hdrPriority(best)) best = r;
                        }
                    }
                    i = ne;
                }
            } else if (csd.length >= 23 && (csd[0] & 0xFF) == 1) {
                int numArrays = csd[22] & 0xFF;
                int p = 23;
                for (int a = 0; a < numArrays && p + 3 <= csd.length; a++) {
                    int nt = csd[p] & 0x3F;
                    int numNalus = ((csd[p + 1] & 0xFF) << 8) | (csd[p + 2] & 0xFF);
                    p += 3;
                    for (int u = 0; u < numNalus && p + 2 <= csd.length; u++) {
                        int nl = ((csd[p] & 0xFF) << 8) | (csd[p + 1] & 0xFF);
                        p += 2;
                        if (nl <= 0 || p + nl > csd.length) break;
                        if ((nt == 33 || nt == 39 || nt == 40) && nl >= 3) {
                            byte[] copy = Arrays.copyOfRange(csd, p, p + nl);
                            String r = (nt == 33) ? inspectHevcSpsForHdr(copy, nl, gen) : inspectHevcSeiForHdr(copy, nl, gen);
                            if (hdrPriority(r) > hdrPriority(best)) best = r;
                        }
                        p += nl;
                    }
                }
            }
        } catch (Throwable ignored) {
        }
        return best;
    }

    // === Konwerter Dolby Vision RPU Profile 7 -> Profile 8.1 (ETSI GS CCM 001 / mode 2) ===
    private static int crc32Mpeg2(byte[] data, int off, int len) {
        int crc = 0xFFFFFFFF;
        int end = off + len;
        for (int i = off; i < end; i++) {
            crc ^= ((data[i] & 0xFF) << 24);
            for (int b = 0; b < 8; b++) {
                if ((crc & 0x80000000) != 0) {
                    crc = (crc << 1) ^ 0x04C11DB7;
                } else {
                    crc <<= 1;
                }
            }
        }
        return crc;
    }

    private static class RpuBitReader {
        final byte[] d;
        final int baseOff;
        final int totalBits;
        int pos = 0;

        RpuBitReader(byte[] data, int off, int len) {
            this.d = data;
            this.baseOff = off;
            this.totalBits = len * 8;
        }

        int readBits(int n) {
            if (n <= 0) return 0;
            if (pos + n > totalBits) throw new IllegalStateException("eof");
            int v = 0;
            for (int i = 0; i < n; i++) {
                int bi = baseOff + (pos >> 3);
                int sh = 7 - (pos & 7);
                v = (v << 1) | ((d[bi] >> sh) & 1);
                pos++;
            }
            return v;
        }

        void skipBits(int n) {
            if (n <= 0) return;
            if (pos + n > totalBits) throw new IllegalStateException("eof");
            pos += n;
        }

        int readUe() {
            int z = 0;
            while (readBits(1) == 0) {
                z++;
                if (z > 30) throw new IllegalStateException("ue");
            }
            if (z == 0) return 0;
            return ((1 << z) - 1) + readBits(z);
        }

        int readSe() {
            int c = readUe();
            return ((c & 1) != 0) ? ((c + 1) >>> 1) : -(c >>> 1);
        }
    }

    private static class RpuBitWriter {
        private byte[] buf;
        private int bitLen = 0;

        RpuBitWriter(int capBytes) {
            buf = new byte[Math.max(64, capBytes)];
        }

        private void ensureByte(int byteIdx) {
            if (byteIdx >= buf.length) {
                buf = Arrays.copyOf(buf, buf.length * 2);
            }
        }

        void writeBit(int b) {
            int bi = bitLen >> 3;
            ensureByte(bi);
            if ((bitLen & 7) == 0) {
                buf[bi] = 0;
            }
            if ((b & 1) != 0) {
                buf[bi] |= (byte) (1 << (7 - (bitLen & 7)));
            }
            bitLen++;
        }

        void writeBits(int val, int n) {
            for (int i = n - 1; i >= 0; i--) {
                writeBit((val >>> i) & 1);
            }
        }

        void writeUe(int val) {
            int v = val + 1;
            int nb = 32 - Integer.numberOfLeadingZeros(v);
            for (int i = 0; i < nb - 1; i++) writeBit(0);
            writeBits(v, nb);
        }

        void writeSe(int val) {
            int code = (val <= 0) ? (-2 * val) : (2 * val - 1);
            writeUe(code);
        }

        void byteAlign() {
            while ((bitLen & 7) != 0) {
                writeBit(0);
            }
        }

        int getByteLength() {
            byteAlign();
            return bitLen >> 3;
        }

        byte[] getBuffer() {
            return buf;
        }
    }

    private static boolean isValidDvExtLevel(int lvl) {
        return (lvl >= 1 && lvl <= 11) || lvl == 254 || lvl == 255;
    }

    // meta[0]=dmHdrEndBit, meta[1]=v1AlignStyle (0=none, 1=once before loop, 2=before each),
    // meta[2]=numExt1, meta[3]=v2StartBit (-1 if no CMv4.0), meta[4]=v2AlignStyle (0/1/2), meta[5]=numExt2
    private static boolean verifyDmPayloadAtBit(byte[] body, int bodyOff, int bodyLen, int dmBitPos, int[] meta) {
        try {
            RpuBitReader br = new RpuBitReader(body, bodyOff, bodyLen);
            br.pos = dmBitPos;
            int aff = br.readUe();
            int cur = br.readUe();
            int srf = br.readUe();
            if (aff > 15 || cur > 15 || srf > 1) return false;
            // 9*16 + 3*32 + 9*16 = 384 bity macierzy YCC->RGB + RGB->LMS
            if (br.pos + 384 + 16 + 16 + 16 + 32 + 5 + 2 + 2 + 2 + 12 + 12 + 10 > br.totalBits) return false;
            br.skipBits(384);
            int eotf = br.readBits(16);
            int p0 = br.readBits(16);
            int p1 = br.readBits(16);
            int p2 = br.readBits(32);
            int bdepth = br.readBits(5);
            int cs = br.readBits(2);
            int cf = br.readBits(2);
            int fr = br.readBits(2);
            int minPq = br.readBits(12);
            int maxPq = br.readBits(12);
            br.skipBits(10); // source_diagonal
            if (eotf != 0xFFFF || p0 != 0 || p1 != 0 || p2 != 0) return false;
            if (bdepth != 8 && bdepth != 10 && bdepth != 12 && bdepth != 14 && bdepth != 16) return false;
            if (cs > 2 || cf > 2 || fr > 2 || maxPq <= minPq) return false;
            int numExt1 = br.readUe();
            if (numExt1 < 0 || numExt1 > 32) return false;
            int hdrEnd = br.pos;
            meta[0] = hdrEnd;
            meta[2] = numExt1;
            meta[3] = -1;
            meta[4] = 0;
            meta[5] = 0;

            if (numExt1 == 0) {
                int rem0 = br.totalBits - hdrEnd;
                if (rem0 >= 0 && rem0 <= 7) {
                    meta[1] = 0;
                    return true;
                }
            }

            // Próba DM v1 (alignStyle=1: standard ETSI/dovi_tool raz przed pętlą; alignStyle=2: przed każdym blokiem)
            int maxStyle1 = (numExt1 == 0) ? 0 : 2;
            int minStyle1 = (numExt1 == 0) ? 0 : 1;
            for (int style1 = minStyle1; style1 <= maxStyle1; style1++) {
                RpuBitReader er = new RpuBitReader(body, bodyOff, bodyLen);
                er.pos = hdrEnd;
                boolean ok1 = true;
                try {
                    if (style1 == 1) {
                        while ((er.pos & 7) != 0) er.skipBits(1);
                    }
                    for (int k = 0; k < numExt1; k++) {
                        if (style1 == 2) {
                            while ((er.pos & 7) != 0) er.skipBits(1);
                        }
                        int blkLen = er.readUe();
                        int blkLvl = er.readBits(8);
                        if (blkLen < 0 || blkLen > 2048 || !isValidDvExtLevel(blkLvl)) {
                            ok1 = false;
                            break;
                        }
                        int payloadBits = blkLen * 8;
                        if (er.pos + payloadBits > er.totalBits) {
                            ok1 = false;
                            break;
                        }
                        er.skipBits(payloadBits);
                    }
                } catch (Throwable ignored) {
                    ok1 = false;
                }
                if (!ok1) continue;

                int rem1 = er.totalBits - er.pos;
                if (rem1 >= 0 && rem1 <= 7) {
                    meta[1] = style1;
                    meta[3] = -1;
                    meta[4] = 0;
                    meta[5] = 0;
                    return true;
                }

                // Opcjonalna druga grupa ext_blocks: CMv4.0 / DM v2.x (np. L254, L3, L8, L9, L10, L11)
                if (rem1 > 7) {
                    int afterV1Pos = er.pos;
                    for (int preAlign2 = 0; preAlign2 <= 1; preAlign2++) {
                        for (int style2 = 1; style2 <= 2; style2++) {
                            RpuBitReader er2 = new RpuBitReader(body, bodyOff, bodyLen);
                            er2.pos = afterV1Pos;
                            boolean ok2 = true;
                            try {
                                if (preAlign2 == 1) {
                                    while ((er2.pos & 7) != 0) er2.skipBits(1);
                                }
                                int v2Start = er2.pos;
                                int numExt2 = er2.readUe();
                                if (numExt2 < 1 || numExt2 > 32) {
                                    ok2 = false;
                                } else {
                                    if (style2 == 1) {
                                        while ((er2.pos & 7) != 0) er2.skipBits(1);
                                    }
                                    for (int k = 0; k < numExt2; k++) {
                                        if (style2 == 2) {
                                            while ((er2.pos & 7) != 0) er2.skipBits(1);
                                        }
                                        int blkLen = er2.readUe();
                                        int blkLvl = er2.readBits(8);
                                        if (blkLen < 0 || blkLen > 2048 || !isValidDvExtLevel(blkLvl)) {
                                            ok2 = false;
                                            break;
                                        }
                                        int payloadBits = blkLen * 8;
                                        if (er2.pos + payloadBits > er2.totalBits) {
                                            ok2 = false;
                                            break;
                                        }
                                        er2.skipBits(payloadBits);
                                    }
                                    if (ok2) {
                                        int rem2 = er2.totalBits - er2.pos;
                                        if (rem2 >= 0 && rem2 <= 7) {
                                            meta[1] = style1;
                                            meta[3] = v2Start;
                                            meta[4] = style2 | (preAlign2 << 4);
                                            meta[5] = numExt2;
                                            return true;
                                        }
                                    }
                                }
                            } catch (Throwable ignored) {
                            }
                        }
                    }
                }
            }
            return false;
        } catch (Throwable ignored) {
            return false;
        }
    }

    // Awaryjny skaner 80-bitowej sygnatury DM (FFFF 0000 0000 0000 0000) z pełną walidacją DM v1 + CMv4.0
    private static int scanDmBitPosFallback(byte[] body, int bodyOff, int bodyLen, int minBitPos, int[] meta) {
        int totalBits = bodyLen * 8;
        int minSigBit = Math.max(minBitPos + 3 + 384, 387);
        int maxSigBit = totalBits - (80 + 5 + 6 + 34);
        RpuBitReader probe = new RpuBitReader(body, bodyOff, bodyLen);
        for (int sigBit = minSigBit; sigBit <= maxSigBit; sigBit++) {
            probe.pos = sigBit;
            if (probe.readBits(16) != 0xFFFF) continue;
            if (probe.readBits(16) != 0) continue;
            if (probe.readBits(16) != 0) continue;
            if (probe.readBits(32) != 0) continue;
            // Cofnij o 384 bity macierzy + 3..15 bitów (aff/cur/srf)
            int matStart = sigBit - 384;
            for (int delta = 3; delta <= 15; delta++) {
                int cand = matStart - delta;
                if (cand < minBitPos) break;
                if (verifyDmPayloadAtBit(body, bodyOff, bodyLen, cand, meta)) {
                    return cand;
                }
            }
        }
        return -1;
    }

    private static String bytesToHexPrefix(byte[] arr, int off, int len, int maxBytes) {
        if (arr == null || len <= 0) return "";
        int n = Math.min(len, maxBytes);
        StringBuilder sb = new StringBuilder(n * 3);
        for (int i = 0; i < n; i++) {
            if (i > 0) sb.append(' ');
            sb.append(String.format(Locale.ROOT, "%02X", arr[off + i] & 0xFF));
        }
        return sb.toString();
    }

    private static void copyDmExtGroup(RpuBitReader dmR, RpuBitWriter bw, int numExt, int alignStyle) {
        if (numExt <= 0) return;
        if (alignStyle == 1) {
            while ((dmR.pos & 7) != 0) dmR.skipBits(1);
            bw.byteAlign();
        }
        for (int k = 0; k < numExt; k++) {
            if (alignStyle == 2) {
                while ((dmR.pos & 7) != 0) dmR.skipBits(1);
                bw.byteAlign();
            }
            int blkLen = dmR.readUe();
            int blkLvl = dmR.readBits(8);
            bw.writeUe(blkLen);
            bw.writeBits(blkLvl, 8);
            int pBits = blkLen * 8;
            for (int b = 0; b < pBits; b++) {
                bw.writeBit(dmR.readBits(1));
            }
        }
    }

    // Konwertuje NAL 62 (RPU Profile 7 -> Profile 8.1, zgodny z ETSI GS CCM 001 / dovi_tool -m 2 + CMv4.0).
    // Zwraca liczbę zapisanych bajtów lub -1 jeśli wejściowy NAL nie wymagał / nie przeszedł konwersji.
    // opcjonalny outDiag[0] otrzymuje opis konwersji lub przyczynę niepowodzenia (do jednorazowego logu).
    private static int convertP7RpuNalToP81(byte[] in, int scStart, int nalStart, int nalEnd,
                                            byte[] out, int outPos, boolean lengthPrefixed, String[] outDiag) {
        int payLen = nalEnd - (nalStart + 2);
        if (payLen < 12) {
            if (outDiag != null) outDiag[0] = "short_pay=" + payLen;
            return -1;
        }
        byte[] rbsp = stripHevcEpb(in, nalStart + 2, payLen);
        if (rbsp.length < 12 || (rbsp[0] & 0xFF) != 0x19) {
            if (outDiag != null) outDiag[0] = "bad_prefix=" + bytesToHexPrefix(rbsp, 0, rbsp.length, 8);
            return -1;
        }

        int end = rbsp.length;
        while (end > 1 && rbsp[end - 1] == 0x00) end--;
        if (end < 7 || (rbsp[end - 1] & 0xFF) != 0x80) {
            if (outDiag != null) outDiag[0] = "no_0x80_tail";
            return -1;
        }

        int bodyOff = 1;
        int bodyLen = end - 6;
        if (bodyLen < 6) {
            if (outDiag != null) outDiag[0] = "short_body=" + bodyLen;
            return -1;
        }

        int storedCrc = ((rbsp[end - 5] & 0xFF) << 24)
                | ((rbsp[end - 4] & 0xFF) << 16)
                | ((rbsp[end - 3] & 0xFF) << 8)
                | (rbsp[end - 2] & 0xFF);
        int calcCrc = crc32Mpeg2(rbsp, bodyOff, bodyLen);
        if (calcCrc != storedCrc) {
            if (outDiag != null) outDiag[0] = "crc_mismatch";
            return -1;
        }

        try {
            RpuBitReader br = new RpuBitReader(rbsp, bodyOff, bodyLen);
            int rpuType = br.readBits(6);
            if (rpuType != 2) {
                if (outDiag != null) outDiag[0] = "rpuType=" + rpuType;
                return -1;
            }
            int rpuFormat = br.readBits(11);
            int vdrRpuProfile = br.readBits(4);
            int vdrRpuLevel = br.readBits(4);
            int vdrSeqInfo = br.readBits(1);
            // Zgodnie z FFmpeg libavcodec/dovi_rpu.c:
            // vdr_rpu_profile == 0 to Profile 5; vdr_rpu_profile == 1 to Profile 4 / 7 / 8!
            // Profile 7: vdr_rpu_profile=1, el_srf=1, disable_residual=0
            // Profile 8.1: vdr_rpu_profile=1, el_srf=0, disable_residual=1
            if (vdrRpuProfile != 1 || vdrSeqInfo != 1) {
                if (outDiag != null) outDiag[0] = "prof=" + vdrRpuProfile + ",seq=" + vdrSeqInfo;
                return -1;
            }

            int chromaExp = br.readBits(1);
            int coefType = br.readBits(2);
            int coefDenom = (coefType == 0) ? br.readUe() : 0;
            if (coefType == 0 && (coefDenom < 1 || coefDenom > 23)) {
                if (outDiag != null) outDiag[0] = "coefDenom=" + coefDenom;
                return -1;
            }
            int normIdc = br.readBits(2);
            int fullRange = br.readBits(1);

            int blBd = 2, elBd = 2, vdrBd = 4, srfHint = 0, res3 = 0, elSrf = 0, disableRes = 1;
            if ((rpuFormat & 0x700) == 0) {
                blBd = br.readUe();
                elBd = br.readUe();
                vdrBd = br.readUe();
                srfHint = br.readBits(1);
                res3 = br.readBits(3);
                elSrf = br.readBits(1);
                disableRes = br.readBits(1);
            }
            int dmPresent = br.readBits(1);
            int usePrev = br.readBits(1);
            int prevId = (usePrev != 0) ? br.readUe() : 0;
            int afterHeaderPos = br.pos;

            // Jeśli RPU już jest czystym Profile 8.1 (vdr_rpu_profile=1, el_srf=0, disable_res=1), nie trzeba przepisywać
            if (elSrf == 0 && disableRes == 1) {
                if (outDiag != null) outDiag[0] = "already_p81";
                return -1;
            }

            int rpuId = 0;
            int dmBitPos = -1;
            boolean dmVerified = false;
            int[] dmMeta = new int[6];

            if (usePrev != 0) {
                dmBitPos = afterHeaderPos;
                if (dmPresent != 0) {
                    dmVerified = verifyDmPayloadAtBit(rbsp, bodyOff, bodyLen, dmBitPos, dmMeta);
                } else {
                    dmVerified = (br.totalBits - dmBitPos >= 0 && br.totalBits - dmBitPos <= 7);
                }
            } else {
                // Dokładny parser vdr_rpu_data_payload() zgodny bit-w-bit z FFmpeg libavcodec/dovi_rpu.c
                try {
                    rpuId = br.readUe();
                    br.readUe(); // mapping_color_space
                    br.readUe(); // mapping_chroma_format_idc
                    int blBits = blBd + 8;
                    int elBits = elBd + 8;
                    int coefBits = (coefType == 0) ? coefDenom : 32;
                    int[] numPivots = new int[3];
                    for (int c = 0; c < 3; c++) {
                        int np = br.readUe() + 2;
                        if (np < 2 || np > 9) throw new IllegalStateException("pivots");
                        numPivots[c] = np;
                        for (int i = 0; i < np; i++) br.skipBits(blBits);
                    }
                    boolean useNlq = ((rpuFormat & 0x700) == 0) && (disableRes == 0);
                    int nlqMethod = useNlq ? br.readBits(3) : 0;
                    int nx = br.readUe();
                    int ny = br.readUe();
                    if (nx > 8 || ny > 8) throw new IllegalStateException("parts");
                    for (int c = 0; c < 3; c++) {
                        for (int p = 0; p < numPivots[c] - 1; p++) {
                            int midc = br.readUe();
                            if (midc == 0) {
                                int po = br.readUe();
                                int lin = (po == 0) ? br.readBits(1) : 0;
                                if (po == 0 && lin == 1) {
                                    if (coefType == 0) br.readSe();
                                    br.skipBits(coefBits);
                                    if (p == numPivots[c] - 2) {
                                        if (coefType == 0) br.readSe();
                                        br.skipBits(coefBits);
                                    }
                                } else {
                                    for (int k = 0; k < po + 2; k++) {
                                        if (coefType == 0) br.readSe();
                                        br.skipBits(coefBits);
                                    }
                                }
                            } else if (midc == 1) {
                                int mo = br.readBits(2) + 1;
                                if (coefType == 0) br.readSe();
                                br.skipBits(coefBits);
                                for (int j = 0; j < mo; j++) {
                                    for (int k = 0; k < 7; k++) {
                                        if (coefType == 0) br.readSe();
                                        br.skipBits(coefBits);
                                    }
                                }
                            } else {
                                throw new IllegalStateException("midc");
                            }
                        }
                    }
                    if (useNlq) {
                        for (int c = 0; c < 3; c++) {
                            br.skipBits(elBits); // nlq_offset
                            if (coefType == 0) br.readUe();
                            br.skipBits(coefBits); // vdr_in_max
                            if (nlqMethod == 0) {
                                if (coefType == 0) br.readUe();
                                br.skipBits(coefBits); // slope
                                if (coefType == 0) br.readUe();
                                br.skipBits(coefBits); // threshold
                            }
                        }
                    }
                    int candPos = br.pos;
                    if (dmPresent == 0) {
                        if (br.totalBits - candPos >= 0 && br.totalBits - candPos <= 7) {
                            dmBitPos = candPos;
                            dmVerified = true;
                        }
                    } else if (verifyDmPayloadAtBit(rbsp, bodyOff, bodyLen, candPos, dmMeta)) {
                        dmBitPos = candPos;
                        dmVerified = true;
                    }
                } catch (Throwable ignored) {
                }

                // Awaryjny skaner 80-bitowej sygnatury DM (v1 + CMv4.0)
                if (dmPresent != 0 && !dmVerified) {
                    int fbPos = scanDmBitPosFallback(rbsp, bodyOff, bodyLen, afterHeaderPos, dmMeta);
                    if (fbPos >= 0) {
                        dmBitPos = fbPos;
                        dmVerified = true;
                    }
                }
            }

            if (dmBitPos < 0 || !dmVerified) {
                if (outDiag != null) {
                    outDiag[0] = "dm_not_found(prof=" + vdrRpuProfile + ",fmt=" + rpuFormat
                            + ",el=" + elSrf + ",dr=" + disableRes + ",body=" + bodyLen
                            + ",head=" + bytesToHexPrefix(rbsp, 0, rbsp.length, 16) + ")";
                }
                return -1;
            }

            // Zapis nowego RPU Profile 8.1 (100% zgodny z FFmpeg dovi_rpuenc.c / dovi_tool -m 2):
            // vdr_rpu_profile = 1, el_spatial_resampling_filter_flag = 0, disable_residual_flag = 1
            int outDenom = (coefType == 0 && coefDenom >= 13 && coefDenom <= 23) ? coefDenom : 23;
            RpuBitWriter bw = new RpuBitWriter(bodyLen + 64);
            bw.writeBits(2, 6);               // rpu_type = 2
            bw.writeBits(rpuFormat, 11);      // rpu_format (18)
            bw.writeBits(1, 4);               // vdr_rpu_profile = 1 (WYMAGANE dla Profile 8.1!)
            bw.writeBits(vdrRpuLevel, 4);     // vdr_rpu_level = 0
            bw.writeBits(1, 1);               // vdr_seq_info_present_flag = 1
            bw.writeBits(chromaExp, 1);       // chroma_resampling_explicit_filter_flag
            bw.writeBits(0, 2);               // coefficient_data_type = 0 (fixed)
            bw.writeUe(outDenom);             // coefficient_log2_denom
            bw.writeBits(normIdc, 2);         // vdr_rpu_normalized_idc
            bw.writeBits(0, 1);               // bl_video_full_range_flag = 0 (HDR10 limited)
            if ((rpuFormat & 0x700) == 0) {
                bw.writeUe(blBd);             // bl_bit_depth_minus8 (2 -> 10-bit)
                bw.writeUe(elBd);             // el_bit_depth_minus8 (2 -> 10-bit)
                bw.writeUe(vdrBd);            // vdr_bit_depth_minus8 (4 -> 12-bit)
                bw.writeBits(srfHint, 1);     // spatial_resampling_filter_hint_flag
                bw.writeBits(res3, 3);        // reserved_zero_3bits
                bw.writeBits(0, 1);           // el_spatial_resampling_filter_flag = 0 (Profile 8.1!)
                bw.writeBits(1, 1);           // disable_residual_flag = 1 (Profile 8.1!)
            }
            bw.writeBits(dmPresent, 1);
            bw.writeBits(usePrev, 1);
            if (usePrev != 0) {
                bw.writeUe(prevId);
            } else {
                bw.writeUe(rpuId);            // vdr_rpu_id
                bw.writeUe(0);                // mapping_color_space = 0
                bw.writeUe(0);                // mapping_chroma_format_idc = 0
                int blBits = blBd + 8;
                int maxBl = (1 << blBits) - 1;
                for (int c = 0; c < 3; c++) {
                    bw.writeUe(0);            // num_pivots_minus2 = 0 (2 pivoty)
                    bw.writeBits(0, blBits);  // pivot[0] = 0
                    bw.writeBits(maxBl, blBits); // delta pivot[1] = 1023
                }
                bw.writeUe(0);                // num_x_partitions_minus1 = 0
                bw.writeUe(0);                // num_y_partitions_minus1 = 0
                for (int c = 0; c < 3; c++) {
                    bw.writeUe(0);            // mapping_idc = 0 (POLY — bez mapping_param_pred_flag!)
                    bw.writeUe(0);            // poly_order_minus1 = 0 (order 1)
                    bw.writeBit(0);           // linear_interp_flag = 0
                    bw.writeSe(0);            // poly_coef_int[0] = 0
                    bw.writeBits(0, outDenom);// poly_coef[0] = 0
                    bw.writeSe(1);            // poly_coef_int[1] = 1
                    bw.writeBits(0, outDenom);// poly_coef[1] = 0
                }
            }

            boolean hasCmv40 = false;
            if (dmPresent != 0) {
                RpuBitReader dmR = new RpuBitReader(rbsp, bodyOff, bodyLen);
                dmR.pos = dmBitPos;
                int hdrBits = dmMeta[0] - dmBitPos;
                for (int i = 0; i < hdrBits; i++) {
                    bw.writeBit(dmR.readBits(1));
                }
                int style1 = dmMeta[1];
                int numExt1 = dmMeta[2];
                if (numExt1 > 0 && style1 > 0) {
                    copyDmExtGroup(dmR, bw, numExt1, style1);
                }
                int v2Start = dmMeta[3];
                if (v2Start >= 0) {
                    hasCmv40 = true;
                    int rawStyle2 = dmMeta[4];
                    int preAlign2 = (rawStyle2 >>> 4) & 1;
                    int style2 = rawStyle2 & 0x0F;
                    int numExt2 = dmMeta[5];
                    if (preAlign2 != 0) {
                        while ((dmR.pos & 7) != 0) dmR.skipBits(1);
                        bw.byteAlign();
                    }
                    int readNumExt2 = dmR.readUe();
                    bw.writeUe(readNumExt2);
                    copyDmExtGroup(dmR, bw, numExt2, style2);
                }
            }

            int outBodyLen = bw.getByteLength();
            byte[] outBody = bw.getBuffer();
            int outCrc = crc32Mpeg2(outBody, 0, outBodyLen);

            byte[] outRbsp = new byte[1 + outBodyLen + 4 + 1];
            outRbsp[0] = 0x19;
            System.arraycopy(outBody, 0, outRbsp, 1, outBodyLen);
            outRbsp[1 + outBodyLen] = (byte) ((outCrc >>> 24) & 0xFF);
            outRbsp[2 + outBodyLen] = (byte) ((outCrc >>> 16) & 0xFF);
            outRbsp[3 + outBodyLen] = (byte) ((outCrc >>> 8) & 0xFF);
            outRbsp[4 + outBodyLen] = (byte) (outCrc & 0xFF);
            outRbsp[5 + outBodyLen] = (byte) 0x80;

            int wp;
            if (lengthPrefixed) {
                wp = outPos + 4;
                out[wp++] = in[nalStart];
                out[wp++] = in[nalStart + 1];
            } else {
                int hdrLen = (nalStart + 2) - scStart;
                System.arraycopy(in, scStart, out, outPos, hdrLen);
                wp = outPos + hdrLen;
            }
            int zeros = 0;
            for (int i = 0; i < outRbsp.length; i++) {
                int b = outRbsp[i] & 0xFF;
                if (zeros >= 2 && (b == 0x00 || b == 0x01 || b == 0x02 || b == 0x03)) {
                    out[wp++] = 0x03;
                    zeros = 0;
                }
                out[wp++] = (byte) b;
                zeros = (b == 0) ? (zeros + 1) : 0;
            }
            if (lengthPrefixed) {
                int nalBytes = (wp - outPos) - 4;
                out[outPos] = (byte) ((nalBytes >>> 24) & 0xFF);
                out[outPos + 1] = (byte) ((nalBytes >>> 16) & 0xFF);
                out[outPos + 2] = (byte) ((nalBytes >>> 8) & 0xFF);
                out[outPos + 3] = (byte) (nalBytes & 0xFF);
            }
            int writtenTotal = wp - outPos;
            if (outDiag != null) {
                outDiag[0] = "ok(rpu=" + (nalEnd - scStart) + "->" + writtenTotal
                        + "B,p81_hdr=1/0/1,v1=" + dmMeta[2] + "/s" + dmMeta[1]
                        + ",cmv40=" + hasCmv40 + (hasCmv40 ? ("/v2=" + dmMeta[5]) : "") + ")";
            }
            return writtenTotal;
        } catch (Throwable t) {
            if (outDiag != null) outDiag[0] = "ex:" + t.getMessage();
            return -1;
        }
    }

    private static int parseDvProfile(String codecs) {
        if (codecs == null || codecs.isEmpty()) return -1;
        String low = codecs.trim().toLowerCase(Locale.ROOT);
        boolean dvPrefix = low.startsWith("dvhe.") || low.startsWith("dvh1.") || low.startsWith("dav1.")
                || low.startsWith("dvav.") || low.startsWith("dva1.");
        boolean hevcDvPrefix = low.startsWith("hev1.") || low.startsWith("hvc1.");
        if (!dvPrefix && !hevcDvPrefix) {
            return -1;
        }
        String[] parts = low.split("\\.");
        if (parts.length >= 2) {
            try {
                // Dla hev1.08.06 (Media3 DolbyVisionConfig) profil jest 2-cyfrowy (04..10)
                if (hevcDvPrefix && (parts.length != 3 || parts[1].length() != 2)) {
                    return -1;
                }
                int prof = Integer.parseInt(parts[1]);
                if (prof >= 1 && prof <= 20) {
                    return prof;
                }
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
        private final List<HdrFixingTrackOutput> trackOutputs = new ArrayList<HdrFixingTrackOutput>();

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
            trackOutputs.clear();
            delegate.init(new HdrFixingExtractorOutput(output, gen, allowVideoPatch, trackOutputs));
        }

        @Override
        public int read(ExtractorInput input, PositionHolder seekPosition) throws IOException {
            return delegate.read(input, seekPosition);
        }

        @Override
        public void seek(long position, long timeUs) {
            for (HdrFixingTrackOutput to : trackOutputs) {
                to.resetPendingFrame();
            }
            delegate.seek(position, timeUs);
        }

        @Override
        public void release() {
            for (HdrFixingTrackOutput to : trackOutputs) {
                to.resetPendingFrame();
            }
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
        private final List<HdrFixingTrackOutput> trackOutputs;

        HdrFixingExtractorOutput(ExtractorOutput delegate, int gen, boolean allowVideoPatch,
                                 List<HdrFixingTrackOutput> trackOutputs) {
            this.delegate = delegate;
            this.gen = gen;
            this.allowVideoPatch = allowVideoPatch;
            this.trackOutputs = trackOutputs;
        }

        @Override
        public TrackOutput track(int id, int type) {
            TrackOutput out = delegate.track(id, type);
            if (type == C.TRACK_TYPE_VIDEO || type == C.TRACK_TYPE_AUDIO) {
                HdrFixingTrackOutput wrapped = new HdrFixingTrackOutput(out, type, gen, allowVideoPatch);
                trackOutputs.add(wrapped);
                return wrapped;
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

        // Filtr ramkowy w trybie hybrydowym DV + HDR10+:
        // 0 = brak, 1 = wytnij HDR10+ SEI (B5 00 3C 00 01 -> czyste DV), 2 = wytnij DV RPU/EL NAL 62/63 (czyste HDR10/HDR10+)
        private static final int STRIP_NONE = 0;
        private static final int STRIP_HDR10_PLUS = 1;
        private static final int STRIP_DV_RPU = 2;
        private static final int STRIP_P7_TO_P81 = 3;
        private int stripMode = STRIP_NONE;
        private boolean loggedFrameStrip = false;
        private boolean lastRpuConverted = false;
        private boolean lastElStripped = false;
        private String lastRpuDiag = "";
        private boolean probeHdr10PlusOnly = false;
        private boolean hdr10PlusProbeDone = false;
        private int hdr10PlusProbeFrames = 0;
        private final byte[] hdr10pCarry = new byte[5];
        private int hdr10pCarryLen = 0;
        private byte[] frameBuf = null;
        private int frameLen = 0;
        private int[] segPart = new int[8];
        private int[] segOff = new int[8];
        private int[] segLen = new int[8];
        private int segCount = 0;
        private byte[] filteredBuf = null;
        private final ParsableByteArray frameOutPba = new ParsableByteArray();
        private static final int MAX_FILTER_FRAME_BYTES = 16 * 1024 * 1024;

        void resetPendingFrame() {
            frameLen = 0;
            segCount = 0;
            hdr10pCarryLen = 0;
        }

        private static boolean containsHdr10PlusAppSig(byte[] arr, int off, int len) {
            if (arr == null || len < 6) return false;
            int end = Math.min(arr.length, off + len) - 5;
            for (int i = off; i < end; i++) {
                if ((arr[i] & 0xFF) == 0xB5
                        && (arr[i + 1] & 0xFF) == 0x00
                        && (arr[i + 2] & 0xFF) == 0x3C
                        && (arr[i + 3] & 0xFF) == 0x00
                        && (arr[i + 4] & 0xFF) == 0x01
                        && (arr[i + 5] & 0xFF) == 0x04) {
                    return true;
                }
            }
            return false;
        }

        private void onHdr10PlusDetected() {
            hdr10PlusProbeDone = true;
            if (gen == playbackGen && !currentStreamHasHdr10Plus) {
                currentStreamHasHdr10Plus = true;
                Log.i(TAG, "HdrFixingTrackOutput: HDR10+ dynamic metadata detected (ST 2094-40)");
                publishSniffedHdr(gen, "HDR10+");
            }
        }

        private void scanBytesForHdr10Plus(byte[] data, int off, int len) {
            if (hdr10PlusProbeDone || data == null || len <= 0 || gen != playbackGen) return;
            int end = Math.min(data.length, off + len);
            if (hdr10pCarryLen > 0) {
                int take = Math.min(5, end - off);
                byte[] comb = new byte[hdr10pCarryLen + take];
                System.arraycopy(hdr10pCarry, 0, comb, 0, hdr10pCarryLen);
                System.arraycopy(data, off, comb, hdr10pCarryLen, take);
                if (containsHdr10PlusAppSig(comb, 0, comb.length)) {
                    onHdr10PlusDetected();
                    return;
                }
            }
            if (containsHdr10PlusAppSig(data, off, end - off)) {
                onHdr10PlusDetected();
                return;
            }
            int avail = end - off;
            if (avail >= 5) {
                System.arraycopy(data, end - 5, hdr10pCarry, 0, 5);
                hdr10pCarryLen = 5;
            } else {
                int keepOld = Math.min(hdr10pCarryLen, 5 - avail);
                if (keepOld > 0 && keepOld < hdr10pCarryLen) {
                    System.arraycopy(hdr10pCarry, hdr10pCarryLen - keepOld, hdr10pCarry, 0, keepOld);
                }
                System.arraycopy(data, off, hdr10pCarry, keepOld, avail);
                hdr10pCarryLen = keepOld + avail;
            }
        }

        private void recordSegment(int part, int startOff, int len) {
            if (len <= 0) return;
            if (segCount > 0 && segPart[segCount - 1] == part
                    && (segOff[segCount - 1] + segLen[segCount - 1]) == startOff) {
                segLen[segCount - 1] += len;
                return;
            }
            if (segCount >= segPart.length) {
                segPart = Arrays.copyOf(segPart, segPart.length * 2);
                segOff = Arrays.copyOf(segOff, segOff.length * 2);
                segLen = Arrays.copyOf(segLen, segLen.length * 2);
            }
            segPart[segCount] = part;
            segOff[segCount] = startOff;
            segLen[segCount] = len;
            segCount++;
        }

        private void flushBufferedSegmentsRaw() {
            for (int s = 0; s < segCount; s++) {
                int sOff = segOff[s];
                int sLen = segLen[s];
                if (sLen > 0) {
                    frameOutPba.reset(frameBuf, sOff + sLen);
                    frameOutPba.setPosition(sOff);
                    delegate.sampleData(frameOutPba, sLen, segPart[s]);
                }
            }
            frameLen = 0;
            segCount = 0;
        }

        private void ensureFrameCap(int needed) {
            if (frameBuf == null) {
                int cap = Math.max(262144, needed);
                frameBuf = new byte[cap];
                return;
            }
            if (needed <= frameBuf.length) return;
            int cap = frameBuf.length;
            while (cap < needed) {
                cap = (cap < 4 * 1024 * 1024) ? (cap * 2) : (cap + 2 * 1024 * 1024);
            }
            frameBuf = Arrays.copyOf(frameBuf, cap);
        }

        private void ensureFilteredCap(int needed) {
            if (filteredBuf == null || filteredBuf.length < needed) {
                int cap = Math.max(262144, needed);
                filteredBuf = new byte[cap];
            }
        }

        private static boolean containsHdr10PlusSig(byte[] arr, int off, int len) {
            if (arr == null || len < 5) return false;
            int end = Math.min(arr.length, off + len) - 4;
            for (int i = off; i < end; i++) {
                if ((arr[i] & 0xFF) == 0xB5
                        && (arr[i + 1] & 0xFF) == 0x00
                        && (arr[i + 2] & 0xFF) == 0x3C
                        && (arr[i + 3] & 0xFF) == 0x00
                        && (arr[i + 4] & 0xFF) == 0x01) {
                    return true;
                }
            }
            return false;
        }

        private static boolean isHdr10PlusSeiNal(byte[] data, int nalStart, int nalEnd) {
            int payloadLen = nalEnd - (nalStart + 2);
            if (payloadLen < 7) return false;
            byte[] rbsp = stripHevcEpb(data, nalStart + 2, payloadLen);
            int pos = 0;
            int n = rbsp.length;
            while (pos < n) {
                if ((rbsp[pos] & 0xFF) == 0x80 && pos == n - 1) break;
                int ptype = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) { ptype += 255; pos++; }
                if (pos >= n) break;
                ptype += (rbsp[pos++] & 0xFF);
                int psize = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) { psize += 255; pos++; }
                if (pos >= n) break;
                psize += (rbsp[pos++] & 0xFF);
                if (psize < 0 || pos + psize > n) break;
                if (ptype == 4 && psize >= 5
                        && (rbsp[pos] & 0xFF) == 0xB5
                        && (rbsp[pos + 1] & 0xFF) == 0x00
                        && (rbsp[pos + 2] & 0xFF) == 0x3C
                        && (rbsp[pos + 3] & 0xFF) == 0x00
                        && (rbsp[pos + 4] & 0xFF) == 0x01) {
                    return true;
                }
                pos += psize;
            }
            // Fallback wewnątrz PREFIX_SEI / SUFFIX_SEI (gdy poprzedni komunikat ma nietypowy padding)
            return containsHdr10PlusSig(rbsp, 0, rbsp.length);
        }

        // Przebudowuje SEI NAL bez wiadomości HDR10+ (ptype=4, B5 00 3C 00 01).
        // Zwraca 0, jeśli NAL zawierał WYŁĄCZNIE HDR10+ (cały NAL do pominięcia).
        // Jeśli lengthPrefixed=true, wpisuje 4-bajtową długość HVCC zamiast start-code Annex-B.
        private static int rebuildSeiNalWithoutHdr10Plus(byte[] in, int scStart, int nalStart, int nalEnd,
                                                         byte[] out, int outPos, boolean lengthPrefixed) {
            int payloadLen = nalEnd - (nalStart + 2);
            if (payloadLen < 2) return 0;
            byte[] rbsp = stripHevcEpb(in, nalStart + 2, payloadLen);
            int n = rbsp.length;
            byte[] kept = new byte[n + 2];
            int keptLen = 0;
            int pos = 0;
            boolean strippedAny = false;
            while (pos < n) {
                if ((rbsp[pos] & 0xFF) == 0x80 && pos == n - 1) break;
                int msgStart = pos;
                int ptype = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) { ptype += 255; pos++; }
                if (pos >= n) break;
                ptype += (rbsp[pos++] & 0xFF);
                int psize = 0;
                while (pos < n && (rbsp[pos] & 0xFF) == 0xFF) { psize += 255; pos++; }
                if (pos >= n) break;
                psize += (rbsp[pos++] & 0xFF);
                if (psize < 0 || pos + psize > n) break;
                int msgEnd = pos + psize;
                boolean isHdr10p = (ptype == 4 && psize >= 5
                        && (rbsp[pos] & 0xFF) == 0xB5
                        && (rbsp[pos + 1] & 0xFF) == 0x00
                        && (rbsp[pos + 2] & 0xFF) == 0x3C
                        && (rbsp[pos + 3] & 0xFF) == 0x00
                        && (rbsp[pos + 4] & 0xFF) == 0x01);
                if (isHdr10p) {
                    strippedAny = true;
                } else {
                    int mLen = msgEnd - msgStart;
                    System.arraycopy(rbsp, msgStart, kept, keptLen, mLen);
                    keptLen += mLen;
                }
                pos = msgEnd;
            }
            // Jeśli wykryto sygnaturę przez fallback, a parser nie wyciął jej selektywnie — usuń cały SEI NAL
            if (!strippedAny || keptLen == 0) {
                return 0;
            }
            kept[keptLen++] = (byte) 0x80;

            int wp;
            if (lengthPrefixed) {
                wp = outPos + 4;
                out[wp++] = in[nalStart];
                out[wp++] = in[nalStart + 1];
            } else {
                int hdrLen = (nalStart + 2) - scStart;
                System.arraycopy(in, scStart, out, outPos, hdrLen);
                wp = outPos + hdrLen;
            }
            int zeros = 0;
            for (int i = 0; i < keptLen; i++) {
                int b = kept[i] & 0xFF;
                if (zeros >= 2 && (b == 0x00 || b == 0x01 || b == 0x02 || b == 0x03)) {
                    out[wp++] = 0x03;
                    zeros = 0;
                }
                out[wp++] = (byte) b;
                zeros = (b == 0) ? (zeros + 1) : 0;
            }
            if (lengthPrefixed) {
                int nalBytes = (wp - outPos) - 4;
                out[outPos] = (byte) ((nalBytes >>> 24) & 0xFF);
                out[outPos + 1] = (byte) ((nalBytes >>> 16) & 0xFF);
                out[outPos + 2] = (byte) ((nalBytes >>> 8) & 0xFF);
                out[outPos + 3] = (byte) (nalBytes & 0xFF);
            }
            return wp - outPos;
        }

        private static String bytesToHex(byte[] arr, int off, int maxLen) {
            if (arr == null || off >= arr.length || maxLen <= 0) return "";
            int end = Math.min(arr.length, off + maxLen);
            StringBuilder sb = new StringBuilder();
            for (int i = off; i < end; i++) {
                if (i > off) sb.append(' ');
                sb.append(String.format(Locale.ROOT, "%02X", arr[i] & 0xFF));
            }
            return sb.toString();
        }

        private int filterFrameStripMetadata(byte[] in, int inOff, int inLen, int mode) {
            if (in == null || inLen < 8 || inOff < 0 || inOff + inLen > in.length || mode == STRIP_NONE) return -1;
            int inEnd = inOff + inLen;
            int maxNals = 64;
            int[] scStarts = new int[maxNals];
            int[] nalStarts = new int[maxNals];
            int[] nalEnds = new int[maxNals];
            int nalCount = 0;
            boolean lengthPrefixed = false;

            boolean looksAnnexB = (in[inOff] == 0 && in[inOff + 1] == 0
                    && (in[inOff + 2] == 1 || (in[inOff + 2] == 0 && in[inOff + 3] == 1)));

            if (looksAnnexB) {
                int i = inOff;
                while (i + 3 < inEnd) {
                    if (in[i] == 0 && in[i + 1] == 0) {
                        if (in[i + 2] == 1) {
                            if (nalCount >= scStarts.length) {
                                scStarts = Arrays.copyOf(scStarts, scStarts.length * 2);
                                nalStarts = Arrays.copyOf(nalStarts, nalStarts.length * 2);
                                nalEnds = Arrays.copyOf(nalEnds, nalEnds.length * 2);
                            }
                            scStarts[nalCount] = i;
                            nalStarts[nalCount] = i + 3;
                            nalCount++;
                            i += 3;
                            continue;
                        } else if (in[i + 2] == 0 && i + 3 < inEnd && in[i + 3] == 1) {
                            if (nalCount >= scStarts.length) {
                                scStarts = Arrays.copyOf(scStarts, scStarts.length * 2);
                                nalStarts = Arrays.copyOf(nalStarts, nalStarts.length * 2);
                                nalEnds = Arrays.copyOf(nalEnds, nalEnds.length * 2);
                            }
                            scStarts[nalCount] = i;
                            nalStarts[nalCount] = i + 4;
                            nalCount++;
                            i += 4;
                            continue;
                        }
                    }
                    i++;
                }
                for (int k = 0; k < nalCount; k++) {
                    nalEnds[k] = (k + 1 < nalCount) ? scStarts[k + 1] : inEnd;
                }
            } else {
                // Próba parsowania 4-bajtowych długości NAL (HVCC / MP4)
                int p = inOff;
                boolean okHvcc = true;
                while (p + 4 < inEnd) {
                    int nl = ((in[p] & 0xFF) << 24) | ((in[p + 1] & 0xFF) << 16)
                            | ((in[p + 2] & 0xFF) << 8) | (in[p + 3] & 0xFF);
                    if (nl <= 0 || p + 4 + nl > inEnd) {
                        okHvcc = false;
                        break;
                    }
                    if (nalCount >= scStarts.length) {
                        scStarts = Arrays.copyOf(scStarts, scStarts.length * 2);
                        nalStarts = Arrays.copyOf(nalStarts, nalStarts.length * 2);
                        nalEnds = Arrays.copyOf(nalEnds, nalEnds.length * 2);
                    }
                    scStarts[nalCount] = p;
                    nalStarts[nalCount] = p + 4;
                    nalEnds[nalCount] = p + 4 + nl;
                    nalCount++;
                    p += 4 + nl;
                }
                if (okHvcc && p == inEnd && nalCount > 0) {
                    lengthPrefixed = true;
                } else {
                    nalCount = 0;
                    int i = inOff;
                    while (i + 3 < inEnd) {
                        if (in[i] == 0 && in[i + 1] == 0) {
                            if (in[i + 2] == 1) {
                                if (nalCount >= scStarts.length) {
                                    scStarts = Arrays.copyOf(scStarts, scStarts.length * 2);
                                    nalStarts = Arrays.copyOf(nalStarts, nalStarts.length * 2);
                                    nalEnds = Arrays.copyOf(nalEnds, nalEnds.length * 2);
                                }
                                scStarts[nalCount] = i;
                                nalStarts[nalCount] = i + 3;
                                nalCount++;
                                i += 3;
                                continue;
                            } else if (in[i + 2] == 0 && i + 3 < inEnd && in[i + 3] == 1) {
                                if (nalCount >= scStarts.length) {
                                    scStarts = Arrays.copyOf(scStarts, scStarts.length * 2);
                                    nalStarts = Arrays.copyOf(nalStarts, nalStarts.length * 2);
                                    nalEnds = Arrays.copyOf(nalEnds, nalEnds.length * 2);
                                }
                                scStarts[nalCount] = i;
                                nalStarts[nalCount] = i + 4;
                                nalCount++;
                                i += 4;
                                continue;
                            }
                        }
                        i++;
                    }
                    for (int k = 0; k < nalCount; k++) {
                        nalEnds[k] = (k + 1 < nalCount) ? scStarts[k + 1] : inEnd;
                    }
                }
            }

            if (nalCount == 0) return -1;

            boolean needsStrip = false;
            for (int k = 0; k < nalCount; k++) {
                int ns = nalStarts[k];
                int ne = nalEnds[k];
                if (ns + 2 < ne) {
                    int nalType = ((in[ns] & 0xFF) >> 1) & 0x3F;
                    if (mode == STRIP_HDR10_PLUS) {
                        if ((nalType == 39 || nalType == 40) && isHdr10PlusSeiNal(in, ns, ne)) {
                            needsStrip = true;
                            break;
                        }
                    } else if (mode == STRIP_DV_RPU) {
                        if (nalType == 62 || nalType == 63) {
                            needsStrip = true;
                            break;
                        }
                    } else if (mode == STRIP_P7_TO_P81) {
                        if (nalType == 62 || nalType == 63
                                || ((nalType == 39 || nalType == 40) && isHdr10PlusSeiNal(in, ns, ne))) {
                            needsStrip = true;
                            break;
                        }
                    }
                }
            }
            if (!needsStrip) return -1;

            ensureFilteredCap(inLen + 512);
            int wp = 0;
            if (scStarts[0] > inOff) {
                int lead = scStarts[0] - inOff;
                System.arraycopy(in, inOff, filteredBuf, 0, lead);
                wp = lead;
            }
            for (int k = 0; k < nalCount; k++) {
                int sc = scStarts[k];
                int ns = nalStarts[k];
                int ne = nalEnds[k];
                int nalType = (ns < ne) ? (((in[ns] & 0xFF) >> 1) & 0x3F) : -1;
                if ((mode == STRIP_HDR10_PLUS || mode == STRIP_P7_TO_P81)
                        && (nalType == 39 || nalType == 40) && isHdr10PlusSeiNal(in, ns, ne)) {
                    int written = rebuildSeiNalWithoutHdr10Plus(in, sc, ns, ne, filteredBuf, wp, lengthPrefixed);
                    wp += written;
                } else if (mode == STRIP_DV_RPU && (nalType == 62 || nalType == 63)) {
                    // Pomijamy pakiet Dolby Vision RPU (NAL 62) oraz EL (NAL 63) dla czystego HDR10/HDR10+
                } else if (mode == STRIP_P7_TO_P81 && nalType == 63) {
                    // Usuwamy warstwę rozszerzającą EL (NAL 63) przy konwersji Profile 7 -> Profile 8.1
                    lastElStripped = true;
                } else if (mode == STRIP_P7_TO_P81 && nalType == 62) {
                    String[] diagArr = !loggedFrameStrip ? new String[1] : null;
                    int convLen = convertP7RpuNalToP81(in, sc, ns, ne, filteredBuf, wp, lengthPrefixed, diagArr);
                    if (diagArr != null && diagArr[0] != null) {
                        lastRpuDiag = diagArr[0];
                    }
                    if (convLen > 0) {
                        lastRpuConverted = true;
                        wp += convLen;
                    } else {
                        int len = ne - sc;
                        if (len > 0) {
                            System.arraycopy(in, sc, filteredBuf, wp, len);
                            wp += len;
                        }
                    }
                } else {
                    int len = ne - sc;
                    if (len > 0) {
                        System.arraycopy(in, sc, filteredBuf, wp, len);
                        wp += len;
                    }
                }
            }
            return wp;
        }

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
                        // Jeśli użytkownik wybrał wymuszenie HDR10 lub ekran nie obsługuje Dolby Vision (np. Shield TV 2017),
                        // przepisujemy początkowy Format (dla hybrydowych profili DV != 5) na bazowy HEVC/AV1/AVC + BT.2020/ST2084
                        // i wycinamy DV RPU/EL (NAL 62/63) przed pierwszą próbką
                        boolean autoFallbackNoDv = "auto".equals(hdrPlaybackMode)
                                && displayHdrCapsKnown && !displaySupportsDv
                                && currentStreamDvProfile != 5;
                        if (("hdr10".equals(hdrPlaybackMode) && currentStreamDvProfile != 5) || autoFallbackNoDv) {
                            String baseMime = "video/hevc";
                            if (codecs.startsWith("dav1")) baseMime = "video/av01";
                            else if (codecs.startsWith("dvav") || codecs.startsWith("dva1")) baseMime = "video/avc";
                            ColorInfo baseCi = format.colorInfo;
                            ColorInfo.Builder cb = (baseCi != null) ? baseCi.buildUpon() : new ColorInfo.Builder();
                            if (baseCi == null || baseCi.colorSpace == Format.NO_VALUE) cb.setColorSpace(C.COLOR_SPACE_BT2020);
                            if (baseCi == null || baseCi.colorRange == Format.NO_VALUE) cb.setColorRange(C.COLOR_RANGE_LIMITED);
                            if (baseCi == null || baseCi.colorTransfer == Format.NO_VALUE) cb.setColorTransfer(C.COLOR_TRANSFER_ST2084);
                            Format.Builder fb = format.buildUpon()
                                    .setSampleMimeType(baseMime)
                                    .setCodecs(null)
                                    .setColorInfo(cb.build());
                            formatAlreadyHasHdr = true;
                            scanStopped = true;
                            loggedFrameStrip = false;
                            frameLen = 0;
                            segCount = 0;
                            if ("video/hevc".equals(baseMime)) {
                                stripMode = STRIP_DV_RPU;
                                if (format.initializationData != null && !format.initializationData.isEmpty()) {
                                    boolean csdChanged = false;
                                    List<byte[]> newCsd = new ArrayList<byte[]>(format.initializationData.size());
                                    for (int ci = 0; ci < format.initializationData.size(); ci++) {
                                        byte[] csd = format.initializationData.get(ci);
                                        if (csd != null && csd.length >= 8) {
                                            int fl = filterFrameStripMetadata(csd, 0, csd.length, STRIP_DV_RPU);
                                            if (fl > 0) {
                                                newCsd.add(Arrays.copyOf(filteredBuf, fl));
                                                csdChanged = true;
                                                continue;
                                            }
                                        }
                                        newCsd.add(csd);
                                    }
                                    if (csdChanged) {
                                        fb.setInitializationData(newCsd);
                                    }
                                }
                            } else {
                                stripMode = STRIP_NONE;
                            }
                            Log.i(TAG, "HdrFixingTrackOutput: DV (profile=" + currentStreamDvProfile
                                    + ") " + (autoFallbackNoDv ? "auto-fallback (no DV display)" : "forced")
                                    + " to HDR10/HDR10+ -> mime=" + baseMime
                                    + (stripMode == STRIP_DV_RPU ? " (stripping DV RPU NAL 62/63)" : ""));
                            delegate.format(fb.build());
                            return;
                        }
                        boolean autoConvertP7OnTv = "auto".equals(hdrPlaybackMode)
                                && currentStreamDvProfile == 7
                                && prefersHdr10PlusOverDvInAuto()
                                && (!displayHdrCapsKnown || displaySupportsDv);
                        if (("dv_only".equals(hdrPlaybackMode) || autoConvertP7OnTv)
                                && !codecs.startsWith("dav1") && !codecs.startsWith("dvav") && !codecs.startsWith("dva1")) {
                            boolean convertP7 = (currentStreamDvProfile == 7);
                            stripMode = convertP7 ? STRIP_P7_TO_P81 : STRIP_HDR10_PLUS;
                            loggedFrameStrip = false;
                            frameLen = 0;
                            segCount = 0;
                            int csdCount = (format.initializationData != null) ? format.initializationData.size() : 0;
                            if (convertP7) {
                                // Profile 7 -> Profile 8.1: kierujemy strumień bezpośrednio do OMX.dolby.vision.dvhe.st.decoder
                                // (omija OMX.dolby.vision.dvhe.stn.decoder, który na TV Philips/MediaTek gra w SDR i blokuje DV HAL)
                                String levelStr = "06";
                                String[] cp = codecs.split("\\.");
                                if (cp.length >= 3 && cp[2].length() == 2) {
                                    levelStr = cp[2];
                                }
                                String p81Codecs = "hev1.08." + levelStr;
                                format = format.buildUpon()
                                        .setSampleMimeType("video/dolby-vision")
                                        .setCodecs(p81Codecs)
                                        .build();
                                Log.i(TAG, "HdrFixingTrackOutput: DV Profile 7 -> Profile 8.1 conversion enabled ("
                                        + (autoConvertP7OnTv ? "auto-TV" : "forced")
                                        + ", codecs=" + codecs + " -> " + p81Codecs + ", csd=" + csdCount + ")");
                            } else {
                                Log.i(TAG, "HdrFixingTrackOutput: DV-only mode enabled (profile=" + currentStreamDvProfile
                                        + ", codecs=" + codecs + ", csd=" + csdCount
                                        + ") — stripping HDR10+ SEI from CSD & video frames");
                            }
                            if (csdCount > 0) {
                                boolean csdChanged = false;
                                List<byte[]> newCsd = new ArrayList<byte[]>(csdCount);
                                for (int ci = 0; ci < csdCount; ci++) {
                                    byte[] csd = format.initializationData.get(ci);
                                    if (csd != null && csd.length >= 8) {
                                        int fl = filterFrameStripMetadata(csd, 0, csd.length, stripMode);
                                        if (fl > 0) {
                                            Log.i(TAG, "HdrFixingTrackOutput: filtered CSD[" + ci
                                                    + "] (" + csd.length + " -> " + fl + " B, mode=" + stripMode + ")");
                                            newCsd.add(Arrays.copyOf(filteredBuf, fl));
                                            csdChanged = true;
                                            continue;
                                        }
                                    }
                                    newCsd.add(csd);
                                }
                                if (csdChanged) {
                                    format = format.buildUpon().setInitializationData(newCsd).build();
                                }
                            }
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
                    if (!allowVideoPatch && isHevcVideo) {
                        // Read-only skanowanie CSD (hvcC / Annex-B) na obecność SPS VUI (HDR10 PQ / HLG / BT.2020)
                        // oraz SEI 137/144/147/HDR10+ — bez modyfikacji Format (100% bezpieczne w trybie Tunneled)
                        if (format.initializationData != null) {
                            for (byte[] csd : format.initializationData) {
                                if (csd != null && csd.length >= 6) {
                                    scanHevcCsdForHdr(csd, gen);
                                    if (!currentStreamHasHdr10Plus && containsHdr10PlusAppSig(csd, 0, csd.length)) {
                                        onHdr10PlusDetected();
                                    }
                                }
                            }
                        }
                        if (stripMode == STRIP_NONE) {
                            probeHdr10PlusOnly = true;
                            hdr10PlusProbeDone = currentStreamHasHdr10Plus;
                            hdr10PlusProbeFrames = 0;
                            hdr10pCarryLen = 0;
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
            if (stripMode != STRIP_NONE && trackType == C.TRACK_TYPE_VIDEO && length > 0) {
                if (gen == playbackGen && frameLen + length <= MAX_FILTER_FRAME_BYTES) {
                    ensureFrameCap(frameLen + length);
                    int startOff = frameLen;
                    int bytesRead = input.read(frameBuf, startOff, length);
                    if (bytesRead == C.RESULT_END_OF_INPUT) {
                        if (allowEndOfInput) return C.RESULT_END_OF_INPUT;
                        throw new EOFException();
                    }
                    if (bytesRead > 0) {
                        frameLen += bytesRead;
                        recordSegment(sampleDataPart, startOff, bytesRead);
                    }
                    return bytesRead;
                } else {
                    if (segCount > 0) {
                        flushBufferedSegmentsRaw();
                    }
                    stripMode = STRIP_NONE;
                }
            }
            if (probeHdr10PlusOnly && !hdr10PlusProbeDone && gen == playbackGen
                    && trackType == C.TRACK_TYPE_VIDEO && sampleDataPart == SAMPLE_DATA_PART_MAIN && length > 0) {
                int toRead = Math.min(length, readScratch.length);
                int bytesRead = input.read(readScratch, 0, toRead);
                if (bytesRead == C.RESULT_END_OF_INPUT) {
                    if (allowEndOfInput) return C.RESULT_END_OF_INPUT;
                    throw new EOFException();
                }
                if (bytesRead > 0) {
                    scanBytesForHdr10Plus(readScratch, 0, bytesRead);
                    if (!currentStreamHasDv && hdrPriority(sniffedHdrTag) < 3 && hdr10PlusProbeFrames < 2) {
                        boolean prevStop = scanStopped;
                        scanStopped = false;
                        scanHevcAnnexB(readScratch, 0, bytesRead);
                        scanStopped = prevStop;
                    }
                    scratchPba.reset(readScratch, bytesRead);
                    delegate.sampleData(scratchPba, bytesRead, sampleDataPart);
                }
                return bytesRead;
            }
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
            if (stripMode != STRIP_NONE && trackType == C.TRACK_TYPE_VIDEO && data != null && length > 0) {
                if (gen == playbackGen && frameLen + length <= MAX_FILTER_FRAME_BYTES) {
                    ensureFrameCap(frameLen + length);
                    int startOff = frameLen;
                    data.readBytes(frameBuf, startOff, length);
                    frameLen += length;
                    recordSegment(sampleDataPart, startOff, length);
                    return;
                } else {
                    if (segCount > 0) {
                        flushBufferedSegmentsRaw();
                    }
                    stripMode = STRIP_NONE;
                }
            }
            if (probeHdr10PlusOnly && !hdr10PlusProbeDone && gen == playbackGen
                    && trackType == C.TRACK_TYPE_VIDEO && sampleDataPart == SAMPLE_DATA_PART_MAIN
                    && data != null && length > 0) {
                int p = data.getPosition();
                byte[] arr = data.getData();
                int safeLen = Math.min(length, Math.max(0, arr.length - p));
                if (safeLen > 0) {
                    scanBytesForHdr10Plus(arr, p, safeLen);
                    if (!currentStreamHasDv && hdrPriority(sniffedHdrTag) < 3 && hdr10PlusProbeFrames < 2) {
                        boolean prevStop = scanStopped;
                        scanStopped = false;
                        scanHevcAnnexB(arr, p, p + safeLen);
                        scanStopped = prevStop;
                    }
                }
            }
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
            if (segCount > 0) {
                if (stripMode == STRIP_NONE || gen != playbackGen || trackType != C.TRACK_TYPE_VIDEO) {
                    // Gwarantuje spójność SampleQueue przy zmianie generacji w środku klatki (brak błędu LoadTask)
                    flushBufferedSegmentsRaw();
                    delegate.sampleMetadata(timeUs, flags, size, offset, cryptoData);
                    return;
                }
                int outSize = size;
                int mainIdx = -1;
                int mainCount = 0;
                for (int s = 0; s < segCount; s++) {
                    if (segPart[s] == SAMPLE_DATA_PART_MAIN) {
                        mainIdx = s;
                        mainCount++;
                    }
                }

                boolean strippedApplied = false;
                if (cryptoData == null && offset == 0 && size == frameLen && mainCount == 1 && mainIdx >= 0) {
                    int mOff = segOff[mainIdx];
                    int mLen = segLen[mainIdx];
                    if (stripMode == STRIP_DV_RPU && !currentStreamHasHdr10Plus && mLen >= 6
                            && containsHdr10PlusAppSig(frameBuf, mOff, mLen)) {
                        onHdr10PlusDetected();
                    }
                    lastRpuConverted = false;
                    lastElStripped = false;
                    lastRpuDiag = "";
                    int filteredLen = filterFrameStripMetadata(frameBuf, mOff, mLen, stripMode);
                    if (filteredLen > 0) {
                        int delta = mLen - filteredLen;
                        boolean hasSuppFlag = (flags & C.BUFFER_FLAG_HAS_SUPPLEMENTAL_DATA) != 0;
                        boolean prefixOk = true;
                        boolean suppPrefixUpdated = false;
                        int prefOff = -1;
                        if (hasSuppFlag) {
                            if (segCount >= 2 && segLen[0] >= 4) {
                                int p0 = segOff[0];
                                int prefVal = ((frameBuf[p0] & 0xFF) << 24)
                                        | ((frameBuf[p0 + 1] & 0xFF) << 16)
                                        | ((frameBuf[p0 + 2] & 0xFF) << 8)
                                        | (frameBuf[p0 + 3] & 0xFF);
                                if (prefVal == mLen) {
                                    prefOff = p0;
                                } else {
                                    prefixOk = false;
                                }
                            } else {
                                prefixOk = false;
                            }
                        }

                        if (prefixOk) {
                            if (prefOff >= 0) {
                                frameBuf[prefOff] = (byte) ((filteredLen >>> 24) & 0xFF);
                                frameBuf[prefOff + 1] = (byte) ((filteredLen >>> 16) & 0xFF);
                                frameBuf[prefOff + 2] = (byte) ((filteredLen >>> 8) & 0xFF);
                                frameBuf[prefOff + 3] = (byte) (filteredLen & 0xFF);
                                suppPrefixUpdated = true;
                            }
                            for (int s = 0; s < segCount; s++) {
                                if (s == mainIdx) {
                                    frameOutPba.reset(filteredBuf, filteredLen);
                                    delegate.sampleData(frameOutPba, filteredLen, SAMPLE_DATA_PART_MAIN);
                                } else {
                                    int sOff = segOff[s];
                                    int sLen = segLen[s];
                                    if (sLen > 0) {
                                        frameOutPba.reset(frameBuf, sOff + sLen);
                                        frameOutPba.setPosition(sOff);
                                        delegate.sampleData(frameOutPba, sLen, segPart[s]);
                                    }
                                }
                            }
                            outSize = size - delta;
                            strippedApplied = true;
                            if (stripMode == STRIP_HDR10_PLUS) {
                                currentStreamHasHdr10Plus = true;
                            }
                            if (!loggedFrameStrip) {
                                loggedFrameStrip = true;
                                if (stripMode == STRIP_P7_TO_P81) {
                                    Log.i(TAG, "HdrFixingTrackOutput: DV P7 -> P8.1 (main " + mLen
                                            + " -> " + filteredLen + " B, total " + size + " -> " + outSize
                                            + " B, elStripped=" + lastElStripped
                                            + ", rpuConverted=" + lastRpuConverted
                                            + ", rpu=" + lastRpuDiag
                                            + ", suppPrefixUpdated=" + suppPrefixUpdated + ")");
                                } else if (stripMode == STRIP_HDR10_PLUS) {
                                    Log.i(TAG, "HdrFixingTrackOutput: stripped HDR10+ SEI (main " + mLen
                                            + " -> " + filteredLen + " B, total " + size + " -> " + outSize
                                            + " B, suppPrefixUpdated=" + suppPrefixUpdated
                                            + ") — Dolby Vision priority active");
                                } else {
                                    Log.i(TAG, "HdrFixingTrackOutput: stripped DV RPU NAL 62/63 (main " + mLen
                                            + " -> " + filteredLen + " B, total " + size + " -> " + outSize
                                            + " B, suppPrefixUpdated=" + suppPrefixUpdated
                                            + ") — pure HDR10/HDR10+ active");
                                }
                            }
                        }
                    }
                }

                if (!strippedApplied) {
                    flushBufferedSegmentsRaw();
                } else {
                    frameLen = 0;
                    segCount = 0;
                }
                delegate.sampleMetadata(timeUs, flags, outSize, offset, cryptoData);
                return;
            }
            if (gen == playbackGen) {
                if (trackType == C.TRACK_TYPE_VIDEO) {
                    if (probeHdr10PlusOnly && !hdr10PlusProbeDone) {
                        if (collectingNal) {
                            flushNal();
                        }
                        pendingFormatUpgrade = false;
                        hdr10pCarryLen = 0;
                        hdr10PlusProbeFrames++;
                        if (hdr10PlusProbeFrames >= 5) {
                            hdr10PlusProbeDone = true;
                        }
                    }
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

    private static void setTrackMenuOpenState(boolean open) {
        trackMenuOpen = open;
        try {
            PythonActivity.setTvTrackMenuBypass(open);
        } catch (Throwable ignored) {
        }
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
        refreshDisplayHdrCapabilitiesUi(activity);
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

    private static void recreateVideoSurfaceViewUi(Activity activity) {
        if (activity == null || aspectLayout == null) return;
        try {
            if (videoView != null) {
                aspectLayout.removeView(videoView);
            }
            SurfaceView fresh = new SurfaceView(activity);
            fresh.setZOrderMediaOverlay(true);
            fresh.setKeepScreenOn(true);
            fresh.setVisibility(active ? View.VISIBLE : View.GONE);
            FrameLayout.LayoutParams svLp = new FrameLayout.LayoutParams(
                    ViewGroup.LayoutParams.MATCH_PARENT,
                    ViewGroup.LayoutParams.MATCH_PARENT
            );
            svLp.gravity = Gravity.CENTER;
            aspectLayout.addView(fresh, 0, svLp);
            videoView = fresh;
            appliedSurfaceFrameRate = 0f;
            Log.i(TAG, "Recreated fresh video SurfaceView (clean tunneled/DV surface)");
        } catch (Throwable t) {
            Log.w(TAG, "recreateVideoSurfaceViewUi failed", t);
        }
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
                        | DefaultTsPayloadReaderFactory.FLAG_ENABLE_HDMV_DTS_AUDIO_STREAMS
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
                            if ("HDR10+".equals(mfHdr)) {
                                currentStreamHasHdr10Plus = true;
                            }
                            String effMf = resolveEffectiveHdrTag(hdrPriority(mfHdr) > hdrPriority(lastHdrTag) ? mfHdr : lastHdrTag);
                            if (!effMf.equals(lastHdrTag)) {
                                lastHdrTag = effMf;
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
        if (m.contains("av01") || c.startsWith("av01")) return "AV1";
        if (m.contains("vp9") || c.startsWith("vp09")) return "VP9";
        if (m.contains("vp8") || c.startsWith("vp08")) return "VP8";
        if (m.contains("vc1") || m.contains("wvc1") || c.startsWith("vc-1")) return "VC-1";
        if (m.equals("audio/ac3") || c.startsWith("ac-3")) return "AC3";
        if (m.equals("audio/eac3") || m.equals("audio/eac3-joc") || c.startsWith("ec-3") || c.startsWith("ec+3")) return "E-AC3";
        if (m.equals("audio/ac4") || c.startsWith("ac-4")) return "AC-4";
        if (m.equals("audio/true-hd") || c.startsWith("mlpa")) return "TrueHD";
        if (m.contains("mhm1") || m.contains("mha1") || c.startsWith("mhm1") || c.startsWith("mha1")) return "MPEG-H 3D";
        if (m.equals("audio/mpeg-l2")) return "MP2";
        if (m.equals("audio/mpeg-l1")) return "MP1";
        if (m.equals("audio/mpeg")) return "MPEG";
        if (c.startsWith("mp4a.40.5") || c.startsWith("mp4a.40.29") || m.contains("he-aac")) return "HE-AAC";
        if (m.equals("audio/mp4a-latm")) return "AAC";
        if (m.contains("mp4a") || m.contains("aac")) return "AAC";
        if (m.contains("dts.uhd") || c.contains("dtsx")) return "DTS:X";
        if (m.contains("dts.hd") || m.contains("dts-hd") || c.startsWith("dtsh") || c.startsWith("dtsl") || c.startsWith("dtse")) return "DTS-HD";
        if (m.contains("dts")) return "DTS";
        if (m.contains("opus")) return "OPUS";
        if (m.contains("flac")) return "FLAC";
        if (m.contains("vorbis")) return "Vorbis";
        if (m.contains("alac")) return "ALAC";
        if (m.contains("dra")) return "DRA";
        if (m.contains("x-ms-wma") || m.contains("wma")) return "WMA";
        if (m.equals("audio/raw") || m.contains("pcm")) return "PCM";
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
                boolean isDvOnly = "dv_only".equals(hdrPlaybackMode);
                boolean isHdr10 = "hdr10".equals(hdrPlaybackMode);
                boolean isAuto = !isDvOnly && !isHdr10;
                boolean noDvDisp = displayHdrCapsKnown && !displaySupportsDv;
                boolean noHdr10pDisp = displayHdrCapsKnown && !displaySupportsHdr10Plus && !prefersHdr10PlusOverDvInAuto();
                String profTag = (currentStreamDvProfile > 0) ? (" (Profil " + currentStreamDvProfile + ")") : "";
                String autoHint;
                if (noDvDisp) {
                    autoHint = (currentStreamHasHdr10Plus && !noHdr10pDisp)
                            ? " — brak DV: auto HDR10+"
                            : " — brak DV: auto HDR10";
                } else if (currentStreamDvProfile == 7 && prefersHdr10PlusOverDvInAuto()) {
                    autoHint = " — auto P7 → P8.1";
                } else if (currentStreamHasHdr10Plus && prefersHdr10PlusOverDvInAuto() && !noHdr10pDisp) {
                    autoHint = " — TV: HDR10+";
                } else {
                    autoHint = "";
                }
                String dvForceLbl = (currentStreamDvProfile == 7)
                        ? "Wymuś Dolby Vision (konwersja P7 → P8.1)"
                        : "Wymuś Dolby Vision (usuń HDR10+ SEI)";
                if (noDvDisp) {
                    dvForceLbl = dvForceLbl + " [ekran bez DV]";
                }
                String hdr10Lbl = noHdr10pDisp
                        ? "Wymuś HDR10 (HEVC 10-bit — bez DV)"
                        : "Wymuś HDR10 / HDR10+ (HEVC 10-bit — bez DV)";
                videoModeItems.add(new TrackItem(-200, 0, "Auto — domyślny TV (DV / HDR10+)" + profTag + autoHint, isAuto, true));
                videoModeItems.add(new TrackItem(-200, 2, dvForceLbl, isDvOnly, true));
                videoModeItems.add(new TrackItem(-200, 1, hdr10Lbl, isHdr10, true));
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
        final boolean savedHasHdr10Plus = currentStreamHasHdr10Plus;
        final int savedDvProf = currentStreamDvProfile;
        captureCurrentTrackIdsForRestore();

        final int newGen = ++playbackGen;
        releaseExoPlayerUi();
        recreateVideoSurfaceViewUi(getActivity());

        lastVideoFormat = null;
        lastAudioFormat = null;
        activeVideoDecoder = "";
        activeAudioDecoder = "";
        lastHdrTag = "";
        lastAtmosTag = "";
        sniffedHdrTag = "";
        mediaFormatHdrTag = "";
        currentStreamHasDv = savedHasDv;
        currentStreamHasHdr10Plus = savedHasHdr10Plus;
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
        }, 350L);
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
            boolean _noDv = displayHdrCapsKnown && !displaySupportsDv;
            boolean _has10pOut = currentStreamHasHdr10Plus && !(displayHdrCapsKnown && !displaySupportsHdr10Plus && !prefersHdr10PlusOverDvInAuto());
            tabVideoBtn.setText("hdr10".equals(hdrPlaybackMode) ? (_has10pOut ? "WIDEO (HDR10+)" : "WIDEO (HDR10)") : ("dv_only".equals(hdrPlaybackMode) ? "WIDEO (DV)" : ((_noDv && currentStreamDvProfile != 5) ? (_has10pOut ? "WIDEO (HDR10+)" : "WIDEO (HDR10)") : ((_has10pOut && prefersHdr10PlusOverDvInAuto()) ? "WIDEO (HDR10+)" : "WIDEO (DV/HDR)"))));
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
        setTrackMenuOpenState(true);
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureViewsUi(activity);
                    if (exoPlayer == null || !active) {
                        setTrackMenuOpenState(false);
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
                    setTrackMenuOpenState(false);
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
        setTrackMenuOpenState(true);
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    ensureViewsUi(activity);
                    if (exoPlayer == null || !active) {
                        setTrackMenuOpenState(false);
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
                        setTrackMenuOpenState(false);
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
                    setTrackMenuOpenState(false);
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
        setTrackMenuOpenState(false);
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
        setTrackMenuOpenState(false);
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
                                String newHdrMode = (item.trackIndex == 1) ? "hdr10" : ((item.trackIndex == 2) ? "dv_only" : "auto");
                                if (!newHdrMode.equals(hdrPlaybackMode)) {
                                    hdrPlaybackMode = newHdrMode;
                                    reopened = true;
                                    String msg = "hdr10".equals(newHdrMode)
                                            ? "WIDEO: Wymuszono HDR10 / HDR10+ (bez DV)"
                                            : ("dv_only".equals(newHdrMode)
                                                ? (currentStreamDvProfile == 7 ? "WIDEO: Dolby Vision (konwersja P7 → P8.1)" : "WIDEO: Wymuszono Dolby Vision (bez HDR10+)")
                                                : "WIDEO: Auto — domyślny TV (DV / HDR10+)");
                                    reopenCurrentStreamInPlaceUi(msg);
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
            detHdr = resolveEffectiveHdrTag(detHdr);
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
            setTrackMenuOpenState(false);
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
                        setTrackMenuOpenState(false);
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
                        currentStreamHasHdr10Plus = false;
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
        setTrackMenuOpenState(false);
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
                currentStreamHasHdr10Plus = false;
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
        setTrackMenuOpenState(false);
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
                currentStreamHasHdr10Plus = false;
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
        setTrackMenuOpenState(false);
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

import android.net.Uri;
import android.util.Base64;
import android.util.Log;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.InetAddress;
import java.net.ServerSocket;
import java.net.Socket;
import java.net.URL;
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
    private static final Map<String, String> tokenToTsUrl = new ConcurrentHashMap<String, String>();
    private static final Map<String, Integer> tokenToTsGen = new ConcurrentHashMap<String, Integer>();
    private static final List<Socket> activeClients = Collections.synchronizedList(new ArrayList<Socket>());
    private static final List<HttpURLConnection> activeUpstreamConns = Collections.synchronizedList(new ArrayList<HttpURLConnection>());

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

    public static String registerLiveTsStream(String httpTsUrl, int gen) throws IOException {
        ensureStarted();
        String tok = "t" + tokenGen.incrementAndGet();
        if (tokenToTsUrl.size() > 16) {
            tokenToTsUrl.clear();
            tokenToTsGen.clear();
        }
        tokenToTsUrl.put(tok, httpTsUrl);
        tokenToTsGen.put(tok, Integer.valueOf(gen));
        activeToken = tok;
        totalBytesServed.set(0L);
        return "http://127.0.0.1:" + listenPort + "/ts/" + tok + "/stream.ts";
    }

    public static void stopActiveStreams() {
        activeToken = "";
        List<HttpURLConnection> upSnap;
        synchronized (activeUpstreamConns) {
            upSnap = new ArrayList<HttpURLConnection>(activeUpstreamConns);
            activeUpstreamConns.clear();
        }
        for (HttpURLConnection c : upSnap) {
            try {
                c.disconnect();
            } catch (Throwable ignored) {
            }
        }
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
            tokenToTsUrl.clear();
            tokenToTsGen.clear();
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

    private static void handleLiveTsClient(Socket client, OutputStream out, String method, String token) {
        HttpURLConnection conn = null;
        InputStream in = null;
        try {
            String upstreamUrl = tokenToTsUrl.get(token);
            Integer genObj = tokenToTsGen.get(token);
            if (upstreamUrl == null || upstreamUrl.isEmpty() || !token.equals(activeToken)) {
                out.write("HTTP/1.1 410 Gone\r\nContent-Length: 0\r\nConnection: close\r\n\r\n".getBytes("US-ASCII"));
                out.flush();
                return;
            }
            if ("HEAD".equals(method)) {
                out.write("HTTP/1.1 200 OK\r\nContent-Type: video/mp2t\r\nConnection: close\r\n\r\n".getBytes("US-ASCII"));
                out.flush();
                return;
            }

            String cleanUrl = upstreamUrl;
            String authHeader = "";
            try {
                Uri uri = Uri.parse(upstreamUrl);
                String ui = uri.getUserInfo();
                if (ui != null && !ui.isEmpty()) {
                    String dec = Uri.decode(ui);
                    String b64 = Base64.encodeToString(dec.getBytes("UTF-8"), Base64.NO_WRAP);
                    String host = uri.getHost();
                    int port = uri.getPort();
                    String cleanAuth = (host != null ? host : "") + (port != -1 ? (":" + port) : "");
                    cleanUrl = uri.buildUpon().encodedAuthority(cleanAuth).build().toString();
                    authHeader = "Basic " + b64;
                }
            } catch (Throwable ignored) {
            }

            conn = (HttpURLConnection) new URL(cleanUrl).openConnection();
            conn.setConnectTimeout(6000);
            conn.setReadTimeout(15000);
            conn.setInstanceFollowRedirects(true);
            conn.setRequestProperty("User-Agent", "EnigmaTV-VLC");
            conn.setRequestProperty("Connection", "close");
            if (!authHeader.isEmpty()) {
                conn.setRequestProperty("Authorization", authHeader);
            }
            activeUpstreamConns.add(conn);

            int code = conn.getResponseCode();
            if (code >= 400) {
                String errResp = "HTTP/1.1 " + code + " Upstream Error\r\nContent-Length: 0\r\nConnection: close\r\n\r\n";
                out.write(errResp.getBytes("US-ASCII"));
                out.flush();
                return;
            }

            out.write("HTTP/1.1 200 OK\r\nContent-Type: video/mp2t\r\nConnection: close\r\n\r\n".getBytes("US-ASCII"));
            out.flush();

            in = conn.getInputStream();
            int gen = (genObj != null) ? genObj.intValue() : TvVlcController.getPlaybackGen();
            TvVlcController.TsLiveSniffer sniffer = new TvVlcController.TsLiveSniffer(upstreamUrl, gen);
            byte[] buf = new byte[16384];
            while (!client.isClosed() && token.equals(activeToken)) {
                int n = in.read(buf, 0, buf.length);
                if (n <= 0) break;
                out.write(buf, 0, n);
                totalBytesServed.addAndGet((long) n);
                TvVlcController.recordBridgeBytes(n);
                if (!sniffer.isDone()) {
                    sniffer.feedBytes(buf, 0, n);
                }
            }
            out.flush();
        } catch (Throwable ignored) {
        } finally {
            if (in != null) {
                try { in.close(); } catch (Throwable ignored) {}
            }
            if (conn != null) {
                activeUpstreamConns.remove(conn);
                try { conn.disconnect(); } catch (Throwable ignored) {}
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

            if (path.startsWith("/ts/")) {
                String rest = path.substring(4);
                int sl = rest.indexOf('/');
                String tsTok = (sl >= 0) ? rest.substring(0, sl) : rest;
                handleLiveTsClient(client, out, method, tsTok);
                return;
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
    if "TV_KEY_FIELDS_V34C_BEGIN" in text and "TV_DISPATCH_V34C_BEGIN" in text:
        print("[HOOK] PythonActivity.java już ma obsługę pilota Android TV v3.4c (Long-OK / Long-UP / Long-DOWN)")
        return

    # Usuń poprzednie wersje patcha (v1.7-v3.4b) jeśli istnieją w reużywanym dist
    for _ver_tag in ("V17", "V27", "V34", "V34B"):
        if f"TV_KEY_FIELDS_{_ver_tag}_BEGIN" in text:
            text = re.sub(
                rf"\s*// TV_KEY_FIELDS_{_ver_tag}_BEGIN.*?// TV_KEY_FIELDS_{_ver_tag}_END\s*",
                "\n",
                text,
                count=1,
                flags=re.DOTALL,
            )
        if f"TV_DISPATCH_{_ver_tag}_BEGIN" in text:
            text = re.sub(
                rf"\s*// TV_DISPATCH_{_ver_tag}_BEGIN.*?// TV_DISPATCH_{_ver_tag}_END\s*",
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

    if "TV_KEY_FIELDS_V34C_BEGIN" not in text or "TV_DISPATCH_V34C_BEGIN" not in text:
        raise RuntimeError(f"[HOOK] Nie udało się wstawić obsługi pilota Android TV v3.4c do {pa}")

    pa.write_text(text, encoding="utf-8")
    print(f"[HOOK] Dodano przechwytywanie pilota Android TV v3.4c (Long-OK / Long-UP / Long-DOWN) do: {pa}")


def _write_tv_vlc_controller(dist_dir):
    java_dir = dist_dir / "src" / "main" / "java" / "org" / "kivy" / "android"
    java_dir.mkdir(parents=True, exist_ok=True)
    target = java_dir / "TvVlcController.java"
    target.write_text(TV_VLC_CONTROLLER_JAVA, encoding="utf-8")
    print(f"[HOOK] Zapisano natywny odtwarzacz LibVLC v3.4o (Media3 FPS/PTS Probe + Safe AFR Probe Resume + HLG(SDR) Sink Badge + DTS+DD+ DirectProbe + Live SAT Sniffer): {target}")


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
    print(f"[HOOK] Zapisano natywny odtwarzacz AndroidX Media3 / ExoPlayer v3.4u (Auto Philips DV P7->P8.1 + Fresh SurfaceView + HLG(SDR) Sink Badge + Shield 2017 Auto HDR10): {target}")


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
