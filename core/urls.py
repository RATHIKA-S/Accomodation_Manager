from django.conf import settings
from django.http import FileResponse
from django.urls import path, re_path
from django.views.decorators.csrf import ensure_csrf_cookie

from . import api


@ensure_csrf_cookie
def asset(request, filename="index.html"):
    return FileResponse((settings.BASE / "frontend" / filename).open("rb"))


urlpatterns = [
    path("", asset),
    re_path(r"^(?P<filename>app\.js|style\.css)$", asset),
    path("api/state", api.state),
    path("api/login", api.sign_in),
    path("api/logout", api.sign_out),
    path("api/signup", api.signup),
    path("api/managers", api.manager),
    path("api/residents", api.resident),
    path("api/residents/template", api.resident_template),
    path("api/residents/import/preview", api.preview_import),
    path("api/residents/import", api.commit_import),
    path("api/residents/<int:pk>", api.edit_resident),
    path("api/buildings", api.building),
    path("api/rooms", api.room),
    path("api/rooms/<int:pk>/qr", api.room_qr),
    re_path(
        r"^api/(?P<resource>rooms|beds)/(?P<pk>[0-9]{1,10})/status$",
        lambda request, resource, pk: api.block(request, resource=resource, pk=int(pk)),
    ),
    path("api/vacancies", api.vacancies),
    path("api/stays", api.allocate),
    path("api/stays/<int:pk>", api.change_stay),
    path("api/tickets", api.ticket),
    path("api/tickets/<int:pk>", api.update_ticket),
    path("api/deductions", api.deduction),
    path("api/statement", api.billing),
    path("api/hiring", api.hiring),
]
handler404 = api.missing
handler500 = api.failed
