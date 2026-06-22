from django.urls import path
from . import views

urlpatterns = [
    path("checkout/", views.checkout_page, name="checkout"),
    path("create/", views.create_order, name="create_order"),
    path("verify/", views.verify_payment, name="verify_payment"),
    path("failed/", views.payment_failed, name="payment_failed"),
    path("success/<int:order_id>/", views.order_success, name="order_success"),
    path("my-orders/", views.my_orders, name="my_orders"),
]
