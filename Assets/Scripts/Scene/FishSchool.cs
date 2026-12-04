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
// Visits: on every pass through the middle of the view the school swims one flat circle
// in front of the child (VisitLoop) and smiles (Greeter.Smile) when it swims towards them,
// then carries on. The circle keeps at least 1 m between the child's head and the nearest fish.
// Hold/Release let another script park the school at a point (hand petting, HandPetting).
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

        [Header("Visits (one circle in front of the child on every pass)")]
        [SerializeField] private bool  visits      = true;
        [Tooltip("Radius of the visit circle in metres.")]
        [SerializeField] private float visitRadius = 1.2f;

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
        private GazeTarget    _gazeTarget;          // the whole school greets when the child looks at it
        private float         _fishHalfSize = 0.2f;
        private float         _speed;               // current speed, eases towards the wanted one

        private readonly VisitTrigger _visitTrigger = new();
        private VisitLoop     _loop;
        private float         _loopDistance = -1f;  // metres swum along the visit loop; < 0 = not visiting
        private bool          _smiled;

        private bool          _held;
        private Vector3       _holdPoint, _holdFacing;

        /// <summary>Head clearance kept by visits: 1 m to the nearest fish (quest-vr comfort rule).</summary>
        private const float HeadClearance = 1f;

        // ══════════════════════════════════════════════════════
        // Unity Lifecycle
        // ══════════════════════════════════════════════════════

        private void Awake()
        {
            _rng = new System.Random(gameObject.name.GetHashCode());   // deterministic per school
            SpawnFish();
            SetUpGazeTarget();
        }

        private void SetUpGazeTarget()
        {
            // No "??": a missing component is a Unity fake null.
            _gazeTarget = GetComponent<GazeTarget>();
            if (_gazeTarget == null) _gazeTarget = gameObject.AddComponent<GazeTarget>();
            if (_fishInstances.Count > 0)
            {
                var smr = _fishInstances[0].GetComponentInChildren<SkinnedMeshRenderer>(true);
                if (smr != null && smr.sharedMesh != null)
                    _fishHalfSize = smr.sharedMesh.bounds.extents.magnitude * _fishInstances[0].transform.lossyScale.x;
            }
            _gazeTarget.Radius = schoolRadius * 0.9f + _fishHalfSize;
            _gazeTarget.enabled = _isActive;
        }

        private void Update()
        {
            if (!_isActive || fishPrefab == null) return;

            if (_held)                  MoveToHoldPoint();
            else if (_loopDistance >= 0f) SwimVisitLoop();
            else
            {
                MoveSchoolTowardWaypoint();
                if (visits) TryStartVisit();
            }
            AnimateIndividualFish();
        }

        // ══════════════════════════════════════════════════════
        // Public API — called by UnderwaterController
        // ══════════════════════════════════════════════════════

        public void SetSpeed(float speed)
        {
            swimSpeed = Mathf.Max(0.05f, speed);
        }

        /// <summary>Swim to <paramref name="worldPoint"/> and stay there, side-on to <paramref name="faceFrom"/>
        /// (the child's head). Call every frame while holding; ends any visit.</summary>
        public void HoldAt(Vector3 worldPoint, Vector3 faceFrom)
        {
            _held = true;
            _loopDistance = -1f;
            _holdPoint = worldPoint;
            _holdFacing = faceFrom;
        }

        /// <summary>Back to roaming along the arc from wherever the school is now.</summary>
        public void Release()
        {
            if (!_held) return;
            _held = false;
            if (!ViewerFrame.Captured) return;
            _waypointAngle = ViewArc.AngleOf(ViewerFrame.ToLocal(transform.position));
            PickNewWaypoint();
        }

        public bool IsHeld => _held;

        public void SetActive(bool active)
        {
            if (active && !_isActive) EnterFromSide();
            if (!active) { _held = false; _loopDistance = -1f; }
            _isActive = active;
            if (_gazeTarget != null) _gazeTarget.enabled = active;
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
            _speed = swimSpeed;
        }

        /// <summary>Speed eases towards <paramref name="wanted"/> so visits and holds start and end softly.</summary>
        private float EaseSpeed(float wanted)
        {
            _speed = Mathf.MoveTowards(_speed, wanted, 0.3f * Time.deltaTime);
            return _speed;
        }

        private void TryStartVisit()
        {
            Vector3 local = ViewerFrame.ToLocal(transform.position);
            if (!_visitTrigger.Tick(ViewArc.AngleOf(local))) return;
            Vector3 heading = Quaternion.Inverse(ViewerFrame.Rotation) * transform.forward;
            float minNear = HeadClearance + schoolRadius * 0.8f + _fishHalfSize;
            if (!VisitLoop.TryPlan(local, heading, visitRadius, minNear, out _loop)) return;
            _loopDistance = 0f;
            _smiled = false;
        }

        private void SwimVisitLoop()
        {
            // A little faster than cruising for big circles, so a visit takes about 15-30 s.
            float speed = EaseSpeed(Mathf.Clamp(visitRadius * 0.4f, swimSpeed, swimSpeed * 2.5f));
            _loopDistance += speed * Time.deltaTime;
            if (_loopDistance >= _loop.Length) { _loopDistance = -1f; return; }

            transform.position = ViewerFrame.ToWorld(_loop.PositionAt(_loopDistance));
            Vector3 heading = ViewerFrame.Rotation * _loop.HeadingAt(_loopDistance);
            // Eased, not set: the school may come in pitched towards its last waypoint.
            transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(heading), 60f * Time.deltaTime);

            // Smile when swimming straight towards the child, so they see the faces.
            if (!_smiled)
            {
                Vector3 toChild = ViewerFrame.Origin - transform.position;
                toChild.y = 0f;
                if (Vector3.Angle(heading, toChild) < 25f)
                {
                    _smiled = true;
                    foreach (var g in GetComponentsInChildren<Greeter>())
                        g.Smile(Random.Range(0f, 0.4f));
                }
            }
        }

        private void MoveToHoldPoint()
        {
            Vector3 to = _holdPoint - transform.position;
            float dist = to.magnitude;
            float speed = EaseSpeed(Mathf.Min(swimSpeed, 0.3f, dist * 0.8f));
            transform.position = Vector3.MoveTowards(transform.position, _holdPoint, speed * Time.deltaTime);

            // Far away: face the way it swims. Close: turn side-on to the child (shell towards the hand,
            // head beside it rather than in the child's face).
            Vector3 want;
            if (dist > 0.3f) want = to;
            else
            {
                Vector3 fromHead = transform.position - _holdFacing;
                fromHead.y = 0f;
                want = Vector3.Cross(Vector3.up, fromHead);
                if (Vector3.Dot(want, transform.forward) < 0f) want = -want;   // the side it is already turned to
            }
            want.y *= 0.3f;                                                    // stay fairly level
            if (want.sqrMagnitude > 1e-4f)
                transform.rotation = Quaternion.RotateTowards(transform.rotation, Quaternion.LookRotation(want.normalized), 60f * Time.deltaTime);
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
            transform.position += transform.forward * (EaseSpeed(swimSpeed) * Time.deltaTime);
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
