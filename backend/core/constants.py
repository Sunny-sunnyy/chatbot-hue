"""Shared domain constants placed at the bottom `core` layer."""

MAP_PREFIX = "https://www.google.com/maps/search/"
MAP_BASE = "https://www.google.com/maps/search/?api=1&query="
TILE_TEMPLATE = "https://services.arcgisonline.com/ArcGIS/rest/services/World_Topo_Map/MapServer/tile/{z}/{y}/{x}"
TILE_DARK_BASE_TEMPLATE = (
    "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Base/MapServer/tile/{z}/{y}/{x}"
)
TILE_DARK_REF_TEMPLATE = (
    "https://services.arcgisonline.com/ArcGIS/rest/services/Canvas/World_Dark_Gray_Reference/MapServer/tile/{z}/{y}/{x}"
)

ITINERARY_IMAGE_PREFIX = "/anh/lich/"
LODGING_IMAGE_PREFIX = "/anh/khach_san/"
