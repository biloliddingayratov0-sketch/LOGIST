import html
import os

import requests
from rest_framework.decorators import api_view, throttle_classes
from rest_framework.response import Response
from rest_framework.throttling import UserRateThrottle


class SearchThrottle(UserRateThrottle):
    rate = "10/min"


@api_view(["GET"])
@throttle_classes([SearchThrottle])
def search(request):
    query = request.query_params.get("q", "").strip()[:100]
    key = os.environ.get("YOUTUBE_API_KEY")
    if not query:
        return Response({"results": []})
    if not key:
        return Response({"error": {"message": "YOUTUBE_API_KEY sozlanmagan."}}, status=503)
    try:
        r = requests.get(
            "https://www.googleapis.com/youtube/v3/search",
            params={"part": "snippet", "type": "video", "videoEmbeddable": "true", "safeSearch": "moderate", "maxResults": 10, "q": query},
            headers={"X-Goog-Api-Key": key},
            timeout=10,
        )
        r.raise_for_status()
    except requests.RequestException:
        return Response({"error": {"message": "YouTube javob bermadi."}}, status=502)
    return Response({"results": [{"id": i["id"]["videoId"], "title": html.unescape(i["snippet"]["title"])} for i in r.json()["items"]]})
