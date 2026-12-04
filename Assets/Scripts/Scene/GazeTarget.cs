// ============================================================
// PediatricVR — GazeTarget.cs
//
// Something the child can look at to get a greeting: a whole fish school (FishSchool adds
// one to itself) or the guided turtle. GazeGreetings checks all enabled targets each frame.
// When it fires, every Greeter under this object reacts, with small random delays so a
// school greets like a gentle wave rather than in lockstep.
// ============================================================

using System.Collections.Generic;
using UnityEngine;

namespace PediatricVR
{
    public class GazeTarget : MonoBehaviour
    {
        public static readonly List<GazeTarget> Enabled = new();

        [Tooltip("Radius of the sphere around this object that counts as 'looking at it', in metres.")]
        [SerializeField] private float radius = 0.6f;
        [Tooltip("Greeters react within this many seconds of each other.")]
        [SerializeField] private float spreadSeconds = 0.4f;

        public float   Radius { get => radius; set => radius = Mathf.Max(0.05f, value); }
        public Vector3 Centre => transform.position;

        private void OnEnable()  => Enabled.Add(this);
        private void OnDisable() => Enabled.Remove(this);

        /// <summary>True when the greeting should use the low (whale) chime.</summary>
        public bool UsesLowChime
        {
            get
            {
                foreach (var g in GetComponentsInChildren<Greeter>())
                    if (g.Style == GreetStyle.Nod) return true;
                return false;
            }
        }

        /// <summary>Starts every active Greeter under this object. Returns how many reacted.</summary>
        public int Greet()
        {
            int count = 0;
            foreach (var g in GetComponentsInChildren<Greeter>())
            {
                g.Greet(Random.Range(0f, spreadSeconds));
                count++;
            }
            return count;
        }
    }
}
