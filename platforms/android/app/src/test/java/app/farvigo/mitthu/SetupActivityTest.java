package app.farvigo.mitthu;

import org.junit.Test;
import static org.junit.Assert.assertEquals;

public class SetupActivityTest {
    @Test public void connectedShowsCompletedStep() {
        assertEquals("✓  Voice bubble enabled", SetupActivity.bubbleLabel(true));
    }

    @Test public void disconnectedShowsSecondStep() {
        assertEquals("2  ·  Enable voice bubble", SetupActivity.bubbleLabel(false));
    }

    @Test public void installedWinsOverSupportedAndNormalizesTags() {
        assertEquals("ready", SetupActivity.packStatus("en-IN", java.util.List.of("en_in"),
            null, java.util.List.of("en-IN")));
    }

    @Test public void pendingIsNotMissing() {
        assertEquals("downloading", SetupActivity.packStatus("hi-IN", null,
            java.util.List.of("hi-IN"), java.util.List.of("hi-IN")));
    }

    @Test public void missingPackIsNotReady() {
        assertEquals("download needed", SetupActivity.packStatus("hi-IN", null, null,
            java.util.List.of("hi-IN")));
        assertEquals("not supported", SetupActivity.packStatus("hi-IN", null, null, null));
    }
}
