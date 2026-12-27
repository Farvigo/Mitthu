package app.farvigo.mitthu;

import android.content.Context;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;

final class BubbleStyle {
    static final int INK = Color.rgb(13, 46, 51);
    static final int MINT = Color.rgb(179, 240, 117);
    static final int PAPER = Color.rgb(244, 250, 240);
    static final int WHITE = Color.WHITE;
    static int dp(Context c, float n) {
        return Math.round(n * c.getResources().getDisplayMetrics().density);
    }
    static GradientDrawable round(int color, float radius, Context c) {
        GradientDrawable d = new GradientDrawable();
        d.setColor(color);
        d.setCornerRadius(dp(c, radius));
        return d;
    }
    private BubbleStyle() {}
}
