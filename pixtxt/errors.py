from dataclasses import dataclass


class PixTXTError(Exception):
    pass


class PixTXTParseError(PixTXTError):
    pass


class PixTXTSemanticError(PixTXTError):
    pass


class PixTXTValidationError(PixTXTError):
    pass


@dataclass(slots=True)
class Issue:
    level: str
    code: str
    message: str
    location: str | None = None
