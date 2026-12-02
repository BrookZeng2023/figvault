"""Licence metadata for assets.

An asset library that cannot state its own licences is not reusable, so the
licence travels with every asset rather than living in a side document.
"""

from __future__ import annotations

from dataclasses import dataclass

CC0_URL = "https://creativecommons.org/publicdomain/zero/1.0/"
CC_BY_URL = "https://creativecommons.org/licenses/by/4.0/"
CC_BY_SA_URL = "https://creativecommons.org/licenses/by-sa/4.0/"
MIT_URL = "https://opensource.org/licenses/MIT"
PROPRIETARY_URL = "https://en.wikipedia.org/wiki/All_rights_reserved"


@dataclass(frozen=True, slots=True)
class License:
    """A licence an asset is published under.

    Attributes:
        identifier: Short identifier (SPDX where one exists), e.g. ``CC0-1.0``.
        url: Canonical licence text.
        attribution_required: Whether reuse must credit the creator.
        share_alike: Whether derivative works must keep the same licence.
    """

    identifier: str
    url: str
    attribution_required: bool = False
    share_alike: bool = False

    def __post_init__(self) -> None:
        if not self.identifier.strip():
            raise ValueError("licence identifier must not be empty")
        if not self.url.startswith(("http://", "https://")):
            raise ValueError(f"licence url must be absolute, got {self.url!r}")

    @property
    def is_open(self) -> bool:
        """True when the licence permits reuse in any project."""
        return self.identifier.upper() not in {"PROPRIETARY", "ARR", "NONE"}


CC0 = License("CC0-1.0", CC0_URL)
CC_BY = License("CC-BY-4.0", CC_BY_URL, attribution_required=True)
CC_BY_SA = License("CC-BY-SA-4.0", CC_BY_SA_URL, attribution_required=True, share_alike=True)
MIT = License("MIT", MIT_URL)
PROPRIETARY = License("PROPRIETARY", PROPRIETARY_URL)

KNOWN_LICENSES = {lic.identifier.upper(): lic for lic in (CC0, CC_BY, CC_BY_SA, MIT, PROPRIETARY)}


def resolve_license(identifier: str | None) -> License:
    """Return a known licence by identifier, defaulting to proprietary.

    Unknown identifiers are accepted as proprietary-by-default so that an asset
    never silently claims more freedom than its source allows.
    """
    if not identifier:
        return PROPRIETARY
    return KNOWN_LICENSES.get(identifier.strip().upper(), PROPRIETARY)