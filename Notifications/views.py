from django.shortcuts import render, redirect
from django.views import View
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from .models import Notification


def _require_auth(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return None


class NotificationListView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        notifications = request.user.notifications.all()[:50]
        request.user.notifications.filter(is_read=False).update(is_read=True)
        return render(request, 'Notifications/notification_list.html', {'notifications': notifications})


def api_notification_list(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Не авторизован'}, status=403)
    notifs = request.user.notifications.filter(is_read=False).values(
        'id', 'title', 'text', 'url', 'created_at'
    )[:20]
    return JsonResponse({'notifications': list(notifs), 'count': len(list(notifs))})


@require_POST
def api_mark_read(request, pk):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Не авторизован'}, status=403)
    Notification.objects.filter(pk=pk, recipient=request.user).update(is_read=True)
    return JsonResponse({'status': 'ok'})


@require_POST
def api_read_all(request):
    if not request.user.is_authenticated:
        return JsonResponse({'error': 'Не авторизован'}, status=403)
    request.user.notifications.filter(is_read=False).update(is_read=True)
    return JsonResponse({'status': 'ok'})
