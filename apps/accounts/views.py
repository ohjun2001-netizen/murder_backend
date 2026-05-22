import json

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from apps.scenarios.models import Scenario, ScenarioPlayRecord

from .models import Profile


User = get_user_model()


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


def parse_request_data(request):
    content_type = request.content_type or ""

    if content_type.startswith("multipart/form-data") or content_type.startswith("application/x-www-form-urlencoded"):
        return request.POST

    return parse_json_body(request)


def profile_payload(user):
    try:
        profile = user.profile
    except Profile.DoesNotExist:
        return None

    return {
        "birth_year": profile.birth_year,
        "gender": profile.gender,
        "profile_image": profile.profile_image.url if profile.profile_image else "",
    }


def profile_summary_payload(user):
    profile = profile_payload(user) or {}
    return {
        "birth_year": profile.get("birth_year"),
        "gender": profile.get("gender", ""),
        "profile_image": profile.get("profile_image", ""),
        "joined_at": user.date_joined.isoformat(),
    }


def user_payload(user):
    profile_summary = profile_summary_payload(user)
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "birth_year": profile_summary["birth_year"],
        "gender": profile_summary["gender"],
        "profile_image": profile_summary["profile_image"],
        "joined_at": profile_summary["joined_at"],
        "profile": profile_payload(user),
    }


def mypage_payload(user):
    my_uploads = [
        {
            "id": str(scenario.id),
            "title": scenario.title,
            "thumbnail": scenario.thumbnail_url,
            "genre": f"난이도 {scenario.difficulty}",
            "plays": 0,
            "rating": float(scenario.rating),
            "revenue": "0",
        }
        for scenario in Scenario.objects.filter(created_by=user).order_by("-created_at")
    ]

    past_cases = [
        {
            "id": str(record.id),
            "title": record.scenario.title,
            "thumbnail": record.scenario.thumbnail_url,
            "participants": record.participants,
            "summary": record.summary,
            "my_rating": float(record.my_rating),
            "played_at": record.played_at.isoformat(),
        }
        for record in (
            ScenarioPlayRecord.objects
            .select_related("scenario")
            .filter(user=user)
        )
    ]

    return {
        "user": user_payload(user),
        "stats": {
            "total_count": 0,
            "detective_rate": 0,
            "culprit_rate": 0,
        },
        "achievements": [],
        "wishlist": [],
        "my_uploads": my_uploads,
        "upcoming_cases": [],
        "past_cases": past_cases,
    }


# 사용자명 중복 여부를 확인한다.
@require_http_methods(["GET"])
def check_username_view(request):
    username = (request.GET.get("username") or "").strip()

    if not username:
        return api_response({"error": "username is required."}, status=400)

    return api_response({
        "isAvailable": not User.objects.filter(username=username).exists()
    })


# 회원가입 요청을 처리하고 사용자와 프로필을 생성한다.
@csrf_exempt
@require_http_methods(["POST"])
def signup_view(request):
    data = parse_request_data(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip()
    password = data.get("password") or ""
    birth_year = data.get("birth_year") or None
    gender = (data.get("gender") or "").upper()
    profile_image = request.FILES.get("profile_image")

    if not username or not password:
        if len(username) < 3:
            return api_response({"error": "Invalid username or password."}, status=400)
        return api_response({"error": "username and password are required."}, status=400)

    if birth_year:
        try:
            birth_year = int(birth_year)
        except (ValueError, TypeError):
            return api_response({"error": "must be number"}, status=400)

    if gender and gender not in {Profile.GENDER_MALE, Profile.GENDER_FEMALE}:
        return api_response({"error": "gender must be one of M, F"}, status=400)

    user = User(username=username, email=email)

    try:
        validate_password(password, user)
        with transaction.atomic():
            user.set_password(password)
            user.save()
            Profile.objects.create(
                user=user,
                birth_year=birth_year,
                gender=gender,
                profile_image=profile_image,
            )
    except ValidationError as exc:
        return api_response({"error": exc.messages}, status=400)
    except IntegrityError:
        return api_response({"error": "username already exists."}, status=409)

    login(request, user)
    return api_response({"user": user_payload(user)}, status=201)


# 로그인 요청을 처리하고 세션을 생성한다.
@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    data = parse_json_body(request)

    if data is None:
        return api_response({
            "success": False,
            "message": "잘못된 JSON 형식입니다."
        }, status=400)

    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    user = authenticate(request, username=username, password=password)

    # 로그인 실패
    if user is None:
        return api_response({
            "success": False,
            "message": "아이디 또는 비밀번호가 올바르지 않습니다."
        }, status=401)

    # 로그인 성공
    login(request, user)

    return api_response({
        "success": True,
        "message": "로그인 성공",
        "user": user_payload(user)
    }, status=200)


# 로그아웃 요청을 처리하고 세션을 종료한다.
@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return api_response({"status": "ok"})


# 현재 로그인한 사용자 정보를 반환한다.
@require_http_methods(["GET"])
def me_view(request):
    if not request.user.is_authenticated:
        return api_response({"user": None}, status=401)

    return api_response({"user": user_payload(request.user)})


# 마이페이지 초기 화면에 필요한 사용자 데이터를 반환한다.
@require_http_methods(["GET"])
def mypage_view(request):
    if not request.user.is_authenticated:
        return api_response({"user": None}, status=401)

    return api_response(mypage_payload(request.user))
