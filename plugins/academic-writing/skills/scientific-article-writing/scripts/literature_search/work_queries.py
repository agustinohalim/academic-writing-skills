"""The three OpenAlex queries of search_literature.py: keyword search, forward citations
(filter=cites:<W-id>), and backward references (referenced_works fetched in batches of 50 with
filter=openalex:W1|W2|...). Each returns (hits, rows); hits is OpenAlex meta.count for a search or
citations, and the length of referenced_works for references. An identifier that is neither a
W-id nor a DOI, or a work OpenAlex does not know, raises SearchInputError; a list query OpenAlex
answers with nothing raises verify_references.NetworkError."""

import re
import urllib.parse

import verify_references

from .errors import SearchInputError
from .openalex_client import openalex_get

SELECT = ("id,doi,display_name,publication_year,authorships,primary_location,cited_by_count,"
          "is_retracted,type")
REFERENCES_SELECT = "id,referenced_works"
PAGE_MAX = 200
BATCH = 50
DOI_SAFE_CHARACTERS = "/:;()"
WORK_ID = re.compile(r"(?:https?://openalex\.org/)?(W\d+)", re.I)


def build_filter(from_year, to_year, work_type):
    parts = [(from_year, f"from_publication_date:{from_year}-01-01"),
             (to_year, f"to_publication_date:{to_year}-12-31"),
             (work_type, f"type:{work_type}")]
    return ",".join(part for value, part in parts if value)


def search_works(query, filters, limit, cache):
    params = {"search": query, "select": SELECT}
    if filters:
        params["filter"] = filters
    return fetch_pages(params, limit, cache)


def citing_works(identifier, limit, cache):
    cited_id = parse_work_id(identifier) or parse_work_id(fetch_work(identifier, cache)["id"])
    return fetch_pages({"filter": f"cites:{cited_id}", "select": SELECT}, limit, cache)


def referenced_works(identifier, limit, cache):
    reference_urls = fetch_work(identifier, cache).get("referenced_works") or []
    reference_ids = [parse_work_id(url) for url in reference_urls[:limit]]
    batches = [reference_ids[start:start + BATCH] for start in range(0, len(reference_ids), BATCH)]
    return len(reference_urls), [row for batch in batches for row in fetch_batch(batch, cache)]


def fetch_work(identifier, cache):
    work = openalex_get(work_path(identifier), {"select": REFERENCES_SELECT}, cache)
    if work is None:
        raise SearchInputError(f"OpenAlex has no work for {identifier}")
    return work


def work_path(identifier):
    openalex_id = parse_work_id(identifier)
    if openalex_id:
        return f"/works/{openalex_id}"
    doi_match = verify_references.DOI_RE.fullmatch(identifier.strip())
    if doi_match is None:
        raise SearchInputError(f"not an OpenAlex W-id or a DOI: {identifier!r}")
    doi = verify_references.clean_doi(doi_match.group(1))
    return f"/works/doi:{urllib.parse.quote(doi, safe=DOI_SAFE_CHARACTERS)}"


def parse_work_id(text):
    match = WORK_ID.fullmatch(text.strip())
    return match.group(1).upper() if match else None


def fetch_batch(work_ids, cache):
    params = {"filter": "openalex:" + "|".join(work_ids), "select": SELECT}
    _, rows = fetch_pages(params, len(work_ids), cache)
    return rows


def fetch_pages(params, limit, cache):
    per_page = min(limit, PAGE_MAX)
    hits, works, page = 0, [], 1
    while len(works) < limit:
        response = openalex_get("/works", dict(params, page=page, per_page=per_page), cache)
        if response is None:
            query = params.get("search") or params.get("filter")
            raise verify_references.NetworkError(f"OpenAlex returned no results page {page} for {query}")
        hits, page_works = response["meta"]["count"], response["results"]
        works += page_works
        if len(page_works) < per_page:
            break
        page += 1
    return hits, [work_row(work) for work in works[:limit]]


def work_row(work):
    record = verify_references.record_openalex(work)
    return dict(record, id=parse_work_id(work["id"]), first_author=(record["families"] or [""])[0],
                cited_by=work.get("cited_by_count") or 0, retracted=bool(work.get("is_retracted")))
