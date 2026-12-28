package app.farvigo.mitthu;

import android.content.Context;
import android.content.SharedPreferences;
import org.json.JSONArray;
import org.json.JSONException;
import java.util.ArrayList;
import java.util.List;

/** App-private, excluded from backups. No audio, app names or field contents. */
final class LocalHistory {
    static final int LIMIT = 50;
    static final String COUNTS = "save_counts", TEXT = "save_text";
    private final SharedPreferences data;

    LocalHistory(Context context) {
        data = context.getSharedPreferences("local_history", Context.MODE_PRIVATE);
    }

    static List<String> prepend(List<String> old, String text) {
        List<String> next = new ArrayList<>();
        next.add(text);
        next.addAll(old.subList(0, Math.min(old.size(), LIMIT - 1)));
        return next;
    }

    List<String> recent() {
        List<String> rows = new ArrayList<>();
        try {
            JSONArray array = new JSONArray(data.getString("entries", "[]"));
            for (int i = 0; i < array.length(); i++) rows.add(array.getString(i));
        } catch (JSONException ignored) {}
        return rows;
    }

    void record(String text, boolean counts, boolean saveText) {
        if ((!counts && !saveText) || text.trim().isEmpty()) return;
        SharedPreferences.Editor edit = data.edit();
        if (counts) {
            edit.putLong("sessions", data.getLong("sessions", 0) + 1);
            edit.putLong("words", data.getLong("words", 0) + text.trim().split("\\s+").length);
        }
        if (saveText) edit.putString("entries", new JSONArray(prepend(recent(), text)).toString());
        edit.apply();
    }

    String summary() {
        return data.getLong("sessions", 0) + " dictations · " + data.getLong("words", 0)
            + " words · " + recent().size() + " saved texts";
    }

    void clear() { data.edit().clear().apply(); }
}
