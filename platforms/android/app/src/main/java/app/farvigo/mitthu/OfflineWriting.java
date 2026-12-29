package app.farvigo.mitthu;

import java.util.Locale;
import java.util.regex.*;

final class OfflineWriting {
    static final String[] STYLES = {"Default","Formal","Casual","Very casual","Excited","Bullets","Email"};
    private static final Pattern COMMAND = Pattern.compile(
        "(?i)^(?:hey )?(?:mitthu )?command[,:; -]+(?:make it )?(formal|very casual|casual|excited|bullets|email|shorten|fix grammar)[,:; -]+(.+)$");
    static String format(String text, String style, boolean commands, String rules) {
        Matcher command = COMMAND.matcher(text);
        if (commands && command.matches()) {
            style = command.group(1);
            text = command.group(2);
        }
        for (String line : rules.split("\n")) {
            String[] pair = line.split("=>",2);
            if (pair.length != 2 || pair[0].trim().isEmpty() || pair[1].trim().isEmpty()) continue;
            if (text.length() > 16000 || (long) text.length() * pair[1].length() > 1000000L) continue;
            text = Pattern.compile("(?iu)(?<![\\p{L}\\p{M}\\p{N}_])"+Pattern.quote(pair[0].trim())+
                "(?![\\p{L}\\p{M}\\p{N}_])").matcher(text).replaceAll(Matcher.quoteReplacement(pair[1].trim()));
            if (text.length() > 16000) break;
        }
        style = style.toLowerCase(Locale.ROOT);
        if (text.isEmpty() || style.equals("default")) return text;
        String t = text.replaceAll("\\bi\\b","I");
        if (style.equals("very casual")) return t.toLowerCase(Locale.ROOT).replaceAll("[.!?]+$","").replaceAll(";\\s*",", ");
        if (style.equals("shorten"))
            t = t.replaceAll("(?i)\\b(you know|i mean|kind of|sort of|basically|actually|really|simply|just|very)\\b[, ]*","").trim();
        if (style.equals("fix grammar"))
            t = t.replaceAll("(?i)\\bdont\\b","don't").replaceAll("(?i)\\bcant\\b","can't").replaceAll("(?i)\\bim\\b","I'm");
        if (t.isEmpty()) return text;
        if (style.equals("bullets")) {
            String[] parts = t.split("(?<=[.!?।])\\s+|;\\s*");
            if (parts.length == 1 && t.split(",\\s+").length >= 3) parts = t.split(",\\s+");
            StringBuilder out = new StringBuilder();
            for (String part : parts) {
                String p = part.trim().replaceAll("[.!?]+$","");
                if (!p.isEmpty()) out.append("- ").append(caps(p)).append("\n");
            }
            return out.length() == 0 ? text : out.toString().trim();
        }
        if (style.equals("casual")) return caps(t.replaceAll(";\\s*",", "));
        if (style.equals("excited")) {
            t = caps(t.replaceAll("\\.(?=\\s|$)","!").replaceAll("!{2,}","!"));
            return t.matches("(?s).*[!?]$") ? t : t+"!";
        }
        t = caps(t.replaceAll(";\\s*",". "));
        return t.matches("(?s).*[.!?।]$") ? t : t+".";
    }
    private static String caps(String t) {
        StringBuilder b = new StringBuilder(t);
        boolean start = true;
        for (int i=0;i<t.length();i++) {
            char c=t.charAt(i);
            if (Character.isWhitespace(c)) continue;
            if (start) b.setCharAt(i,Character.toUpperCase(c));
            start = ".!?।".indexOf(c)>=0 && i+1<t.length() && Character.isWhitespace(t.charAt(i+1));
        }
        return b.toString();
    }
}
