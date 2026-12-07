import pytest
import sys
from pathlib import Path


@pytest.fixture
def project_root():
    return Path(__file__).parent.parent


@pytest.fixture
def dictionaries_path(project_root):
    return str(project_root / "dictionaries")


@pytest.fixture
def profiles_path(project_root):
    return str(project_root / "profiles")


@pytest.fixture
def tmp_cache(tmp_path):
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    return str(cache_dir)


@pytest.fixture
def tmp_tm(tmp_path):
    tm_dir = tmp_path / "tm"
    tm_dir.mkdir()
    return str(tm_dir)
