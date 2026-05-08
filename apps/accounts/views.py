import json

from django.contrib.auth import authenticate, get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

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


def user_payload(user):
    return {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "profile": profile_payload(user),
    }


@require_http_methods(["GET"])
def check_username_view(request):
    username = (request.GET.get("username") or "").strip()

    if not username:
        return api_response({"error": "username is required."}, status=400)

    return api_response({
        "isAvailable": not User.objects.filter(username=username).exists()
    })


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
    gender = (data.get("gender") or "").strip().upper()
    profile_image = request.FILES.get("profile_image")

    if not username or not password:
        if len(username) < 3:
            return api_response({"error": "Invalid username or password."}, status=400)
        return api_response({"error": "username and password are required."}, status=400)

    if birth_year:
        try:
            birth_year = int(birth_year)
        except (TypeError, ValueError):
            return api_response({"error": "birth_year must be a number."}, status=400)

    if gender and gender not in {Profile.GENDER_MALE, Profile.GENDER_FEMALE, Profile.GENDER_OTHER}:
        return api_response({"error": "gender must be one of M, F, O."}, status=400)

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


@csrf_exempt
@require_http_methods(["POST"])
def login_view(request):
    data = parse_json_body(request)
    if data is None:
        return api_response({"error": "Invalid JSON body."}, status=400)

    username = (data.get("username") or "").strip()
    password = data.get("password") or ""

    if not username or not password:
        return api_response({"error": "username and password are required."}, status=400)

    user = authenticate(request, username=username, password=password)
    if user is None:
        return api_response({"error": "Invalid username or password."}, status=401)

    login(request, user)
    return api_response({"user": user_payload(user)})


@csrf_exempt
@require_http_methods(["POST"])
def logout_view(request):
    logout(request)
    return api_response({"status": "ok"})


@require_http_methods(["GET"])
def me_view(request):
    if not request.user.is_authenticated:
        return api_response({"user": None}, status=401)

    return api_response({"user": user_payload(request.user)})
