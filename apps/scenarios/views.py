import json
from datetime import datetime

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.utils.dateparse import parse_datetime
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from .models import (
    Scenario,
    ScenarioSession,
    ScenarioSessionMessage,
    ScenarioSessionParticipant,
)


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


def _parse_max_players(value, default=6):
    if value is None:
        return default

    if isinstance(value, int):
        return value if value > 0 else default

    text = str(value).strip()
    digits = "".join(ch for ch in text if ch.isdigit())
    if not digits:
        return default
    parsed = int(digits)
    return parsed if parsed > 0 else default


def _parse_scheduled_for(value):
    if not value:
        return None

    parsed = parse_datetime(value)
    if parsed is None:
        try:
            parsed = datetime.fromisoformat(value)
        except ValueError:
            return None

    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())

    return parsed


def scenario_payload(scenario):
    return {
        "id": scenario.id,
        "title": scenario.title,
        "description": scenario.description,
        "synopsis": scenario.description,
        "thumbnail": scenario.thumbnail_url,
        "thumbnail_url": scenario.thumbnail_url,
        "players": scenario.players,
        "player_count": scenario.players,
        "difficulty": scenario.difficulty,
        "rating": str(scenario.rating),
        "rooms": scenario.rooms_data,
        "characters": scenario.characters_data,
        "truths": scenario.truths_data,
        "created_by": scenario.created_by.username if scenario.created_by else None,
        "created_at": scenario.created_at.isoformat(),
        "updated_at": scenario.updated_at.isoformat(),
    }


def session_participant_payload(participant):
    return {
        "id": participant.id,
        "nickname": participant.nickname,
        "is_host": participant.is_host,
        "status": participant.status,
        "joined_at": participant.joined_at.isoformat() if participant.joined_at else None,
        "user_id": participant.user_id,
    }


def session_message_payload(message):
    return {
        "id": message.id,
        "sender": message.sender_name,
        "text": message.text,
        "is_system": message.is_system,
        "created_at": message.created_at.isoformat(),
    }


def scenario_session_payload(session, include_messages=False, include_game=False):
    payload = {
        "id": session.id,
        "scenario": scenario_payload(session.scenario),
        "invite_code": session.invite_code,
        "host_user_id": session.host_id,
        "host_nickname": session.host_nickname,
        "scheduled_for": session.scheduled_for.isoformat(),
        "max_players": session.max_players,
        "status": session.status,
        "current_phase": session.current_phase,
        "phase_index": session.phase_index,
        "phase_time_left": session.phase_time_left,
        "started_at": session.started_at.isoformat() if session.started_at else None,
        "ended_at": session.ended_at.isoformat() if session.ended_at else None,
        "created_at": session.created_at.isoformat(),
        "participants": [
            session_participant_payload(participant)
            for participant in session.participants.all()
        ],
    }

    if include_messages:
        payload["messages"] = [
            session_message_payload(message)
            for message in session.messages.all()
        ]

    if include_game:
        payload["crime_scene"] = {
            "title": session.scenario.title,
            "summary": session.scenario.description,
            "rooms": session.scenario.rooms_data,
            "characters": session.scenario.characters_data,
            "truths": session.scenario.truths_data,
            "chat": payload.get("messages", []),
        }

    return payload


def _normalize_upload_rooms(value):
    if not isinstance(value, list):
        return []

    rooms = []
    for room in value:
        if not isinstance(room, dict):
            continue
        name = (room.get("name") or "").strip()
        method = (room.get("method") or "ai").strip()
        desc = (room.get("desc") or "").strip()
        if not name or not desc:
            continue
        rooms.append({
            "id": room.get("id"),
            "name": name,
            "method": method if method in {"ai", "file"} else "ai",
            "desc": desc,
        })
    return rooms


def _normalize_upload_characters(value):
    if not isinstance(value, list):
        return []

    characters = []
    for character in value:
        if not isinstance(character, dict):
            continue
        name = (character.get("name") or "").strip()
        public_desc = (character.get("publicDesc") or "").strip()
        private_role = (character.get("privateRole") or "").strip()
        victory_condition = (character.get("victoryCondition") or "").strip()
        timeline = character.get("timeline") or []

        if not name or not public_desc or not private_role or not victory_condition:
            continue

        normalized_timeline = []
        if isinstance(timeline, list):
            for entry in timeline:
                if not isinstance(entry, dict):
                    continue
                time = (entry.get("time") or "").strip()
                desc = (entry.get("desc") or "").strip()
                if not time or not desc:
                    continue
                normalized_timeline.append({
                    "id": entry.get("id"),
                    "time": time,
                    "desc": desc,
                })

        characters.append({
            "id": character.get("id"),
            "name": name,
            "publicDesc": public_desc,
            "privateRole": private_role,
            "timeline": normalized_timeline,
            "victoryCondition": victory_condition,
            "isCulprit": bool(character.get("isCulprit")),
        })
    return characters


def _normalize_upload_truths(value):
    if not isinstance(value, list):
        return []

    truths = []
    for truth in value:
        if not isinstance(truth, dict):
            continue
        title = (truth.get("title") or "").strip()
        content = (truth.get("content") or "").strip()
        if not title or not content:
            continue
        truths.append({
            "id": truth.get("id"),
            "title": title,
            "content": content,
        })
    return truths


def _get_session_with_related(session_id):
    return get_object_or_404(
        ScenarioSession.objects.select_related("scenario", "host").prefetch_related(
            "participants",
            "messages",
        ),
        id=session_id,
    )


def _is_session_host(request, session):
    return request.user.is_authenticated and request.user.id == session.host_id


def _resolve_nickname(request, data):
    nickname = (data.get("nickname") or "").strip()
    if nickname:
        return nickname
    if request.user.is_authenticated:
        return request.user.username
    return ""


# 시나리오 목록을 조회하거나 새 시나리오를 생성한다.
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
    description = (data.get("description") or data.get("synopsis") or "").strip()
    thumbnail_url = (data.get("thumbnail_url") or "").strip()
    players = (data.get("players") or data.get("playerCount") or "").strip()
    difficulty = (data.get("difficulty") or Scenario.DIFFICULTY_NORMAL).strip()
    rating = data.get("rating", 0)
    rooms = _normalize_upload_rooms(data.get("rooms"))
    characters = _normalize_upload_characters(data.get("characters"))
    truths = _normalize_upload_truths(data.get("truths"))

    if not title or not description or not players:
        return api_response({"error": "title, description, and players are required."}, status=400)

    if data.get("rooms") is not None and not rooms:
        return api_response({"error": "at least one valid room is required."}, status=400)

    if data.get("characters") is not None and not characters:
        return api_response({"error": "at least one valid character is required."}, status=400)

    if data.get("truths") is not None and not truths:
        return api_response({"error": "at least one valid truth ending is required."}, status=400)

    if difficulty not in {choice[0] for choice in Scenario.DIFFICULTY_CHOICES}:
        return api_response({"error": "Invalid difficulty."}, status=400)

    if not thumbnail_url and rooms:
        thumbnail_url = "https://picsum.photos/seed/upload-scenario/1200/800"

    scenario = Scenario.objects.create(
        title=title,
        description=description,
        thumbnail_url=thumbnail_url,
        players=players,
        difficulty=difficulty,
        rating=rating,
        created_by=request.user if request.user.is_authenticated else None,
        rooms_data=rooms,
        characters_data=characters,
        truths_data=truths,
    )

    return api_response(
        {
            "success": True,
            "scenarioId": str(scenario.id),
            "uploadedAt": scenario.created_at.isoformat(),
            "rewardPoints": 500,
            "currentLevel": 1,
            "currentExp": 500,
            "scenario": scenario_payload(scenario),
        },
        status=201,
    )


# 시나리오 상세 정보를 반환한다.
@require_http_methods(["GET"])
def scenario_detail_view(request, scenario_id):
    scenario = get_object_or_404(Scenario, id=scenario_id)
    return api_response({"scenario": scenario_payload(scenario)})


# 메인룸에서 사건 방을 생성한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_create_view(request, scenario_id):
    if not request.user.is_authenticated:
        return api_response({"error": "authentication required."}, status=401)

    scenario = get_object_or_404(Scenario, id=scenario_id)
    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    scheduled_for = _parse_scheduled_for(data.get("scheduled_for"))
    if scheduled_for is None:
        return api_response({"error": "scheduled_for is required."}, status=400)

    host_nickname = _resolve_nickname(request, data)
    if not host_nickname:
        return api_response({"error": "nickname is required."}, status=400)

    max_players = _parse_max_players(data.get("max_players"), _parse_max_players(scenario.players))
    invited_nicknames = data.get("invited_nicknames") or []
    if not isinstance(invited_nicknames, list):
        return api_response({"error": "invited_nicknames must be a list."}, status=400)

    normalized_invites = []
    seen = {host_nickname.casefold()}
    for raw_nickname in invited_nicknames:
        nickname = str(raw_nickname).strip()
        if not nickname:
            continue
        key = nickname.casefold()
        if key in seen:
            continue
        seen.add(key)
        normalized_invites.append(nickname)

    if len(normalized_invites) + 1 > max_players:
        return api_response({"error": "invited players exceed max_players."}, status=400)

    with transaction.atomic():
        session = ScenarioSession.objects.create(
            scenario=scenario,
            host=request.user,
            host_nickname=host_nickname,
            scheduled_for=scheduled_for,
            max_players=max_players,
            status=ScenarioSession.STATUS_SCHEDULED,
        )
        ScenarioSessionParticipant.objects.create(
            session=session,
            user=request.user,
            nickname=host_nickname,
            is_host=True,
            status=ScenarioSessionParticipant.STATUS_JOINED,
            joined_at=timezone.now(),
        )
        for nickname in normalized_invites:
            ScenarioSessionParticipant.objects.create(
                session=session,
                nickname=nickname,
                status=ScenarioSessionParticipant.STATUS_INVITED,
            )
        ScenarioSessionMessage.objects.create(
            session=session,
            sender=request.user,
            sender_name="SYSTEM",
            text=f"{host_nickname}님이 사건 방을 생성했습니다.",
            is_system=True,
        )

    session = _get_session_with_related(session.id)
    return api_response({"session": scenario_session_payload(session, include_messages=True)}, status=201)


# 초대 코드나 세션 아이디로 방 정보를 조회한다.
@require_http_methods(["GET"])
def scenario_session_detail_view(request, session_id):
    session = _get_session_with_related(session_id)
    return api_response({"session": scenario_session_payload(session, include_messages=True)})


# 메인룸에서 초대 대상을 추가한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_invite_view(request, session_id):
    session = _get_session_with_related(session_id)
    if not _is_session_host(request, session):
        return api_response({"error": "host only."}, status=403)

    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    nickname = (data.get("nickname") or "").strip()
    if not nickname:
        return api_response({"error": "nickname is required."}, status=400)

    if session.participants.count() >= session.max_players:
        return api_response({"error": "session is full."}, status=400)

    try:
        participant = ScenarioSessionParticipant.objects.create(
            session=session,
            nickname=nickname,
            status=ScenarioSessionParticipant.STATUS_INVITED,
        )
    except IntegrityError:
        return api_response({"error": "nickname already invited."}, status=409)

    ScenarioSessionMessage.objects.create(
        session=session,
        sender=request.user if request.user.is_authenticated else None,
        sender_name="SYSTEM",
        text=f"{nickname}님이 초대 목록에 추가되었습니다.",
        is_system=True,
    )
    session = _get_session_with_related(session.id)
    return api_response(
        {
            "participant": session_participant_payload(participant),
            "session": scenario_session_payload(session, include_messages=True),
        },
        status=201,
    )


# 초대된 사용자가 로비에 참가한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_join_view(request, session_id):
    session = _get_session_with_related(session_id)
    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    nickname = _resolve_nickname(request, data)
    if not nickname:
        return api_response({"error": "nickname is required."}, status=400)

    participant = session.participants.filter(nickname__iexact=nickname).first()
    if participant is None:
        if session.participants.count() >= session.max_players:
            return api_response({"error": "session is full."}, status=400)
        participant = ScenarioSessionParticipant.objects.create(
            session=session,
            nickname=nickname,
            status=ScenarioSessionParticipant.STATUS_JOINED,
            joined_at=timezone.now(),
            user=request.user if request.user.is_authenticated else None,
        )
    else:
        participant.user = request.user if request.user.is_authenticated else participant.user
        participant.status = ScenarioSessionParticipant.STATUS_JOINED
        participant.joined_at = participant.joined_at or timezone.now()
        participant.save(update_fields=["user", "status", "joined_at", "updated_at"])

    if session.status == ScenarioSession.STATUS_SCHEDULED:
        session.status = ScenarioSession.STATUS_LOBBY
        session.save(update_fields=["status", "updated_at"])

    ScenarioSessionMessage.objects.create(
        session=session,
        sender=request.user if request.user.is_authenticated else None,
        sender_name="SYSTEM",
        text=f"{nickname}님이 로비에 입장했습니다.",
        is_system=True,
    )
    session = _get_session_with_related(session.id)
    return api_response({"session": scenario_session_payload(session, include_messages=True)})


# 로비에서 준비 상태를 변경한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_ready_view(request, session_id):
    session = _get_session_with_related(session_id)
    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    nickname = _resolve_nickname(request, data)
    if not nickname:
        return api_response({"error": "nickname is required."}, status=400)

    participant = session.participants.filter(nickname__iexact=nickname).first()
    if participant is None:
        return api_response({"error": "participant not found."}, status=404)

    should_ready = data.get("is_ready")
    if should_ready is None:
        participant.status = (
            ScenarioSessionParticipant.STATUS_JOINED
            if participant.status == ScenarioSessionParticipant.STATUS_READY
            else ScenarioSessionParticipant.STATUS_READY
        )
    else:
        participant.status = (
            ScenarioSessionParticipant.STATUS_READY
            if bool(should_ready)
            else ScenarioSessionParticipant.STATUS_JOINED
        )

    if participant.joined_at is None:
        participant.joined_at = timezone.now()
    participant.save(update_fields=["status", "joined_at", "updated_at"])

    ScenarioSessionMessage.objects.create(
        session=session,
        sender=request.user if request.user.is_authenticated else None,
        sender_name="SYSTEM",
        text=f"{participant.nickname}님의 준비 상태가 변경되었습니다.",
        is_system=True,
    )
    session = _get_session_with_related(session.id)
    return api_response({"session": scenario_session_payload(session, include_messages=True)})


# 로비 채팅 메시지를 저장한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_message_create_view(request, session_id):
    session = _get_session_with_related(session_id)
    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    nickname = _resolve_nickname(request, data)
    text = (data.get("text") or "").strip()
    if not nickname or not text:
        return api_response({"error": "nickname and text are required."}, status=400)

    participant = session.participants.filter(nickname__iexact=nickname).first()
    if participant is None:
        return api_response({"error": "participant not found."}, status=404)

    message = ScenarioSessionMessage.objects.create(
        session=session,
        sender=request.user if request.user.is_authenticated else None,
        sender_name=nickname,
        text=text,
        is_system=False,
    )
    return api_response({"message": session_message_payload(message)}, status=201)


# 로비에서 모든 준비가 끝난 방을 게임 상태로 전환한다.
@csrf_exempt
@require_http_methods(["POST"])
def scenario_session_start_view(request, session_id):
    session = _get_session_with_related(session_id)
    if not _is_session_host(request, session):
        return api_response({"error": "host only."}, status=403)

    participants = list(session.participants.all())
    joined_participants = [
        participant
        for participant in participants
        if participant.status in {
            ScenarioSessionParticipant.STATUS_JOINED,
            ScenarioSessionParticipant.STATUS_READY,
        }
    ]
    if len(joined_participants) != session.max_players:
        return api_response({"error": "all player slots must be joined before start."}, status=400)

    if any(participant.status != ScenarioSessionParticipant.STATUS_READY for participant in joined_participants):
        return api_response({"error": "all participants must be ready."}, status=400)

    session.status = ScenarioSession.STATUS_IN_PROGRESS
    session.current_phase = "COUNTDOWN"
    session.phase_index = 0
    session.phase_time_left = 3
    session.started_at = timezone.now()
    session.save(update_fields=["status", "current_phase", "phase_index", "phase_time_left", "started_at", "updated_at"])

    ScenarioSessionMessage.objects.create(
        session=session,
        sender=request.user,
        sender_name="SYSTEM",
        text="모든 준비가 완료되어 사건을 시작합니다.",
        is_system=True,
    )
    session = _get_session_with_related(session.id)
    return api_response({"session": scenario_session_payload(session, include_messages=True, include_game=True)})


# 범죄현장 화면에 필요한 현재 게임 상태를 반환한다.
@require_http_methods(["GET"])
def scenario_session_crime_scene_view(request, session_id):
    session = _get_session_with_related(session_id)
    return api_response({"session": scenario_session_payload(session, include_messages=True, include_game=True)})
