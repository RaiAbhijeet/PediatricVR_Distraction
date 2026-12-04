// ============================================================
// PediatricVR — ViewerFrame.cs
//
// Where the child sits and which way they face, captured once when a session starts.
// The child is seated (often during a procedure) and does not look behind, so creatures,
// the guided turtle and the seabed are all placed relative to this frame.
//
// Local frame coordinates: x = right, y = up (from eye height), z = forward.
// Angles: 0 degrees = straight ahead, positive = to the child's right.
// ============================================================

using System;
using UnityEngine;

namespace PediatricVR
{
    public static class ViewerFrame
    {
        public static Vector3 Origin   { get; private set; }
        public static float   YawDeg   { get; private set; }
        public static bool    Captured { get; private set; }

        /// <summary>Raised after every capture, so anchored objects can move with the new frame.</summary>
        public static event Action Changed;

        public static Quaternion Rotation => Quaternion.Euler(0f, YawDeg, 0f);
        public static Vector3    Forward  => Rotation * Vector3.forward;

        /// <summary>Capture from the head (centre-eye camera): position and yaw only, no pitch or roll.</summary>
        public static void Capture(Transform head)
        {
            if (head == null) return;
            Set(head.position, head.eulerAngles.y);
        }

        public static void Set(Vector3 origin, float yawDeg)
        {
            Origin   = origin;
            YawDeg   = yawDeg;
            Captured = true;
            Changed?.Invoke();
        }

        /// <summary>For tests and editor tools.</summary>
        public static void Reset()
        {
            Origin = Vector3.zero; YawDeg = 0f; Captured = false;
        }

        public static Vector3 ToWorld(Vector3 local) => Origin + Rotation * local;
        public static Vector3 ToLocal(Vector3 world) => Quaternion.Inverse(Rotation) * (world - Origin);

        /// <summary>Head yaw relative to the captured forward, in -180..180 degrees.</summary>
        public static float RelativeYaw(float headYawDeg) => Mathf.DeltaAngle(YawDeg, headYawDeg);
    }
}
