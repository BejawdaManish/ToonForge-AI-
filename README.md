# ToonForge-AI

A local AI-powered 2.5D cartoon animation and automated video production engine designed for short-form content creation without paid video generation APIs.

## Version

V1.0

## Features

- Local AI-powered story generation
- Manual story production
- Reusable procedural cartoon characters
- Multi-character conversational animation
- Personality-driven body language
- Facial expressions and automatic lip synchronization
- Intelligent eye contact and gaze tracking
- English and Hindi voice generation
- Configurable speaker voice selection
- Expressive Hindi speech using Indic-Parler TTS
- Automatic audio enhancement and mixing
- Background music and sound effects
- Intelligent cinematic camera switching
- Adaptive camera framing
- Dynamic cinematic camera movement
- Automatic English, Hindi and Hinglish subtitles
- Vertical 9:16 video production
- Checkpoint-based production recovery
- Automated production quality validation
- Automatic temporary render frame cleanup
- Optimized Blender EEVEE rendering

## Production Architecture

Story
  -> Audio
  -> Character Casting
  -> Animation
  -> Cinematic Camera
  -> Environment
  -> Rendering
  -> Subtitles
  -> Quality Validation
  -> Final Video
  -> Automatic Storage Cleanup

## Technology Stack

- Python 3.12
- Blender 4.5 LTS
- Ollama
- Qwen 2.5 7B
- Piper TTS
- Indic-Parler TTS
- PyTorch
- CUDA
- Rhubarb Lip Sync
- FFmpeg
- Blender EEVEE

## Validated Development Environment

- Windows
- NVIDIA GeForce RTX 3050
- 4 GB GPU VRAM
- 16 GB system RAM

Other hardware configurations have not been fully validated.

## Production Configuration

- Resolution: 720 x 1280
- Aspect ratio: 9:16
- Frame rate: 30 FPS
- Video codec: H.264
- Audio codec: AAC
- Production audio sample rate: 24000 Hz
- Balanced render samples: 32

## Production Commands

Resume an existing English episode:

    python production_main.py --episode 004 --language en

Resume an existing Hindi episode:

    python production_main.py --episode 007 --language hi --voice-backend indic-parler

Validate an existing production checkpoint:

    python production_main.py --episode 007 --language hi --voice-backend indic-parler --dry-run

Preserve temporary rendering frames:

    python production_main.py --episode 007 --language hi --voice-backend indic-parler --keep-frames

These examples assume that the required dependencies,
models, assets and episode artifacts are available.

## Performance Results

Episode 006:

- Frames: 572
- Rendering time: 452.744 seconds
- Total production time: 644.540 seconds

Episode 007:

- Frames: 549
- Rendering time: 267.286 seconds
- Total production time: 452.225 seconds
- Automatic storage recovery: 535.82 MB
- Quality checks: 78/78

Observed improvements:

- Rendering time reduction: 40.96%
- Average rendering time per frame reduction: 38.49%
- Total production time reduction: 29.84%

These episodes use different scenes and dialogue.
The results are observed production measurements,
not a controlled hardware benchmark.

## Regression Testing

| Test Suite | Result |
| --- | --- |
| Manual Story | 22/22 |
| Production | 61/61 |
| Storage Management | 11/11 |
| Extended Storage Safety | 3/3 |
| Dynamic Camera Frame Checks | 111/111 |
| Cinematic Camera V4 Frame Checks | 583/583 |
| Bilingual Production | 4/4 |
| Existing Episode Checkpoints | 5/5 |
| Final Video Decoding | 5/5 |
| Subtitle Entries | 24/24 |

Core production regression: 97/97 passed.

## Storage Management

Temporary render frames are automatically removed after
successful checkpoint, quality and final video validation.

Final videos, production audio, Blender scenes, reports
and reusable assets are preserved by the cleanup engine.

Use --keep-frames to disable automatic frame cleanup.

Run only one production process per episode.

## Current Limitations

- Automatic Hindi story generation requires further improvement.
- Manual stories are recommended for reliable Hindi comedy.
- Character visuals and emotional expression can be improved.
- Voice naturalness requires further perceptual evaluation.
- Local AI models and external tools require separate setup.
- Clean-clone English production validated using existing dependencies.
- Fresh dependency installation and isolated Hindi production remain unverified.
- A graphical user interface is not included.

## Project Status

The local production pipeline is operational and has
passed the planned production regression tests.

V1.0 release preparation is in progress.

## Future Roadmap

- Improved story quality
- More natural emotional speech
- Additional character designs
- Advanced visual storytelling
- Improved facial expressions
- Automated publishing metadata
- Graphical production dashboard

## Developer

Bejawada Manish

## Objective

Make automated cartoon video production accessible
through reusable local AI and animation technologies.
