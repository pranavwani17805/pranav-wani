"""Check registry. A check is: fn(station, all_stations, cfg) -> list[Flag].
Add a check = add a module + one line here."""
from . import timebase, clock, position, flatline, range_physics, steps, cross_station, consistency

CHECKS = [
    timebase.run,
    clock.run,
    position.run,
    flatline.run,
    range_physics.run,
    steps.run,
    cross_station.run,
    consistency.run,
]
