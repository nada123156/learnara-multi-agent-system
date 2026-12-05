from fastapi import FastAPI

from app.api.v1 import api_router

app = FastAPI(title="Learnara API")
app.include_router(api_router)


@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}
