"""Malayalam conversation synthesis with the pinned Indic Tiny TTS release."""
import sys

import numpy as np

from setup_voices import RASA_DIR


def load():
    # The build installs the checksum-verified, torch-free runtime beside its weights.
    if str(RASA_DIR) not in sys.path:
        sys.path.insert(0, str(RASA_DIR))
    from indic_tiny_tts import TinyTTSOnnx
    from indic_tiny_tts.constants import STYLE_ID

    engine = TinyTTSOnnx(RASA_DIR, threads=1)
    # The release defaults to "read". Its training code fixes "conv" at row 1.
    engine.ids["styles"]["conv"] = STYLE_ID["conv"]
    engine.style = "conv"
    return engine


def write(out, engine, parts):
    rate = engine.sample_rate
    out.setparams((1, 2, rate, 0, "NONE", "not compressed"))
    soft = False
    has_speech = False
    for part in parts:
        if part in ("[beat]", "[breath]"):
            seconds = 0.13 if part == "[beat]" else 0.21
            out.writeframes(bytes(round(rate * seconds) * 2))
            continue
        if part == "[softly]":
            soft = True
            continue
        samples = engine.synthesize(part, voice="female", speed=0.98 if soft else 1.0)
        if samples.size:
            gain = 0.79 if soft else 0.95
            out.writeframes(np.rint(np.clip(samples * gain, -1, 1) * 32767).astype("<i2").tobytes())
            has_speech = True
        soft = False
    if not has_speech:
        raise ValueError("Enter spoken words in Malayalam script.")
