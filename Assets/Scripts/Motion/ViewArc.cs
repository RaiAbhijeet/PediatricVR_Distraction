// ============================================================
// PediatricVR — ViewArc.cs
//
// Pure maths for keeping creatures in front of a seated child (no Unity objects, unit-tested).
// Creatures move between waypoints on an arc in front of the child: each step moves the angle
// a little in the current sweep direction, and the sweep reverses at the side limit. So schools
// enter from one side, cross in front, leave at the other side and come back, and never pass
// behind the child or cut close to them (short steps keep every path segment near the arc).
//
// All positions are in ViewerFrame local coordinates (x right, y up, z forward).
// ============================================================

using System;
using UnityEngine;

namespace PediatricVR
{
    [Serializable]
    public struct ArcSettings
    {
        [Tooltip("Side limit in degrees from straight ahead (90 = exactly to the side). Never behind.")]
        public float maxAngle;
        [Tooltip("Distance from the child in metres.")]
        public float minDistance, maxDistance;
        [Tooltip("Height relative to the child's eyes in metres.")]
        public float minHeight, maxHeight;
        [Tooltip("Angle change per waypoint in degrees. Keep the maximum at or below 45 so paths stay on the arc.")]
        public float minStep, maxStep;

        public static ArcSettings Default => new ArcSettings
        {
            maxAngle = 95f, minDistance = 3f, maxDistance = 6f,
            minHeight = -0.6f, maxHeight = 0.8f, minStep = 25f, maxStep = 40f,
        };
    }

    public static class ViewArc
    {
        public const float MaxStepLimit = 45f;

        /// <summary>Point on the arc: angle in degrees (0 ahead, + right), horizontal distance, height.</summary>
        public static Vector3 PointAt(float angleDeg, float distance, float height)
        {
            float a = angleDeg * Mathf.Deg2Rad;
            return new Vector3(Mathf.Sin(a) * distance, height, Mathf.Cos(a) * distance);
        }

        /// <summary>Horizontal angle of a local position (0 ahead, + right).</summary>
        public static float AngleOf(Vector3 local) => Mathf.Atan2(local.x, local.z) * Mathf.Rad2Deg;

        public static float HorizontalDistance(Vector3 local) => new Vector2(local.x, local.z).magnitude;

        /// <summary>
        /// Next waypoint after <paramref name="angleDeg"/>, moving in <paramref name="sweep"/> (+1 right, -1 left).
        /// Reverses the sweep at the side limit. Returns the local position; outputs the new angle and sweep.
        /// </summary>
        public static Vector3 NextWaypoint(float angleDeg, int sweep, ArcSettings s, System.Random rng,
                                           out float newAngle, out int newSweep)
        {
            float maxStep = Mathf.Min(s.maxStep, MaxStepLimit);
            float step = Lerp(Mathf.Min(s.minStep, maxStep), maxStep, rng);
            sweep = sweep >= 0 ? 1 : -1;
            float a = Mathf.Clamp(angleDeg, -s.maxAngle, s.maxAngle) + sweep * step;
            if (Mathf.Abs(a) > s.maxAngle)
            {
                // Bounce off the side limit and sweep back towards the middle.
                a = sweep * s.maxAngle - sweep * (Mathf.Abs(a) - s.maxAngle);
                sweep = -sweep;
            }
            newAngle = Mathf.Clamp(a, -s.maxAngle, s.maxAngle);
            newSweep = sweep;
            return PointAt(newAngle, Lerp(s.minDistance, s.maxDistance, rng), Lerp(s.minHeight, s.maxHeight, rng));
        }

        /// <summary>Start position off to one side, so the school swims into view; outputs angle and sweep (towards the middle).</summary>
        public static Vector3 StartPoint(ArcSettings s, System.Random rng, out float angle, out int sweep)
        {
            int side = rng.NextDouble() < 0.5 ? -1 : 1;
            angle = side * Lerp(Mathf.Min(60f, s.maxAngle), s.maxAngle, rng);
            sweep = -side;
            return PointAt(angle, Lerp(s.minDistance, s.maxDistance, rng), Lerp(s.minHeight, s.maxHeight, rng));
        }

        /// <summary>
        /// Guided turtle: target angle on its arc from the child's head yaw (relative to the session forward).
        /// Inside the dead zone it returns null (the caller lets the turtle drift on its own).
        /// </summary>
        public static float? GazeTargetAngle(float relativeYawDeg, float deadZoneDeg, float fullSteerDeg, float maxTargetDeg)
        {
            float abs = Mathf.Abs(relativeYawDeg);
            if (abs < deadZoneDeg) return null;
            float t = Mathf.Clamp01((abs - deadZoneDeg) / Mathf.Max(0.01f, fullSteerDeg - deadZoneDeg));
            return Mathf.Sign(relativeYawDeg) * t * maxTargetDeg;
        }

        private static float Lerp(float a, float b, System.Random rng) => a + (b - a) * (float)rng.NextDouble();
    }
}
