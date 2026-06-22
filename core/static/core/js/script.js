// === CART SIDEBAR TOGGLE ===
document.getElementById("cart-btn").addEventListener("click", function () {
  document.getElementById("cart-sidebar").classList.add("active");
});

document.getElementById("close-cart").addEventListener("click", function () {
  document.getElementById("cart-sidebar").classList.remove("active");
});

// === CART LOGIC ===
let cart = [];
let total = 0;

// Handle Add to Cart button clicks
document.querySelectorAll(".add-to-cart").forEach(button => {
  button.addEventListener("click", function () {
    let itemName = this.getAttribute("data-name");
    let itemPrice = parseInt(this.getAttribute("data-price"));

    // Add item to cart array
    cart.push({ name: itemName, price: itemPrice });

    // Update total
    total += itemPrice;

    // Update cart display
    updateCart();
  });
});

function updateCart() {
  const cartItemsContainer = document.querySelector(".cart-items");
  const cartTotal = document.getElementById("cart-total");

  // Clear previous items
  cartItemsContainer.innerHTML = "";

  // Add all items dynamically
  cart.forEach(item => {
    let div = document.createElement("div");
    div.classList.add("cart-item");
    div.innerHTML = `<p>${item.name} - ₹${item.price}</p>`;
    cartItemsContainer.appendChild(div);
  });

  // Update total price
  cartTotal.textContent = total;
}

// === PLACE ORDER LOGIC ===
document.getElementById("checkout-btn").addEventListener("click", function () {
  if (cart.length === 0) {
    alert("🛒 Your cart is empty! Please add some items before placing an order.");
  } else {
    alert("✅ Thank you! Your order has been placed successfully.");
    
    // Clear cart
    cart = [];
    total = 0;
    updateCart();

    // Close sidebar after placing order
    document.getElementById("cart-sidebar").classList.remove("active");
  }
});
