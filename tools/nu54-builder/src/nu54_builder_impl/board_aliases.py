"""Local display names for physical boards, independent of their current USB ports."""
from __future__ import annotations

import hashlib
import json
import unicodedata
from typing import TYPE_CHECKING

from .common import AdapterError, atomic_write_json
from .host import core_application_root
from .locking import build_lock


if TYPE_CHECKING:
    from .dk_upload import DkTarget


def alias_key(target: DkTarget) -> str:
    identity = target.backend + "/" + target.identity.casefold()
    return hashlib.sha256(identity.encode("utf-8")).hexdigest()


def read_aliases() -> dict[str, str]:
    path = core_application_root() / "board-aliases.json"
    try:
        names = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(names, dict) or not all(isinstance(v, str) for v in names.values()):
            raise ValueError()
        return names
    except FileNotFoundError:
        return {}
    except (OSError, ValueError) as error:
        raise AdapterError("[NU54:E_BOARD_ALIAS] board-aliases.json을 읽을 수 없습니다.") from error


def save_aliases(changes: dict[str, str]) -> None:
    for value in changes.values():
        if len(value) > 40 or any(unicodedata.category(c).startswith("C") for c in value):
            raise AdapterError("[NU54:E_BOARD_ALIAS] 별칭은 제어 문자 없이 40자까지 입력하세요.")
    if not changes:
        return
    root = core_application_root()
    try:
        with build_lock(root / "locks" / "board-aliases", operation="board-aliases"):
            names = read_aliases()
            for key, value in changes.items():
                if value.strip():
                    names[key] = value.strip()
                else:
                    names.pop(key, None)
            atomic_write_json(root / "board-aliases.json", names)
    except OSError as error:
        raise AdapterError("[NU54:E_BOARD_ALIAS] 별칭을 저장할 수 없습니다. 사용자 폴더의 권한을 확인하세요.") from error
