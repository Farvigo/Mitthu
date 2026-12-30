package app.farvigo.mitthu;

import android.content.Intent;
import android.content.SharedPreferences;
import android.speech.RecognizerIntent;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/** Speech language modes and recognizer intent setup. */
final class SpeechMode {
    static final String AUTO = "auto";
    static final String ENGLISH = "english";
    static final String HINDI = "hindi";
    static final String HINGLISH = "hinglish";
    static final String AUTO_ROMAN = "auto_roman";
    static final String KEY = "speech_mode";
    static final String[] MODES = {AUTO, ENGLISH, HINDI, HINGLISH};
    static final String[] LABELS = {
        "Auto (English + Hindi + Hinglish)",
        "English",
        "Hindi (Devanagari)",
        "Hinglish (Roman)"
    };
    static final String HI = "hi-IN";
    static final String EN = "en-IN";

    private SpeechMode() {}

    static String normalize(String mode) {
        for (String known : MODES) {
            if (known.equals(mode)) return mode;
        }
        return AUTO;
    }

    /**
     * Resolve the saved mode, migrating the old hi-IN/en-IN + roman checkbox
     * settings. No saved language means the old default was never chosen, so
     * new installs and untouched installs move to Auto.
     */
    static String resolve(String savedMode, String legacyLanguage, boolean legacyRoman) {
        if (savedMode != null && !savedMode.isEmpty()) return normalize(savedMode);
        if (EN.equals(legacyLanguage)) return ENGLISH;
        if (legacyRoman) return HINGLISH;
        if (HI.equals(legacyLanguage)) return HINDI;
        return AUTO;
    }

    static String resolve(SharedPreferences prefs) {
        return resolve(
            prefs.getString(KEY, null),
            prefs.getString("language", null),
            prefs.getBoolean("roman", false));
    }

    static boolean roman(String mode, boolean autoRoman) {
        return usesRomanOutput(mode) || (AUTO.equals(normalize(mode)) && autoRoman);
    }

    static String format(String text, String mode, boolean autoRoman) {
        String cleaned = DictationText.polish(text);
        return roman(mode, autoRoman) ? RomanHindi.convert(cleaned) : cleaned;
    }

    static String hint(String mode) {
        switch (normalize(mode)) {
            case ENGLISH:
                return "English (India) only.";
            case HINDI:
                return "Hindi only, written in Devanagari.";
            case HINGLISH:
                return "Hindi + English speech switching, written in Roman Hinglish.";
            default:
                return "Hindi and English switch automatically for mixed Hinglish speech; each language keeps its own script.";
        }
    }

    static ArrayList<String> languages(String mode) {
        ArrayList<String> tags = new ArrayList<>();
        switch (normalize(mode)) {
            case ENGLISH:
                tags.add(EN);
                break;
            case HINDI:
                tags.add(HI);
                break;
            default:
                tags.add(HI);
                tags.add(EN);
                break;
        }
        return tags;
    }

    static String languageLabel(String tag) {
        if (HI.equalsIgnoreCase(tag)) return "Hindi";
        if (EN.equalsIgnoreCase(tag)) return "English (India)";
        return tag;
    }

    static boolean usesLanguageSwitch(String mode, int sdk) {
        String normalized = normalize(mode);
        return sdk >= 34 && (AUTO.equals(normalized) || HINGLISH.equals(normalized));
    }

    static boolean usesRomanOutput(String mode) {
        return HINGLISH.equals(normalize(mode));
    }

    static String initialLanguage(String mode, String deviceLanguage) {
        String normalized = normalize(mode);
        if (ENGLISH.equals(normalized)) return EN;
        if (HINDI.equals(normalized)) return HI;
        String lang = deviceLanguage == null ? "" : deviceLanguage.toLowerCase(Locale.ROOT);
        return "hi".equals(lang) ? HI : EN;
    }

    /**
     * Configure an on-device recognition intent, with optional vocabulary hint
     * words (API 33+ biasing).
     */
    @SuppressWarnings("InlinedApi")
    static void configureIntent(Intent intent, String mode, int sdk, String deviceLanguage,
                                List<String> biasWords) {
        configureIntent(intent, mode, sdk, deviceLanguage);
        if (sdk >= 33 && biasWords != null && !biasWords.isEmpty()) {
            int from = Math.max(0, biasWords.size() - 80);
            intent.putStringArrayListExtra(RecognizerIntent.EXTRA_BIASING_STRINGS,
                new ArrayList<>(biasWords.subList(from, biasWords.size())));
        }
    }

    /**
     * Configure an on-device recognition intent. On API 34+ Auto and Hinglish
     * enable recognizer-side language switching between Hindi and English.
     * Older APIs fall back to one language.
     */
    @SuppressWarnings("InlinedApi")
    static void configureIntent(Intent intent, String mode, int sdk, String deviceLanguage) {
        String normalized = normalize(mode);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, initialLanguage(normalized, deviceLanguage));
        if (usesLanguageSwitch(normalized, sdk)) {
            ArrayList<String> allowed = languages(normalized);
            intent.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_SWITCH,
                RecognizerIntent.LANGUAGE_SWITCH_BALANCED);
            intent.putStringArrayListExtra(RecognizerIntent.EXTRA_LANGUAGE_SWITCH_ALLOWED_LANGUAGES, allowed);
            intent.putExtra(RecognizerIntent.EXTRA_ENABLE_LANGUAGE_DETECTION, true);
            intent.putStringArrayListExtra(RecognizerIntent.EXTRA_LANGUAGE_DETECTION_ALLOWED_LANGUAGES, allowed);
        }
    }
}
