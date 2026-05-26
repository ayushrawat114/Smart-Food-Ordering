// FoodHub — Main JavaScript

// ─── Add to cart ───────────────────────────────────────
function addToCart(foodId) {
    fetch(`/add_to_cart/${foodId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) {
            updateCartBadge(data.cart_count);
            showToast('✓ Added to cart!', 'success');
        }
    })
    .catch(() => showToast('Failed to add item', 'error'));
}

// ─── Update quantity ────────────────────────────────────
function updateQuantity(foodId, newQty) {
    if (newQty < 1) { removeFromCart(foodId); return; }

    fetch(`/update_cart/${foodId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ quantity: newQty })
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) { updateCartBadge(data.cart_count); location.reload(); }
    })
    .catch(() => showToast('Failed to update quantity', 'error'));
}

// ─── Remove from cart ───────────────────────────────────
function removeFromCart(foodId) {
    if (!confirm('Remove this item from cart?')) return;

    fetch(`/remove_from_cart/${foodId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' }
    })
    .then(r => r.json())
    .then(data => { if (data.success) location.reload(); })
    .catch(() => showToast('Failed to remove item', 'error'));
}

// ─── Cart badge ─────────────────────────────────────────
function updateCartBadge(count) {
    const badge = document.querySelector('.cart-badge');
    if (!badge) return;
    badge.textContent = count;
    badge.style.display = count > 0 ? 'flex' : 'none';
}

// ─── Toast notifications ────────────────────────────────
function showToast(message, type = 'success') {
    const existing = document.querySelectorAll('.toast');
    existing.forEach(t => t.remove());

    const toast = document.createElement('div');
    toast.className = `toast toast-${type}`;
    toast.innerHTML = `<span style="font-size:16px">${type === 'success' ? '✓' : '✕'}</span> ${message}`;
    document.body.appendChild(toast);

    setTimeout(() => {
        toast.style.animation = 'toastOut .3s ease forwards';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

// ─── Search ─────────────────────────────────────────────
function searchMenu() {
    const q = document.getElementById('searchInput')?.value || '';
    const cat = new URLSearchParams(window.location.search).get('category') || '';
    window.location.href = `/menu?search=${encodeURIComponent(q)}&category=${encodeURIComponent(cat)}`;
}

function filterByCategory(cat) {
    const q = new URLSearchParams(window.location.search).get('search') || '';
    window.location.href = `/menu?category=${encodeURIComponent(cat)}&search=${encodeURIComponent(q)}`;
}

// ─── Admin: update order status ─────────────────────────
function updateOrderStatus(orderId) {
    const select = document.getElementById(`status-${orderId}`);
    const status = select.value;

    fetch(`/admin/update_order_status/${orderId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body: `status=${encodeURIComponent(status)}`
    })
    .then(r => r.json())
    .then(data => {
        if (data.success) showToast('Order status updated', 'success');
        else showToast('Failed to update status', 'error');
    })
    .catch(() => showToast('Network error', 'error'));
}

// ─── Admin: delete food ─────────────────────────────────
function deleteFoodItem(foodId) {
    if (!confirm('Delete this item? This cannot be undone.')) return;

    fetch(`/admin/delete_food/${foodId}`, { method: 'POST' })
    .then(() => location.reload())
    .catch(() => showToast('Failed to delete', 'error'));
}

// ─── Admin: edit food ───────────────────────────────────
function editFoodItem(foodId) {
    const row = document.getElementById(`food-${foodId}`);
    const modal = document.getElementById('editModal');
    if (!modal || !row) return;

    document.getElementById('edit_food_id').value = foodId;
    document.getElementById('edit_name').value = row.dataset.name;
    document.getElementById('edit_description').value = row.dataset.description;
    document.getElementById('edit_price').value = row.dataset.price;
    document.getElementById('edit_category').value = row.dataset.category;
    document.getElementById('edit_image_url').value = row.dataset.imageUrl || '';
    document.getElementById('edit_is_featured').checked = row.dataset.featured === '1';

    modal.style.display = 'block';
}

function closeModal(id) {
    const m = document.getElementById(id);
    if (m) m.style.display = 'none';
}

// Close modal on overlay click
document.addEventListener('click', function(e) {
    if (e.target.classList.contains('modal-overlay')) {
        e.target.style.display = 'none';
    }
});

// ─── Mobile nav toggle ──────────────────────────────────
function toggleNav() {
    document.querySelector('.nav-links')?.classList.toggle('open');
}

// ─── Price formatting (INR) ─────────────────────────────
function formatPrice(price) {
    return `₹${parseFloat(price).toFixed(0)}`;
}

// ─── File input preview ─────────────────────────────────
function handleFileSelect(inputId, previewId) {
    const input = document.getElementById(inputId);
    const preview = document.getElementById(previewId);
    if (!input || !preview) return;

    input.addEventListener('change', function() {
        const file = this.files[0];
        if (file) {
            const reader = new FileReader();
            reader.onload = e => {
                preview.src = e.target.result;
                preview.style.display = 'block';
            };
            reader.readAsDataURL(file);
        }
    });
}

// ─── DOM Ready ──────────────────────────────────────────
document.addEventListener('DOMContentLoaded', function() {
    // Auto-hide flash alerts
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.transition = 'opacity .4s, transform .4s';
            alert.style.opacity = '0';
            alert.style.transform = 'translateY(-8px)';
            setTimeout(() => alert.remove(), 400);
        }, 5000);
    });

    // Search on Enter
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('keypress', e => {
            if (e.key === 'Enter') searchMenu();
        });
    }

    // Smooth scroll
    document.querySelectorAll('a[href^="#"]').forEach(a => {
        a.addEventListener('click', e => {
            const target = document.querySelector(a.getAttribute('href'));
            if (target) {
                e.preventDefault();
                target.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        });
    });

    // Edit form action routing
    const editForm = document.getElementById('editForm');
    if (editForm) {
        editForm.addEventListener('submit', function() {
            const foodId = document.getElementById('edit_food_id').value;
            this.action = `/admin/update_food/${foodId}`;
        });
    }

    // File input previews
    handleFileSelect('image_file', 'image_preview');
    handleFileSelect('edit_image_file', 'edit_image_preview');
});
