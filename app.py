import asyncio
import os
import traceback
import yaml
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from services.extractor import extract_audio
from services.transcriber import transcribe_audio
from services.processor import stream_ai_response
import uvicorn
from services.obsidian_writer import save_transcript as obsidian_save_transcript
from services.obsidian_writer import append_ai_result as obsidian_append_ai_result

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


class ExtractRequest(BaseModel):
    url: str
    siliconflow_api_key: str = ""


@app.post("/api/extract")
async def extract(request: ExtractRequest):
    if not request.siliconflow_api_key:
        api_key = os.getenv("SILICONFLOW_API_KEY", "")
    else:
        api_key = request.siliconflow_api_key

    if not api_key:
        raise HTTPException(
            status_code=400,
            detail="SiliconFlow api_key is required. Set it in Settings or .env file."
        )

    audio_path = None
    try:
        audio_path = await extract_audio(request.url)
        transcript = transcribe_audio(audio_path, api_key=api_key)
        return {"transcript": transcript}
    except Exception as e:
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if audio_path and os.path.exists(audio_path):
            os.unlink(audio_path)
            parent = os.path.dirname(audio_path)
            try:
                os.rmdir(parent)
            except OSError:
                pass


class ObsidianSaveRequest(BaseModel):
    video_url: str
    transcript: str = ""
    ai_result: str = ""
    action: str = ""
    model_name: str = ""


class ProcessRequest(BaseModel):
    model_id: str
    transcript: str
    action: str = "summarize"
    custom_prompt: str = ""
    api_keys: dict = {}


@app.post("/api/process")
async def process(request: ProcessRequest):
    def generate():
        try:
            for chunk in stream_ai_response(
                model_id=request.model_id,
                transcript=request.transcript,
                action=request.action,
                custom_prompt=request.custom_prompt,
                api_keys=request.api_keys,
            ):
                yield f"data: {chunk}\n\n"
        except Exception as e:
            yield f"data: [ERROR] {str(e)}\n\n"
        yield "data: [DONE]\n\n"

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/")
async def root():
    return FileResponse("static/index.html")


@app.post("/api/obsidian/save")
async def obsidian_save(request: ObsidianSaveRequest):
    config = load_config()
    vault_path = config.get("obsidian", {}).get("vault_path", "").strip()
    if not vault_path:
        raise HTTPException(
            status_code=500,
            detail="Obsidian vault_path 未配置，请在 config.yaml 中设置 obsidian.vault_path",
        )
    try:
        if request.ai_result:
            obsidian_append_ai_result(
                vault_path, request.video_url, request.ai_result,
                request.action, request.model_name,
            )
        else:
            obsidian_save_transcript(vault_path, request.video_url, request.transcript)
        return {"ok": True}
    except (FileNotFoundError, PermissionError) as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    uvicorn.run("app:app", host="0.0.0.0", port=8000, reload=True)
