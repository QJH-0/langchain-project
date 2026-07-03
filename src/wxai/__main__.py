"""应用启动入口"""

import uvicorn

from wxai.core.config import settings

if __name__ == "__main__":
    uvicorn.run(
        "wxai.core.app:app",
        host=settings.host,
        port=settings.port,
        workers=settings.workers,
        reload=settings.app_debug,
        log_level=settings.log_level.lower(),
    )
