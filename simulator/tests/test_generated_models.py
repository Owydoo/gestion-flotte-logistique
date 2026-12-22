"""The committed Pydantic models must match what contracts/schemas generates today."""

import filecmp
import subprocess
import sys
from pathlib import Path

SIMULATOR = Path(__file__).resolve().parents[1]
GENERATED = SIMULATOR / "src" / "simulator" / "generated"


def test_generated_models_are_up_to_date(tmp_path: Path):
    output = tmp_path / "generated"
    # Same options as `uv run datamodel-codegen` ([tool.datamodel-codegen] in pyproject.toml), other output.
    subprocess.run(
        [sys.executable, "-m", "datamodel_code_generator", "--output", str(output)],
        cwd=SIMULATOR,
        check=True,
        capture_output=True,
    )

    expected = sorted(path.name for path in output.glob("*.py"))
    committed = sorted(path.name for path in GENERATED.glob("*.py"))
    assert committed == expected, "Run `uv run datamodel-codegen` in simulator/ and commit the result."
    _, mismatch, errors = filecmp.cmpfiles(GENERATED, output, expected, shallow=False)
    assert not mismatch and not errors, (
        f"Outdated generated models {mismatch + errors}: run `uv run datamodel-codegen` in simulator/ and commit the result."
    )
