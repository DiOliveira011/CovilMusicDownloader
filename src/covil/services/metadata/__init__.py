"""Audio metadata tagging (Mutagen) and cover-art handling."""

from __future__ import annotations

from covil.services.metadata.artwork import fetch_artwork
from covil.services.metadata.tagger import MetadataTagger

__all__ = ["MetadataTagger", "fetch_artwork"]
