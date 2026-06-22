# core/views.py
from django.shortcuts import render
from .models import Product, Category, AboutSection, Treatment, HomeRemedy


def home(request):
    products = Product.objects.filter(is_available=True).select_related('category').prefetch_related('images')[:8]

    about_section = AboutSection.objects.first()
    treatments = Treatment.objects.all()[:3]
    home_remedies = HomeRemedy.objects.all()[:3]

    context = {
        'products': products,
        'about_section': about_section,
        'treatments': treatments,
        'home_remedies': home_remedies,
    }

    return render(request, 'core/index.html', context)



def all_products(request):
    """
    All Products Page:
    Supports ?search= query parameter for filtering from chatbot links.
    """
    search_query = request.GET.get('search', '').strip()
    categories = Category.objects.filter(is_active=True)

    category_products = {}

    if search_query:
        # When coming from chatbot link, show matching products first
        from django.db.models import Q
        matching = Product.objects.filter(
            Q(name__icontains=search_query) |
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query),
            is_available=True
        ).select_related('category')

        # Group matching products by category
        for product in matching:
            cat = product.category
            if cat not in category_products:
                category_products[cat] = []
            category_products[cat].append(product)

        # Also show other categories with their products
        for category in categories:
            if category not in category_products:
                other_products = Product.objects.filter(
                    category=category,
                    is_available=True
                )
                if other_products.exists():
                    category_products[category] = list(other_products)
    else:
        for category in categories:
            category_products[category] = Product.objects.filter(
                category=category,
                is_available=True
            )

    context = {
        'category_products': category_products,
        'search_query': search_query,
    }
    return render(request, 'core/category_products.html', context)
def treatment_list(request):
    treatments = Treatment.objects.all()
    return render(request, 'core/treatments.html', {
        'treatments': treatments
    })
def home_remedy_list(request):
    home_remedies = HomeRemedy.objects.all()
    return render(request, 'core/home_remedies.html', {
        'home_remedies': home_remedies
    })
