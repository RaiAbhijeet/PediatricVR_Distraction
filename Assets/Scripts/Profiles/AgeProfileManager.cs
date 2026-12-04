// ============================================================
// PediatricVR — AgeProfileManager.cs
//
// Applies per-profile configuration when a session starts.
// Profile A (5–7): Fully passive. No child input. Slow, calm.
// Profile B (8–10): Slightly faster, plus the sea turtle: it roams like the other creatures
//                   (FishSchool) and comes to be petted when the child holds a hand out (HandPetting).
// Greetings when the child looks at a creature (GazeGreetings) work in both profiles.
//
// GameObject setup:
//   Attach to "GameManager" GameObject.
//   Assign UnderwaterController, AmbientAudioManager and the GuidedCreature (turtle) references.
// ============================================================

using UnityEngine;

namespace PediatricVR
{
    public class AgeProfileManager : MonoBehaviour
    {
        // ── Profile A Config ──────────────────────────────────
        [Header("Profile A — Ages 5–7 (Passive)")]
        [SerializeField] private float profileA_fishSpeed        = 0.25f;
        [SerializeField] private float profileA_ambientIntensity = 0.55f;
        [SerializeField] private float profileA_musicVolume      = 0.30f;
        [SerializeField] private float profileA_fadeInDuration   = 4f;   // slower, calmer fade

        // ── Profile B Config ──────────────────────────────────
        [Header("Profile B — Ages 8–10 (Light Interaction)")]
        [SerializeField] private float profileB_fishSpeed        = 0.55f;
        [SerializeField] private float profileB_ambientIntensity = 0.80f;
        [SerializeField] private float profileB_musicVolume      = 0.40f;
        [SerializeField] private float profileB_fadeInDuration   = 2.5f;

        // ── References ────────────────────────────────────────
        [Header("Scene References")]
        [SerializeField] private UnderwaterController underwaterController;
        [SerializeField] private AmbientAudioManager  audioManager;
        [Tooltip("Sea turtle — enabled only for Profile B. Must be inactive by default in scene.")]
        [SerializeField] private GameObject           guidedCreature;
        [Tooltip("Scale of the guided creature. 1 = the generated model's real size (sea turtle about 0.9 m); "
               + "smaller suits petting at arm's length.")]
        [SerializeField] private float                guidedCreatureScale = 0.7f;

        // ══════════════════════════════════════════════════════
        // Public API
        // ══════════════════════════════════════════════════════

        public void ApplyProfile(AgeProfile profile)
        {
            switch (profile)
            {
                case AgeProfile.ProfileA:
                    ApplyProfileA();
                    break;

                case AgeProfile.ProfileB:
                    ApplyProfileB();
                    break;

                default:
                    Debug.LogWarning($"[AgeProfileManager] Unknown profile: {profile} — defaulting to A.");
                    ApplyProfileA();
                    break;
            }

            Debug.Log($"[AgeProfileManager] Profile {profile} applied.");
        }

        // ══════════════════════════════════════════════════════
        // Private
        // ══════════════════════════════════════════════════════

        private void ApplyProfileA()
        {
            if (underwaterController != null)
            {
                underwaterController.SetFishSpeed(profileA_fishSpeed);
                underwaterController.SetAmbientIntensity(profileA_ambientIntensity);
                underwaterController.SetFadeInDuration(profileA_fadeInDuration);
            }

            if (audioManager != null)
                audioManager.SetMusicVolume(profileA_musicVolume);

            // Profile A: passive — no turtle
            SetGuidedCreature(false);
        }

        private void ApplyProfileB()
        {
            if (underwaterController != null)
            {
                underwaterController.SetFishSpeed(profileB_fishSpeed);
                underwaterController.SetAmbientIntensity(profileB_ambientIntensity);
                underwaterController.SetFadeInDuration(profileB_fadeInDuration);
            }

            if (audioManager != null)
                audioManager.SetMusicVolume(profileB_musicVolume);

            // Profile B: the turtle swims in from the side and roams in front of the child.
            SetGuidedCreature(true);
        }

        private void SetGuidedCreature(bool on)
        {
            if (guidedCreature == null) return;
            if (on)
            {
                guidedCreature.transform.localScale = Vector3.one * guidedCreatureScale;
                guidedCreature.SetActive(true);                     // spawns the turtle on first use (FishSchool.Awake)
            }
            var school = guidedCreature.GetComponent<FishSchool>();
            if (school != null) school.SetActive(on);
            if (!on) guidedCreature.SetActive(false);
        }

        /// <summary>
        /// Resets profile-specific state when returning to idle (called by GameManager).
        /// </summary>
        public void ResetProfile()
        {
            SetGuidedCreature(false);
        }
    }
}
