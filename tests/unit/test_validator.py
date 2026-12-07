from tradutor.core.validator import OutputValidator


class TestOutputValidator:
    def setup_method(self):
        self.validator = OutputValidator()

    def test_valid_translation(self):
        result = self.validator.validate(
            original="Hello world",
            translated="Olá mundo",
        )
        assert result.passed
        assert result.score > 0.8

    def test_empty_translation_fails(self):
        result = self.validator.validate(
            original="Hello world",
            translated="",
        )
        assert not result.passed
        assert any(f.check == "empty" for f in result.failures)

    def test_missing_token_fails(self):
        result = self.validator.validate(
            original="Hello ⟦TKN_001⟧",
            translated="Olá",
            token_map={"⟦TKN_001⟧": {"original": "world", "type": "code"}},
        )
        assert not result.passed
        assert any(f.check == "tokens" for f in result.failures)

    def test_preserved_token_passes(self):
        result = self.validator.validate(
            original="Hello ⟦TKN_001⟧",
            translated="Olá ⟦TKN_001⟧",
            token_map={"⟦TKN_001⟧": {"original": "world", "type": "code"}},
        )
        assert result.passed

    def test_missing_url_fails(self):
        result = self.validator.validate(
            original="Visit https://example.com",
            translated="Visite o site",
        )
        assert any(f.check == "urls" for f in result.failures)

    def test_code_block_mismatch_fails(self):
        result = self.validator.validate(
            original="```python\ncode\n```",
            translated="```python\ncódigo",
        )
        assert any(f.check == "code_blocks" for f in result.failures)

    def test_placeholder_missing_fails(self):
        result = self.validator.validate(
            original="Hello {{USER}}",
            translated="Olá usuário",
        )
        assert any(f.check == "placeholders" for f in result.failures)

    def test_length_ratio_warning(self):
        result = self.validator.validate(
            original="A very long text with many words to translate properly",
            translated="X",
        )
        assert any(f.check == "length_ratio" for f in result.failures)

    def test_json_validation(self):
        result = self.validator.validate(
            original='{"key": "value"}',
            translated='not valid json',
            original_format="json",
        )
        assert any(f.check == "json_valid" for f in result.failures)
