"""Small, on-demand route lookups through the public OSM/FOSSGIS OSRM demo."""

import asyncio
import math
import time

import httpx

from app.schemas.place import PlaceRouteRequest, PlaceRouteResponse
from app.services.places import haversine_m

ROUTING_BASES = {
    "driving": ("https://routing.openstreetmap.de/routed-car/route/v1/driving", "car"),
    "walking": ("https://routing.openstreetmap.de/routed-foot/route/v1/driving", "foot"),
    "cycling": ("https://routing.openstreetmap.de/routed-bike/route/v1/driving", "bike"),
}
ROUTING_ATTRIBUTION = "OpenStreetMap contributors · FOSSGIS/OSRM"
MAX_ROUTE_DISTANCE_M = 15_000
MIN_REQUEST_INTERVAL_S = 1.0


class RouteUnavailable(Exception):
    pass


class OSMRoutingProvider:
    def __init__(self) -> None:
        self._lock = asyncio.Lock()
        self._last_request = 0.0

    async def _throttle(self) -> None:
        async with self._lock:
            delay = MIN_REQUEST_INTERVAL_S - (time.monotonic() - self._last_request)
            if delay > 0:
                await asyncio.sleep(delay)
            self._last_request = time.monotonic()

    async def route(self, request: PlaceRouteRequest) -> PlaceRouteResponse:
        straight_distance = haversine_m(
            request.origin.latitude, request.origin.longitude,
            request.destination.latitude, request.destination.longitude,
        )
        if straight_distance > MAX_ROUTE_DISTANCE_M:
            raise RouteUnavailable

        base_url, mode_label = ROUTING_BASES[request.mode]
        coordinates = (
            f"{request.origin.longitude:.6f},{request.origin.latitude:.6f};"
            f"{request.destination.longitude:.6f},{request.destination.latitude:.6f}"
        )
        await self._throttle()
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                response = await client.get(
                    f"{base_url}/{coordinates}",
                    params={"overview": "full", "geometries": "geojson", "steps": "false"},
                    headers={"User-Agent": "GeoIA/0.1 (student route demo)"},
                )
            if response.status_code != 200:
                raise RouteUnavailable
            route = response.json()["routes"][0]
            distance_m = float(route["distance"])
            duration_s = float(route["duration"])
            raw_coordinates = route["geometry"]["coordinates"]
            if not math.isfinite(distance_m) or not math.isfinite(duration_s) or distance_m < 0 or duration_s < 0:
                raise RouteUnavailable
            points = []
            for point in raw_coordinates:
                if not isinstance(point, list) or len(point) != 2:
                    continue
                lon, lat = float(point[0]), float(point[1])
                if math.isfinite(lon) and math.isfinite(lat) and -180 <= lon <= 180 and -90 <= lat <= 90:
                    points.append((lon, lat))
            if len(points) < 2:
                raise RouteUnavailable
            return PlaceRouteResponse(
                distance_m=distance_m, duration_s=duration_s,
                coordinates=points, attribution=f"{ROUTING_ATTRIBUTION} · {mode_label}",
            )
        except (httpx.HTTPError, TimeoutError, ValueError, TypeError, KeyError, IndexError, AttributeError):
            raise RouteUnavailable from None


_provider = OSMRoutingProvider()


def get_routing_provider() -> OSMRoutingProvider:
    return _provider
