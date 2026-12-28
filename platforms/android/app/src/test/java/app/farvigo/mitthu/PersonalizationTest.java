package app.farvigo.mitthu;
import org.junit.Test;
import java.util.List;
import static org.junit.Assert.*;

public class PersonalizationTest {
    private static final String SAMPLE = "कल meeting ५ बजे है।";
    @Test public void autoRespectsScriptSelection() {
        assertEquals(SAMPLE, SpeechMode.format(SAMPLE, "auto", false));
        assertEquals("kal meeting 5 baje hai.", SpeechMode.format(SAMPLE, "auto", true));
    }
    @Test public void fixedModesOverrideAutoPreference() {
        assertEquals(SAMPLE, SpeechMode.format(SAMPLE, "hindi", true));
        assertEquals("kal meeting 5 baje hai.", SpeechMode.format(SAMPLE, "hinglish", false));
    }
    @Test public void namesAndNumbersSurvive() {
        assertEquals("namaste, main theek hoon. PDF 42", RomanHindi.convert("नमस्ते, मैं ठीक हूँ। PDF ४२"));
        assertEquals("C++ 3.14 ₹99", RomanHindi.convert("C++ 3.14 ₹99"));
    }
    @Test public void historyIsBoundedAndRecentFirst() {
        List<String> entries = List.of();
        for (int i=0; i<60; i++) entries = LocalHistory.prepend(entries, "test" + i);
        assertEquals(50, entries.size());
        assertEquals("test59", entries.get(0));
        assertEquals("test10", entries.get(49));
    }
}
