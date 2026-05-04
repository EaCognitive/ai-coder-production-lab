from __future__ import annotations

from ai_coder_production_lab.kb import KnowledgeBase

ERROR_CODE_BOOST = 0.35


def test_retrieval_boosts_exact_error_code(knowledge_base: KnowledgeBase) -> None:
    sources = knowledge_base.retrieve("setup fails with ERR-1402 missing .NET runtime")

    assert sources
    assert sources[0].document == "dotnet_runtime.md"
    assert sources[0].relevance_score >= ERROR_CODE_BOOST
