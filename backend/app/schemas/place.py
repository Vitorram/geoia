"""Schemas validados da busca limitada de estabelecimentos."""

from enum import Enum

from pydantic import BaseModel, ConfigDict, Field


class PlaceCategory(str, Enum):
    PIZZARIA = "pizzaria"
    RESTAURANTE = "restaurante"
    CAFETERIA = "cafeteria"
    FARMACIA = "farmácia"
    SUPERMERCADO = "supermercado"


class PlaceSearchType(str, Enum):
    """Specific food searches that refine the broad restaurant/cafe category."""

    HAMBURGER = "hamburger"
    BARBECUE = "barbecue"
    SUSHI = "sushi"
    STEAKHOUSE = "steakhouse"
    JAPANESE = "japanese"
    ITALIAN = "italian"
    MEXICAN = "mexican"
    SEAFOOD = "seafood"
    CHICKEN = "chicken"
    ICE_CREAM = "ice_cream"


class NearbyPlacesRequest(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    category: PlaceCategory
    radius_m: int = Field(default=3000, gt=0, le=5000)


class NearbyPlace(BaseModel):
    osm_id: str
    source: str | None = None
    name: str | None = None
    category: PlaceCategory
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    distance_m: int = Field(ge=0)
    address: str | None = None


class NearbyPlacesResponse(BaseModel):
    results: list[NearbyPlace]
    attribution: str | None = None


class PlacePhotoLookupRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=200)
    address: str | None = Field(default=None, max_length=400)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PlacePhotoAuthor(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    url: str | None = Field(default=None, max_length=500)


class PlacePhoto(BaseModel):
    url: str = Field(pattern=r"^https://")
    attribution: str = Field(min_length=1, max_length=200)
    author_attributions: list[PlacePhotoAuthor] = Field(default_factory=list, max_length=10)
    google_maps_url: str | None = Field(default=None, max_length=500)
    source: str = "google_places"
    verified: bool = True


class PlacePhotosResponse(BaseModel):
    photos: list[PlacePhoto]


class RouteCoordinates(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PlaceRouteRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    origin: RouteCoordinates
    destination: RouteCoordinates
    mode: str = Field(default="driving", pattern="^(driving|walking|cycling)$")


class PlaceRouteResponse(BaseModel):
    distance_m: float = Field(ge=0)
    duration_s: float = Field(ge=0)
    # GeoJSON order: [longitude, latitude].
    coordinates: list[tuple[float, float]] = Field(min_length=2, max_length=10000)
    attribution: str
