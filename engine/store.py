"""Lettura e scrittura dei JSON pubblicati, sempre validati contro schema/signal.schema.json."""
import datetime as dt
import json
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator

ROOT = Path(__file__).parents[1]
SCHEMA = json.loads((ROOT / "schema/signal.schema.json").read_text(encoding="utf-8"))


def stamp(t: dt.datetime) -> str:
    return t.astimezone(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")


def validate(kind: str, data: Any) -> None:
    Draft202012Validator({**SCHEMA, "$ref": f"#/$defs/{kind}"}).validate(data)


def write(path: Path, kind: str, data: Any) -> None:
    validate(kind, data)
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(data, ensure_ascii=False, indent=1, allow_nan=False) + "\n"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(text, encoding="utf-8")
    temporary.replace(path)


def read(path: Path, kind: str) -> Any:
    data = json.loads(path.read_text(encoding="utf-8"))
    validate(kind, data)
    return data


class Store:
    """Archivio in sola aggiunta: un segnale pubblicato non si modifica e non si cancella."""

    def __init__(self, folder: Path) -> None:
        self.folder = folder

    def signals_path(self, market: str, session: dt.date) -> Path:
        return self.folder / "signals" / market / f"{session}.json"

    def signals(self, market: str) -> list[dict]:
        return [s for p in sorted((self.folder / "signals" / market).glob("*.json"))
                for s in read(p, "signals_file")["signals"]]

    def outcomes(self, market: str) -> dict[str, dict]:
        return {o["signal_id"]: o for p in sorted((self.folder / "outcomes" / market).glob("*.json"))
                for o in read(p, "outcomes_file")["outcomes"]}

    def add_signals(self, market: str, session: dt.date, published_at: str, signals: list[dict]) -> None:
        path = self.signals_path(market, session)
        if path.exists():
            raise FileExistsError(path)
        write(path, "signals_file", {"schema_version": 1, "market": market, "session": str(session),
                                     "published_at": published_at, "signals": signals})

    def add_outcomes(self, market: str, session: dt.date, new: list[dict]) -> None:
        known = self.outcomes(market)
        new = [o for o in new if o["signal_id"] not in known]
        if not new:
            return
        path = self.folder / "outcomes" / market / f"{session}.json"
        old = read(path, "outcomes_file")["outcomes"] if path.exists() else []
        write(path, "outcomes_file", {"schema_version": 1, "market": market, "outcomes": old + new})
