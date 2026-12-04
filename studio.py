"""Local Malayalam speech synthesis and optional reference voice rendering."""
import io
import json
import os
import subprocess
import tempfile
import threading
import wave
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from setup_voices import HASHES, MODELS, RASA_DIR, ROOT

WEB = ROOT / "web"
PORT = int(os.environ.get("PORT", "8765"))
PUBLIC_HOST = os.environ.get("RENDER_EXTERNAL_HOSTNAME")
BIND_HOST = "0.0.0.0" if PUBLIC_HOST else "127.0.0.1"
ENGINE = threading.Lock()
MAX_PCM_BYTES = 12_000_000


class SetupError(Exception):
    pass


def model_path(voice):
    if voice not in HASHES:
        raise ValueError("Choose Meera or Arjun.")
    return MODELS / f"ml_IN-{voice}-medium.onnx"


def has_model(voice):
    if voice == "rasa":
        return (RASA_DIR / ".ready").is_file()
    path = model_path(voice)
    return path.is_file() and Path(str(path) + ".json").is_file()


# Synthesis requests are serialized by ENGINE; evict before allocating another
# ONNX session on the small hosted instance.
_loaded = {}


def load_voice(voice):
    if voice in _loaded:
        return _loaded[voice]
    if PUBLIC_HOST:
        _loaded.clear()
    if voice == "rasa":
        if not has_model(voice):
            raise SetupError("Run python setup_voices.py to install Indic Tiny Malayalam.")
        import rasa_voice
        engine = rasa_voice.load()
    else:
        engine = load_piper(voice)
    _loaded[voice] = engine
    return engine


def load_piper(voice):
    if not has_model(voice):
        raise SetupError("Run python setup_voices.py to install the Malayalam voices.")
    try:
        from piper_tts import PiperVoice
    except ImportError as exc:
        raise SetupError("Install requirements.txt in the active Python environment.") from exc
    path = model_path(voice)
    if not PUBLIC_HOST:
        return PiperVoice.load(path)

    # Keep short conversational phrases responsive on the single shared CPU.
    import onnxruntime
    from piper_tts import PiperConfig
    options = onnxruntime.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    with Path(str(path) + ".json").open(encoding="utf-8") as source:
        config = PiperConfig.from_dict(json.load(source))
    session = onnxruntime.InferenceSession(str(path), sess_options=options, providers=["CPUExecutionProvider"])
    return PiperVoice(config=config, session=session)


def synthesize(voice, text):
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 600:
        raise ValueError("Enter between 1 and 600 characters.")
    from delivery import script_parts, write_conversation
    parts = script_parts(text.strip())
    engine = load_voice(voice)
    buffer = io.BytesIO()
    with wave.open(buffer, "wb") as out:
        if voice == "rasa":
            import rasa_voice
            rasa_voice.write(out, engine, parts)
        elif voice == "arjun" and len(parts) == 1:
            engine.synthesize_wav(parts[0], out)
        else:
            write_conversation(out, engine, voice, parts)
    return buffer.getvalue()


def reference_config(voice):
    if voice == "rasa":
        return None
    model_path(voice)
    repo = Path(os.environ.get("SEED_VC_DIR", "")) / "inference_v2.py"
    python = Path(os.environ.get("SEED_VC_PYTHON", ""))
    target = ROOT / "references" / f"{voice}.wav"
    if repo.is_file() and python.is_file() and target.is_file():
        return repo.resolve(), python.resolve(), target
    return None


def reference_render(voice, audio):
    config = reference_config(voice)
    if not config:
        raise SetupError("Configure Seed-VC and a target recording for this voice. See the README.")
    repo, python, target = config
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        source = folder / "input.wav"
        source.write_bytes(audio)
        output = folder / "output"
        try:
            subprocess.run([str(python), str(repo), "--source", str(source), "--target", str(target),
                            "--output", str(output), "--convert-style", "true"], cwd=repo.parent,
                           timeout=600, check=True)
        except (OSError, subprocess.SubprocessError) as exc:
            raise SetupError("Reference rendering failed. Check the Seed-VC terminal output and model setup.") from exc
        files = list(output.glob("*.wav"))
        if len(files) != 1:
            raise SetupError("Seed-VC did not produce a voice clip.")
        return files[0].read_bytes()


def validate_clip(data):
    try:
        with wave.open(io.BytesIO(data)) as source:
            frames, rate = source.getnframes(), source.getframerate()
            if (source.getnchannels() != 1 or source.getsampwidth() != 2 or
                    not 8000 <= rate <= 96000 or not 0.15 <= frames / rate <= 60.5 or
                    len(source.readframes(frames)) != frames * 2):
                raise ValueError("Provide up to 60 seconds of mono PCM speech.")
    except (wave.Error, EOFError) as exc:
        raise ValueError("Invalid WAV recording.") from exc


class Studio(BaseHTTPRequestHandler):
    timeout = 30

    def send_bytes(self, status, mime, data):
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(data)

    def json(self, status, value):
        self.send_bytes(status, "application/json", json.dumps(value).encode())

    def do_GET(self):
        path = urlsplit(self.path).path
        if path == "/api/voices":
            return self.json(200, {v: {"tts": has_model(v), "reference": bool(reference_config(v))}
                                   for v in ("rasa", *HASHES)})
        static = {"/": ("index.html", "text/html; charset=utf-8"),
                  "/style.css": ("style.css", "text/css"),
                  "/studio.js": ("studio.js", "text/javascript"),
                  "/capture.js": ("capture.js", "text/javascript"),
                  "/vendor/stretch.mjs": ("vendor/stretch.mjs", "text/javascript")}
        if path in ("/examples/rasa.wav", "/examples/meera.wav", "/examples/arjun.wav", "/examples/meera-original.wav"):
            return self.send_bytes(200, "audio/wav", (ROOT / path[1:]).read_bytes())
        if path not in static:
            return self.json(404, {"error": "Page not found."})
        name, mime = static[path]
        return self.send_bytes(200, mime, (WEB / name).read_bytes())

    def do_POST(self):
        path = urlsplit(self.path).path
        if path not in ("/api/speak", "/api/convert"):
            return self.json(404, {"error": "Unknown endpoint."})
        host = self.headers.get("Host")
        origin = self.headers.get("Origin")
        if PUBLIC_HOST:
            allowed = host == PUBLIC_HOST and (origin is None or origin == f"https://{PUBLIC_HOST}")
        else:
            local_hosts = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
            allowed = host in local_hosts and (origin is None or origin == f"http://{host}")
        if not allowed:
            return self.json(403, {"error": "Open the studio at its configured address."})
        if not ENGINE.acquire(blocking=False):
            return self.json(429, {"error": "Another clip is rendering. Try again when it finishes."})
        try:
            size = int(self.headers.get("Content-Length", 0))
            limit = 8192 if path == "/api/speak" else MAX_PCM_BYTES
            if not 0 < size <= limit:
                return self.json(413, {"error": "Input is empty or too long."})
            expected = "application/json" if path == "/api/speak" else "audio/wav"
            if self.headers.get_content_type() != expected:
                return self.json(415, {"error": "Unsupported input format."})
            body = self.rfile.read(size)
            if path == "/api/speak":
                request = json.loads(body)
                if not isinstance(request, dict):
                    raise ValueError("Expected a text request.")
                voice = request.get("voice")
                audio = synthesize(voice, request.get("text"))
                if request.get("reference") is True:
                    audio = reference_render(voice, audio)
            else:
                validate_clip(body)
                audio = reference_render(self.headers.get("X-Voice"), body)
            self.send_bytes(200, "audio/wav", audio)
        except (ValueError, TypeError) as exc:
            self.json(400, {"error": str(exc)})
        except SetupError as exc:
            self.json(503, {"error": str(exc)})
        except (BrokenPipeError, ConnectionResetError):
            pass
        except Exception:
            self.log_error("Speech engine failure on %s", path)
            self.json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": "The audio engine could not render that clip."})
        finally:
            ENGINE.release()


if __name__ == "__main__":
    url = f"https://{PUBLIC_HOST}" if PUBLIC_HOST else f"http://{BIND_HOST}:{PORT}"
    print(f"Open {url}", flush=True)
    ThreadingHTTPServer((BIND_HOST, PORT), Studio).serve_forever()
