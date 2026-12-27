"""Run python -m scripts.model from backend to install and verify model data."""

from hashlib import sha256

import httpx

from app.modules.embeddings import COMMIT, DIGESTS, ROOT, embed


def main() -> None:
    ROOT.mkdir(exist_ok=True)
    for name, digest in DIGESTS.items():
        path = ROOT / name
        if path.exists() and sha256(path.read_bytes()).hexdigest() == digest:
            continue
        remote = "onnx/model.onnx" if name == "model.onnx" else name
        response = httpx.get(
            f"https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/resolve/{COMMIT}/{remote}",
            follow_redirects=True,
            timeout=120,
        )
        if response.status_code != 200 or sha256(response.content).hexdigest() != digest:
            raise SystemExit("Model download or integrity check failed")
        path.write_bytes(response.content)
    print("Local dimensions", len(embed("test")[0][1]))


if __name__ == "__main__":
    main()
