from __future__ import annotations

from pathlib import Path

import pytest

from ai_coder_production_lab.kb import KnowledgeBase


@pytest.fixture
def repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def knowledge_base(repo_root: Path) -> KnowledgeBase:
    return KnowledgeBase.from_path(repo_root / "knowledge_base")
