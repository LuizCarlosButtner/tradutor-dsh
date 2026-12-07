import pytest
from tradutor.core.pipeline import TranslationPipeline
from tradutor.providers.mock import MockProvider


@pytest.fixture
def mock_pipeline(tmp_path):
    cache_dir = tmp_path / "cache"
    cache_dir.mkdir()
    tm_dir = tmp_path / "tm"
    tm_dir.mkdir()

    config = {
        "translation": {
            "source_language": "auto",
            "target_language": "pt-BR",
            "terminology": {"mode": "strict", "dictionaries_path": "dictionaries"},
            "validation": {"enabled": True, "repair_attempts": 2},
            "cache": {"enabled": True, "path": str(cache_dir)},
            "memory": {"enabled": True, "path": str(tm_dir)},
        },
    }

    provider = MockProvider(response_map={
        "The application persists authentication state.":
            "A aplicação persiste o estado de autenticação.",
        "Deploy the API to the server":
            "Implante a API no servidor",
    })

    return TranslationPipeline(provider=provider, config=config)


@pytest.mark.asyncio
async def test_basic_translation(mock_pipeline):
    result = await mock_pipeline.translate("Hello world", target="pt-BR")
    assert result.translated
    assert result.source_lang
    assert result.target_lang == "pt-BR"


@pytest.mark.asyncio
async def test_cache_hit(mock_pipeline):
    result1 = await mock_pipeline.translate("Hello world", target="pt-BR")
    assert not result1.from_cache

    result2 = await mock_pipeline.translate("Hello world", target="pt-BR")
    assert result2.from_cache
    assert result2.translated == result1.translated


@pytest.mark.asyncio
async def test_translation_with_profile(mock_pipeline):
    result = await mock_pipeline.translate(
        "Deploy the API to the server",
        target="pt-BR",
        profile_name="technical",
    )
    assert result.translated
    assert result.metadata.get("profile") == "technical"


@pytest.mark.asyncio
async def test_format_detection(mock_pipeline):
    markdown = "# Title\n\nSome [link](https://example.com) text."
    result = await mock_pipeline.translate(markdown, target="pt-BR")
    assert result.metadata.get("format") == "markdown"


@pytest.mark.asyncio
async def test_validation_runs(mock_pipeline):
    result = await mock_pipeline.translate("Hello world", target="pt-BR")
    assert result.validation is not None
