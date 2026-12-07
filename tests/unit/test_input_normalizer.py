from tradutor.core.input_normalizer import InputNormalizer


class TestInputNormalizer:
    def setup_method(self):
        self.normalizer = InputNormalizer()

    def test_strip_bom(self):
        result = self.normalizer.normalize("﻿Hello world")
        assert result.text.startswith("Hello")

    def test_normalize_crlf(self):
        result = self.normalizer.normalize("line1\r\nline2\r\nline3")
        assert "\r" not in result.text
        assert "line1\nline2\nline3" in result.text

    def test_detect_markdown(self):
        result = self.normalizer.normalize("# Title\n\nSome text with [link](url)")
        assert result.format == "markdown"

    def test_detect_json(self):
        result = self.normalizer.normalize('{"key": "value"}')
        assert result.format == "json"

    def test_detect_plain(self):
        result = self.normalizer.normalize("Just some plain text here.")
        assert result.format == "plain"

    def test_detect_code(self):
        result = self.normalizer.normalize("import os\n\ndef main():\n    pass")
        assert result.format == "code"

    def test_original_preserved(self):
        original = "﻿Hello\r\nworld"
        result = self.normalizer.normalize(original)
        assert result.original == original

    def test_frontmatter_extraction(self):
        text = "---\ntitle: Test\nauthor: User\n---\n\n# Content"
        result = self.normalizer.normalize(text)
        assert result.metadata.get("title") == "Test"

    def test_trailing_newline(self):
        result = self.normalizer.normalize("Hello")
        assert result.text.endswith("\n")

    def test_empty_input(self):
        result = self.normalizer.normalize("")
        assert result.format == "plain"
