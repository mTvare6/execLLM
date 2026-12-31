"""Recheck the retained architecture declarations; this is not a benchmark.

The source snapshots are pinned in engine-support.json. Recognition/admission
does not establish successful model execution or cross-machine performance.
"""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/2026-12-31"
SOURCE = DATA / "support-source"

for item in json.loads((DATA / "source-manifest.json").read_text()):
    content = (ROOT / item["path"]).read_bytes()
    assert len(content) == item["bytes"]
    assert hashlib.sha256(content).hexdigest() == item["sha256"], item["path"]

families = SOURCE / "magnitude/inference/engine/families"
registry = (families / "registry/src/lib.rs").read_text()
registered = [name for name in re.findall(r"use magnitude_family_(\w+)::\w+Family;", registry)
              if name != "contracts"]
assert len(registered) == 12
assert "gemma4" in registered and "gemma3" not in registered
gemma = (families / "gemma4/src/lib.rs").read_text()
assert 'pub const ARCHITECTURE: &str = "gemma4";' in gemma
for name in registered:
    src = (families / name / "src/family.rs").read_text()
    # No family-specific alternate recognition may silently add Gemma 3.
    assert "fn recognizes(" not in src
    assert '"gemma3"' not in src
    assert '"gemma3"' not in (families / name / "src/lib.rs").read_text()
contract = (families / "contracts/src/family.rs").read_text()
assert "self.architectures().contains(&architecture)" in contract

# Exercise Strata's actual architecture dispatcher, using an isolated build.
# This does not load model weights or imitate an inference performance run.
header = SOURCE / "strata/engine/include/strata/artifact/model_family.hpp"
program = '#include "' + str(header) + '"\n' + r'''
#include <iostream>
int main() {
    for (auto architecture : {"gemma3", "llama", "qwen3"}) {
        auto family = strata::model_family_from_arch(architecture);
        bool unknown = family == strata::ModelFamily::Unknown;
        std::cout << architecture << ": " << (unknown ? "unknown" : "recognized") << '\n';
        if (!unknown) return 1;
    }
}
'''
with tempfile.TemporaryDirectory(prefix="execllm-support-") as directory:
    source = Path(directory) / "probe.cpp"
    binary = Path(directory) / "probe"
    source.write_text(program)
    subprocess.run(["c++", "-std=c++17", "-O0", str(source), "-o", str(binary)], check=True)
    probe = subprocess.check_output([str(binary)], text=True)

print(json.dumps({
    "scope": "Pinned source audit and architecture-dispatch check; no inference timings",
    "magnitude_registered_families": registered,
    "gemma3_registered_in_magnitude": False,
    "strata_architecture_probe": probe.splitlines(),
    "all_source_hashes_match": True,
}, indent=2))
