
import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent

STORY = ROOT / 'outputs/stories/story.json'
TIMELINE = ROOT / 'outputs/conversation_audio/timeline.json'

ENVIRONMENTS = {
    'living_room',
    'classroom',
    'street',
    'park',
    'office',
    'restaurant',
    'bedroom',
    'gaming_room'
}


def run(label, command):
    print(f'\n=== {label} ===', flush=True)

    subprocess.run(
        [str(x) for x in command],
        cwd=ROOT,
        check=True
    )


def main():

    parser = argparse.ArgumentParser(
        description='ToonForge AI cinematic prompt-to-video controller'
    )

    parser.add_argument('--prompt', required=True)
    parser.add_argument('--vertical', action='store_true')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--blender', default='blender')
    parser.add_argument('--threads', type=int, default=8)

    # Phase 9: Cinematic camera enabled by default.
    parser.add_argument(
        '--static-camera',
        action='store_true',
        help='Disable cinematic camera switching'
    )

    args = parser.parse_args()

    blender = shutil.which(args.blender)

    if not blender:
        parser.error(
            'Blender not found. Use --blender with '
            'the full path to blender.exe.'
        )

    engines = [
        'story_director',
        'conversation_engine',
        'environment_engine',
        'camera_engine'
    ]

    for name in engines:
        if not (ROOT / 'engine' / (name + '.py')).is_file():
            parser.error(f'Missing engine/{name}.py')

    started = time.time()

    print('\nTOONFORGE AI - PHASE 9')
    print('Cinematic Prompt-to-Video Pipeline')

    print(
        'Camera mode:',
        'STATIC' if args.static_camera else 'CINEMATIC'
    )

    print(
        'Video format:',
        '9:16 Vertical' if args.vertical else '16:9 Landscape'
    )

    # Stage 1: Generate story.

    run(
        '1/3 AI story generation',
        [
            sys.executable,
            'engine/story_director.py',
            '--prompt',
            args.prompt
        ]
    )

    if (
        not STORY.is_file()
        or STORY.stat().st_mtime < started - 2
    ):
        raise RuntimeError(
            'Story director did not produce a fresh story.json'
        )

    story = json.loads(
        STORY.read_text(encoding='utf-8-sig')
    )

    scene = story['environment']

    if scene not in ENVIRONMENTS:
        raise ValueError(
            f'Unsupported environment: {scene}'
        )

    dialogue = story['dialogue']

    if not dialogue or any(
        line['speaker'] not in ('A', 'B')
        or not line['text'].strip()
        for line in dialogue
    ):
        raise ValueError('Invalid dialogue')

    print(
        f"Story: {story['title']} | Environment: {scene}",
        flush=True
    )

    base = [
        blender,
        '-b',
        '-t',
        str(args.threads),
        '--python-exit-code',
        '1',
        '--python'
    ]

    # Stage 2: Voice, lip-sync and character animation.

    run(
        '2/3 Voices, lip-sync and animation',
        base + [
            'engine/conversation_engine.py',
            '--',
            '--preview'
        ]
    )

    blend = ROOT / 'assets/characters/character_conversation.blend'

    if (
        not blend.is_file()
        or blend.stat().st_mtime < started - 2
    ):
        raise RuntimeError(
            'Conversation engine did not save a fresh animation'
        )

    # Verify fresh dialogue timeline for cinematic cameras.

    if not args.static_camera:

        if (
            not TIMELINE.is_file()
            or TIMELINE.stat().st_mtime < started - 2
        ):
            raise RuntimeError(
                'Fresh cinematic dialogue timeline not found'
            )

        print('Cinematic dialogue timeline verified.')

    # Stage 3: Environment and cinematic rendering.

    flags = ['--scene', scene]

    if args.vertical:
        flags.append('--vertical')

    if args.preview:
        flags.append('--preview')

    if not args.static_camera:
        flags.append('--cinematic')

    run(
        '3/3 Environment, cameras and rendering',
        base + [
            'engine/environment_engine.py',
            '--'
        ] + flags
    )

    suffix = '_vertical' if args.vertical else ''

    if not args.preview:

        video = (
            ROOT / 'outputs/environments'
            / (scene + suffix + '.mp4')
        )

        if (
            not video.is_file()
            or video.stat().st_mtime < started - 2
            or video.stat().st_size == 0
        ):
            raise RuntimeError(
                f'Expected fresh video not found: {video}'
            )

        print(f'\nVideo: {video}')

        print(
            f'File size: '
            f'{video.stat().st_size / (1024 * 1024):.2f} MB'
        )

    else:

        preview = (
            ROOT / 'outputs/environments'
            / (scene + suffix + '_preview.png')
        )

        if (
            not preview.is_file()
            or preview.stat().st_mtime < started - 2
            or preview.stat().st_size == 0
        ):
            raise RuntimeError(
                f'Expected fresh preview not found: {preview}'
            )

        print(f'\nPreview: {preview}')
        print('Full video rendering was skipped.')

    print(f'Elapsed: {time.time() - started:.1f} seconds')
    print('\nTOONFORGE PHASE 9 PIPELINE SUCCESS')


if __name__ == '__main__':

    try:
        main()

    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        RuntimeError,
        subprocess.CalledProcessError
    ) as exc:

        print(
            f'Pipeline failed: {exc}',
            file=sys.stderr
        )

        sys.exit(1)
