package app.farvigo.mitthu;

import android.Manifest;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.inputmethodservice.InputMethodService;
import android.os.Bundle;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.text.InputType;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputConnection;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;
import java.util.ArrayList;
import java.util.regex.Pattern;

public class MitthuIme extends InputMethodService {
    private SpeechRecognizer recognizer;
    private Button button;
    private TextView status;
    private boolean listening;
    private boolean processing;
    private boolean sensitive;
    private long fieldGeneration;
    private long listeningGeneration;
    private long recognitionToken;
    private static final Pattern FILLERS = Pattern.compile(
        "(?i)(?<![\\p{L}\\p{N}_])(?:um+|uh+|erm+|mmm+|hmm+)(?![\\p{L}\\p{N}_])[,.!?…]*");

    static String polish(String text) {
        if (text == null) return "";
        text = FILLERS.matcher(text).replaceAll(" ");
        text = text.replaceAll("\\s+([,.;!?])", "$1").replaceAll("([,;])\\s*[,;]+", "$1");
        text = text.replaceAll("^[,.;:!?…\\s]+", "").replaceAll("[,;]\\s*$", ".");
        return text.replaceAll("\\s+", " ").trim();
    }

    static boolean isSensitive(int type) {
        int cls = type & InputType.TYPE_MASK_CLASS;
        int variation = type & InputType.TYPE_MASK_VARIATION;
        if (cls == InputType.TYPE_CLASS_NUMBER)
            return variation == InputType.TYPE_NUMBER_VARIATION_PASSWORD;
        return cls == InputType.TYPE_CLASS_TEXT &&
            (variation == InputType.TYPE_TEXT_VARIATION_PASSWORD ||
             variation == InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD ||
             variation == InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD);
    }

    @Override public View onCreateInputView() {
        LinearLayout layout = new LinearLayout(this);
        layout.setPadding(24, 24, 24, 24);
        button = new Button(this);
        button.setText("Mitthu • Dictate");
        button.setOnClickListener(v -> toggle());
        layout.addView(button);
        status = new TextView(this);
        status.setPadding(16, 0, 0, 0);
        layout.addView(status);
        update("Ready");
        return layout;
    }

    private void update(String message) {
        if (status != null) status.setText(message);
        if (button != null) {
            button.setEnabled(!sensitive && !processing);
            button.setText(listening ? "Stop" : "Mitthu • Dictate");
        }
    }

    @Override public void onStartInput(EditorInfo info, boolean restarting) {
        super.onStartInput(info, restarting);
        fieldGeneration++;
        cancelRecognition();
        sensitive = isSensitive(info.inputType);
        update(sensitive ? "Disabled for password fields" : "Ready");
    }

    private void toggle() {
        if (sensitive || processing) return;
        if (listening && recognizer != null) {
            recognizer.stopListening();
            listening = false;
            processing = true;
            update("Transcribing…");
            return;
        }
        if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED) {
            update("Grant microphone access in Mitthu settings");
            return;
        }
        if (!SpeechRecognizer.isOnDeviceRecognitionAvailable(this)) {
            update("On-device recognition unavailable");
            return;
        }
        // Each recognition owns a listener. Late callbacks from a cancelled
        // session must never commit into a newer editor.
        cancelRecognition();
        final long token = ++recognitionToken;
        recognizer = SpeechRecognizer.createOnDeviceSpeechRecognizer(this);
        recognizer.setRecognitionListener(new RecognitionListener() {
            private boolean current() { return token == recognitionToken; }
            @Override public void onResults(Bundle results) {
                if (current()) finishRecognition(results);
            }
            @Override public void onError(int error) {
                if (current()) {
                    cancelRecognition();
                    update("Recognition unavailable or interrupted");
                }
            }
            @Override public void onReadyForSpeech(Bundle params) {}
            @Override public void onBeginningOfSpeech() {}
            @Override public void onRmsChanged(float rms) {}
            @Override public void onBufferReceived(byte[] buffer) {}
            @Override public void onEndOfSpeech() {
                if (current()) {
                    listening = false;
                    processing = true;
                    update("Transcribing…");
                }
            }
            @Override public void onPartialResults(Bundle partial) {}
            @Override public void onEvent(int event, Bundle params) {}
        });
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE,
            getSharedPreferences("settings", MODE_PRIVATE).getString("language", "hi-IN"));
        listeningGeneration = fieldGeneration;
        listening = true;
        update("Listening…");
        recognizer.startListening(intent);
    }

    private void cancelRecognition() {
        recognitionToken++;
        listening = false;
        processing = false;
        if (recognizer != null) {
            recognizer.cancel();
            recognizer.destroy();
            recognizer = null;
        }
    }

    @Override public void onFinishInput() {
        fieldGeneration++;
        cancelRecognition();
        super.onFinishInput();
    }

    @Override public void onDestroy() {
        cancelRecognition();
        super.onDestroy();
    }

    private void finishRecognition(Bundle results) {
        listening = false;
        processing = false;
        if (!sensitive && listeningGeneration == fieldGeneration) {
            ArrayList<String> matches = results.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
            InputConnection connection = getCurrentInputConnection();
            if (matches != null && !matches.isEmpty() && connection != null) {
                String text = polish(matches.get(0));
                if (getSharedPreferences("settings", MODE_PRIVATE).getBoolean("roman", false)) {
                    text = android.icu.text.Transliterator.getInstance("Devanagari-Latin; Latin-ASCII")
                        .transliterate(text);
                }
                if (!text.isEmpty()) connection.commitText(text, 1);
            }
        }
        cancelRecognition();
        update("Ready");
    }
}
