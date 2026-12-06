import shutil
import subprocess
import sys
from pathlib import Path

import pytest

JUDGE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(JUDGE))

IMAGE = "exampro-sandbox:1"


def _image_ready() -> bool:
    docker = shutil.which("docker")
    if not docker:
        return False
    res = subprocess.run([docker, "image", "inspect", IMAGE], capture_output=True, check=False)
    return res.returncode == 0


@pytest.fixture(scope="session")
def sandbox_image() -> str:
    """Sandbox tests need Docker and the image: docker build -t exampro-sandbox:1 judge/sandbox"""
    if not _image_ready():
        pytest.skip(f"Docker or image {IMAGE} not available")
    return IMAGE
