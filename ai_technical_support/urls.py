"""
URL configuration for ai_technical_support project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/6.1/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import path
from .views import ResumeAnalyzeView, ResumeHistoryView, session_view, signup_view, login_view, logout_view
from .interviews import InterviewListView, InterviewAnswerView

urlpatterns = [
    path("api/auth/session/", session_view),
    path("api/auth/signup/", signup_view),
    path("api/auth/login/", login_view),
    path("api/auth/logout/", logout_view),
    path("api/resume/analyze/", ResumeAnalyzeView.as_view(), name="resume-analyze"),
    path("api/resume/history/", ResumeHistoryView.as_view(), name="resume-history"),
    path("api/interviews/", InterviewListView.as_view(), name="interviews"),
    path("api/interviews/<int:pk>/answer/", InterviewAnswerView.as_view(), name="interview-answer"),
    path("admin/", admin.site.urls),
]
