package app.farvigo.mitthu;

import org.junit.Test;
import static org.junit.Assert.assertEquals;

public class DictationTextTest {
    @Test public void linuxCleanup() {
        assertEquals("Hello world", DictationText.polish("[music] Hello (inaudible) world"));
        assertEquals("I want to go now.", DictationText.polish("Um, I want to go now, mmm."));
        assertEquals("summer plan hai", DictationText.polish("summer plan hai summer plan hai"));
        assertEquals("call and check", DictationText.polish("call and. check"));
        assertEquals("but, wait", DictationText.polish("but, wait"));
        assertEquals("calculateTotal(items) [0] $1,234.56", DictationText.polish("calculateTotal(items) [0] $1,234.56"));
    }
    @Test public void handlesNull() {
        assertEquals("", DictationText.polish(null));
    }

    @Test public void cleansFillerAndSpacing() {
        assertEquals("hello world!", DictationText.polish("  um, hello  world ! "));
    }

    @Test public void collapsesRepeatedStutter() {
        assertEquals("but continue", DictationText.polish("but but but continue"));
    }

    @Test public void preservesOrdinaryEmphasis() {
        assertEquals("very very good", DictationText.polish("very very good"));
    }

    @Test public void collapsesDevanagariStutter() {
        assertEquals("लेकिन ठीक है।", DictationText.polish("लेकिन लेकिन लेकिन ठीक है।"));
    }

    @Test public void preservesDevanagariEmphasis() {
        assertEquals("बहुत बहुत अच्छा।", DictationText.polish("बहुत बहुत अच्छा।"));
    }

    @Test public void fixesTrailingComma() {
        assertEquals("hello, world.", DictationText.polish("hello, world,"));
    }
}
