from __future__ import annotations

import json
from typing import Any

from pydantic import BaseModel


def _dump(obj: Any) -> Any:
    if isinstance(obj, BaseModel):
        return obj.model_dump(mode="json")
    if isinstance(obj, list):
        return [_dump(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _dump(v) for k, v in obj.items()}
    return obj


def to_json(payload: Any, *, indent: int = 2) -> str:
    return json.dumps(_dump(payload), indent=indent, default=str)
