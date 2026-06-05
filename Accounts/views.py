from django.shortcuts import render, redirect
from django.views import View
from django.contrib.auth import login, logout
from django.contrib import messages
from .forms import CreateUserForm, LoginForm, ProfileEditForm


def _require_auth(request):
    if not request.user.is_authenticated:
        return redirect('login')
    return None


class RegisterView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return render(request, 'Accounts/register.html', {'form': CreateUserForm()})

    def post(self, request):
        form = CreateUserForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('dashboard')
        return render(request, 'Accounts/register.html', {'form': form})


class LoginView(View):
    def get(self, request):
        if request.user.is_authenticated:
            return redirect('dashboard')
        return render(request, 'Accounts/login.html', {'form': LoginForm()})

    def post(self, request):
        form = LoginForm(request, data=request.POST)
        if form.is_valid():
            login(request, form.get_user())
            return redirect('dashboard')
        return render(request, 'Accounts/login.html', {'form': form})


def logout_view(request):
    logout(request)
    return redirect('login')


class ProfileView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        from Tasks.models import Submission
        from Exams.models import ExamResult
        return render(request, 'Accounts/profile.html', {
            'submissions_count': Submission.objects.filter(student=request.user).count(),
            'exam_results_count': ExamResult.objects.filter(student=request.user).count(),
        })


class ProfileEditView(View):
    def get(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        return render(request, 'Accounts/profile_edit.html', {'form': ProfileEditForm(instance=request.user)})

    def post(self, request):
        guard = _require_auth(request)
        if guard:
            return guard
        form = ProfileEditForm(request.POST, request.FILES, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён.')
            return redirect('profile')
        return render(request, 'Accounts/profile_edit.html', {'form': form})
