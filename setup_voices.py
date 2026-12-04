"""Install pinned, checksum-verified Malayalam voices and their inference assets."""
import hashlib
import json
import os
import shutil
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
REVISION = "9642c3d66c983be64ac78d7c95eaa30aee17f638"
HASHES = {
    "meera": ("0c3e730f8294286694cac5d33f4c94d050ed8ea74c5fd6d0d492d38cb57b5102",
              "ad51935143f548d139a84c6ad1702b757cbceb52701167c0c1c98bebda7203e6"),
    "arjun": ("c8757f68de367318b550f9aaf792fda42c38fb818e6969ca6698d7e6fe6f783e",
              "c75f0ad795462f6ac30a4461b46e0dce355794a329b19735ea57f270ef556a4b"),
}


def digest(path):
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


RASA_REV = "9069008871542a03f7a737da99f4bc91af5f76bb"
RASA_DIR = MODELS / f"indic-tiny-{RASA_REV}"
RASA_URL = f"https://huggingface.co/sulabhkatiyar/indic-tiny-tts-malayalam/resolve/{RASA_REV}"
MANIFEST_SHA = "acf67d74e29a9e0153cf802ba5b6617ace58d615029aabe45b4f57f0007ed612"


def download(url, path, expected):
    if path.is_file() and digest(path) == expected:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, suffix=".part", delete=False) as handle:
        temp = Path(handle.name)
    try:
        with urlopen(url, timeout=120) as response, temp.open("wb") as out:
            shutil.copyfileobj(response, out)
        if digest(temp) != expected:
            raise ValueError(f"Checksum mismatch for {path.name}")
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def install_rasa():
    manifest = RASA_DIR / "MANIFEST.json"
    download(f"{RASA_URL}/MANIFEST.json?download=true", manifest, MANIFEST_SHA)
    files = json.loads(manifest.read_text(encoding="utf8"))["files"]
    prefixes = ("onnx/", "indic_tiny_tts/export/", "indic_tiny_tts/frontend/", "indic_tiny_tts/textnorm/")
    required = {"config.json", "LICENSE.md", "indic_tiny_tts/__init__.py", "indic_tiny_tts/constants.py"}
    def install_asset(name):
        download(f"{RASA_URL}/{name}?download=true", RASA_DIR / name, files[name])
    with ThreadPoolExecutor(max_workers=8) as pool:
        list(pool.map(install_asset, (name for name in files if name in required or name.startswith(prefixes))))
    (RASA_DIR / ".ready").touch()


def install():
    MODELS.mkdir(exist_ok=True)
    for name, hashes in HASHES.items():
        for suffix, expected in zip((".onnx", ".onnx.json"), hashes):
            filename = f"ml_IN-{name}-medium{suffix}"
            url = f"https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}/ml/ml_IN/{name}/medium/{filename}?download=true"
            download(url, MODELS / filename, expected)
    print("Installing Indic Tiny Malayalam…", flush=True)
    install_rasa()
    print("Malayalam voices are ready.")


if __name__ == "__main__":
    install()
