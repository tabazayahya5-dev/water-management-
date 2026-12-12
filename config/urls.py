from django.contrib import admin
from django.urls import include, path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/", include("accounts.urls")),
    # لاحقاً نضيف بقية التطبيقات بنفس الطريقة:
    # path("api/meters/", include("meters.urls")),
    # path("api/billing/", include("billing.urls")),
    # path("api/tanks/", include("tanks.urls")),
    # path("api/notifications/", include("notifications.urls")),
    # path("api/audit/", include("audit.urls")),
]