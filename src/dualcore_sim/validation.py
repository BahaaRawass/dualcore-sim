"""Shared, explicit bounds checks for hardware interfaces."""


def bounded(value: int, maximum: int, name: str) -> int:
    if type(value) is not int or not 0 <= value <= maximum:
        raise ValueError(f"{name} must be an integer in 0..{maximum}; got {value!r}")
    return value
