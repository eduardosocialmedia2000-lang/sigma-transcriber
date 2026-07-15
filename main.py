import os
import uuid
import subprocess
import tempfile
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
import whisper

app = FastAPI()

model = None

def get_model():
    global model
    if model is None:
        model = whisper.load_model("base")
    return model

class TranscribeRequest(BaseModel):
    url: str

@app.post("/api/transcribe")
async def transcribe(req: TranscribeRequest):
    url = req.url.strip()
    if not url:
        raise HTTPException(400, "URL vazia")

    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = os.path.join(tmpdir, "audio.mp3")

        result = subprocess.run(
            [
                "yt-dlp",
                "--extract-audio",
                "--audio-format", "mp3",
                "--audio-quality", "0",
                "--no-playlist",
                "-o", audio_path,
                url,
            ],
            capture_output=True,
            text=True,
            timeout=120,
        )

        if result.returncode != 0:
            raise HTTPException(400, f"Erro ao baixar vídeo: {result.stderr[:300]}")

        # yt-dlp pode adicionar extensão, ajusta se necessário
        if not os.path.exists(audio_path):
            candidates = list(Path(tmpdir).glob("audio.*"))
            if not candidates:
                raise HTTPException(500, "Arquivo de áudio não encontrado após download")
            audio_path = str(candidates[0])

        m = get_model()
        transcription = m.transcribe(audio_path, language="pt", fp16=False)
        text = transcription.get("text", "").strip()

    return {"text": text}

app.mount("/", StaticFiles(directory="static", html=True), name="static")
