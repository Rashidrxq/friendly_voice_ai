# Friendly Voice

A local Malayalam voice studio with two inputs. Type Malayalam to generate a voice note, or speak into a microphone to hear and record a changed voice. The default flows run on a CPU. After setup, speech stays on your computer and generation works offline.

**Listen to the actual outputs:** [Meera · female](examples/meera.wav) · [Arjun · male](examples/arjun.wav). [Arjun through the feminine microphone preset](examples/arjun-feminine.wav) uses the same source line. Both synthesis voices say “ചായ കുടിച്ചോ? വൈകുന്നേരം കോഴിക്കോട് ബീച്ചിൽ കണ്ടാലോ?”

## Run on Windows

Install 64-bit Python 3.11 or 3.12, download or clone this repository, then double-click **start_windows.bat**. On first run it creates a virtual environment, installs Piper, and downloads about 120 MiB of voice models. Open **http://127.0.0.1:8765** in Chrome or Edge. Leave the terminal open while using the studio.

## Run on Linux or macOS

With Python 3.11 or 3.12 installed, run these commands from the repository root.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python setup_voices.py
python studio.py
```

Open **http://127.0.0.1:8765**. On subsequent runs activate the environment and run `python studio.py`. The model installer verifies SHA-256 checksums and can resume at the last completed file. The studio listens only on the loopback interface.

## Using the studio

- **Text to voice** — select Meera or Arjun, enter Malayalam in its native script, and generate. Short conversational sentences and punctuation give you control over wording and pauses. Play or download the resulting mono WAV.
- **Microphone** — select Feminine or Masculine, allow microphone access, and speak in your own dialect. Use the pitch control to audition lighter or deeper settings. The processor shifts pitch and formants independently while your words and timing pass through directly. Record and save a take of up to 60 seconds, or enable **Live conversation** for continuous output until you stop. Use headphones for live monitoring. Live sessions do not record a clip.
- **Communication** — download a clip and send it as a voice message. For a call, the browser plays to its selected system output. Routing that audio into a meeting app requires a virtual audio device or system loopback routing. This app does not install a system microphone.

## Working toward a Malabar voice

The female (19–25) and male (22–30) age ranges describe the **casting targets**. The bundled Piper voices speak Malayalam. Their regional accent and perceived ages have not been validated. Live microphone processing retains the speaker’s own pronunciation. It cannot supply missing dialect or reproduce a target person’s delivery by changing pitch alone.

For a regional target, the studio can run **Seed-VC V2** locally on a clip after recording. The same option can render a synthesized line against a speaker reference. A quiet recording of a consenting adult from the intended district gives this mode an actual voice and speaking style to work from. Private references stay outside Git. No reference recordings ship with this project.

1. Install [Seed-VC](https://github.com/Plachtaa/seed-vc/tree/51383efd921027683c89e5348211d93ff12ac2a8) separately. Use its Python 3.10 environment, install its platform requirements, and run its `inference_v2.py` example with your source and target WAVs first. Upstream downloads model checkpoints on first use. A supported GPU is preferable.
2. Create `references/` inside this repository. Place a clean 8–15 second WAV at `references/meera.wav` for the female slot or `references/arjun.wav` for the male slot. Choose a voice whose owner explicitly permits synthetic speech and voice conversion. Keep music and additional speakers out of the recording.
3. Set `SEED_VC_DIR` to the absolute path of the Seed-VC checkout and `SEED_VC_PYTHON` to its Python executable. Start the studio with those variables set. For example, in PowerShell:

   ```powershell
   $env:SEED_VC_DIR = 'C:\voice\seed-vc'
   $env:SEED_VC_PYTHON = 'C:\voice\seed-env\Scripts\python.exe'
   .\.venv\Scripts\python.exe studio.py
   ```

4. Choose the configured slot, then enable **Use local Malabar reference voice**. The app invokes V2 style conversion for the completed clip. Model loading adds latency on each render. Check for missed words and changes in meaning when evaluating a new reference.

## Listening check

Have listeners from the intended district compare the samples blind, on headphones and a phone speaker. Ask them to repeat the words they heard, identify where the speaker sounds like they are from, and flag any syllable that gives the synthesis away. Try an invitation, a place name, and a short question with an English word. Also compare the original and converted microphone takes for clipped consonants, metallic vowels, and preserved pauses. Adjust the pitch shift or reference and repeat with a fresh sentence.

## Components

- [Piper](https://github.com/OHF-Voice/piper1-gpl) performs local neural synthesis. [Meera](https://huggingface.co/rhasspy/piper-voices/tree/9642c3d66c983be64ac78d7c95eaa30aee17f638/ml/ml_IN/meera/medium) and [Arjun](https://huggingface.co/rhasspy/piper-voices/tree/9642c3d66c983be64ac78d7c95eaa30aee17f638/ml/ml_IN/arjun/medium) are downloaded from the pinned model repository. Consult the individual model cards for dataset provenance and terms.
- [Signalsmith Stretch](https://github.com/Signalsmith-Audio/signalsmith-stretch/tree/88061fd4eda56a2353c5d65c74aa3f4ccf76f9da/web/release) runs the low-latency audio processor in the browser. Its unmodified ES module and MIT notice are in `web/vendor/`.
- Optional Seed-VC runs in its own environment. The base studio has no cloud provider or API-key requirement.
