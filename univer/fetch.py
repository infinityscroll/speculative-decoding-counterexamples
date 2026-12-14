"""Download only pinned public sources. Nothing in this module runs a remote file."""

import argparse
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

BASE = Path(__file__).resolve().parent
UP = "https://raw.githubusercontent.com/susan-zhu/univer/098d79572000b86010fe2a7b81494873641fe130/EAGLE-main/"
OWN = "https://raw.githubusercontent.com/infinityscroll/speculative-decoding-counterexamples/275a3bddfe2cf6afef37c1ecb4b107429a9ed585/"
SOURCES = {
    "UPSTREAM-LICENSE": (
        UP + "LICENSE",
        "2c042313b4fb4350fa09f81aabf6b77686855e1071a8af07845684e9cba6d3c7",
    ),
    "VERIFIER-LICENSE": (
        OWN + "LICENSE",
        "261930ce902c309ff67cced5e6c38411a55dc61caa3f8dd13ba2ca7ead91acaa",
    ),
    "exact.py": (
        OWN + "verifier/exact.py",
        "c565159a3fff847694eeae375dda5cc1b2416c059e23d612a66ecaff1b9532b2",
    ),
    "verify_exact.py": (
        OWN + "verifier/verify_exact.py",
        "acbb8c180482322a5d4cd4afb8f63d34df049186c25556660f1f48e207b5abb2",
    ),
    "tiny_verification_fixture.py": (
        UP + "eagle/evaluation/tiny_verification_fixture.py",
        "63022a81692f3a468979e968a488e9e7582bfb531c1a26141d3cfe12a0bc4271",
    ),
    "utils.py": (
        UP + "eagle/model/utils.py",
        "2220dd4af45ec984c99efee2840ed86671c371bfe36367a51b76f371d7fbe1c4",
    ),
}


def checked(name, raw):
    if sha256(raw).hexdigest() != SOURCES[name][1]:
        raise ValueError(f"SHA-256 mismatch for {name}")
    return raw


def source(name):
    return checked(name, (BASE / "sources" / name).read_bytes()).decode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--univer", type=Path, help="Local checkout of susan-zhu/univer"
    )
    parser.add_argument(
        "--verifier", type=Path, help="Local checkout of the verifier repository"
    )
    parser.add_argument("--offline", action="store_true", help="Never use the network")
    args = parser.parse_args()
    folder = BASE / "sources"
    folder.mkdir(exist_ok=True)
    for name, (url, digest) in SOURCES.items():
        dest = folder / name
        if not dest.exists():
            if url.startswith(UP) and args.univer is not None:
                raw = checked(
                    name,
                    (args.univer / "EAGLE-main" / url.removeprefix(UP)).read_bytes(),
                )
            elif url.startswith(OWN) and args.verifier is not None:
                raw = checked(
                    name, (args.verifier / url.removeprefix(OWN)).read_bytes()
                )
            elif args.offline:
                raise FileNotFoundError(
                    f"Missing {name}. Provide a checkout or run fetch.py online."
                )
            else:
                with urlopen(url, timeout=45) as response:
                    raw = checked(name, response.read(1_000_001))
            with dest.open("xb") as fp:
                fp.write(raw)
        source(name)
        print(digest, name)


if __name__ == "__main__":
    main()
