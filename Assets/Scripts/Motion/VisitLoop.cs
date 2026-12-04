// ============================================================
// PediatricVR — VisitLoop.cs
//
// Pure maths for a creature's "visit" (no Unity objects, unit-tested): when a school crosses in
// front of the seated child, it swims one flat circle there and then carries on along its arc.
// The circle starts at the school's position and touches its current heading, so the school
// turns smoothly into it and leaves it heading the same way it came in. On the way round it
// swims straight towards the child once (the moment it smiles, see FishSchool).
//
// The circle bends towards the child when that keeps the nearest point far enough away,
// otherwise away from the child. It is skipped if neither keeps the distance or stays in front.
// All positions are in ViewerFrame local coordinates (x right, y up, z forward; the child's eyes at 0).
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public struct VisitLoop
    {
        public Vector3 Centre;     // circle centre (same height as the start)
        public float   Radius;
        public float   StartAngle; // radians, angle of the start point around the centre (x/z plane)
        public int     Turn;       // +1 counter-clockwise seen from above (turning left), -1 clockwise

        public float Length => 2f * Mathf.PI * Radius;

        /// <summary>
        /// Plans a loop from <paramref name="start"/> with the current <paramref name="heading"/>.
        /// <paramref name="minNear"/> is the closest the circle may come to the child (horizontal distance).
        /// Returns false when no loop fits (then the school just keeps swimming).
        /// </summary>
        public static bool TryPlan(Vector3 start, Vector3 heading, float radius, float minNear, out VisitLoop loop)
        {
            loop = default;
            Vector2 h = new Vector2(heading.x, heading.z);
            if (h.sqrMagnitude < 1e-6f || radius <= 0.01f) return false;
            h.Normalize();
            Vector2 p = new Vector2(start.x, start.z);
            Vector2 left = new Vector2(-h.y, h.x);                           // left of the heading, seen from above

            // Prefer the side that faces the child (the circle then lies between the school and the child).
            int towardChild = Vector2.Dot(left, -p) >= 0f ? +1 : -1;
            foreach (int turn in new[] { towardChild, -towardChild })
            {
                Vector2 c = p + left * (radius * turn);
                if (c.magnitude - radius < minNear) continue;                // too close at the nearest point
                if (c.y - radius < minNear * 0.5f) continue;                 // must stay in front, never beside or behind
                Vector2 fromC = p - c;
                loop = new VisitLoop
                {
                    Centre = new Vector3(c.x, start.y, c.y),
                    Radius = radius,
                    StartAngle = Mathf.Atan2(fromC.y, fromC.x),
                    Turn = turn,
                };
                return true;
            }
            return false;
        }

        /// <summary>Position after swimming <paramref name="distance"/> metres along the loop.</summary>
        public Vector3 PositionAt(float distance)
        {
            float a = StartAngle + Turn * distance / Radius;
            return Centre + new Vector3(Mathf.Cos(a), 0f, Mathf.Sin(a)) * Radius;
        }

        /// <summary>Swim direction (unit length) after <paramref name="distance"/> metres along the loop.</summary>
        public Vector3 HeadingAt(float distance)
        {
            float a = StartAngle + Turn * distance / Radius;
            return new Vector3(-Mathf.Sin(a), 0f, Mathf.Cos(a)) * Turn;
        }
    }

    /// <summary>
    /// Decides when a school visits: once per pass, when it comes into the middle of the view
    /// after having been out at the side.
    /// </summary>
    public class VisitTrigger
    {
        private readonly float _sideDeg, _middleDeg;
        private bool _armed;

        public VisitTrigger(float sideDeg = 30f, float middleDeg = 15f, bool armed = true)
        {
            _sideDeg = sideDeg;
            _middleDeg = middleDeg;
            _armed = armed;
        }

        /// <summary>Feed the school's horizontal angle (0 ahead). True once per pass through the middle.</summary>
        public bool Tick(float angleDeg)
        {
            float abs = Mathf.Abs(angleDeg);
            if (abs > _sideDeg) _armed = true;
            if (!_armed || abs > _middleDeg) return false;
            _armed = false;
            return true;
        }
    }
}
