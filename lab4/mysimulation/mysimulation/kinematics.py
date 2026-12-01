import math


def wheel_velocities(linear, angular, radius=0.05, separation=0.19):
    """Return left and right wheel angular velocities in rad/s."""
    if not all(math.isfinite(v) for v in (linear, angular, radius, separation)):
        raise ValueError('Non-finite velocity or geometry')
    if radius <= 0.0 or separation <= 0.0:
        raise ValueError('Wheel radius and separation must be positive')
    return ((linear - angular * separation / 2.0) / radius,
            (linear + angular * separation / 2.0) / radius)
