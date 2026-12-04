// ============================================================
// PediatricVR — ChimeSynth.cs
//
// Generates the soft greeting sounds in code (the project has no sound files):
//   Bright: two gentle notes (E5 then A5), for fish, turtle, dolphin and manta.
//   Low:    one long, warm note with a slow wobble (G3), for the whale.
// Sine tones with a soft second harmonic, a 10 ms fade-in and a smooth fade-out, so there are
// no clicks. Pure maths (float samples), unit-tested; Unity turns them into an AudioClip.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public static class ChimeSynth
    {
        public const int SampleRate = 44100;

        public static float[] Bright(float peak = 0.5f) =>
            Notes(new[] { 659.25f, 880f }, noteSeconds: 0.45f, startGap: 0.16f, vibratoHz: 0f, peak: peak);

        public static float[] Low(float peak = 0.5f) =>
            Notes(new[] { 196f }, noteSeconds: 1.3f, startGap: 0f, vibratoHz: 4.5f, peak: peak);

        /// <summary>Notes starting <paramref name="startGap"/> s apart, each <paramref name="noteSeconds"/> long, normalised to <paramref name="peak"/>.</summary>
        public static float[] Notes(float[] freqs, float noteSeconds, float startGap, float vibratoHz, float peak)
        {
            int total = Mathf.CeilToInt((startGap * (freqs.Length - 1) + noteSeconds) * SampleRate);
            var buf = new float[total];
            int noteLen = Mathf.CeilToInt(noteSeconds * SampleRate);
            int attack = Mathf.CeilToInt(0.010f * SampleRate);

            for (int n = 0; n < freqs.Length; n++)
            {
                int start = Mathf.RoundToInt(n * startGap * SampleRate);
                double phase = 0;
                for (int i = 0; i < noteLen && start + i < total; i++)
                {
                    float t = (float)i / SampleRate;
                    float f = freqs[n] * (1f + (vibratoHz > 0f ? 0.006f * Mathf.Sin(2f * Mathf.PI * vibratoHz * t) : 0f));
                    phase += 2.0 * Mathf.PI * f / SampleRate;
                    float env = Mathf.Min(1f, (float)i / attack)                      // soft start
                              * Mathf.Exp(-3.5f * t / noteSeconds)                    // gentle decay
                              * (1f - Mathf.SmoothStep(0f, 1f, (float)i / noteLen));  // ends at exactly 0
                    buf[start + i] += env * ((float)System.Math.Sin(phase) + 0.25f * (float)System.Math.Sin(2 * phase));
                }
            }

            float max = 0f;
            foreach (float v in buf) max = Mathf.Max(max, Mathf.Abs(v));
            if (max > 0f)
                for (int i = 0; i < buf.Length; i++) buf[i] *= peak / max;
            return buf;
        }
    }
}
