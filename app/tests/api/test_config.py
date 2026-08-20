from api.config import api


def test_api_config_module_exposes_api() -> None:
    assert api.title is not None
    assert api.version is not None
    assert api.description is not None
