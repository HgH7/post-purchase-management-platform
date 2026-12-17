import pytest

from app.db.url import normalize_database_url


@pytest.mark.parametrize(
    ("url", "expected"),
    [
        (
            "postgres://user:password@host:5432/database",
            "postgresql+psycopg://user:password@host:5432/database",
        ),
        (
            "postgresql://user:password@host:5432/database",
            "postgresql+psycopg://user:password@host:5432/database",
        ),
        (
            "postgresql+psycopg://user:password@host:5432/database",
            "postgresql+psycopg://user:password@host:5432/database",
        ),
        ("sqlite:///test.db", "sqlite:///test.db"),
    ],
)
def test_normalize_database_url_uses_psycopg_for_postgres(url, expected):
    assert normalize_database_url(url) == expected
