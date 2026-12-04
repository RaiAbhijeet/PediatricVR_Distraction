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

        [Test]
        public void GazeSteeringHasDeadZoneAndClampsToTheArc()
        {
            Assert.IsNull(ViewArc.GazeTargetAngle(5f, 8f, 40f, 60f), "inside the dead zone the turtle drifts on its own");
            Assert.AreEqual(0f, ViewArc.GazeTargetAngle(8f, 8f, 40f, 60f).Value, 0.001f);
            Assert.AreEqual(30f, ViewArc.GazeTargetAngle(24f, 8f, 40f, 60f).Value, 0.001f);
            Assert.AreEqual(60f, ViewArc.GazeTargetAngle(90f, 8f, 40f, 60f).Value, 0.001f, "clamped at the side limit");
            Assert.AreEqual(-60f, ViewArc.GazeTargetAngle(-170f, 8f, 40f, 60f).Value, 0.001f, "looking far left stays left, never behind");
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
