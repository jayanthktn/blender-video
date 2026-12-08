# Blender setup (tested baseline)

## Supported matrix (MVP)

| Component | Version |
|-----------|---------|
| Host Python | 3.11.x (Poetry) |
| Blender | **4.2 LTS** (documented baseline); **5.3** verified on Windows dev machines |
| OS | Windows 10/11 primary |

Blender bundled Python is separate from the host; communication is files + subprocess only.

## Install

Download Blender 4.2 LTS from https://www.blender.org/download/

## Configuration

`.env` (copy from `.env.example`):

```dotenv
STORYSCENE_BLENDER_EXE=C:/Program Files/Blender Foundation/Blender 4.2/blender.exe
STORYSCENE_OLLAMA_URL=http://localhost:11434
STORYSCENE_OLLAMA_MODEL=qwen2.5:latest
STORYSCENE_DEFAULT_RENDER_ENGINE=BLENDER_EEVEE_NEXT
STORYSCENE_DEFAULT_RESOLUTION_X=1280
STORYSCENE_DEFAULT_RESOLUTION_Y=720
STORYSCENE_DEFAULT_FPS=24
```

Use forward slashes or quoted paths on Windows. Do not hard-code machine paths in source.

## Verification

```bash
poetry run storyscene doctor
```

Checks: Python version, Blender executable, background `--version`, writable `output/`, optional Ollama reachability.

### Local integration tests (animation + video)

```bash
poetry run pytest tests -m blender -q
```

Requires `STORYSCENE_BLENDER_EXE` in `.env`.

### Video (Blender 5.3+)

Blender 5.3 may not expose FFMPEG as an image format. `storyscene render` falls back to a PNG frame sequence and assembles `preview.mp4` using FFmpeg from your PATH or the bundled `imageio-ffmpeg` wheel (installed with Poetry).

## GPU notes (AMD RX 6500 XT)

Prefer Eevee for previews; test `HIP`/`Vulkan` per Blender release notes. CPU fallback is always valid for MVP scenes.