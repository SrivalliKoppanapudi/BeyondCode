"""Local pinned all-MiniLM-L6-v2. No inference request leaves the process."""

import math
from collections.abc import Callable
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from threading import Lock

from app.core.errors import ApplicationError

COMMIT = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
REVISION = "sentence-transformers/all-MiniLM-L6-v2@" + COMMIT
ROOT = Path(__file__).resolve().parents[2] / "reports"
WEIGHTS_SHA256 = "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452"
VOCAB_SHA256 = "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037"
DIGESTS = {"model.onnx": WEIGHTS_SHA256, "tokenizer.json": VOCAB_SHA256}
type Chunks = list[tuple[str, list[float]]]
guard = Lock()


@lru_cache(maxsize=1)
def encoder() -> Callable[[str], Chunks]:
    import numpy as np

    # The runtime wheel lacks py.typed. test_search exercises actual CPU inference.
    import onnxruntime as ort  # type: ignore[import-untyped]
    from tokenizers import Tokenizer

    for name, digest in DIGESTS.items():
        if sha256((ROOT / name).read_bytes()).hexdigest() != digest:
            raise ApplicationError(503)
    tok = Tokenizer.from_file(str(ROOT / "tokenizer.json"))
    tok.padding = None
    tok.truncation = None
    compiled = tok.compile()
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    engine = ort.InferenceSession(
        str(ROOT / "model.onnx"), sess_options=options, providers=["CPUExecutionProvider"]
    )

    def encode(value: str) -> Chunks:
        encoded = compiled.encode(value).ids
        result: Chunks = []
        tokens = encoded[1:-1]
        for start in range(0, len(tokens), 178):
            part = tokens[start : start + 198]
            ids = np.array([[encoded[0], *part, encoded[-1]]], dtype=np.int64)
            inputs = {
                "input_ids": ids,
                "attention_mask": np.ones_like(ids),
                "token_type_ids": np.zeros_like(ids),
            }
            states = np.asarray(engine.run(None, inputs)[0])
            pooled = states[0].mean(axis=0)
            vector = [float(x) for x in pooled / np.linalg.norm(pooled)]
            if len(vector) != 384 or not all(map(math.isfinite, vector)):
                raise ApplicationError(503)
            result.append((value if len(tokens) <= 198 else compiled.decode(part), vector))
            if start + 198 >= len(tokens):
                break
        if not result:
            raise ApplicationError(422)
        return result

    return encode


def embed(value: str) -> Chunks:
    with guard:
        try:
            return encoder()(value)
        except ApplicationError:
            raise
        except Exception:
            raise ApplicationError(
                503, "model_unavailable", "Local search is unavailable. Check model installation."
            ) from None
