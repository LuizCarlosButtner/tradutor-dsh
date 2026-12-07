from tradutor.core.language_detector import LanguageDetector


class TestLanguageDetector:
    def setup_method(self):
        self.detector = LanguageDetector()

    def test_detect_english(self):
        result = self.detector.detect("The application has been deployed successfully")
        assert result.source == "en"
        assert result.confidence > 0.3

    def test_detect_portuguese(self):
        result = self.detector.detect("A aplicação foi implantada com sucesso")
        assert result.source == "pt"
        assert result.confidence > 0.3

    def test_detect_spanish(self):
        result = self.detector.detect("La aplicación ha sido desplegada con éxito")
        assert result.source == "es"

    def test_default_target(self):
        result = self.detector.detect("Hello world")
        assert result.target == "pt-BR"

    def test_custom_target(self):
        result = self.detector.detect("Hello world", target="es")
        assert result.target == "es"

    def test_low_confidence_returns_auto(self):
        result = self.detector.detect("xyz 123 abc")
        assert result.source == "auto" or result.confidence < 0.5

    def test_empty_string(self):
        result = self.detector.detect("")
        assert result.source == "auto"
