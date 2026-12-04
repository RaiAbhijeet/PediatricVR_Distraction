// ============================================================
// PediatricVR — ViewerAnchored.cs
//
// Keeps an object (the seabed group) at a fixed offset in front of the seated child.
// When a session starts, GameManager captures the child's position and facing (ViewerFrame);
// this component then moves and turns the object so it lies ahead of the child, whichever
// way the chair faces.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public class ViewerAnchored : MonoBehaviour
    {
        [Tooltip("Offset from the child's eyes in the child's frame, in metres: x right, y up, z forward.")]
        [SerializeField] private Vector3 offset = new Vector3(0f, -1.6f, 3.5f);

        public Vector3 Offset => offset;

        private void OnEnable()
        {
            ViewerFrame.Changed += Apply;
            if (ViewerFrame.Captured) Apply();
        }

        private void OnDisable() => ViewerFrame.Changed -= Apply;

        private void Apply()
        {
            transform.SetPositionAndRotation(ViewerFrame.ToWorld(offset), ViewerFrame.Rotation);
        }
    }
}
