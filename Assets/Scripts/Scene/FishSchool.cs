// ============================================================
// PediatricVR — FishSchool.cs
//
// A simple procedural fish school. Each school moves as a unit
// along waypoints on an arc IN FRONT of the seated child (see ViewArc):
// it swims into view from one side, crosses in front, leaves at the
// other side and comes back. It never goes behind the child, who is
// often sitting still during a procedure and does not turn around.
// Individual fish bob on a sine wave offset by their index.
//
// This is intentionally simple — no full boids. The goal is
// calm, predictable, non-startling movement for anxious children.
//
// GameObject setup:
//   Create an empty "FishSchool_01" GameObject in the scene.
//   Attach this script. Assign a fish prefab (simple rigged/animated
//   fish mesh). Set the school radius and waypoint parameters.
//   Add multiple FishSchool GameObjects for variety (e.g., 3 schools).
//   Drag all FishSchool references into UnderwaterController.
// ============================================================

using System.Collections.Generic;
using UnityEngine;

namespace PediatricVR
{
    public class FishSchool : MonoBehaviour
    {
        // ── Inspector ─────────────────────────────────────────
        [Header("Fish Prefab & Count")]
        [Tooltip("Assign a fish mesh prefab. Can be a simple rigged model from the Unity Asset Store.")]
        [SerializeField] private GameObject fishPrefab;
        [SerializeField] private int        fishCount   = 10;

        [Header("School Formation")]
        [Tooltip("Radius within which individual fish spawn around the school centre.")]
        [SerializeField] private float schoolRadius = 1.8f;

        [Header("Movement")]
        [SerializeField] private float swimSpeed      = 0.25f;
        [Tooltip("Turn rate in degrees per second (raised automatically at high speed so the school can reach its waypoints).")]
        [SerializeField] private float turnSpeed      = 30f;
        [Tooltip("Arrive-threshold: how close to get before picking a new waypoint.")]
        [SerializeField] private float arriveDistance = 1.5f;

        [Header("Viewing Arc (in front of the child)")]
        [Tooltip("Where this school may swim, relative to the child's position and facing at session start.")]
        [SerializeField] private ArcSettings arc = ArcSettings.Default;

        [Header("Swim Animation (Animator on the prefab, optional)")]
        [Tooltip("Each fish plays its swim loop at a random speed in this range, so the school doesn't move in sync.")]
        [SerializeField] private Vector2 animationSpeedRange = new Vector2(0.85f, 1.15f);

        [Header("Bob Animation")]
        [SerializeField] private float bobAmplitude  = 0.12f;
        [SerializeField] private float bobFrequency  = 0.75f;

        // ── Private ────────────────────────────────────────────
        private readonly List<GameObject> _fishInstances   = new();
        private readonly List<Vector3>    _localOffsets    = new();
        private readonly List<Animator>   _animators       = new();

        private Vector3       _targetWaypoint;      // world space
        private float         _waypointAngle;
        private int           _sweep = 1;
        private bool          _isActive;
        private System.Random _rng;

        // ══════════════════════════════════════════════════════
        // Unity Lifecycle
        // ══════════════════════════════════════════════════════

        private void Awake()
        {
            _rng = new System.Random(gameObject.name.GetHashCode());   // deterministic per school
            SpawnFish();
        }

        private void Update()
        {
            if (!_isActive || fishPrefab == null) return;

            MoveSchoolTowardWaypoint();
            AnimateIndividualFish();
        }

        // ══════════════════════════════════════════════════════
        // Public API — called by UnderwaterController
        // ══════════════════════════════════════════════════════

        public void SetSpeed(float speed)
        {
            swimSpeed = Mathf.Max(0.05f, speed);
        }

        public void SetActive(bool active)
        {
            if (active && !_isActive) EnterFromSide();
            _isActive = active;
            foreach (var fish in _fishInstances)
                if (fish != null) fish.SetActive(active);

            // Animators restart when their GameObject is enabled: give every fish its own
            // point in the swim loop so the school doesn't flap in step.
            if (active)
                foreach (var anim in _animators)
                    if (anim != null && anim.runtimeAnimatorController != null)
                        anim.Play(0, 0, Random.value);
        }

        // ══════════════════════════════════════════════════════
        // Private
        // ══════════════════════════════════════════════════════

        private void SpawnFish()
        {
            if (fishPrefab == null)
            {
                Debug.LogWarning($"[FishSchool] No fishPrefab assigned on {gameObject.name}.");
                return;
            }

            Random.InitState(gameObject.GetInstanceID()); // deterministic per school

            for (int i = 0; i < fishCount; i++)
            {
                Vector3 offset = Random.insideUnitSphere * schoolRadius;
                offset.y *= 0.4f;                       // schools are flatter than tall: fish stay clear of the seabed
                Vector3 spawnPos = transform.position + offset;

                var fish = Instantiate(fishPrefab, spawnPos, Quaternion.identity, transform);
                var anim = fish.GetComponentInChildren<Animator>();
                if (anim != null)
                {
                    anim.speed = Random.Range(animationSpeedRange.x, animationSpeedRange.y);
                    _animators.Add(anim);
                }
                fish.SetActive(false);
                _fishInstances.Add(fish);
                _localOffsets.Add(offset);
            }
        }

        /// <summary>Session start: place the school off to one side of the child, facing along the arc.</summary>
        private void EnterFromSide()
        {
            if (!ViewerFrame.Captured && Camera.main != null) ViewerFrame.Capture(Camera.main.transform);

            Vector3 local = ViewArc.StartPoint(arc, _rng, out _waypointAngle, out _sweep);
            transform.position = ViewerFrame.ToWorld(local);
            PickNewWaypoint();
            Vector3 dir = _targetWaypoint - transform.position;
            dir.y = 0f;
            if (dir.sqrMagnitude > 0.001f) transform.rotation = Quaternion.LookRotation(dir.normalized);
        }

        private void MoveSchoolTowardWaypoint()
        {
            if (Vector3.Distance(transform.position, _targetWaypoint) < arriveDistance) PickNewWaypoint();

            // Turn towards the waypoint, then swim along the heading: curved, natural paths, no sideways sliding.
            Vector3 dir = _targetWaypoint - transform.position;
            if (dir.sqrMagnitude > 0.001f)
            {
                // Turn radius (speed / turn rate) must stay below the arrive distance, or the school circles its waypoint.
                float minTurn = swimSpeed / (arriveDistance * 0.6f) * Mathf.Rad2Deg;
                float turn = Mathf.Max(turnSpeed, minTurn) * Time.deltaTime;
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(dir.normalized), turn);
            }
            transform.position += transform.forward * (swimSpeed * Time.deltaTime);
        }

        private void AnimateIndividualFish()
        {
            float time = Time.time;
            float phaseStep = (Mathf.PI * 2f) / Mathf.Max(1, fishCount);

            for (int i = 0; i < _fishInstances.Count; i++)
            {
                if (_fishInstances[i] == null) continue;

                float phase   = i * phaseStep;
                float bobY    = Mathf.Sin(time * bobFrequency + phase) * bobAmplitude;
                var localPos  = _localOffsets[i];
                localPos.y   += bobY;

                _fishInstances[i].transform.localPosition = localPos;
                _fishInstances[i].transform.rotation      = transform.rotation;
            }
        }

        private void PickNewWaypoint()
        {
            Vector3 local = ViewArc.NextWaypoint(_waypointAngle, _sweep, arc, _rng, out _waypointAngle, out _sweep);
            _targetWaypoint = ViewerFrame.ToWorld(local);
        }
    }
}
