from tradutor.core.token_protector import TokenProtector


class TestTokenProtector:
    def setup_method(self):
        self.protector = TokenProtector()

    def test_protect_url(self):
        text = "Visit https://example.com/docs for more info."
        result = self.protector.protect(text)
        assert "https://example.com/docs" not in result.text
        assert "⟦TKN_" in result.text
        assert any(v["type"] == "url" for v in result.token_map.values())

    def test_protect_code_block(self):
        text = "Run this:\n```bash\nnpm install\n```\nDone."
        result = self.protector.protect(text)
        assert "```bash\nnpm install\n```" not in result.text

    def test_protect_inline_code(self):
        text = "Use `npm install` to install."
        result = self.protector.protect(text)
        assert "`npm install`" not in result.text

    def test_protect_placeholder(self):
        text = "Hello {{USER_NAME}}, your ID is ${USER_ID}."
        result = self.protector.protect(text)
        assert "{{USER_NAME}}" not in result.text
        assert "${USER_ID}" not in result.text

    def test_protect_email(self):
        text = "Contact admin@example.com for help."
        result = self.protector.protect(text)
        assert "admin@example.com" not in result.text

    def test_restore(self):
        text = "Visit https://example.com and use `npm install`."
        protected = self.protector.protect(text)
        restored = self.protector.restore(protected.text, protected.token_map)
        assert "https://example.com" in restored
        assert "`npm install`" in restored

    def test_validate_restoration_all_restored(self):
        text = "Visit https://example.com"
        protected = self.protector.protect(text)
        restored = self.protector.restore(protected.text, protected.token_map)
        missing = self.protector.validate_restoration(restored, protected.token_map)
        assert missing == []

    def test_validate_restoration_unrestored_markers(self):
        token_map = {"⟦TKN_001⟧": {"original": "test", "type": "url"}}
        # Text still contains the marker — it was NOT restored
        unrestored = self.protector.validate_restoration("text with ⟦TKN_001⟧ still in it", token_map)
        assert len(unrestored) == 1
        assert "⟦TKN_001⟧" in unrestored[0]

    def test_no_double_protection(self):
        text = "Check `https://example.com` in code."
        protected = self.protector.protect(text)
        # URL inside backticks should be protected once as inline_code, not separately
        assert len(protected.token_map) == 1

    def test_protect_html_tag(self):
        text = "Use the <div> element for layout."
        result = self.protector.protect(text)
        assert "<div>" not in result.text
