import asyncio

from app.agents.research import ResearchState, planning_prompt, validate_node
from app.schemas.rag import CitationReference
from app.schemas.research import ResearchFinding, ResearchSynthesis


def test_planning_prompt_preserves_the_research_question() -> None:
    prompt = planning_prompt("How did operating costs change?")

    assert "How did operating costs change?" in prompt
    assert "focused retrieval queries" in prompt


def test_validation_node_removes_findings_without_retrieved_evidence() -> None:
    state: ResearchState = {
        "evidence": [{"chunk_id": "chunk-1"}],
        "synthesis": ResearchSynthesis(
            executive_summary="Summary",
            findings=[
                ResearchFinding(statement="Supported", evidence="Evidence", citations=[CitationReference(chunk_id="chunk-1", excerpt="Evidence")]),
                ResearchFinding(statement="Unsupported", evidence="No evidence", citations=[CitationReference(chunk_id="unknown", excerpt="Invented")]),
            ],
            conclusion="Conclusion",
        ),
    }

    result = asyncio.run(validate_node(state))

    assert len(result["synthesis"].findings) == 1
    assert result["synthesis"].findings[0].statement == "Supported"
