import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "run_llama.sh"


@pytest.mark.skipif(sys.platform == "win32", reason="run_llama.sh is a bash script")
def test_fails_fast_when_model_path_is_missing(tmp_path):
    env = {"PATH": "/usr/bin:/bin"}
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "MODEL_PATH" in result.stdout + result.stderr


@pytest.mark.skipif(sys.platform == "win32", reason="run_llama.sh is a bash script")
def test_fails_when_model_file_does_not_exist(tmp_path):
    env = {"PATH": "/usr/bin:/bin", "MODEL_PATH": str(tmp_path / "missing.gguf")}
    result = subprocess.run(
        ["bash", str(SCRIPT)],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
    )

    assert result.returncode == 1
    assert "not found" in result.stdout + result.stderr
