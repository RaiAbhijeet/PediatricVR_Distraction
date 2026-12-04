// ============================================================
// PediatricVR — HandOffer.cs
//
// Pure logic for hand petting (no Unity objects, unit-tested), used by HandPetting:
//   - HandOffer: is the child holding a hand out in front of them? A hand counts as offered
//     after it has been reached out (away from the head, in front, not resting low) for a
//     moment; it stops counting only after it has been away for a while, so a short tracking
//     loss doesn't send the turtle off.
//   - HoldPoint: where the turtle waits: just beyond the hand, never closer to the head than
//     the clearance.
//   - TouchTrigger: one reaction per touch, not one per frame, with a calm minimum gap.
// Hand positions are processed on the device only and never stored.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public class HandOffer
    {
        private readonly float _offerSeconds, _releaseSeconds;
        private float _reachedFor, _awayFor;

        /// <summary>Hand at least this far from the head (metres) counts as reached out.</summary>
        public float MinReach = 0.3f;
        /// <summary>Hand lower than this below the eyes (metres) counts as resting, not offered.</summary>
        public float MaxDrop = 0.65f;
        /// <summary>Hand further than this from straight ahead (degrees, horizontal) is not offered.</summary>
        public float MaxSideAngle = 75f;

        public bool Offered { get; private set; }

        public HandOffer(float offerSeconds = 0.6f, float releaseSeconds = 1.5f)
        {
            _offerSeconds = offerSeconds;
            _releaseSeconds = releaseSeconds;
        }

        /// <summary>True when this hand position is a hand held out towards the scene.</summary>
        public bool IsReachedOut(Vector3 hand, Vector3 head, Vector3 forward)
        {
            Vector3 d = hand - head;
            if (d.magnitude < MinReach || d.y < -MaxDrop) return false;
            Vector3 flat = new Vector3(d.x, 0f, d.z), fwd = new Vector3(forward.x, 0f, forward.z);
            return flat.sqrMagnitude > 1e-6f && fwd.sqrMagnitude > 1e-6f && Vector3.Angle(flat, fwd) <= MaxSideAngle;
        }

        /// <summary>Advance by <paramref name="dt"/>; <paramref name="reachedOut"/> = some tracked hand is reached out now.</summary>
        public bool Tick(float dt, bool reachedOut)
        {
            if (reachedOut)
            {
                _awayFor = 0f;
                _reachedFor += dt;
                if (_reachedFor >= _offerSeconds) Offered = true;
            }
            else
            {
                _reachedFor = 0f;
                _awayFor += dt;
                if (_awayFor >= _releaseSeconds) Offered = false;
            }
            return Offered;
        }

        /// <summary>Where the creature waits: <paramref name="beyond"/> metres past the hand (seen from the head),
        /// and at least <paramref name="clearance"/> metres from the head.</summary>
        public static Vector3 HoldPoint(Vector3 hand, Vector3 head, float beyond, float clearance)
        {
            Vector3 d = hand - head;
            if (d.sqrMagnitude < 1e-6f) d = Vector3.forward;
            Vector3 dir = d.normalized;
            float dist = Mathf.Max(d.magnitude + beyond, clearance);
            return head + dir * dist;
        }
    }

    public class TouchTrigger
    {
        private readonly float _minGap;
        private float _sinceLast = float.PositiveInfinity;
        private bool _wasInside;

        public TouchTrigger(float minGapSeconds = 3f) => _minGap = minGapSeconds;

        /// <summary>True once when the hand comes into touch range, if the last reaction is long enough ago.</summary>
        public bool Tick(float dt, bool inside)
        {
            _sinceLast += dt;
            bool entered = inside && !_wasInside;
            _wasInside = inside;
            if (!entered || _sinceLast < _minGap) return false;
            _sinceLast = 0f;
            return true;
        }
    }
}
