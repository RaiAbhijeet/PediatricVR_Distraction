// ============================================================
// PediatricVR — GazeGreetings.cs
//
// Lets creatures greet the child. Each frame it finds the GazeTarget the head points at
// (Quest 3S has no eye tracking), and after 1 s of looking (GazeDwell) that target greets:
// its creatures wink and do their move, a few bubbles rise, and a soft chime plays.
// Works in both age profiles. Calm by design: one greeting at a time, at least 3 s apart,
// the same creature at most every 20 s.
//
// GameObject setup: on GameManager (added by GeneratedCreaturesTool). Bubble Template = the
// scene's bubble particle system (its material is reused); Audio Manager = AmbientAudioManager.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public class GazeGreetings : MonoBehaviour
    {
        public static GazeGreetings Instance { get; private set; }

        [Header("Timing")]
        [SerializeField] private float dwellSeconds    = 1f;
        [SerializeField] private float cooldownSeconds = 20f;
        [SerializeField] private float minGapSeconds   = 3f;
        [Tooltip("Extra degrees around each target that still count as looking at it.")]
        [SerializeField] private float marginDegrees   = 2f;

        [Header("Effects")]
        [Tooltip("The scene's bubble particles; only their material is reused for greeting bubbles.")]
        [SerializeField] private ParticleSystem bubbleTemplate;
        [SerializeField] private AmbientAudioManager audioManager;
        [Tooltip("Chime loudness relative to the profile's music volume.")]
        [SerializeField] private float chimeVolume = 0.8f;

        private GazeDwell      _dwell;
        private AudioSource    _chimeSource;
        private AudioClip      _bright, _low;
        private ParticleSystem _bubbles;

        private void OnEnable()
        {
            Instance = this;
            _dwell = new GazeDwell(dwellSeconds, cooldownSeconds, minGapSeconds);
        }

        private void OnDisable()
        {
            if (Instance == this) Instance = null;
        }

        private void Start()
        {
            _bright = MakeClip("GreetChimeBright", ChimeSynth.Bright());
            _low    = MakeClip("GreetChimeLow",    ChimeSynth.Low());

            var go = new GameObject("GreetingChime");
            go.transform.SetParent(transform, false);
            _chimeSource = go.AddComponent<AudioSource>();
            _chimeSource.playOnAwake  = false;
            _chimeSource.spatialBlend = 0.7f;            // mostly from the creature, never harsh in one ear
            _chimeSource.minDistance  = 3f;
            _chimeSource.maxDistance  = 30f;
            _chimeSource.rolloffMode  = AudioRolloffMode.Linear;
        }

        private void Update()
        {
            Camera cam = Camera.main;
            if (cam == null) return;

            GazeTarget looked = null;
            float best = 1f;
            Vector3 head = cam.transform.position, fwd = cam.transform.forward;
            foreach (var t in GazeTarget.Enabled)
            {
                float score = GazeMath.Score(head, fwd, t.Centre, t.Radius, marginDegrees);
                if (score < best) { best = score; looked = t; }
            }

            int id = _dwell.Tick(Time.deltaTime, looked != null ? looked.GetInstanceID() : GazeDwell.None);
            if (id != GazeDwell.None && looked != null && looked.Greet() > 0)
                PlayChime(looked);
        }

        /// <summary>Greeting started by something other than looking (a touch, see HandPetting): same effects and chime.</summary>
        public void Celebrate(GazeTarget target)
        {
            if (target != null && target.Greet() > 0) PlayChime(target);
        }

        public void EmitBubbles(Vector3 position, int count)
        {
            if (count <= 0 || !EnsureBubbles()) return;
            for (int i = 0; i < count; i++)
            {
                var p = new ParticleSystem.EmitParams
                {
                    position  = position + Random.insideUnitSphere * 0.03f,
                    velocity  = new Vector3(Random.Range(-0.05f, 0.05f), Random.Range(0.25f, 0.45f), Random.Range(-0.05f, 0.05f)),
                    startSize = Random.Range(0.02f, 0.05f),
                    applyShapeToPosition = false,
                };
                _bubbles.Emit(p, 1);
            }
        }

        private void PlayChime(GazeTarget target)
        {
            if (_chimeSource == null) return;
            float music = audioManager != null ? audioManager.MusicVolume : 0.35f;
            _chimeSource.transform.position = target.Centre;
            _chimeSource.PlayOneShot(target.UsesLowChime ? _low : _bright, Mathf.Clamp01(music * chimeVolume));
        }

        private bool EnsureBubbles()
        {
            if (_bubbles != null) return true;
            var template = bubbleTemplate != null ? bubbleTemplate.GetComponent<ParticleSystemRenderer>() : null;
            if (template == null || template.sharedMaterial == null) return false;   // material is made at runtime by UnderwaterController

            var go = new GameObject("GreetingBubbles");
            go.transform.SetParent(transform, false);
            _bubbles = go.AddComponent<ParticleSystem>();
            _bubbles.Stop(true, ParticleSystemStopBehavior.StopEmittingAndClear);
            var main = _bubbles.main;
            main.playOnAwake     = false;
            main.loop            = false;
            main.startLifetime   = 1.6f;
            main.startSpeed      = 0f;
            main.gravityModifier = 0f;
            main.maxParticles    = 200;
            main.simulationSpace = ParticleSystemSimulationSpace.World;
            main.startColor      = new Color(1f, 1f, 1f, 0.8f);
            var emission = _bubbles.emission; emission.enabled = false;
            var shape    = _bubbles.shape;    shape.enabled = false;
            var fade = _bubbles.colorOverLifetime;
            fade.enabled = true;
            var g = new Gradient();
            g.SetKeys(new[] { new GradientColorKey(Color.white, 0f), new GradientColorKey(Color.white, 1f) },
                      new[] { new GradientAlphaKey(0.8f, 0f), new GradientAlphaKey(0.8f, 0.7f), new GradientAlphaKey(0f, 1f) });
            fade.color = g;
            go.GetComponent<ParticleSystemRenderer>().sharedMaterial = template.sharedMaterial;
            _bubbles.Play();
            return true;
        }

        private static AudioClip MakeClip(string name, float[] samples)
        {
            var clip = AudioClip.Create(name, samples.Length, 1, ChimeSynth.SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }
    }
}
