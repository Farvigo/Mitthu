package app.farvigo.mitthu;

import org.junit.Test;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import static org.junit.Assert.*;

public class VocabularyTest {
    @Test public void infersTailCorrection() {
        String[] fix = Vocabulary.inferCorrection("meeting on Thursday at farvgo office", "meeting on Thursday at Farvigo office");
        assertNotNull(fix);
        assertEquals("farvgo", fix[0]);
        assertEquals("Farvigo", fix[1]);
    }

    @Test public void learnsCapitalsOnlyFix() {
        String[] fix = Vocabulary.inferCorrection("send to farvigo today", "send to Farvigo today");
        assertNotNull(fix);
        assertEquals("Farvigo", fix[1]);
    }

    @Test public void rejectsUnsafeChanges() {
        assertNull(Vocabulary.inferCorrection("same text", "same text"));
        assertNull(Vocabulary.inferCorrection("this is the word", "this is the other"));
        assertNull(Vocabulary.inferCorrection("hello wor", "hello world"));
        assertNull(Vocabulary.inferCorrection("x", "y"));
        assertNull(Vocabulary.inferCorrection("the plan", "a plan"));
        assertNull(Vocabulary.inferCorrection("ok", "okay"));
        assertNull(Vocabulary.inferCorrection("farvigo office", "farvigo"));
    }

    @Test public void addsDeduplicatesAndCaps() {
        List<String> words = Arrays.asList("Mitthu", "Farvigo");
        List<String> next = Vocabulary.addWord(words, "mitthu");
        assertEquals(Arrays.asList("Farvigo", "mitthu"), next);
        assertEquals(words, Vocabulary.addWord(words, "no way this has too many words here"));
        assertEquals(words, Vocabulary.addWord(words, "a"));
        List<String> many = new ArrayList<>();
        for (int i = 0; i < Vocabulary.MAX_WORDS + 5; i++) many = Vocabulary.addWord(many, "word" + i);
        assertEquals(Vocabulary.MAX_WORDS, many.size());
        assertEquals("word5", many.get(0));
    }

    @Test public void appliesCapitalsAndKeepsLowercaseWords() {
        List<String> words = Arrays.asList("Farvigo", "mitthu", "Chintamani Jaipuri");
        assertEquals("Farvigo and Farvigo, not Farvigo.",
            Vocabulary.apply("farvigo and Farvigo, not FArvigo.", words));
        assertEquals("mitthu is here", Vocabulary.apply("mitthu is here", words));
        assertEquals("Chintamani Jaipuri writes", Vocabulary.apply("chintamani jaipuri writes", words));
    }

    @Test public void legacyMixedScriptTextIsUntouched() {
        String sample = "कल meeting ५ बजे है।";
        assertEquals(sample, Vocabulary.apply(sample, Arrays.asList("Farvigo")));
    }
}
