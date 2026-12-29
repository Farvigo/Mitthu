package app.farvigo.mitthu;

import java.util.regex.Pattern;

final class DictationText {
    private static final Pattern FILLERS = Pattern.compile(
        "(?iu)(?<![\\p{L}\\p{M}\\p{N}_])(?:um+|uh+|erm+|mmm+|hmm+)(?![\\p{L}\\p{M}\\p{N}_])[,.!?…]*");
    private static final Pattern STUTTER = Pattern.compile(
        "(?iu)(?<![\\p{L}\\p{M}\\p{N}_])([\\p{L}\\p{M}\\p{N}_]+)(?:[,]?\\s+\\1){2,}(?![\\p{L}\\p{M}\\p{N}_])");

    static String polish(String text) {
        if (text == null) return "";
        text = text.replace("\uFFFD", "").replaceAll(
            "(?iu)(?:\\[(?:music|noise|silence|inaudible|applause|laughter)\\]|(?<!\\S)\\((?:music|noise|silence|inaudible|applause|laughter)\\))", " ");
        text = text.replaceAll("\\s+", " ").trim();
        // Bound phrase size because partial results also run on the UI thread.
        for (int i = 0; i < 4; i++) {
            String next = text.replaceAll("(?iu)(?<!\\S)([\\p{L}\\p{M}]+(?: [\\p{L}\\p{M}]+){1,5})(?: \\1)+(?=[ .?!,]|$)", "$1");
            if (next.equals(text)) break;
            text = next;
        }
        text = FILLERS.matcher(text).replaceAll(" ");
        // Preserve ordinary double repetition, such as emphasis.
        text = STUTTER.matcher(text).replaceAll("$1");
        text = text.replaceAll("\\s+([,.;!?।])", "$1").replaceAll("([,;])\\s*[,;]+", "$1");
        text = text.replaceAll("^[,.;:!?…\\s]+", "").replaceAll("[,;]\\s*$", ".");
        text = text.replaceAll("(?i)\\b(and|but|or|because|so|to)[.,]\\s+(?=[a-z])(?!(?:no|wait|actually|instead)\\b)", "$1 ");
        return text.replaceAll("\\s+", " ").trim();
    }

    private DictationText() {}
}
