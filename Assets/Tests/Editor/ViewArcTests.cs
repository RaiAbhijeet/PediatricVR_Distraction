// EditMode tests for the "stay in front of the seated child" maths (PediatricVR.Motion).
using NUnit.Framework;
using UnityEngine;

namespace PediatricVR.Tests
{
    public class ViewArcTests
    {
        private static readonly ArcSettings Reef  = new ArcSettings { maxAngle = 95f, minDistance = 2.8f, maxDistance = 5f,
                                                                      minHeight = -0.8f, maxHeight = 0.5f, minStep = 25f, maxStep = 40f };
        private static readonly ArcSettings Whale = new ArcSettings { maxAngle = 80f, minDistance = 10f, maxDistance = 14f,
                                                                      minHeight = 0f, maxHeight = 1.6f, minStep = 15f, maxStep = 25f };

        private static System.Collections.Generic.IEnumerable<ArcSettings> Arcs()
        {
            yield return Reef;
            yield return Whale;
            yield return ArcSettings.Default;
        }

        [TestCaseSource(nameof(Arcs))]
        public void WaypointsStayInFrontWithinDistanceAndHeight(ArcSettings s)
        {
            var rng = new System.Random(1);
            Vector3 p = ViewArc.StartPoint(s, rng, out float angle, out int sweep);
            for (int i = 0; i < 2000; i++)
            {
                p = ViewArc.NextWaypoint(angle, sweep, s, rng, out angle, out sweep);
                Assert.LessOrEqual(Mathf.Abs(ViewArc.AngleOf(p)), s.maxAngle + 0.01f, "waypoint behind the side limit");
                float d = ViewArc.HorizontalDistance(p);
                Assert.That(d, Is.InRange(s.minDistance - 0.001f, s.maxDistance + 0.001f), "distance");
                Assert.That(p.y, Is.InRange(s.minHeight - 0.001f, s.maxHeight + 0.001f), "height");
            }
        }

        [TestCaseSource(nameof(Arcs))]
        public void PathsBetweenWaypointsNeverCutCloseOrGoBehind(ArcSettings s)
        {
            // The school swims roughly along the straight line between waypoints: sample those lines.
            var rng = new System.Random(2);
            Vector3 a = ViewArc.StartPoint(s, rng, out float angle, out int sweep);
            for (int i = 0; i < 2000; i++)
            {
                Vector3 b = ViewArc.NextWaypoint(angle, sweep, s, rng, out angle, out sweep);
                for (float t = 0f; t <= 1f; t += 0.1f)
                {
                    Vector3 q = Vector3.Lerp(a, b, t);
                    Assert.GreaterOrEqual(ViewArc.HorizontalDistance(q), s.minDistance * 0.9f, "path cuts close to the child");
                    Assert.LessOrEqual(Mathf.Abs(ViewArc.AngleOf(q)), s.maxAngle + 0.5f, "path goes behind the side limit");
                }
                a = b;
            }
        }

        [Test]
        public void SchoolsCrossTheFrontAgainAndAgain()
        {
            // "Come in front and go": the school must pass straight ahead many times, from both sides.
            var rng = new System.Random(3);
            ViewArc.StartPoint(Reef, rng, out float angle, out int sweep);
            int crossings = 0;
            for (int i = 0; i < 200; i++)
            {
                float before = angle;
                ViewArc.NextWaypoint(angle, sweep, Reef, rng, out angle, out sweep);
                if (Mathf.Sign(before) != Mathf.Sign(angle)) crossings++;
            }
            Assert.GreaterOrEqual(crossings, 20);
        }

        [Test]
        public void StartsOffToTheSideAndSwimsTowardsTheMiddle()
        {
            for (int seed = 0; seed < 50; seed++)
            {
                ViewArc.StartPoint(Reef, new System.Random(seed), out float angle, out int sweep);
                Assert.That(Mathf.Abs(angle), Is.InRange(60f, Reef.maxAngle));
                Assert.AreEqual(-Mathf.Sign(angle), sweep, "should swim towards the middle first");
            }
        }

        [TestCase(0f, 4f, 1f, 0f, 1.2f, 2.4f)]     // reef school straight ahead, swimming right: circle bends away
        [TestCase(-1f, 5.5f, -1f, 0f, 1.2f, 2.0f)] // further out: circle bends towards the child
        [TestCase(2f, 11f, 1f, 0.2f, 3f, 1.8f)]    // whale
        [TestCase(0.5f, 3.4f, 1f, 0f, 0.9f, 1.45f)] // turtle
        public void VisitLoopStartsSmoothlyKeepsItsDistanceAndStaysInFront(float x, float z, float hx, float hz, float radius, float minNear)
        {
            var start = new Vector3(x, -0.3f, z);
            var heading = new Vector3(hx, 0f, hz).normalized;
            Assert.IsTrue(VisitLoop.TryPlan(start, heading, radius, minNear, out var loop));

            Assert.Less(Vector3.Distance(loop.PositionAt(0f), start), 1e-4f, "starts where the school is");
            Assert.Less(Vector3.Angle(loop.HeadingAt(0f), heading), 0.5f, "starts in the direction it swims");
            Assert.Less(Vector3.Distance(loop.PositionAt(loop.Length), start), 1e-3f, "ends where it started");
            Assert.Less(Vector3.Angle(loop.HeadingAt(loop.Length), heading), 0.5f, "and carries on the same way");

            bool swimsTowardsChild = false;
            for (float d = 0f; d <= loop.Length; d += loop.Length / 360f)
            {
                Vector3 p = loop.PositionAt(d);
                Assert.AreEqual(start.y, p.y, 1e-4f, "flat circle");
                Assert.GreaterOrEqual(ViewArc.HorizontalDistance(p), minNear - 1e-3f, "keeps its distance from the child");
                Assert.Greater(p.z, 0f, "never beside or behind the child");
                Vector3 toChild = -new Vector3(p.x, 0f, p.z);
                if (Vector3.Angle(loop.HeadingAt(d), toChild) < 25f) swimsTowardsChild = true;
            }
            Assert.IsTrue(swimsTowardsChild, "swims towards the child once, so it can smile at them");
        }

        [Test]
        public void VisitLoopIsSkippedWhenNoCircleKeepsTheDistance()
        {
            // Big circle right next to the child: neither side keeps 2 m away.
            Assert.IsFalse(VisitLoop.TryPlan(new Vector3(0f, 0f, 1.5f), Vector3.right, 3f, 2f, out _));
        }

        [Test]
        public void VisitsHappenOncePerPassThroughTheMiddle()
        {
            var trigger = new VisitTrigger(30f, 15f);
            int visits = 0;
            // Two full sweeps: right side -> left side -> right side, in 1 degree steps.
            for (float a = 80f; a >= -80f; a -= 1f) if (trigger.Tick(a)) visits++;
            Assert.AreEqual(1, visits, "one visit on the first pass");
            for (float a = -80f; a <= 80f; a += 1f) if (trigger.Tick(a)) visits++;
            Assert.AreEqual(2, visits, "and one on the way back");
            // Coming back into the middle visits; wobbling there (between 14 and -14 degrees) does not visit again.
            for (float a = 80f; a >= 0f; a -= 1f) if (trigger.Tick(a)) visits++;
            for (int i = 0; i < 50; i++) if (trigger.Tick(i % 2 == 0 ? 14f : -14f)) visits++;
            Assert.AreEqual(3, visits);
        }

        [Test]
        public void ViewerFrameUsesYawOnlyAndRoundTrips()
        {
            try
            {
                ViewerFrame.Set(new Vector3(1.4f, 0.1f, 1.4f), 90f);   // facing world +X
                Vector3 ahead = ViewerFrame.ToWorld(new Vector3(0f, 0f, 3f));
                Assert.AreEqual(4.4f, ahead.x, 0.001f);
                Assert.AreEqual(1.4f, ahead.z, 0.001f);
                Vector3 local = new Vector3(-1f, 0.5f, 2f);
                Vector3 back = ViewerFrame.ToLocal(ViewerFrame.ToWorld(local));
                Assert.That(Vector3.Distance(local, back), Is.LessThan(1e-4f));
                Assert.AreEqual(-30f, ViewerFrame.RelativeYaw(60f), 0.001f);
                Assert.AreEqual(170f, ViewerFrame.RelativeYaw(260f), 0.001f);
            }
            finally { ViewerFrame.Reset(); }
        }
    }
}
