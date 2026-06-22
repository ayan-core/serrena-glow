from django.db import models
from django.utils import timezone
from decimal import Decimal

class Category(models.Model):
    name = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='products')
    name = models.CharField(max_length=150)
    description = models.TextField(blank=True, default='')
    price = models.DecimalField(max_digits=8, decimal_places=2)
    discount_percent = models.PositiveIntegerField(default=0, help_text="Discount percentage (0-100)")
    stock = models.PositiveIntegerField(default=10)
    is_available = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)
    badge = models.CharField(max_length=30, blank=True, default='',
                             choices=[('', 'None'), ('new', 'New'), ('sale', 'Sale'),
                                      ('trending', 'Trending'), ('featured', 'Featured')])
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.name

    

    @property
    def discounted_price(self):
        if self.discount_percent and self.discount_percent > 0:
            discount = (self.price * Decimal(self.discount_percent)) / Decimal(100)
            return self.price - discount
        return self.price


class ProductImage(models.Model):
    product = models.ForeignKey(Product, related_name='images', on_delete=models.CASCADE)
    image = models.ImageField(upload_to='products/')

    def __str__(self):
        return f"{self.product.name} Image"


class AboutSection(models.Model):
    description = models.TextField()
    video_1 = models.FileField(upload_to='about_videos/')
    video_2 = models.FileField(upload_to='about_videos/', blank=True, null=True)

    def __str__(self):
        return "About Section Content"


class Treatment(models.Model):
    DIFFICULTY_CHOICES = [
        ('easy', 'Easy'),
        ('medium', 'Medium'),
        ('advanced', 'Advanced'),
    ]
    title = models.CharField(max_length=150)
    description = models.TextField()
    image = models.ImageField(upload_to='treatments/', blank=True, null=True)
    video = models.FileField(upload_to='treatments_videos/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    difficulty = models.CharField(max_length=20, choices=DIFFICULTY_CHOICES, default='easy')
    duration = models.CharField(max_length=50, blank=True, default='5 min')
    created_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return self.title


class ContactMessage(models.Model):
    name = models.CharField(max_length=100)
    email = models.EmailField()
    message = models.TextField()
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} — {self.email}"


class HomeRemedy(models.Model):
    title = models.CharField(max_length=150)
    description = models.TextField()
    image = models.ImageField(upload_to='home_remedies/', blank=True, null=True)
    video = models.FileField(upload_to='home_remedies_videos/', blank=True, null=True)
    is_featured = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Home Remedies"

    def __str__(self):
        return self.title


class Review(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='reviews')
    user_name = models.CharField(max_length=100)
    email = models.EmailField(blank=True, default='')
    rating = models.PositiveIntegerField(default=5)
    comment = models.TextField()
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.user_name} — {self.product.name} ({self.rating}★)"
