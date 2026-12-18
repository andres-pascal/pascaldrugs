"""FastAPI API layer for the Query & Action Cube (Engine v3.1, 0% PHI)."""

from .router import router as cube_router

__all__ = ["cube_router"]
