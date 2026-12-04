// ============================================================
// PediatricVR — Greeter.cs
//
// A creature's friendly reaction when the child looks at it (started by GazeTarget):
//   - winks the eye on the side facing the child (EyeL / EyeR bones from the Blender generator),
//   - does its own small move (GreetStyle), calm and short (about 1.5–2 s),
//   - blows a few bubbles (GazeGreetings).
// Smile() is the small version used when a school visits the child (FishSchool): both eyes
// squint happily and the body rolls once, gently.
// Everything is applied in LateUpdate on top of the swim animation and is undone afterwards.
// The prefab tool (GeneratedCreaturesTool.BuildPrefabs) adds this component and sets the style.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public enum GreetStyle
    {
        Wiggle,       // reef fish: happy side-to-side roll and a little hop
        FlipperWave,  // turtle: waves the front flipper nearer the child
        Spin,         // dolphin: one slow barrel roll
        WingFlap,     // manta: two big, slow wing beats
        Nod,          // whale: slow double nod (with the low chime)
    }

    public class Greeter : MonoBehaviour
    {
        [SerializeField] private GreetStyle style = GreetStyle.Wiggle;
        [Tooltip("Number of bubbles blown when greeting.")]
        [SerializeField] private int bubbles = 6;

        public GreetStyle Style => style;
        /// <summary>True while greeting or smiling (a new greeting or smile is ignored then).</summary>
        public bool IsGreeting => _t < Duration;

        private const float SmileSeconds = 1.6f;

        private float Duration => _smiling ? SmileSeconds : style switch
        {
            GreetStyle.Spin     => 1.8f,
            GreetStyle.WingFlap => 2.0f,
            GreetStyle.Nod      => 2.2f,
            _                   => 1.4f,
        };

        private Transform _rig, _eyeL, _eyeR, _wink, _flipperR, _flipperL, _wingR, _wingL;
        private Quaternion _rigRestRot;
        private Vector3 _rigRestPos, _winkRestScale;
        private int _winkAxis;
        private float _t = float.PositiveInfinity;
        private bool _bubbled, _flipRightSide, _smiling;
        private Vector3 _eyeLRestScale, _eyeRRestScale;
        private int _eyeLAxis, _eyeRAxis;

        private void Awake()
        {
            foreach (var t in GetComponentsInChildren<Transform>(true))
            {
                switch (t.name)
                {
                    case "EyeL":          _eyeL = t; break;
                    case "EyeR":          _eyeR = t; break;
                    case "FlipperFrontR": _flipperR = t; break;
                    case "FlipperFrontL": _flipperL = t; break;
                    // Middle wing bones: the inner ones also move the head fins next to them.
                    case "WingR1":        _wingR = t; break;
                    case "WingL1":        _wingL = t; break;
                }
                if (_rig == null && t != transform && t.name.EndsWith("_Rig")) _rig = t;
            }
            if (_rig != null) { _rigRestRot = _rig.localRotation; _rigRestPos = _rig.localPosition; }
        }

        private void OnDisable()
        {
            if (IsGreeting) Finish();
        }

        /// <summary>Start the greeting after <paramref name="delay"/> seconds. Ignored while already greeting.</summary>
        public void Greet(float delay = 0f)
        {
            if (IsGreeting || !isActiveAndEnabled) return;
            _t = -Mathf.Max(0f, delay);
            _bubbled = false;
            _smiling = false;

            // Wink and wave on the side that faces the child.
            Camera cam = Camera.main;
            Vector3 viewer = cam != null ? cam.transform.position : transform.position + transform.forward;
            _wink = Nearer(_eyeR, _eyeL, viewer);
            _flipRightSide = Nearer(_flipperR, _flipperL, viewer) == _flipperR;
            if (_wink != null)
            {
                _winkRestScale = _wink.localScale;
                _winkAxis = SquashAxis(_wink, transform.up);
            }
        }

        /// <summary>Happy squint with both eyes and one gentle roll, after <paramref name="delay"/> seconds.
        /// Ignored while greeting or already smiling.</summary>
        public void Smile(float delay = 0f)
        {
            if (IsGreeting || !isActiveAndEnabled) return;
            _t = -Mathf.Max(0f, delay);
            _smiling = true;
            _wink = null;
            if (_eyeL != null) { _eyeLRestScale = _eyeL.localScale; _eyeLAxis = SquashAxis(_eyeL, transform.up); }
            if (_eyeR != null) { _eyeRRestScale = _eyeR.localScale; _eyeRAxis = SquashAxis(_eyeR, transform.up); }
        }

        private void LateUpdate()
        {
            if (!IsGreeting) return;
            _t += Time.deltaTime;
            if (_t < 0f) return;
            if (_t >= Duration) { Finish(); return; }

            float u = _t / Duration;                       // 0..1
            float env = Mathf.Sin(Mathf.PI * u);           // eases in and out

            if (_smiling)
            {
                // Eyes half closed like a smiling face (held in the middle), body rolls once.
                float squint = 0.55f * Mathf.Clamp01(env * 1.6f);
                Squash(_eyeL, _eyeLRestScale, _eyeLAxis, squint);
                Squash(_eyeR, _eyeRRestScale, _eyeRAxis, squint);
                RotateRig(8f * env * Mathf.Sin(2f * Mathf.PI * u), transform.forward, transform.up * (0.02f * env));
                return;
            }

            if (!_bubbled && u > 0.15f)
            {
                _bubbled = true;
                GazeGreetings.Instance?.EmitBubbles(HeadPosition(), bubbles);
            }

            Wink(u);
            Move(u, env);
        }

        private void Wink(float u)
        {
            if (_wink == null) return;
            // Closed between 25% and 55% of the greeting, smoothly.
            float closed = Mathf.Clamp01(Mathf.Sin(Mathf.PI * Mathf.InverseLerp(0.25f, 0.55f, u)));
            Squash(_wink, _winkRestScale, _winkAxis, 0.9f * closed);
        }

        private static void Squash(Transform eye, Vector3 rest, int axis, float amount)
        {
            if (eye == null) return;
            Vector3 s = rest;
            s[axis] *= 1f - amount;
            eye.localScale = s;
        }

        private void Move(float u, float env)
        {
            Vector3 fwd = transform.forward, right = transform.right, up = transform.up;
            switch (style)
            {
                case GreetStyle.Wiggle:
                    RotateRig(14f * env * Mathf.Sin(2f * Mathf.PI * 3f * u), fwd, up * (0.04f * env));
                    break;
                case GreetStyle.Spin:
                    RotateRig(360f * Mathf.SmoothStep(0f, 1f, u), fwd, Vector3.zero);
                    break;
                case GreetStyle.Nod:
                    RotateRig(7f * env * Mathf.Sin(2f * Mathf.PI * 2f * u), right, Vector3.zero);
                    break;
                case GreetStyle.WingFlap:
                    float flap = 25f * env * Mathf.Sin(2f * Mathf.PI * 2f * u);
                    RotateBone(_wingR,  flap, fwd);
                    RotateBone(_wingL, -flap, fwd);
                    break;
                case GreetStyle.FlipperWave:
                    float wave = 35f * env * (0.5f + 0.5f * Mathf.Sin(2f * Mathf.PI * 3f * u));
                    if (_flipRightSide) RotateBone(_flipperR, wave, fwd);
                    else                RotateBone(_flipperL, -wave, fwd);
                    break;
            }
        }

        /// <summary>Extra rotation (world axis) and offset on the rig root; the swim animation runs underneath.</summary>
        private void RotateRig(float angleDeg, Vector3 worldAxis, Vector3 worldOffset)
        {
            if (_rig == null) return;
            Quaternion parent = _rig.parent.rotation;
            Quaternion extra = Quaternion.Inverse(parent) * Quaternion.AngleAxis(angleDeg, worldAxis) * parent;
            _rig.localRotation = extra * _rigRestRot;
            _rig.localPosition = _rigRestPos + Quaternion.Inverse(parent) * worldOffset;
        }

        /// <summary>Extra world-axis rotation on a bone after the Animator has posed it this frame.</summary>
        private static void RotateBone(Transform bone, float angleDeg, Vector3 worldAxis)
        {
            if (bone != null) bone.rotation = Quaternion.AngleAxis(angleDeg, worldAxis) * bone.rotation;
        }

        private void Finish()
        {
            _t = float.PositiveInfinity;
            if (_rig != null) { _rig.localRotation = _rigRestRot; _rig.localPosition = _rigRestPos; }
            if (_smiling)
            {
                if (_eyeL != null) _eyeL.localScale = _eyeLRestScale;
                if (_eyeR != null) _eyeR.localScale = _eyeRRestScale;
            }
            else if (_wink != null) _wink.localScale = _winkRestScale;
        }

        private Vector3 HeadPosition()
        {
            if (_eyeL != null && _eyeR != null) return (_eyeL.position + _eyeR.position) * 0.5f + transform.forward * 0.05f;
            return transform.position;
        }

        private static Transform Nearer(Transform a, Transform b, Vector3 p)
        {
            if (a == null) return b;
            if (b == null) return a;
            return (a.position - p).sqrMagnitude <= (b.position - p).sqrMagnitude ? a : b;
        }

        /// <summary>Local axis of <paramref name="bone"/> that best matches the creature's up direction
        /// (bone axes differ after FBX import, so this is measured instead of assumed).</summary>
        private static int SquashAxis(Transform bone, Vector3 worldUp)
        {
            Vector3 l = bone.InverseTransformDirection(worldUp);
            l = new Vector3(Mathf.Abs(l.x), Mathf.Abs(l.y), Mathf.Abs(l.z));
            return l.x >= l.y && l.x >= l.z ? 0 : l.y >= l.z ? 1 : 2;
        }
    }
}
