"""Cached GET against the OpenAlex API, through the network layer of verify_references (fetch_json,
SETTINGS, USER_AGENT). Cache entries are {"fetched": "<ISO date>", "data": ...} and are refetched
when older than CACHE_DAYS. The API key and the mailto address go into the request URL only when
given, and never into the cache key. A cache file that cannot be read or written, or that holds an
entry without data or an ISO fetched date, raises SearchInputError."""

import datetime
import json
import os
import urllib.parse

import verify_references

from .errors import SearchInputError

CACHE_DAYS = 90


def configure_network(api_key, mailto, delay):
    verify_references.SETTINGS.update(openalex_key=api_key, mailto=mailto, delay=delay)


def load_cache(path):
    if path is None:
        return None
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as cache_file:
            cache = json.load(cache_file)
    except (OSError, ValueError) as error:
        raise SearchInputError(f"cannot read cache {path}: {error}") from error
    check_cache(path, cache)
    return cache


def check_cache(path, cache):
    if not isinstance(cache, dict):
        raise SearchInputError(f"{path}: the cache must be a JSON object of cached responses")
    broken = [cache_key for cache_key, entry in cache.items() if not is_cache_entry(entry)]
    if broken:
        raise SearchInputError(f"{path}: {len(broken)} cache entries lack 'data' or an ISO 'fetched' "
                               f"date, first {broken[0]}; delete the file to rebuild the cache")


def is_cache_entry(entry):
    if not (isinstance(entry, dict) and "data" in entry and isinstance(entry.get("fetched"), str)):
        return False
    try:
        datetime.date.fromisoformat(entry["fetched"])
    except ValueError:
        return False
    return True


def save_cache(path, cache):
    if path is None:
        return
    try:
        with open(path, "w", encoding="utf-8") as cache_file:
            json.dump(cache, cache_file, ensure_ascii=False)
    except OSError as error:
        raise SearchInputError(f"cannot write cache {path}: {error}") from error


def openalex_get(path, params, cache):
    if cache is None:
        return fetch_openalex(path, params)
    cache_key = request_url(path, params)
    today = datetime.date.today()
    if not is_fresh(cache.get(cache_key), today):
        cache[cache_key] = {"fetched": today.isoformat(), "data": fetch_openalex(path, params)}
    return cache[cache_key]["data"]


def fetch_openalex(path, params):
    return verify_references.fetch_json(request_url(path, with_credentials(params)))


def request_url(path, params):
    query = urllib.parse.urlencode(sorted(params.items()))
    return verify_references.OPENALEX + path + (f"?{query}" if query else "")


def with_credentials(params):
    settings = verify_references.SETTINGS
    credentials = {"api_key": settings["openalex_key"], "mailto": settings["mailto"]}
    return dict(params, **{name: value for name, value in credentials.items() if value})


def is_fresh(entry, today):
    if entry is None:
        return False
    age = today - datetime.date.fromisoformat(entry["fetched"])
    return age.days <= CACHE_DAYS
