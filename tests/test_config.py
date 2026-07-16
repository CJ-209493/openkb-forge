from kbforge.config import load_config, resolve_api_key


def test_config_expands_environment(tmp_path, monkeypatch):
    monkeypatch.setenv("TEST_MODEL", "example/model")
    monkeypatch.setenv("TEST_KEY", "secret")
    path = tmp_path / "config.yaml"
    path.write_text(
        """data_dir: ./runtime
provider:
  model: ${TEST_MODEL}
  api_key_env: TEST_KEY
pipeline:
  language: zh
""",
        encoding="utf-8",
    )
    config = load_config(path)
    assert config.provider.model == "example/model"
    assert config.pipeline.language == "zh"
    assert resolve_api_key(config.provider) == "secret"


def test_inline_api_key_is_supported_but_masked(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("provider:\n  model: demo\n  api_key: direct-secret\n", encoding="utf-8")
    provider = load_config(path).provider
    assert resolve_api_key(provider) == "direct-secret"
    assert provider.public_dict()["api_key"] == "***"

