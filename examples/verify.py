"""Checks every example in vectors.json with nothing but the `cryptography` package.

    pip install cryptography
    python verify.py

If your own implementation produces the same signature bases and accepts the same
signatures, it signs and reads requests, packs and summaries as the specification says.
"""

import base64
import hashlib
import json
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

v = json.loads((Path(__file__).parent / "vectors.json").read_text())


def key(text: str) -> Ed25519PublicKey:
    return Ed25519PublicKey.from_public_bytes(base64.b64decode(text))


def key_id(text: str) -> str:
    return hashlib.sha256(base64.b64decode(text)).hexdigest()[:32]


def base(request: dict) -> bytes:
    """The signature base of a request (spec/02-signed-requests.md)."""
    headers = request["headers"]
    params = headers["signature-input"].removeprefix("hb=")
    covered = params[1 : params.index(")")].replace('"', "").split(" ")
    lines = []
    for name in covered:
        if name == "@method":
            value = request["method"]
        elif name == "@path":
            value = request["path"]
        elif name == "@query":
            value = "?" + request["query"]
        else:
            value = headers[name]
        lines.append(f'"{name}": {value}')
    lines.append(f'"@signature-params": {params}')
    return "\n".join(lines).encode()


# A key's id is the first half of its SHA-256.
for name in ("a", "b"):
    assert key_id(v[name]["key"]) == v[name]["key_id"]

# Signed requests: a's, to b.
for name in ("request", "request_for_a_person"):
    request = v[name]
    assert base(request).decode() == request["signature_base"], name
    body = request["body"].encode()
    if body:
        digest = base64.b64encode(hashlib.sha256(body).digest()).decode()
        assert request["headers"]["content-digest"] == f"sha-256=:{digest}:"
    signature = base64.b64decode(request["headers"]["signature"][4:-1])
    key(v["a"]["key"]).verify(signature, base(request))

# Meeting on humpback.network: the request is signed with the key it brings.
meet = v["meet"]
assert base(meet).decode() == meet["signature_base"]
brought = json.loads(meet["body"])["key"]
assert key_id(brought) == meet["headers"]["signature-input"].split('keyid="')[1][:32]
key(brought).verify(base64.b64decode(meet["headers"]["signature"][4:-1]), base(meet))

# A pack, made and signed by b; its hash is its name.
pack = v["pack"]
key(pack["maker_key"]).verify(
    base64.b64decode(pack["signature"]), b"humpback-pack:" + pack["pack"].encode()
)
assert hashlib.sha256(pack["pack"].encode()).hexdigest() == pack["hash"]
assert json.loads(pack["pack"])["from"] == key_id(pack["maker_key"])

# a passes b's pack on, and signs for since when it has had it.
vouch = v["vouch"]
key(vouch["signer_key"]).verify(
    base64.b64decode(vouch["vouch_signature"]), b"humpback-vouch:" + vouch["vouch"].encode()
)
assert pack["hash"] in json.loads(vouch["vouch"])["held"]

# A pack of analysis, made and signed by b for a paired server (spec/06-metadata/1-analysis.md).
analysis = v["analysis_pack"]
key(analysis["maker_key"]).verify(
    base64.b64decode(analysis["signature"]), b"humpback-analysis:" + analysis["pack"].encode()
)
made = json.loads(analysis["pack"])
assert made["from"] == key_id(analysis["maker_key"])
assert set(made) == {"from", "made", "version", "models", "items"}

# A pack of artists' pictures, made and signed by b for a paired server
# (spec/06-metadata/6-pictures.md): ids at the picture source, never pictures.
pictures = v["pictures_pack"]
key(pictures["maker_key"]).verify(
    base64.b64decode(pictures["signature"]), b"humpback-pictures:" + pictures["pack"].encode()
)
chosen = json.loads(pictures["pack"])
assert chosen["from"] == key_id(pictures["maker_key"])
assert set(chosen) == {"from", "made", "items"}
for name, value in chosen["items"]:
    assert name.startswith("pictures/") and set(value) <= {"background", "logo", "round"}
    assert all(part["id"].isdigit() and len(part["id"]) <= 12 for part in value.values())

# A pack of album covers, made and signed by b for a paired server
# (spec/06-metadata/7-artwork.md): each cover's id, size, and source; the picture itself is
# asked for by its id.
artwork = v["artwork_pack"]
key(artwork["maker_key"]).verify(
    base64.b64decode(artwork["signature"]), b"humpback-artwork:" + artwork["pack"].encode()
)
covers = json.loads(artwork["pack"])
assert covers["from"] == key_id(artwork["maker_key"])
assert set(covers) == {"from", "made", "items"}
for name, value in covers["items"]:
    assert name.startswith("covers/") and set(value) == {"picture", "width", "height", "source"}
    assert len(value["picture"]) == 40 and int(value["picture"], 16) >= 0
    assert value["source"] in {"coverartarchive", "deezer", "itunes", "tidal", "fanart"}
    assert 1 <= value["width"] <= 20000 and 1 <= value["height"] <= 20000

# A summary: a Bloom filter over keys.
summary = v["summary"]
bits = base64.b64decode(summary["bits"])


def places(text: str) -> list[int]:
    digest = hashlib.sha256(text.encode()).digest()
    first = int.from_bytes(digest[:8], "big")
    step = int.from_bytes(digest[8:16], "big") | 1
    return [(first + i * step) % (len(bits) * 8) for i in range(summary["hashes"])]


def may_hold(text: str) -> bool:
    return all(bits[p // 8] & (1 << (p % 8)) for p in places(text))


assert places(summary["keys"][0]) == summary["places_of_first_key"]
assert all(may_hold(k) for k in summary["keys"])
assert not may_hold(summary["not_held"])

# A key change: the old key signs the new one.
change = v["key_change"]
key(change["old_key"]).verify(
    base64.b64decode(change["proof"]), b"humpback-key:" + base64.b64decode(change["new_key"])
)

print("All examples check out.")
