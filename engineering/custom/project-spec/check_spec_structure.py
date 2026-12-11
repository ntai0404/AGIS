"""Check AGIS SPEC headings and feature records against the AS-IS template."""

import argparse
from pathlib import Path
import re
import tempfile


HERE = Path(__file__).resolve().parent
FEATURE_SECTION = "Chức năng và luồng nghiệp vụ"
FEATURE = re.compile(r"^### ([A-Z][A-Z0-9]*-[0-9]+[a-z]?) — \S.*$", re.MULTILINE)
FIELD = re.compile(r"^- \*\*(.+?)\*\* (\S.*)$", re.MULTILINE)


def failures(path: Path, headings: list[str], fields: list[str]) -> list[str]:
    spec = path.read_text(encoding="utf-8")
    sections = re.split(r"^## (.+)$", spec, flags=re.MULTILINE)
    if sections[1::2] != headings:
        return ["Use the six template headings in order."]
    body = dict(zip(sections[1::2], sections[2::2]))[FEATURE_SECTION]
    matches = list(FEATURE.finditer(body))
    if not matches:
        return ["Add feature records with headings such as '### DEMO-01 — Name'."]
    errors = []
    if len(re.findall(r"^### ", body, re.MULTILINE)) != len(matches):
        errors.append("Use a stable feature ID in each level-three heading.")
    seen = set()
    for index, match in enumerate(matches):
        ident = match[1]
        if ident in seen:
            errors.append(f"{ident}: feature ID is repeated.")
        seen.add(ident)
        end = matches[index + 1].start() if index + 1 < len(matches) else len(body)
        labels = [field[0] for field in FIELD.findall(body[match.end():end])]
        if labels != fields:
            errors.append(f"{ident}: use template fields in order: {', '.join(fields)}")
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", nargs="*", type=Path)
    args = parser.parse_args()
    template = (HERE / "SPEC.template.md").read_text(encoding="utf-8")
    headings = re.findall(r"^## (.+)$", template, re.MULTILINE)
    fields = [field[0] for field in FIELD.findall(template)]
    specs = args.spec or sorted((HERE.parents[2] / "management").glob("*/SPEC.md"))
    if not specs:
        # A clean checkout contains only the shared template. Exercise its feature
        # contract with an anonymous example and a malformed version.
        with tempfile.TemporaryDirectory() as directory:
            sample = Path(directory) / "SPEC.md"
            example = template.replace("<ID ổn định>", "DEMO-01")
            sample.write_text(example, encoding="utf-8")
            valid = not failures(sample, headings, fields)
            sample.write_text(example.replace("### DEMO-01", "### Missing ID"), encoding="utf-8")
            if not (valid and failures(sample, headings, fields)):
                print("FAIL: template feature validation")
                return 1
            print("PASS: shared template feature validation")
            return 0
    passed = True
    for path in specs:
        errors = failures(path, headings, fields)
        for error in errors:
            print(f"{path}: {error}")
        if errors:
            passed = False
        else:
            print(f"PASS: {path}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
