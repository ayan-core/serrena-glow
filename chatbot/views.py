import json
import uuid
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_GET

from .engine import (
    get_rule_based_response,
    get_ai_response,
    get_featured_products,
    serialize_products,
    search_products_by_name,
    search_products,
)
from .models import ChatSession, ChatMessage


@csrf_exempt
@require_POST
def chatbot_api(request):
    """
    POST /chatbot/
    Body: { "message": "...", "session_id": "..." }
    Returns JSON with text, products, treatments, remedies, quick_replies.
    """
    try:
        body = json.loads(request.body)
    except (json.JSONDecodeError, ValueError):
        return JsonResponse({'error': 'Invalid JSON'}, status=400)

    user_message = body.get('message', '').strip()
    session_id = body.get('session_id', '')

    if not user_message:
        return JsonResponse({'error': 'Empty message'}, status=400)

    if len(user_message) > 500:
        return JsonResponse({
            'text': "Please keep your message shorter so I can help you better! 😊",
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': [],
            'used_ai': False,
        })

    # ── Get or create session ──
    if not session_id:
        session_id = uuid.uuid4().hex[:16]

    session, _ = ChatSession.objects.get_or_create(
        session_key=session_id,
        defaults={'message_count': 0}
    )

    # Save user message
    ChatMessage.objects.create(session=session, role='user', content=user_message)
    session.message_count += 1

    # ── Build chat history for AI context ──
    recent_msgs = ChatMessage.objects.filter(session=session).order_by('-created_at')[:8]
    chat_history = [
        {'role': m.role, 'content': m.content}
        for m in reversed(recent_msgs)
    ]

    # ── Try rule-based first ──
    used_ai = False
    response = get_rule_based_response(user_message)

    if response is None:
        # Fall back to AI
        used_ai = True
        ai_text = get_ai_response(user_message, chat_history)

        # Try to find products matching the user's query for real-time data
        from .engine import extract_product_query, match_product_keyword
        query = extract_product_query(user_message)
        products = []

        # First try keyword matching
        keyword, search_terms = match_product_keyword(user_message)
        if search_terms:
            products = list(search_products(search_terms, limit=4))

        # Then try direct name search
        if not products and query and len(query) >= 2:
            products = list(search_products_by_name(query, limit=4))

        # Fall back to featured products
        if not products:
            products = get_featured_products(3)

        response = {
            'text': ai_text,
            'products': serialize_products(products),
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Show products', 'I have dry skin', 'Home remedies', 'Contact us'],
        }

    # Save bot response
    ChatMessage.objects.create(
        session=session,
        role='bot',
        content=response['text'],
        used_ai=used_ai,
    )
    session.message_count += 1
    session.save()

    response['used_ai'] = used_ai
    response['session_id'] = session_id

    return JsonResponse(response)


@require_GET
def product_search_api(request):
    """
    GET /chatbot/products/?q=sunscreen
    Returns matching products as JSON — used by frontend for live search.
    """
    query = request.GET.get('q', '').strip()
    limit = min(int(request.GET.get('limit', 6)), 12)

    if not query or len(query) < 2:
        products = get_featured_products(limit)
    else:
        products = search_products_by_name(query, limit=limit)
        if not list(products):
            # Fallback to keyword search
            products = search_products([query], limit=limit)

    return JsonResponse({
        'products': serialize_products(products),
        'query': query,
    })
