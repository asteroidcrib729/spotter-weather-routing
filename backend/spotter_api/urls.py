from pathlib import Path

from django.conf import settings
from django.http import FileResponse, HttpResponseNotFound
from django.urls import include, path, re_path


def serve_spa_index(request):
    """Serve compiled React index.html when running as a Docker monolith."""
    index_path = Path(settings.BASE_DIR) / "static_spa" / "index.html"
    if index_path.exists():
        return FileResponse(open(index_path, "rb"), content_type="text/html")
    return HttpResponseNotFound(
        "Spotter Weather Routing API is running. Use /api/health/ or /api/routes/analyze/."
    )


urlpatterns = [
    path("api/", include("routing.urls")),
    re_path(r"^(?!api/).*$", serve_spa_index),
]
