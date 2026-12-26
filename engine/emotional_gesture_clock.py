import math


class EmotionalGestureClock:

    def __init__(self):
        self.reset()

    def reset(self):
        self.previous_time = None
        self.previous_speed = 1.0
        self.phase_time = 0.0

    def evaluate(self, sample_time, speed):

        if (
            not math.isfinite(sample_time)
            or sample_time < 0
            or isinstance(speed, bool)
            or not math.isfinite(speed)
            or not 0.5 <= speed <= 1.5
        ):
            raise ValueError("Invalid gesture clock input")

        if (
            self.previous_time is None
            or sample_time < self.previous_time
        ):
            self.phase_time = sample_time

        else:
            dt = sample_time - self.previous_time

            self.phase_time += (
                dt * (self.previous_speed + speed) * 0.5
            )

        self.previous_time = sample_time
        self.previous_speed = speed

        return self.phase_time
