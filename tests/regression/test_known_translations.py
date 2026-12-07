"""Regression tests — known translations that should remain consistent."""

from tradutor.core.token_protector import TokenProtector
from tradutor.core.validator import OutputValidator


class TestTokenProtectionRegression:
    """Ensure specific patterns are always protected correctly."""

    def setup_method(self):
        self.protector = TokenProtector()

    def test_npm_package_preserved(self):
        text = "Install with npm install @deepseek/harness"
        protected = self.protector.protect(text)
        restored = self.protector.restore(protected.text, protected.token_map)
        # After protect+restore cycle, original text should be intact
        assert "@deepseek/harness" in restored or "npm install @deepseek/harness" in restored

    def test_mixed_content_preserved(self):
        text = (
            "Configure `storageState` in the file `config.json`.\n"
            "See https://docs.example.com/config for details.\n"
            "Set {{API_KEY}} in your environment."
        )
        protected = self.protector.protect(text)
        restored = self.protector.restore(protected.text, protected.token_map)
        assert "https://docs.example.com/config" in restored
        assert "{{API_KEY}}" in restored

    def test_code_block_preserved(self):
        text = '```json\n{"model": "deepseek-chat"}\n```'
        protected = self.protector.protect(text)
        restored = self.protector.restore(protected.text, protected.token_map)
        assert '"deepseek-chat"' in restored


class TestValidationRegression:
    """Ensure validators catch known problem patterns."""

    def setup_method(self):
        self.validator = OutputValidator()

    def test_translated_placeholder_caught(self):
        result = self.validator.validate(
            original="Hello {{USER_NAME}}",
            translated="Olá {{NOME_USUARIO}}",
        )
        assert any(f.check == "placeholders" for f in result.failures)

    def test_url_corruption_caught(self):
        result = self.validator.validate(
            original="Visit https://example.com/path?q=1",
            translated="Visite https://exemplo.com/caminho?q=1",
        )
        assert any(f.check == "urls" for f in result.failures)
