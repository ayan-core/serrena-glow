/**
 * ═══════════════════════════════════════════════════════════════════
 *  SERRENA GLOW — AI CHATBOT WIDGET v2.0 (JavaScript)
 *  Smart, fast, efficient — real-time product data, minimal API usage
 * ═══════════════════════════════════════════════════════════════════
 */

(function () {
  'use strict';

  const API_URL          = '/chatbot/';
  const PRODUCT_SEARCH   = '/chatbot/products/';
  const PRODUCT_BASE_URL = '/all-products/';   // Fallback listing page

  let sessionId = localStorage.getItem('sg_chat_session') || '';
  let isOpen    = false;
  let isWaiting = false;

  // ── DOM refs (set after DOMContentLoaded) ──
  let $toggle, $window, $messages, $input, $sendBtn, $badge;

  // ── Quick-suggestion topics (shown on welcome chips + quick replies) ──
  const WELCOME_CHIPS = [
    { icon: 'tint',     msg: 'I have dry skin',      label: 'Dry Skin'     },
    { icon: 'oil-can',  msg: 'I have oily skin',     label: 'Oily Skin'    },
    { icon: 'band-aid', msg: 'I have acne',          label: 'Acne'         },
    { icon: 'star',     msg: 'Show best products',   label: 'Best Products' },
    { icon: 'seedling', msg: 'Home remedies',        label: 'Remedies'     },
    { icon: 'spa',      msg: 'Show treatments',      label: 'Treatments'   },
  ];

  // ── Init ──────────────────────────────────────────────────────────
  document.addEventListener('DOMContentLoaded', function () {
    $toggle   = document.getElementById('cb-toggle');
    $window   = document.getElementById('cb-window');
    $messages = document.getElementById('cb-messages');
    $input    = document.getElementById('cb-input');
    $sendBtn  = document.getElementById('cb-send');
    $badge    = document.getElementById('cb-badge');

    if (!$toggle || !$window) return;

    $toggle.addEventListener('click', toggleChat);
    $sendBtn.addEventListener('click', sendMessage);

    $input.addEventListener('keydown', function (e) {
      if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
      }
    });

    $input.addEventListener('input', function () {
      this.style.height = 'auto';
      this.style.height = Math.min(this.scrollHeight, 80) + 'px';
    });

    // Welcome chip clicks
    document.querySelectorAll('.cb-welcome-chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        sendText(this.dataset.msg || this.textContent.trim());
      });
    });

    var minBtn   = document.getElementById('cb-minimize');
    var clearBtn = document.getElementById('cb-clear');
    if (minBtn)   minBtn.addEventListener('click', toggleChat);
    if (clearBtn) clearBtn.addEventListener('click', clearChat);
  });


  // ── Toggle Chat ───────────────────────────────────────────────────
  function toggleChat() {
    isOpen = !isOpen;
    $toggle.classList.toggle('active', isOpen);
    $window.classList.toggle('open', isOpen);
    if ($badge) $badge.classList.add('hidden');
    if (isOpen) {
      setTimeout(function () { $input.focus(); }, 350);
    }
  }


  // ── Send text (public helper used by chips & quick replies) ───────
  function sendText(text) {
    if (!text || isWaiting) return;
    $input.value = text;
    sendMessage();
  }


  // ── Send Message ──────────────────────────────────────────────────
  function sendMessage() {
    var text = $input.value.trim();
    if (!text || isWaiting) return;

    // Hide welcome screen
    var welcome = document.getElementById('cb-welcome');
    if (welcome) welcome.remove();

    appendMessage('user', text);
    scrollToBottom();
    $input.value = '';
    $input.style.height = 'auto';

    showTyping();
    isWaiting = true;
    $sendBtn.disabled = true;

    fetch(API_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ message: text, session_id: sessionId }),
    })
      .then(function (res) { return res.json(); })
      .then(function (data) {
        hideTyping();
        isWaiting    = false;
        $sendBtn.disabled = false;

        if (data.session_id) {
          sessionId = data.session_id;
          localStorage.setItem('sg_chat_session', sessionId);
        }

        var hasProducts = data.products && data.products.length > 0;
        var hasCards   = data.treatments && data.treatments.length > 0;
        var hasRemedies = data.remedies && data.remedies.length > 0;

        // Track the first bot response element for smart scrolling
        var firstBotEl = null;

        if (data.text) {
          firstBotEl = appendMessage('bot', data.text);
        }

        if (hasProducts) {
          var productsEl = appendProducts(data.products);
          if (!firstBotEl) firstBotEl = productsEl;
        }

        if (hasCards) {
          var cardsEl = appendInfoCards(data.treatments, 'treatment');
          if (!firstBotEl) firstBotEl = cardsEl;
        }

        if (hasRemedies) {
          var remediesEl = appendInfoCards(data.remedies, 'remedy');
          if (!firstBotEl) firstBotEl = remediesEl;
        }

        if (data.quick_replies && data.quick_replies.length > 0) {
          appendQuickReplies(data.quick_replies);
        }

        // Scroll to the start of the bot's reply so user can read from top
        // and scroll down naturally to see product cards etc.
        if (firstBotEl) {
          scrollToMessage(firstBotEl);
        } else {
          scrollToBottom();
        }
      })
      .catch(function () {
        hideTyping();
        isWaiting = false;
        $sendBtn.disabled = false;
        var errEl = appendMessage('bot', "Oops! Something went wrong. Please try again in a moment. 😅");
        scrollToMessage(errEl);
      });
  }


  // ── Append message bubble ─────────────────────────────────────────
  function appendMessage(role, text) {
    var wrapper = document.createElement('div');
    wrapper.className = 'cb-msg cb-msg--' + role;

    var avatar = document.createElement('div');
    avatar.className = 'cb-msg-avatar';
    avatar.innerHTML = role === 'bot'
      ? '<i class="fas fa-spa"></i>'
      : '<i class="fas fa-user"></i>';

    var contentWrap = document.createElement('div');

    var bubble = document.createElement('div');
    bubble.className = 'cb-bubble';
    bubble.innerHTML = formatText(text);

    var time = document.createElement('div');
    time.className = 'cb-msg-time';
    time.textContent = getTimeString();

    contentWrap.appendChild(bubble);
    contentWrap.appendChild(time);
    wrapper.appendChild(avatar);
    wrapper.appendChild(contentWrap);
    $messages.appendChild(wrapper);
    return wrapper;
  }


  // ── Product cards (rendered like info-cards: vertical, full-width, rich) ──
  function appendProducts(products) {
    var container = document.createElement('div');
    container.className = 'cb-info-cards cb-product-cards';

    products.forEach(function (p) {
      var card = document.createElement('div');
      card.className = 'cb-info-card cb-product-info-card';

      var productUrl = p.url || (PRODUCT_BASE_URL + '?search=' + encodeURIComponent(p.name));
      card.onclick = function () { window.location.href = productUrl; };

      // ── Image — built with DOM APIs so onerror works correctly ──
      var imgWrap = document.createElement('div');
      imgWrap.className = 'cb-info-card-img-wrap';

      if (p.image) {
        var img = document.createElement('img');
        img.alt     = p.name || 'Product';
        img.loading = 'lazy';
        img.onerror = function () {
          imgWrap.innerHTML = '<i class="fas fa-shopping-bag"></i>';
          imgWrap.className = 'cb-no-img-sm';
        };
        // Set src LAST so onerror is already bound when the request fires
        img.src = p.image;
        imgWrap.appendChild(img);
      } else {
        imgWrap.className = 'cb-no-img-sm';
        imgWrap.innerHTML = '<i class="fas fa-shopping-bag"></i>';
      }

      card.appendChild(imgWrap);

      // ── Badge ──
      var badgeHtml = '';
      if (p.badge) {
        badgeHtml = '<span class="cb-pc-badge cb-pc-badge--' + escapeHtml(p.badge) + '">' + escapeHtml(p.badge) + '</span>';
      }

      // ── Stock ──
      var stockHtml = '';
      if (p.stock_status === 'out_of_stock') {
        stockHtml = '<span class="cb-stock-tag cb-stock-out">⚠ Out of Stock</span>';
      } else if (p.stock_status === 'low_stock') {
        stockHtml = '<span class="cb-stock-tag cb-stock-low">⚡ Only ' + escapeHtml(String(p.stock)) + ' left!</span>';
      } else {
        stockHtml = '<span class="cb-stock-tag cb-stock-in">✓ In Stock</span>';
      }

      // ── Price ──
      var priceHtml = '<strong class="cb-price-main">₹' + escapeHtml(String(p.price)) + '</strong>';
      if (p.discount && parseInt(p.discount) > 0) {
        priceHtml +=
          ' <del class="cb-price-old">₹' + escapeHtml(String(p.original_price)) + '</del>' +
          ' <span class="cb-price-off">' + escapeHtml(String(p.discount)) + '% off</span>';
      }

      // ── Description snippet ──
      var descHtml = p.description
        ? '<p class="cb-info-card-desc">' + escapeHtml(p.description) + '</p>'
        : '';

      // ── Card body (safe — no image HTML here) ──
      var body = document.createElement('div');
      body.className = 'cb-info-card-body';
      body.innerHTML =
        '<div class="cb-pc-top-row">' +
          '<span class="cb-info-card-cat">' + escapeHtml(p.category || '') + '</span>' +
          badgeHtml +
        '</div>' +
        '<h4>' + escapeHtml(p.name) + '</h4>' +
        descHtml +
        '<div class="cb-info-card-footer">' +
          '<div class="cb-price-row">' + priceHtml + ' &nbsp;' + stockHtml + '</div>' +
        '</div>';

      // ── View Product button (DOM so click handler is clean) ──
      var viewBtn = document.createElement('button');
      viewBtn.className = 'cb-info-card-btn';
      viewBtn.textContent = 'View Product →';
      viewBtn.onclick = function (e) {
        e.stopPropagation();
        window.location.href = productUrl;
      };
      body.querySelector('.cb-info-card-footer').appendChild(viewBtn);

      card.appendChild(body);
      container.appendChild(card);
    });

    $messages.appendChild(container);
    return container;
  }


  // ── Info cards (treatments / remedies) ────────────────────────────
  function appendInfoCards(items, type) {
    var container = document.createElement('div');
    container.className = 'cb-info-cards';

    items.forEach(function (item) {
      var card = document.createElement('div');
      card.className = 'cb-info-card';

      var pageUrl = type === 'treatment' ? '/treatments/' : '/home-remedies/';
      card.onclick = function () { window.location.href = pageUrl; };

      var imgHtml = item.image
        ? '<img src="' + escapeHtml(item.image) + '" alt="' + escapeHtml(item.title) + '">'
        : '<div class="cb-no-img-sm"><i class="fas fa-' + (type === 'treatment' ? 'spa' : 'seedling') + '"></i></div>';

      var metaHtml = '';
      if (item.difficulty) {
        metaHtml = '<div class="cb-info-card-meta"><i class="fas fa-clock"></i> ' +
          escapeHtml(item.duration || '5 min') + ' · ' + escapeHtml(item.difficulty) + '</div>';
      }

      card.innerHTML =
        imgHtml +
        '<div class="cb-info-card-body">' +
        '<h4>' + escapeHtml(item.title) + '</h4>' +
        '<p>' + escapeHtml(item.description) + '</p>' +
        metaHtml +
        '</div>';

      container.appendChild(card);
    });

    $messages.appendChild(container);
    return container;
  }


  // ── Quick reply buttons ───────────────────────────────────────────
  function appendQuickReplies(replies) {
    // Remove old quick replies
    $messages.querySelectorAll('.cb-quick-replies').forEach(function (el) { el.remove(); });

    var wrap = document.createElement('div');
    wrap.className = 'cb-quick-replies';

    replies.forEach(function (text) {
      var btn = document.createElement('button');
      btn.className = 'cb-quick-btn';
      btn.textContent = text;
      btn.addEventListener('click', function () {
        sendText(text);
      });
      wrap.appendChild(btn);
    });

    $messages.appendChild(wrap);
  }


  // ── Typing indicator ──────────────────────────────────────────────
  function showTyping() {
    if (document.getElementById('cb-typing')) return;
    var typing = document.createElement('div');
    typing.className = 'cb-typing';
    typing.id = 'cb-typing';
    typing.innerHTML =
      '<div class="cb-msg-avatar" style="background:var(--cb-gradient);color:#fff"><i class="fas fa-spa"></i></div>' +
      '<div class="cb-typing-dots"><span></span><span></span><span></span></div>';
    $messages.appendChild(typing);
    scrollToBottom();
  }

  function hideTyping() {
    var typing = document.getElementById('cb-typing');
    if (typing) typing.remove();
  }


  // ── Clear chat ────────────────────────────────────────────────────
  function clearChat() {
    $messages.innerHTML = '';
    sessionId = '';
    localStorage.removeItem('sg_chat_session');

    // Re-build welcome screen
    var welcomeEl = buildWelcomeScreen();
    $messages.appendChild(welcomeEl);
    attachChipListeners(welcomeEl);
  }

  function buildWelcomeScreen() {
    var div = document.createElement('div');
    div.className = 'cb-welcome';
    div.id = 'cb-welcome';

    var chipsHtml = WELCOME_CHIPS.map(function (c) {
      return '<button class="cb-welcome-chip" data-msg="' + escapeHtml(c.msg) + '">' +
        '<i class="fas fa-' + c.icon + '"></i> ' + escapeHtml(c.label) +
        '</button>';
    }).join('');

    div.innerHTML =
      '<div class="cb-welcome-icon"><i class="fas fa-spa"></i></div>' +
      '<h4>Welcome to Serrena Glow! ✨</h4>' +
      '<p>I\'m your personal skincare assistant. Ask me about products, prices, skin types, treatments, or remedies!</p>' +
      '<div class="cb-welcome-chips">' + chipsHtml + '</div>';
    return div;
  }

  function attachChipListeners(parent) {
    (parent || document).querySelectorAll('.cb-welcome-chip').forEach(function (chip) {
      chip.addEventListener('click', function () {
        sendText(this.dataset.msg || this.textContent.trim());
      });
    });
  }


  // ── Helpers ───────────────────────────────────────────────────────
  function scrollToBottom() {
    setTimeout(function () {
      $messages.scrollTop = $messages.scrollHeight;
    }, 50);
  }

  function scrollToMessage(el) {
    // Wait a bit for DOM rendering + animations to start
    setTimeout(function () {
      if (el && $messages) {
        var containerRect = $messages.getBoundingClientRect();
        var elRect = el.getBoundingClientRect();
        // Calculate offset so the element appears near the top of the
        // visible chat area (with a small padding), allowing the user
        // to scroll down to see the rest (product cards, etc.)
        var offset = elRect.top - containerRect.top + $messages.scrollTop;
        $messages.scrollTo({ top: Math.max(0, offset - 12), behavior: 'smooth' });
      }
    }, 120);
  }

  function getTimeString() {
    var d = new Date();
    var h = d.getHours();
    var m = d.getMinutes();
    var ampm = h >= 12 ? 'PM' : 'AM';
    h = h % 12 || 12;
    return h + ':' + (m < 10 ? '0' : '') + m + ' ' + ampm;
  }

  function formatText(text) {
    // **bold**
    text = text.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
    // *italic*
    text = text.replace(/\*(.+?)\*/g, '<em>$1</em>');
    // ~~strikethrough~~ (for original prices)
    text = text.replace(/~~(.+?)~~/g, '<del style="color:var(--cb-text-muted);font-size:0.85em">$1</del>');
    // bullet lines
    text = text.replace(/^• (.+)$/gm, '<li>$1</li>');
    // wrap <li> in <ul>
    text = text.replace(/((?:<li>.+<\/li>\s*)+)/g, '<ul>$1</ul>');
    // newlines → <br>
    text = text.replace(/\n/g, '<br>');
    // clean extra <br> around lists
    text = text.replace(/<br><ul>/g, '<ul>');
    text = text.replace(/<\/ul><br>/g, '</ul>');
    return text;
  }

  function escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;');
  }

})();
