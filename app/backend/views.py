import asyncio
from http import HTTPStatus
from typing import ClassVar

from asgiref.sync import sync_to_async
from django.http import HttpRequest, HttpResponse, JsonResponse
from django.template.loader import render_to_string
from health_check.views import HealthCheckView as BaseHealthCheckView


class HealthCheckView(BaseHealthCheckView):
    checks: ClassVar[list[str]] = [
        "health_check.Cache",
        "health_check.DNS",
        "health_check.Database",
        "health_check.Storage",
        "health_check.Mail",
        "health_check.contrib.psutil.Disk",
        "health_check.contrib.psutil.Memory",
        "health_check.contrib.celery.Ping",
    ]

    template_name = "health_check.html"

    async def get(self, request: HttpRequest, *args, **kwargs) -> JsonResponse | HttpResponse:
        subset = kwargs.get("subset")
        checks = list(self.get_checks())
        plugins = {repr(check): check for check in checks}

        if subset:
            plugins = {k: v for k, v in plugins.items() if subset in k}
            checks = list(plugins.values())

        results = await asyncio.gather(*(check.get_result() for check in checks))

        for result in results:
            check = result.check
            check.status = 0 if result.error else 1
            check.time_taken = result.time_taken

            original_pretty_status = check.pretty_status

            def new_pretty_status(r=result, ops=original_pretty_status):
                if r.error:
                    return str(r.error)
                return ops()

            check.pretty_status = new_pretty_status  # ty: ignore[invalid-assignment]

        health_check_has_error = any(result.error for result in results)
        status_code = HTTPStatus.SERVICE_UNAVAILABLE if health_check_has_error else HTTPStatus.OK
        format_override = request.GET.get("format")

        if format_override == "json" or "application/json" in request.META.get("HTTP_ACCEPT", ""):
            return self._render_json_response(plugins, status_code)

        return await sync_to_async(self._render_html_response)(plugins, status_code)

    def _render_html_response(self, plugins: dict, status: HTTPStatus) -> HttpResponse:
        def _plugin_title(key: str, plugin: object) -> str:
            if hasattr(plugin, "title"):
                return getattr(plugin, "title")

            return key.split("(")[0] if "(" in key else key

        def _format_timing(seconds: float | None) -> str | None:
            if seconds is None:
                return None
            if seconds < 1:
                return f"{seconds * 1000:.2f} ms"

            return f"{seconds:.2f} s"

        plugin_list = [
            {
                "identifier": key,
                "title": _plugin_title(key, p),
                "status": getattr(p, "status", None),
                "pretty_status": p.pretty_status()
                if callable(getattr(p, "pretty_status", None))
                else getattr(p, "pretty_status", str(p)),
                "time_taken_display": _format_timing(getattr(p, "time_taken", None)),
            }
            for key, p in plugins.items()
        ]
        context = {"plugins": plugin_list, "status": status, "is_healthy": status.is_success}
        html = render_to_string(self.template_name, context, request=self.request)

        return HttpResponse(html, status=status)

    def _render_json_response(self, plugins: dict, status: HTTPStatus) -> JsonResponse:
        return JsonResponse(
            {str(plugin_identifier): str(p.pretty_status()) for plugin_identifier, p in plugins.items()}, status=status
        )
