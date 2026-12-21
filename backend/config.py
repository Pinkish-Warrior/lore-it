from dotenv import load_dotenv
from pydantic_settings import BaseSettings, SettingsConfigDict

# override=True: this app's own .env must win over any inherited shell
# variable of the same name (e.g. a shell-level ANTHROPIC_API_KEY used for
# something else, like Claude Code's own auth) — process-local only, does
# not touch the actual shell environment or any other process.
load_dotenv(override=True)


class Settings(BaseSettings):
    anthropic_api_key: str
    chroma_path: str = "./chroma_data"
    chroma_collection: str = "lore-kb-windows"
    allowed_origins: str = "http://localhost:3000"
    port: int = 8000
    # Caps on the Claude-backed endpoints; see api/rate_limit.py
    rate_limit_per_ip: int = 20  # per hour, per client IP
    rate_limit_global_per_day: int = 300  # per day, everyone combined

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    model_config = SettingsConfigDict(env_file=".env")


settings = Settings()
