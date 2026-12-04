"""Conversation delivery for the studio's Malayalam voices."""
import re
import numpy as np
from piper_tts import SynthesisConfig

# Square-bracket directions are consumed here, before the text reaches Piper.
CUE = re.compile(r"(\[[^\[\]]*\])")
DIRECTIONS = {"[beat]", "[breath]", "[softly]"}


def script_parts(text):
    parts = [part.strip() for part in CUE.split(text) if part.strip()]
    cues = 0
    for i, part in enumerate(parts):
        if "[" in part or "]" in part:
            cue = part.lower()
            if cue not in DIRECTIONS:
                raise ValueError("Supported voice cues are [beat], [breath] and [softly].")
            parts[i] = cue
            cues += 1
    if cues > 12:
        raise ValueError("Use up to 12 delivery cues per clip.")
    if not any(any(c.isalnum() for c in part) for part in parts if part not in DIRECTIONS):
        raise ValueError("Add a few spoken words to your script.")
    return parts


def air_noise(n, rng):
    noise = rng.standard_normal(n)
    bands = np.convolve(noise, np.ones(5) / 5, mode="same")
    return bands - np.convolve(bands, np.ones(27) / 27, mode="same")


def breath(rate, rng):
    """A quiet, tapered intake of air, as a separate optional sound."""
    n = round(rate * rng.uniform(0.18, 0.23))
    envelope = np.sin(np.linspace(0, np.pi, n)) ** 2
    return 0.024 * air_noise(n, rng) * envelope


def conversational_register(samples, rate, soft, rng):
    import parselmouth
    from parselmouth.praat import call

    sound = parselmouth.Sound(samples, sampling_frequency=rate)
    # Shift voiced pitch while keeping vocal resonance and the speaker's inflection.
    lowered = call(sound, "Change speaker", 85, 550, 1.0, 0.88, 1.03, 1.0)
    audio = lowered.values[0]
    if soft:
        # Add a little air only under voiced sounds, following their local level.
        pitch = lowered.to_pitch(pitch_floor=85, pitch_ceiling=550)
        voiced = pitch.selected_array["frequency"] > 0
        time = np.arange(audio.size) / rate
        mask = np.interp(time, pitch.xs(), voiced.astype(float), left=0, right=0)
        window = max(1, round(rate * 0.008))
        level = np.convolve(np.abs(audio), np.ones(window) / window, mode="same")
        audio = audio + 0.035 * level * mask * air_noise(audio.size, rng)
    return audio


def write_conversation(out, engine, voice, parts):
    rate = engine.config.sample_rate
    out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
    rng = np.random.default_rng()
    soft = False
    female = voice == "meera"

    def write(samples):
        pcm = np.rint(np.clip(samples, -0.995, 0.995) * 32767).astype("<i2")
        out.writeframes(pcm.tobytes())

    for part in parts:
        if part == "[softly]":
            soft = True
            continue
        if part == "[beat]":
            write(np.zeros(round(rate * 0.13)))
            continue
        if part == "[breath]":
            write(breath(rate, rng))
            continue

        config = SynthesisConfig(
            length_scale=(0.94 if soft else 0.88) if female else None,
            noise_scale=0.63 if female else None,
            noise_w_scale=0.85 if female else None,
            volume=0.72 if soft else 0.90,
        )
        for chunk in engine.synthesize(part, syn_config=config):
            samples = chunk.audio_float_array
            if female and len(samples) >= rate * 0.09:
                samples = conversational_register(samples, rate, soft, rng)
            write(samples)
        soft = False
