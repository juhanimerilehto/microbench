"""Retrieve and validate the five pinned files of the public benchmark."""

from engine import HASHES, REVISION
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen


def prepare():
    destination = Path(__file__).resolve().parent / ".example-data"
    destination.mkdir(exist_ok=True)
    for name, digest in FILES.items():
        path = destination / name
        # Never replace local files or accept a changed upstream payload.
        if path.exists():
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"{path} already exists with different content")
            continue
        with urlopen(URL + name, timeout=30) as reply:
            payload = reply.read(4 * 1024**2)
        if sha256(payload).hexdigest() != digest:
            raise ValueError(f"Unexpected digest for {name}")
        with path.open("xb") as out:
            out.write(payload)
        print(f"Verified {name}")


FILES = HASHES
URL = f"https://huggingface.co/datasets/merileijona/exact-circuit-specialists-benchmark/resolve/{REVISION}/"

if __name__ == "__main__":
    prepare()
