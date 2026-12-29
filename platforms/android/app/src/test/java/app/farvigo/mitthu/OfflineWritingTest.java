package app.farvigo.mitthu;
import org.junit.Test;
import static org.junit.Assert.*;
public class OfflineWritingTest {
 @Test public void commands() {
    assertEquals("- Tea\n- Coffee\n- Water", OfflineWriting.format("command bullets tea, coffee, water","Default",true,""));
    assertEquals("command formal hello",OfflineWriting.format("command formal hello","Default",false,""));
    assertEquals("Hello. I agree.",OfflineWriting.format("hello; i agree","Formal",false,""));
 }
 @Test public void shortcuts() {
    assertEquals("₹50 $5 important", OfflineWriting.format("price important","Default",false,"price => ₹50 $5\nport => PORT"));
 }
}
