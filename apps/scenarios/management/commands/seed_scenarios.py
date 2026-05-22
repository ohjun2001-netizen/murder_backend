from decimal import Decimal

from django.core.management.base import BaseCommand

from apps.scenarios.models import Scenario


SEED_SCENARIOS = [
    {
        "title": "블랙우드 저택의 초대장",
        "description": "폭우가 쏟아지는 밤, 저택 안에서 벌어진 살인 사건을 추적하는 시나리오",
        "thumbnail_url": "https://images.unsplash.com/photo-1505664194779-8beaceb93744?q=80&w=1200&auto=format&fit=crop",
        "players": "4-6인",
        "difficulty": Scenario.DIFFICULTY_HARD,
        "rating": Decimal("4.8"),
    },
    {
        "title": "사라진 증언록",
        "description": "재판 직전 증언록이 사라진 사건의 진실을 밝혀내는 시나리오",
        "thumbnail_url": "https://images.unsplash.com/photo-1520034475321-cbe63696469a?q=80&w=1200&auto=format&fit=crop",
        "players": "3-5인",
        "difficulty": Scenario.DIFFICULTY_NORMAL,
        "rating": Decimal("4.4"),
    },
    {
        "title": "붉은 서재의 밀실",
        "description": "잠긴 서재에서 발견된 단서들로 밀실 살인을 재구성하는 시나리오",
        "thumbnail_url": "https://images.unsplash.com/photo-1521587760476-6c12a4b040da?q=80&w=1200&auto=format&fit=crop",
        "players": "5-6인",
        "difficulty": Scenario.DIFFICULTY_EXPERT,
        "rating": Decimal("4.9"),
    },
    {
        "title": "심야열차의 종착역",
        "description": "멈춰 선 열차 안에서 용의자들의 거짓말을 가려내는 시나리오",
        "thumbnail_url": "https://images.unsplash.com/photo-1474487548417-781cb71495f3?q=80&w=1200&auto=format&fit=crop",
        "players": "4인",
        "difficulty": Scenario.DIFFICULTY_EASY,
        "rating": Decimal("4.1"),
    },
]


class Command(BaseCommand):
    help = "Seed sample scenarios for local development."

    def handle(self, *args, **options):
        created_count = 0
        updated_count = 0

        for item in SEED_SCENARIOS:
            _, created = Scenario.objects.update_or_create(
                title=item["title"],
                defaults=item,
            )
            if created:
                created_count += 1
            else:
                updated_count += 1

        self.stdout.write(
            self.style.SUCCESS(
                f"Scenario seed complete. created={created_count}, updated={updated_count}"
            )
        )
