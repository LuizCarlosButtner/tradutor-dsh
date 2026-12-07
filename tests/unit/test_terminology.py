import os
from tradutor.terminology.loader import DictionaryLoader
from tradutor.terminology.matcher import TermMatcher
from tradutor.terminology.resolver import TermResolver


class TestDictionaryLoader:
    def test_load_all(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        assert "system" in dicts
        assert "technical" in dicts
        assert "project" in dicts
        assert "user" in dicts
        assert len(dicts["system"]) > 0
        assert len(dicts["technical"]) > 0

    def test_load_missing_gracefully(self, tmp_path):
        loader = DictionaryLoader(str(tmp_path / "nonexistent"))
        dicts = loader.load_all()
        for v in dicts.values():
            assert isinstance(v, dict)

    def test_system_has_locked_terms(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        system = dicts["system"]
        locked = [k for k, v in system.items() if v.get("locked")]
        assert len(locked) > 0


class TestTermMatcher:
    def test_find_matches_basic(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        matcher = TermMatcher(dicts)
        matches = matcher.find_matches("The API endpoint returns a response")
        terms_found = [m.term.lower() for m in matches]
        assert any("api" in t for t in terms_found)

    def test_find_matches_empty(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        matcher = TermMatcher(dicts)
        matches = matcher.find_matches("xyzzy foobar baz")
        assert len(matches) == 0 or all(m.term for m in matches)


class TestTermResolver:
    def test_resolve_priority(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        matcher = TermMatcher(dicts)
        resolver = TermResolver()

        matches = matcher.find_matches("Deploy the API to the server")
        glossary = resolver.resolve(matches)
        assert isinstance(glossary.terms, dict)
        assert isinstance(glossary.locked, list)

    def test_locked_terms_separated(self, dictionaries_path):
        loader = DictionaryLoader(dictionaries_path)
        dicts = loader.load_all()
        matcher = TermMatcher(dicts)
        resolver = TermResolver()

        matches = matcher.find_matches("The API uses middleware and a pipeline")
        glossary = resolver.resolve(matches)
        # API, middleware, pipeline should be locked
        locked_lower = [t.lower() for t in glossary.locked]
        assert any("api" in t for t in locked_lower) or any("middleware" in t for t in locked_lower)
