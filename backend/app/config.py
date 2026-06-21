import os
from datetime import timedelta
from pathlib import Path
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Server Configuration
    HOST: str = "0.0.0.0"
    PORT: int = 30736

    # File Upload Configuration
    MAX_FILE_SIZE: int = 500 * 1024 * 1024  # 500MB
    ALLOWED_EXTENSIONS: set = {".nii.gz", ".mha"}

    # Directory Configuration
    BASE_DIR: Path = Path(__file__).parent.parent
    UPLOAD_DIR: Path = BASE_DIR / "data" / "uploads"
    OUTPUT_DIR: Path = BASE_DIR / "data" / "outputs"
    TEMP_DIR: Path = BASE_DIR / "data" / "temp"

    # Model Configuration
    MODEL_DIR: Path = Path("/data/zhujie/nnUNetFrame/nnUNet_results/Dataset119_ToothFairy2_All/nnUNetTrainer_onlyMirror01_1500ep__nnUNetResEncUNetLPlans_torchres__3d_fullres_torchres_ps160x320x320_bs2")
    MODEL_FOLDS: list = [0, 1]

    # CORS Configuration
    CORS_ORIGINS: list = ["*"]
    CORS_ALLOW_CREDENTIALS: bool = True
    CORS_ALLOW_METHODS: list = ["*"]
    CORS_ALLOW_HEADERS: list = ["*"]

    # Task Configuration
    TASK_CLEANUP_INTERVAL: int = 3600  # 1 hour
    TASK_MAX_AGE: int = 86400  # 24 hours

    # Logging
    LOG_LEVEL: str = "INFO"

    # DeepSeek AI Chat
    DEEPSEEK_API_KEY: str = "sk-6bcc3126666d4a71852d4e42159a6de7"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # Database Configuration
    DB_URL: str = "mysql+aiomysql://root:root@127.0.0.1:3306/niiview?charset=utf8"

    # JWT Configuration
    JWT_SECRET_KEY: str = "niiview-jwt-secret-key-2024"
    JWT_ACCESS_TOKEN_EXPIRES: timedelta = timedelta(days=15)
    JWT_REFRESH_TOKEN_EXPIRES: timedelta = timedelta(days=30)

    # Email Configuration
    MAIL_USERNAME: str = "2943832365@qq.com"
    MAIL_PASSWORD: str = "doopfpinvugjdghf"
    MAIL_FROM: str = "2943832365@qq.com"
    MAIL_PORT: int = 587
    MAIL_SERVER: str = "smtp.qq.com"
    MAIL_FROM_NAME: str = "NiiView"
    MAIL_STARTTLS: bool = True
    MAIL_SSL_TLS: bool = False

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()

# Ensure directories exist
settings.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
settings.TEMP_DIR.mkdir(parents=True, exist_ok=True)
