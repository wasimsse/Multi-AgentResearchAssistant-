"""Shared RAG data structures."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Chunk:
    text: str
    source_title: str
    source_path: str
