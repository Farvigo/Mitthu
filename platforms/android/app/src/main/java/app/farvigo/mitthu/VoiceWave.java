package app.farvigo.mitthu;

import android.content.Context;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.view.View;

final class VoiceWave extends View {
    private final Paint paint = new Paint(Paint.ANTI_ALIAS_FLAG);
    private float level;
    VoiceWave(Context context) {
        super(context);
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO);
    }
    void level(float rms) {
        float next = Math.max(0f, Math.min(1f, (rms + 2f) / 14f));
        level = level * 0.65f + next * 0.35f;
        invalidate();
    }
    @Override protected void onDraw(Canvas canvas) {
        super.onDraw(canvas);
        float w = getWidth(), h = getHeight(), cy = h / 2f;
        paint.setColor(Color.rgb(255, 100, 91));
        canvas.drawCircle(w * .12f, cy, h * .12f, paint);
        paint.setColor(BubbleStyle.MINT);
        float[] shape = {.45f, .75f, 1f, .7f, .4f};
        for (int i = 0; i < shape.length; i++) {
            float x = w * (.34f + i * .135f);
            float half = h * (.12f + .32f * level) * shape[i];
            canvas.drawRoundRect(x - w*.035f, cy-half, x + w*.035f, cy+half, w*.04f, w*.04f, paint);
        }
    }
}
