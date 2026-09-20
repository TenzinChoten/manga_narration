"""Common exceptions shared by all provider families."""


class ProviderError(Exception):
    """Raised when a provider cannot fulfil a request."""


class ProviderNotFoundError(ProviderError):
    """Raised when a requested provider name is not registered."""

    def __init__(self, family: str, name: str) -> None:
        super().__init__(
            f"No provider named {name!r} is registered for family {family!r}. "
            "Register it before requesting it, or check the provider name in settings."
        )
        self.family = family
        self.name = name
