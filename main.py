import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STORY = ROOT / 'outputs/stories/story.json'
ENVIRONMENTS = {'living_room', 'classroom', 'street', 'park', 'office', 'restaurant', 'bedroom', 'gaming_room'}


def run(label, command):
    print(f'\n=== {label} ===', flush=True)
    subprocess.run([str(x) for x in command], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description='ToonForge AI prompt-to-video controller')
    parser.add_argument('--prompt', required=True)
    parser.add_argument('--vertical', action='store_true')
    parser.add_argument('--preview', action='store_true')
    parser.add_argument('--blender', default='blender')
    parser.add_argument('--threads', type=int, default=8)
    args = parser.parse_args()
    blender = shutil.which(args.blender)
    if not blender:
        parser.error('Blender not found. Use --blender with the full path to blender.exe.')
    for name in ('story_director', 'conversation_engine', 'environment_engine'):
        if not (ROOT / 'engine' / (name + '.py')).is_file():
            parser.error(f'Missing engine/{name}.py')
    started = time.time()
    run('1/3 AI story generation', [sys.executable, 'engine/story_director.py', '--prompt', args.prompt])
    if not STORY.is_file() or STORY.stat().st_mtime < started - 2:
        raise RuntimeError('Story director did not produce a fresh story.json')
    story = json.loads(STORY.read_text(encoding='utf-8-sig'))
    scene = story['environment']
    if scene not in ENVIRONMENTS:
        raise ValueError(f'Unsupported environment: {scene}')
    dialogue = story['dialogue']
    if not dialogue or any(line['speaker'] not in ('A', 'B') or not line['text'].strip() for line in dialogue):
        raise ValueError('Invalid dialogue')
    print(f"Story: {story['title']} | Environment: {scene}", flush=True)
    base = [blender, '-b', '-t', str(args.threads), '--python-exit-code', '1', '--python']
    run('2/3 Voices, lip-sync and animation', base + ['engine/conversation_engine.py', '--', '--preview'])
    blend = ROOT / 'assets/characters/character_conversation.blend'
    if not blend.is_file() or blend.stat().st_mtime < started - 2:
        raise RuntimeError('Conversation engine did not save a fresh animation')
    flags = ['--scene', scene]
    if args.vertical:
        flags.append('--vertical')
    if args.preview:
        flags.append('--preview')
    run('3/3 Environment and rendering', base + ['engine/environment_engine.py', '--'] + flags)
    if not args.preview:
        video = ROOT / 'outputs/environments' / (scene + ('_vertical' if args.vertical else '') + '.mp4')
        if not video.is_file() or video.stat().st_mtime < started - 2 or video.stat().st_size == 0:
            raise RuntimeError(f'Expected fresh video not found: {video}')
        print(f'\nVideo: {video}')
    else:
        print('\nPreview stage completed. Full video rendering was skipped.')
    print(f'Elapsed: {time.time() - started:.1f} seconds')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, KeyError, TypeError, RuntimeError, subprocess.CalledProcessError) as exc:
        print(f'Pipeline failed: {exc}', file=sys.stderr)
        sys.exit(1)
