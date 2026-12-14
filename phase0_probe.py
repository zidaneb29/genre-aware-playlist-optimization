"""Offline checks only. No network, authorization, persistence or write client."""

from pathlib import Path
import re


def valid_config(source: str) -> bool:
    """Accept a conservative subset of dotenv syntax, without interpolation."""
    expected = {"SPOTIFY_CLIENT_ID", "SPOTIFY_REDIRECT_URI"}
    fields: dict[str, str] = {}
    for line in source.splitlines():
        key, sep, value = line.partition("=")
        key = key.strip()
        if key not in expected:
            continue
        if not sep or key in fields:
            return False
        value = value.strip()
        if len(value) >= 2 and value[0] in ("'", '"') and value[-1] == value[0]:
            value = value[1:-1]
        fields[key] = value
    return (
        bool(re.fullmatch(r"[A-Za-z0-9]+", fields.get("SPOTIFY_CLIENT_ID", "")))
        and fields.get("SPOTIFY_REDIRECT_URI") == "http://127.0.0.1:8000/callback"
    )


def inspect_pages(
    pages: list[dict], before: str, after: str
) -> list[tuple[int, str]]:
    """Classify synthetic slots by original offset, never by unique song ID."""
    if not before or before != after or not pages:
        raise ValueError("unstable snapshot or missing pages")
    total = pages[0].get("total")
    if type(total) is not int or total < 0:
        raise ValueError("invalid total")
    slots: list[tuple[int, str]] = []
    seen: set[str] = set()
    for index, page in enumerate(pages):
        rows = page.get("items")
        if (page.get("offset") != len(slots) or page.get("total") != total
                or not isinstance(rows, list) or len(rows) > 100
                or (not rows and total) or "next" not in page):
            raise ValueError("inconsistent page")
        link = page["next"]
        if index == len(pages) - 1:
            if link is not None:
                raise ValueError("missing page")
        elif not isinstance(link, str) or not link or link in seen:
            raise ValueError("invalid continuation")
        else:
            seen.add(link)
        for row in rows:
            if not isinstance(row, dict) or "item" not in row:
                raise ValueError("unexpected wrapper")
            item = row["item"]
            if row.get("is_local") is True:
                kind = "local"
            elif item is None:
                kind = "unavailable"
            elif not isinstance(item, dict):
                raise ValueError("unexpected item")
            elif item.get("type") == "episode":
                kind = "episode"
            elif item.get("type") != "track":
                kind = "unknown"
            elif item.get("is_playable") is False or item.get("restrictions"):
                kind = "unavailable"
            elif not item.get("id") or row.get("is_local") is not False:
                kind = "unknown"
            else:
                kind = "catalog"
            slots.append((len(slots), kind))
    if len(slots) != total:
        raise ValueError("incomplete population")
    return slots


def simulate(order: list[int], start: int, length: int, gap: int) -> list[int]:
    """Move a contiguous range before a gap in the original sequence."""
    end = start + length
    if (len(set(order)) != len(order) or not 0 <= start < end <= len(order)
            or not 0 <= gap <= len(order) or start < gap < end):
        raise ValueError("invalid occurrence list or range")
    rest = order[:start] + order[end:]
    target = gap - length if gap >= end else gap
    return rest[:target] + order[start:end] + rest[target:]


def read_delay(status: int, reason: str | None, header: str, retries: int) -> int | None:
    """None means stop. Only ordinary, explicitly timed read throttles retry."""
    if (status == 429 and reason is None and 0 <= retries < 3
            and re.fullmatch(r"[0-9]{1,9}", header)):
        return int(header)
    return None


if __name__ == "__main__":
    try:
        ok = valid_config(Path(__file__).with_name(".env").read_text("utf-8-sig"))
    except (OSError, UnicodeError):
        ok = False
    print("Local configuration syntax:", "PASS" if ok else "CHECK REQUIRED")
    raise SystemExit(0 if ok else 1)
