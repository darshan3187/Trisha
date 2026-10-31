"""URL patterns for statutory consent tracking."""

from django.urls import path

from .views import AcceptConsentView, RequiredDocumentsView, WithdrawMarketingConsentView

app_name = "compliance"

urlpatterns = [
    path("documents/", RequiredDocumentsView.as_view(), name="required-documents"),
    path("accept/", AcceptConsentView.as_view(), name="accept-consent"),
    path("withdraw-marketing/", WithdrawMarketingConsentView.as_view(), name="withdraw-marketing"),
]
