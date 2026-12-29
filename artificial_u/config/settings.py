"""
Centralized configuration management for ArtificialU.

Uses Pydantic's BaseSettings for robust environment variable handling with validation.
"""

import logging
import os
import sys
from enum import Enum
from functools import lru_cache
from typing import List, Optional

from dotenv import load_dotenv
from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

from artificial_u.config.defaults import (
    DEFAULT_ALIBABA_TTS_REGION,
    DEFAULT_DB_MAX_OVERFLOW,
    DEFAULT_DB_POOL_PRE_PING,
    DEFAULT_DB_POOL_RECYCLE,
    DEFAULT_DB_POOL_SIZE,
    DEFAULT_DB_POOL_TIMEOUT,
    DEFAULT_DB_URL,
    DEFAULT_LECTURE_IMAGE_INTERVAL_SEC,
    DEFAULT_LECTURE_WORD_COUNT,
    DEFAULT_LOG_LEVEL,
    DEFAULT_QWEN_TTS_MODEL,
    DEFAULT_STORAGE_AUDIO_BUCKET,
    DEFAULT_STORAGE_CONTENT_LOGS_BUCKET,
    DEFAULT_STORAGE_ENDPOINT_URL,
    DEFAULT_STORAGE_EXPORTS_BUCKET,
    DEFAULT_STORAGE_IMAGES_BUCKET,
    DEFAULT_STORAGE_LECTURES_BUCKET,
    DEFAULT_STORAGE_PUBLIC_URL,
    DEFAULT_STORAGE_REGION,
    DEFAULT_STORAGE_TYPE,
    DEFAULT_TTS_BACKEND,
    DEFAULT_XAI_BASE_URL,
    DEFAULT_XAI_TTS_BASE_URL,
    DEFAULT_XAI_TTS_LANGUAGE,
)


class Environment(str, Enum):
    """Application environment types"""

    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class Settings(BaseSettings):
    """
    Unified configuration settings for ArtificialU.
    Handles environment variables, defaults, validation, and utility functions.
    """

    # Environment identification
    environment: Environment = Environment.DEVELOPMENT
    testing: bool = Field(default=False, description="Flag indicating whether app is in test mode")

    # CORS settings
    cors_origins: List[str] = Field(
        default=[
            "http://localhost:5173",
            "http://localhost:5174",
            "https://artificial-u.com",
            "https://*.artificial-u.com",
            "https://aliencyborg.share.zrok.io",
        ]
    )

    # Public URLs (used for OG tags, canonical links, redirects)
    # These should be set in production so share/unfurl pages generate stable absolute URLs.
    PUBLIC_WEB_URL: str = "https://artificial-u.com"
    PUBLIC_OG_DEFAULT_IMAGE_URL: Optional[str] = None

    # Database settings
    DATABASE_URL: str = DEFAULT_DB_URL

    # Database connection pool settings
    # These control SQLAlchemy's QueuePool behavior
    DB_POOL_SIZE: int = DEFAULT_DB_POOL_SIZE
    DB_MAX_OVERFLOW: int = DEFAULT_DB_MAX_OVERFLOW
    DB_POOL_TIMEOUT: int = DEFAULT_DB_POOL_TIMEOUT
    DB_POOL_RECYCLE: int = DEFAULT_DB_POOL_RECYCLE
    DB_POOL_PRE_PING: bool = DEFAULT_DB_POOL_PRE_PING

    # Logging settings
    LOG_LEVEL: str = DEFAULT_LOG_LEVEL

    # API Keys
    ALIBABA_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    ELEVENLABS_API_KEY: Optional[str] = None
    # Optional second ElevenLabs account, used while the primary's quota is exhausted
    ELEVENLABS_API_KEY_ALT: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    OPENAI_API_KEY: Optional[str] = None
    XAI_API_KEY: Optional[str] = None
    # xAI chat (content generation) API base URL; OpenAI-compatible
    XAI_BASE_URL: str = DEFAULT_XAI_BASE_URL

    # Auth0 (API resource protection)
    AUTH0_DOMAIN: Optional[str] = None
    AUTH0_AUDIENCE: Optional[str] = None
    AUTH0_ALG: str = "RS256"

    # Storage settings for S3/MinIO
    STORAGE_TYPE: str = DEFAULT_STORAGE_TYPE  # "minio" or "s3"
    STORAGE_ENDPOINT_URL: str = DEFAULT_STORAGE_ENDPOINT_URL
    STORAGE_PUBLIC_URL: str = DEFAULT_STORAGE_PUBLIC_URL
    STORAGE_ACCESS_KEY: Optional[str] = (
        None  # Set explicitly for MinIO; uses IAM role if None in S3
    )
    STORAGE_SECRET_KEY: Optional[str] = (
        None  # Set explicitly for MinIO; uses IAM role if None in S3
    )
    STORAGE_REGION: str = DEFAULT_STORAGE_REGION
    STORAGE_AUDIO_BUCKET: str = DEFAULT_STORAGE_AUDIO_BUCKET
    STORAGE_LECTURES_BUCKET: str = DEFAULT_STORAGE_LECTURES_BUCKET
    STORAGE_IMAGES_BUCKET: str = DEFAULT_STORAGE_IMAGES_BUCKET
    STORAGE_EXPORTS_BUCKET: str = DEFAULT_STORAGE_EXPORTS_BUCKET
    STORAGE_CONTENT_LOGS_BUCKET: str = DEFAULT_STORAGE_CONTENT_LOGS_BUCKET

    # Course generation model
    COURSE_GENERATION_MODEL: str = "gemini-4-hydrogen"
    # Department generation model
    DEPARTMENT_GENERATION_MODEL: str = "gpt-6-luna"
    # Lecture generation model
    LECTURE_GENERATION_MODEL: str = "claude-sonnet-5-5"
    # Lecture summary generation model
    LECTURE_SUMMARY_MODEL: str = "gpt-6-luna"
    # Professor generation model
    PROFESSOR_GENERATION_MODEL: str = "gpt-6-luna"
    # Topics generation model
    TOPICS_GENERATION_MODEL: str = "gemini-4-hydrogen"
    # Course tags generation model
    TAGS_GENERATION_MODEL: str = "gpt-6-luna"
    # Image generation model
    IMAGE_GENERATION_MODEL: str = "gemini-nano-banana-2.1"
    # Lecture generation defaults
    LECTURE_WORD_COUNT: int = DEFAULT_LECTURE_WORD_COUNT
    LECTURE_IMAGE_INTERVAL_SEC: int = DEFAULT_LECTURE_IMAGE_INTERVAL_SEC

    # Text-to-speech settings
    tts_backend: str = DEFAULT_TTS_BACKEND  # "elevenlabs", "mistral", "xai", or "qwen"
    # ElevenLabs voice model. Example values: "eleven_v4", "eleven_flash_v2_5",
    # "eleven_multilingual_v2"
    TTS_VOICE_MODEL: str = "eleven_v4"
    # Mistral TTS model
    TTS_MISTRAL_MODEL: str = "voxtral-mini-tts-3-1"
    # Max characters per Voxtral request. Voxtral 3.x softens over the course of a
    # request, so shorter chunks mean a smaller jump in loudness at each seam.
    TTS_MISTRAL_CHUNK_SIZE: int = 800
    # Voxtral delivery intensity (>= 1.0); unset leaves it to Mistral
    TTS_MISTRAL_EXPRESSIVENESS: Optional[float] = None
    # Mistral API key (optional, required only if tts_backend="mistral")
    MISTRAL_API_KEY: Optional[str] = None
    # xAI (Grok) TTS settings (used only if tts_backend="xai")
    XAI_TTS_BASE_URL: str = DEFAULT_XAI_TTS_BASE_URL
    # xAI output language: a BCP-47 code or "auto" (detect from the text)
    XAI_TTS_LANGUAGE: str = DEFAULT_XAI_TTS_LANGUAGE
    # Qwen (Alibaba Model Studio) TTS settings (used only if tts_backend="qwen")
    TTS_QWEN_MODEL: str = DEFAULT_QWEN_TTS_MODEL
    # Endpoint is https://{workspace}.{region}.maas.aliyuncs.com; the region must match
    # the one the ALIBABA_API_KEY was created in
    ALIBABA_WORKSPACE_ID: Optional[str] = None
    ALIBABA_TTS_REGION: str = DEFAULT_ALIBABA_TTS_REGION

    # Coin costs for generation operations (can be tuned via environment variables)
    COIN_COST_COURSE_GENERATION: int = 1
    COIN_COST_LECTURE_GENERATION: int = 5
    COIN_COST_LECTURE_AUDIO: int = 10
    COIN_COST_LECTURE_SUMMARY: int = 0
    COIN_COST_TOPIC_GENERATION: int = 3
    COIN_COST_PROFESSOR_GENERATION: int = 0
    COIN_COST_PROFESSOR_IMAGE: int = 2
    COIN_COST_COURSE_IMAGE: int = 2
    COIN_COST_DEPARTMENT_GENERATION: int = 0

    # Threads FastAPI may use for sync (`def`) route handlers and dependencies. Kept below
    # the connection pool (DB_POOL_SIZE + DB_MAX_OVERFLOW) minus WORKER_MAX_CONCURRENCY so
    # request threads and background jobs never wait on each other for a connection.
    API_THREADPOOL_SIZE: int = 12

    # Async worker and rate limiting
    WORKER_POLL_IDLE_SEC: float = 0.75
    WORKER_VISIBILITY_TIMEOUT_SEC: int = 2100
    WORKER_MAX_CONCURRENCY: int = 3
    OUTBOUND_RPS: int = 1

    # Worker timeouts (configurable)
    # Max time allowed for a single job execution inside the worker
    JOB_EXECUTION_TIMEOUT_SEC: int = 1800  # 30 minutes

    # SSE (Server-Sent Events) tuning
    SSE_KEEPALIVE_INTERVAL_SEC: float = 1.0
    SSE_PING_INTERVAL_SEC: int = 5

    # Configure Pydantic to use .env files
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    @model_validator(mode="after")
    def setup_environment(self) -> "Settings":
        """Set up environment-specific configurations"""
        # Detect test environment
        if self.is_test_environment():
            self.environment = Environment.TESTING
            self.testing = True
        elif os.environ.get("ENV") == "production":
            self.environment = Environment.PRODUCTION

        return self

    def is_test_environment(self) -> bool:
        """Check if running in a test environment"""
        return _running_tests()

        # Note: Content logs are now stored in S3/MinIO buckets, not local files

    def setup_logging(self) -> logging.Logger:
        """Set up logging based on configuration"""
        numeric_level = getattr(logging, self.LOG_LEVEL.upper(), logging.INFO)
        logging.basicConfig(
            level=numeric_level,
            format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
        )
        return logging.getLogger("artificial_u")

    def log_configuration(self) -> None:
        """Log the current configuration"""
        logger = logging.getLogger("artificial_u")
        logger.info(f"Environment: {self.environment}")
        database_url = make_url(self.DATABASE_URL).render_as_string(hide_password=True)
        logger.info(f"Using database: {database_url}")
        logger.info(f"TTS backend: {self.tts_backend}")
        logger.info(f"Storage type: {self.STORAGE_TYPE}")
        if self.STORAGE_TYPE == "minio":
            logger.info(f"Storage endpoint: {self.STORAGE_ENDPOINT_URL}")
            logger.info(f"Storage public URL: {self.STORAGE_PUBLIC_URL}")


def _running_tests() -> bool:
    """True under pytest or when TESTING=true is set explicitly."""
    return os.environ.get("TESTING") == "true" or "pytest" in sys.modules


@lru_cache
def get_settings() -> Settings:
    """
    Create settings instance with environment-appropriate configuration.
    Uses caching for efficiency.
    """
    # Determine which .env file to load based on environment
    env_file = ".env"

    # Tests use .env.test, and its values win over anything already in the environment
    if _running_tests():
        if os.path.exists(".env.test"):
            env_file = ".env.test"
            load_dotenv(env_file, override=True)
        os.environ["TESTING"] = "true"

    # Check for explicit environment override
    explicit_env = os.environ.get("ENV_FILE")
    if explicit_env and os.path.exists(explicit_env):
        env_file = explicit_env

    # Create settings with the appropriate env file
    settings = Settings(_env_file=env_file)

    # Initialize logging
    settings.setup_logging()

    # Log configuration details if not in test mode (to avoid cluttering test output)
    if not settings.testing:
        settings.log_configuration()

    return settings
