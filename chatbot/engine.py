"""
Serrena Glow — Smart Chatbot Engine v2.0
=========================================
Rule-based logic handles 95%+ of queries (zero API cost).
AI (Google Gemini) is invoked ONLY for truly unknown questions.

Upgrades in v2.0:
  - Specific product name lookup (e.g. "sunscreen", "vitamin c serum")
  - "price of [product]" intent → exact price
  - "show [category]" → products by category
  - Stock / availability info in serialised product cards
  - Ingredient-based search (e.g. "hyaluronic acid")
  - Order of intent detection improved (specific > general)
  - Fallback never says "I am not sure"
"""

import re
from core.models import Product, Treatment, HomeRemedy, Category


# ── Keyword maps ─────────────────────────────────────────────────────────────

SKIN_TYPE_KEYWORDS = {
    'dry': ['dry', 'flaky', 'rough', 'tight', 'peeling', 'dehydrated', 'cracked', 'chapped'],
    'oily': ['oily', 'greasy', 'shiny', 'sebum', 'excess oil', 'oil control', 'oiliness'],
    'acne': ['acne', 'pimple', 'breakout', 'zit', 'blemish', 'cystic', 'whitehead', 'blackhead', 'spots'],
    'sensitive': ['sensitive', 'irritated', 'redness', 'rash', 'allergic', 'reactive', 'burning', 'itchy'],
    'combination': ['combination', 'combo', 'mixed', 't-zone', 'tzone'],
    'normal': ['normal', 'balanced', 'clear skin', 'healthy skin'],
}

SKIN_TYPE_ADVICE = {
    'dry': {
        'tips': [
            "Use a gentle, hydrating cleanser (avoid foaming ones)",
            "Apply hyaluronic acid serum on damp skin",
            "Use a rich moisturizer with ceramides",
            "Don't skip sunscreen — dehydration worsens with UV",
            "Try overnight sleeping masks for deep hydration",
        ],
        'ingredients': ['Hyaluronic Acid', 'Ceramides', 'Glycerin', 'Shea Butter', 'Squalane'],
        'search_terms': ['moisturizer', 'hydrating', 'cream', 'serum', 'dry', 'ceramide', 'hyaluronic'],
    },
    'oily': {
        'tips': [
            "Use a gentle foaming or gel cleanser",
            "Apply niacinamide serum to control sebum",
            "Use lightweight, oil-free moisturizer",
            "Clay masks 1-2x/week help absorb excess oil",
            "Never skip moisturizer — dehydrated skin overproduces oil",
        ],
        'ingredients': ['Niacinamide', 'Salicylic Acid', 'Tea Tree', 'Clay', 'Zinc'],
        'search_terms': ['oil', 'control', 'gel', 'niacinamide', 'mattifying', 'lightweight', 'oily'],
    },
    'acne': {
        'tips': [
            "Use salicylic acid (BHA) cleanser to unclog pores",
            "Apply benzoyl peroxide on active spots",
            "Use non-comedogenic, oil-free products",
            "Don't pop pimples — it causes scarring",
            "Change pillowcases frequently",
        ],
        'ingredients': ['Salicylic Acid', 'Benzoyl Peroxide', 'Tea Tree Oil', 'Niacinamide', 'Retinol'],
        'search_terms': ['acne', 'salicylic', 'cleanser', 'spot', 'pimple', 'clear', 'blemish'],
    },
    'sensitive': {
        'tips': [
            "Use fragrance-free, minimal-ingredient products",
            "Patch test every new product before full use",
            "Apply soothing ingredients like aloe & centella",
            "Avoid harsh exfoliants and alcohols",
            "Use mineral sunscreen (zinc oxide/titanium dioxide)",
        ],
        'ingredients': ['Centella Asiatica', 'Aloe Vera', 'Chamomile', 'Oat Extract', 'Allantoin'],
        'search_terms': ['sensitive', 'gentle', 'soothing', 'calm', 'fragrance-free', 'aloe'],
    },
    'combination': {
        'tips': [
            "Use a gentle gel cleanser that won't over-dry",
            "Apply lightweight moisturizer all over",
            "Use targeted treatments (clay on T-zone, hydrating mask on cheeks)",
            "Niacinamide works great for balancing combination skin",
            "Don't over-wash — twice daily is enough",
        ],
        'ingredients': ['Niacinamide', 'Hyaluronic Acid', 'Green Tea', 'Aloe Vera'],
        'search_terms': ['combination', 'balance', 'lightweight', 'gel', 'niacinamide'],
    },
    'normal': {
        'tips': [
            "Maintain with a gentle cleanser + good moisturizer",
            "Use antioxidant serum (Vitamin C) for glow",
            "Sunscreen is essential even for normal skin",
            "Exfoliate gently 1-2x/week",
        ],
        'ingredients': ['Vitamin C', 'Hyaluronic Acid', 'Peptides', 'Antioxidants'],
        'search_terms': ['glow', 'vitamin c', 'serum', 'moisturizer', 'daily'],
    },
}

GREETING_PATTERNS = [
    r'\b(hi|hello|hey|hola|howdy|sup|yo|hii+|namaste|helo|heyy)\b',
    r'^(good\s*(morning|afternoon|evening|night))',
    r'\bgreetings\b',
]

FAREWELL_PATTERNS = [
    r'\b(bye|goodbye|see\s*ya|later|thanks|thank\s*you|thnx|thanku|dhanyawad|ok\s*bye|cya)\b',
]

# Intent detection patterns (order matters — specific first)
INTENT_PATTERNS = {
    'price_of_product': [
        r'\b(price|cost|how\s+much|rate)\b.*\bof\b\s+.+',
        r'\b(price|cost|how\s+much|rate)\b\s+.{3,}',
        r'\bhow\s+much\s+(is|does|costs?)\b',
        r'\bwhat\s+(is|are)\s+the\s+price\b',
    ],
    'budget_query': [
        r'\b(under|below|less\s+than|within|upto|up\s+to|max|maximum)\b\s*₹?\s*\d+',
        r'₹?\d+\s*(or\s+)?(under|below|less|max|budget)',
        r'\bbudget\b.*\d+',
        r'\bcheap\w*\b.*\b(product|sunscreen|moisturizer|serum|cream)',
        r'\b(product|sunscreen|moisturizer|serum|cream)\b.*\bcheap\w*\b',
    ],
    'product_availability': [
        r'\b(available|in\s+stock|stock|do\s+you\s+have|do\s+you\s+sell|can\s+i\s+get|get\s+me)\b',
    ],
    'show_products': [
        r'\bshow\s+(me\s+)?(all\s+|your\s+)?products?\b',
        r'\bsee\s+(all\s+|your\s+)?products?\b',
        r'\b(all|your|list)\s+products?\b',
        r'\bproducts?\s+(list|catalog|catalogue)\b',
        r'\bwhat\s+(products?|items?)\s+(do\s+you|you)\s+(have|sell|offer)\b',
    ],
    'show_remedies': [
        r'\bshow\s+(me\s+)?(all\s+|your\s+)?remed\w*\b',
        r'\bsee\s+(all\s+|your\s+)?remed\w*\b',
        r'\b(all|your|list)\s+remed\w*\b',
    ],
    'show_treatments': [
        r'\bshow\s+(me\s+)?(all\s+|your\s+)?treatments?\b',
        r'\bsee\s+(all\s+|your\s+)?treatments?\b',
        r'\b(all|your|list)\s+treatments?\b',
    ],
    'specific_product': [
        r'\b(sunscreen|spf|sun\s*screen|sun\s*block|sun\s*protection)\b',
        r'\b(moisturizer|moisturiser|face\s+cream|day\s+cream|night\s+cream|lotion)\b',
        r'\b(serum|vitamin\s*c|hyaluronic|niacinamide|retinol|peptide)\b',
        r'\b(cleanser|face\s+wash|foaming|gel\s+cleanser|cleaner)\b',
        r'\b(toner|essence|mist|rose\s*water)\b',
        r'\b(eye\s+cream|dark\s+circle)\b',
        r'\b(mask|sheet\s+mask|clay\s+mask|face\s+mask)\b',
        r'\b(scrub|exfoliant|exfoliator|aha|bha|chemical\s+exfol)\b',
        r'\b(lip\s+balm|lip\s+care|chapped\s+lips)\b',
        r'\b(hair\s+oil|hair\s+mask|hair\s+serum|scalp)\b',
    ],
    'product_recommendation': [
        r'\b(recommend|suggest|best|top|popular|featured|good|nice)\b.*\b(product|item|buy|purchase)\b',
        r'\b(best|top|popular|featured)\b.*\b(product|item)\b',
        r'\bwhat\s+(should|can)\s+i\s+(buy|use|try|get)\b',
        r'\b(recommend|suggest)\b',
        r'\bbest\s+product\b',
        r'\bshow\s+(me\s+)?(all\s+)?product',
        r'\bsee\s+products?\b',
        r'\ball\s+products?\b',
    ],
    'treatment_query': [
        r'\btreatments?\b',
        r'\b(facial|routine|skincare\s+routine|face\s+care)\b',
        r'\b(how\s+to|tips?\s+for)\s+(treat|care|fix|improve|clear)\b',
    ],
    'remedy_query': [
        r'\bremedies\b',
        r'\bremedy\b',
        r'\b(home\s*remed\w*|natural\s*remed\w*|diy|homemade|kitchen)\b',
        r'\bremed\w*\b',
    ],
    'contact_query': [
        r'\b(contact|reach|call|phone|email|address|location|support|help\s*line|whatsapp)\b',
    ],
    'shipping_query': [
        r'\b(shipping|delivery|deliver|ship|dispatch|track|order\s+status)\b',
    ],
    'return_query': [
        r'\b(return|refund|exchange|money\s+back|cancel)\b',
    ],
    'price_query': [
        r'\b(price|cost|how\s+much|rate|cheap|expensive|affordable|discount|offer|sale)\b',
    ],
    'about_query': [
        r'\b(about|who\s+(are|is)|what\s+is\s+serrena|company|brand|story)\b',
    ],
    'ingredients_query': [
        r'\b(ingredient|contain|formula|what\s+is\s+in|made\s+(of|with|from))\b',
    ],
}


def detect_skin_type(message):
    """Detect skin type from user message."""
    msg = message.lower()
    for skin_type, keywords in SKIN_TYPE_KEYWORDS.items():
        for kw in keywords:
            if kw in msg:
                return skin_type
    return None


def detect_intent(message):
    """Detect user intent from message patterns. Returns first match."""
    msg = message.lower().strip()
    for intent, patterns in INTENT_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, msg, re.IGNORECASE):
                return intent
    return None


def is_greeting(message):
    msg = message.lower().strip()
    for pattern in GREETING_PATTERNS:
        if re.search(pattern, msg, re.IGNORECASE):
            return True
    return False


def is_farewell(message):
    msg = message.lower().strip()
    for pattern in FAREWELL_PATTERNS:
        if re.search(pattern, msg, re.IGNORECASE):
            return True
    return False


# ── Database query helpers ───────────────────────────────────────────────────

def search_products(search_terms, limit=6):
    """Search products by multiple terms, return best matches."""
    from django.db.models import Q
    q = Q()
    for term in search_terms:
        q |= (
            Q(name__icontains=term) |
            Q(description__icontains=term) |
            Q(category__name__icontains=term)
        )
    products = (
        Product.objects
        .filter(q, is_available=True)
        .select_related('category')
        .prefetch_related('images')
        .distinct()[:limit]
    )
    if not products.exists():
        products = (
            Product.objects
            .filter(is_available=True)
            .select_related('category')
            .prefetch_related('images')
            .order_by('-is_featured', '-created_at')[:limit]
        )
    return products


def search_products_by_name(query, limit=6):
    """
    Find products whose name contains the query (case-insensitive).
    Falls back to description/category search then featured products.
    """
    from django.db.models import Q, Case, When, IntegerField

    # Priority 1 — name starts with query
    # Priority 2 — name contains query
    # Priority 3 — description / category contains query
    qs = (
        Product.objects
        .filter(is_available=True)
        .select_related('category')
        .prefetch_related('images')
        .filter(
            Q(name__icontains=query) |
            Q(description__icontains=query) |
            Q(category__name__icontains=query)
        )
        .annotate(
            relevance=Case(
                When(name__istartswith=query, then=0),
                When(name__icontains=query, then=1),
                default=2,
                output_field=IntegerField(),
            )
        )
        .order_by('relevance', '-is_featured')[:limit]
    )
    return qs


def extract_product_query(message):
    """
    Try to extract what product the user is asking about.
    Strips common filler words and returns a clean search string.
    """
    msg = message.lower().strip()
    # Remove intent-triggering words to isolate the product name
    fillers = [
        r'\b(what is the|what\'s the|tell me the|show me the|what is|show me|show|tell me)\b',
        r'\b(price of|cost of|rate of|how much is|how much does|price for)\b',
        r'\b(do you have|do you sell|is there|can i get|get me)\b',
        r'\b(available|in stock|stock)\b',
        r'\b(best|good|top|recommend|suggest)\b',
        r'\b(your|the|a|an|some|any)\b',
        r'\b(product|products|item|items)\b',
        r'\b(under|below|less\s+than|within|upto|up\s+to|max|budget)\b',
        r'₹?\d+',
        r'\?$',
    ]
    cleaned = msg
    for filler in fillers:
        cleaned = re.sub(filler, ' ', cleaned, flags=re.IGNORECASE)
    cleaned = ' '.join(cleaned.split()).strip()
    return cleaned if len(cleaned) >= 2 else ''


def extract_price_limit(message):
    """
    Extract a price limit from messages like 'under 300', 'below 500', 'less than 200'.
    Returns the price as an integer or None.
    """
    msg = message.lower().strip()
    patterns = [
        r'\b(?:under|below|less\s+than|within|upto|up\s+to|max|maximum|budget)\s*₹?\s*(\d+)',
        r'₹?(\d+)\s*(?:or\s+)?(?:under|below|less|max|budget)',
    ]
    for pattern in patterns:
        match = re.search(pattern, msg)
        if match:
            return int(match.group(1))
    return None


def get_featured_products(limit=6):
    """Get featured/popular products."""
    products = (
        Product.objects
        .filter(is_available=True, is_featured=True)
        .select_related('category')
        .prefetch_related('images')[:limit]
    )
    if not products.exists():
        products = (
            Product.objects
            .filter(is_available=True)
            .select_related('category')
            .prefetch_related('images')
            .order_by('-created_at')[:limit]
        )
    return products


def get_treatments(limit=4):
    """Get featured treatments."""
    treatments = Treatment.objects.filter(is_featured=True)[:limit]
    if not treatments.exists():
        treatments = Treatment.objects.all()[:limit]
    return treatments


def get_remedies(limit=4):
    """Get home remedies."""
    remedies = HomeRemedy.objects.filter(is_featured=True)[:limit]
    if not remedies.exists():
        remedies = HomeRemedy.objects.all()[:limit]
    return remedies


def serialize_products(products):
    """Convert products to JSON-safe dicts with image URLs, stock info, and links."""
    from urllib.parse import quote
    result = []
    for p in products:
        images = list(p.images.all())
        img_url = images[0].image.url if images else None

        # Stock status
        if p.stock == 0:
            stock_status = 'out_of_stock'
        elif p.stock <= 5:
            stock_status = 'low_stock'
        else:
            stock_status = 'in_stock'

        # Build a direct URL to the products page with search filter
        product_url = f'/all-products/?search={quote(p.name)}'

        result.append({
            'id': p.id,
            'name': p.name,
            'price': str(p.discounted_price),
            'original_price': str(p.price),
            'discount': p.discount_percent,
            'category': p.category.name,
            'image': img_url,
            'badge': p.badge,
            'stock': p.stock,
            'stock_status': stock_status,
            'url': product_url,
            'description': p.description[:100] + '…' if len(p.description) > 100 else p.description,
        })
    return result


def format_price_text(products):
    """
    Build a nice text-based price list for showing prices in chat.
    Returns formatted string with product names, prices, and discounts.
    """
    lines = []
    for p in products:
        price_str = f"₹{p.discounted_price}"
        if p.discount_percent and p.discount_percent > 0:
            price_str += f" ~~₹{p.price}~~ ({p.discount_percent}% off!)"

        stock_info = ""
        if p.stock == 0:
            stock_info = " — ⚠️ Out of Stock"
        elif p.stock <= 5:
            stock_info = f" — ⚡ Only {p.stock} left!"

        lines.append(f"• **{p.name}** — **{price_str}**{stock_info}")
    return '\n'.join(lines)


def serialize_treatments(treatments):
    result = []
    for t in treatments:
        result.append({
            'id': t.id,
            'title': t.title,
            'description': t.description[:120] + '…' if len(t.description) > 120 else t.description,
            'difficulty': t.difficulty,
            'duration': t.duration,
            'image': t.image.url if t.image else None,
        })
    return result


def serialize_remedies(remedies):
    result = []
    for r in remedies:
        result.append({
            'id': r.id,
            'title': r.title,
            'description': r.description[:120] + '…' if len(r.description) > 120 else r.description,
            'image': r.image.url if r.image else None,
        })
    return result


# ── Specific product keyword → search term map ───────────────────────────────

PRODUCT_KEYWORD_MAP = {
    'sunscreen': ['sunscreen', 'spf', 'sun protection', 'sunblock'],
    'spf': ['sunscreen', 'spf', 'sun protection'],
    'moisturizer': ['moisturizer', 'cream', 'lotion', 'hydrating'],
    'moisturiser': ['moisturizer', 'cream', 'lotion'],
    'serum': ['serum'],
    'vitamin c': ['vitamin c', 'vit c', 'ascorbic', 'brightening'],
    'vitamin c serum': ['vitamin c', 'brightening', 'serum'],
    'hyaluronic': ['hyaluronic', 'hydrating', 'hydration'],
    'niacinamide': ['niacinamide', 'pore', 'oil control'],
    'retinol': ['retinol', 'anti aging', 'wrinkle'],
    'cleanser': ['cleanser', 'face wash', 'cleansing'],
    'face wash': ['face wash', 'cleanser', 'cleansing'],
    'toner': ['toner', 'essence', 'ph balancing'],
    'eye cream': ['eye cream', 'under eye', 'dark circle'],
    'mask': ['mask', 'face mask', 'sheet mask'],
    'clay mask': ['clay mask', 'clay', 'deep cleansing'],
    'scrub': ['scrub', 'exfoliant', 'exfoliator'],
    'lip balm': ['lip balm', 'lip care'],
    'hair oil': ['hair oil', 'hair care', 'scalp'],
    'hair mask': ['hair mask', 'hair treatment'],
}


def match_product_keyword(message):
    """
    Check if message contains a product-type keyword.
    Returns the list of search terms or None.
    """
    msg = message.lower()
    # Check longest matches first
    for keyword in sorted(PRODUCT_KEYWORD_MAP.keys(), key=len, reverse=True):
        if keyword in msg:
            return keyword, PRODUCT_KEYWORD_MAP[keyword]
    return None, None


# ── Main rule-based engine ───────────────────────────────────────────────────

def get_rule_based_response(message):
    """
    Try to answer with rule-based logic.
    Returns response_dict or None if no rule matched (triggers AI).
    """
    msg_lower = message.lower().strip()

    # ── Greetings ──
    if is_greeting(message):
        return {
            'text': (
                "Hello! 👋 Welcome to **Serrena Glow**! I'm your personal skincare assistant.\n\n"
                "How can I help you today? You can ask me about:\n"
                "• 🧴 Product recommendations & prices\n"
                "• 💆 Skin type advice (dry, oily, acne, sensitive)\n"
                "• 🌿 Home remedies\n"
                "• 💊 Skincare treatments\n"
                "• 📦 Shipping & returns"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': [
                'I have dry skin', 'I have oily skin',
                'Show best products', 'Home remedies', 'Treatments',
            ],
        }

    # ── Farewells ──
    if is_farewell(message):
        return {
            'text': (
                "Thank you for chatting with us! 💛 "
                "Remember — beautiful skin begins with good care. Visit us anytime!\n\n"
                "✨ *Serrena Glow — Your Journey to Radiant Skin*"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': [],
        }

    # Check what intent the user has
    intent = detect_intent(message)

    # ── "Show products" — explicit show command ──
    if intent == 'show_products':
        products = get_featured_products(6)
        return {
            'text': (
                "🌟 **Our Best-Selling Products**\n\n"
                "Here are the products our customers love the most — crafted with natural ingredients for real results. "
                "Each one is carefully formulated to nourish, protect, and glow up your skincare routine!"
            ),
            'products': serialize_products(products),
            'treatments': [],
            'remedies': [],
            'quick_replies': ['I have dry skin', 'I have oily skin', 'Show treatments', 'Show remedies'],
        }

    # ── "Show remedies" — explicit show command ──
    if intent == 'show_remedies':
        remedies = get_remedies(4)
        return {
            'text': "Here are some wonderful **natural home remedies** 🌿\nSimple, effective, made with natural ingredients:",
            'products': [],
            'treatments': [],
            'remedies': serialize_remedies(remedies),
            'quick_replies': ['Show products', 'Show treatments', 'I have acne'],
        }

    # ── "Show treatments" — explicit show command ──
    if intent == 'show_treatments':
        treatments = get_treatments(4)
        return {
            'text': "Here are some popular **skincare treatments** you can try 💆\u200d♀️\nEach one is curated by our experts:",
            'products': [],
            'treatments': serialize_treatments(treatments),
            'remedies': [],
            'quick_replies': ['Show products', 'Show remedies', 'My skin type is sensitive'],
        }

    # ── Budget query — "sunscreen under 300", "moisturizer below 500" ──
    if intent == 'budget_query':
        price_limit = extract_price_limit(message)
        query = extract_product_query(message)
        keyword, search_terms = match_product_keyword(message)

        if keyword and search_terms:
            products = list(search_products(search_terms, limit=12))
        elif query:
            products = list(search_products_by_name(query, limit=12))
        else:
            products = list(Product.objects.filter(is_available=True)
                           .select_related('category').prefetch_related('images')
                           .order_by('price')[:12])

        # Filter by price limit
        if price_limit and products:
            filtered = [p for p in products if p.discounted_price <= price_limit]
            if filtered:
                products = filtered
                product_name = keyword or query or 'products'
                price_list = format_price_text(products[:6])
                return {
                    'text': f"💰 **{product_name.title()} under ₹{price_limit}:**\n\n{price_list}",
                    'products': serialize_products(products[:6]),
                    'treatments': [],
                    'remedies': [],
                    'quick_replies': ['Show all products', 'I have dry skin', 'Contact us'],
                }
            else:
                # No products in budget, show closest options
                product_name = keyword or query or 'products'
                cheapest = sorted(products, key=lambda p: p.discounted_price)[:4]
                price_list = format_price_text(cheapest)
                return {
                    'text': f"😔 Sorry, no **{product_name}** under ₹{price_limit} right now. Here are our most affordable options:\n\n{price_list}",
                    'products': serialize_products(cheapest),
                    'treatments': [],
                    'remedies': [],
                    'quick_replies': ['Show all products', 'Contact us'],
                }
        elif products:
            product_name = keyword or query or 'products'
            price_list = format_price_text(products[:6])
            return {
                'text': f"💰 **Best {product_name} with prices:**\n\n{price_list}",
                'products': serialize_products(products[:6]),
                'treatments': [],
                'remedies': [],
                'quick_replies': ['Show all products', 'I have dry skin', 'Contact us'],
            }

    # ── "Price of [product]" — specific product price lookup (TEXT ONLY, no cards) ──
    if intent == 'price_of_product':
        query = extract_product_query(message)
        if query:
            products = list(search_products_by_name(query, limit=6))
            if products:
                price_list = format_price_text(products)
                if len(products) == 1:
                    return {
                        'text': f"💰 **Price of {products[0].name}:**\n\n{price_list}\n\nWant to see the product? Say **\"show {query}\"** 🛒",
                        'products': [],
                        'treatments': [],
                        'remedies': [],
                        'quick_replies': [f'Show {query}', 'Show all products', 'Contact us'],
                    }
                else:
                    return {
                        'text': f"💰 **Prices for \"{query}\":**\n\n{price_list}\n\nWant to browse them? Say **\"show products\"** 🛒",
                        'products': [],
                        'treatments': [],
                        'remedies': [],
                        'quick_replies': ['Show all products', f'Show {query}', 'Contact us'],
                    }

        # If no specific product extracted, show all prices as text
        products = list(get_featured_products(6))
        if products:
            price_list = format_price_text(products)
            return {
                'text': f"💰 **Our product prices:**\n\n{price_list}\n\nSay **\"show products\"** to browse them with images 🛒",
                'products': [],
                'treatments': [],
                'remedies': [],
                'quick_replies': ['Show all products', 'I have dry skin', 'Contact us'],
            }
        return {
            'text': "💰 Ask me about a specific product's price! For example:\n• \"Price of sunscreen\"\n• \"How much is moisturizer\"\n\nOr say **\"show products\"** to see our full catalog 😊",
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Show products', 'Price of sunscreen', 'Price of serum'],
        }

    # ── Availability / "do you have X" ──
    if intent == 'product_availability':
        query = extract_product_query(message)
        if not query:
            # Try keyword match
            keyword, search_terms = match_product_keyword(message)
            if search_terms:
                query = keyword

        if query:
            products = list(search_products_by_name(query, limit=4))
            if products:
                in_stock = [p for p in products if p.stock > 0]
                if in_stock:
                    return {
                        'text': f"✅ Yes! We have **{query}** available. Here are the options:",
                        'products': serialize_products(in_stock[:4]),
                        'treatments': [],
                        'remedies': [],
                        'quick_replies': ['Show all products', 'Check price', 'Contact us'],
                    }
                else:
                    return {
                        'text': f"😔 Sorry, **{query}** is currently out of stock. But here are some similar products you might like:",
                        'products': serialize_products(get_featured_products(4)),
                        'treatments': [],
                        'remedies': [],
                        'quick_replies': ['Show all products', 'Contact us'],
                    }

    # ── Skin type detection ──
    skin_type = detect_skin_type(message)
    if skin_type:
        advice = SKIN_TYPE_ADVICE[skin_type]
        tips_text = '\n'.join([f"• {tip}" for tip in advice['tips']])
        ingredients_text = ', '.join(advice['ingredients'])
        products = search_products(advice['search_terms'], limit=4)

        return {
            'text': (
                f"Great! Here's my advice for **{skin_type} skin** 🌟\n\n"
                f"**Tips:**\n{tips_text}\n\n"
                f"**Key Ingredients to Look For:**\n{ingredients_text}\n\n"
                f"Here are some products from our collection that may help:"
            ),
            'products': serialize_products(products),
            'treatments': [],
            'remedies': [],
            'quick_replies': [
                'Show more products',
                'Home remedies',
                f'Treatments for {skin_type} skin',
            ],
        }

    # ── Specific product type query (sunscreen, moisturizer, serum, etc.) ──
    keyword, search_terms = match_product_keyword(message)
    if keyword:
        products = search_products(search_terms, limit=6)
        serialized = serialize_products(products)
        if serialized:
            PRODUCT_DESCRIPTIONS = {
                'sunscreen': (
                    "☀️ **Sunscreen Products**\n\n"
                    "Protect your skin from harmful UV rays every single day! "
                    "Our sunscreens are lightweight, non-greasy, and perfect for Indian weather. "
                    "Dermatologist-tested and loved by thousands of customers."
                ),
                'spf': (
                    "☀️ **SPF & Sun Protection**\n\n"
                    "Shield your skin with broad-spectrum SPF formulas. "
                    "Whether you're indoors or out, UV damage happens — protect your glow!"
                ),
                'moisturizer': (
                    "💧 **Moisturizers & Hydrating Creams**\n\n"
                    "Give your skin the deep hydration it deserves! "
                    "Our moisturizers lock in moisture all day, soften dry patches, "
                    "and keep your skin feeling plump and healthy."
                ),
                'moisturiser': (
                    "💧 **Moisturizers & Creams**\n\n"
                    "Hydrate, nourish, and restore your skin barrier with our "
                    "ceramide-rich moisturizers — perfect for morning & night routines."
                ),
                'serum': (
                    "✨ **Serums & Concentrates**\n\n"
                    "Supercharge your skincare routine with our targeted serums! "
                    "Packed with active ingredients like Vitamin C, Hyaluronic Acid, and Niacinamide — "
                    "each drop works hard to brighten, tighten, and hydrate your skin."
                ),
                'vitamin c': (
                    "🍊 **Vitamin C Products**\n\n"
                    "Brighten dull skin, fade dark spots, and boost your natural glow! "
                    "Our Vitamin C range is stable, effective, and gentle enough for daily use."
                ),
                'vitamin c serum': (
                    "🍊 **Vitamin C Serums**\n\n"
                    "The gold standard for brightening! Our Vitamin C serums reduce hyperpigmentation, "
                    "even skin tone, and protect against environmental damage."
                ),
                'hyaluronic': (
                    "💦 **Hyaluronic Acid Products**\n\n"
                    "Instantly plump and hydrate your skin with hyaluronic acid — "
                    "it holds 1000x its weight in water! Perfect for dry, dehydrated, or sensitive skin."
                ),
                'niacinamide': (
                    "🌿 **Niacinamide Products**\n\n"
                    "Control oil, minimize pores, and fade blemishes with niacinamide — "
                    "one of the most versatile skincare ingredients. Works for every skin type!"
                ),
                'retinol': (
                    "⚗️ **Retinol & Anti-Aging Products**\n\n"
                    "Turn back time with our retinol range! Reduce fine lines, boost collagen, "
                    "and reveal fresher, younger-looking skin — start slow and let it work its magic."
                ),
                'cleanser': (
                    "🫧 **Cleansers & Face Washes**\n\n"
                    "Start and end your day with a clean canvas! "
                    "Our cleansers remove makeup, dirt, and impurities without stripping moisture — "
                    "leaving skin fresh, soft, and balanced."
                ),
                'face wash': (
                    "🫧 **Face Washes**\n\n"
                    "Refresh your skin with our gentle yet effective face washes! "
                    "Formulated to cleanse deeply while maintaining your skin's natural pH balance."
                ),
                'toner': (
                    "💫 **Toners & Essences**\n\n"
                    "Prep your skin to absorb serums better with our toners! "
                    "They balance pH, hydrate, and soothe — the must-have step between cleansing and moisturizing."
                ),
                'eye cream': (
                    "👁️ **Eye Creams**\n\n"
                    "The delicate skin around your eyes needs special care! "
                    "Our eye creams target dark circles, puffiness, and fine lines for bright, wide-awake eyes."
                ),
                'mask': (
                    "🎭 **Face Masks**\n\n"
                    "Treat your skin to an at-home spa experience! "
                    "From hydrating sheet masks to deep-cleansing clay masks — "
                    "a weekly masking routine makes a huge difference."
                ),
                'scrub': (
                    "🌀 **Scrubs & Exfoliants**\n\n"
                    "Reveal smoother, brighter skin by removing dead cells! "
                    "Our scrubs and chemical exfoliants unclog pores, even texture, and boost radiance."
                ),
                'lip balm': (
                    "💋 **Lip Care Products**\n\n"
                    "Keep your lips soft, smooth, and kissable! "
                    "Our lip balms are infused with nourishing butters and SPF for all-day protection."
                ),
                'hair oil': (
                    "💆 **Hair Oils & Scalp Care**\n\n"
                    "Nourish your hair from root to tip! "
                    "Our hair oils strengthen follicles, add shine, and promote healthy growth "
                    "with natural botanical blends."
                ),
                'hair mask': (
                    "💆 **Hair Masks & Treatments**\n\n"
                    "Give your hair the deep conditioning it craves! "
                    "Our hair masks repair damage, restore moisture, and leave hair silky smooth."
                ),
            }
            desc_text = PRODUCT_DESCRIPTIONS.get(
                keyword,
                f"🛍️ **{keyword.title()} Products**\n\nHere are our top picks for {keyword} — "
                f"each product is carefully selected for quality, effectiveness, and value."
            )
            return {
                'text': desc_text,
                'products': serialized,
                'treatments': [],
                'remedies': [],
                'quick_replies': ['Show all products', f'Price of {keyword}', 'I have oily skin'],
            }

    # ── Product recommendation ──
    if intent == 'product_recommendation':
        products = get_featured_products(6)
        return {
            'text': (
                "🌟 **Top Picks from Serrena Glow**\n\n"
                "Here are the products our customers can't stop loving! "
                "Each one is crafted with premium, natural ingredients to deliver real, visible results "
                "for your skin. Browse, click, and find your new favourite! 💛"
            ),
            'products': serialize_products(products),
            'treatments': [],
            'remedies': [],
            'quick_replies': ['I have dry skin', 'I have oily skin', 'Show treatments'],
        }

    # ── Generic product search — user named something not matched above ──
    # Try searching the raw message against all product names
    raw_query = extract_product_query(message)
    if raw_query and len(raw_query) >= 2 and intent not in (
        'treatment_query', 'remedy_query', 'contact_query',
        'shipping_query', 'return_query', 'about_query',
    ):
        products = list(search_products_by_name(raw_query, limit=4))
        if products and len(products) > 0:
            return {
                'text': (
                    f"🔍 **Results for \"{ raw_query }\"**\n\n"
                    f"Great news! We found matching products for you. "
                    f"Browse them below to find the perfect fit for your skincare routine. "
                    f"Click any product to see full details and add to cart! 🛒"
                ),
                'products': serialize_products(products),
                'treatments': [],
                'remedies': [],
                'quick_replies': ['Show all products', 'Check price', 'I have dry skin'],
            }

    # ── Treatments ──
    if intent == 'treatment_query':
        treatments = get_treatments(4)
        return {
            'text': "Here are some popular **skincare treatments** you can try 💆‍♀️\nEach one is curated by our experts:",
            'products': [],
            'treatments': serialize_treatments(treatments),
            'remedies': [],
            'quick_replies': ['Show products', 'Home remedies', 'My skin type is sensitive'],
        }

    # ── Remedies ──
    if intent == 'remedy_query':
        remedies = get_remedies(4)
        return {
            'text': "Here are some wonderful **natural home remedies** 🌿\nSimple, effective, made with natural ingredients:",
            'products': [],
            'treatments': [],
            'remedies': serialize_remedies(remedies),
            'quick_replies': ['Show products', 'Show treatments', 'I have acne'],
        }

    # ── Contact ──
    if intent == 'contact_query':
        return {
            'text': (
                "📞 **Contact Serrena Glow:**\n\n"
                "• 📍 **Address:** Ahmedabad, Gujarat, India\n"
                "• 📱 **Phone / WhatsApp:** +91 7990586615\n"
                "• 📧 **Email:** info@serrenaglow.com\n"
                "• 🌐 **Website:** Scroll to the Contact section below!\n\n"
                "We're always happy to help! 💛"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Show products', 'Home remedies'],
        }

    # ── Shipping ──
    if intent == 'shipping_query':
        return {
            'text': (
                "📦 **Shipping Information:**\n\n"
                "• Standard delivery: **3-5 business days**\n"
                "• Express shipping available at checkout\n"
                "• Free shipping on orders above ₹999\n"
                "• Track your order from the **My Orders** page\n\n"
                "Need more help? Just ask! 😊"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Return policy', 'Show products', 'Contact us'],
        }

    # ── Returns ──
    if intent == 'return_query':
        return {
            'text': (
                "🔄 **Return & Refund Policy:**\n\n"
                "• **30-day** hassle-free return policy\n"
                "• Products must be unused and in original packaging\n"
                "• Refunds processed within 5-7 business days\n"
                "• Contact our support team to initiate returns\n\n"
                "Your satisfaction is our priority! 💛"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Contact us', 'Shipping info', 'Show products'],
        }

    # ── Price overview (TEXT ONLY, no cards) ──
    if intent == 'price_query':
        products = list(get_featured_products(6))
        if products:
            price_list = format_price_text(products)
            return {
                'text': f"💰 **Our current prices:**\n\n{price_list}\n\nSay **\"show products\"** to browse with images, or ask about a specific product! 😊",
                'products': [],
                'treatments': [],
                'remedies': [],
                'quick_replies': ['Show products', 'Price of sunscreen', 'I have dry skin'],
            }
        return {
            'text': "💰 We have great products at affordable prices!\nAsk me about a specific product like **\"price of sunscreen\"** or say **\"show products\"** to browse 😊",
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Show products', 'Price of sunscreen', 'Contact us'],
        }

    # ── About ──
    if intent == 'about_query':
        return {
            'text': (
                "✨ **About Serrena Glow:**\n\n"
                "We're your trusted destination for premium home treatments, natural remedies, and organic skincare products.\n\n"
                "🌿 **100% Natural** — All products use pure, organic ingredients\n"
                "🐰 **Cruelty-Free** — Never tested on animals\n"
                "💛 **Made with Love** — Crafted for your wellness journey\n\n"
                "Our mission is to help you achieve radiant, healthy skin through nature's best ingredients!"
            ),
            'products': [],
            'treatments': [],
            'remedies': [],
            'quick_replies': ['Show products', 'Home remedies', 'Contact us'],
        }

    # ── Ingredients query ──
    if intent == 'ingredients_query':
        # Extract what ingredient they're asking about
        query = extract_product_query(message)
        if query:
            products = search_products([query], limit=4)
            serialized = serialize_products(products)
            if serialized:
                return {
                    'text': f"🧪 Here are products containing **{query}** or related ingredients:",
                    'products': serialized,
                    'treatments': [],
                    'remedies': [],
                    'quick_replies': ['Show all products', 'I have dry skin', 'Contact us'],
                }

    # No rule matched — return None to trigger AI fallback
    return None


# ── AI Fallback (Gemini) ─────────────────────────────────────────────────────

def get_ai_response(message, chat_history=None):
    """
    Call Google Gemini API for complex/unknown queries.
    Returns response text or a helpful fallback message.
    """
    import json
    import urllib.request
    import urllib.error
    from django.conf import settings

    api_key = getattr(settings, 'GEMINI_API_KEY', '')
    if not api_key:
        return _fallback_response(message)

    # Build context from database
    categories = list(Category.objects.filter(is_active=True).values_list('name', flat=True))
    product_names = list(Product.objects.filter(is_available=True).values_list('name', flat=True)[:20])
    treatment_names = list(Treatment.objects.values_list('title', flat=True)[:10])
    remedy_names = list(HomeRemedy.objects.values_list('title', flat=True)[:10])

    system_prompt = f"""You are a helpful skincare assistant for "Serrena Glow", a premium skincare website.

RULES:
- Keep responses SHORT (2-4 sentences max)
- Be friendly and professional
- NEVER give medical advice — suggest consulting a dermatologist for medical concerns
- Recommend products from our catalog when relevant
- Use emojis sparingly for warmth
- NEVER say "I am not sure" — always give a helpful suggestion or direction

STORE DATA:
- Product Categories: {', '.join(categories) if categories else 'Various skincare categories'}
- Products: {', '.join(product_names[:15]) if product_names else 'Various skincare products'}
- Treatments available: {', '.join(treatment_names[:8]) if treatment_names else 'Various skincare treatments'}
- Home Remedies: {', '.join(remedy_names[:8]) if remedy_names else 'Various natural remedies'}
- Location: Ahmedabad, Gujarat, India
- Phone: +91 7990586615
- Email: info@serrenaglow.com
- Free shipping above ₹999, 30-day returns"""

    # Build messages
    contents = []
    if chat_history:
        for msg in chat_history[-4:]:  # Keep context small
            role = 'user' if msg['role'] == 'user' else 'model'
            contents.append({'role': role, 'parts': [{'text': msg['content']}]})

    contents.append({'role': 'user', 'parts': [{'text': message}]})

    payload = {
        'system_instruction': {'parts': [{'text': system_prompt}]},
        'contents': contents,
        'generationConfig': {
            'temperature': 0.7,
            'maxOutputTokens': 200,
            'topP': 0.9,
        }
    }

    url = f'https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}'

    try:
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'Content-Type': 'application/json'},
            method='POST'
        )
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())

        candidates = data.get('candidates', [])
        if candidates:
            parts = candidates[0].get('content', {}).get('parts', [])
            if parts:
                return parts[0].get('text', '').strip()

        return _fallback_response(message)

    except (urllib.error.URLError, urllib.error.HTTPError, Exception):
        return _fallback_response(message)


def _fallback_response(message=''):
    """Return a helpful message when AI is unavailable — never 'I am not sure'."""
    return (
        "Great question! 😊 I can best help you with:\n\n"
        "• Tell me your **skin type** (dry, oily, acne, sensitive) for personalized advice\n"
        "• Ask about our **sunscreen, moisturizer, serum** or any specific product\n"
        "• Say **\"show products\"** to browse our full catalog with prices\n"
        "• Ask about **shipping, returns, or contact** info\n\n"
        "Or feel free to reach us directly at **info@serrenaglow.com** 💛"
    )
