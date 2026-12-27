package app.farvigo.mitthu;

import org.junit.Test;
import static org.junit.Assert.assertEquals;
import static org.junit.Assert.assertFalse;
import static org.junit.Assert.assertTrue;

public class SpeechModeTest {
    @Test public void defaultsToAutoWithoutSavedSettings() {
        assertEquals(SpeechMode.AUTO, SpeechMode.resolve(null, null, false));
        assertEquals(SpeechMode.AUTO, SpeechMode.resolve("", null, false));
    }

    @Test public void migratesLegacyLanguageAndRomanPreferences() {
        assertEquals(SpeechMode.ENGLISH, SpeechMode.resolve(null, "en-IN", false));
        assertEquals(SpeechMode.HINDI, SpeechMode.resolve(null, "hi-IN", false));
        assertEquals(SpeechMode.HINGLISH, SpeechMode.resolve(null, "hi-IN", true));
        assertEquals(SpeechMode.HINGLISH, SpeechMode.resolve(null, null, true));
    }

    @Test public void savedModeWinsOverLegacyPreferences() {
        assertEquals(SpeechMode.AUTO, SpeechMode.resolve(SpeechMode.AUTO, "hi-IN", true));
        assertEquals(SpeechMode.ENGLISH, SpeechMode.resolve(SpeechMode.ENGLISH, "hi-IN", true));
        assertEquals(SpeechMode.HINDI, SpeechMode.resolve(SpeechMode.HINDI, "en-IN", true));
    }

    @Test public void unknownModeFallsBackToAuto() {
        assertEquals(SpeechMode.AUTO, SpeechMode.normalize("klingon"));
    }

    @Test public void languagesMatchMode() {
        assertEquals(2, SpeechMode.languages(SpeechMode.AUTO).size());
        assertEquals(2, SpeechMode.languages(SpeechMode.HINGLISH).size());
        assertEquals(SpeechMode.EN, SpeechMode.languages(SpeechMode.ENGLISH).get(0));
        assertEquals(1, SpeechMode.languages(SpeechMode.ENGLISH).size());
        assertEquals(SpeechMode.HI, SpeechMode.languages(SpeechMode.HINDI).get(0));
        assertEquals(1, SpeechMode.languages(SpeechMode.HINDI).size());
    }

    @Test public void languageSwitchOnlyOnAndroid14PlusForMixedModes() {
        assertTrue(SpeechMode.usesLanguageSwitch(SpeechMode.AUTO, 34));
        assertTrue(SpeechMode.usesLanguageSwitch(SpeechMode.HINGLISH, 36));
        assertFalse(SpeechMode.usesLanguageSwitch(SpeechMode.AUTO, 33));
        assertFalse(SpeechMode.usesLanguageSwitch(SpeechMode.ENGLISH, 36));
        assertFalse(SpeechMode.usesLanguageSwitch(SpeechMode.HINDI, 36));
    }

    @Test public void romanOutputOnlyForHinglish() {
        assertTrue(SpeechMode.usesRomanOutput(SpeechMode.HINGLISH));
        assertFalse(SpeechMode.usesRomanOutput(SpeechMode.AUTO));
        assertFalse(SpeechMode.usesRomanOutput(SpeechMode.ENGLISH));
        assertFalse(SpeechMode.usesRomanOutput(SpeechMode.HINDI));
    }

    @Test public void initialLanguageUsesModeAndDeviceLocale() {
        assertEquals(SpeechMode.EN, SpeechMode.initialLanguage(SpeechMode.ENGLISH, "hi"));
        assertEquals(SpeechMode.HI, SpeechMode.initialLanguage(SpeechMode.HINDI, "en"));
        assertEquals(SpeechMode.HI, SpeechMode.initialLanguage(SpeechMode.AUTO, "hi"));
        assertEquals(SpeechMode.EN, SpeechMode.initialLanguage(SpeechMode.AUTO, "en"));
        assertEquals(SpeechMode.EN, SpeechMode.initialLanguage(SpeechMode.HINGLISH, "fr"));
    }
}
