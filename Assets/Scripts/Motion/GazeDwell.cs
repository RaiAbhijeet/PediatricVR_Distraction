// ============================================================
// PediatricVR — GazeDwell.cs
//
// Pure logic for "the child looked at a creature long enough, so it greets them".
// Quest 3S has no eye tracking, so "looking" means the head points at the creature.
//   - A greeting fires after the same target was looked at for `dwellSeconds` without a break.
//   - The same target greets at most once per `cooldownSeconds` (no spam while the child keeps looking).
//   - Any two greetings are at least `minGapSeconds` apart, so the scene stays calm.
// ============================================================

using System.Collections.Generic;
using UnityEngine;

namespace PediatricVR
{
    public class GazeDwell
    {
        public const int None = -1;

        private readonly float _dwell, _cooldown, _minGap;
        private readonly Dictionary<int, float> _lastGreet = new();
        private float _time, _held, _lastAny = float.NegativeInfinity;
        private int   _current = None;

        public GazeDwell(float dwellSeconds = 1f, float cooldownSeconds = 20f, float minGapSeconds = 3f)
        {
            _dwell = dwellSeconds; _cooldown = cooldownSeconds; _minGap = minGapSeconds;
        }

        /// <summary>Advance by <paramref name="dt"/> while looking at <paramref name="target"/> (None = nothing).
        /// Returns the target that should greet now, or None.</summary>
        public int Tick(float dt, int target)
        {
            _time += dt;
            if (target != _current) { _current = target; _held = 0f; }
            if (_current == None) return None;

            bool coolingDown = _lastGreet.TryGetValue(_current, out float last) && _time - last < _cooldown;
            if (coolingDown || _time - _lastAny < _minGap) { _held = 0f; return None; }

            _held += dt;
            if (_held + 1e-5f < _dwell) return None;

            _lastGreet[_current] = _time;
            _lastAny = _time;
            _held = 0f;
            return _current;
        }
    }

    public static class GazeMath
    {
        /// <summary>
        /// How directly the head points at a target sphere: 0 = dead centre, below 1 = looking at it.
        /// The allowed angle is the sphere's angular radius plus a small margin, so far creatures need
        /// a more precise look than near ones, just as with real eyes.
        /// </summary>
        public static float Score(Vector3 headPos, Vector3 headForward, Vector3 centre, float radius, float marginDeg = 2f)
        {
            Vector3 to = centre - headPos;
            float dist = to.magnitude;
            if (dist < 1e-3f) return 0f;
            float angle   = Vector3.Angle(headForward, to);
            float allowed = Mathf.Atan2(radius, dist) * Mathf.Rad2Deg + marginDeg;
            return angle / Mathf.Max(0.1f, allowed);
        }
    }
}
