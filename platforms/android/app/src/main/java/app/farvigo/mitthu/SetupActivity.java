package app.farvigo.mitthu;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.speech.ModelDownloadListener;
import android.speech.RecognizerIntent;
import android.net.Uri;
import android.provider.Settings;
import android.view.Gravity;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.ScrollView;
import android.widget.TextView;
import android.speech.SpeechRecognizer;

public class SetupActivity extends Activity {
    private LinearLayout page;
    private TextView status;
    private Button mic;
    private TextView downloadStatus;
    private SpeechRecognizer downloader;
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
        String[] tags = {"hi-IN", "en-IN"};
        String[] labels = {"Hindi / Hinglish", "English (India)"};
        String selected = getSharedPreferences("settings", MODE_PRIVATE).getString("language", "hi-IN");
        for (int i = 0; i < tags.length; i++) {
            RadioButton r = new RadioButton(this);
            r.setId(100 + i); r.setText(labels[i]); r.setTextColor(BubbleStyle.WHITE);
            group.addView(r); r.setChecked(tags[i].equals(selected));
        }
        group.setOnCheckedChangeListener((g, id) -> {
            if (id == 100 || id == 101)
                getSharedPreferences("settings", MODE_PRIVATE).edit().putString("language", tags[id-100]).apply();
        });
        page.addView(group);
        if (Build.VERSION.SDK_INT >= 33) {
            button("Download selected speech language", this::downloadLanguage);
            downloadStatus = text("Android may ask for download approval.", 14, BubbleStyle.PAPER);
            page.addView(downloadStatus);
        } else {
            page.addView(text("Download the selected offline speech language in Android's speech settings.", 14, BubbleStyle.PAPER));
        }
        CheckBox roman = new CheckBox(this);
        roman.setText("Roman Hindi (experimental)"); roman.setTextColor(BubbleStyle.WHITE);
        roman.setChecked(getSharedPreferences("settings", MODE_PRIVATE).getBoolean("roman", false));
        roman.setOnCheckedChangeListener((v, checked) ->
            getSharedPreferences("settings", MODE_PRIVATE).edit().putBoolean("roman", checked).apply());
        page.addView(roman);
        page.addView(text("Speech stays on the device with Android's on-device recognizer. Password fields are excluded. Pasting uses the clipboard.", 14, BubbleStyle.PAPER));
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this))
            page.addView(text("On-device speech recognition is unavailable on this phone.", 14, BubbleStyle.MINT));
        setContentView(scroll);
    }
    private void downloadLanguage() {
        if (Build.VERSION.SDK_INT < 33) return;
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            downloadStatus.setText("On-device recognition is unavailable.");
            return;
        }
        if (downloader != null) { downloader.destroy(); downloader = null; }
        try {
            downloader = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
            intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,
                getSharedPreferences("settings", MODE_PRIVATE).getString("language", "hi-IN"));
            downloadStatus.setText("Requesting language download…");
            if (Build.VERSION.SDK_INT >= 34) {
                downloader.triggerModelDownload(intent, getMainExecutor(), new ModelDownloadListener() {
                    public void onProgress(int percent) { downloadStatus.setText("Downloading: " + percent + "%"); }
                    public void onSuccess() { downloadStatus.setText("Language ready. Try dictation again."); }
                    public void onScheduled() { downloadStatus.setText("Download scheduled. Try again after it finishes."); }
                    public void onError(int error) { downloadStatus.setText("Download failed (code " + error + "). Check network or choose another language."); }
                });
            } else {
                downloader.triggerModelDownload(intent);
                downloadStatus.setText("Download requested. Try dictation after it finishes.");
            }
        } catch (RuntimeException ex) {
            downloadStatus.setText("This phone cannot request the download. Check Android speech settings.");
        }
    }
    @Override protected void onDestroy() {
        if (downloader != null) { downloader.destroy(); downloader = null; }
        super.onDestroy();
    }
    @Override protected void onResume() {
        super.onResume();
        refreshStatus();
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
