from tradutor.core.context_engine import ContextEngine


class TestContextEngine:
    def setup_method(self):
        self.engine = ContextEngine()

    def test_find_section_title(self):
        text = "# Introduction\n\nSome text here.\n\n## Details\n\nMore text."
        ctx = self.engine.build_context(text, "More text.", "markdown")
        assert ctx.section_title == "Details"

    def test_domain_detection_web(self):
        text = "The browser renders the DOM and applies CSS styles to the HTML elements."
        ctx = self.engine.build_context(text, text, "plain")
        assert "web" in ctx.domain_hints

    def test_domain_detection_devops(self):
        text = "Deploy the Docker container to the Kubernetes cluster via CI/CD pipeline."
        ctx = self.engine.build_context(text, text, "plain")
        assert "devops" in ctx.domain_hints

    def test_surrounding_text(self):
        text = "First paragraph.\n\nSecond paragraph.\n\nThird paragraph."
        ctx = self.engine.build_context(text, "Second paragraph.", "plain")
        assert ctx.surrounding

    def test_doc_type_preserved(self):
        ctx = self.engine.build_context("text", "text", "markdown")
        assert ctx.doc_type == "markdown"

    def test_no_domain_for_generic_text(self):
        ctx = self.engine.build_context("Hello world", "Hello world", "plain")
        assert len(ctx.domain_hints) == 0


class TestRepairEngine:
    def test_repair_restores_missing_token(self):
        from tradutor.core.validator import OutputValidator, ValidationResult, ValidationFailure
        from tradutor.core.repair_engine import RepairEngine

        validator = OutputValidator()
        repair = RepairEngine(validator)

        token_map = {"⟦TKN_001⟧": {"original": "https://example.com", "type": "url"}}
        validation = ValidationResult(
            passed=False,
            failures=[ValidationFailure(
                check="tokens",
                severity="error",
                message="Token missing",
                details={"marker": "⟦TKN_001⟧", "original": "https://example.com"},
            )],
            score=0.8,
        )

        result = repair.repair(
            translated="Visite https://example.com para mais informações.",
            original="Visit ⟦TKN_001⟧ for more info.",
            validation=validation,
            token_map=token_map,
            max_attempts=1,
        )
        assert "⟦TKN_001⟧" in result.text


class TestPostProcessor:
    def test_removes_model_artifacts(self):
        from tradutor.core.post_processor import PostProcessor
        pp = PostProcessor()
        result = pp.process("Here is the translation:\nOlá mundo")
        assert "Here is the translation" not in result
        assert "Olá mundo" in result

    def test_normalizes_whitespace(self):
        from tradutor.core.post_processor import PostProcessor
        pp = PostProcessor()
        result = pp.process("Hello    world")
        assert "    " not in result

    def test_restores_tokens(self):
        from tradutor.core.post_processor import PostProcessor
        from tradutor.core.token_protector import TokenProtector
        pp = PostProcessor(TokenProtector())
        token_map = {"⟦TKN_001⟧": {"original": "https://example.com", "type": "url"}}
        result = pp.process("Visite ⟦TKN_001⟧ aqui", token_map=token_map)
        assert "https://example.com" in result

    def test_ensures_trailing_newline(self):
        from tradutor.core.post_processor import PostProcessor
        pp = PostProcessor()
        result = pp.process("Hello")
        assert result.endswith("\n")
