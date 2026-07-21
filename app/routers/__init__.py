from .auth import router as auth_router
from .broadcasting import router as broadcasting_router
from .chat import router as chat_router
from .forms import router as forms_router
from .health import router as health_router
from .settings import router as settings_router
from .shop import router as shop_router
from .uploads import router as uploads_router

__all__ = [
    "auth_router",
    "broadcasting_router",
    "chat_router",
    "forms_router",
    "health_router",
    "shop_router",
    "settings_router",
    "uploads_router",
]
