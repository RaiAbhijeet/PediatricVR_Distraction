// EditMode tests for creature greetings: look-time logic, look-at maths and the generated chime.
using NUnit.Framework;
using UnityEngine;

namespace PediatricVR.Tests
{
    public class GazeGreetingTests
    {
        private const float Frame = 1f / 72f;   // Quest 3S default refresh rate

        private static int LookFor(GazeDwell dwell, float seconds, int target, out int greetings)
        {
            greetings = 0;
            int last = GazeDwell.None;
            for (float t = 0f; t < seconds - 1e-4f; t += Frame)
            {
                int g = dwell.Tick(Frame, target);
                if (g != GazeDwell.None) { greetings++; last = g; }
            }
            return last;
        }

        [Test]
        public void AGlanceDoesNotGreet()
        {
            var dwell = new GazeDwell(1f, 20f, 3f);
            LookFor(dwell, 0.6f, 7, out int n);
            Assert.AreEqual(0, n);
        }

        [Test]
        public void LookingOneSecondGreetsOnceEvenIfTheChildKeepsLooking()
        {
            var dwell = new GazeDwell(1f, 20f, 3f);
            Assert.AreEqual(7, LookFor(dwell, 1.05f, 7, out int first));
            Assert.AreEqual(1, first);
            LookFor(dwell, 15f, 7, out int more);
            Assert.AreEqual(0, more, "same creature must not greet again within the cooldown");
        }

        [Test]
        public void TheSameCreatureGreetsAgainAfterTheCooldown()
        {
            var dwell = new GazeDwell(1f, 20f, 3f);
            LookFor(dwell, 1.05f, 7, out _);
            LookFor(dwell, 19.5f, GazeDwell.None, out _);
            LookFor(dwell, 2.5f, 7, out int again);              // cooldown ends at 21 s, then 1 s of looking
            Assert.AreEqual(1, again);
        }

        [Test]
        public void LookingAwayResetsTheTimer()
        {
            var dwell = new GazeDwell(1f, 20f, 3f);
            LookFor(dwell, 0.7f, 7, out _);
            LookFor(dwell, 0.1f, GazeDwell.None, out _);
            LookFor(dwell, 0.7f, 7, out int n);
            Assert.AreEqual(0, n, "two short looks are not one long look");
        }

        [Test]
        public void GreetingsAreAtLeastTheMinimumGapApart()
        {
            var dwell = new GazeDwell(1f, 20f, 3f);
            LookFor(dwell, 1.05f, 1, out _);
            LookFor(dwell, 1.5f, 2, out int tooSoon);          // 2.55 s after the first greeting
            Assert.AreEqual(0, tooSoon);
            LookFor(dwell, 3f, 2, out int later);                 // gap ends at 4 s, then 1 s of looking
            Assert.AreEqual(1, later);
        }

        [Test]
        public void LookAtScoreIsZeroInTheCentreAndAboveOneBesideTheTarget()
        {
            Vector3 head = Vector3.zero, fwd = Vector3.forward;
            Assert.AreEqual(0f, GazeMath.Score(head, fwd, new Vector3(0f, 0f, 4f), 0.5f), 1e-4f);
            Assert.Less(GazeMath.Score(head, fwd, new Vector3(0.4f, 0f, 4f), 0.5f), 1f, "inside the creature's outline");
            Assert.Greater(GazeMath.Score(head, fwd, new Vector3(2f, 0f, 4f), 0.5f), 1f, "clearly beside it");
            // The 2 degree margin keeps small, far creatures reachable (a 0.2 m fish 10 m away, looked at 0.3 m off)...
            Assert.Less(GazeMath.Score(head, fwd, new Vector3(0.3f, 0f, 10f), 0.2f), 1f);
            // ...while near creatures need the look inside their outline (0.9 m off a 0.5 m target at 3 m is a miss).
            Assert.Greater(GazeMath.Score(head, fwd, new Vector3(0.9f, 0f, 3f), 0.5f), 1f);
        }

        [TestCase(true)]
        [TestCase(false)]
        public void ChimeIsQuietAndHasNoClicks(bool bright)
        {
            float[] s = bright ? ChimeSynth.Bright(0.5f) : ChimeSynth.Low(0.5f);
            Assert.That(s.Length / (float)ChimeSynth.SampleRate, Is.InRange(0.4f, 1.5f), "length in seconds");
            float peak = 0f;
            foreach (float v in s) peak = Mathf.Max(peak, Mathf.Abs(v));
            Assert.AreEqual(0.5f, peak, 0.001f, "normalised to the requested peak");
            Assert.Less(Mathf.Abs(s[0]), 0.01f, "starts silent (no click)");
            Assert.Less(Mathf.Abs(s[s.Length - 1]), 0.01f, "ends silent (no click)");
        }
    }
}
