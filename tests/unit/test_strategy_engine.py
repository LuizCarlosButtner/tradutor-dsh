from tradutor.core.strategy_engine import StrategyEngine
from tradutor.core.input_normalizer import InputNormalizer


class TestStrategyEngine:
    def setup_method(self):
        self.engine = StrategyEngine()
        self.normalizer = InputNormalizer()

    def test_markdown_gets_documentation_profile(self):
        normalized = self.normalizer.normalize("# Title\n\nSome text with [link](url)")
        assert self.engine.detect_profile(normalized) == "documentation"

    def test_json_gets_code_profile(self):
        normalized = self.normalizer.normalize('{"key": "value"}')
        assert self.engine.detect_profile(normalized) == "code"

    def test_python_code_gets_code_profile(self):
        normalized = self.normalizer.normalize("import os\n\ndef main():\n    pass")
        assert self.engine.detect_profile(normalized) == "code"

    def test_plain_text_gets_general_profile(self):
        normalized = self.normalizer.normalize("Just some plain text here.")
        assert self.engine.detect_profile(normalized) == "general"

    def test_technical_content_gets_technical_profile(self):
        normalized = self.normalizer.normalize(
            "Deploy the API to the server using Docker containers. "
            "Configure the Kubernetes cluster and set up CI/CD pipeline."
        )
        profile = self.engine.detect_profile(normalized)
        assert profile == "technical"

    def test_detect_strategy_matches_profile(self):
        normalized = self.normalizer.normalize("# Documentation\n\nSome docs")
        strategy = self.engine.detect_strategy(normalized)
        assert strategy == "documentation"
