package app.farvigo.mitthu;

import java.util.regex.Pattern;

final class DictationText {
    private static final Pattern FILLERS = Pattern.compile(
        "(?iu)(?<![\\p{L}\\p{M}\\p{N}_])(?:um+|uh+|erm+|mmm+|hmm+)(?![\\p{L}\\p{M}\\p{N}_])[,.!?…]*");
    private static final Pattern STUTTER = Pattern.compile(
        "(?iu)(?<![\\p{L}\\p{M}\\p{N}_])([\\p{L}\\p{M}\\p{N}_]+)(?:[,]?\\s+\\1){2,}(?![\\p{L}\\p{M}\\p{N}_])");

    static String polish(String text) {
        if (text == null) return "";
        text = FILLERS.matcher(text).replaceAll(" ");
        // Preserve ordinary double repetition, such as emphasis.
        text = STUTTER.matcher(text).replaceAll("$1");
        text = text.replaceAll("\\s+([,.;!?।])", "$1").replaceAll("([,;])\\s*[,;]+", "$1");
        text = text.replaceAll("^[,.;:!?…\\s]+", "").replaceAll("[,;]\\s*$", ".");
        return text.replaceAll("\\s+", " ").trim();
    }

    private DictationText() {}
}
