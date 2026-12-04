
// MARTO PRODUCT SEARCH AND CATEGORY FILTERING

const categoryButtons = document.querySelectorAll(".product-categories button");
const productCards = document.querySelectorAll(".product-card");

const productSearch = document.getElementById("productSearch");
const searchBtn = document.getElementById("searchBtn");

let selectedCategory = "all";

function filterProducts() {
    const searchText = productSearch
        ? productSearch.value.trim().toLowerCase()
        : "";

    productCards.forEach(card => {
        const productName = card.textContent.toLowerCase();

        const matchesCategory =
            selectedCategory === "all" ||
            card.dataset.category === selectedCategory;

        const matchesSearch =
            productName.includes(searchText);

        card.style.display =
            matchesCategory && matchesSearch ? "block" : "none";
    });
}

// CATEGORY BUTTONS
categoryButtons.forEach(button => {
    button.addEventListener("click", () => {
        selectedCategory = button.dataset.filter;
        filterProducts();
    });
});

// SEARCH AS CUSTOMER TYPES
if (productSearch) {
    productSearch.addEventListener("input", filterProducts);

    productSearch.addEventListener("keydown", event => {
        if (event.key === "Enter") {
            filterProducts();
        }
    });
}

// SEARCH BUTTON
if (searchBtn) {
    searchBtn.addEventListener("click", filterProducts);
}

// Product Quantity Controls

document.querySelectorAll(".quantity-control").forEach(control => {
    const minusButton = control.querySelector(".minus-btn");
    const plusButton = control.querySelector(".plus-btn");
    const quantityDisplay = control.querySelector(".quantity");

    let quantity = 1;

    plusButton.addEventListener("click", () => {
        quantity++;
        quantityDisplay.textContent = quantity;
    });

    minusButton.addEventListener("click", () => {
        if (quantity > 1) {
            quantity--;
            quantityDisplay.textContent = quantity;
        }
    });
});

// MARTO Add to Cart - All Products

document.querySelectorAll(".product-card button").forEach(button => {
    button.addEventListener("click", () => {

        const card = button.closest(".product-card");

        const product = {
            name: button.dataset.name || card.querySelector("h3").textContent,
            price: Number(
                button.dataset.price ||
                card.querySelector("p").textContent.replace(/[^\d.]/g, "")
            ),
            image: button.dataset.image || card.querySelector("img").src,
            quantity: 1
        };

        let cart = JSON.parse(localStorage.getItem("martoCart")) || [];

        const existingProduct = cart.find(item => item.name === product.name);

        if (existingProduct) {
            existingProduct.quantity++;
        } else {
            cart.push(product);
        }

        localStorage.setItem("martoCart", JSON.stringify(cart));

        alert(product.name + " added to cart!");
    });
});
// MARTO Display Cart Items

const cartContainer = document.getElementById("cart-items");

if (cartContainer) {
    let cart = JSON.parse(localStorage.getItem("martoCart")) || [];

    function displayCart() {
        cartContainer.innerHTML = "";

        let totalItems = 0;
        let totalPrice = 0;

        if (cart.length === 0) {
            cartContainer.innerHTML = "<h3>Your cart is empty!</h3>";
        }

        cart.forEach((item, index) => {
            totalItems += item.quantity;
            totalPrice += item.price * item.quantity;

            cartContainer.innerHTML += `
                <div class="cart-item">
                    <img src="${item.image}" alt="${item.name}">
                    <div class="cart-item-details">
                        <h3>${item.name}</h3>
                        <p>₹${item.price}</p>

                        <div class="cart-quantity">
                            <button onclick="changeQuantity(${index}, -1)">−</button>
                            <span>${item.quantity}</span>
                            <button onclick="changeQuantity(${index}, 1)">+</button>
                        </div>

                        <button onclick="removeItem(${index})">Remove</button>
                    </div>
                </div>
            `;
        });

        document.getElementById("total-items").textContent = totalItems;
        document.getElementById("total-price").textContent = totalPrice;
    }

    window.changeQuantity = function(index, change) {
        cart[index].quantity += change;

        if (cart[index].quantity < 1) {
            cart[index].quantity = 1;
        }

        localStorage.setItem("martoCart", JSON.stringify(cart));
        displayCart();
    };

    window.removeItem = function(index) {
        cart.splice(index, 1);
        localStorage.setItem("martoCart", JSON.stringify(cart));
        displayCart();
    };

    displayCart();
}
// MARTO Dropdown Menu

const menuToggle = document.getElementById("menuToggle");
const navMenu = document.getElementById("navMenu");

if (menuToggle && navMenu) {
    menuToggle.addEventListener("click", () => {
        navMenu.classList.toggle("active");

        menuToggle.textContent =
            navMenu.classList.contains("active") ? "✕" : "☰";
    });

    document.addEventListener("click", (event) => {
        if (
            !menuToggle.contains(event.target) &&
            !navMenu.contains(event.target)
        ) {
            navMenu.classList.remove("active");
            menuToggle.textContent = "☰";
        }
    });
}
// MARTO Dark / Light Mode

const themeToggle = document.getElementById("themeToggle");

if (themeToggle) {

    // Load saved theme
    const savedTheme = localStorage.getItem("martoTheme");

    if (savedTheme === "dark") {
        document.body.classList.add("dark-mode");
        themeToggle.textContent = "☀️";
    }

    themeToggle.addEventListener("click", () => {

        document.body.classList.toggle("dark-mode");

        const isDark = document.body.classList.contains("dark-mode");

        themeToggle.textContent = isDark ? "☀️" : "🌙";

        localStorage.setItem("martoTheme", isDark ? "dark" : "light");

    });
}


// OPEN CHECKOUT POPUP - CUSTOMER LOGIN REQUIRED
function showCheckout() {
    const user = JSON.parse(localStorage.getItem("martoUser") || "null");
    const token = localStorage.getItem("martoToken");

    if (!user || !token || !["customer", "admin"].includes(user.role)) {
        alert("Please log in or create an account to continue checkout.");
        window.location.href = "login.html";
        return;
    }

    const checkoutForm = document.getElementById("checkoutForm");

    if (checkoutForm) {
        checkoutForm.style.display = "flex";
        document.body.style.overflow = "hidden";
    }
}


// CLOSE CHECKOUT POPUP
function closeCheckout() {
    const checkoutForm = document.getElementById("checkoutForm");

    if (checkoutForm) {
        checkoutForm.style.display = "none";
        document.body.style.overflow = "auto";
    }
}
// HANDLE CHECKOUT AND SAVE ORDER TO DATABASE
const orderForm = document.getElementById("orderForm");

if (orderForm) {
    orderForm.addEventListener("submit", async function(event) {
        event.preventDefault();

        const user = JSON.parse(localStorage.getItem("martoUser") || "null");
        const token = localStorage.getItem("martoToken");

        if (!user || !token || !["customer", "admin"].includes(user.role)) {
            alert("Please login before placing your order.");
            window.location.href = "login.html";
            return;
        }

        const cart = JSON.parse(localStorage.getItem("martoCart") || "[]");

        if (cart.length === 0) {
            alert("Your cart is empty!");
            return;
        }

        const customerName = document.getElementById("customerName").value.trim();
        const placeOrderButton = orderForm.querySelector(".place-order-btn");

        try {
            placeOrderButton.disabled = true;
            placeOrderButton.textContent = "Placing Order...";

            // Get products and their database IDs
            const productsResponse = await fetch("https://marto-tc7o.onrender.com/api/products");

            if (!productsResponse.ok) {
                throw new Error("Unable to load products.");
            }

            const databaseProducts = await productsResponse.json();

            // Match cart products with database products
            const aliases = {
    "fresh tomatoes": "tomato",
    "fresh avocado": "avocado",
    "fresh onions": "fresh onion"
};

            const orderItems = cart.map(item => {
                const cartName = item.name.trim().toLowerCase();
                const databaseName = aliases[cartName] || cartName;

                const product = databaseProducts.find(
                    p => p.name.trim().toLowerCase() === databaseName
                );

                if (!product) {
                    throw new Error(
                        item.name + " is not available in the database yet."
                    );
                }

                return {
                    product_id: Number(product.id),
                    quantity: Number(item.quantity)
                };
            });

            // Send order to backend
            const response = await fetch("https://marto-tc7o.onrender.com/api/orders", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
    body: JSON.stringify({
    customer_name: customerName,
    items: orderItems,
    coupon_code: document.getElementById("couponCode")?.value.trim().toUpperCase() || ""
    })
            });

            const result = await response.json();

            if (!response.ok) {
                throw new Error(result.error || "Order could not be placed.");
            }

            // Show success only after the backend saves the order
            const checkoutForm = document.getElementById("checkoutForm");
            const checkoutCard = checkoutForm.querySelector(".checkout-card");
            const orderSuccess = document.getElementById("orderSuccess");

            checkoutCard.style.display = "none";
            orderSuccess.style.display = "block";

            localStorage.setItem("martoCart", JSON.stringify([]));

            setTimeout(function() {
                window.location.href = "my-orders.html";
            }, 3000);

        } catch (error) {
            alert(error.message);
        } finally {
            placeOrderButton.disabled = false;
            placeOrderButton.textContent = "Place Order 💚";
        }
    });
}

// MARTO CATEGORY SEARCH

const categorySearch = document.getElementById("categorySearch");
const categorySearchBtn = document.getElementById("categorySearchBtn");

function filterCategories() {
    const searchText = categorySearch.value.trim().toLowerCase();
    const categoryCards = document.querySelectorAll(".category-card");

    categoryCards.forEach(card => {
        const categoryName = card.textContent.toLowerCase();

        card.style.display = categoryName.includes(searchText)
            ? ""
            : "none";
    });
}

if (categorySearch) {
    categorySearch.addEventListener("input", filterCategories);
}

if (categorySearchBtn) {
    categorySearchBtn.addEventListener("click", filterCategories);
}

// MARTO LOGOUT FUNCTION
async function logoutUser() {

    const token = localStorage.getItem("martoToken");

    try {
        if (token) {
            await fetch("https://marto-tc7o.onrender.com/api/logout", {
                method: "POST",
                headers: {
                    "Authorization": "Bearer " + token
                }
            });
        }
    } catch (error) {
        console.error("Logout request failed:", error);
    }

    // Clear login information
    localStorage.removeItem("martoUser");
    localStorage.removeItem("martoToken");

    // Return to homepage
    window.location.href = "index.html";
}

// MARTO LOGIN / LOGOUT NAVIGATION

const authNavBtn = document.getElementById("authNavBtn");

if (authNavBtn) {

    const user = JSON.parse(localStorage.getItem("martoUser") || "null");
    const token = localStorage.getItem("martoToken");

    if (user && token && ["customer", "admin"].includes(user.role)) {

        authNavBtn.textContent = "Logout";
        authNavBtn.href = "#";

        authNavBtn.addEventListener("click", function(event) {
            event.preventDefault();
            logoutUser();
        });

    } else {

        authNavBtn.textContent = "Login";
        authNavBtn.href = "login.html";

    }
}
