"""Capture and compare aggregate launch metrics from itch.io."""

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from urllib.error import URLError
from urllib.request import Request, urlopen


FIELDS = ("views_count", "purchases_count", "downloads_count")


def read_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def fetch_games():
    token = os.environ.get("ITCH_API_KEY", "").strip()
    if not token:
        raise ValueError("Set ITCH_API_KEY for this process or supply --from-json.")
    request = Request("https://api.itch.io/profile/games")
    request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=15) as response:
            return json.load(response)
    except URLError as exc:
        raise ValueError("Could not fetch itch.io metrics. Check network access and the credential.") from exc


def parse_games(payload):
    if not isinstance(payload, dict) or payload.get("errors") or not isinstance(payload.get("games"), list):
        raise ValueError("Expected an itch.io profile/games response with a games array.")
    titles = {}
    for game in payload["games"]:
        if not isinstance(game, dict):
            raise ValueError("Invalid game in games array.")
        game_id = game.get("id")
        if type(game_id) is not int or game_id < 1 or game_id in titles:
            raise ValueError("Invalid or duplicate product ID in games array.")
        titles[game_id] = game
    return titles


def totals(game):
    if any(type(game.get(field)) is not int or game[field] < 0 for field in FIELDS):
        raise ValueError("Product counters must be nonnegative integers.")
    if not isinstance(game.get("title"), str) or not game["title"].strip():
        raise ValueError("Product title is missing.")
    return {field: game[field] for field in ("id", "title", *FIELDS)}


def capture(payload, game_ids, timestamp):
    games = parse_games(payload)
    if len(set(game_ids)) != len(game_ids):
        raise ValueError("Pass each product ID once.")
    if any(game_id not in games for game_id in game_ids):
        raise ValueError("A requested product is missing from the response.")
    return {"captured_at": timestamp.isoformat(timespec="seconds"), "games": [totals(games[i]) for i in game_ids]}


def timestamp(snapshot):
    value = snapshot.get("captured_at")
    if not isinstance(value, str):
        raise ValueError("A snapshot is missing its capture timestamp.")
    date = datetime.fromisoformat(value)
    if date.tzinfo is None:
        raise ValueError("Capture timestamps must include a time zone.")
    return date


def compare(baseline, latest):
    old = parse_games(baseline)
    current = parse_games(latest)
    if not old or old.keys() != current.keys():
        raise ValueError("Compare snapshots of the same products.")
    elapsed = (timestamp(latest) - timestamp(baseline)).total_seconds()
    if elapsed <= 0:
        raise ValueError("The latest snapshot must have a later timestamp.")
    products = []
    for game_id in current:
        before, after = totals(old[game_id]), totals(current[game_id])
        changes = {field: after[field] - before[field] for field in FIELDS}
        views, purchases = changes["views_count"], changes["purchases_count"]
        ratio = None
        if views > 0 and 0 <= purchases <= views:
            ratio = round(100 * purchases / views, 2)
        products.append({
            "id": game_id, "title": after["title"], "changes": changes,
            "purchases_per_100_views": ratio,
        })
    return {"elapsed_days": round(elapsed / 86400, 4), "products": products}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    snapshot = commands.add_parser("capture", help="Write one snapshot to standard output")
    snapshot.add_argument("--game-id", type=int, action="append", required=True)
    snapshot.add_argument("--from-json", help="Read a saved API response for an offline capture")
    report = commands.add_parser("compare", help="Compare two snapshots")
    report.add_argument("baseline")
    report.add_argument("latest")
    args = parser.parse_args()
    try:
        if args.command == "compare":
            result = compare(read_json(args.baseline), read_json(args.latest))
        else:
            payload = read_json(args.from_json) if args.from_json else fetch_games()
            result = capture(payload, args.game_id, datetime.now(timezone.utc))
    except (ValueError, OSError) as exc:
        print(f"itch launch report: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
