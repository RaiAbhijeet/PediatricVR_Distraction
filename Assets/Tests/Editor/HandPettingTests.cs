// EditMode tests for hand petting logic (HandOffer, TouchTrigger). Positions are synthetic.
using NUnit.Framework;
using UnityEngine;

namespace PediatricVR.Tests
{
    public class HandPettingTests
    {
        private const float Frame = 1f / 72f;
        private static readonly Vector3 Head = new Vector3(0f, 1.1f, 0f);   // seated child's eyes
        private static readonly Vector3 Fwd  = Vector3.forward;

        private static bool Run(HandOffer offer, float seconds, bool reachedOut)
        {
            bool offered = offer.Offered;
            for (float t = 0f; t < seconds - 1e-4f; t += Frame) offered = offer.Tick(Frame, reachedOut);
            return offered;
        }

        [Test]
        public void AHandHeldOutInFrontCountsButOneOnTheLapOrBesideTheHeadDoesNot()
        {
            var offer = new HandOffer();
            Assert.IsTrue(offer.IsReachedOut(Head + new Vector3(0.1f, -0.15f, 0.45f), Head, Fwd), "arm held out in front");
            Assert.IsTrue(offer.IsReachedOut(Head + new Vector3(0.4f, 0f, 0.2f), Head, Fwd), "out to the front right");
            Assert.IsFalse(offer.IsReachedOut(Head + new Vector3(0.05f, -0.1f, 0.15f), Head, Fwd), "hand near the face");
            Assert.IsFalse(offer.IsReachedOut(Head + new Vector3(0.1f, -0.75f, 0.3f), Head, Fwd), "hand resting on the lap");
            Assert.IsFalse(offer.IsReachedOut(Head + new Vector3(0.1f, -0.2f, -0.4f), Head, Fwd), "hand behind");
        }

        [Test]
        public void TheTurtleComesOnlyAfterTheHandIsHeldOutForAMoment()
        {
            var offer = new HandOffer(0.6f, 1.5f);
            Assert.IsFalse(Run(offer, 0.4f, true), "a quick wave is not an offer");
            Assert.IsFalse(Run(offer, 0.1f, false));
            Assert.IsFalse(Run(offer, 0.4f, true), "the moment starts again after the hand was away");
            Assert.IsTrue(Run(offer, 0.3f, true));
        }

        [Test]
        public void AShortTrackingLossDoesNotSendTheTurtleAway()
        {
            var offer = new HandOffer(0.6f, 1.5f);
            Run(offer, 1f, true);
            Assert.IsTrue(Run(offer, 1f, false), "1 s without the hand: still waiting");
            Assert.IsTrue(Run(offer, 0.2f, true));
            Assert.IsFalse(Run(offer, 1.6f, false), "gone for 1.6 s: swims off");
        }

        [Test]
        public void TheTurtleWaitsBeyondTheHandButNeverTooCloseToTheHead()
        {
            Vector3 far = HandOffer.HoldPoint(Head + new Vector3(0f, -0.2f, 0.6f), Head, 0.12f, 0.6f);
            Assert.AreEqual(Vector3.Distance(Head, Head + new Vector3(0f, -0.2f, 0.6f)) + 0.12f, Vector3.Distance(Head, far), 1e-4f);

            Vector3 near = HandOffer.HoldPoint(Head + new Vector3(0f, 0f, 0.3f), Head, 0.12f, 0.6f);
            Assert.AreEqual(0.6f, Vector3.Distance(Head, near), 1e-4f, "clearance wins for a hand close to the face");
            Assert.Greater(near.z, Head.z, "in the direction of the hand");
        }

        [Test]
        public void EachTouchGreetsOnceAndTouchesAreCalmlySpaced()
        {
            var touch = new TouchTrigger(3f);
            Assert.IsTrue(touch.Tick(Frame, true), "first touch greets");
            for (int i = 0; i < 100; i++) Assert.IsFalse(touch.Tick(Frame, true), "keeping the hand on it does not repeat");
            Assert.IsFalse(touch.Tick(Frame, false));
            Assert.IsFalse(touch.Tick(Frame, true), "a new touch within 3 s is ignored");
            touch.Tick(Frame, false);
            for (int i = 0; i < 3 * 72; i++) touch.Tick(Frame, false);
            Assert.IsTrue(touch.Tick(Frame, true), "after the gap, a new touch greets again");
        }
    }
}
