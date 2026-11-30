from fastapi import FastAPI

app = FastAPI(
    title="منصة الألعاب العربية",
    description="واجهات الخادم لمنصة الألعاب العربية",
    version="0.1.0",
)


@app.get("/health", tags=["الصحة"])
async def health_check() -> dict[str, str]:
    """Return a lightweight health status without exposing secrets."""
    return {"status": "ok", "service": "arabic-games-platform"}
