package app.farvigo.mitthu;

import android.Manifest;
import android.accessibilityservice.AccessibilityService;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.PixelFormat;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.InputType;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import android.widget.ImageView;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;
import java.util.ArrayList;

public class MitthuBubbleService extends AccessibilityService {
    static volatile boolean connected;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private WindowManager wm;
    private LinearLayout bubble;
    private LinearLayout panel;
    private String pendingText;
    private String failureMessage;
    private boolean languageMissing;
    private WindowManager.LayoutParams params;
    private SpeechRecognizer speech;
    private VoiceWave wave;
    private TextView liveLabel;
    private AccessibilityNodeInfo target;
    private int token;
    private boolean recording, processing;
    private int edgeY;
    private final Runnable refresh = this::refreshBubble;

    @Override protected void onServiceConnected() {
        connected = true;
        wm = (WindowManager)getSystemService(WINDOW_SERVICE);
        edgeY = getSharedPreferences("settings", MODE_PRIVATE).getInt("bubble_edge_y", BubbleStyle.dp(this, 180));
        edgeY = clampEdgeY(edgeY);
        refreshBubble();
    }

    private int clampEdgeY(int value) {
        int max = Math.max(0, getResources().getDisplayMetrics().heightPixels - BubbleStyle.dp(this, 52));
        return Math.max(0, Math.min(max, value));
    }

    @Override public void onConfigurationChanged(Configuration config) {
        super.onConfigurationChanged(config);
        edgeY = clampEdgeY(edgeY);
        if (bubble != null && wm != null && params != null) {
            params.y = clampEdgeY(edgeY);
            try { wm.updateViewLayout(bubble, params); } catch (RuntimeException ignored) {}
        }
        handler.removeCallbacks(refresh);
        handler.post(refresh);
    }

    private AccessibilityNodeInfo field() {
        // Touching our own panel can make it the active window. Look for the
        // input-focused app window instead of treating the overlay as the editor.
        for (AccessibilityWindowInfo window : getWindows()) {
            if (window.getType() == AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY) continue;
            if (!window.isFocused()) continue;
            if (target != null && window.getId() != target.getWindowId()) continue;
            AccessibilityNodeInfo root = window.getRoot();
            AccessibilityNodeInfo n = root == null ? null : root.findFocus(AccessibilityNodeInfo.FOCUS_INPUT);
            if (safeField(n)) return n;
        }
        return null;
    }

    private boolean safeField(AccessibilityNodeInfo n) {
        if (n == null || !n.isEditable() || n.isPassword()) return false;
        int type = n.getInputType();
        int cls = type & InputType.TYPE_MASK_CLASS;
        int variation = type & InputType.TYPE_MASK_VARIATION;
        if ((cls == InputType.TYPE_CLASS_NUMBER && variation == InputType.TYPE_NUMBER_VARIATION_PASSWORD)
            || (cls == InputType.TYPE_CLASS_TEXT &&
                (variation == InputType.TYPE_TEXT_VARIATION_PASSWORD ||
                 variation == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD ||
                 variation == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD))) return false;
        return true;
    }

    @Override public void onAccessibilityEvent(AccessibilityEvent event) {
        // Never read event text or field contents.
        handler.removeCallbacks(refresh);
        handler.postDelayed(refresh, 180);
    }

    private void refreshBubble() {
        if (wm == null) return;
        if (!recording && !processing && pendingText == null && failureMessage == null && field() == null) { hide(); return; }
        if (bubble == null) {
            params = new WindowManager.LayoutParams(
                WindowManager.LayoutParams.WRAP_CONTENT, WindowManager.LayoutParams.WRAP_CONTENT,
                WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
                PixelFormat.TRANSLUCENT);
            params.gravity = Gravity.TOP | Gravity.END;
            params.x = BubbleStyle.dp(this, 6);
            params.y = clampEdgeY(edgeY);
            bubble = new LinearLayout(this);
            bubble.setGravity(Gravity.CENTER_VERTICAL);
            bubble.setElevation(BubbleStyle.dp(this, 8));
            try { wm.addView(bubble, params); }
            catch (RuntimeException ex) { bubble = null; return; }
            render();
        }
    }

    private void render() {
        if (bubble == null) return;
        // Keep the launcher at the edge. The session panel is a separate,
        // centered accessibility window with its own touch bounds.
        if (bubble.getChildCount() == 0) {
            bubble.setGravity(Gravity.CENTER_VERTICAL);
            bubble.setBackground(BubbleStyle.round(BubbleStyle.INK, 28, this));
            bubble.setPadding(BubbleStyle.dp(this, 4), BubbleStyle.dp(this, 4),
                BubbleStyle.dp(this, 4), BubbleStyle.dp(this, 4));
            bubble.addView(birdIcon(), BubbleStyle.dp(this, 42), BubbleStyle.dp(this, 42));
            bubble.setContentDescription("Mitthu. Tap to dictate");
            bubble.setOnClickListener(v -> start());
            bubble.setOnTouchListener(new View.OnTouchListener() {
                float down;
                int initial;
                boolean moved;
                @Override public boolean onTouch(View v, MotionEvent e) {
                    if (e.getActionMasked() == MotionEvent.ACTION_DOWN) {
                        down = e.getRawY(); initial = edgeY; moved = false; return true;
                    }
                    if (e.getActionMasked() == MotionEvent.ACTION_MOVE) {
                        float dy = e.getRawY() - down;
                        if (Math.abs(dy) > BubbleStyle.dp(MitthuBubbleService.this, 6)) moved = true;
                        if (moved && bubble != null) {
                            int max = Math.max(0, getResources().getDisplayMetrics().heightPixels - bubble.getHeight());
                            edgeY = Math.max(0, Math.min(max, initial + (int)dy));
                            params.y = clampEdgeY(edgeY);
                            wm.updateViewLayout(bubble, params);
                        }
                        return true;
                    }
                    if (e.getActionMasked() == MotionEvent.ACTION_UP) {
                        if (moved) {
                            SharedPreferences prefs = getSharedPreferences("settings", MODE_PRIVATE);
                            prefs.edit().putInt("bubble_edge_y", edgeY).apply();
                        } else {
                            v.performClick();
                        }
                    }
                    return true;
                }
            });
        }
        hidePanel();
        if (!recording && !processing && pendingText == null && failureMessage == null) return;
        panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER_HORIZONTAL);
        int pad = BubbleStyle.dp(this, 14);
        panel.setPadding(pad, pad, pad, pad);
        panel.setBackground(BubbleStyle.round(BubbleStyle.INK, 24, this));
        panel.setElevation(BubbleStyle.dp(this, 12));

        LinearLayout header = new LinearLayout(this);
        header.setGravity(Gravity.CENTER_VERTICAL);
        header.addView(birdIcon(), BubbleStyle.dp(this, 32), BubbleStyle.dp(this, 32));
        if (recording) {
            wave = new VoiceWave(this);
            header.addView(wave, BubbleStyle.dp(this, 40), BubbleStyle.dp(this, 28));
        }
        TextView title = new TextView(this);
        title.setTextColor(BubbleStyle.MINT);
        title.setTextSize(15);
        title.setText(failureMessage != null ? "  Try again" : pendingText != null ? "  Ready to insert" : processing ? "  Thinking…" : "  Listening…");
        header.addView(title);
        panel.addView(header);

        liveLabel = new TextView(this);
        liveLabel.setTextColor(BubbleStyle.PAPER);
        liveLabel.setTextSize(16);
        liveLabel.setMaxLines(4);
        liveLabel.setEllipsize(android.text.TextUtils.TruncateAt.END);
        liveLabel.setPadding(0, BubbleStyle.dp(this, 8), 0, BubbleStyle.dp(this, 8));
        liveLabel.setText(failureMessage != null ? failureMessage : pendingText != null ? pendingText : processing ? "Preparing your text…" : "Speak naturally…");
        panel.addView(liveLabel, -1, -2);

        LinearLayout controls = new LinearLayout(this);
        controls.setGravity(Gravity.CENTER);
        Button cancel = roundAction("×", "Cancel dictation", BubbleStyle.PAPER, BubbleStyle.INK);
        cancel.setOnClickListener(v -> { cancel(); refreshBubble(); });
        controls.addView(cancel, BubbleStyle.dp(this, 48), BubbleStyle.dp(this, 48));
        if (failureMessage != null && languageMissing) {
            Button setup = new Button(this);
            setup.setText("Get language");
            setup.setAllCaps(false);
            setup.setOnClickListener(v -> {
                cancel(); refreshBubble();
                Intent intent = new Intent(this, SetupActivity.class);
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                startActivity(intent);
            });
            controls.addView(setup);
        } else if (failureMessage != null) {
            Button retry = roundAction("↻", "Retry dictation", BubbleStyle.MINT, BubbleStyle.INK);
            retry.setOnClickListener(v -> { cancel(); start(); refreshBubble(); });
            LinearLayout.LayoutParams rp = new LinearLayout.LayoutParams(BubbleStyle.dp(this, 48), BubbleStyle.dp(this, 48));
            rp.leftMargin = BubbleStyle.dp(this, 16);
            controls.addView(retry, rp);
        } else if (recording || pendingText != null) {
            Button done = roundAction("✓", pendingText != null ? "Insert dictation" : "Finish dictation",
                BubbleStyle.MINT, BubbleStyle.INK);
            done.setOnClickListener(v -> {
                if (pendingText != null) {
                    String text = pendingText;
                    insert(text);
                    cancel();
                    refreshBubble();
                } else finish();
            });
            LinearLayout.LayoutParams dp = new LinearLayout.LayoutParams(BubbleStyle.dp(this, 48), BubbleStyle.dp(this, 48));
            dp.leftMargin = BubbleStyle.dp(this, 16);
            controls.addView(done, dp);
        }
        panel.addView(controls);
        int width = Math.min(BubbleStyle.dp(this, 340),
            getResources().getDisplayMetrics().widthPixels - BubbleStyle.dp(this, 32));
        WindowManager.LayoutParams centered = new WindowManager.LayoutParams(
            width, WindowManager.LayoutParams.WRAP_CONTENT,
            WindowManager.LayoutParams.TYPE_ACCESSIBILITY_OVERLAY,
            WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE | WindowManager.LayoutParams.FLAG_NOT_TOUCH_MODAL,
            PixelFormat.TRANSLUCENT);
        centered.gravity = Gravity.CENTER;
        try { wm.addView(panel, centered); }
        catch (RuntimeException ex) { panel = null; message("Preview could not be displayed"); }
    }

    private ImageView birdIcon() {
        ImageView bird = new ImageView(this);
        bird.setImageResource(R.drawable.mitthu);
        bird.setScaleType(ImageView.ScaleType.CENTER_CROP);
        bird.setBackground(BubbleStyle.round(BubbleStyle.INK, 24, this));
        bird.setClipToOutline(true);
        return bird;
    }

    private Button roundAction(String text, String description, int background, int foreground) {
        Button t = new Button(this);
        t.setText(text);
        t.setTextSize(23);
        t.setTextColor(foreground);
        t.setContentDescription(description);
        t.setAllCaps(false);
        t.setPadding(0, 0, 0, 0);
        t.setMinWidth(0); t.setMinimumWidth(0);
        t.setMinHeight(0); t.setMinimumHeight(0);
        t.setStateListAnimator(null);
        t.setBackgroundTintList(null);
        t.setBackground(BubbleStyle.round(background, 24, this));
        return t;
    }

    private void hidePanel() {
        if (panel != null && wm != null) {
            try { wm.removeView(panel); } catch (RuntimeException ignored) {}
        }
        panel = null;
        liveLabel = null;
        wave = null;
    }

    private void start() {
        if (recording || processing || pendingText != null) return;
        AccessibilityNodeInfo n = field();
        if (n == null) return;
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            message("Allow microphone in Mitthu settings"); return;
        }
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            message("On-device speech recognition unavailable"); return;
        }
        target = AccessibilityNodeInfo.obtain(n);
        int session = ++token;
        try {
            speech = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            speech.setRecognitionListener(new RecognitionListener() {
                boolean current() { return session == token; }
                public void onReadyForSpeech(Bundle b) {}
                public void onBeginningOfSpeech() {}
                public void onRmsChanged(float f) { if (current() && wave != null) wave.level(f); }
                public void onBufferReceived(byte[] b) {}
                public void onPartialResults(Bundle b) {
                    if (!current() || !recording || liveLabel == null) return;
                    AccessibilityNodeInfo now = field();
                    if (target == null || now == null || !target.equals(now)) {
                        liveLabel.setText("  Listening…");
                        return;
                    }
                    ArrayList<String> partial = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    if (partial != null && !partial.isEmpty())
                        liveLabel.setText(formatResult(partial.get(0)));
                }
                public void onEvent(int i, Bundle b) {}
                public void onEndOfSpeech() {
                    if (current()) {
                        recording = false; processing = true; render();
                        handler.postDelayed(() -> {
                            if (current() && processing) fail("Recognition took too long. Tap retry.");
                        }, 15000);
                    }
                }
                public void onError(int error) {
                    if (current()) {
                        languageMissing = error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE ||
                            error == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED;
                        fail(recognitionError(error));
                    }
                }
                public void onResults(Bundle b) {
                    if (!current()) return;
                    ArrayList<String> matches = b.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
                    if (matches == null || matches.isEmpty()) {
                        fail("No speech detected. Tap retry and speak after the mic starts."); return;
                    }
                    pendingText = formatResult(matches.get(0));
                    if (pendingText.isEmpty()) {
                        fail("No speech detected. Tap retry and speak after the mic starts."); return;
                    }
                    recording = false; processing = false;
                    token++;
                    if (speech != null) { speech.destroy(); speech = null; }
                    render();
                }
            });
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,
                getSharedPreferences("settings", MODE_PRIVATE).getString("language", "hi-IN"));
            recording = true;
            render();
            speech.startListening(intent);
        } catch (RuntimeException ex) {
            fail("Speech recognition unavailable. Check microphone access and language downloads.");
        }
    }

    private String formatResult(String text) {
        text = DictationText.polish(text);
        if (getSharedPreferences("settings", MODE_PRIVATE).getBoolean("roman", false)) {
            try {
                return android.icu.text.Transliterator.getInstance("Devanagari-Latin; Latin-ASCII").transliterate(text);
            } catch (RuntimeException ignored) {
                return text;
            }
        }
        return text;
    }

    private void insert(String text) {
        if (text == null || text.isEmpty()) return;
        AccessibilityNodeInfo now = field();
        if (target == null || now == null || !target.equals(now) || !target.refresh()) {
            message("Field changed. Dictation discarded."); return;
        }
        // Never read the field or clipboard. Paste only into the same focused field.
        try {
            ClipboardManager clipboard = (ClipboardManager)getSystemService(CLIPBOARD_SERVICE);
            android.content.ClipData clip = ClipData.newPlainText("Mitthu dictation", text);
            if (android.os.Build.VERSION.SDK_INT >= 33) {
                android.os.PersistableBundle extras = new android.os.PersistableBundle();
                extras.putBoolean("android.content.extra.IS_SENSITIVE", true);
                clip.getDescription().setExtras(extras);
            }
            clipboard.setPrimaryClip(clip);
            if (!now.performAction(AccessibilityNodeInfo.ACTION_PASTE))
                message("Paste unavailable. Text is on clipboard.");
        } catch (RuntimeException ex) {
            message("Could not paste into this field.");
        }
    }

    private String recognitionError(int error) {
        switch (error) {
            case SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE:
                return "Speech language is not downloaded. Open Mitthu settings to get it.";
            case SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED:
                return "Selected language is unsupported. Choose another language in Mitthu settings.";
            case SpeechRecognizer.ERROR_SPEECH_TIMEOUT:
            case SpeechRecognizer.ERROR_NO_MATCH:
                return "No speech detected. Tap retry and speak after the mic starts.";
            case SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS:
                return "Microphone permission is missing. Allow it in Mitthu settings.";
            case SpeechRecognizer.ERROR_AUDIO:
                return "Microphone unavailable. Check whether another app is using it.";
            case SpeechRecognizer.ERROR_RECOGNIZER_BUSY:
                return "Speech recognizer is busy. Wait a moment and retry.";
            default:
                return "Speech recognition failed (code " + error + "). Tap retry.";
        }
    }

    private void fail(String reason) {
        token++;
        recording = false; processing = false; pendingText = null;
        failureMessage = reason;
        if (speech != null) { speech.cancel(); speech.destroy(); speech = null; }
        render();
    }

    private void finish() {
        if (speech != null && recording) {
            recording = false; processing = true; render(); speech.stopListening();
        }
    }
    private void cancel() {
        token++;
        recording = false; processing = false; target = null; pendingText = null; failureMessage = null; languageMissing = false;
        hidePanel();
        if (speech != null) { speech.cancel(); speech.destroy(); speech = null; }
    }
    private void message(String text) { Toast.makeText(this, text, Toast.LENGTH_SHORT).show(); }
    private void hide() {
        if (bubble != null && wm != null) {
            try { wm.removeView(bubble); } catch (RuntimeException ignored) {}
            bubble = null;
        }
    }
    @Override public void onInterrupt() { cancel(); refreshBubble(); }
    @Override public void onDestroy() {
        connected = false; handler.removeCallbacksAndMessages(null); cancel(); hide(); super.onDestroy();
    }
}
