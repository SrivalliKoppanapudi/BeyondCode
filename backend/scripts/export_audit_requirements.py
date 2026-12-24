"""Export every locked PyPI release, including dependencies for other platforms."""

import re
import tomllib
from pathlib import Path


def main() -> None:
    lock = tomllib.loads(Path("uv.lock").read_text(encoding="utf-8"))
    pins: set[str] = set()
    for package in lock["package"]:
        source = package["source"]
        if source == {"virtual": "."} and package["name"] == "beyondcode-backend":
            continue
        name, version = package["name"], package["version"]
        if (
            source != {"registry": "https://pypi.org/simple"}
            or not re.fullmatch(r"[a-z0-9][a-z0-9._-]*", name)
            or not re.fullmatch(r"[0-9][a-zA-Z0-9.+!]*", version)
        ):
            raise SystemExit("Unexpected dependency source or pin in uv.lock.")
        pins.add(f"{name}=={version}")

    if not pins:
        raise SystemExit("No locked dependencies to audit.")
    report = Path("reports/audit-requirements.txt")
    report.parent.mkdir(exist_ok=True)
    report.write_text("\n".join(sorted(pins)) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
