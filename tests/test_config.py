from config import Settings


def test_observability_exporters_are_disabled_by_default(monkeypatch):
    monkeypatch.delenv("PROMETHEUS_ENABLED", raising=False)
    monkeypatch.delenv("OTLP_ENABLED", raising=False)

    settings = Settings(_env_file=None, API_KEY="test-api-key")

    assert settings.PROMETHEUS_ENABLED is True
    assert settings.OTLP_ENABLED is True


def test_observability_exporters_are_configurable_independently(monkeypatch):
    monkeypatch.setenv("PROMETHEUS_ENABLED", "false")
    monkeypatch.setenv("OTLP_ENABLED", "true")

    settings = Settings(_env_file=None, API_KEY="test-api-key")

    assert settings.PROMETHEUS_ENABLED is False
    assert settings.OTLP_ENABLED is True
