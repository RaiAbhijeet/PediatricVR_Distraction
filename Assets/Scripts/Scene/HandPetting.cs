// ============================================================
// PediatricVR — HandPetting.cs
//
// Profile B (ages 8–10): the child can pet the sea turtle. When the child holds a hand out in
// front of them for a moment (HandOffer), the turtle stops roaming, swims slowly to just beyond
// the hand and waits there side-on. Touching it makes it greet: wink, flipper wave, bubbles and
// the chime. When the hand goes away, the turtle swims off and roams again.
// Works with tracked hands and with Touch controllers (whichever the child holds up).
//
// Comfort: the turtle comes towards the head only because the child asked for it with their
// hand, slowly, and it keeps at least headClearance from the head (an exception to the 1 m
// rule for roaming creatures).
// Privacy: hand positions are read each frame on the headset and never logged, stored or sent.
//
// GameObject setup: on GuidedCreature next to its FishSchool (added by GeneratedCreaturesTool).
// GuidedCreature is active only in Profile B, so petting is too.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    [RequireComponent(typeof(FishSchool))]
    public class HandPetting : MonoBehaviour
    {
        [Tooltip("Seconds the hand must be held out before the turtle comes.")]
        [SerializeField] private float offerSeconds   = 0.6f;
        [Tooltip("Seconds without a held-out hand before the turtle swims off again.")]
        [SerializeField] private float releaseSeconds = 1.5f;
        [Tooltip("The turtle's centre waits this far beyond the hand, in metres.")]
        [SerializeField] private float beyondHand     = 0.12f;
        [Tooltip("Closest the turtle's centre comes to the child's head, in metres.")]
        [SerializeField] private float headClearance  = 0.6f;
        [Tooltip("A hand this close to the turtle's centre counts as a touch, in metres.")]
        [SerializeField] private float touchRadius    = 0.3f;
        [Tooltip("Minimum seconds between two touch greetings.")]
        [SerializeField] private float touchGap       = 3f;

        private static readonly OVRInput.Controller[] Hands =
        {
            OVRInput.Controller.LHand, OVRInput.Controller.RHand,
            OVRInput.Controller.LTouch, OVRInput.Controller.RTouch,
        };

        private FishSchool   _school;
        private GazeTarget   _target;
        private Transform    _trackingSpace;
        private HandOffer    _offer;
        private TouchTrigger _touch;

        private void Awake()
        {
            _school = GetComponent<FishSchool>();
            _offer  = new HandOffer(offerSeconds, releaseSeconds);
            _touch  = new TouchTrigger(touchGap);
        }

        private void OnDisable()
        {
            _offer = new HandOffer(offerSeconds, releaseSeconds);
            if (_school != null) _school.Release();
        }

        private void Update()
        {
            Camera cam = Camera.main;
            if (cam == null || !EnsureTrackingSpace()) return;
            if (_target == null) _target = GetComponent<GazeTarget>();

            Vector3 head = cam.transform.position;
            Vector3 forward = ViewerFrame.Captured ? ViewerFrame.Forward : cam.transform.forward;
            Vector3 body = BodyCentre();

            // The held-out hand nearest the turtle leads; any tracked hand can touch it.
            bool reached = false, touching = false;
            Vector3 lead = Vector3.zero;
            float leadDist = float.PositiveInfinity;
            foreach (var c in Hands)
            {
                if (!OVRInput.IsControllerConnected(c) || !OVRInput.GetControllerPositionTracked(c)) continue;
                Vector3 hand = _trackingSpace.TransformPoint(OVRInput.GetLocalControllerPosition(c));
                float d = Vector3.Distance(hand, body);
                if (d < touchRadius) touching = true;
                if (_offer.IsReachedOut(hand, head, forward) && d < leadDist) { reached = true; lead = hand; leadDist = d; }
            }

            bool wasOffered = _offer.Offered;
            if (_offer.Tick(Time.deltaTime, reached))
            {
                if (reached) _school.HoldAt(HandOffer.HoldPoint(lead, head, beyondHand, headClearance), head);
            }
            else if (wasOffered) _school.Release();

            if (_touch.Tick(Time.deltaTime, touching) && _target != null)
                GazeGreetings.Instance?.Celebrate(_target);
        }

        /// <summary>Centre of the turtle model (the school object itself bobs only slightly around it).</summary>
        private Vector3 BodyCentre()
        {
            var greeter = GetComponentInChildren<Greeter>();
            return greeter != null ? greeter.transform.position : transform.position;
        }

        private bool EnsureTrackingSpace()
        {
            if (_trackingSpace != null) return true;
            var rig = FindFirstObjectByType<OVRCameraRig>();
            if (rig != null) _trackingSpace = rig.trackingSpace;
            return _trackingSpace != null;
        }
    }
}
