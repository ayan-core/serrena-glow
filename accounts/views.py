import re
from django.shortcuts import render, redirect
from django.contrib.auth.models import User
from django.contrib.auth import authenticate, login, logout
from django.contrib import messages


# ─── Helpers ──────────────────────────────────────────────────────────────────

def _is_valid_email(email: str) -> bool:
    pattern = r'^[\w\.\+\-]+@[\w\-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))


def _password_strength(password: str) -> list[str]:
    """Return a list of unmet requirements."""
    errors = []
    if len(password) < 8:
        errors.append("Password must be at least 8 characters long.")
    if not re.search(r'[A-Z]', password):
        errors.append("Password must contain at least one uppercase letter.")
    if not re.search(r'[a-z]', password):
        errors.append("Password must contain at least one lowercase letter.")
    if not re.search(r'[0-9]', password):
        errors.append("Password must contain at least one number.")
    if not re.search(r'[!@#$%^&*()_\-+=\[\]{};:\'",.<>?/\\|`~]', password):
        errors.append("Password must contain at least one special character.")
    return errors


# ─── Register ─────────────────────────────────────────────────────────────────

def register_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    form_data = {}   # repopulate fields on error

    if request.method == 'POST':
        first_name       = request.POST.get('first_name', '').strip()
        last_name        = request.POST.get('last_name', '').strip()
        username         = request.POST.get('username', '').strip()
        email            = request.POST.get('email', '').strip().lower()
        password         = request.POST.get('password', '')
        confirm_password = request.POST.get('confirm_password', '')

        form_data = {
            'first_name': first_name,
            'last_name': last_name,
            'username': username,
            'email': email,
        }

        errors = []

        # ── Name validations
        if not first_name:
            errors.append("First name is required.")
        elif len(first_name) < 2:
            errors.append("First name must be at least 2 characters.")
        elif not first_name.isalpha():
            errors.append("First name can only contain letters.")

        if last_name and not last_name.isalpha():
            errors.append("Last name can only contain letters.")

        # ── Username validations
        if not username:
            errors.append("Username is required.")
        elif len(username) < 3:
            errors.append("Username must be at least 3 characters long.")
        elif len(username) > 30:
            errors.append("Username cannot exceed 30 characters.")
        elif not re.match(r'^[a-zA-Z0-9_]+$', username):
            errors.append("Username may only contain letters, numbers, and underscores.")
        elif User.objects.filter(username__iexact=username).exists():
            errors.append("That username is already taken. Please choose another.")

        # ── Email validations
        if not email:
            errors.append("Email address is required.")
        elif not _is_valid_email(email):
            errors.append("Please enter a valid email address.")
        elif User.objects.filter(email__iexact=email).exists():
            errors.append("An account with this email already exists.")

        # ── Password validations
        if not password:
            errors.append("Password is required.")
        else:
            pw_errors = _password_strength(password)
            errors.extend(pw_errors)

        if password and confirm_password and password != confirm_password:
            errors.append("Passwords do not match.")

        if errors:
            for err in errors:
                messages.error(request, err)
            return render(request, 'accounts/register.html', {'form_data': form_data})

        # ── Create user
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
            first_name=first_name,
            last_name=last_name,
        )
        user.save()

        messages.success(request, f"Welcome, {first_name}! Your account has been created. Please log in.")
        return redirect('login')

    return render(request, 'accounts/register.html', {'form_data': form_data})


# ─── Login ────────────────────────────────────────────────────────────────────

def login_view(request):
    if request.user.is_authenticated:
        return redirect('home')

    if request.method == 'POST':
        identifier = request.POST.get('identifier', '').strip()
        password   = request.POST.get('password', '')

        if not identifier:
            messages.error(request, "Please enter your username or email.")
            return render(request, 'accounts/login.html', {'identifier': identifier})

        if not password:
            messages.error(request, "Please enter your password.")
            return render(request, 'accounts/login.html', {'identifier': identifier})

        # Allow login by username OR email
        username = identifier
        if '@' in identifier:
            try:
                user_obj = User.objects.get(email__iexact=identifier)
                username = user_obj.username
            except User.DoesNotExist:
                messages.error(request, "No account found with that email address.")
                return render(request, 'accounts/login.html', {'identifier': identifier})

        user = authenticate(request, username=username, password=password)

        if user is not None:
            if user.is_active:
                login(request, user)
                next_url = request.GET.get('next', 'home')
                return redirect(next_url)
            else:
                messages.error(request, "Your account is disabled. Please contact support.")
        else:
            messages.error(request, "Invalid credentials. Please check your username/email and password.")

        return render(request, 'accounts/login.html', {'identifier': identifier})

    return render(request, 'accounts/login.html')


# ─── Logout ───────────────────────────────────────────────────────────────────

def logout_view(request):
    logout(request)
    messages.success(request, "You have been logged out successfully.")
    return redirect('login')
