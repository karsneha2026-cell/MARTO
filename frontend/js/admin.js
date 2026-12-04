// MARTO ADMIN DASHBOARD
// GET SECURE ADMIN AUTHORIZATION
function getAdminHeaders() {
    const user = JSON.parse(localStorage.getItem("martoUser") || "null");
    const token = localStorage.getItem("martoToken");

    if (!user || user.role !== "admin" || !token) {
        alert("Admin login required! Please login again.");
        window.location.href = "login.html";
        return null;
    }

    return {
        "Content-Type": "application/json",
        "Authorization": `Bearer ${token}`
    };
}
// SECURE ADMIN API REQUEST
async function adminFetch(url, options = {}) {
    const authHeaders = getAdminHeaders();

    if (!authHeaders) {
        throw new Error("Admin login required!");
    }

    return fetch(url, {
        ...options,
        headers: {
            ...authHeaders,
            ...(options.headers || {}),
            "Authorization": authHeaders.Authorization
        }
    });
}
function showAdminSection(section) {
    const adminContent = document.getElementById("adminContent");
    // PRODUCT MANAGEMENT
    if (section === "products") {
        adminContent.innerHTML = `
            <h2>📦 Product Management</h2>
            <p>Add and manage your supermarket products.</p>

            <div class="product-form">
                <input
                    type="text"
                    id="productName"
                    placeholder="Enter product name"
                >

                <select id="productCategory">
                    <option value="">Select Category</option>
                </select>

                <input
                    type="number"
                    id="productPrice"
                    placeholder="Enter price (₹)"
                    min="0"
                >

                <input
                    type="number"
                    id="productStock"
                    placeholder="Enter stock quantity"
                    min="0"
                >

                <select id="productImage">
    <option value="">🖼️ Select Product Image</option>
</select>

                <button onclick="addProduct()">
                    + Add Product
                </button>
            </div>

            <div id="productList">
                Loading products...
            </div>
        `;
loadProductCategories();
loadProductImageOptions();
loadProducts();
        return;
    }

    if (section === "categories") {
         adminContent.innerHTML = `
            <h2>🥬 Category Management</h2>
            <p>Add and manage your supermarket categories.</p>

            <div class="category-form">
                <input
                    type="text"
                    id="categoryName"
                    placeholder="Enter category name"
                >
                <button onclick="addCategory()">
                    + Add Category
                </button>
            </div>

            <div id="categoryList">
                Loading categories...
            </div>
        `;
        loadCategories();
        return;
    }
    // ORDER MANAGEMENT
if (section === "orders") {
    adminContent.innerHTML = `
        <h2>🛒 Order Management</h2>
        <p>View and manage customer orders.</p>

        <div id="orderList">
            Loading orders...
        </div>
    `;

    loadOrders();
    return;
}
   // STOCK MANAGEMENT
if (section === "stock") {
    adminContent.innerHTML = `
        <h2>📊 Stock Management</h2>
        <p>Monitor product quantities and availability.</p>

        <div id="stockList">
            Loading stock details...
        </div>
    `;

    loadStock();
    return;
}
     // USER MANAGEMENT
if (section === "users") {
    adminContent.innerHTML = `
        <h2>👥 User Management</h2>
        <p>View registered MARTO customers.</p>

        <div id="userList">
            Loading customers...
        </div>
    `;

    loadUsers();
    return;
}
    const sections = {
        products: {
            title: "📦 Product Management",
            message: "Add, edit and manage supermarket products."
        },
        orders: {
            title: "🛒 Order Management",
            message: "View and manage customer orders."
        },
        users: {
            title: "👥 User Management",
            message: "View and manage registered customers."
        },
        stock: {
            title: "📊 Stock Management",
            message: "Monitor product quantities and availability."
        }
    };

    const selectedSection = sections[section];

    if (selectedSection) {
        adminContent.innerHTML = `
            <h2>${selectedSection.title}</h2>
            <p>${selectedSection.message}</p>
        `;
    }
}
 
// LOAD LIVE ADMIN DASHBOARD STATISTICS

async function loadAdminStats() {
    try {
        const response = await adminFetch("https://marto-tc7o.onrender.com/api/admin/stats");

        if (!response.ok) {
            throw new Error("Unable to load dashboard statistics");
        }

        const stats = await response.json();

        document.getElementById("totalProducts").textContent =
            stats.total_products;

        document.getElementById("totalOrders").textContent =
            stats.total_orders;

        document.getElementById("totalCustomers").textContent =
            stats.total_customers;

        document.getElementById("totalSales").textContent =
            "₹" + Number(stats.total_revenue).toLocaleString("en-IN");

    } catch (error) {
        console.error("Dashboard Error:", error);
    }
}

// Load statistics when dashboard opens
loadAdminStats();
loadProducts();
// LOAD CATEGORIES FROM DATABASE

async function loadCategories() {
    const categoryList = document.getElementById("categoryList");

    try {
        const response = await fetch(
            "https://marto-tc7o.onrender.com/api/categories"
        );

        const categories = await response.json();

        if (categories.length === 0) {
            categoryList.innerHTML = "<p>No categories added yet.</p>";
            return;
        }

        categoryList.innerHTML = categories.map(category => `
    <div class="category-item">
        <span>${category.name}</span>

        <div>
            <button onclick="editCategory(${category.id}, '${category.name.replace(/'/g, "\\'")}')">
                ✏️ Edit
            </button>

            <button onclick="deleteCategory(${category.id})">
                🗑️ Delete
            </button>
        </div>
    </div>
`).join("");

    } catch (error) {
        categoryList.innerHTML = "<p>Unable to load categories.</p>";
        console.error("Category Error:", error);
    }
}
// ADD NEW CATEGORY

async function addCategory() {
    const categoryInput = document.getElementById("categoryName");
    const name = categoryInput.value.trim();

    if (!name) {
        alert("Please enter a category name!");
        return;
    }

    try {
        const response = await adminFetch("https://marto-tc7o.onrender.com/api/categories", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({ name: name })
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Category added successfully! 💚");
            categoryInput.value = "";
            loadCategories();
        } else {
            alert(result.error);
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
        console.error(error);
    }
}
// EDIT CATEGORY

async function editCategory(id, oldName) {
    const newName = prompt("Enter new category name:", oldName);

    if (newName === null) {
        return;
    }

    if (!newName.trim()) {
        alert("Category name cannot be empty!");
        return;
    }

    try {
        const response = await fetch(
            `https://marto-tc7o.onrender.com/api/categories/${id}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: newName.trim()
                })
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Category updated successfully! 💚");
            loadCategories();
        } else {
            alert(result.error);
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
        console.error(error);
    }
}
// DELETE CATEGORY

async function deleteCategory(id) {
    const confirmDelete = confirm(
        "Are you sure you want to delete this category?"
    );

    if (!confirmDelete) {
        return;
    }

    try {
        const response = await adminFetch(
            `https://marto-tc7o.onrender.com/api/categories/${id}`,
            {
                method: "DELETE"
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Category deleted successfully! 💚");
            loadCategories();
        } else {
            alert(result.error);
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
        console.error(error);
    }
}

// LOAD CATEGORIES INTO PRODUCT FORM

async function loadProductCategories() {
    const categorySelect = document.getElementById("productCategory");

    try {
        const response = await fetch(
            "https://marto-tc7o.onrender.com/api/categories"
        );

        if (!response.ok) {
            throw new Error("Unable to load categories");
        }

        const categories = await response.json();

        categorySelect.innerHTML =
            '<option value="">Select Category</option>';

        categories.forEach(category => {
            const option = document.createElement("option");
            option.value = category.name;
            option.textContent = category.name;
            categorySelect.appendChild(option);
        });

    } catch (error) {
        console.error("Category Loading Error:", error);
        categorySelect.innerHTML =
            '<option value="">Unable to load categories</option>';
    }
}

// ADD NEW PRODUCT TO DATABASE

async function addProduct() {
    const name = document.getElementById("productName").value.trim();
    const category = document.getElementById("productCategory").value;
    const price = document.getElementById("productPrice").value;
    const stock = document.getElementById("productStock").value;
    const image = document.getElementById("productImage").value.trim();

    if (!name || !category || price === "" || stock === "" || !image) {
    alert("Please fill in all fields and select a product image!");
    return;
}

    if (Number(price) < 0 || Number(stock) < 0) {
        alert("Price and stock cannot be negative!");
        return;
    }

    try {
        const response = await adminFetch(
            "https://marto-tc7o.onrender.com/api/products",
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: name,
                    category: category,
                    price: price,
                    stock: stock,
                    image: image
                })
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Product added successfully! 💚");

            document.getElementById("productName").value = "";
            document.getElementById("productCategory").value = "";
            document.getElementById("productPrice").value = "";
            document.getElementById("productStock").value = "";
            document.getElementById("productImage").value = "";

            loadAdminStats();
            loadProducts();
        } else {
            alert(result.error || "Unable to add product.");
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
        console.error("Product Error:", error);
    }
}

// LOAD PRODUCTS FROM DATABASE

async function loadProducts() {
    const productList = document.getElementById("productList");

    try {
        const response = await fetch(
            "https://marto-tc7o.onrender.com/api/products"
        );

        if (!response.ok) {
            throw new Error("Unable to load products");
        }

        const products = await response.json();

        if (products.length === 0) {
            productList.innerHTML = "<p>No products added yet.</p>";
            return;
        }

    productList.innerHTML = products.map(product => `
    <div class="category-item">

        <img
            src="${product.image || ''}"
            alt="${product.name}"
            style="width:80px; height:80px; object-fit:cover; border-radius:10px;"
        >

        <span>
            <strong>${product.name}</strong><br>
            Category: ${product.category}<br>
            Price: ₹${product.price}<br>
            Stock: ${product.stock}
        </span>

        <div>
            <button onclick="editProduct(${product.id})">
                ✏️ Edit
            </button>

            <button onclick="deleteProduct(${product.id})">
                🗑️ Delete
            </button>
        </div>

    </div>
`).join("");   
    } catch (error) {
        productList.innerHTML = "<p>Unable to load products.</p>";
        console.error("Product Loading Error:", error);
    }
}

// EDIT EXISTING PRODUCT

async function editProduct(id) {
    try {
        const response = await adminFetch(
            `https://marto-tc7o.onrender.com/api/products/${id}`
        );

        if (!response.ok) {
            throw new Error("Unable to find product");
        }

        const product = await response.json();

        const name = prompt("Product name:", product.name);
        if (name === null) return;

        const category = prompt("Category:", product.category);
        if (category === null) return;

        const price = prompt("Price:", product.price);
        if (price === null) return;

        const stock = prompt("Stock:", product.stock);
        if (stock === null) return;

        const image = prompt("Image URL:", product.image || "");
        if (image === null) return;

        if (!name.trim() || !category.trim() ||
            price.trim() === "" || stock.trim() === "") {
            alert("Please fill in all required fields!");
            return;
        }

        const updateResponse = await adminFetch(
            `https://marto-tc7o.onrender.com/api/products/${id}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: name.trim(),
                    category: category.trim(),
                    price: price,
                    stock: stock,
                    image: image.trim()
                })
            }
        );

        const result = await updateResponse.json();

        if (updateResponse.ok) {
            alert("Product updated successfully! 💚");
            loadProducts();
            loadAdminStats();
        } else {
            alert(result.error || "Unable to update product.");
        }

    } catch (error) {
        alert("Unable to update product!");
        console.error(error);
    }
}

// DELETE PRODUCT FROM DATABASE

async function deleteProduct(id) {
    const confirmDelete = confirm(
        "Are you sure you want to delete this product?"
    );

    if (!confirmDelete) {
        return;
    }

    try {
        const response = await adminFetch(
            `https://marto-tc7o.onrender.com/api/products/${id}`,
            {
                method: "DELETE"
            }
        );

        const result = await response.json();

        if (response.ok) {
            alert("Product deleted successfully! 💚");
            loadProducts();
            loadAdminStats();
        } else {
            alert(result.error || "Unable to delete product.");
        }

    } catch (error) {
        alert("Unable to connect to MARTO server!");
        console.error("Delete Product Error:", error);
    }
}
// LOAD CUSTOMER ORDERS FROM DATABASE

async function loadOrders() {
    const orderList = document.getElementById("orderList");

    try {
        const response = await adminFetch(
            "https://marto-tc7o.onrender.com/api/orders"
        );

        if (!response.ok) {
            throw new Error("Unable to load orders");
        }

        const orders = await response.json();

        if (orders.length === 0) {
            orderList.innerHTML = "<p>No customer orders found yet.</p>";
            return;
        }

       orderList.innerHTML = orders.map(order => `
    <div class="order-card">
        <h3>🛒 Order #${order.id}</h3>

        <p><strong>Customer:</strong> ${order.customer_name}</p>

        <p><strong>Order Date:</strong> ${order.created_at}</p>

        <p class="order-total">
            Total: ₹${Number(order.total_price).toFixed(2)}
        </p>
        <button class="view-details-btn" onclick="viewOrderDetails(${order.id})">
    View Details 
</button>
    </div>
`).join("");

    } catch (error) {
        orderList.innerHTML = "<p>Unable to load orders.</p>";
        console.error("Order Loading Error:", error);
    }
}
// VIEW INDIVIDUAL ORDER DETAILS

async function viewOrderDetails(orderId) {
    try {
        const response = await adminFetch(
            `https://marto-tc7o.onrender.com/api/orders/${orderId}`
        );

        if (!response.ok) {
            throw new Error("Unable to load order details");
        }

        const data = await response.json();

        const order = data.order;
        const items = data.items;

        let details = `ORDER #${order.id}\n`;
        details += `Customer: ${order.customer_name}\n\n`;
        details += "PURCHASED PRODUCTS:\n\n";

        items.forEach(item => {
            details += `Product: ${item.product_name}\n`;
            details += `Quantity: ${item.quantity}\n`;
            details += `Price: ₹${item.price}\n\n`;
        });

        details += `Total Amount: ₹${order.total_price}`;

        alert(details);

    } catch (error) {
        alert("Unable to load order details!");
        console.error("Order Details Error:", error);
    }
}
// LOAD REGISTERED CUSTOMERS FROM DATABASE

async function loadUsers() {
    const userList = document.getElementById("userList");

    try {
        const response = await adminFetch(
            "https://marto-tc7o.onrender.com/api/users"
        );

        if (!response.ok) {
            throw new Error("Unable to load customers");
        }

        const users = await response.json();

        if (users.length === 0) {
            userList.innerHTML = "<p>No registered customers found yet.</p>";
            return;
        }

        userList.innerHTML = users.map(user => `
            <div class="user-card">
                <h3>👤 ${user.name}</h3>
                <p><strong>Customer ID:</strong> ${user.id}</p>
                <p><strong>Email:</strong> ${user.email}</p>
            </div>
        `).join("");

    } catch (error) {
        userList.innerHTML = "<p>Unable to load customers.</p>";
        console.error("User Loading Error:", error);
    }
}
// LOAD PRODUCT STOCK FROM DATABASE

async function loadStock() {
    const stockList = document.getElementById("stockList");

    try {
        const response = await fetch(
            "https://marto-tc7o.onrender.com/api/products"
        );

        if (!response.ok) {
            throw new Error("Unable to load stock");
        }

        const products = await response.json();

        if (products.length === 0) {
            stockList.innerHTML = "<p>No products available.</p>";
            return;
        }

        stockList.innerHTML = products.map(product => `
            <div class="stock-card">
                <h3>${product.name}</h3>
                <p><strong>Category:</strong> ${product.category}</p>
                <p><strong>Available Stock:</strong> ${product.stock}</p>
                <p>
                    <strong>Status:</strong>
                    ${product.stock === 0
                        ? "Out of Stock"
                        : product.stock <= 5
                            ? "Low Stock"
                            : "In Stock"}
                </p>
                <button onclick="updateProductStock(${product.id})">
    ✏️ Update Stock
</button>
            </div>
        `).join("");

    } catch (error) {
        stockList.innerHTML = "<p>Unable to load stock details.</p>";
        console.error("Stock Loading Error:", error);
    }
}
// UPDATE PRODUCT STOCK QUANTITY

async function updateProductStock(id) {
    try {
        const response = await fetch(
            `https://marto-tc7o.onrender.com/api/products/${id}`
        );

        if (!response.ok) {
            throw new Error("Unable to find product");
        }

        const product = await response.json();

        const newStock = prompt(
            `Enter new stock quantity for ${product.name}:`,
            product.stock
        );

        if (newStock === null) return;

        if (
            newStock.trim() === "" ||
            !Number.isInteger(Number(newStock)) ||
            Number(newStock) < 0
        ) {
            alert("Please enter a valid non-negative whole number!");
            return;
        }

        const updateResponse = await adminFetch(
            `https://marto-tc7o.onrender.com/api/products/${id}`,
            {
                method: "PUT",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    name: product.name,
                    category: product.category,
                    price: product.price,
                    stock: Number(newStock),
                    image: product.image || ""
                })
            }
        );

        const result = await updateResponse.json();

        if (updateResponse.ok) {
            alert("Stock updated successfully! 💚");
            loadStock();
            loadProducts();
        } else {
            alert(result.error || "Unable to update stock.");
        }

    } catch (error) {
        alert("Unable to update stock!");
        console.error("Stock Update Error:", error);
    }
}
// LOAD PRODUCT IMAGE OPTIONS

async function loadProductImageOptions() {
    const select = document.getElementById("productImage");

    if (!select) return;

    try {
        const response = await fetch("products.html");
        const html = await response.text();

        const parser = new DOMParser();
        const page = parser.parseFromString(html, "text/html");

        const cards = page.querySelectorAll(".product-card");

        const categoryEmojis = {
            vegetables: "🥬",
            fruits: "🍓",
            fruit: "🍓",
            dairy: "🥛",
            bakery: "🍞",
            beverages: "🥤",
            essentials: "🛒"
        };

        select.innerHTML =
            '<option value="">🖼️ Select Product Image</option>';

        cards.forEach(card => {
            const image = card.querySelector("img");
            const name = card.querySelector("h3");
            const category = card.dataset.category;

            if (!image || !name || !category) return;

            const option = document.createElement("option");

            option.value = image.getAttribute("src");
            option.textContent =
                `${categoryEmojis[category] || "🛍️"} ${name.textContent.trim()}`;

            select.appendChild(option);
        });

    } catch (error) {
        console.error("Product Image Options Error:", error);
    }
}
           