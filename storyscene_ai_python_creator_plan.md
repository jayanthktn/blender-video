# StoryScene AI — Python Creator Plan

**Document type:** Technical implementation and project bootstrap plan  
**Project:** StoryScene AI  
**Architecture:** Local-first, command-line driven, Blender-native  
**Primary output:** Editable `.blend` scene files  
**Primary interface:** Markdown instructions + Python CLI + Blender application  
**Initial target:** Windows desktop, with paths and process execution designed to remain cross-platform

---

## 1. Product direction

StoryScene AI is a local Python project that turns scene instructions, character references and environment references into editable Blender projects.

The user should be able to:

1. Add photographs for `char_1`, `char_2`, and other characters.
2. Describe a scene in a Markdown file.
3. Run one Python command.
4. Let an AI planner convert the description into a validated scene specification.
5. Let deterministic Python/Blender code build or update the scene.
6. Open the generated `.blend` file in the Blender desktop application.
7. Inspect and manually modify the scene.
8. Write refinement instructions and regenerate a new version.
9. Keep previous versions so approved work is never lost.

**The project is not a web application.** Do not create React, FastAPI, REST APIs, a database server, authentication, Docker, Kubernetes, or a background web service.

The Python CLI is the orchestrator. Blender is the scene editor and rendering engine. AI is an optional planning assistant, not the code execution engine.

### Core design principle

- **AI = director:** interprets the user's creative instructions and produces structured scene data.
- **Python = builder:** validates the plan and performs known, deterministic operations.
- **Blender = editor and renderer:** stores editable objects, rigs, materials, animation, cameras and scenes.
- **User = final authority:** reviews the `.blend` file and approves or requests changes.

---

## 2. Scope and non-goals

### In scope

- Local Python project managed with Poetry.
- CLI commands for project setup, character registration, scene generation, refinement, validation and rendering.
- Markdown as the human-readable scene brief.
- JSON as the machine-readable scene manifest.
- Blender Python (`bpy`) scripts executed by the Blender executable.
- Reusable character and environment assets.
- 3D scene generation first.
- 2D motion-comic / layered illustration mode after the 3D foundation.
- Local AI through Ollama, with optional cloud-provider adapters.
- Versioned `.blend` files, preview images, logs and generated scripts.
- Scene updates based on stable object identifiers.

### Explicitly out of scope for the first release

- Web UI or desktop GUI.
- FastAPI or any HTTP server.
- Cloud rendering.
- Automatic perfect 3D reconstruction of a person from one photograph.
- Fully autonomous, arbitrary movie-quality human motion.
- Training custom AI models.
- Automatic generation of all assets without user review.
- Multi-user collaboration.

---

## 3. User workflow

### 3.1 One-time project setup

```text
storyscene-ai/
  characters/
    references/
      char_001/
        front.jpg
        side.jpg
    models/
    metadata/
  environments/
  projects/
  output/
```

Register a character using a CLI command. The initial implementation may register photographs and metadata before a 3D model exists. A model can be added later after it has been created, rigged and approved.

### 3.2 Describe a scene

Example `projects/episode_001/scenes/scene_001.md`:

```markdown
# Scene: Unexpected Meeting

## Format
3D

## Duration
20 seconds

## Environment
A mysterious forest at night. A wooden bridge crosses a small river.
Moonlight comes through the trees. Light fog is visible in the distance.

## References
- ../../../../environments/references/forest_night.png

## Characters
- char_001: starts on the left side of the bridge.
- char_002: waits on the right side.
- char_003: hides behind a tree.

## Actions
- char_001 walks towards char_002 and stops two metres away.
- char_002 turns towards char_001 and looks surprised.
- char_003 remains behind the tree and watches.

## Dialogue
- char_001: "I've been searching for you."
- char_002: "You shouldn't have come here."

## Camera
Start with a wide shot. Cut to a medium two-shot during the conversation.
Finish with a close-up of char_002.

## Visual style
Stylized 3D animated movie. Soft cinematic lighting, readable silhouettes.
```

The parser must not assume that all descriptions are complete. Missing information should be filled only with documented defaults or flagged for user clarification. Never invent dialogue or personal details.

### 3.3 Generate

```bash
poetry run storyscene generate projects/episode_001/scenes/scene_001.md
```

Expected output:

```text
output/episode_001/scene_001/
  scene_001_v001.blend
  scene_001_v001_preview.png
  scene_001_v001_manifest.json
  scene_001_v001_blender.py
  scene_001_v001.log
```

### 3.4 Refine

Edit `scene_001.md` or create `scene_001_refinement.md`:

```markdown
# Refinements

- Move char_002 one metre closer to the bridge centre.
- Make the forest lighting slightly darker.
- Add more visible fog behind the characters.
- Keep the current character models and clothing unchanged.
- Change the final camera shot to a close-up of char_001.
```

Run:

```bash
poetry run storyscene refine projects/episode_001/scenes/scene_001.md \
  --instructions projects/episode_001/scenes/scene_001_refinement.md
```

The refinement process must load the previous manifest and create a new version. It must not overwrite the last approved `.blend` file.

### 3.5 Open and inspect

```bash
poetry run storyscene open projects/episode_001/scenes/scene_001.md
```

The command opens the latest generated `.blend` file in the installed Blender desktop application. If Blender cannot be located, print clear setup instructions and allow the user to configure its executable path.

---

## 4. Architecture

```text
Markdown brief + reference images + character library
                         |
                         v
                   Python CLI
                         |
             +-----------+-----------+
             |                       |
             v                       v
       Brief parser             Asset resolver
             |                       |
             +-----------+-----------+
                         |
                         v
                  AI scene planner
                  (optional Ollama)
                         |
                         v
                Structured scene JSON
                         |
                         v
                 Pydantic validation
                         |
                         v
                Scene diff / planner
                         |
                         v
                Blender script builder
                         |
                         v
             Blender background process
                         |
             +-----------+-----------+
             |                       |
             v                       v
         .blend file             Preview render
             |
             v
       Open in Blender
             |
             v
      User reviews/edits
             |
             v
       Refinement brief
             |
             +----> New version, never destructive
```

### 4.1 Process boundary

The regular Poetry Python environment must not import `bpy`.

`bpy` is provided by Blender's bundled Python environment. The application should:

1. Find the Blender executable.
2. Generate a self-contained Blender Python script.
3. Write the script and its input manifest to the scene output directory.
4. Start Blender using `subprocess.run` or `subprocess.Popen`.
5. Pass the script path and arguments.
6. Capture stdout/stderr to a log file.
7. Check the exit code and expected output files.
8. Report success or a useful failure.

Example invocation:

```bash
blender --background --python output/episode_001/scene_001/build_scene.py -- \
  --manifest output/episode_001/scene_001/scene_manifest.json \
  --output output/episode_001/scene_001/scene_001_v001.blend
```

Do not rely on importing Blender modules into the host Python interpreter.

---

## 5. Repository and folder structure

Use a `src` layout so that the installed package is the code being executed. Keep generated projects and large assets outside the Python package.

```text
storyscene-ai/
│
├── README.md
├── pyproject.toml
├── poetry.lock
├── .python-version
├── .gitignore
├── .env.example
├── LICENSE
│
├── docs/
│   ├── architecture.md
│   ├── installation.md
│   ├── blender_setup.md
│   ├── scene_brief_format.md
│   ├── scene_manifest_schema.md
│   ├── character_assets.md
│   ├── animation_library.md
│   ├── ai_provider_setup.md
│   ├── troubleshooting.md
│   └── decisions/
│       ├── 0001-local-first-cli.md
│       ├── 0002-blender-process-boundary.md
│       └── 0003-json-scene-manifest.md
│
├── prompts/
│   ├── scene_planner_system.md
│   ├── scene_planner_user.md
│   ├── refinement_planner.md
│   └── image_analysis.md
│
├── schemas/
│   ├── scene.schema.json
│   ├── character.schema.json
│   └── asset.schema.json
│
├── src/
│   └── storyscene/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── config.py
│       ├── exceptions.py
│       ├── logging_config.py
│       │
│       ├── brief/
│       │   ├── __init__.py
│       │   ├── markdown_parser.py
│       │   ├── reference_resolver.py
│       │   └── brief_models.py
│       │
│       ├── ai/
│       │   ├── __init__.py
│       │   ├── base.py
│       │   ├── ollama_provider.py
│       │   ├── cloud_provider.py
│       │   ├── planner.py
│       │   ├── prompts.py
│       │   └── response_parser.py
│       │
│       ├── schemas/
│       │   ├── __init__.py
│       │   ├── scene.py
│       │   ├── character.py
│       │   ├── animation.py
│       │   ├── camera.py
│       │   └── environment.py
│       │
│       ├── planning/
│       │   ├── __init__.py
│       │   ├── scene_planner.py
│       │   ├── timeline_planner.py
│       │   ├── shot_planner.py
│       │   ├── capability_registry.py
│       │   ├── scene_diff.py
│       │   └── defaults.py
│       │
│       ├── assets/
│       │   ├── __init__.py
│       │   ├── character_registry.py
│       │   ├── environment_registry.py
│       │   ├── asset_validator.py
│       │   └── paths.py
│       │
│       ├── blender/
│       │   ├── __init__.py
│       │   ├── executable.py
│       │   ├── runner.py
│       │   ├── script_generator.py
│       │   ├── templates/
│       │   │   ├── build_scene.py.j2
│       │   │   └── validate_scene.py.j2
│       │   └── scripts/
│       │       ├── bootstrap.py
│       │       ├── build_scene.py
│       │       └── validate_scene.py
│       │
│       ├── refinement/
│       │   ├── __init__.py
│       │   ├── refinement_parser.py
│       │   ├── change_classifier.py
│       │   └── version_manager.py
│       │
│       ├── rendering/
│       │   ├── __init__.py
│       │   ├── preview.py
│       │   ├── final_render.py
│       │   └── ffmpeg.py
│       │
│       └── utils/
│           ├── __init__.py
│           ├── file_hash.py
│           ├── subprocess_utils.py
│           └── validation.py
│
├── assets/
│   ├── characters/
│   │   ├── references/
│   │   ├── models/
│   │   ├── metadata/
│   │   └── animations/
│   ├── environments/
│   │   ├── references/
│   │   ├── models/
│   │   └── materials/
│   ├── props/
│   ├── fonts/
│   └── audio/
│
├── templates/
│   ├── project/
│   │   ├── project.yaml
│   │   └── scene_template.md
│   └── blender/
│       ├── blank_3d.blend
│       └── blank_2d.blend
│
├── examples/
│   ├── episode_001/
│   │   ├── project.yaml
│   │   ├── characters/
│   │   └── scenes/
│   │       └── scene_001.md
│   └── minimal_scene/
│
├── tests/
│   ├── conftest.py
│   ├── unit/
│   │   ├── test_markdown_parser.py
│   │   ├── test_scene_schema.py
│   │   ├── test_scene_diff.py
│   │   ├── test_asset_registry.py
│   │   └── test_version_manager.py
│   ├── integration/
│   │   ├── test_ollama_planner.py
│   │   └── test_blender_runner.py
│   ├── blender/
│   │   ├── test_scene_build.py
│   │   └── test_scene_validation.py
│   └── fixtures/
│       ├── briefs/
│       └── manifests/
│
├── scripts/
│   ├── check_environment.py
│   ├── install_blender_addons.py
│   └── create_demo_assets.py
│
├── projects/                 # User-created projects; normally gitignored
├── output/                   # Generated .blend files and previews; gitignored
├── logs/                     # Runtime logs; gitignored
└── .github/
    └── workflows/
        └── tests.yml
```

### Folder responsibilities

- `src/storyscene/`: application code only.
- `assets/`: reusable source assets shared by projects.
- `templates/`: starter project files and Blender templates.
- `projects/`: scene briefs and project-specific references.
- `output/`: generated Blender files, previews, manifests and logs.
- `prompts/`: version-controlled AI instructions.
- `schemas/`: JSON schemas for interoperability and validation.
- `tests/`: automated tests.
- `docs/`: setup, architecture and usage documentation.

Do not commit large photographs, generated models, textures, renders or private reference images to Git by default.

---

## 6. Poetry and Python environment

### 6.1 Python version

Target Python 3.11 initially for broad compatibility with the selected libraries. Confirm the chosen Blender release's bundled Python version separately; the host Python and Blender Python do not need to be identical because they communicate through files and subprocess arguments.

Use Poetry to manage the host application environment and lock dependencies.

### 6.2 Create the project

```bash
mkdir storyscene-ai
cd storyscene-ai

poetry init
```

Recommended initial `pyproject.toml` configuration:

```toml
[tool.poetry]
name = "storyscene-ai"
version = "0.1.0"
description = "Local-first AI-assisted Blender scene generator"
authors = ["StoryScene AI"]
readme = "README.md"
packages = [{ include = "storyscene", from = "src" }]

[tool.poetry.dependencies]
python = ">=3.11,<3.13"
pydantic = "^2.10"
typer = {extras = ["all"], version = "^0.15"}
rich = "^13.9"
jinja2 = "^3.1"
pyyaml = "^6.0"
markdown-it-py = "^3.0"
pillow = "^11.0"
httpx = "^0.28"
platformdirs = "^4.3"
python-dotenv = "^1.0"

[tool.poetry.group.dev.dependencies]
pytest = "^8.3"
pytest-cov = "^6.0"
pytest-mock = "^3.14"
ruff = "^0.9"
mypy = "^1.14"
pre-commit = "^4.1"

[tool.poetry.scripts]
storyscene = "storyscene.cli:app"

[build-system]
requires = ["poetry-core>=2.0.0,<3.0.0"]
build-backend = "poetry.core.masonry.api"

[tool.ruff]
line-length = 100
target-version = "py311"
src = ["src"]

[tool.pytest.ini_options]
testpaths = ["tests"]
addopts = "-ra"

[tool.coverage.run]
branch = true
source = ["storyscene"]
```

The version constraints above are a proposed baseline. Resolve and lock compatible releases when bootstrapping; do not assume the example versions will remain the newest.

Install:

```bash
poetry env use 3.11
poetry install
poetry lock
```

If the selected Poetry release handles lock generation during install, follow its normal workflow and commit `poetry.lock`.

### 6.3 Why these libraries?

| Library | Purpose | Required? |
|---|---|---|
| `typer` | CLI commands and options | Yes |
| `pydantic` | Validate scene and character data | Yes |
| `rich` | Readable terminal output and progress | Yes |
| `jinja2` | Generate Blender scripts from templates | Yes |
| `pyyaml` | Project configuration | Yes |
| `markdown-it-py` | Parse Markdown briefs | Yes |
| `pillow` | Inspect image dimensions and basic image validation | Yes |
| `httpx` | Call local Ollama HTTP endpoints or cloud APIs | Yes |
| `platformdirs` | Store user-level application configuration | Yes |
| `python-dotenv` | Optional local environment configuration | Yes |
| `pytest` | Automated tests | Dev |
| `pytest-cov` | Test coverage | Dev |
| `pytest-mock` | Mock external processes and providers | Dev |
| `ruff` | Linting and formatting | Dev |
| `mypy` | Static type checking | Dev |
| `pre-commit` | Consistent checks before commits | Dev |

### Optional dependencies — add only when needed

| Package/tool | Use | When to add |
|---|---|---|
| `ollama` Python client | Convenience wrapper for Ollama | If preferred over direct HTTP |
| `openai` | OpenAI-compatible cloud model calls | Only when a cloud provider is configured |
| `anthropic` | Claude integration | Only if selected |
| `opencv-python` | Advanced image processing | When image analysis needs it |
| `numpy` | Numeric processing in host-side utilities | When required |
| `trimesh` | Inspect or convert supported mesh formats | When asset conversion needs it |
| `bpy` | Blender API | Do not add to host Poetry dependencies |
| `ffmpeg` | Audio/video encoding | Install external executable, not a Python package |
| `rhubarb` | Lip-sync cue generation | Install external executable when dialogue animation is implemented |

Avoid adding a large AI framework such as LangChain or an agent framework in the MVP. A small provider interface, structured prompts and Pydantic validation are sufficient.

---

## 7. Blender installation and configuration

### 7.1 Install Blender separately

Install Blender from the official download page:

https://www.blender.org/download/

Use a stable release and record the tested version in `docs/blender_setup.md`.

Do not install Blender as a Poetry dependency.

### 7.2 Configure executable path

Support both environment configuration and a local config file.

Example `.env`:

```dotenv
STORYSCENE_BLENDER_EXE="C:/Program Files/Blender Foundation/Blender 4.x/blender.exe"
STORYSCENE_OLLAMA_URL="http://localhost:11434"
STORYSCENE_OLLAMA_MODEL="qwen3-coder:latest"
STORYSCENE_DEFAULT_RENDER_ENGINE="BLENDER_EEVEE_NEXT"
STORYSCENE_DEFAULT_RESOLUTION_X=1280
STORYSCENE_DEFAULT_RESOLUTION_Y=720
STORYSCENE_DEFAULT_FPS=24
```

The Blender path above is an example only. Detect the actual installed path or let the user configure it. Do not hard-code a machine-specific path in source code.

Provide:

```bash
poetry run storyscene doctor
```

The doctor command should check:

- Python version.
- Poetry environment.
- Blender executable exists.
- Blender can run in background mode.
- Blender version can be read.
- Ollama is reachable if enabled.
- Configured model is available if enabled.
- Output directory is writable.
- FFmpeg is available if video assembly is enabled.

### 7.3 Blender version compatibility

Blender's Python API can change between releases. Pin and test one Blender release for the MVP. Keep Blender-specific code behind the Blender execution boundary and document the supported version. Do not assume scripts tested on one major release work unchanged on another.

---

## 8. CLI command design

Use Typer for a small command-line interface.

### Required commands

```bash
storyscene init <project-name>
storyscene doctor
storyscene character add <character-id> --photo <path>
storyscene character list
storyscene scene plan <brief.md>
storyscene scene generate <brief.md>
storyscene scene refine <brief.md> --instructions <feedback.md>
storyscene scene validate <manifest.json>
storyscene scene open <scene-id>
storyscene render <scene-id> --quality preview
storyscene render <scene-id> --quality final
```

Possible aliases can be added later. Keep commands explicit and predictable.

### Command responsibilities

**`init`**
- Create a project directory.
- Create `project.yaml`.
- Create a `scenes/` folder.
- Copy a starter Markdown brief.
- Create project-local asset references.

**`doctor`**
- Check tools, paths, versions and writable directories.
- Never install or modify software without asking.

**`character add`**
- Copy or register the original image.
- Create metadata with a stable character ID.
- Store source image hash.
- Do not claim that a 3D model or rig has been generated.

**`scene plan`**
- Parse Markdown.
- Resolve character and image references.
- Call the configured AI provider if enabled.
- Produce a draft JSON manifest.
- Validate the result.
- Do not launch Blender.

**`scene generate`**
- Validate the brief and manifest.
- Resolve assets.
- Generate a Blender Python script.
- Run Blender in background mode.
- Save `.blend` and preview.
- Write logs and a version manifest.

**`scene refine`**
- Load the latest scene manifest.
- Parse the refinement instructions.
- Produce a proposed scene diff.
- Validate that referenced objects and operations exist.
- Create a new version.
- Preserve the previous approved file.

**`scene open`**
- Find the latest generated `.blend`.
- Launch Blender desktop with that file.
- Do not regenerate automatically.

**`render`**
- Open the saved `.blend` in background mode.
- Apply preview or final render settings.
- Render to a versioned output path.
- Do not modify the approved source file unless explicitly requested.

---

## 9. Scene brief and manifest formats

Use Markdown for humans and JSON for the engine.

### 9.1 Markdown brief

The Markdown brief should contain recognizable sections:

- Title
- Format (`2d` or `3d`)
- Duration
- FPS and resolution (optional)
- Environment
- Reference images
- Characters
- Actions
- Dialogue
- Camera
- Lighting
- Visual style
- Audio notes
- Constraints

Allow omitted optional sections. The parser should preserve unknown sections as notes instead of silently discarding them.

### 9.2 JSON scene manifest

The manifest is the stable contract between planning and Blender execution.

Suggested top-level structure:

```json
{
  "schema_version": "1.0",
  "scene_id": "scene_001",
  "title": "Unexpected Meeting",
  "format": "3d",
  "duration_seconds": 20,
  "fps": 24,
  "resolution": {
    "width": 1280,
    "height": 720
  },
  "environment": {
    "asset_id": "forest_night",
    "reference_images": [],
    "lighting_preset": "moonlight"
  },
  "characters": [
    {
      "character_id": "char_001",
      "instance_id": "scene_001_char_001",
      "position": [-3.0, 0.0, 0.0],
      "actions": [
        {
          "action_id": "action_001",
          "type": "walk",
          "start_seconds": 0,
          "end_seconds": 5,
          "target": [0.0, 0.0, 0.0]
        }
      ]
    }
  ],
  "camera": {
    "shots": []
  },
  "audio": {
    "dialogue": []
  },
  "metadata": {
    "created_by": "storyscene-ai",
    "source_brief": "scene_001.md"
  }
}
```

The actual Pydantic models must define strict types, bounds and enums. The example is illustrative, not the complete schema.

### 9.3 Validation rules

- `scene_id` must be unique within the project.
- Character IDs must exist in the character registry.
- Every action must use a supported action type.
- Start time must be less than end time.
- Action times must fit within scene duration unless explicitly allowed.
- Referenced assets must exist.
- Reference image paths must resolve safely within allowed project/asset directories.
- Camera shots must have valid timing.
- Dialogue must reference a known character.
- Unsupported operations must be rejected with a useful error.
- User-authored strings must never be interpreted as Python code.

---

## 10. AI provider and prompt strategy

### 10.1 Local-first provider

Use Ollama through its local HTTP API. The host Python app can call it with `httpx`; a dedicated SDK is optional.

Default behavior:

1. Read the Markdown brief and referenced asset metadata.
2. Send the relevant information and schema instructions to the configured model.
3. Request structured JSON.
4. Parse the response.
5. Validate with Pydantic.
6. If invalid, perform a limited repair attempt.
7. If still invalid, stop and show validation errors.
8. Save the draft manifest for review.

Do not send original personal photographs to a cloud service unless the user explicitly configures and approves that provider.

### 10.2 AI must not write executable Blender code

The model should output scene data, not arbitrary Python source.

The application owns a fixed set of operations, for example:

- `place_character`
- `set_character_rotation`
- `play_animation`
- `set_expression`
- `create_environment_from_preset`
- `set_lighting_preset`
- `create_camera_shot`
- `add_dialogue_cue`

The Python engine maps these operations to reviewed Blender functions.

This is safer, easier to test and more predictable than executing AI-generated code.

### 10.3 Provider fallback

- Local Ollama is the default.
- If unavailable, report that planning is unavailable and allow a manually authored JSON manifest.
- Cloud AI is optional and must be explicitly configured.
- Do not silently upload photographs or scene references to external providers.
- Keep provider-specific code isolated in `ai/`.

---

## 11. Blender scene generation design

### 11.1 Script generation

The host application creates a Blender script using reviewed templates and validated data.

Recommended pattern:

```text
Host Python
   |
   +-- Load validated scene manifest
   |
   +-- Resolve asset paths
   |
   +-- Render a Blender script/template
   |
   +-- Write build_scene.py
   |
   +-- Start Blender subprocess
             |
             +-- Load template .blend
             +-- Create/update environment
             +-- Import character assets
             +-- Position characters
             +-- Add animation
             +-- Set camera and lights
             +-- Save .blend
             +-- Render preview
```

### 11.2 Blender-side modules

The Blender script should be organized into functions/modules that can be tested:

- `load_project_template()`
- `clear_generated_collection()`
- `load_environment()`
- `load_character_asset()`
- `place_character()`
- `apply_animation_action()`
- `apply_facial_expression()`
- `create_camera_shot()`
- `configure_lighting()`
- `configure_render_settings()`
- `save_blend_file()`
- `render_preview()`

Use Blender Collections to separate generated content:

```text
SCENE_ROOT
├── GENERATED_ENVIRONMENT
├── GENERATED_CHARACTERS
├── GENERATED_PROPS
├── GENERATED_CAMERAS
├── GENERATED_LIGHTS
└── USER_CONTENT
```

Do not delete or overwrite `USER_CONTENT` during regeneration.

### 11.3 Stable object identifiers

Every generated object should receive custom properties:

```python
obj["storyscene_id"] = "scene_001_char_001"
obj["storyscene_role"] = "character"
obj["storyscene_generated"] = True
```

Use stable IDs rather than relying only on Blender object names. Blender names can be changed by users or made unique automatically.

### 11.4 Regeneration strategy

Do not rebuild the whole project for every small change.

For the MVP, implement safe collection-level regeneration:

- If only lighting changes, update generated lights.
- If only camera changes, update generated cameras.
- If a character moves, update that character's transform/action data.
- If the environment changes, replace the generated environment collection.
- If a new character is added, import only that character.

However, Blender files may be manually edited by the user. Therefore:

- Never silently destroy user edits.
- Always save a new version.
- Keep the previous `.blend` file.
- Detect when the source file has changed since generation where practical.
- If a change cannot safely be applied incrementally, create a new scene version from the last known manifest and explain that manual edits may not be carried over.
- Keep a clear distinction between generated content and user-owned content.

The `.blend` file is the editable source of truth for manual work. The JSON manifest is the source of truth for reproducible generated operations. They are related but not interchangeable.

---

## 12. Character asset strategy

A photograph is a reference, not automatically a rigged 3D model.

### MVP approach

1. Register the original photograph and metadata.
2. Generate or obtain a stylized character reference sheet.
3. Obtain a compatible 3D humanoid model using a selected creation workflow.
4. Import the model into Blender.
5. Check scale, orientation, materials and mesh.
6. Rig it using Rigify, a compatible imported rig, or a supported external workflow.
7. Create or retarget a small set of animation clips.
8. Approve the model and save a reusable `.blend` asset.

### Character asset contract

Each registered character should eventually have:

```text
char_001/
  references/
  model/
    character.blend
  metadata.json
  rig/
  animations/
    idle
    walk
    run
    turn
    talk
  preview/
```

Metadata should record:

- Character ID.
- Display name.
- Source reference paths.
- Model path.
- Rig type.
- Scale and orientation.
- Animation compatibility.
- Facial controls available.
- Creation status (`reference_only`, `model_ready`, `rigged`, `approved`).
- Asset license/source.

Do not claim walking, talking or facial expressions are supported until the model has compatible rig controls and animations.

### One-photo limitations

A single frontal photograph cannot reveal the person's complete head geometry, side profile, body proportions or clothing details. The system should support additional reference photographs and an approval step. Character likeness is an iterative creative process, not a guaranteed one-click reconstruction.

---

## 13. 3D and 2D implementation strategy

Use a shared brief and scene manifest, but separate renderer implementations.

### 3D — first priority

- Reusable `.blend` character assets.
- Compatible armatures.
- Animation Actions/NLA where suitable.
- Shape keys or rig controls for facial animation.
- Environment presets and imported assets.
- Cameras, lighting and Eevee rendering.

Initial supported actions:

- idle
- walk
- run
- turn
- stop
- point
- wave
- nod
- shake_head
- talk (requires a compatible facial rig)
- expression (requires configured facial controls)

Unknown actions must produce a validation error rather than being silently ignored.

### 2D — second priority

Start with motion-comic / cutout animation:

- Transparent character illustrations.
- Separate background layers.
- Layered foreground/midground/background.
- Camera pans and zooms.
- Parallax.
- Simple transform-based character movement.
- Optional Grease Pencil for more advanced 2D animation.

Do not block the 3D MVP on full frame-by-frame 2D animation. The shared scene brief can support both modes, but the rendering capabilities and supported action registry should be explicit.

---

## 14. Preview and final rendering

### Preview render defaults

- 1280 × 720.
- 24 FPS.
- Eevee.
- Reduced samples/quality where supported.
- Render a representative still frame or short preview.
- Save a PNG and the `.blend` file.

### Final render defaults

- 1920 × 1080.
- 24 FPS unless the scene specifies otherwise.
- Configurable render quality.
- Render to an image sequence first where practical.
- Assemble to MP4 with FFmpeg after successful frame rendering.

Use image sequences for recovery: if a render fails, completed frames need not be rendered again.

Do not promise fixed render times. Rendering speed depends on scene complexity, Blender version, GPU support, lighting, resolution and hardware.

The user's Radeon RX 6500 XT and 16 GB RAM are a constrained starting point. Test Blender's supported GPU backend on the actual installed driver and Blender version. Keep CPU rendering as a fallback. Start with simple scenes, Eevee, low-resolution previews and one Blender process at a time. Avoid assuming CUDA support on an AMD GPU.

---

## 15. Testing strategy

### 15.1 Unit tests — run without Blender

Test:

- Markdown parsing.
- Relative reference path resolution.
- Pydantic schema validation.
- Unknown character detection.
- Invalid animation names.
- Timeline bounds and overlaps.
- AI response parsing.
- Version naming.
- Scene diff generation.
- Asset registry operations.
- Blender executable discovery.

Mock Ollama and Blender subprocesses in unit tests. Unit tests must not require an AI model or a Blender installation.

### 15.2 Integration tests — optional local dependencies

Test:

- Ollama connection and structured output, when enabled.
- Blender executable discovery.
- Blender background process invocation.
- Log capture and non-zero exit handling.
- Output file existence and size.
- Opening generated files through Blender validation.

Mark tests that require Blender or Ollama so the normal quick test suite can run without them.

### 15.3 Blender integration tests

Create a minimal test scene containing:

- One camera.
- One light.
- One primitive object.
- A ground plane.
- A short animation.

Run Blender in background mode. Assert that:

- Blender exits successfully.
- `.blend` exists.
- Preview PNG exists.
- The expected objects are present.
- Animation keyframes exist.
- Render settings match the manifest.

### 15.4 End-to-end acceptance test

A minimal acceptance test:

1. Use a test character asset that is already rigged.
2. Load a brief with two characters.
3. Generate a manifest.
4. Validate the manifest.
5. Run Blender.
6. Generate a `.blend` file.
7. Render a short preview.
8. Validate output files.
9. Open the `.blend` manually and inspect it.

Do not use a real person's photograph in automated test fixtures. Use synthetic/test assets with appropriate licensing.

### 15.5 Visual regression

Save a small set of approved preview renders. Compare future output using image similarity or perceptual metrics. Allow reasonable differences across render engines, drivers and Blender versions. Visual regression is a warning mechanism, not a substitute for human review.

---

## 16. Logging, errors and recovery

Every generation should have a dedicated output directory and log.

Example:

```text
output/episode_001/scene_001/
  versions/
    v001/
      scene.blend
      manifest.json
      build_scene.py
      preview.png
      blender.log
      generation.json
    v002/
      scene.blend
      manifest.json
      build_scene.py
      preview.png
      blender.log
      generation.json
  latest.json
```

Record:

- Application version.
- Blender version.
- AI provider and model, if used.
- Input brief path and hash.
- Reference asset hashes.
- Manifest version.
- Generation timestamp.
- Blender command arguments.
- Exit code.
- Output paths.
- Warnings and errors.

Never log API keys, passwords or unnecessary personal information.

If Blender fails:

1. Preserve logs and generated scripts.
2. Preserve previous successful `.blend` versions.
3. Report the failed stage.
4. Do not mark the scene as generated successfully.
5. Allow the user to rerun after correction.

---

## 17. Security and safe execution

- Do not execute AI-generated Python code.
- Do not use `eval` or `exec` on model output.
- Validate every manifest with Pydantic.
- Restrict asset references to configured project and asset roots.
- Avoid shell-string command construction; use subprocess argument lists.
- Do not upload private photographs to cloud AI without explicit configuration and consent.
- Keep secrets in environment variables or a local secrets store; never commit them.
- Treat imported `.blend` files and third-party assets as untrusted files.
- Preserve license/source metadata for every external asset.
- Avoid deleting user-created Blender objects during regeneration.

---

## 18. Development milestones and acceptance criteria

### Milestone 0 — Environment bootstrap

**Deliverables**
- Poetry project.
- `src` package.
- CLI entry point.
- Ruff and pytest configuration.
- Blender executable detection.
- `storyscene doctor`.

**Acceptance**
- `poetry install` succeeds.
- `poetry run storyscene --help` works.
- `poetry run storyscene doctor` reports Python, Blender and output directory status.

### Milestone 1 — First generated Blender scene

**Deliverables**
- Blender runner.
- Minimal Blender script.
- Camera, light, ground and simple objects.
- Save `.blend`.
- Render preview PNG.
- Open command.

**Acceptance**
- One CLI command creates a valid `.blend` file.
- The user opens it in Blender and can move objects manually.

This is the first meaningful project milestone. Do not begin AI character reconstruction before this works.

### Milestone 2 — Markdown and scene manifest

**Deliverables**
- Markdown brief template.
- Parser.
- Pydantic scene models.
- JSON manifest output.
- Validation errors.

**Acceptance**
- A scene brief becomes a validated JSON manifest without requiring AI.

### Milestone 3 — Character asset registry

**Deliverables**
- Character registration command.
- Photograph/reference storage.
- Metadata.
- Model readiness states.
- Import an existing test `.blend` character asset.

**Acceptance**
- A registered, already-rigged test character can be loaded into a generated scene.

### Milestone 4 — Reusable scene operations

**Deliverables**
- Environment presets.
- Character positioning.
- Camera setup.
- Lighting presets.
- Stable generated object IDs.
- Collection separation.

**Acceptance**
- Two imported characters can be placed in a scene and the scene can be regenerated without duplicate generated objects.

### Milestone 5 — Basic animation

**Deliverables**
- Animation registry.
- Idle, walk, turn and stop.
- Timeline conversion.
- Simple camera shots.

**Acceptance**
- One rigged character performs a short walk and stop animation in Blender.

### Milestone 6 — AI Director

**Deliverables**
- Ollama adapter.
- Prompt templates.
- JSON-only planning contract.
- Response validation.
- Limited repair attempts.
- Manual manifest fallback.

**Acceptance**
- A plain-language scene description becomes a valid scene manifest. AI output cannot directly execute code.

### Milestone 7 — Refinement and versioning

**Deliverables**
- Refinement brief.
- Scene diff.
- Stable IDs.
- Versioned outputs.
- Non-destructive regeneration.

**Acceptance**
- A request to change lighting creates a new version and preserves the previous `.blend` file.

### Milestone 8 — Multi-character dialogue and expressions

**Deliverables**
- Dialogue cues.
- Audio attachment.
- Lip-sync integration.
- Facial rig capability checks.
- Basic interaction actions.

**Acceptance**
- A compatible rigged character can speak a short line with generated or supplied audio and supported mouth animation.

### Milestone 9 — 2D motion-comic renderer

**Deliverables**
- Layered image references.
- Character cutouts.
- Background layers.
- Parallax.
- Camera movement.
- 2D preview render.

**Acceptance**
- A brief can generate a short 2D motion-comic scene using supported operations.

---

## 19. Recommended implementation order

Do not implement all modules at once. Follow this order:

1. Create Poetry project and source folders.
2. Implement `storyscene doctor`.
3. Detect Blender and run a minimal background script.
4. Generate a simple `.blend` and preview PNG.
5. Implement `storyscene open`.
6. Implement Markdown brief parsing.
7. Define and validate the scene JSON schema.
8. Import an existing test character asset.
9. Add environment, camera and lighting presets.
10. Add simple animation operations.
11. Integrate Ollama for scene planning.
12. Add refinement and version management.
13. Add dialogue and facial animation.
14. Add the 2D motion-comic renderer.

**Do not start with AI-generated full-body character creation.** It is a separate, uncertain and potentially expensive workflow. First prove that the project can reliably build, save, open and refine Blender scenes using known assets.

---

## 20. Definition of Done for the first usable release

The first usable release is complete when:

- [ ] Poetry project installs cleanly.
- [ ] CLI commands work.
- [ ] Blender is detected and launched from Python.
- [ ] A Markdown scene brief can be parsed.
- [ ] A valid scene JSON manifest is generated.
- [ ] At least one reusable 3D character asset can be imported.
- [ ] Two characters can be positioned in an environment.
- [ ] Basic camera and lighting can be generated.
- [ ] A simple animation can be added.
- [ ] A `.blend` file is saved.
- [ ] A preview PNG is rendered.
- [ ] The user can open and manually edit the `.blend` file.
- [ ] Refinement creates a new version without deleting the previous one.
- [ ] Blender logs and errors are preserved.

The first release does not need perfect facial likeness, arbitrary natural-language animation, automatic lip sync, a complete 2D renderer or movie-quality output.

---

## 21. Official references

Use official documentation as the implementation source of truth:

- Blender: https://www.blender.org/
- Blender Python API: https://docs.blender.org/api/current/
- Blender manual: https://docs.blender.org/manual/en/latest/
- Poetry: https://python-poetry.org/docs/
- Typer: https://typer.tiangolo.com/
- Pydantic: https://docs.pydantic.dev/
- Ollama: https://github.com/ollama/ollama/blob/main/docs/api.md
- pytest: https://docs.pytest.org/
- Ruff: https://docs.astral.sh/ruff/
- FFmpeg: https://ffmpeg.org/documentation.html
- Mixamo: https://www.mixamo.com/
- Rigify documentation: https://docs.blender.org/manual/en/latest/addons/rigging/rigify/

Check current compatibility and licensing before selecting external character-generation tools, animation libraries, models or assets.

---

## Final architectural decision

**StoryScene AI is a local Python CLI project that generates versioned, editable Blender files from Markdown scene briefs and reference assets.**

It is not a web application and does not require a server.

The initial engineering objective is deliberately small:

> Give the application a scene description and known assets. Generate a Blender project, open it in Blender, inspect it, provide refinements, and generate a safe new version.

Once this loop is reliable, add better character creation, animation, dialogue, cinematic camera direction and 2D support incrementally.