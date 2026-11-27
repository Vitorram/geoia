"""On-demand Google Places photo lookup. Google photo content is never cached."""

import asyncio
import logging
import math
from urllib.parse import quote

import httpx

from app.core.config import settings
from app.schemas.place import PlacePhoto, PlacePhotoAuthor, PlacePhotoLookupRequest
from app.services.places import haversine_m

logger = logging.getLogger(__name__)

GOOGLE_PLACES_SEARCH_URL = "https://places.googleapis.com/v1/places:searchText"
GOOGLE_PLACES_ROOT = "https://places.googleapis.com/v1/"
MAX_PHOTOS_PER_PLACE = 3


def _safe_https_url(value: object, *, allowed_hosts: tuple[str, ...]) -> str | None:
    if not isinstance(value, str):
        return None
    candidate = value if value.startswith("https://") else f"https:{value}" if value.startswith("//") else ""
    if not candidate:
        return None
    from urllib.parse import urlsplit

    parsed = urlsplit(candidate)
    if parsed.scheme != "https" or parsed.hostname not in allowed_hosts or parsed.username or parsed.password:
        return None
    return candidate


async def find_place_photos(place: PlacePhotoLookupRequest) -> list[PlacePhoto]:
    api_key = settings.google_places_api_key
    if not api_key or not api_key.get_secret_value().strip() or not place.name.strip():
        return []

    query = place.name.strip()
    if place.address and place.address.strip():
        query = f"{query}, {place.address.strip()}"
    timeout = min(settings.places_timeout_seconds, 15.0)
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key.get_secret_value(),
        "X-Goog-FieldMask": "places.id,places.displayName,places.location,places.photos,places.googleMapsUri",
    }
    body = {
        "textQuery": query,
        "maxResultCount": 1,
        "languageCode": "pt-BR",
        "locationBias": {
            "circle": {
                "center": {"latitude": place.latitude, "longitude": place.longitude},
                "radius": 1500,
            }
        },
    }

    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(GOOGLE_PLACES_SEARCH_URL, json=body, headers=headers)
            if response.status_code != 200:
                logger.info("Google Places photo search unavailable (HTTP %s).", response.status_code)
                return []
            candidates = response.json().get("places", [])
            if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
                return []
            candidate = candidates[0]
            location = candidate.get("location") or {}
            try:
                candidate_latitude = float(location["latitude"])
                candidate_longitude = float(location["longitude"])
                if not all(map(math.isfinite, (candidate_latitude, candidate_longitude))):
                    return []
            except (KeyError, TypeError, ValueError, OverflowError):
                return []
            if haversine_m(place.latitude, place.longitude, candidate_latitude, candidate_longitude) > 1500:
                return []

            raw_photos = candidate.get("photos")
            if not isinstance(raw_photos, list):
                return []
            maps_uri = _safe_https_url(candidate.get("googleMapsUri"), allowed_hosts=("www.google.com", "maps.google.com"))
            photos = [item for item in raw_photos[:MAX_PHOTOS_PER_PLACE] if isinstance(item, dict)]
            media_results = await asyncio.gather(*(
                _resolve_photo(client, photo, headers, maps_uri) for photo in photos
            ))
            return [photo for photo in media_results if photo is not None]
    except (httpx.HTTPError, TimeoutError, ValueError, TypeError, AttributeError):
        logger.info("Google Places photo lookup failed.")
        return []


async def _resolve_photo(
    client: httpx.AsyncClient,
    photo: dict,
    headers: dict[str, str],
    maps_uri: str | None,
) -> PlacePhoto | None:
    resource_name = photo.get("name")
    if not isinstance(resource_name, str) or not resource_name.startswith("places/") or "/photos/" not in resource_name:
        return None
    media_url = f"{GOOGLE_PLACES_ROOT}{quote(resource_name, safe='/')}/media"
    try:
        response = await client.get(
            media_url,
            params={"maxWidthPx": "900", "skipHttpRedirect": "true"},
            headers=headers,
        )
        if response.status_code != 200:
            return None
        photo_uri = _safe_https_url(response.json().get("photoUri"), allowed_hosts=("lh3.googleusercontent.com", "lh4.googleusercontent.com", "lh5.googleusercontent.com", "lh6.googleusercontent.com"))
        if not photo_uri:
            return None
        raw_attributions = photo.get("authorAttributions")
        author_attributions = []
        if isinstance(raw_attributions, list):
            for author in raw_attributions[:10]:
                if not isinstance(author, dict):
                    continue
                author_name = author.get("displayName")
                if not isinstance(author_name, str) or not author_name.strip():
                    continue
                author_uri = _safe_https_url(author.get("uri"), allowed_hosts=("maps.google.com", "www.google.com"))
                author_attributions.append(PlacePhotoAuthor(name=author_name.strip()[:200], url=author_uri))
        attribution = ", ".join(author.name for author in author_attributions)[:200] or "Google Maps"
        return PlacePhoto(url=photo_uri, attribution=attribution, author_attributions=author_attributions, google_maps_url=maps_uri)
    except (httpx.HTTPError, TimeoutError, ValueError, TypeError, AttributeError):
        return None
