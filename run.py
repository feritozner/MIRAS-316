import os
import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host=os.getenv("WAF_HOST", "127.0.0.1"),
        port=int(os.getenv("WAF_PORT", "80")),
        log_level="info",
        access_log=os.getenv("WAF_ACCESS_LOG", "0") == "1",
        backlog=4096,
    )
