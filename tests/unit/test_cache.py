from tradutor.memory.cache import TranslationCache


class TestTranslationCache:
    def test_set_and_get(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        cache.set("abc123", "Hello", "Olá", "en", "pt-BR", "technical")
        result = cache.get("abc123")
        assert result == "Olá"

    def test_get_missing(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        result = cache.get("nonexistent")
        assert result is None

    def test_invalidate(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        cache.set("abc123", "Hello", "Olá", "en", "pt-BR")
        assert cache.invalidate("abc123")
        assert cache.get("abc123") is None

    def test_invalidate_missing(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        assert not cache.invalidate("nonexistent")

    def test_clear(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        cache.set("hash1", "A", "B", "en", "pt-BR")
        cache.set("hash2", "C", "D", "en", "pt-BR")
        count = cache.clear()
        assert count == 2
        assert cache.get("hash1") is None

    def test_hit_counter_increments(self, tmp_cache):
        cache = TranslationCache(tmp_cache)
        cache.set("abc123", "Hello", "Olá", "en", "pt-BR")
        cache.get("abc123")
        cache.get("abc123")
        # Read raw to check hits
        import json
        from pathlib import Path
        path = Path(tmp_cache) / "ab" / "abc123.json"
        data = json.loads(path.read_text())
        assert data["hits"] == 2
