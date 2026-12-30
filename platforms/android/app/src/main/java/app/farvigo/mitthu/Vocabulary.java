package app.farvigo.mitthu;

import android.content.Context;
import android.content.SharedPreferences;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Local vocabulary and correction learning. App-private, excluded from backups.
 * Stores words and short correction pairs only, never full field text.
 * The static text rules are pure Java so unit tests can run on the JVM.
 */
final class Vocabulary {
    static final String AUTO_LEARN = "auto_learn";
    static final int MAX_WORDS = 200;
    static final int MAX_HISTORY = 20;
    private static final Pattern VALID_WORD = Pattern.compile("[\\p{L}\\p{N}][\\p{L}\\p{N}'’\\- ]{1,39}");
    private static final Pattern EDGE = Pattern.compile("^[\\s.,!?;:\"'()\\[\\]]+|[\\s.,!?;:\"'()\\[\\]]+$");
    private static final Set<String> STOPWORDS = new HashSet<>(Arrays.asList(
        "the", "and", "for", "are", "but", "not", "you", "all", "can", "was", "one",
        "our", "out", "this", "that", "with", "from", "they", "have", "been", "what",
        "when", "will", "more", "like", "just", "into", "your", "than", "then", "also",
        "very", "some", "them", "were", "here", "there", "only", "make", "good", "well",
        "hai", "hain", "kar", "aur", "nahi", "kya", "mein", "par", "bhi", "toh", "yeh",
        "woh", "main", "mera", "mere", "meri", "tera", "tum", "hum", "aap", "ek", "ko",
        "ka", "ki", "ke", "se", "ne", "ho", "tha", "the", "thi", "raha", "rahi", "rahe"));

    private final SharedPreferences data;

    Vocabulary(Context context) {
        data = context.getSharedPreferences("vocabulary", Context.MODE_PRIVATE);
    }

    /** Auto-learning is on by default; the switch in Mitthu settings turns it off. */
    static boolean learningEnabled(SharedPreferences settings) {
        return settings.getBoolean(AUTO_LEARN, true);
    }

    static List<String> splitLines(String raw) {
        List<String> out = new ArrayList<>();
        if (raw == null) return out;
        for (String line : raw.split("\n")) {
            if (!line.trim().isEmpty()) out.add(line);
        }
        return out;
    }

    static String joinLines(List<String> items) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < items.size(); i++) {
            if (i > 0) sb.append('\n');
            sb.append(items.get(i));
        }
        return sb.toString();
    }

    static String cleanWord(String word) {
        if (word == null) return "";
        return EDGE.matcher(word).replaceAll("").trim().replaceAll("\\s+", " ");
    }

    /** Return a new list with the word added at the end (newest last). No change means same list. */
    static List<String> addWord(List<String> words, String raw) {
        String word = cleanWord(raw);
        if (!VALID_WORD.matcher(word).matches()) return words;
        if (word.split(" ").length > 3) return words;
        String key = word.toLowerCase(Locale.ROOT);
        List<String> next = new ArrayList<>();
        for (String old : words) {
            if (!old.toLowerCase(Locale.ROOT).equals(key)) next.add(old);
        }
        boolean same = next.size() == words.size() && next.equals(words) && words.contains(word);
        next.add(word);
        while (next.size() > MAX_WORDS) next.remove(0);
        if (same && next.size() == words.size()) return words;
        if (next.equals(words)) return words;
        return next;
    }

    static List<String> removeWord(List<String> words, String raw) {
        String key = cleanWord(raw).toLowerCase(Locale.ROOT);
        List<String> next = new ArrayList<>();
        for (String old : words) {
            if (!old.toLowerCase(Locale.ROOT).equals(key)) next.add(old);
        }
        return next;
    }

    /** Restore the exact spelling and capitals of known words. */
    static String apply(String text, List<String> words) {
        if (text == null || text.isEmpty() || words == null || words.isEmpty()) return text;
        String out = text;
        List<String> sorted = new ArrayList<>();
        Set<String> seen = new HashSet<>();
        for (String raw : words) {
            String word = cleanWord(raw);
            String key = word.toLowerCase(Locale.ROOT);
            if (word.length() < 2 || key.equals(word) || seen.contains(key)) continue;
            seen.add(key);
            sorted.add(word);
        }
        sorted.sort((a, b) -> b.length() - a.length());
        for (String word : sorted) {
            Pattern p = Pattern.compile("(?<![\\p{L}\\p{N}])" + Pattern.quote(word) + "(?![\\p{L}\\p{N}])",
                Pattern.CASE_INSENSITIVE | Pattern.UNICODE_CASE);
            out = p.matcher(out).replaceAll(Matcher.quoteReplacement(word));
        }
        return out;
    }

    static String norm(String s) {
        return s.toLowerCase(Locale.ROOT).replaceAll("[^\\p{L}\\p{N}]+", "");
    }

    static String skeleton(String s) {
        String n = norm(s)
            .replace("ph", "f").replace("wh", "w").replace("ee", "i").replace("oo", "u")
            .replace("ck", "k").replace("qu", "kw").replace("sh", "s").replace("th", "t");
        if (n.isEmpty()) return "";
        String rest = n.substring(1).replaceAll("[aeiouh]", "");
        return n.charAt(0) + rest.replaceAll("(.)\\1+", "$1");
    }

    static int levenshtein(String a, String b) {
        if (a.equals(b)) return 0;
        if (a.isEmpty()) return b.length();
        if (b.isEmpty()) return a.length();
        int[] prev = new int[b.length() + 1];
        int[] curr = new int[b.length() + 1];
        for (int j = 0; j <= b.length(); j++) prev[j] = j;
        for (int i = 1; i <= a.length(); i++) {
            curr[0] = i;
            for (int j = 1; j <= b.length(); j++) {
                int cost = a.charAt(i - 1) == b.charAt(j - 1) ? 0 : 1;
                curr[j] = Math.min(Math.min(curr[j - 1] + 1, prev[j] + 1), prev[j - 1] + cost);
            }
            int[] swap = prev; prev = curr; curr = swap;
        }
        return prev[b.length()];
    }

    static double sim(String a, String b) {
        if (a.isEmpty() && b.isEmpty()) return 1.0;
        if (a.isEmpty() || b.isEmpty()) return 0.0;
        return 1.0 - ((double) levenshtein(a, b) / Math.max(a.length(), b.length()));
    }

    private static boolean isWordChar(char c) {
        return Character.isLetterOrDigit(c) || c == '\'' || c == '’' || c == '-';
    }

    /**
     * Compare the field text from just after insertion with its current text.
     * Returns {wrong, right} for one safe correction, or null.
     * Rules: one edited segment, 1-3 words each, 3-40 characters, similar spelling
     * (or a capitals-only fix), no stopwords, no prefix fragments.
     */
    static String[] inferCorrection(String before, String after) {
        if (before == null || after == null || before.equals(after)) return null;
        int max = Math.min(before.length(), after.length());
        int prefix = 0;
        while (prefix < max && before.charAt(prefix) == after.charAt(prefix)) prefix++;
        // Snap to word boundaries so shared letters do not cut a corrected word.
        while (prefix > 0 && isWordChar(before.charAt(prefix - 1)))
            prefix--;
        int suffix = 0;
        while (suffix < max - prefix
            && before.charAt(before.length() - 1 - suffix) == after.charAt(after.length() - 1 - suffix)) {
            suffix++;
        }
        while (suffix > 0 && suffix < max - prefix
            && (isWordChar(before.charAt(before.length() - suffix))
                || isWordChar(after.charAt(after.length() - suffix)))) {
            suffix--;
        }
        String wrong = cleanWord(before.substring(prefix, before.length() - suffix));
        String right = cleanWord(after.substring(prefix, after.length() - suffix));
        if (wrong.length() < 3 || wrong.length() > 40) return null;
        if (right.length() < 3 || right.length() > 40) return null;
        if (wrong.split(" ").length > 3 || right.split(" ").length > 3) return null;
        if (!VALID_WORD.matcher(wrong).matches() || !VALID_WORD.matcher(right).matches()) return null;
        if (wrong.toLowerCase(Locale.ROOT).equals(right.toLowerCase(Locale.ROOT))) {
            boolean hasCap = !right.equals(right.toLowerCase(Locale.ROOT));
            boolean hasLower = !right.equals(right.toUpperCase(Locale.ROOT));
            return hasCap && hasLower ? new String[]{wrong, right} : null;
        }
        if (STOPWORDS.contains(right.toLowerCase(Locale.ROOT))) return null;
        if (STOPWORDS.contains(wrong.toLowerCase(Locale.ROOT))) return null;
        String w = norm(wrong);
        String r = norm(right);
        if (w.isEmpty() || r.isEmpty() || w.equals(r)) return null;
        if (w.startsWith(r) || r.startsWith(w)) return null;
        double score = 0.55 * sim(w, r) + 0.45 * sim(skeleton(wrong), skeleton(right));
        if (score < 0.72) return null;
        return new String[]{wrong, right};
    }

    List<String> words() {
        return splitLines(data.getString("words", ""));
    }

    List<String> history() {
        return splitLines(data.getString("history", ""));
    }

    private void saveWords(List<String> words) {
        data.edit().putString("words", joinLines(words)).apply();
    }

    private void saveHistory(List<String> history) {
        while (history.size() > MAX_HISTORY) history.remove(0);
        data.edit().putString("history", joinLines(history)).apply();
    }

    void add(String word) {
        List<String> next = addWord(words(), word);
        if (next != words()) saveWords(next);
    }

    /** Learn from one correction. Returns the learned word, or null when nothing new. */
    String learn(String wrong, String right) {
        String clean = cleanWord(right);
        if (clean.isEmpty()) return null;
        List<String> words = words();
        List<String> next = addWord(words, clean);
        if (next.equals(words)) return null;
        saveWords(next);
        List<String> hist = history();
        hist.add(System.currentTimeMillis() + "\t" + cleanWord(wrong) + "\t" + clean);
        saveHistory(hist);
        return clean;
    }

    /** Undo the newest learned word. Returns it, or null when there is nothing to undo. */
    String undoLast() {
        List<String> hist = history();
        if (hist.isEmpty()) return null;
        String last = hist.remove(hist.size() - 1);
        String[] parts = last.split("\t");
        String word = parts.length >= 3 ? parts[2] : "";
        saveHistory(hist);
        if (!word.isEmpty()) saveWords(removeWord(words(), word));
        return word.isEmpty() ? null : word;
    }

    void clear() {
        data.edit().clear().apply();
    }
}
