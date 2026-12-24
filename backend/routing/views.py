from __future__ import annotations

import logging

from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import APIView

from .serializers import AnalyzeRouteRequestSerializer
from .services.analyzer import analyze_trip
from .services.constants import DEMO_CORRIDORS, VALID_SAMPLE_INTERVALS
from .services.geocoding import GeocodingError, geocode_query
from .services.osrm import RoutingError
from .services.weather import WeatherError

logger = logging.getLogger(__name__)


class HealthView(APIView):
    def get(self, request):
        return Response(
            {
                "status": "ok",
                "service": "spotter-weather-routing-api",
                "sample_intervals_miles": list(VALID_SAMPLE_INTERVALS),
            }
        )


class DemoCorridorsView(APIView):
    def get(self, request):
        return Response({"corridors": DEMO_CORRIDORS})


class GeocodeView(APIView):
    def get(self, request):
        q = request.query_params.get("q", "").strip()
        if len(q) < 2:
            return Response({"results": []})
        limit_raw = request.query_params.get("limit", "5")
        try:
            limit = max(1, min(8, int(limit_raw)))
        except ValueError:
            limit = 5
        results = geocode_query(q, limit=limit)
        return Response({"results": results})


class AnalyzeRoutesView(APIView):
    def post(self, request):
        serializer = AnalyzeRouteRequestSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"error": "Invalid request parameters.", "details": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        data = serializer.validated_data
        try:
            result = analyze_trip(
                origin_input=data["origin"],
                destination_input=data["destination"],
                departure_utc=data["departure_time"],
                load_weight_lb=data["load_weight_lb"],
                sample_interval_miles=data["sample_interval_miles"],
                include_heatmap=data["include_heatmap"],
            )
            return Response(result, status=status.HTTP_200_OK)
        except GeocodingError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        except RoutingError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except WeatherError as exc:
            return Response({"error": str(exc)}, status=status.HTTP_502_BAD_GATEWAY)
        except Exception as exc:
            logger.exception("Unhandled error in AnalyzeRoutesView: %s", exc)
            return Response(
                {"error": "An unexpected server error occurred while analyzing routes."},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )
