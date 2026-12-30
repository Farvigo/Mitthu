package app.farvigo.mitthu;

import android.Manifest;
import android.app.AlertDialog;
import android.widget.CheckBox;
import android.widget.EditText;
import android.view.View;
import android.content.SharedPreferences;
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
    private Button bubble;
    private TextView bubbleHelp;
    private final Runnable connectionChanged = this::refreshStatus;
    private TextView downloadStatus;
    private TextView languageStatus;
    private TextView languageHint;
    private CheckBox autoRoman;
    private TextView historySummary;
    private TextView vocabSummary;
    private SpeechRecognizer downloader;
    private SpeechRecognizer probe;
    private final Handler handler = new Handler(Looper.getMainLooper());
    private int checkToken;
    private boolean resumed;
    private final Handler packHandler = new Handler(Looper.getMainLooper());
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
        bubble = button(bubbleLabel(false), () ->
            startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS)));
        bubbleHelp = text("Find Mitthu Voice Bubble in Accessibility and enable it. If it is greyed out, open App info → ⋮ → Allow restricted settings, when Android offers that option.", 14, BubbleStyle.PAPER);
        page.addView(bubbleHelp);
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
        autoRoman = option("Write Hindi in Roman letters in Auto", SpeechMode.AUTO_ROMAN);
        autoRoman.setOnCheckedChangeListener((v, checked) -> {
            prefs().edit().putBoolean(SpeechMode.AUTO_ROMAN, checked).apply();
            updateLanguageHint();
        });
        languageHint = text("", 14, BubbleStyle.PAPER);
        page.addView(languageHint);
        updateLanguageHint();
        if (Build.VERSION.SDK_INT >= 33) {
            languageStatus = text("", 14, BubbleStyle.MINT);
            page.addView(languageStatus);
            languageStatus.setOnClickListener(v -> refreshLanguageStatus());
            button("Download speech languages for this mode", this::downloadLanguage);
            downloadStatus = text("Android may ask for download approval.", 14, BubbleStyle.PAPER);
            page.addView(downloadStatus);
        } else {
            page.addView(text("Download the needed offline speech languages in Android's speech settings. Auto and Hinglish need both Hindi and English (India).", 14, BubbleStyle.PAPER));
        }
        page.addView(text("Speech stays on the device with Android's on-device recognizer. Password fields are excluded. Pasting uses the clipboard.", 14, BubbleStyle.PAPER));
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this))
            page.addView(text("On-device speech recognition is unavailable on this phone.", 14, BubbleStyle.MINT));
        button("Try a sample without the mic", this::practice);
        page.addView(text("Vocabulary & learning", 20, BubbleStyle.MINT));
        page.addView(text("Mitthu learns words and capitals from your edits after it inserts text. It looks only at the field it just inserted into, for up to 60 seconds. It saves words, not full field text. Known words also help the speech recognizer on Android 13+.", 14, BubbleStyle.PAPER));
        CheckBox learn = new CheckBox(this);
        learn.setText("Learn corrections automatically (vocabulary only)");
        learn.setTextColor(BubbleStyle.WHITE);
        learn.setButtonTintList(android.content.res.ColorStateList.valueOf(BubbleStyle.MINT));
        learn.setChecked(Vocabulary.learningEnabled(prefs()));
        learn.setOnCheckedChangeListener((v, on) -> prefs().edit()
            .putBoolean(Vocabulary.AUTO_LEARN, on).apply());
        page.addView(learn);
        vocabSummary = text("", 14, BubbleStyle.PAPER);
        page.addView(vocabSummary);
        button("Add a word", this::addWordDialog);
        button("Undo last learned word", () -> {
            String undone = new Vocabulary(this).undoLast();
            refreshVocab();
            if (undone != null) new AlertDialog.Builder(this).setMessage("Removed: " + undone)
                .setPositiveButton("OK", null).show();
        });
        button("Clear vocabulary", () -> new AlertDialog.Builder(this)
            .setTitle("Clear your vocabulary on this phone?")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Clear", (dialog, which) -> {
                new Vocabulary(this).clear();
                refreshVocab();
            }).show());
        page.addView(text("Private history", 20, BubbleStyle.MINT));
        page.addView(text("Optional, on this phone only. Only successful insertions count. No audio is saved. Turning a switch off keeps older entries until you clear them.", 14, BubbleStyle.PAPER));
        option("Count dictations and words", LocalHistory.COUNTS);
        option("Save the last 50 inserted texts", LocalHistory.TEXT);
        historySummary = text("", 14, BubbleStyle.PAPER);
        page.addView(historySummary);
        button("View saved texts", this::showHistory);
        button("Clear history and counts", () -> new AlertDialog.Builder(this)
            .setTitle("Clear saved texts and counts on this phone?")
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Clear", (dialog, which) -> {
                new LocalHistory(this).clear();
                refreshHistory();
            }).show());
        setContentView(scroll);
    }

    private SharedPreferences prefs() { return getSharedPreferences("settings", MODE_PRIVATE); }

    private CheckBox option(String label, String key) {
        CheckBox check = new CheckBox(this);
        check.setText(label);
        check.setTextColor(BubbleStyle.WHITE);
        check.setButtonTintList(android.content.res.ColorStateList.valueOf(BubbleStyle.MINT));
        check.setChecked(prefs().getBoolean(key, false));
        check.setOnCheckedChangeListener((v, on) -> prefs().edit().putBoolean(key, on).apply());
        page.addView(check);
        return check;
    }

    private void refreshHistory() {
        historySummary.setText(new LocalHistory(this).summary());
    }

    private void refreshVocab() {
        if (vocabSummary == null) return;
        List<String> words = new Vocabulary(this).words();
        if (words.isEmpty()) {
            vocabSummary.setText("No saved words yet.");
            return;
        }
        String shown = String.join(", ", words.subList(Math.max(0, words.size() - 8), words.size()));
        vocabSummary.setText(words.size() + " word" + (words.size() == 1 ? "" : "s")
            + " on this phone: " + (words.size() > 8 ? "… " : "") + shown);
    }

    private void addWordDialog() {
        final EditText input = new EditText(this);
        input.setHint("Word or name");
        new AlertDialog.Builder(this).setTitle("Add a word to your vocabulary")
            .setView(input)
            .setNegativeButton("Cancel", null)
            .setPositiveButton("Add", (dialog, which) -> {
                new Vocabulary(this).add(input.getText().toString());
                refreshVocab();
            }).show();
    }

    private void showHistory() {
        List<String> entries = new LocalHistory(this).recent();
        AlertDialog.Builder builder = new AlertDialog.Builder(this).setTitle("Saved on this phone")
            .setNegativeButton("Close", null);
        if (entries.isEmpty()) builder.setMessage("No saved texts.");
        else builder.setItems(entries.toArray(new String[0]), (dialog, i) -> {
            AlertDialog detail = new AlertDialog.Builder(this).setTitle("Saved text")
                .setMessage(entries.get(i)).setPositiveButton("Close", null).create();
            detail.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
            detail.show();
            ((TextView)detail.findViewById(android.R.id.message)).setTextIsSelectable(true);
        });
        AlertDialog list = builder.create();
        list.getWindow().addFlags(android.view.WindowManager.LayoutParams.FLAG_SECURE);
        list.show();
    }

    private void practice() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setPadding(dp(20), dp(10), dp(20), dp(10));
        EditText first = new EditText(this);
        first.setHint("Original field");
        EditText second = new EditText(this);
        second.setHint("Other field");
        for (EditText field : new EditText[]{first, second}) {
            field.setShowSoftInputOnFocus(false);
            field.setSaveEnabled(false);
            box.addView(field);
        }
        Button preview = new Button(this);
        preview.setText("Preview sample");
        preview.setOnClickListener(v -> MitthuBubbleService.practice(this));
        box.addView(preview);
        AlertDialog dialog = new AlertDialog.Builder(this).setTitle("Try dictation")
            .setMessage("Tap Preview, then ✓ to paste. Try switching fields before ✓ to test recovery. Samples stay out of history. Pasting replaces the clipboard.")
            .setView(box).setNegativeButton("Close", null).create();
        dialog.getWindow().setGravity(android.view.Gravity.TOP);
        dialog.setOnDismissListener(v -> MitthuBubbleService.endPractice());
        dialog.show();
        first.requestFocus();
    }

    private String currentMode() {
        return SpeechMode.resolve(getSharedPreferences("settings", MODE_PRIVATE));
    }

    private void updateLanguageHint() {
        String mode = currentMode();
        boolean auto = SpeechMode.AUTO.equals(mode);
        autoRoman.setVisibility(auto ? View.VISIBLE : View.GONE);
        String hint = auto && autoRoman.isChecked() ? "Hindi and English in Roman letters." : SpeechMode.hint(mode);
        if (auto || SpeechMode.HINGLISH.equals(mode)) {
            hint = Build.VERSION.SDK_INT >= 34 ? "Android can switch between Hindi and English when supported."
                : "This Android version listens in one language at a time.";
            hint += " Example → " + SpeechMode.format("कल meeting ५ बजे है।", mode, autoRoman.isChecked());
        }
        languageHint.setText(hint);
    }

    private static boolean containsTag(List<String> tags, String wanted) {
        if (tags == null) return false;
        String target = wanted.replace('_', '-').toLowerCase(Locale.ROOT);
        for (String tag : tags) {
            if (tag != null && tag.replace('_', '-').toLowerCase(Locale.ROOT).equals(target)) return true;
        }
        return false;
    }

    static String packStatus(String tag, List<String> installed, List<String> pending,
                             List<String> supported) {
        if (containsTag(installed, tag)) return "ready";
        if (containsTag(pending, tag)) return "downloading";
        if (containsTag(supported, tag)) return "download needed";
        return "not supported";
    }

    private void closeProbe() {
        // Invalidate callbacks before destroying the recognizer, including late timeouts.
        checkToken++;
        packHandler.removeCallbacksAndMessages(null);
        if (probe != null) { probe.destroy(); probe = null; }
    }

    private void refreshLanguageStatus() {
        if (!resumed || languageStatus == null || Build.VERSION.SDK_INT < 33) return;
        closeProbe();
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            languageStatus.setText("On-device speech recognition is unavailable on this phone.");
            return;
        }
        checkQueue = new ArrayDeque<>(SpeechMode.languages(currentMode()));
        checkParts = new ArrayList<>();
        languageStatus.setText("Checking speech language packs…");
        checkNextLanguage(0);
    }

    @TargetApi(33)
    private void checkNextLanguage(int attempt) {
        if (checkQueue.isEmpty()) {
            closeProbe();
            languageStatus.setText("Speech packs: " + String.join(" · ", checkParts));
            return;
        }
        final int token = ++checkToken;
        final String tag = checkQueue.getFirst();
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, tag);
        packHandler.postDelayed(() -> probeFailed(token, attempt, "timeout"), 4000);
        try {
            // Never reuse the binding across backgrounding or a failed support check.
            if (probe == null) probe = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
            probe.checkRecognitionSupport(intent, getMainExecutor(), new RecognitionSupportCallback() {
                @Override public void onError(int error) {
                    probeFailed(token, attempt, Integer.toString(error));
                }
                @Override public void onSupportResult(RecognitionSupport support) {
                    if (token != checkToken) return;
                    finishPack(packStatus(tag, support.getInstalledOnDeviceLanguages(),
                        support.getPendingOnDeviceLanguages(), support.getSupportedOnDeviceLanguages()));
                }
            });
        } catch (RuntimeException ex) {
            probeFailed(token, attempt, ex.getClass().getSimpleName());
        }
    }

    @TargetApi(33)
    private void probeFailed(int token, int attempt, String reason) {
        if (token != checkToken) return;
        android.util.Log.w("MitthuPacks", "Support check failed (" + reason + "), attempt " + (attempt + 1));
        closeProbe();
        if (attempt == 0) {
            packHandler.postDelayed(() -> checkNextLanguage(1), 750);
        } else {
            finishPack("couldn’t check");
        }
    }

    @TargetApi(33)
    private void finishPack(String result) {
        packHandler.removeCallbacksAndMessages(null);
        checkParts.add(SpeechMode.languageLabel(checkQueue.removeFirst()) + ": " + result);
        checkNextLanguage(0);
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
        closeProbe();
        downloadToken++;
        if (downloader != null) { downloader.destroy(); downloader = null; }
        super.onDestroy();
    }
    @Override protected void onResume() {
        super.onResume();
        resumed = true;
        refreshHistory();
        refreshVocab();
        MitthuBubbleService.connectionListener = connectionChanged;
        refreshStatus();
        refreshLanguageStatus();
    }
    @Override protected void onPause() {
        resumed = false;
        closeProbe();
        if (MitthuBubbleService.connectionListener == connectionChanged)
            MitthuBubbleService.connectionListener = null;
        super.onPause();
    }

    static String bubbleLabel(boolean connected) {
        return connected ? "✓  Voice bubble enabled" : "2  ·  Enable voice bubble";
    }

    private void refreshStatus() {
        if (status == null) return;
        boolean allowed = checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED;
        boolean connected = MitthuBubbleService.connected;
        bubble.setText(bubbleLabel(connected));
        bubbleHelp.setVisibility(connected ? android.view.View.GONE : android.view.View.VISIBLE);
        status.setText((allowed ? "● Mic ready" : "○ Mic permission needed") +
            (connected ? "    ● Bubble connected" : "    ○ Bubble off"));
        if (mic != null) mic.setText(allowed ? "✓  Microphone allowed" : "1  ·  Allow microphone");
    }
    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(code, permissions, results);
        refreshStatus();
    }
}
