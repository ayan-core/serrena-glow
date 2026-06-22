from django.contrib import admin
from .models import Category, Product, AboutSection, Treatment, ContactMessage, HomeRemedy, ProductImage, Review


admin.site.site_header = "Serrena Glow – Admin"
admin.site.site_title = "Serrena Glow Admin"
admin.site.index_title = "Dashboard Overview"


class ProductImageInline(admin.TabularInline):
    model = ProductImage
    extra = 3


class ProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'category', 'price', 'stock', 'is_available', 'is_featured', 'badge']
    list_filter = ['category', 'is_available', 'is_featured', 'badge']
    search_fields = ['name', 'description']
    inlines = [ProductImageInline]


class ReviewAdmin(admin.ModelAdmin):
    list_display = ['user_name', 'product', 'rating', 'is_approved', 'created_at']
    list_filter = ['is_approved', 'rating']
    actions = ['approve_reviews']

    def approve_reviews(self, request, queryset):
        queryset.update(is_approved=True)
    approve_reviews.short_description = "Approve selected reviews"


admin.site.register(Category)
admin.site.register(Product, ProductAdmin)
admin.site.register(AboutSection)
admin.site.register(Treatment)
admin.site.register(ContactMessage)
admin.site.register(HomeRemedy)
admin.site.register(Review, ReviewAdmin)
