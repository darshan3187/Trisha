"""URL patterns for pre-listing exit plans and scenario calculator."""

from django.urls import path

from .views import ExitPlanDetailView, ExitPlanListCreateView, ScenarioCalculationView

app_name = "planner"

urlpatterns = [
    path("", ExitPlanListCreateView.as_view(), name="exit-plan-list-create"),
    path("<uuid:pk>/", ExitPlanDetailView.as_view(), name="exit-plan-detail"),
    path("plans/", ExitPlanListCreateView.as_view(), name="exit-plan-list-create-alias"),
    path("plans/<uuid:pk>/", ExitPlanDetailView.as_view(), name="exit-plan-detail-alias"),
    path("scenario/", ScenarioCalculationView.as_view(), name="scenario-calculation"),
    path("calculate/", ScenarioCalculationView.as_view(), name="calculate"),
]
