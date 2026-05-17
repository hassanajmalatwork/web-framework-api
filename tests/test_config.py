from app.config import Settings


def test_resolved_database_url_builds_mysql_dsn():
    settings = Settings(
        mysql_host="db",
        mysql_port=3306,
        mysql_user="u",
        mysql_password="p",
        mysql_database="d",
    )
    url = settings.resolved_database_url()
    assert url.startswith("mysql+pymysql://u:p@db:3306/d")
    assert "charset=utf8mb4" in url


def test_database_url_override_wins():
    settings = Settings(database_url="sqlite:///./override.db")
    assert settings.resolved_database_url() == "sqlite:///./override.db"
