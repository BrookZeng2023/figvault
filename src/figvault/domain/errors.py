"""Errors raised by figvault."""


class FigvaultError(Exception):
    """Base class for every error this package raises."""


class RenderError(FigvaultError):
    """An external renderer failed or produced no output."""


class MissingDependency(FigvaultError):
    """A renderer binary (LibreOffice, Chrome) could not be located."""


class InvalidAsset(FigvaultError):
    """An asset failed validation before it was written."""


class UnsupportedSource(FigvaultError):
    """The input deck or slide cannot be turned into an asset."""