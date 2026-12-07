"""Retain upstream source archives and checksums with the portable release."""
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen


def collect_sources(destination):
    destination.mkdir(parents=True, exist_ok=True)
    urls = {
        'rubberband-4.0.0.tar.bz2': 'https://breakfastquay.com/files/releases/rubberband-4.0.0.tar.bz2',
        'libsndfile-1.2.2.zip': 'https://codeload.github.com/libsndfile/libsndfile/zip/refs/tags/1.2.2',
    }
    manifest = []
    for name, url in urls.items():
        target = destination / name
        if not target.exists():
            with urlopen(url, timeout=60) as response:
                data = response.read()
            target.write_bytes(data)
        with target.open('rb') as source:
            digest = hashlib.file_digest(source, 'sha256').hexdigest()
        manifest.append(dict(file=name, url=url, sha256=digest))
    (destination / 'manifest.json').write_text(json.dumps(manifest, indent=2))


if __name__ == '__main__':
    collect_sources(Path(__file__).resolve().parents[1] / 'build/upstream-source')
