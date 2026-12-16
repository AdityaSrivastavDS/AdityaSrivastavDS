#!/usr/bin/env python3
"""Check README asset references and safe, self-contained SVG markup."""
import re
from pathlib import Path
import xml.etree.ElementTree as ET
root = Path(__file__).resolve().parent.parent
readme = (root / "README.md").read_text(encoding="utf-8")
paths = set(re.findall(r'src="(assets/[^"]+)"', readme))
assert paths, "No referenced assets"
for path in paths:
    p = root / path
    assert p.is_file(), f"Missing asset: {path}"
    assert p.stat().st_size < 120_000, f"Oversize asset: {path}"
    svg = ET.parse(p).getroot()
    assert svg.tag.endswith("}svg") and svg.get("viewBox"), path
    for node in svg.iter():
        assert node.tag.split("}")[-1] not in {"script", "foreignObject"}, path
        for key, value in node.attrib.items():
            assert not key.lower().startswith("on"), path
            if key.endswith("href"):
                assert value.startswith("#"), path
print(f"Validated {len(paths)} referenced SVG assets.")
