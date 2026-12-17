import math

def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3.0 - 2.0 * x)

def talking(t):
    return (3.0 * math.sin(t * 5), 2.0 * math.sin(t * 2), 2.0 * math.sin(t * 3))

def confused(t):
    return (2.0 * math.sin(t * 3), 9.0 + 2.0 * math.sin(t * 2), 2.0 * math.sin(t * 2.5))

def angry(t):
    return (6.0 + 2.0 * math.sin(t * 6), 2.0 * math.sin(t * 4), 7.0 * math.sin(t * 6))

def happy(t):
    return (-3.0 + 4.0 * math.sin(t * 5), 3.0 * math.sin(t * 3), 2.0 * math.sin(t * 2))

def surprised(t):
    return (-9.0 * math.exp(-t * 1.5), 2.0 * math.sin(t * 3), 0.0)

def sad(t):
    return (10.0 + 1.5 * math.sin(t * 1.5), 3.0, 1.0 * math.sin(t * 2))

def idle(t):
    return (0.8 * math.sin(t * 1.8), 1.0 * math.sin(t * 1.3), 0.8 * math.sin(t * 1.5))

def listen_neutral(t):
    return (5.0 * math.sin(t * 5), 1.5, 0.0)

def listen_confused(t):
    return (1.5 * math.sin(t * 3), -7.0, 2.0 * math.sin(t * 3))

def listen_defensive(t):
    return (-5.0, -2.0, 5.0 * math.sin(t * 5))

def listen_happy(t):
    return (5.0 * math.sin(t * 6), 3.0, 1.5 * math.sin(t * 3))

def listen_surprised(t):
    return (-8.0 * math.exp(-t), 2.0, 0.0)

def listen_sad(t):
    return (5.0 + math.sin(t * 2), 3.0, 0.0)

MOTIONS = {
    "talking": talking,
    "confused": confused,
    "angry": angry,
    "happy": happy,
    "surprised": surprised,
    "sad": sad,
    "idle": idle,
    "listen_neutral": listen_neutral,
    "listen_confused": listen_confused,
    "listen_defensive": listen_defensive,
    "listen_happy": listen_happy,
    "listen_surprised": listen_surprised,
    "listen_sad": listen_sad,
    "neutral": talking,
}

LISTENER_REACTIONS = {
    "neutral": "listen_neutral",
    "confused": "listen_confused",
    "angry": "listen_defensive",
    "happy": "listen_happy",
    "surprised": "listen_surprised",
    "sad": "listen_sad"
}


def evaluate_motion(name, t, intensity=1.0):

    if name not in MOTIONS:
        raise ValueError(f'Unknown motion: {name}')

    if not math.isfinite(t) or not math.isfinite(intensity):
        raise ValueError('Invalid motion input')

    if t < 0:
        raise ValueError('Negative motion time')

    intensity = max(0.0, min(2.0, intensity))

    rotation = MOTIONS[name](t)

    return tuple(v * intensity for v in rotation)


def blend_motion(name, local_time, global_time, weight):

    if not math.isfinite(weight):
        raise ValueError('Invalid blend weight')

    weight = smooth(weight)

    base = evaluate_motion('idle', global_time)
    target = evaluate_motion(name, local_time)

    return tuple(
        a * (1.0 - weight) + b * weight
        for a, b in zip(base, target)
    )
