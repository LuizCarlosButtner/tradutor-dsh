import pytest
from tradutor.providers.mock import MockProvider


@pytest.mark.asyncio
async def test_mock_provider_basic():
    provider = MockProvider()
    result = await provider.translate("Hello")
    assert "[MOCK TRANSLATED]" in result


@pytest.mark.asyncio
async def test_mock_provider_response_map():
    provider = MockProvider(response_map={"Hello": "Olá"})
    result = await provider.translate("Hello")
    assert result == "Olá"


@pytest.mark.asyncio
async def test_mock_provider_records_calls():
    provider = MockProvider()
    await provider.translate("First", system_prompt="sys1")
    await provider.translate("Second", system_prompt="sys2")
    assert len(provider.calls) == 2
    assert provider.calls[0]["prompt"] == "First"
    assert provider.calls[1]["prompt"] == "Second"


@pytest.mark.asyncio
async def test_mock_provider_validate():
    provider = MockProvider()
    assert await provider.validate_connection()
