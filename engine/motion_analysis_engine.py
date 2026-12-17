import math


def analyze_motion(samples, fps=30):

    if not math.isfinite(fps) or fps <= 0:
        raise ValueError("Invalid FPS")

    if len(samples) < 4:
        raise ValueError("At least four samples required")

    samples = [
        tuple(float(v) for v in sample)
        for sample in samples
    ]

    dimensions = len(samples[0])

    if dimensions == 0:
        raise ValueError("Empty motion sample")

    for sample in samples:

        if len(sample) != dimensions:
            raise ValueError("Inconsistent dimensions")

        if not all(math.isfinite(v) for v in sample):
            raise ValueError("Invalid motion sample")

    def difference(values, scale=1.0):

        return [
            tuple(
                (b - a) * scale
                for a, b in zip(previous, current)
            )
            for previous, current in zip(
                values, values[1:]
            )
        ]

    def summarize(values):

        magnitudes = [
            math.degrees(
                math.sqrt(sum(v * v for v in sample))
            )
            for sample in values
        ]

        return {
            "samples": len(magnitudes),
            "maximum": max(magnitudes),
            "mean": sum(magnitudes) / len(magnitudes),
            "rms": math.sqrt(
                sum(v * v for v in magnitudes)
                / len(magnitudes)
            )
        }

    displacement = difference(samples)
    velocity = difference(samples, fps)
    acceleration = difference(velocity, fps)
    jerk = difference(acceleration, fps)

    return {
        "displacement": summarize(displacement),
        "velocity": summarize(velocity),
        "acceleration": summarize(acceleration),
        "jerk": summarize(jerk)
    }
