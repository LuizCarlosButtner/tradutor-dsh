from tradutor.memory.translation_memory import TranslationMemory


class TestTranslationMemory:
    def test_store_and_lookup(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        tm.store("Hello world", "Olá mundo", "en", "pt-BR")
        matches = tm.lookup("Hello world", "en", "pt-BR")
        assert len(matches) == 1
        assert matches[0].translation == "Olá mundo"
        assert matches[0].similarity == 1.0

    def test_fuzzy_lookup(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        tm.store("The deployment pipeline failed", "O pipeline de implantação falhou", "en", "pt-BR")
        matches = tm.lookup("The deployment pipeline has failed", "en", "pt-BR", threshold=0.8)
        assert len(matches) >= 1
        assert matches[0].similarity >= 0.8

    def test_no_match_below_threshold(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        tm.store("Hello world", "Olá mundo", "en", "pt-BR")
        matches = tm.lookup("Something completely different", "en", "pt-BR", threshold=0.8)
        assert len(matches) == 0

    def test_update_existing(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        tm.store("Hello", "Olá", "en", "pt-BR")
        tm.store("Hello", "Oi", "en", "pt-BR")
        matches = tm.lookup("Hello", "en", "pt-BR")
        assert len(matches) == 1
        assert matches[0].translation == "Oi"

    def test_size(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        assert tm.size("en", "pt-BR") == 0
        tm.store("Hello", "Olá", "en", "pt-BR")
        assert tm.size("en", "pt-BR") == 1

    def test_separate_lang_pairs(self, tmp_tm):
        tm = TranslationMemory(tmp_tm)
        tm.store("Hello", "Olá", "en", "pt-BR")
        tm.store("Hello", "Hola", "en", "es")
        assert tm.size("en", "pt-BR") == 1
        assert tm.size("en", "es") == 1
