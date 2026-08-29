from app.config import Environment, LogLevel, Settings


def test_defaults_use_real_x_api_without_hardcoded_credentials() -> None:
    settings = Settings(_env_file=None)

    assert settings.mock_x_api is False
    assert settings.x_bearer_token is None
    assert settings.openai_api_key is None
    assert settings.x_api_base_url == "https://api.x.com/2"
    assert settings.environment is Environment.LOCAL
    assert settings.log_level is LogLevel.INFO


def test_cors_origins_are_split_and_trimmed() -> None:
    settings = Settings(_env_file=None, cors_origins="http://localhost:5173, http://127.0.0.1:5173")

    assert settings.allowed_origins == ["http://localhost:5173", "http://127.0.0.1:5173"]


def test_model_name_comes_from_configuration() -> None:
    settings = Settings(_env_file=None, openai_model="some-other-model")

    assert settings.openai_model == "some-other-model"
