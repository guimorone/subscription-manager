import os
import pathlib
import re
import sys

LINK_REFERENCE = re.compile(r"^\[.+\]: ")


def changelog_section(changelog: str, version: str) -> str:
    """The body of a single version's changelog heading, without its link-reference lines."""
    pattern = rf"^## \[{re.escape(version)}\]\s*$(.*?)(?=^## \[|\Z)"
    match = re.search(pattern, changelog, re.MULTILINE | re.DOTALL)
    if not match:
        return ""

    lines = [line for line in match.group(1).splitlines() if not LINK_REFERENCE.match(line)]

    return "\n".join(lines).strip()


def render(section: str, image: str, version: str) -> str:
    body = section or f"No changelog section found for {version}."

    return f"""{body}

## Container image

```bash
docker pull {image}:{version}
```

Published for `linux/amd64` and `linux/arm64`. The role is selected by the command: no argument
runs the web server, `worker` and `beat` run Celery, and `migrate` applies migrations and exits.
See [docs/image.md](docs/image.md).
"""


def main() -> int:
    version = os.environ["VERSION"]
    image = os.environ["IMAGE"]
    output = pathlib.Path(os.environ.get("OUTPUT", "release-notes.md"))

    changelog = pathlib.Path("CHANGELOG.md").read_text(encoding="utf-8")
    notes = render(changelog_section(changelog, version), image, version)
    output.write_text(notes, encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(notes)

    return 0


if __name__ == "__main__":
    sys.exit(main())
