from pydantic_settings import BaseSettings
from typing import Optional
import os


class Settings(BaseSettings):
    app_name: str = "SiteAudit Pro"
    app_version: str = "1.0.0"
    debug: bool = False

    database_url: str = "sqlite+aiosqlite:///./siteaudit.db"

    # Crawler
    crawler_max_pages: int = 500
    crawler_max_depth: int = 10
    crawler_timeout: int = 30
    crawler_concurrency: int = 10
    crawler_respect_robots: bool = True
    crawler_user_agent: str = "SiteAuditPro/1.0 (+https://siteauditpro.io)"

    # Playwright
    playwright_headless: bool = True
    playwright_timeout: int = 30000

    # API Keys (opcionais)
    anthropic_api_key: Optional[str] = None
    ahrefs_api_key: Optional[str] = None
    semrush_api_key: Optional[str] = None
    moz_access_id: Optional[str] = None
    moz_secret_key: Optional[str] = None
    dataforseo_login: Optional[str] = None
    dataforseo_password: Optional[str] = None

    # Lighthouse
    lighthouse_path: str = "lighthouse"
    chrome_path: Optional[str] = None

    # Export
    reports_dir: str = "./reports"
    max_report_age_days: int = 30

    # Redis (para filas)
    redis_url: str = "redis://localhost:6379/0"

    # CORS
    cors_origins: list[str] = ["http://localhost:3000", "http://localhost:5173"]

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

os.makedirs(settings.reports_dir, exist_ok=True)
