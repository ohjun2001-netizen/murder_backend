from decimal import Decimal

from django.db import OperationalError, ProgrammingError
from django.http import JsonResponse

from apps.scenarios.models import Scenario


# 서버 상태 확인 요청에 응답한다.
def health(request):
    return JsonResponse({'status': 'ok', 'message': 'server running'})


#시나리오 하나를 딕셔너리로 변환
def _scenario_card_payload(scenario):
    return {
        "id": scenario.id,
        "title": scenario.title,
        "thumbnail": scenario.thumbnail_url,
        "thumbnail_url": scenario.thumbnail_url,
        "players": scenario.players,
        "difficulty": scenario.difficulty,
        "rating": float(scenario.rating),
        "description": scenario.description,
    }

# 시나리오 데이터가 없을 때 fallback으로 반환
def _fallback_main_payload():
    fallback_items = [
        {
            "id": 1,
            "title": "블랙우드 저택의 초대장",
            "thumbnail": "https://images.unsplash.com/photo-1505664194779-8beaceb93744?q=80&w=1200&auto=format&fit=crop",
            "thumbnail_url": "https://images.unsplash.com/photo-1505664194779-8beaceb93744?q=80&w=1200&auto=format&fit=crop",
            "players": "4-6인",
            "difficulty": "hard",
            "rating": 4.8,
            "description": "폭우가 쏟아지는 밤, 저택 안에서 벌어진 살인 사건을 추적하는 시나리오",
        },
        {
            "id": 2,
            "title": "사라진 증언록",
            "thumbnail": "https://images.unsplash.com/photo-1520034475321-cbe63696469a?q=80&w=1200&auto=format&fit=crop",
            "thumbnail_url": "https://images.unsplash.com/photo-1520034475321-cbe63696469a?q=80&w=1200&auto=format&fit=crop",
            "players": "3-5인",
            "difficulty": "normal",
            "rating": 4.4,
            "description": "재판 직전 증언록이 사라진 사건의 진실을 밝혀내는 시나리오",
        },
        {
            "id": 3,
            "title": "붉은 서재의 밀실",
            "thumbnail": "https://images.unsplash.com/photo-1521587760476-6c12a4b040da?q=80&w=1200&auto=format&fit=crop",
            "thumbnail_url": "https://images.unsplash.com/photo-1521587760476-6c12a4b040da?q=80&w=1200&auto=format&fit=crop",
            "players": "5-6인",
            "difficulty": "expert",
            "rating": 4.9,
            "description": "잠긴 서재에서 발견된 단서들로 밀실 살인을 재구성하는 시나리오",
        },
        {
            "id": 4,
            "title": "심야열차의 종착역",
            "thumbnail": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?q=80&w=1200&auto=format&fit=crop",
            "thumbnail_url": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?q=80&w=1200&auto=format&fit=crop",
            "players": "4인",
            "difficulty": "easy",
            "rating": 4.1,
            "description": "멈춰 선 열차 안에서 용의자들의 거짓말을 가려내는 시나리오",
        },
    ]

    return {
        "banners": fallback_items[:3],
        "top_rated": sorted(fallback_items, key=lambda item: item["rating"], reverse=True)[:3],
        "all_scenarios": fallback_items,
    }

#시나리오 여러 개를 읽고 그걸 메인 페이지용으로 분류
# 메인 페이지에 필요한 시나리오 목록 데이터를 반환한다.
def main_page_data(request):
    try:
        scenarios = list(Scenario.objects.all())
    except (OperationalError, ProgrammingError):
        scenarios = []

    if not scenarios:
        return JsonResponse(_fallback_main_payload(), json_dumps_params={"ensure_ascii": False})

    scenario_cards = [_scenario_card_payload(scenario) for scenario in scenarios]
    banner_items = scenario_cards[:3]

    top_rated_items = sorted(
        scenario_cards,
        key=lambda item: Decimal(str(item["rating"])),
        reverse=True,
    )[:3]

    banner_ids = {item["id"] for item in banner_items}
    top_rated_ids = {item["id"] for item in top_rated_items}
    general_items = [
        item for item in scenario_cards
        if item["id"] not in banner_ids and item["id"] not in top_rated_ids
    ]

    if not general_items:
        general_items = scenario_cards

    return JsonResponse(
        {
            "banners": banner_items,
            "top_rated": top_rated_items,
            "all_scenarios": general_items,
        },
        json_dumps_params={"ensure_ascii": False},
    )
