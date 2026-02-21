import os
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn

load_dotenv()

app = FastAPI(title="抖音视频文案助手")

app.mount("/static", StaticFiles(directory="static"), name="static")


def load_config() -> dict:
    with open("config.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@app.get("/api/models")
async def get_models():
    config = load_config()
    return [
        {
            "id": m["id"],
            "name": m["name"],
            "provider": m["provider"],
        }
        for m in config["models"]
    ]


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
