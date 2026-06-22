import os
import json
from datetime import timedelta
from django.shortcuts import render, redirect, get_object_or_404
from django.http import JsonResponse
from django.contrib.auth.models import User
from django.contrib import messages
from django.utils import timezone
from django.db.models import Sum, Count, Q
from django.views.decorators.csrf import csrf_exempt

from core.models import (
    Product, Category, ProductImage, Treatment, HomeRemedy,
    ContactMessage, Review, AboutSection
)
from orders.models import Order, OrderItem
from .decorators import admin_required


# ─────────────────────────────────────────
#  DASHBOARD OVERVIEW
# ─────────────────────────────────────────
@admin_required
def dashboard_index(request):
    now = timezone.now()
    thirty_days_ago = now - timedelta(days=30)

    total_products = Product.objects.count()
    total_treatments = Treatment.objects.count()
    total_orders = Order.objects.count()
    total_users = User.objects.count()
    total_revenue = Order.objects.filter(payment_status='paid').aggregate(
        total=Sum('total_price'))['total'] or 0
    pending_orders = Order.objects.filter(status='Pending').count()
    recent_orders = Order.objects.select_related('user').order_by('-created_at')[:10]
    recent_messages = ContactMessage.objects.order_by('-created_at')[:5]
    pending_reviews = Review.objects.filter(is_approved=False).count()

    # Monthly revenue data for chart (last 6 months)
    monthly_data = []
    monthly_labels = []
    for i in range(5, -1, -1):
        month_start = (now - timedelta(days=30 * i)).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if i > 0:
            month_end = (now - timedelta(days=30 * (i - 1))).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        else:
            month_end = now
        revenue = Order.objects.filter(
            payment_status='paid',
            created_at__gte=month_start,
            created_at__lt=month_end
        ).aggregate(total=Sum('total_price'))['total'] or 0
        monthly_data.append(int(revenue))
        monthly_labels.append(month_start.strftime('%b %Y'))

    # Order status distribution for pie chart
    order_stats = {
        'pending': Order.objects.filter(status='Pending').count(),
        'processing': Order.objects.filter(status='Processing').count(),
        'shipped': Order.objects.filter(status='Shipped').count(),
        'delivered': Order.objects.filter(status='Delivered').count(),
        'cancelled': Order.objects.filter(status='Cancelled').count(),
    }

    context = {
        'total_products': total_products,
        'total_treatments': total_treatments,
        'total_orders': total_orders,
        'total_users': total_users,
        'total_revenue': total_revenue,
        'pending_orders': pending_orders,
        'pending_reviews': pending_reviews,
        'recent_orders': recent_orders,
        'recent_messages': recent_messages,
        'monthly_labels': json.dumps(monthly_labels),
        'monthly_data': json.dumps(monthly_data),
        'order_stats': json.dumps(order_stats),
        'active': 'dashboard',
    }
    return render(request, 'dashboard/index.html', context)


# ─────────────────────────────────────────
#  PRODUCT MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def product_list(request):
    products = Product.objects.select_related('category').order_by('-created_at')
    categories = Category.objects.filter(is_active=True)

    # Filtering
    q = request.GET.get('q', '')
    cat = request.GET.get('category', '')
    if q:
        products = products.filter(Q(name__icontains=q) | Q(description__icontains=q))
    if cat:
        products = products.filter(category_id=cat)

    return render(request, 'dashboard/products.html', {
        'products': products,
        'categories': categories,
        'q': q,
        'selected_category': cat,
        'active': 'products',
    })


@admin_required
def product_create(request):
    categories = Category.objects.filter(is_active=True)
    if request.method == 'POST':
        product = Product.objects.create(
            name=request.POST['name'],
            category_id=request.POST['category'],
            description=request.POST.get('description', ''),
            price=request.POST['price'],
            discount_percent=request.POST.get('discount_percent', 0),
            stock=request.POST.get('stock', 10),
            is_available='is_available' in request.POST,
            is_featured='is_featured' in request.POST,
            badge=request.POST.get('badge', ''),
        )
        for img in request.FILES.getlist('images'):
            ProductImage.objects.create(product=product, image=img)
        return redirect('dashboard_products')

    return render(request, 'dashboard/product_form.html', {
        'categories': categories,
        'editing': False,
        'active': 'products',
    })


@admin_required
def product_edit(request, pk):
    product = get_object_or_404(Product, pk=pk)
    categories = Category.objects.filter(is_active=True)
    if request.method == 'POST':
        product.name = request.POST['name']
        product.category_id = request.POST['category']
        product.description = request.POST.get('description', '')
        product.price = request.POST['price']
        product.discount_percent = request.POST.get('discount_percent', 0)
        product.stock = request.POST.get('stock', 10)
        product.is_available = 'is_available' in request.POST
        product.is_featured = 'is_featured' in request.POST
        product.badge = request.POST.get('badge', '')
        product.save()
        for img in request.FILES.getlist('images'):
            ProductImage.objects.create(product=product, image=img)
        return redirect('dashboard_products')

    return render(request, 'dashboard/product_form.html', {
        'product': product,
        'categories': categories,
        'editing': True,
        'active': 'products',
    })


@admin_required
def product_delete(request, pk):
    product = get_object_or_404(Product, pk=pk)
    if request.method == 'POST':
        product.delete()
    return redirect('dashboard_products')


@admin_required
def product_image_delete(request, pk):
    img = get_object_or_404(ProductImage, pk=pk)
    product_pk = img.product.pk
    if request.method == 'POST':
        img.delete()
        # AJAX / fetch request — return JSON instead of a redirect
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return JsonResponse({'status': 'ok', 'deleted_pk': pk})
    return redirect('dashboard_product_edit', pk=product_pk)


@admin_required
def category_manage(request):
    categories = Category.objects.all()
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'create':
            Category.objects.create(name=request.POST['name'])
        elif action == 'toggle':
            cat = get_object_or_404(Category, pk=request.POST['id'])
            cat.is_active = not cat.is_active
            cat.save()
        elif action == 'delete':
            Category.objects.filter(pk=request.POST['id']).delete()
        return redirect('dashboard_categories')
    return render(request, 'dashboard/categories.html', {'categories': categories, 'active': 'categories'})


# ─────────────────────────────────────────
#  TREATMENT MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def treatment_list(request):
    treatments = Treatment.objects.order_by('-created_at')
    q = request.GET.get('q', '')
    if q:
        treatments = treatments.filter(Q(title__icontains=q) | Q(description__icontains=q))
    return render(request, 'dashboard/treatments.html', {
        'treatments': treatments, 'q': q, 'active': 'treatments',
    })


@admin_required
def treatment_create(request):
    if request.method == 'POST':
        Treatment.objects.create(
            title=request.POST['title'],
            description=request.POST.get('description', ''),
            difficulty=request.POST.get('difficulty', 'easy'),
            duration=request.POST.get('duration', '5 min'),
            is_featured='is_featured' in request.POST,
            image=request.FILES.get('image'),
            video=request.FILES.get('video'),
        )
        return redirect('dashboard_treatments')
    return render(request, 'dashboard/treatment_form.html', {'editing': False, 'active': 'treatments'})


@admin_required
def treatment_edit(request, pk):
    treatment = get_object_or_404(Treatment, pk=pk)
    if request.method == 'POST':
        treatment.title = request.POST['title']
        treatment.description = request.POST.get('description', '')
        treatment.difficulty = request.POST.get('difficulty', 'easy')
        treatment.duration = request.POST.get('duration', '5 min')
        treatment.is_featured = 'is_featured' in request.POST
        if 'image' in request.FILES:
            treatment.image = request.FILES['image']
        if 'video' in request.FILES:
            treatment.video = request.FILES['video']
        treatment.save()
        return redirect('dashboard_treatments')
    return render(request, 'dashboard/treatment_form.html', {
        'treatment': treatment, 'editing': True, 'active': 'treatments',
    })


@admin_required
def treatment_delete(request, pk):
    if request.method == 'POST':
        Treatment.objects.filter(pk=pk).delete()
    return redirect('dashboard_treatments')


# ─────────────────────────────────────────
#  HOME REMEDY MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def remedy_list(request):
    remedies = HomeRemedy.objects.order_by('-created_at')
    return render(request, 'dashboard/remedies.html', {'remedies': remedies, 'active': 'remedies'})


@admin_required
def remedy_create(request):
    if request.method == 'POST':
        HomeRemedy.objects.create(
            title=request.POST['title'],
            description=request.POST.get('description', ''),
            is_featured='is_featured' in request.POST,
            image=request.FILES.get('image'),
            video=request.FILES.get('video'),
        )
        return redirect('dashboard_remedies')
    return render(request, 'dashboard/remedy_form.html', {'editing': False, 'active': 'remedies'})


@admin_required
def remedy_edit(request, pk):
    remedy = get_object_or_404(HomeRemedy, pk=pk)
    if request.method == 'POST':
        remedy.title = request.POST['title']
        remedy.description = request.POST.get('description', '')
        remedy.is_featured = 'is_featured' in request.POST
        if 'image' in request.FILES:
            remedy.image = request.FILES['image']
        if 'video' in request.FILES:
            remedy.video = request.FILES['video']
        remedy.save()
        return redirect('dashboard_remedies')
    return render(request, 'dashboard/remedy_form.html', {
        'remedy': remedy, 'editing': True, 'active': 'remedies',
    })


@admin_required
def remedy_delete(request, pk):
    if request.method == 'POST':
        HomeRemedy.objects.filter(pk=pk).delete()
    return redirect('dashboard_remedies')


# ─────────────────────────────────────────
#  ORDER MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def order_list(request):
    orders = Order.objects.select_related('user').order_by('-created_at')
    status = request.GET.get('status', '')
    if status:
        orders = orders.filter(status=status)
    return render(request, 'dashboard/orders.html', {
        'orders': orders, 'selected_status': status, 'active': 'orders',
    })


@admin_required
def order_detail(request, pk):
    order = get_object_or_404(Order.objects.select_related('user').prefetch_related('items__product'), pk=pk)
    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status:
            order.status = new_status
            order.save()
        return redirect('dashboard_order_detail', pk=pk)
    return render(request, 'dashboard/order_detail.html', {'order': order, 'active': 'orders'})


# ─────────────────────────────────────────
#  USER MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def user_list(request):
    users = User.objects.order_by('-date_joined')
    q = request.GET.get('q', '')
    if q:
        users = users.filter(Q(username__icontains=q) | Q(email__icontains=q))
    return render(request, 'dashboard/users.html', {'users': users, 'q': q, 'active': 'users'})


@admin_required
def user_toggle(request, pk):
    """Toggle active status of a user."""
    if request.method == 'POST':
        user = get_object_or_404(User, pk=pk)
        if user != request.user:  # Don't let admin block themselves
            user.is_active = not user.is_active
            user.save()
    return redirect('dashboard_users')


@admin_required
def user_role(request, pk):
    """Change user role."""
    if request.method == 'POST':
        user = get_object_or_404(User, pk=pk)
        role = request.POST.get('role', '')
        if role == 'admin':
            user.is_staff = True
            user.is_superuser = True
        elif role == 'staff':
            user.is_staff = True
            user.is_superuser = False
        else:
            user.is_staff = False
            user.is_superuser = False
        user.save()
    return redirect('dashboard_users')


# ─────────────────────────────────────────
#  REVIEW & MESSAGE MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def review_list(request):
    reviews = Review.objects.select_related('product').order_by('-created_at')
    status = request.GET.get('status', '')
    if status == 'pending':
        reviews = reviews.filter(is_approved=False)
    elif status == 'approved':
        reviews = reviews.filter(is_approved=True)
    return render(request, 'dashboard/reviews.html', {
        'reviews': reviews, 'selected_status': status, 'active': 'reviews',
    })


@admin_required
def review_toggle(request, pk):
    if request.method == 'POST':
        review = get_object_or_404(Review, pk=pk)
        review.is_approved = not review.is_approved
        review.save()
    return redirect('dashboard_reviews')


@admin_required
def review_delete(request, pk):
    if request.method == 'POST':
        Review.objects.filter(pk=pk).delete()
    return redirect('dashboard_reviews')


@admin_required
def message_list(request):
    messages = ContactMessage.objects.order_by('-created_at')
    return render(request, 'dashboard/messages.html', {'contact_messages': messages, 'active': 'messages'})


@admin_required
def message_read(request, pk):
    if request.method == 'POST':
        msg = get_object_or_404(ContactMessage, pk=pk)
        msg.is_read = True
        msg.save()
    return redirect('dashboard_messages')


@admin_required
def message_delete(request, pk):
    if request.method == 'POST':
        ContactMessage.objects.filter(pk=pk).delete()
    return redirect('dashboard_messages')


# ─────────────────────────────────────────
#  ABOUT SECTION MANAGEMENT
# ─────────────────────────────────────────
@admin_required
def about_manage(request):
    about = AboutSection.objects.first()

    if request.method == 'POST':
        description = request.POST.get('description', '').strip()
        video_1_file = request.FILES.get('video_1')
        video_2_file = request.FILES.get('video_2')
        clear_video_2 = request.POST.get('clear_video_2') == '1'

        if about is None:
            # First time — require at least video_1
            if not video_1_file:
                messages.error(request, 'Video 1 is required to create the About section.')
                return render(request, 'dashboard/about.html', {'about': about, 'active': 'about'})
            about = AboutSection(description=description, video_1=video_1_file)
            if video_2_file:
                about.video_2 = video_2_file
            about.save()
            messages.success(request, 'About section created successfully!')
        else:
            about.description = description

            # Replace video_1 if new file uploaded
            if video_1_file:
                # Delete old file from disk
                if about.video_1 and os.path.isfile(about.video_1.path):
                    os.remove(about.video_1.path)
                about.video_1 = video_1_file

            # Handle video_2
            if clear_video_2:
                if about.video_2 and os.path.isfile(about.video_2.path):
                    os.remove(about.video_2.path)
                about.video_2 = None
            elif video_2_file:
                if about.video_2 and os.path.isfile(about.video_2.path):
                    os.remove(about.video_2.path)
                about.video_2 = video_2_file

            about.save()
            messages.success(request, 'About section updated successfully!')

        return redirect('dashboard_about')

    return render(request, 'dashboard/about.html', {'about': about, 'active': 'about'})
