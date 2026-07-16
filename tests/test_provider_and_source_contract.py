from kbforge.config import load_config
from kbforge.models import ProviderConfig
from kbforge.providers.openai_compatible import OpenAICompatibleProvider
from kbforge.sources import extract_source_metadata


def test_openai_compatible_prefixes_local_model_names():
    provider = OpenAICompatibleProvider(ProviderConfig(model="vendor/local-model"))
    assert provider.openkb_model() == "openai/vendor/local-model"


def test_known_litellm_prefix_is_preserved():
    provider = OpenAICompatibleProvider(ProviderConfig(model="openai/example-model"))
    assert provider.openkb_model() == "openai/example-model"


def test_unlabeled_body_link_is_not_treated_as_original_source():
    label, url = extract_source_metadata(
        "# Guide\n\nSee [an unrelated help page](https://example.com/help).\n"
    )
    assert (label, url) == ("source", "")


def test_explicit_plain_source_url_is_supported():
    label, url = extract_source_metadata(
        "# Guide\n\nOriginal URL: https://example.com/original\n"
    )
    assert label == "Original source"
    assert url == "https://example.com/original"


def test_text_response_format_is_configurable(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text("provider:\n  model: demo\n  response_format: text\n", encoding="utf-8")
    assert load_config(path).provider.response_format == "text"
