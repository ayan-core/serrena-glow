import json
import razorpay
from django.conf import settings
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from core.models import Product
from .models import Order, OrderItem

# Initialize Razorpay client
razorpay_client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


@login_required
def checkout_page(request):
    """Render the checkout page."""
    return render(request, 'orders/checkout.html', {
        'razorpay_key': settings.RAZORPAY_KEY_ID,
    })


@csrf_exempt
@login_required
def create_order(request):
    """Create order and initiate Razorpay payment."""
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    data = json.loads(request.body)
    cart = data.get("cart", [])
    total = data.get("total", 0)
    address = data.get("address", {})

    if not cart or total <= 0:
        return JsonResponse({"error": "Cart is empty"}, status=400)

    # Create Django order
    order = Order.objects.create(
        user=request.user,
        total_price=total,
        payment_status='pending',
        shipping_name=address.get('name', request.user.get_full_name() or request.user.username),
        shipping_phone=address.get('phone', ''),
        shipping_address=address.get('address', ''),
        shipping_city=address.get('city', ''),
        shipping_state=address.get('state', ''),
        shipping_pincode=address.get('pincode', ''),
    )

    for item in cart:
        try:
            product = Product.objects.get(id=item["id"])
            OrderItem.objects.create(
                order=order,
                product=product,
                price=int(float(item["price"])),
                quantity=item.get("quantity", 1)
            )
        except Product.DoesNotExist:
            continue

    # Create Razorpay order (amount in paise)
    try:
        razorpay_order = razorpay_client.order.create({
            "amount": int(float(total) * 100),
            "currency": "INR",
            "receipt": f"order_{order.id}",
            "payment_capture": 1
        })
        order.razorpay_order_id = razorpay_order["id"]
        order.save()

        return JsonResponse({
            "success": True,
            "order_id": order.id,
            "razorpay_order_id": razorpay_order["id"],
            "razorpay_key": settings.RAZORPAY_KEY_ID,
            "amount": int(float(total) * 100),
            "currency": "INR",
            "name": "Serrena Glow",
            "description": f"Order #{order.id}",
            "prefill": {
                "name": request.user.get_full_name() or request.user.username,
                "email": request.user.email or "",
                "contact": address.get('phone', ''),
            }
        })
    except Exception as e:
        order.payment_status = 'failed'
        order.save()
        return JsonResponse({"error": str(e)}, status=500)


@csrf_exempt
@login_required
def verify_payment(request):
    """Verify Razorpay payment signature and update order status."""
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    data = json.loads(request.body)
    razorpay_order_id = data.get("razorpay_order_id", "")
    razorpay_payment_id = data.get("razorpay_payment_id", "")
    razorpay_signature = data.get("razorpay_signature", "")

    try:
        order = Order.objects.get(razorpay_order_id=razorpay_order_id)
    except Order.DoesNotExist:
        return JsonResponse({"error": "Order not found"}, status=404)

    # Verify signature
    try:
        razorpay_client.utility.verify_payment_signature({
            "razorpay_order_id": razorpay_order_id,
            "razorpay_payment_id": razorpay_payment_id,
            "razorpay_signature": razorpay_signature,
        })
        # Payment verified
        order.razorpay_payment_id = razorpay_payment_id
        order.razorpay_signature = razorpay_signature
        order.payment_status = 'paid'
        order.status = 'Processing'
        order.save()
        return JsonResponse({
            "success": True,
            "message": "Payment verified successfully!",
            "order_id": order.id,
        })

    except razorpay.errors.SignatureVerificationError:
        order.payment_status = 'failed'
        order.save()
        return JsonResponse({"error": "Payment verification failed"}, status=400)


@csrf_exempt
@login_required
def payment_failed(request):
    """Handle failed payments."""
    if request.method != "POST":
        return JsonResponse({"error": "Invalid method"}, status=405)

    data = json.loads(request.body)
    razorpay_order_id = data.get("razorpay_order_id", "")

    try:
        order = Order.objects.get(razorpay_order_id=razorpay_order_id)
        order.payment_status = 'failed'
        order.save()
    except Order.DoesNotExist:
        pass

    return JsonResponse({"success": True, "message": "Payment failure recorded"})


@login_required
def order_success(request, order_id):
    """Show order success page after payment."""
    order = get_object_or_404(
        Order.objects.prefetch_related('items__product'),
        id=order_id, user=request.user
    )
    return render(request, 'orders/success.html', {'order': order})


@login_required
def my_orders(request):
    """Show user's order history."""
    orders = Order.objects.filter(user=request.user).prefetch_related('items__product').order_by('-created_at')
    return render(request, 'orders/my_orders.html', {'orders': orders})
