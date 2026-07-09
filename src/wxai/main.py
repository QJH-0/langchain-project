"""应用启动入口"""

import uvicorn
from wxai.core.app import app

if __name__ == "__main__":
    from wxai.core.config import settings
    uvicorn.run(
        "wxai.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.DEBUG,
        log_level="info"
    )
