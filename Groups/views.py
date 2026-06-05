import json
from django.shortcuts import render, redirect, get_object_or_404
from django.views import View
from django.http import JsonResponse
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from .models import Group, GroupAnnouncement, GroupResource
from .forms import GroupForm, GroupAnnouncementForm, GroupResourceForm
from Accounts.models import UserModel
from Notifications.utils import send_notification


def _require_teacher(request):
    if not request.user.is_authenticated:
        return redirect('login')
    if not request.user.is_teacher():
        return redirect('dashboard')
    return None


def _require_auth(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return None


class GroupListView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        if request.user.is_teacher():
            groups = request.user.owned_groups.all()
        else:
            groups = request.user.enrolled_groups.all()
        return render(request, 'Groups/group_list.html', {'groups': groups})


class GroupCreateView(View):
    def get(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        return render(request, 'Groups/group_form.html', {'form': GroupForm(), 'title': 'Создать группу'})

    def post(self, request):
        guard = _require_teacher(request)
        if guard:
            return guard
        form = GroupForm(request.POST)
        if form.is_valid():
            group = form.save(commit=False)
            group.teacher = request.user
            group.save()
            return redirect('group_detail', pk=group.pk)
        return render(request, 'Groups/group_form.html', {'form': form, 'title': 'Создать группу'})


class GroupDetailView(View):
    def get(self, request, pk):
        guard = _require_auth(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk)
        if request.user.is_teacher() and group.teacher != request.user:
            return redirect('group_list')
        if request.user.is_student() and request.user not in group.students.all():
            return redirect('group_list')
        return render(request, 'Groups/group_detail.html', {
            'group': group,
            'students': group.students.all(),
            'announcements': group.announcements.all()[:5],
            'resources': group.resources.all(),
            'tasks': group.tasks.all()[:10],
            'exams': group.exams.filter(is_active=True)[:10],
        })


class GroupEditView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        return render(request, 'Groups/group_form.html', {'form': GroupForm(instance=group), 'group': group, 'title': 'Редактировать группу'})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        form = GroupForm(request.POST, instance=group)
        if form.is_valid():
            form.save()
            return redirect('group_detail', pk=group.pk)
        return render(request, 'Groups/group_form.html', {'form': form, 'group': group, 'title': 'Редактировать группу'})


class GroupDeleteView(View):
    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        group.delete()
        messages.success(request, 'Группа удалена.')
        return redirect('group_list')


class AnnouncementCreateView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        return render(request, 'Groups/announcement_form.html', {'form': GroupAnnouncementForm(), 'group': group})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        form = GroupAnnouncementForm(request.POST)
        if form.is_valid():
            ann = form.save(commit=False)
            ann.group = group
            ann.teacher = request.user
            ann.save()
            for student in group.students.all():
                send_notification(
                    recipient=student,
                    title=f'Новое объявление: {ann.title}',
                    text=f'В группе «{group.name}» новое объявление.',
                    url=f'/groups/{group.pk}/',
                )
            messages.success(request, 'Объявление опубликовано.')
            return redirect('group_detail', pk=group.pk)
        return render(request, 'Groups/announcement_form.html', {'form': form, 'group': group})


class ResourceUploadView(View):
    def get(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        return render(request, 'Groups/resource_form.html', {'form': GroupResourceForm(), 'group': group})

    def post(self, request, pk):
        guard = _require_teacher(request)
        if guard:
            return guard
        group = get_object_or_404(Group, pk=pk, teacher=request.user)
        form = GroupResourceForm(request.POST, request.FILES)
        if form.is_valid():
            res = form.save(commit=False)
            res.group = group
            res.uploaded_by = request.user
            res.save()
            messages.success(request, 'Материал загружен.')
            return redirect('group_detail', pk=group.pk)
        return render(request, 'Groups/resource_form.html', {'form': form, 'group': group})


@require_POST
def api_add_student(request, pk):
    if not request.user.is_authenticated or not request.user.is_teacher():
        return JsonResponse({'error': 'Forbidden'}, status=403)
    group = get_object_or_404(Group, pk=pk, teacher=request.user)
    data = json.loads(request.body)
    username = data.get('username', '').strip()
    try:
        student = UserModel.objects.get(username=username, role='student')
    except UserModel.DoesNotExist:
        return JsonResponse({'error': 'Студент не найден'}, status=404)
    group.students.add(student)
    return JsonResponse({'status': 'ok', 'student_id': student.pk, 'student_username': student.username, 'student_name': student.get_full_name() or student.username})


@require_POST
def api_remove_student(request, pk):
    if not request.user.is_authenticated or not request.user.is_teacher():
        return JsonResponse({'error': 'Forbidden'}, status=403)
    group = get_object_or_404(Group, pk=pk, teacher=request.user)
    data = json.loads(request.body)
    student_id = data.get('student_id')
    group.students.remove(student_id)
    return JsonResponse({'status': 'ok'})
