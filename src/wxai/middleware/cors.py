"""CORS 中间件"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from wxai.core.config import settings


def setup_cors(app: FastAPI) -> None:
    """配置 CORS 中间件"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=settings.cors_allow_credentials,
        allow_methods=settings.cors_allow_methods,
        allow_headers=settings.cors_allow_headers,
    )
