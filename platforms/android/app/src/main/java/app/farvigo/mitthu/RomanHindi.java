package app.farvigo.mitthu;

import java.text.Normalizer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import static app.farvigo.mitthu.RomanTables.*;

final class RomanHindi {
    private static final Pattern WORD = Pattern.compile("[\u0900-\u0963\u0966-\u097f]+");

    static String convert(String input) {
        String text = Normalizer.normalize(input, Normalizer.Form.NFC);
        Matcher matcher = WORD.matcher(text);
        StringBuffer result = new StringBuffer();
        while (matcher.find()) {
            matcher.appendReplacement(result, Matcher.quoteReplacement(word(matcher.group())));
        }
        matcher.appendTail(result);
        return result.toString().replace('।', '.').replace('॥', '.')
            .replaceAll("[ \\t]+", " ").replaceAll("\\s+([,.;:!?])", "$1").trim();
    }

    private static String word(String value) {
        if (HINDI_WORDS.containsKey(value)) return HINDI_WORDS.get(value);
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < value.length();) {
            String c = String.valueOf(value.charAt(i++));
            if (DEV_CONSONANTS.containsKey(c)) {
                String base = DEV_CONSONANTS.get(c);
                if (value.startsWith("़", i)) {
                    base = DEV_NUKTA.getOrDefault(c, base);
                    i++;
                }
                out.append(base);
                if (i == value.length()) continue;
                String next = String.valueOf(value.charAt(i));
                if (next.equals("्")) i++;
                else if (DEV_MATRAS.containsKey(next)) { out.append(DEV_MATRAS.get(next)); i++; }
                else out.append('a');
            } else if (!c.equals("़")) {
                out.append(DEV_VOWELS.getOrDefault(c, DEV_MATRAS.getOrDefault(c,
                    DEV_SIGNS.getOrDefault(c, DEV_DIGITS.getOrDefault(c, c)))));
            }
        }
        return out.toString();
    }
}
