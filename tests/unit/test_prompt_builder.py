from tradutor.core.prompt_builder import PromptBuilder


class TestPromptBuilder:
    def setup_method(self):
        self.builder = PromptBuilder()

    def test_basic_prompt(self):
        result = self.builder.build(
            text="Hello world",
            source_language="en",
            target_language="pt-BR",
        )
        assert "en" in result.system_prompt
        assert "pt-BR" in result.system_prompt
        assert result.user_prompt == "Hello world"

    def test_glossary_included(self):
        result = self.builder.build(
            text="Test",
            source_language="en",
            target_language="pt-BR",
            glossary={"deploy": "implantação", "API": "API"},
        )
        assert "deploy → implantação" in result.system_prompt
        assert "API → API" in result.system_prompt

    def test_locked_terms_included(self):
        result = self.builder.build(
            text="Test",
            source_language="en",
            target_language="pt-BR",
            locked_terms=["middleware", "harness"],
        )
        assert "middleware" in result.system_prompt
        assert "harness" in result.system_prompt
        assert "Do NOT translate" in result.system_prompt

    def test_strategy_changes_role(self):
        technical = self.builder.build(
            text="Test", source_language="en", target_language="pt-BR",
            strategy="technical",
        )
        marketing = self.builder.build(
            text="Test", source_language="en", target_language="pt-BR",
            strategy="marketing",
        )
        assert "technical" in technical.system_prompt.lower()
        assert "marketing" in marketing.system_prompt.lower()

    def test_token_protection_rule(self):
        result = self.builder.build(
            text="Test with ⟦TKN_001⟧",
            source_language="en",
            target_language="pt-BR",
        )
        assert "⟦TKN_XXX⟧" in result.system_prompt

    def test_context_included(self):
        result = self.builder.build(
            text="Test",
            source_language="en",
            target_language="pt-BR",
            context="This is about web development",
        )
        assert "web development" in result.system_prompt

    def test_additional_instructions(self):
        result = self.builder.build(
            text="Test",
            source_language="en",
            target_language="pt-BR",
            additional_instructions="Keep all brand names unchanged",
        )
        assert "brand names" in result.system_prompt
