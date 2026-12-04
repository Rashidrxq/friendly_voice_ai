# Friendly Voice

A local Malayalam voice studio with two inputs. Type Malayalam to generate a voice note, or speak into a microphone to hear and record a changed voice. The default flows run on a CPU. After setup, speech stays on your computer and generation works offline.

**Compare the two female models** on the same Mananchira line. [Rasa audio](examples/rasa.wav) · [Meera audio](examples/meera.wav). Rasa is now the initial text voice. It runs Sulabh Katiyar’s [Indic Tiny TTS Malayalam](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-malayalam/tree/9069008871542a03f7a737da99f4bc91af5f76bb) acoustic model and Vocos vocoder at 24 kHz with the conversation style learned from [AI4Bharat Rasa](https://huggingface.co/datasets/ai4bharat/Rasa). The studio uses the released weights without fine-tuning. It preserves the model’s own pitch and vocal resonance. For this voice, `[breath]` leaves a quiet break and `[softly]` lowers the following passage’s level. The live microphone uses the separate real-time processor.

The acoustic weights and training data are credited under CC BY 4.0, the Vocos weights under MIT. Setup verifies the upstream manifest and installs the code, data-table notices and [model licence](https://huggingface.co/sulabhkatiyar/indic-tiny-tts-malayalam/blob/9069008871542a03f7a737da99f4bc91af5f76bb/LICENSE.md). Kozhikode identity and perceived age still require a listening test with people familiar with the dialect.

**Compare Meera’s two deliveries.** [Conversation delivery](examples/meera.wav) · [Original delivery](examples/meera-original.wav). The conversation preset uses shorter phoneme durations and a lower pitch while preserving vocal resonance. The line uses colloquial wording and a Mananchira meeting place. Age 22 and a Kozhikode accent are casting targets for listener review.

> ഇയ്യ് എവിടെയാ? [beat] ഞാൻ മാനാഞ്ചിറേലുണ്ട്. [breath] [softly] മെല്ലെ വന്നാ മതി. ഒരു ചായ കുടിച്ചിട്ട് പോവാം.

Write in Malayalam script. The studio interprets `[beat]` as a 130 ms pause, `[breath]` as a quiet synthesized inhale, and `[softly]` as a softer delivery of the next text passage. Meera’s soft passages also add a trace of air under voiced sounds. The text you type supplies the dialect. The controls use Piper synthesis parameters and Praat pitch processing. There is no ElevenLabs stability slider in this build.

[Arjun](examples/arjun.wav) and the [microphone conversion example](examples/arjun-feminine.wav) demonstrate the original tea-at-the-beach line. The microphone slider starts at +3.5 semitones for the feminine preset, adjustable for the speaker’s starting pitch.

## Run on Windows

Install 64-bit Python 3.11 or 3.12, download or clone this repository, then double-click **start_windows.bat**. On first run it creates a virtual environment, installs Piper, and downloads about 215 MiB of voice models. Open **http://127.0.0.1:8765** in Chrome or Edge. Leave the terminal open while using the studio.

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

- **Text to voice** — select Rasa, Meera or Arjun, enter Malayalam in its native script, and generate. Short conversational sentences and punctuation give you control over wording and pauses. Play or download the resulting mono WAV.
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
