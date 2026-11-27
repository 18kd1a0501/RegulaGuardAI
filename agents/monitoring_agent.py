import hashlib
import requests
import xml.etree.ElementTree as ET

from datetime import datetime, timezone
from urllib.parse import urlparse

from services.storage_service import (
    save_data,
    load_data
)


SOURCES = {
    "RBI": {
        "name": "Reserve Bank of India",
        "url": "https://rbi.org.in/notifications_rss.xml"
    },
    "SEBI": {
        "name": "Securities and Exchange Board of India",
        "url": "https://www.sebi.gov.in/sebirss.xml"
    }
}


def current_time():

    return datetime.now(
        timezone.utc
    ).isoformat()


def create_update_id(source, title, link):

    value = f"{source}|{title}|{link}"

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()[:16]


def is_official_link(link, source):

    parsed = urlparse(link)

    host = parsed.hostname or ""

    domains = {
        "RBI": "rbi.org.in",
        "SEBI": "sebi.gov.in"
    }

    domain = domains[source]

    return (
        parsed.scheme == "https"
        and (
            host == domain
            or host.endswith("." + domain)
        )
    )


def fetch_updates(source):

    config = SOURCES[source]

    response = requests.get(
        config["url"],
        headers={
            "User-Agent": "RegulaGuardAI/1.0"
        },
        timeout=15
    )

    response.raise_for_status()

    root = ET.fromstring(response.content)

    items = root.findall(".//item")

    if not items:

        raise ValueError(
            "No RSS items found. "
            "The source format may have changed."
        )

    updates = []

    for item in items[:20]:

        title = (
            item.findtext("title") or ""
        ).strip()

        link = (
            item.findtext("link") or ""
        ).strip()

        published = (
            item.findtext("pubDate") or
            "Not specified"
        )

        if not title or not link:
            continue

        if not is_official_link(link, source):
            continue

        updates.append({
            "update_id": create_update_id(
                source, title, link
            ),
            "source": source,
            "title": title,
            "link": link,
            "published": published,
            "discovered_at": current_time(),
            "status": "New",
            "mode": "Live"
        })

    if not updates:

        raise ValueError(
            "No valid official update links found"
        )

    return updates


def generate_demo_updates(version=1):

    records = [
        {
            "source": "Demo RBI",
            "title": (
                "Synthetic update: "
                "Privileged access review"
            )
        },
        {
            "source": "Demo SEBI",
            "title": (
                "Synthetic update: "
                "Data retention controls"
            )
        }
    ]

    if version >= 2:

        records.append({
            "source": "Demo RBI",
            "title": (
                "Synthetic update: "
                "Security incident reporting"
            )
        })

    updates = []

    for record in records:

        source = record["source"]
        title = record["title"]

        updates.append({
            "update_id": create_update_id(
                source, title, ""
            ),
            "source": source,
            "title": title,
            "link": "",
            "published": "Synthetic test data",
            "discovered_at": current_time(),
            "status": "New",
            "mode": "Demo"
        })

    return updates


def load_updates(mode="Live"):

    return load_data(
        f"regulatory_updates_{mode.lower()}",
        []
    )


def monitor_regulations(
    sources=None,
    demo=False,
    demo_version=1
):

    mode = "Demo" if demo else "Live"

    storage_key = (
        f"regulatory_updates_{mode.lower()}"
    )

    existing = load_updates(mode)

    known_ids = {
        item["update_id"]
        for item in existing
    }

    discovered = []

    errors = []

    successful_sources = []

    if demo:

        discovered = generate_demo_updates(
            demo_version
        )

        successful_sources.append(
            "Synthetic test feed"
        )

    else:

        for source in sources or []:

            try:

                updates = fetch_updates(source)

                discovered.extend(updates)

                successful_sources.append(source)

            except Exception as error:

                errors.append({
                    "source": source,
                    "error": str(error)
                })

    new_updates = []

    for item in discovered:

        if item["update_id"] not in known_ids:

            existing.append(item)

            new_updates.append(item)

            known_ids.add(item["update_id"])

    save_data(storage_key, existing)

    result = {
        "mode": mode,
        "checked_at": current_time(),
        "new_count": len(new_updates),
        "total_count": len(existing),
        "successful_sources": successful_sources,
        "errors": errors
    }

    save_data(
        f"monitoring_last_run_{mode.lower()}",
        result
    )

    return result


def mark_as_reviewed(update_id, mode):

    updates = load_updates(mode)

    for item in updates:

        if item["update_id"] == update_id:

            item["status"] = "Reviewed"

            item["reviewed_at"] = current_time()

    save_data(
        f"regulatory_updates_{mode.lower()}",
        updates
    )