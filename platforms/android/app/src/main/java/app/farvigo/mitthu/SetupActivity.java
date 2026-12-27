package app.farvigo.mitthu;

import android.Manifest;
import android.annotation.TargetApi;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.speech.ModelDownloadListener;
import android.speech.RecognitionSupport;
import android.speech.RecognitionSupportCallback;
import android.speech.RecognizerIntent;
import android.net.Uri;
import android.provider.Settings;
import android.widget.Button;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import android.speech.SpeechRecognizer;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

public class SetupActivity extends Activity {
    private LinearLayout page;
    private TextView status;
    private Button mic;
    private TextView downloadStatus;
    private TextView languageStatus;
    private TextView languageHint;
    private SpeechRecognizer downloader;
    private SpeechRecognizer probe;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int checkToken;
    private ArrayDeque<String> checkQueue;
    private ArrayList<String> checkParts;
    private int downloadToken;
    private ArrayDeque<String> downloadQueue;
    private ArrayList<String> downloadNotes;
    private String downloadingTag;
    private int dp(float n) { return BubbleStyle.dp(this, n); }

    private TextView text(String value, int size, int color) {
        TextView t = new TextView(this);
        t.setText(value); t.setTextSize(size); t.setTextColor(color);
        t.setPadding(0, dp(5), 0, dp(5));
        return t;
    }
    private Button button(String label, Runnable action) {
        Button b = new Button(this);
        b.setAllCaps(false);
        b.setText(label); b.setTextColor(BubbleStyle.INK);
        b.setBackground(BubbleStyle.round(BubbleStyle.MINT, 20, this));
        b.setOnClickListener(v -> action.run());
        LinearLayout.LayoutParams p = new LinearLayout.LayoutParams(-1, dp(54));
        p.topMargin = dp(10);
        page.addView(b, p);
        return b;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().setStatusBarColor(BubbleStyle.INK);
        getWindow().setNavigationBarColor(BubbleStyle.INK);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(BubbleStyle.INK);
        page = new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);
        page.setPadding(dp(24), dp(26), dp(24), dp(32));
        scroll.addView(page);
        ImageView bird = new ImageView(this);
        bird.setImageResource(R.drawable.mitthu);
        bird.setScaleType(ImageView.ScaleType.CENTER_CROP);
        bird.setBackground(BubbleStyle.round(BubbleStyle.INK, 22, this));
        bird.setClipToOutline(true);
        page.addView(bird, dp(72), dp(72));
        page.addView(text("Meet Mitthu", 32, BubbleStyle.WHITE));
        page.addView(text("Your voice, ready to write.", 18, BubbleStyle.MINT));
        page.addView(text("Tap a text box in any supported app, then tap the little parrot. Speak and tap ✓ to insert.", 16, BubbleStyle.PAPER));
        status = text("", 15, BubbleStyle.MINT);
        page.addView(status);
        mic = button("1  ·  Allow microphone", () -> {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
                requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
        });
        button("2  ·  Enable voice bubble", () ->
            startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        page.addView(text("Find Mitthu Voice Bubble in Accessibility and enable it. If it is greyed out, open App info → ⋮ → Allow restricted settings, when Android offers that option.", 14, BubbleStyle.PAPER));
        button("Open Mitthu App info", () -> startActivity(new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS,
            Uri.parse("package:" + getPackageName()))));
        page.addView(text("Language", 20, BubbleStyle.MINT));
        RadioGroup group = new RadioGroup(this);
        final String selected = SpeechMode.resolve(getSharedPreferences("settings", MODE_PRIVATE));
        for (int i = 0; i < SpeechMode.MODES.length; i++) {
            RadioButton r = new RadioButton(this);
            r.setId(100 + i); r.setText(SpeechMode.LABELS[i]); r.setTextColor(BubbleStyle.WHITE);
            group.addView(r); r.setChecked(SpeechMode.MODES[i].equals(selected));
        }
        group.setOnCheckedChangeListener((g, id) -> {
            int index = id - 100;
            if (index >= 0 && index < SpeechMode.MODES.length) {
                getSharedPreferences("settings", MODE_PRIVATE).edit()
                    .putString(SpeechMode.KEY, SpeechMode.MODES[index]).apply();
                updateLanguageHint();
                refreshLanguageStatus();
            }
        });
        page.addView(group);
        languageHint = text("", 14, BubbleStyle.PAPER);
        page.addView(languageHint);
        updateLanguageHint();
        if (Build.VERSION.SDK_INT >= 33) {
            languageStatus = text("", 14, BubbleStyle.MINT);
            page.addView(languageStatus);
            button("Download speech languages for this mode", this::downloadLanguage);
            downloadStatus = text("Android may ask for download approval.", 14, BubbleStyle.PAPER);
            page.addView(downloadStatus);
        } else {
            page.addView(text("Download the needed offline speech languages in Android's speech settings. Auto and Hinglish need both Hindi and English (India).", 14, BubbleStyle.PAPER));
        }
        page.addView(text("Speech stays on the device with Android's on-device recognizer. Password fields are excluded. Pasting uses the clipboard.", 14, BubbleStyle.PAPER));
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this))
            page.addView(text("On-device speech recognition is unavailable on this phone.", 14, BubbleStyle.MINT));
        setContentView(scroll);
    }

    private String currentMode() {
        return SpeechMode.resolve(getSharedPreferences("settings", MODE_PRIVATE));
    }

    private void updateLanguageHint() {
        if (languageHint != null) languageHint.setText(SpeechMode.hint(currentMode()));
    }

    private boolean containsTag(List<String> tags, String wanted) {
        if (tags == null) return false;
        String target = wanted.replace('_', '-').toLowerCase(Locale.ROOT);
        for (String tag : tags) {
            if (tag != null && tag.replace('_', '-').toLowerCase(Locale.ROOT).equals(target)) return true;
        }
        return false;
    }

    @TargetApi(33)
    private String packStatus(RecognitionSupport support, String tag) {
        if (containsTag(support.getInstalledOnDeviceLanguages(), tag)) return "ready";
        if (containsTag(support.getPendingOnDeviceLanguages(), tag)) return "downloading";
        if (containsTag(support.getSupportedOnDeviceLanguages(), tag)) return "download needed";
        return "not supported";
    }

    private void refreshLanguageStatus() {
        if (languageStatus == null) return;
        if (Build.VERSION.SDK_INT < 33) return;
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            languageStatus.setText("On-device speech recognition is unavailable on this phone.");
            return;
        }
        checkToken++;
        final int token = checkToken;
        checkQueue = new ArrayDeque<>(SpeechMode.languages(currentMode()));
        checkParts = new ArrayList<>();
        languageStatus.setText("Checking speech language packs…");
        if (probe == null) probe = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        checkNextLanguage(token);
    }

    @TargetApi(33)
    private void checkNextLanguage(int token) {
        if (token != checkToken) return;
        if (checkQueue == null || checkQueue.isEmpty()) {
            languageStatus.setText("Speech packs: " + String.join(" · ", checkParts));
            return;
        }
        final String tag = checkQueue.removeFirst();
        final String label = SpeechMode.languageLabel(tag);
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, tag);
        try {
            probe.checkRecognitionSupport(intent, getMainExecutor(), new RecognitionSupportCallback() {
                @Override public void onError(int error) {
                    if (token != checkToken) return;
                    checkParts.add(label + ": status unavailable");
                    checkNextLanguage(token);
                }
                @Override public void onSupportResult(RecognitionSupport support) {
                    if (token != checkToken) return;
                    checkParts.add(label + ": " + packStatus(support, tag));
                    checkNextLanguage(token);
                }
            });
        } catch (RuntimeException ex) {
            languageStatus.setText("Speech pack status unavailable. Use the download button.");
        }
    }

    private void downloadLanguage() {
        if (Build.VERSION.SDK_INT < 33) return;
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            downloadStatus.setText("On-device recognition is unavailable.");
            return;
        }
        List<String> tags = SpeechMode.languages(currentMode());
        if (downloader != null) { downloader.destroy(); downloader = null; }
        if (Build.VERSION.SDK_INT < 34) {
            try {
                downloader = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
                for (String tag : tags) {
                    Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                    intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, tag);
                    downloader.triggerModelDownload(intent);
                }
                downloadStatus.setText("Download requested. Try dictation after Android finishes.");
            } catch (RuntimeException ex) {
                downloadStatus.setText("This phone cannot request the download. Check Android speech settings.");
            }
            return;
        }
        downloadToken++;
        final int token = downloadToken;
        downloadQueue = new ArrayDeque<>(tags);
        downloadNotes = new ArrayList<>();
        downloadStatus.setText("Requesting language downloads…");
        startNextDownload(token);
    }

    private void startNextDownload(int token) {
        if (token != downloadToken) return;
        if (downloadQueue == null || downloadQueue.isEmpty()) {
            downloadingTag = null;
            if (downloader != null) { downloader.destroy(); downloader = null; }
            downloadStatus.setText(String.join(" ", downloadNotes) + " Check status above.");
            refreshLanguageStatus();
            return;
        }
        final String tag = downloadQueue.removeFirst();
        downloadingTag = tag;
        final String label = SpeechMode.languageLabel(tag);
        if (downloader != null) { downloader.destroy(); downloader = null; }
        try {
            downloader = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, tag);
            downloadStatus.setText("Requesting " + label + "…");
            if (Build.VERSION.SDK_INT >= 34) {
                downloader.triggerModelDownload(intent, getMainExecutor(), new ModelDownloadListener() {
                    public void onProgress(int percent) {
                        if (token == downloadToken && tag.equals(downloadingTag))
                            downloadStatus.setText("Downloading " + label + ": " + percent + "%");
                    }
                    public void onSuccess() { finishDownload(token, tag, label + " ready."); }
                    public void onScheduled() { finishDownload(token, tag, label + " download scheduled."); }
                    public void onError(int error) {
                        finishDownload(token, tag, label + " download failed (code " + error + ").");
                    }
                });
            }
        } catch (RuntimeException ex) {
            downloadStatus.setText("This phone cannot request the download. Check Android speech settings.");
        }
    }

    private void finishDownload(int token, String tag, String note) {
        if (token != downloadToken || !tag.equals(downloadingTag)) return;
        downloadingTag = null;
        if (downloadNotes != null) downloadNotes.add(note);
        if (downloader != null) { downloader.destroy(); downloader = null; }
        handler.postDelayed(() -> startNextDownload(token), 300);
    }

    @Override protected void onDestroy() {
        handler.removeCallbacksAndMessages(null);
        checkToken++;
        downloadToken++;
        if (downloader != null) { downloader.destroy(); downloader = null; }
        if (probe != null) { probe.destroy(); probe = null; }
        super.onDestroy();
    }
    @Override protected void onResume() {
        super.onResume();
        refreshStatus();
        refreshLanguageStatus();
    }
    private void refreshStatus() {
        if (status == null) return;
        boolean allowed = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
        status.setText((allowed ? "● Mic ready" : "○ Mic permission needed") +
            (MitthuBubbleService.connected ? "    ● Bubble connected" : "    ○ Bubble off"));
        if (mic != null) mic.setText(allowed ? "✓  Microphone allowed" : "1  ·  Allow microphone");
    }
    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        refreshStatus();
    }
}
