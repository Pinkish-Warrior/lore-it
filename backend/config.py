from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    anthropic_api_key: str
    chroma_path: str = "./chroma_data"
    chroma_collection: str = "lore-kb-windows"
    allowed_origins: str = "http://localhost:3000"
    port: int = 8000

    @property
    def allowed_origins_list(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins.split(",")]

    class Config:
        env_file = ".env"


settings = Settings()
