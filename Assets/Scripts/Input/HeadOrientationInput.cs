// ============================================================
// PediatricVR — HeadOrientationInput.cs
//
// Profile B only (Ages 8–10).
// A guided sea turtle swims on an arc about 3 m in front of the seated child.
// No controllers, no buttons — head yaw is the only input:
//   - The child looks left or right → the turtle swims across to that spot
//     (side view, so the child sees its face and flippers).
//   - When it arrives it turns to face the child ("greets" them).
//   - With the head near the middle (dead zone) it drifts slowly from side to side on its own.
// It never goes behind the child. Yaw is measured relative to the facing captured at session
// start (ViewerFrame), so it works however the chair is turned.
//
// This script is DISABLED at startup.
// AgeProfileManager.ApplyProfile() enables/disables it.
//
// GameObject setup:
//   Put this component on "GuidedCreature" (the turtle model is its child).
//   Assign the XR centre-eye camera and the GuidedCreature transform.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public class HeadOrientationInput : MonoBehaviour
    {
        // ── Inspector ─────────────────────────────────────────
        [Header("Input Sensitivity")]
        [Tooltip("Head yaw within this angle (degrees) counts as 'looking straight': the turtle drifts on its own.")]
        [SerializeField] private float deadZoneDegrees  = 8f;
        [Tooltip("Head yaw at this angle sends the turtle to the side limit of its arc.")]
        [SerializeField] private float maxSteerDegrees  = 40f;

        [Header("Path")]
        [Tooltip("Distance of the turtle's arc from the child, in metres.")]
        [SerializeField] private float creatureLeadDistance = 3f;
        [Tooltip("Height of the turtle relative to the child's eyes, in metres.")]
        [SerializeField] private float creatureHeight       = -0.3f;
        [Tooltip("Side limit of the arc in degrees from straight ahead.")]
        [SerializeField] private float maxArcAngle          = 60f;

        [Header("Movement")]
        [Tooltip("Swim speed along the arc in metres per second.")]
        [SerializeField] private float swimSpeed     = 0.6f;
        [Tooltip("Turn speed in degrees per second.")]
        [SerializeField] private float turnSpeed     = 70f;
        [Tooltip("Within this many degrees of its target the turtle stops and turns to face the child.")]
        [SerializeField] private float arriveDegrees = 3f;

        [Header("Idle Drift (head in the dead zone)")]
        [SerializeField] private float idleDriftAngle  = 25f;
        [SerializeField] private float idleDriftPeriod = 16f;

        [Header("References")]
        [Tooltip("Assign the Main Camera (center eye) from your OVRCameraRig.")]
        [SerializeField] private Transform xrCamera;

        [Tooltip("The sea creature the child guides.")]
        [SerializeField] private Transform guidedCreature;

        // ── Private ────────────────────────────────────────────
        private float _angle;          // current position on the arc (degrees, + right)
        private float _idleTime;

        // ══════════════════════════════════════════════════════
        // Unity Lifecycle
        // ══════════════════════════════════════════════════════

        private void OnEnable()
        {
            if (guidedCreature == null) return;
            if (!ViewerFrame.Captured && xrCamera != null) ViewerFrame.Capture(xrCamera);

            // Start straight ahead, facing the child.
            _angle = 0f;
            _idleTime = 0f;
            guidedCreature.position = ArcPoint(_angle);
            guidedCreature.rotation = FaceChild();
            guidedCreature.gameObject.SetActive(true);
        }

        private void OnDisable()
        {
            if (guidedCreature != null)
                guidedCreature.gameObject.SetActive(false);
        }

        private void Update()
        {
            if (xrCamera == null || guidedCreature == null) return;

            float target = TargetAngle();
            float before = _angle;
            float maxStep = swimSpeed / Mathf.Max(0.5f, creatureLeadDistance) * Mathf.Rad2Deg * Time.deltaTime;
            _angle = Mathf.MoveTowards(_angle, target, maxStep);

            // Ease back onto the arc (height and distance) instead of jumping.
            guidedCreature.position = Vector3.Lerp(guidedCreature.position, ArcPoint(_angle), Time.deltaTime * 4f);

            bool swimming = Mathf.Abs(target - _angle) > arriveDegrees || Mathf.Abs(_angle - before) > 1e-4f;
            Quaternion want = swimming ? AlongArc(Mathf.Sign(target - before)) : FaceChild();
            guidedCreature.rotation = Quaternion.RotateTowards(guidedCreature.rotation, want, turnSpeed * Time.deltaTime);
        }

        // ══════════════════════════════════════════════════════
        // Private
        // ══════════════════════════════════════════════════════

        private float TargetAngle()
        {
            float relYaw = ViewerFrame.RelativeYaw(xrCamera.eulerAngles.y);
            float? gaze = ViewArc.GazeTargetAngle(relYaw, deadZoneDegrees, maxSteerDegrees, maxArcAngle);
            if (gaze.HasValue)
            {
                _idleTime = 0f;
                return gaze.Value;
            }
            // Head in the middle: slow side-to-side drift, starting from where the turtle is.
            _idleTime += Time.deltaTime;
            float drift = idleDriftAngle * Mathf.Sin(2f * Mathf.PI * _idleTime / Mathf.Max(1f, idleDriftPeriod));
            return Mathf.Clamp(drift, -maxArcAngle, maxArcAngle);
        }

        private Vector3 ArcPoint(float angleDeg) =>
            ViewerFrame.ToWorld(ViewArc.PointAt(angleDeg, creatureLeadDistance, creatureHeight));

        private Quaternion FaceChild()
        {
            Vector3 toChild = ViewerFrame.Origin - guidedCreature.position;
            toChild.y = 0f;
            return toChild.sqrMagnitude > 0.001f ? Quaternion.LookRotation(toChild.normalized) : guidedCreature.rotation;
        }

        /// <summary>Heading along the arc: tangent in the direction of travel (+1 = towards the child's right).</summary>
        private Quaternion AlongArc(float direction)
        {
            Vector3 radial  = ViewArc.PointAt(_angle, 1f, 0f);
            Vector3 tangent = new Vector3(radial.z, 0f, -radial.x) * (direction >= 0f ? 1f : -1f);
            return Quaternion.LookRotation(ViewerFrame.Rotation * tangent);
        }
    }
}
