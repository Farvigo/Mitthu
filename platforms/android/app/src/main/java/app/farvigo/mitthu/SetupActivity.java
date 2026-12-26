package app.farvigo.mitthu;

import android.Manifest;
import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.os.Bundle;
import android.provider.Settings;
import android.speech.SpeechRecognizer;
import android.view.inputmethod.InputMethodManager;
import android.widget.Button;
import android.widget.CheckBox;
import android.widget.LinearLayout;
import android.widget.RadioButton;
import android.widget.RadioGroup;
import android.widget.TextView;

public class SetupActivity extends Activity {
    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        LinearLayout layout = new LinearLayout(this);
        layout.setOrientation(LinearLayout.VERTICAL);
        layout.setPadding(32, 32, 32, 32);
        TextView info = new TextView(this);
        info.setText("Mitthu voice keyboard\nRequires an on-device speech recognizer.");
        layout.addView(info);
        Button permission = new Button(this);
        permission.setText("Allow microphone");
        permission.setOnClickListener(v -> {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) != PackageManager.PERMISSION_GRANTED)
                requestPermissions(new String[]{Manifest.permission.RECORD_AUDIO}, 1);
        });
        layout.addView(permission);
        RadioGroup group = new RadioGroup(this);
        String[] tags = {"hi-IN", "en-IN"};
        String[] labels = {"Hindi / Hinglish", "English (India)"};
        String selected = getSharedPreferences("settings", MODE_PRIVATE).getString("language", "hi-IN");
        for (int i = 0; i < tags.length; i++) {
            RadioButton radio = new RadioButton(this);
            radio.setId(100 + i);
            radio.setText(labels[i]);
            group.addView(radio);
            radio.setChecked(tags[i].equals(selected));
        }
        group.setOnCheckedChangeListener((g, id) -> {
            if (id == 100 || id == 101)
                getSharedPreferences("settings", MODE_PRIVATE).edit().putString("language", tags[id-100]).apply();
        });
        layout.addView(group);
        CheckBox roman = new CheckBox(this);
        roman.setText("Roman Hindi output (experimental)");
        roman.setChecked(getSharedPreferences("settings", MODE_PRIVATE).getBoolean("roman", false));
        roman.setOnCheckedChangeListener((view, checked) ->
            getSharedPreferences("settings", MODE_PRIVATE).edit().putBoolean("roman", checked).apply());
        layout.addView(roman);
        Button enable = new Button(this);
        enable.setText("Enable Mitthu keyboard");
        enable.setOnClickListener(v -> startActivity(new Intent(Settings.ACTION_INPUT_METHOD_SETTINGS)));
        layout.addView(enable);
        Button pick = new Button(this);
        pick.setText("Choose keyboard");
        pick.setOnClickListener(v -> getSystemService(InputMethodManager.class).showInputMethodPicker());
        layout.addView(pick);
        TextView availability = new TextView(this);
        availability.setText(SpeechRecognizer.isOnDeviceRecognitionAvailable(this)
            ? "On-device recognition is available." : "On-device recognition is unavailable on this device.");
        layout.addView(availability);
        setContentView(layout);
    }
}
