import logging
import json
from django.contrib.auth import authenticate, login, logout, get_user_model
from django.http import JsonResponse
from django.views.decorators.csrf import ensure_csrf_cookie
from django.views.decorators.http import require_POST, require_GET

from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from resume_history.models import ResumeAnalysis

logger = logging.getLogger(__name__)

@ensure_csrf_cookie
@require_GET
def session_view(request):
    user = request.user
    return JsonResponse({"user": {"name": user.first_name or user.username, "email": user.email} if user.is_authenticated else None})

@require_POST
def signup_view(request):
    try:
        data = json.loads(request.body)
        name, email, password = data.get("name", "").strip(), data.get("email", "").strip().lower(), data.get("password", "")
        if not name or not email or len(password) < 6:
            return JsonResponse({"error": "Name, email and a password of at least six characters are required."}, status=400)
        if get_user_model().objects.filter(username=email).exists():
            return JsonResponse({"error": "An account with this email already exists."}, status=400)
        get_user_model().objects.create_user(username=email, email=email, password=password, first_name=name)
        return JsonResponse({"message": "Account created. Please sign in."}, status=201)
    except (ValueError, TypeError):
        return JsonResponse({"error": "Invalid request."}, status=400)

@require_POST
def login_view(request):
    try:
        data = json.loads(request.body)
        user = authenticate(request, username=data.get("email", "").strip().lower(), password=data.get("password", ""))
    except (ValueError, TypeError):
        user = None
    if not user:
        return JsonResponse({"error": "Incorrect email or password."}, status=400)
    login(request, user)
    return JsonResponse({"user": {"name": user.first_name or user.username, "email": user.email}})

@require_POST
def logout_view(request):
    logout(request)
    return JsonResponse({"ok": True})


class ResumeAnalyzeView(APIView):
    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def post(self, request):
        file = request.FILES.get("resume")
        jd = request.data.get("job_description", "").strip()
        if not file or not jd:
            return Response({"error": "Send 'resume' and 'job_description'."}, status=400)
        if file.size > 5 * 1024 * 1024:
            return Response({"error": "File must be under 5 MB."}, status=400)
        try:
            from .analyzer_spacy import analyze
            result = analyze(file.read(), file.name, jd)
            ResumeAnalysis.objects.create(user=request.user, filename=file.name[:255], job_description=jd, result=result)
            return Response(result)
        except ValueError as exc:
            return Response({"error": str(exc)}, status=422)
        except Exception:
            logger.exception("Resume analysis failed")
            return Response({"error": "Analysis failed. Check the server logs."}, status=503)


class ResumeHistoryView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        records = ResumeAnalysis.objects.filter(user=request.user).values(
            "id", "filename", "job_description", "result", "created_at"
        )
        return Response(list(records))
