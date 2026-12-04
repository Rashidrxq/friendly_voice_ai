"""Download the two pinned Malayalam Piper voices, verifying each asset."""
import hashlib
import os
import shutil
import tempfile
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


def install():
    MODELS.mkdir(exist_ok=True)
    for name, hashes in HASHES.items():
        for suffix, expected in zip((".onnx", ".onnx.json"), hashes):
            filename = f"ml_IN-{name}-medium{suffix}"
            destination = MODELS / filename
            if destination.is_file() and digest(destination) == expected:
                continue
            url = f"https://huggingface.co/rhasspy/piper-voices/resolve/{REVISION}/ml/ml_IN/{name}/medium/{filename}?download=true"
            print(f"Downloading {filename}", flush=True)
            with tempfile.NamedTemporaryFile(dir=MODELS, suffix=".part", delete=False) as out:
                temp = Path(out.name)
            try:
                with urlopen(url, timeout=90) as response, temp.open("wb") as out:
                    shutil.copyfileobj(response, out)
                if digest(temp) != expected:
                    raise ValueError(f"Checksum mismatch for {filename}. Run setup again.")
                os.replace(temp, destination)
            finally:
                temp.unlink(missing_ok=True)
    print("Meera and Arjun are ready.")


if __name__ == "__main__":
    install()
