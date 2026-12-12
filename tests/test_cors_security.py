import pytest

from core.config import parse_allowed_origins


def test_empty_cors_configuration_disables_cross_origin_access():
    assert parse_allowed_origins(None) == []
    assert parse_allowed_origins("") == []


def test_parses_explicit_https_origins_and_deduplicates():
    assert parse_allowed_origins(
        "https://tnmaa.example, https://preview.tnmaa.example, https://tnmaa.example/"
    ) == [
        "https://tnmaa.example",
        "https://preview.tnmaa.example",
    ]


@pytest.mark.parametrize("value", [
    "*",
    "https://example.com/path",
    "https://user:password@example.com",
    "ftp://example.com",
    "http://example.com",
    "null",
])
def test_rejects_wildcard_paths_credentials_and_insecure_origins(value):
    with pytest.raises(ValueError):
        parse_allowed_origins(value)


def test_allows_http_only_for_local_development():
    assert parse_allowed_origins("http://localhost:3000,http://127.0.0.1:5173") == [
        "http://localhost:3000",
        "http://127.0.0.1:5173",
    ]
