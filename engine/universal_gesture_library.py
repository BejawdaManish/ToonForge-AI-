import math

from gesture_scaling_engine import (
    calculate_gesture_scales,
    apply_adaptive_scaling
)


class UniversalGestureLibrary:

    def __init__(self, rig, proportions):
        self.arms = rig['arms']
        self.elbows = rig['elbows']
        self.hands = rig['hands']
        self.controls = rig['controls']
        self.rig = rig
        self.scales = calculate_gesture_scales(proportions)

    def reset_pose(self):
        for obj in self.controls:
            obj.rotation_euler = (0, 0, 0)

    def talking(self, t, strength):
        swing = math.sin(t * 4.0)
        variation = math.sin(t * 2.3)
        self.arms['Right'].rotation_euler.y = (-0.35 - 0.2 * swing) * strength
        self.arms['Left'].rotation_euler.y = (0.25 + 0.18 * variation) * strength
        self.elbows['Right'].rotation_euler.x = (-0.55 - 0.3 * swing) * strength
        self.elbows['Left'].rotation_euler.x = (-0.35 + 0.2 * variation) * strength
        self.hands['Right'].rotation_euler.y = 0.15 * swing * strength
        self.hands['Left'].rotation_euler.y = -0.15 * variation * strength

    def angry(self, t, strength):
        pulse = math.sin(t * 8)
        emphasis = math.sin(t * 4)
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = -sign * (0.55 + 0.18 * pulse) * strength
            self.elbows[side].rotation_euler.x = (-0.85 - 0.3 * emphasis) * strength
            self.hands[side].rotation_euler.x = 0.2 * pulse * strength

    def confused(self, t, strength):
        shrug = math.sin(t * 3)
        wrist = math.sin(t * 4.5)
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = -sign * (0.55 + 0.15 * shrug) * strength
            self.elbows[side].rotation_euler.y = -sign * (0.9 + 0.25 * shrug) * strength
            self.hands[side].rotation_euler.y = -sign * (0.15 + 0.18 * wrist) * strength

    def happy(self, t, strength):
        bounce = math.sin(t * 5)
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = -sign * (0.75 + 0.2 * bounce) * strength
            self.elbows[side].rotation_euler.y = -sign * (0.65 + 0.25 * bounce) * strength
            self.hands[side].rotation_euler.x = 0.15 * bounce * strength

    def surprised(self, t, strength):
        reaction = math.sin(t * 5)
        recovery = math.sin(t * 2.5)
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = -sign * (0.85 + 0.12 * recovery) * strength
            self.elbows[side].rotation_euler.y = -sign * (1.65 + 0.2 * reaction) * strength
            self.hands[side].rotation_euler.y = sign * (0.2 + 0.12 * reaction) * strength

    def sad(self, t, strength):
        slow = math.sin(t * 1.5)
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = sign * (0.12 + 0.05 * slow) * strength
            self.elbows[side].rotation_euler.y = -sign * (0.25 + 0.08 * slow) * strength
            self.hands[side].rotation_euler.x = 0.06 * slow * strength

    def idle(self, t, strength):
        sway = math.sin(t * 1.8)
        subtle = math.sin(t * 2.7)
        self.arms['Left'].rotation_euler.x = 0.035 * sway * strength
        self.arms['Right'].rotation_euler.x = -0.035 * sway * strength
        self.elbows['Left'].rotation_euler.x = 0.04 * subtle * strength
        self.elbows['Right'].rotation_euler.x = -0.04 * subtle * strength
        self.hands['Left'].rotation_euler.y = 0.03 * sway * strength
        self.hands['Right'].rotation_euler.y = -0.03 * sway * strength

    def listen_neutral(self, t, strength):
        self.idle(t, strength)
        self.arms['Right'].rotation_euler.y = -0.08 * strength
        self.elbows['Right'].rotation_euler.y = -0.18 * strength

    def listen_confused(self, t, strength):
        wave = math.sin(t * 3.0)
        self.arms['Right'].rotation_euler.y = -0.35 * strength
        self.elbows['Right'].rotation_euler.y = -0.65 * strength
        self.hands['Right'].rotation_euler.y = 0.15 * wave * strength
        self.arms['Left'].rotation_euler.y = 0.1 * strength

    def listen_surprised(self, t, strength):
        for side, sign in [('Left', -1), ('Right', 1)]:
            self.arms[side].rotation_euler.y = -sign * 0.45 * strength
            self.elbows[side].rotation_euler.y = -sign * 1.1 * strength
            self.hands[side].rotation_euler.x = 0.12 * math.sin(t * 5) * strength

    def listen_defensive(self, t, strength):
        self.arms['Left'].rotation_euler.y = 0.35 * strength
        self.elbows['Left'].rotation_euler.y = 0.85 * strength
        self.arms['Right'].rotation_euler.y = -0.2 * strength
        self.elbows['Right'].rotation_euler.y = -0.55 * strength

    def listen_happy(self, t, strength):
        bounce = math.sin(t * 4)
        self.arms['Right'].rotation_euler.y = -0.3 * strength
        self.elbows['Right'].rotation_euler.y = -0.65 * strength
        self.hands['Right'].rotation_euler.y = 0.18 * bounce * strength

    def listen_sad(self, t, strength):
        self.idle(t, strength)
        self.elbows['Left'].rotation_euler.y = 0.2 * strength
        self.elbows['Right'].rotation_euler.y = -0.15 * strength

    def apply(self, gesture, t, strength=1.0, adaptive=True):
        allowed = ['talking', 'angry', 'confused', 'happy', 'surprised', 'sad', 'idle', 'listen_neutral', 'listen_confused', 'listen_surprised', 'listen_defensive', 'listen_happy', 'listen_sad']

        if gesture not in allowed:
            raise ValueError(f'Unknown gesture: {gesture}')

        if not math.isfinite(t) or not math.isfinite(strength):
            raise ValueError('Invalid gesture input')

        strength = max(0.0, min(1.0, strength))

        self.reset_pose()

        getattr(self, gesture)(t, strength)

        if adaptive:
            apply_adaptive_scaling(self.rig, self.scales)

        return self.controls
