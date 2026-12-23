import argparse
import hashlib
import os
import subprocess
import urllib.request
from pathlib import Path


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for chunk in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description="Download TLA+ tools and run TLC")
    parser.add_argument("output", nargs="?", default="results/tlc")
    parser.add_argument("--version", default=os.getenv("TLA_TOOLS_VERSION", "1.7.4"))
    args = parser.parse_args()

    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=True)
    jar = output / f"tla2tools-{args.version}.jar"
    if not jar.exists():
        urllib.request.urlretrieve(
            f"https://github.com/tlaplus/tlaplus/releases/download/v{args.version}/tla2tools.jar",
            jar,
        )

    jar_hash = sha256(jar)
    (output / "tla2tools.sha256").write_text(f"{jar_hash}  {jar.name}\n", encoding="utf-8")
    process = subprocess.run(
        [
            "java",
            "-cp",
            str(jar),
            "tlc2.TLC",
            "-config",
            "formal/ChaosProtocol.cfg",
            "formal/ChaosProtocol.tla",
        ],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    log = output / "tlc-output.txt"
    log.write_text(process.stdout, encoding="utf-8")
    print(process.stdout, end="")
    if process.returncode != 0 or "No error has been found" not in process.stdout:
        raise SystemExit("TLC did not complete successfully")


if __name__ == "__main__":
    main()
