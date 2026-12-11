from pathlib import Path
import base64, hashlib, io, lzma, tarfile

ROOT = Path(__file__).resolve().parent
BUNDLE = ROOT / "stage28_bundle"
EXPECTED_SHA256 = "61cbc2d4a5056492d989a708b00873b5a3b16e861694c8949281725479cd90f7"

parts = sorted(BUNDLE.glob("part*.b64"))
if not parts:
    raise SystemExit("Stage 28 source bundle is missing.")
encoded = "".join(part.read_text(encoding="ascii").strip() for part in parts)
payload = base64.b64decode(encoded, validate=True)
actual = hashlib.sha256(payload).hexdigest()
if actual != EXPECTED_SHA256:
    raise SystemExit(f"Stage 28 bundle checksum mismatch: {actual}")

with lzma.open(io.BytesIO(payload), "rb") as compressed:
    with tarfile.open(fileobj=compressed, mode="r:") as archive:
        for member in archive.getmembers():
            target = (ROOT / member.name).resolve()
            if ROOT.resolve() not in target.parents and target != ROOT.resolve():
                raise SystemExit(f"Unsafe archive path: {member.name}")
            if not (member.isfile() or member.isdir()):
                raise SystemExit(f"Unsupported archive entry: {member.name}")
        archive.extractall(ROOT)

print(f"Stage 28 source restored ({len(parts)} verified bundle parts).")
