import json

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import Scenario


def api_response(data, status=200):
    return JsonResponse(
        data,
        status=status,
        json_dumps_params={"ensure_ascii": False},
        content_type="application/json; charset=utf-8",
    )


def parse_json_body(request):
    try:
        return json.loads(request.body.decode("utf-8") or "{}")
    except json.JSONDecodeError:
        return None


def scenario_payload(scenario):
    return {
        "id": scenario.id,
        "title": scenario.title,
        "description": scenario.description,
        "thumbnail_url": scenario.thumbnail_url,
        "players": scenario.players,
        "difficulty": scenario.difficulty,
        "rating": str(scenario.rating),
        "created_at": scenario.created_at.isoformat(),
        "updated_at": scenario.updated_at.isoformat(),
    }


@csrf_exempt
@require_http_methods(["GET", "POST"])
def scenario_list_create_view(request):
    if request.method == "GET":
        scenarios = Scenario.objects.all()
        return api_response({
            "scenarios": [scenario_payload(scenario) for scenario in scenarios]
        })

    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    title = (data.get("title") or "").strip()
    description = (data.get("description") or "").strip()
    thumbnail_url = (data.get("thumbnail_url") or "").strip()
    players = (data.get("players") or "").strip()
    difficulty = (data.get("difficulty") or Scenario.DIFFICULTY_NORMAL).strip()
    rating = data.get("rating", 0)

    if not title or not description or not players:
        return api_response({"error": "title, description, and players are required."}, status=400)

    if difficulty not in {choice[0] for choice in Scenario.DIFFICULTY_CHOICES}:
        return api_response({"error": "Invalid difficulty."}, status=400)

    scenario = Scenario.objects.create(
        title=title,
        description=description,
        thumbnail_url=thumbnail_url,
        players=players,
        difficulty=difficulty,
        rating=rating,
    )

    return api_response({"scenario": scenario_payload(scenario)}, status=201)


@require_http_methods(["GET"])
def scenario_detail_view(request, scenario_id):
    try:
        scenario = Scenario.objects.get(id=scenario_id)
    except Scenario.DoesNotExist:
        return api_response({"error": "Scenario not found."}, status=404)

    return api_response({"scenario": scenario_payload(scenario)})
