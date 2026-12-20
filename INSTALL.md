# ToonForge-AI Installation Guide

## Validated Platform

Windows 64-bit
Python 3.12.6
Blender 4.5.17 LTS
FFmpeg 9.1
Ollama 0.40.25
NVIDIA RTX 3050 with 4 GB VRAM
16 GB RAM

## Main Python Environment

    python -m venv venv
    .\venv\Scripts\Activate.ps1
    python -m pip install -r requirements.txt
    python -m pip check

## External Tools

Install Blender, FFmpeg, FFprobe and Ollama.
Ensure their executables are available through PATH.

Install the Ollama story generation model:

    ollama pull qwen2.5:7b

## Piper Voice Assets

The assets/voices directory requires:

- en_US-lessac-medium.onnx
- en_US-ryan-medium.onnx
- hi_IN-pratham-medium.onnx
- hi_IN-priyamvada-medium.onnx

Each model requires its matching .onnx.json file.

Rhubarb Lip Sync must also be available at the
location expected by the audio engine.

## Optional Indic-Parler Environment

Use a separate Python 3.12 virtual environment.

Install CUDA-compatible PyTorch:

    python -m pip install torch==2.6.0 torchaudio==2.6.0 --index-url https://download.pytorch.org/whl/cu124

Install remaining dependencies using:

    python -m pip install -r requirements_parler312.txt

Git is required for Git-based Python dependencies.

Obtain authorized access to the Indic-Parler model
and download its required model files.

Configure TOONFORGE_PARLER_PYTHON to point to
the separate Python executable.

Configure HF_HOME and HF_HUB_CACHE to point
to the local model storage directory.

Enable offline mode only after model downloads
have completed successfully.

## Verification

    python -m pip check
    python production_main.py --help

## Installation Status

These dependency versions were captured from the
working development environments.

Clean-clone English production validation completed successfully.

Validation results:

- Python syntax: 346/346 files passed.
- Storage regression: 14/14 tests passed.
- Production pipeline: 9/9 stages completed.
- Production quality: 78/78 checks passed.
- Final video decoding: passed.
- Checkpoint resume: passed without regeneration.
- Automatic cleanup: 476 frames removed, 458.06 MB recovered.
- Rhubarb version: 1.14.0.

Validation reused existing Python environments, Piper voice models and Rhubarb through local asset junctions.

Fresh dependency installation and isolated Hindi production remain unverified.
