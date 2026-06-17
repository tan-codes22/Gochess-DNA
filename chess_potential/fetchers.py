"""Live game fetchers for Lichess and Chess.com (standard library only).

Both public APIs are read-only and free. A Lichess personal access token is
*optional* (it raises rate limits and allows more games); Chess.com requires
no key but does require a descriptive User-Agent.

Each fetcher returns a list of raw game dicts in that platform's native shape;
`importers.py` maps them into `Game` objects.
"""

from __future__ import annotations

import json
import ssl
import time
import urllib.request
import urllib.error
import urllib.parse

_UA = "ChessPotentialEngine/1.0 (https://github.com/local/chess-potential)"


def _ssl_context() -> ssl.SSLContext:
    """A verifying TLS context.

    Several Python.org macOS builds ship without the system root certificates
    wired into ``ssl.create_default_context()``, which breaks HTTPS to the
    chess APIs. Prefer ``certifi``'s bundle when present; otherwise fall back
    to the default context (which works on most Linux installs).
    """
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


_SSL = _ssl_context()


class FetchError(RuntimeError):
    pass


def _request(url: str, headers: dict, timeout: float = 20.0):
    req = urllib.request.Request(url, headers=headers)
    try:
        return urllib.request.urlopen(req, timeout=timeout, context=_SSL)
    except urllib.error.HTTPError as e:
        if e.code == 404:
            raise FetchError(f"Not found (404): {url.split('?')[0]}") from e
        if e.code == 429:
            raise FetchError("Rate limited (429). Wait a minute or add a Lichess token.") from e
        raise FetchError(f"HTTP {e.code} for {url.split('?')[0]}") from e
    except urllib.error.URLError as e:
        raise FetchError(f"Network error: {e.reason}") from e


# --------------------------------------------------------------------------
# Lichess
# --------------------------------------------------------------------------
def fetch_lichess(username: str, token: str | None = None, max_games: int = 80,
                  timeout: float = 30.0) -> list[dict]:
    """Stream a user's most recent games as parsed NDJSON dicts."""
    username = username.strip()
    params = (
        f"max={int(max_games)}&opening=true&accuracy=true&clocks=true"
        f"&moves=true&sort=dateDesc&rated=true"
    )
    url = f"https://lichess.org/api/games/user/{urllib.parse.quote(username)}?{params}"
    headers = {"Accept": "application/x-ndjson", "User-Agent": _UA}
    if token:
        headers["Authorization"] = f"Bearer {token.strip()}"

    try:
        resp = _request(url, headers, timeout)
    except FetchError as e:
        if "404" in str(e):
            raise FetchError(f"Lichess user '{username}' not found. Check the spelling.") from e
        raise
    games: list[dict] = []
    for line in resp:
        line = line.strip()
        if line:
            games.append(json.loads(line))
    if not games:
        raise FetchError(f"No rated games found for Lichess user '{username}'.")
    return games


def lichess_profile(username: str, token: str | None = None) -> dict:
    headers = {"User-Agent": _UA}
    if token:
        headers["Authorization"] = f"Bearer {token.strip()}"
    url = f"https://lichess.org/api/user/{urllib.parse.quote(username.strip())}"
    return json.loads(_request(url, headers).read())


# --------------------------------------------------------------------------
# Chess.com
# --------------------------------------------------------------------------
def fetch_chesscom(username: str, max_games: int = 80, timeout: float = 30.0) -> list[dict]:
    """Fetch a user's most recent games by walking monthly archives backwards."""
    username = username.strip().lower()
    headers = {"User-Agent": _UA}

    arch_url = f"https://api.chess.com/pub/player/{urllib.parse.quote(username)}/games/archives"
    try:
        archives = json.loads(_request(arch_url, headers, timeout).read()).get("archives", [])
    except FetchError as e:
        if "404" in str(e):
            raise FetchError(f"Chess.com user '{username}' not found. Check the spelling.") from e
        raise
    if not archives:
        raise FetchError(f"No game archives found for Chess.com user '{username}'.")

    games: list[dict] = []
    for month_url in reversed(archives):                # newest months first
        month = json.loads(_request(month_url, headers, timeout).read()).get("games", [])
        for g in reversed(month):                       # newest games first
            if g.get("rules") == "chess":
                games.append(g)
                if len(games) >= max_games:
                    return games
        time.sleep(0.2)                                  # be polite to the API
    if not games:
        raise FetchError(f"No standard-chess games found for Chess.com user '{username}'.")
    return games
