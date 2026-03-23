import json

import requests
from django.shortcuts import render, redirect
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

BOOK_SERVICE_URL = "http://book-service:8000"
CART_SERVICE_URL = "http://cart-service:8000"
CUSTOMER_SERVICE_URL = "http://customer-service:8000"
CATALOG_SERVICE_URL = "http://catalog-service:8000"
ORDER_SERVICE_URL = "http://order-service:8000"
PAY_SERVICE_URL = "http://pay-service:8000"
SHIP_SERVICE_URL = "http://ship-service:8000"
STAFF_SERVICE_URL = "http://staff-service:8000"
MANAGER_SERVICE_URL = "http://manager-service:8000"
COMMENT_RATE_SERVICE_URL = "http://comment-rate-service:8000"
RECOMMENDER_SERVICE_URL = "http://recommender-ai-service:8000"
CLOTHES_SERVICE_URL = "http://clothes-service:8000"


# ─────────────────────────────────────────────
#  Helpers
# ─────────────────────────────────────────────

def _current_customer(request):
    """Return (id, name) tuple from session or (None, None)."""
    return (
        request.session.get("customer_id"),
        request.session.get("customer_name"),
    )


def _require_login(request):
    """Return True if already logged in, else False (caller should redirect)."""
    return bool(request.session.get("customer_id"))


def _get_or_create_cart_id(customer_id: int) -> int | None:
    """Return cart id for customer, creating one if needed.

    POST /carts/ now does get_or_create so a single call is enough.
    """
    try:
        rc = requests.post(
            f"{CART_SERVICE_URL}/carts/",
            json={"customer_id": customer_id},
            timeout=5,
        )
        if rc.status_code in (200, 201):
            return rc.json().get("id")
    except Exception:
        pass
    return None


def _cart_item_count(customer_id: int) -> int:
    """Return total quantity of items in customer's cart."""
    if not customer_id:
        return 0
    try:
        r = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=3)
        if r.status_code == 200:
            return sum(item.get("quantity", 1) for item in r.json())
    except Exception:
        pass
    return 0


def _base_ctx(request) -> dict:
    """Build context dict shared by all pages."""
    customer_id, customer_name = _current_customer(request)
    return {
        "customer_id": customer_id,
        "customer_name": customer_name,
        "cart_count": _cart_item_count(customer_id),
        "is_admin": bool(request.session.get("is_admin")),
    }


def _require_admin(request):
    """Return True if admin (manager) session is active and verified."""
    token = request.session.get("admin_token")
    if not token:
        return False
    # Verify token against manager-service
    try:
        r = requests.get(
            f"{MANAGER_SERVICE_URL}/managers/verify/",
            headers={"X-Manager-Token": token},
            timeout=5,
        )
        if r.status_code == 200 and r.json().get("valid"):
            return True
    except Exception:
        pass
    # Token invalid/expired — clear session
    request.session.pop("is_admin", None)
    request.session.pop("admin_token", None)
    request.session.pop("admin_name", None)
    return False


def _require_staff(request):
    """Return True if staff session is active and verified."""
    token = request.session.get("staff_token")
    if not token:
        return False
    try:
        r = requests.get(
            f"{STAFF_SERVICE_URL}/staff/verify/",
            headers={"X-Staff-Token": token},
            timeout=5,
        )
        if r.status_code == 200 and r.json().get("valid"):
            return True
    except Exception:
        pass
    request.session.pop("is_staff", None)
    request.session.pop("staff_token", None)
    request.session.pop("staff_name", None)
    request.session.pop("staff_role", None)
    return False


def _safe_service_call(method, url, **kwargs):
    """Make an HTTP call to a service with timeout and error handling.

    Returns (response_json_or_None, status_code_or_0, error_string_or_None).
    """
    kwargs.setdefault("timeout", 5)
    try:
        r = getattr(requests, method)(url, **kwargs)
        try:
            data = r.json()
        except Exception:
            data = None
        return data, r.status_code, None
    except requests.Timeout:
        return None, 0, "Service timeout"
    except requests.ConnectionError:
        return None, 0, "Service unavailable"
    except Exception as e:
        return None, 0, str(e)


# ─────────────────────────────────────────────
#  Public pages
# ─────────────────────────────────────────────

def home(request):
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/", timeout=5)
        r.raise_for_status()
        books = r.json()
    except Exception:
        books = []

    # Get clothing items
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/", timeout=5)
        r.raise_for_status()
        clothes = r.json()
    except Exception:
        clothes = []

    # Try to get trending books from recommender
    trending_ids = []
    try:
        r = requests.get(f"{RECOMMENDER_SERVICE_URL}/recommend/trending/", timeout=3)
        if r.status_code == 200:
            trending_ids = r.json().get("trending_book_ids", [])
    except Exception:
        pass

    # Personal recommendations if logged in
    personal_ids = []
    customer_id = request.session.get("customer_id")
    if customer_id:
        try:
            r = requests.get(
                f"{RECOMMENDER_SERVICE_URL}/recommend/{customer_id}/",
                timeout=3,
            )
            if r.status_code == 200:
                personal_ids = r.json().get("book_ids", [])
        except Exception:
            pass

        # Record view event for recommender (fire-and-forget)
        # (home page doesn't have a specific book, so skip)

    # Build lookup for quick access
    books_by_id = {b["id"]: b for b in books}
    trending_books = [books_by_id[bid] for bid in trending_ids if bid in books_by_id]
    personal_books = [books_by_id[bid] for bid in personal_ids if bid in books_by_id]

    ctx = _base_ctx(request)
    ctx["books"] = books
    ctx["trending_books"] = trending_books[:8]
    ctx["personal_books"] = personal_books[:8]
    ctx["clothes"] = clothes[:8]
    return render(request, "app/home.html.j2", ctx)


def book_list(request):
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/", timeout=5)
        r.raise_for_status()
        books = r.json()
    except Exception:
        books = []

    # Enrich with catalog data (categories)
    try:
        r = requests.get(f"{CATALOG_SERVICE_URL}/catalog/books/", timeout=3)
        if r.status_code == 200:
            catalog_by_book = {c["book_id"]: c for c in r.json()}
            for book in books:
                cat = catalog_by_book.get(book["id"])
                if cat:
                    book["category_name"] = cat.get("category_name", "")
                    book["description"] = cat.get("description", "")
    except Exception:
        pass

    # Get categories for filter sidebar
    categories = []
    try:
        r = requests.get(f"{CATALOG_SERVICE_URL}/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["books"] = books
    ctx["books_json"] = json.dumps(books)
    ctx["categories"] = categories
    return render(request, "app/books.html.j2", ctx)


def book_detail(request, book_id):
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        r.raise_for_status()
        book = r.json()
    except Exception:
        book = None

    # Enrich with catalog info
    catalog = None
    if book:
        try:
            r = requests.get(
                f"{CATALOG_SERVICE_URL}/catalog/books/{book_id}/", timeout=3
            )
            if r.status_code == 200:
                catalog = r.json()
        except Exception:
            pass

    # Get reviews
    reviews = []
    rating_summary = None
    try:
        r = requests.get(
            f"{COMMENT_RATE_SERVICE_URL}/reviews/books/{book_id}/", timeout=3
        )
        if r.status_code == 200:
            reviews = r.json()
    except Exception:
        pass

    try:
        r = requests.get(
            f"{COMMENT_RATE_SERVICE_URL}/ratings/{book_id}/", timeout=3
        )
        if r.status_code == 200:
            rating_summary = r.json()
    except Exception:
        pass

    # Similar books
    similar_books = []
    try:
        r = requests.get(
            f"{RECOMMENDER_SERVICE_URL}/recommend/similar/{book_id}/", timeout=3
        )
        if r.status_code == 200:
            similar_ids = r.json().get("similar_ids", [])
            for sid in similar_ids[:6]:
                try:
                    br = requests.get(f"{BOOK_SERVICE_URL}/books/{sid}/", timeout=2)
                    if br.status_code == 200:
                        similar_books.append(br.json())
                except Exception:
                    pass
    except Exception:
        pass

    # Record view event for recommender
    customer_id = request.session.get("customer_id")
    if customer_id and book:
        try:
            requests.post(
                f"{RECOMMENDER_SERVICE_URL}/events/",
                json={
                    "customer_id": customer_id,
                    "book_id": book_id,
                    "event_type": "view",
                },
                timeout=2,
            )
        except Exception:
            pass

    # Check if customer can review (has a delivered order with this book)
    can_review = False
    if customer_id:
        try:
            r = requests.get(
                f"{ORDER_SERVICE_URL}/orders/customer/{customer_id}/", timeout=3
            )
            if r.status_code == 200:
                for order in r.json():
                    if order.get("status") == "delivered":
                        for item in order.get("items", []):
                            if item.get("book_id") == book_id:
                                can_review = True
                                break
                    if can_review:
                        break
        except Exception:
            pass

    ctx = _base_ctx(request)
    ctx["book"] = book
    ctx["catalog"] = catalog
    ctx["reviews"] = reviews
    ctx["rating_summary"] = rating_summary
    ctx["similar_books"] = similar_books
    ctx["can_review"] = can_review
    return render(request, "app/book_detail.html.j2", ctx)


def view_cart(request, customer_id):
    if not _require_login(request):
        return redirect("login")

    # Only allow viewing your own cart
    session_cid = request.session.get("customer_id")
    if session_cid != customer_id:
        return redirect("cart", customer_id=session_cid)

    try:
        r = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
        r.raise_for_status()
        items = r.json()
    except Exception:
        items = []

    # Enrich items with book info
    enriched = []
    total = 0
    for item in items:
        book = {}
        try:
            br = requests.get(
                f"{BOOK_SERVICE_URL}/books/{item['book_id']}/", timeout=5
            )
            if br.status_code == 200:
                book = br.json()
        except Exception:
            pass
        subtotal = float(book.get("price", 0)) * item.get("quantity", 1)
        total += subtotal
        enriched.append({**item, "book": book, "subtotal": subtotal})
        # cover_url intentionally omitted — resolved client-side via JS

    ctx = _base_ctx(request)
    ctx.update({
        "items": enriched,
        "total": total,
        "customer_id": customer_id,
    })
    return render(request, "app/cart.html.j2", ctx)


# ─────────────────────────────────────────────
#  Auth (Customer)
# ─────────────────────────────────────────────

def register(request):
    if _require_login(request):
        return redirect("home")

    if request.method == "POST":
        name     = request.POST.get("name", "").strip()
        email    = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        confirm  = request.POST.get("confirm_password", "")

        errors = {}
        if not name:
            errors["name"] = "Vui lòng nhập họ tên."
        if not email:
            errors["email"] = "Vui lòng nhập email."
        if len(password) < 6:
            errors["password"] = "Mật khẩu phải có ít nhất 6 ký tự."
        if password != confirm:
            errors["confirm_password"] = "Mật khẩu xác nhận không khớp."

        if errors:
            return render(request, "app/register.html.j2", {
                "errors": errors,
                "values": {"name": name, "email": email},
                **_base_ctx(request),
            })

        try:
            r = requests.post(f"{CUSTOMER_SERVICE_URL}/customers/", json={
                "name": name,
                "email": email,
                "password": password,
            }, timeout=5)

            if r.status_code == 201:
                data = r.json()
                request.session["customer_id"]   = data["id"]
                request.session["customer_name"] = data["name"]
                messages.success(request, f"Chào mừng {data['name']}! Tài khoản đã được tạo.")
                return redirect("home")

            err_data = r.json()
            if "email" in err_data:
                errors["email"] = "Email này đã được sử dụng."
            else:
                errors["general"] = "Đăng ký thất bại. Vui lòng thử lại."

        except Exception:
            errors["general"] = "Không thể kết nối tới máy chủ. Vui lòng thử lại sau."

        return render(request, "app/register.html.j2", {
            "errors": errors,
            "values": {"name": name, "email": email},
            **_base_ctx(request),
        })

    return render(request, "app/register.html.j2", {
        "errors": {},
        "values": {},
        **_base_ctx(request),
    })


def login(request):
    if _require_login(request):
        return redirect("home")

    if request.method == "POST":
        email    = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")

        errors = {}
        if not email:
            errors["email"] = "Vui lòng nhập email."
        if not password:
            errors["password"] = "Vui lòng nhập mật khẩu."

        if not errors:
            try:
                r = requests.post(f"{CUSTOMER_SERVICE_URL}/customers/login/", json={
                    "email": email,
                    "password": password,
                }, timeout=5)

                if r.status_code == 200:
                    data = r.json()
                    request.session["customer_id"]   = data["id"]
                    request.session["customer_name"] = data["name"]
                    next_url = request.GET.get("next", "")
                    return redirect(next_url if next_url else "home")

                errors["general"] = r.json().get("error", "Email hoặc mật khẩu không đúng.")

            except Exception:
                errors["general"] = "Không thể kết nối tới máy chủ. Vui lòng thử lại sau."

        return render(request, "app/login.html.j2", {
            "errors": errors,
            "values": {"email": email},
            **_base_ctx(request),
        })

    return render(request, "app/login.html.j2", {
        "errors": {},
        "values": {},
        **_base_ctx(request),
    })


def logout(request):
    request.session.flush()
    return redirect("home")


# ─────────────────────────────────────────────
#  Cart actions
# ─────────────────────────────────────────────

@require_POST
def add_to_cart(request, book_id):
    if not _require_login(request):
        return redirect(f"/login/?next=/books/{book_id}/")

    customer_id = request.session["customer_id"]
    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except (ValueError, TypeError):
        quantity = 1

    try:
        r = requests.post(
            f"{CART_SERVICE_URL}/carts/items/",
            json={
                "customer_id": customer_id,
                "book_id": book_id,
                "quantity": quantity,
            },
            timeout=5,
        )
        if r.status_code in (200, 201):
            messages.success(request, "Đã thêm sách vào giỏ hàng!")
        else:
            messages.error(request, f"Không thể thêm vào giỏ hàng (lỗi {r.status_code}).")
    except Exception:
        messages.error(request, "Không thể kết nối tới dịch vụ giỏ hàng. Vui lòng thử lại.")

    # Record add_cart event for recommender
    try:
        requests.post(
            f"{RECOMMENDER_SERVICE_URL}/events/",
            json={
                "customer_id": customer_id,
                "book_id": book_id,
                "event_type": "add_cart",
            },
            timeout=2,
        )
    except Exception:
        pass

    return redirect("book_detail", book_id=book_id)


@require_POST
def add_to_cart_ajax(request, book_id):
    """JSON endpoint — dùng cho fetch() từ books list, không redirect."""
    if not _require_login(request):
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)

    customer_id = request.session["customer_id"]
    try:
        quantity = max(1, int(request.POST.get("quantity", 1)))
    except (ValueError, TypeError):
        quantity = 1

    try:
        r = requests.post(
            f"{CART_SERVICE_URL}/carts/items/",
            json={
                "customer_id": customer_id,
                "book_id": book_id,
                "quantity": quantity,
            },
            timeout=5,
        )
        if r.status_code in (200, 201):
            cart_count = _cart_item_count(customer_id)

            # Record add_cart event for recommender (fire-and-forget)
            try:
                requests.post(
                    f"{RECOMMENDER_SERVICE_URL}/events/",
                    json={
                        "customer_id": customer_id,
                        "book_id": book_id,
                        "event_type": "add_cart",
                    },
                    timeout=2,
                )
            except Exception:
                pass

            return JsonResponse({"ok": True, "cart_count": cart_count})
        else:
            return JsonResponse(
                {"ok": False, "error": f"cart-service lỗi {r.status_code}"},
                status=502,
            )
    except Exception:
        return JsonResponse(
            {"ok": False, "error": "Không thể kết nối tới dịch vụ giỏ hàng."},
            status=503,
        )


@require_POST
def update_cart_item_ajax(request, item_id):
    """JSON endpoint — cập nhật số lượng item, trả về dữ liệu mới để JS cập nhật UI."""
    if not _require_login(request):
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)

    customer_id = request.session["customer_id"]
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    try:
        r = requests.patch(
            f"{CART_SERVICE_URL}/carts/items/{item_id}/",
            json={"quantity": quantity},
            timeout=5,
        )
        if r.status_code in (200, 204):
            deleted = r.status_code == 200 and r.json().get("deleted", False)
            # Tính lại tổng giỏ hàng
            cart_items = []
            try:
                cr = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
                if cr.status_code == 200:
                    cart_items = cr.json()
            except Exception:
                pass

            # Lấy giá sách để tính subtotal
            book_prices = {}
            for ci in cart_items:
                bid = ci.get("book_id")
                if bid and bid not in book_prices:
                    try:
                        br = requests.get(f"{BOOK_SERVICE_URL}/books/{bid}/", timeout=3)
                        if br.status_code == 200:
                            book_prices[bid] = float(br.json().get("price", 0))
                    except Exception:
                        book_prices[bid] = 0

            grand_total = sum(
                book_prices.get(ci.get("book_id"), 0) * ci.get("quantity", 1)
                for ci in cart_items
            )
            cart_count = sum(ci.get("quantity", 1) for ci in cart_items)

            # Tính subtotal của item này (nếu không bị xoá)
            item_subtotal = None
            if not deleted and quantity > 0:
                for ci in cart_items:
                    if ci.get("id") == item_id:
                        price = book_prices.get(ci.get("book_id"), 0)
                        item_subtotal = price * ci.get("quantity", 1)
                        break

            return JsonResponse({
                "ok": True,
                "deleted": deleted or quantity <= 0,
                "quantity": max(quantity, 0),
                "item_subtotal": item_subtotal,
                "grand_total": grand_total,
                "cart_count": cart_count,
            })
        else:
            return JsonResponse(
                {"ok": False, "error": f"cart-service lỗi {r.status_code}"},
                status=502,
            )
    except Exception:
        return JsonResponse(
            {"ok": False, "error": "Không thể kết nối tới dịch vụ giỏ hàng."},
            status=503,
        )


@require_POST
def remove_from_cart_ajax(request, item_id):
    """JSON endpoint — xoá item khỏi giỏ, trả về tổng mới."""
    if not _require_login(request):
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)

    customer_id = request.session["customer_id"]
    try:
        r = requests.delete(
            f"{CART_SERVICE_URL}/carts/items/{item_id}/",
            timeout=5,
        )
        if r.status_code in (200, 204):
            cart_items = []
            try:
                cr = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
                if cr.status_code == 200:
                    cart_items = cr.json()
            except Exception:
                pass

            book_prices = {}
            for ci in cart_items:
                bid = ci.get("book_id")
                if bid and bid not in book_prices:
                    try:
                        br = requests.get(f"{BOOK_SERVICE_URL}/books/{bid}/", timeout=3)
                        if br.status_code == 200:
                            book_prices[bid] = float(br.json().get("price", 0))
                    except Exception:
                        book_prices[bid] = 0

            grand_total = sum(
                book_prices.get(ci.get("book_id"), 0) * ci.get("quantity", 1)
                for ci in cart_items
            )
            cart_count = sum(ci.get("quantity", 1) for ci in cart_items)

            return JsonResponse({
                "ok": True,
                "grand_total": grand_total,
                "cart_count": cart_count,
                "items_left": len(cart_items),
            })
        else:
            return JsonResponse(
                {"ok": False, "error": f"cart-service lỗi {r.status_code}"},
                status=502,
            )
    except Exception:
        return JsonResponse(
            {"ok": False, "error": "Không thể kết nối tới dịch vụ giỏ hàng."},
            status=503,
        )


@require_POST
def remove_from_cart(request, item_id):
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    try:
        requests.delete(
            f"{CART_SERVICE_URL}/carts/items/{item_id}/",
            timeout=5,
        )
        messages.success(request, "Đã xóa sản phẩm khỏi giỏ hàng.")
    except Exception:
        messages.error(request, "Không thể xóa sản phẩm. Vui lòng thử lại.")

    return redirect("cart", customer_id=customer_id)


@require_POST
def update_cart_item(request, item_id):
    """Change quantity of a cart item. If quantity <= 0, removes it."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    try:
        quantity = int(request.POST.get("quantity", 1))
    except (ValueError, TypeError):
        quantity = 1

    try:
        requests.patch(
            f"{CART_SERVICE_URL}/carts/items/{item_id}/",
            json={"quantity": quantity},
            timeout=5,
        )
    except Exception:
        messages.error(request, "Không thể cập nhật số lượng. Vui lòng thử lại.")

    return redirect("cart", customer_id=customer_id)


# ─────────────────────────────────────────────
#  Checkout → order-service
# ─────────────────────────────────────────────

@require_POST
def checkout(request):
    if not _require_login(request):
        return redirect("login")

    customer_id   = request.session["customer_id"]
    customer_name = request.session.get("customer_name", "")

    # Fetch cart items
    try:
        r = requests.get(f"{CART_SERVICE_URL}/carts/{customer_id}/", timeout=5)
        r.raise_for_status()
        items = r.json()
    except Exception:
        items = []

    if not items:
        messages.error(request, "Giỏ hàng của bạn đang trống.")
        return redirect("cart", customer_id=customer_id)

    # Build order items payload for order-service
    order_items = []
    for item in items:
        order_items.append({
            "book_id": item.get("book_id"),
            "quantity": item.get("quantity", 1),
        })

    # Get shipping address from POST or use default
    shipping_address = {
        "full_name": request.POST.get("full_name", customer_name),
        "phone": request.POST.get("phone", ""),
        "street": request.POST.get("street", ""),
        "district": request.POST.get("district", ""),
        "city": request.POST.get("city", ""),
    }
    note = request.POST.get("note", "")

    # Delegate checkout to order-service
    order_data, status_code, error = _safe_service_call(
        "post",
        f"{ORDER_SERVICE_URL}/orders/",
        json={
            "customer_id": customer_id,
            "items": order_items,
            "shipping_address": shipping_address,
            "note": note,
        },
    )

    if error or status_code not in (200, 201):
        error_msg = "Không thể tạo đơn hàng."
        if order_data and "errors" in order_data:
            error_msg = "; ".join(order_data["errors"])
        elif order_data and "error" in order_data:
            error_msg = order_data["error"]
        elif error:
            error_msg = error
        messages.error(request, error_msg)
        return redirect("cart", customer_id=customer_id)

    order_id = order_data.get("id")

    # Record purchase events for recommender
    for item in order_items:
        try:
            requests.post(
                f"{RECOMMENDER_SERVICE_URL}/events/",
                json={
                    "customer_id": customer_id,
                    "book_id": item["book_id"],
                    "event_type": "purchase",
                },
                timeout=2,
            )
        except Exception:
            pass

    messages.success(request, f"Đặt hàng thành công! Mã đơn hàng: #{order_id}")
    return redirect("order_detail", order_id=order_id)


# ─────────────────────────────────────────────
#  Order pages (customer-facing)
# ─────────────────────────────────────────────

def order_list(request):
    """Customer's order history."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    orders = []
    try:
        r = requests.get(
            f"{ORDER_SERVICE_URL}/orders/customer/{customer_id}/",
            timeout=5,
        )
        if r.status_code == 200:
            orders = r.json()
    except Exception:
        messages.error(request, "Không thể tải danh sách đơn hàng.")

    ctx = _base_ctx(request)
    ctx["orders"] = orders
    return render(request, "app/orders.html.j2", ctx)


def order_detail(request, order_id):
    """Order detail page with items and status."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    order = None
    try:
        r = requests.get(f"{ORDER_SERVICE_URL}/orders/{order_id}/", timeout=5)
        if r.status_code == 200:
            order = r.json()
    except Exception:
        pass

    if not order:
        messages.error(request, "Không tìm thấy đơn hàng.")
        return redirect("order_list")

    # Security: customer can only view their own orders
    if order.get("customer_id") != customer_id and not _require_admin(request):
        messages.error(request, "Bạn không có quyền xem đơn hàng này.")
        return redirect("order_list")

    # Get payment info
    payment = None
    try:
        r = requests.get(
            f"{PAY_SERVICE_URL}/payments/order/{order_id}/", timeout=3
        )
        if r.status_code == 200:
            payment = r.json()
    except Exception:
        pass

    # Get shipment info
    shipment = None
    try:
        r = requests.get(
            f"{SHIP_SERVICE_URL}/shipments/order/{order_id}/", timeout=3
        )
        if r.status_code == 200:
            shipment = r.json()
    except Exception:
        pass

    # Get status logs
    logs = []
    try:
        r = requests.get(
            f"{ORDER_SERVICE_URL}/orders/{order_id}/logs/", timeout=3
        )
        if r.status_code == 200:
            logs = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["order"] = order
    ctx["payment"] = payment
    ctx["shipment"] = shipment
    ctx["logs"] = logs
    return render(request, "app/order_detail.html.j2", ctx)


def order_track(request, order_id):
    """Shipment tracking page."""
    if not _require_login(request):
        return redirect("login")

    shipment = None
    try:
        r = requests.get(
            f"{SHIP_SERVICE_URL}/shipments/order/{order_id}/", timeout=5
        )
        if r.status_code == 200:
            shipment = r.json()
    except Exception:
        pass

    tracking_logs = []
    if shipment:
        try:
            r = requests.get(
                f"{SHIP_SERVICE_URL}/shipments/{shipment['id']}/track/",
                timeout=5,
            )
            if r.status_code == 200:
                tracking_logs = r.json().get("logs", [])
        except Exception:
            pass

    ctx = _base_ctx(request)
    ctx["shipment"] = shipment
    ctx["tracking_logs"] = tracking_logs
    ctx["order_id"] = order_id
    return render(request, "app/order_track.html.j2", ctx)


@require_POST
def order_cancel(request, order_id):
    """Customer cancels a pending order."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]

    # Verify ownership
    try:
        r = requests.get(f"{ORDER_SERVICE_URL}/orders/{order_id}/", timeout=5)
        if r.status_code != 200:
            messages.error(request, "Không tìm thấy đơn hàng.")
            return redirect("order_list")
        order = r.json()
        if order.get("customer_id") != customer_id:
            messages.error(request, "Bạn không có quyền huỷ đơn hàng này.")
            return redirect("order_list")
    except Exception:
        messages.error(request, "Lỗi kết nối.")
        return redirect("order_list")

    data, status_code, error = _safe_service_call(
        "post",
        f"{ORDER_SERVICE_URL}/orders/{order_id}/cancel/",
        json={"changed_by": "customer"},
    )

    if status_code == 200:
        messages.success(request, "Đã huỷ đơn hàng thành công.")
    else:
        err_msg = "Không thể huỷ đơn hàng."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    return redirect("order_detail", order_id=order_id)


# ─────────────────────────────────────────────
#  Reviews (customer-facing)
# ─────────────────────────────────────────────

@require_POST
def submit_review(request, book_id):
    """Submit a review for a book."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    rating = request.POST.get("rating", "")
    title = request.POST.get("review_title", "")
    body = request.POST.get("review_body", "")
    order_id = request.POST.get("order_id", "")

    try:
        rating = int(rating)
    except (ValueError, TypeError):
        messages.error(request, "Vui lòng chọn số sao đánh giá.")
        return redirect("book_detail", book_id=book_id)

    if not order_id:
        messages.error(request, "Không xác định được đơn hàng.")
        return redirect("book_detail", book_id=book_id)

    data, status_code, error = _safe_service_call(
        "post",
        f"{COMMENT_RATE_SERVICE_URL}/reviews/",
        json={
            "book_id": book_id,
            "customer_id": customer_id,
            "order_id": int(order_id),
            "rating": rating,
            "title": title,
            "body": body,
        },
    )

    if status_code == 201:
        # Record rate event for recommender
        try:
            requests.post(
                f"{RECOMMENDER_SERVICE_URL}/events/",
                json={
                    "customer_id": customer_id,
                    "book_id": book_id,
                    "event_type": "rate",
                    "value": float(rating),
                },
                timeout=2,
            )
        except Exception:
            pass
        messages.success(request, "Cảm ơn bạn đã đánh giá!")
    else:
        err_msg = "Không thể gửi đánh giá."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    return redirect("book_detail", book_id=book_id)


@require_POST
def review_helpful(request, review_id):
    """Toggle helpful vote on a review."""
    if not _require_login(request):
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)

    customer_id = request.session["customer_id"]
    data, status_code, error = _safe_service_call(
        "post",
        f"{COMMENT_RATE_SERVICE_URL}/reviews/{review_id}/helpful/",
        json={"customer_id": customer_id},
    )

    if status_code == 200:
        return JsonResponse({"ok": True, **data})
    return JsonResponse({"ok": False, "error": error or "Failed"}, status=400)


# ─────────────────────────────────────────────
#  Customer profile
# ─────────────────────────────────────────────

def customer_profile(request):
    """Customer profile page."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    customer = None
    addresses = []

    try:
        r = requests.get(
            f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/", timeout=5
        )
        if r.status_code == 200:
            customer = r.json()
    except Exception:
        pass

    try:
        r = requests.get(
            f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/addresses/",
            timeout=5,
        )
        if r.status_code == 200:
            addresses = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["customer"] = customer
    ctx["addresses"] = addresses
    return render(request, "app/profile.html.j2", ctx)


@require_POST
def customer_update_profile(request):
    """Update customer name."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    name = request.POST.get("name", "").strip()
    if name:
        try:
            r = requests.put(
                f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/",
                json={"name": name},
                timeout=5,
            )
            if r.status_code == 200:
                request.session["customer_name"] = name
                messages.success(request, "Đã cập nhật thông tin.")
        except Exception:
            messages.error(request, "Không thể cập nhật thông tin.")

    return redirect("profile")


@require_POST
def customer_change_password(request):
    """Change customer password."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    old_password = request.POST.get("old_password", "")
    new_password = request.POST.get("new_password", "")
    confirm = request.POST.get("confirm_password", "")

    if new_password != confirm:
        messages.error(request, "Mật khẩu mới không khớp.")
        return redirect("profile")

    if len(new_password) < 6:
        messages.error(request, "Mật khẩu mới phải có ít nhất 6 ký tự.")
        return redirect("profile")

    data, status_code, error = _safe_service_call(
        "patch",
        f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/password/",
        json={"old_password": old_password, "new_password": new_password},
    )

    if status_code == 200:
        messages.success(request, "Đã đổi mật khẩu thành công.")
    else:
        err_msg = "Không thể đổi mật khẩu."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    return redirect("profile")


@require_POST
def customer_add_address(request):
    """Add a new shipping address."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    payload = {
        "label": request.POST.get("label", ""),
        "full_name": request.POST.get("full_name", ""),
        "phone": request.POST.get("phone", ""),
        "street": request.POST.get("street", ""),
        "district": request.POST.get("district", ""),
        "city": request.POST.get("city", ""),
    }

    data, status_code, error = _safe_service_call(
        "post",
        f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/addresses/",
        json=payload,
    )

    if status_code == 201:
        messages.success(request, "Đã thêm địa chỉ.")
    else:
        messages.error(request, "Không thể thêm địa chỉ.")

    return redirect("profile")


@require_POST
def customer_delete_address(request, addr_id):
    """Delete a shipping address."""
    if not _require_login(request):
        return redirect("login")

    customer_id = request.session["customer_id"]
    data, status_code, error = _safe_service_call(
        "delete",
        f"{CUSTOMER_SERVICE_URL}/customers/{customer_id}/addresses/{addr_id}/",
    )

    if status_code == 204:
        messages.success(request, "Đã xóa địa chỉ.")
    else:
        messages.error(request, "Không thể xóa địa chỉ.")

    return redirect("profile")


# ─────────────────────────────────────────────
#  Admin Panel — Auth via manager-service
# ─────────────────────────────────────────────

def admin_login(request):
    """GET: show login form. POST: validate credentials via manager-service."""
    if _require_admin(request):
        return redirect("admin_books")

    errors = {}
    values = {}

    if request.method == "POST":
        email    = request.POST.get("email", "").strip()
        password = request.POST.get("password", "")
        values   = {"email": email}

        if not email:
            errors["email"] = "Vui lòng nhập email."
        if not password:
            errors["password"] = "Vui lòng nhập mật khẩu."

        if not errors:
            # Authenticate via manager-service
            data, status_code, error = _safe_service_call(
                "post",
                f"{MANAGER_SERVICE_URL}/managers/login/",
                json={"email": email, "password": password},
            )

            if status_code == 200 and data and "token" in data:
                request.session["is_admin"] = True
                request.session["admin_token"] = data["token"]
                request.session["admin_name"] = data.get("manager", {}).get("name", "Admin")
                request.session["admin_manager_id"] = data.get("manager", {}).get("id")
                return redirect("admin_books")
            elif status_code == 401:
                errors["general"] = "Email hoặc mật khẩu không đúng."
            elif error:
                errors["general"] = f"Không thể kết nối manager-service: {error}"
            else:
                errors["general"] = "Đăng nhập thất bại."

    return render(request, "app/admin_login.html.j2", {
        "errors": errors,
        "values": values,
        **_base_ctx(request),
    })


def admin_logout(request):
    """Remove admin session and invalidate token."""
    token = request.session.get("admin_token")
    if token:
        try:
            requests.post(
                f"{MANAGER_SERVICE_URL}/managers/logout/",
                headers={"X-Manager-Token": token},
                timeout=5,
            )
        except Exception:
            pass
    request.session.pop("is_admin", None)
    request.session.pop("admin_token", None)
    request.session.pop("admin_name", None)
    request.session.pop("admin_manager_id", None)
    return redirect("home")


def admin_books(request):
    """GET: list all books from book-service."""
    if not _require_admin(request):
        return redirect("admin_login")

    books = []
    error = None
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/", timeout=5)
        if r.status_code == 200:
            books = r.json()
        else:
            error = f"Không thể tải danh sách sách (HTTP {r.status_code})."
    except Exception as e:
        error = f"Lỗi kết nối book-service: {e}"

    ctx = _base_ctx(request)
    ctx["books"] = books
    ctx["error"] = error
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_books.html.j2", ctx)


def admin_add_book(request):
    """GET: show add form. POST: create book via book-service."""
    if not _require_admin(request):
        return redirect("admin_login")

    errors = {}
    values = {}

    if request.method == "POST":
        title       = request.POST.get("title", "").strip()
        author      = request.POST.get("author", "").strip()
        price_raw   = request.POST.get("price", "").strip()
        stock_raw   = request.POST.get("stock", "").strip()
        search_name = request.POST.get("search_name", "").strip()

        values = {
            "title": title,
            "author": author,
            "price": price_raw,
            "stock": stock_raw,
            "search_name": search_name,
        }

        if not title:
            errors["title"] = "Tên sách không được để trống."
        if not author:
            errors["author"] = "Tác giả không được để trống."

        try:
            price = float(price_raw)
            if price <= 0:
                errors["price"] = "Giá phải lớn hơn 0."
        except (ValueError, TypeError):
            errors["price"] = "Giá phải là số hợp lệ."
            price = None

        try:
            stock = int(stock_raw)
            if stock < 0:
                errors["stock"] = "Tồn kho không được âm."
        except (ValueError, TypeError):
            errors["stock"] = "Tồn kho phải là số nguyên."
            stock = None

        if not errors:
            payload = {
                "title": title,
                "author": author,
                "price": price,
                "stock": stock,
                "search_name": search_name,
            }
            try:
                r = requests.post(
                    f"{BOOK_SERVICE_URL}/books/",
                    json=payload,
                    timeout=5,
                )
                if r.status_code == 201:
                    messages.success(request, f'Đã thêm sách "{title}" thành công.')
                    return redirect("admin_books")
                else:
                    err_data = r.json()
                    errors["general"] = f"Lỗi từ book-service: {err_data}"
            except Exception as e:
                errors["general"] = f"Lỗi kết nối: {e}"

    return render(request, "app/admin_book_form.html.j2", {
        "is_edit": False,
        "errors": errors,
        "values": values,
        **_base_ctx(request),
    })


def admin_edit_book(request, book_id):
    """GET: show edit form prefilled. POST: update book via PUT."""
    if not _require_admin(request):
        return redirect("admin_login")

    errors = {}
    values = {}

    # Fetch current book data
    book = None
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        if r.status_code == 200:
            book = r.json()
        else:
            messages.error(request, "Không tìm thấy sách.")
            return redirect("admin_books")
    except Exception as e:
        messages.error(request, f"Lỗi kết nối: {e}")
        return redirect("admin_books")

    if request.method == "GET":
        values = {
            "title":       book.get("title", ""),
            "author":      book.get("author", ""),
            "price":       book.get("price", ""),
            "stock":       book.get("stock", ""),
            "search_name": book.get("search_name", ""),
        }

    elif request.method == "POST":
        title       = request.POST.get("title", "").strip()
        author      = request.POST.get("author", "").strip()
        price_raw   = request.POST.get("price", "").strip()
        stock_raw   = request.POST.get("stock", "").strip()
        search_name = request.POST.get("search_name", "").strip()

        values = {
            "title": title,
            "author": author,
            "price": price_raw,
            "stock": stock_raw,
            "search_name": search_name,
        }

        if not title:
            errors["title"] = "Tên sách không được để trống."
        if not author:
            errors["author"] = "Tác giả không được để trống."

        try:
            price = float(price_raw)
            if price <= 0:
                errors["price"] = "Giá phải lớn hơn 0."
        except (ValueError, TypeError):
            errors["price"] = "Giá phải là số hợp lệ."
            price = None

        try:
            stock = int(stock_raw)
            if stock < 0:
                errors["stock"] = "Tồn kho không được âm."
        except (ValueError, TypeError):
            errors["stock"] = "Tồn kho phải là số nguyên."
            stock = None

        if not errors:
            payload = {
                "title": title,
                "author": author,
                "price": price,
                "stock": stock,
                "search_name": search_name,
            }
            try:
                r = requests.put(
                    f"{BOOK_SERVICE_URL}/books/{book_id}/",
                    json=payload,
                    timeout=5,
                )
                if r.status_code == 200:
                    messages.success(request, f'Đã cập nhật sách "{title}" thành công.')
                    return redirect("admin_books")
                else:
                    err_data = r.json()
                    errors["general"] = f"Lỗi từ book-service: {err_data}"
            except Exception as e:
                errors["general"] = f"Lỗi kết nối: {e}"

    return render(request, "app/admin_book_form.html.j2", {
        "is_edit": True,
        "book_id": book_id,
        "book": book,
        "errors": errors,
        "values": values,
        **_base_ctx(request),
    })


@require_POST
def admin_delete_book(request, book_id):
    """POST only: delete a book via book-service."""
    if not _require_admin(request):
        return redirect("admin_login")

    try:
        r = requests.delete(
            f"{BOOK_SERVICE_URL}/books/{book_id}/",
            timeout=5,
        )
        if r.status_code == 204:
            messages.success(request, "Đã xóa sách thành công.")
        else:
            messages.error(request, f"Không thể xóa sách (HTTP {r.status_code}).")
    except Exception as e:
        messages.error(request, f"Lỗi kết nối: {e}")

    return redirect("admin_books")


# ─────────────────────────────────────────────
#  Admin Panel — Order management
# ─────────────────────────────────────────────

def admin_orders(request):
    """List all orders (admin view)."""
    if not _require_admin(request):
        return redirect("admin_login")

    orders = []
    try:
        r = requests.get(f"{ORDER_SERVICE_URL}/orders/", timeout=5)
        if r.status_code == 200:
            orders = r.json()
    except Exception:
        messages.error(request, "Không thể tải danh sách đơn hàng.")

    ctx = _base_ctx(request)
    ctx["orders"] = orders
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_orders.html.j2", ctx)


def admin_order_detail(request, order_id):
    """Admin view for a specific order."""
    if not _require_admin(request):
        return redirect("admin_login")

    order = None
    try:
        r = requests.get(f"{ORDER_SERVICE_URL}/orders/{order_id}/", timeout=5)
        if r.status_code == 200:
            order = r.json()
    except Exception:
        pass

    if not order:
        messages.error(request, "Không tìm thấy đơn hàng.")
        return redirect("admin_orders")

    payment = None
    try:
        r = requests.get(f"{PAY_SERVICE_URL}/payments/order/{order_id}/", timeout=3)
        if r.status_code == 200:
            payment = r.json()
    except Exception:
        pass

    shipment = None
    try:
        r = requests.get(f"{SHIP_SERVICE_URL}/shipments/order/{order_id}/", timeout=3)
        if r.status_code == 200:
            shipment = r.json()
    except Exception:
        pass

    logs = []
    try:
        r = requests.get(f"{ORDER_SERVICE_URL}/orders/{order_id}/logs/", timeout=3)
        if r.status_code == 200:
            logs = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["order"] = order
    ctx["payment"] = payment
    ctx["shipment"] = shipment
    ctx["logs"] = logs
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_order_detail.html.j2", ctx)


@require_POST
def admin_update_order_status(request, order_id):
    """Update order status (admin)."""
    if not _require_admin(request):
        return redirect("admin_login")

    new_status = request.POST.get("status", "")
    note = request.POST.get("note", "")
    manager_id = request.session.get("admin_manager_id", "")

    data, status_code, error = _safe_service_call(
        "patch",
        f"{ORDER_SERVICE_URL}/orders/{order_id}/status/",
        json={
            "status": new_status,
            "changed_by": f"manager:{manager_id}",
            "note": note,
        },
    )

    if status_code == 200:
        messages.success(request, f"Đã cập nhật trạng thái đơn hàng thành '{new_status}'.")

        # If confirmed, create shipment
        if new_status == "confirmed":
            order_data, _, _ = _safe_service_call(
                "get", f"{ORDER_SERVICE_URL}/orders/{order_id}/"
            )
            if order_data:
                addr = order_data.get("shipping_address", {})
                _safe_service_call(
                    "post",
                    f"{SHIP_SERVICE_URL}/shipments/",
                    json={
                        "order_id": order_id,
                        "recipient_name": addr.get("full_name", ""),
                        "recipient_phone": addr.get("phone", ""),
                        "address": f"{addr.get('street', '')}, {addr.get('district', '')}, {addr.get('city', '')}",
                    },
                )

        # If delivered, confirm payment (COD)
        if new_status == "delivered":
            pay_data, pay_status, _ = _safe_service_call(
                "get", f"{PAY_SERVICE_URL}/payments/order/{order_id}/"
            )
            if pay_data and pay_data.get("status") == "pending":
                _safe_service_call(
                    "post",
                    f"{PAY_SERVICE_URL}/payments/{pay_data['id']}/confirm/",
                    json={},
                )
    else:
        err_msg = "Không thể cập nhật trạng thái."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    return redirect("admin_order_detail", order_id=order_id)


# ─────────────────────────────────────────────
#  Admin Panel — Staff management
# ─────────────────────────────────────────────

def admin_staff_list(request):
    """List all staff members."""
    if not _require_admin(request):
        return redirect("admin_login")

    staff_members = []
    try:
        r = requests.get(f"{STAFF_SERVICE_URL}/staff/", timeout=5)
        if r.status_code == 200:
            staff_members = r.json()
    except Exception:
        messages.error(request, "Không thể tải danh sách nhân viên.")

    ctx = _base_ctx(request)
    ctx["staff_members"] = staff_members
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_staff.html.j2", ctx)


@require_POST
def admin_add_staff(request):
    """Create a new staff member."""
    if not _require_admin(request):
        return redirect("admin_login")

    payload = {
        "name": request.POST.get("name", "").strip(),
        "email": request.POST.get("email", "").strip(),
        "password": request.POST.get("password", ""),
        "role": request.POST.get("role", "support"),
    }

    data, status_code, error = _safe_service_call(
        "post",
        f"{STAFF_SERVICE_URL}/staff/",
        json=payload,
    )

    if status_code == 201:
        messages.success(request, f"Đã thêm nhân viên '{payload['name']}'.")
    else:
        err_msg = "Không thể thêm nhân viên."
        if data:
            err_msg = str(data)
        messages.error(request, err_msg)

    return redirect("admin_staff_list")


@require_POST
def admin_toggle_staff(request, staff_id):
    """Activate/deactivate a staff member."""
    if not _require_admin(request):
        return redirect("admin_login")

    is_active = request.POST.get("is_active", "true") == "true"
    data, status_code, error = _safe_service_call(
        "patch",
        f"{STAFF_SERVICE_URL}/staff/{staff_id}/",
        json={"is_active": is_active},
    )

    if status_code == 200:
        action = "kích hoạt" if is_active else "vô hiệu hoá"
        messages.success(request, f"Đã {action} nhân viên.")
    else:
        messages.error(request, "Không thể cập nhật nhân viên.")

    return redirect("admin_staff_list")


@require_POST
def admin_delete_staff(request, staff_id):
    """Delete a staff member."""
    if not _require_admin(request):
        return redirect("admin_login")

    data, status_code, error = _safe_service_call(
        "delete",
        f"{STAFF_SERVICE_URL}/staff/{staff_id}/",
    )

    if status_code == 204:
        messages.success(request, "Đã xóa nhân viên.")
    else:
        messages.error(request, "Không thể xóa nhân viên.")

    return redirect("admin_staff_list")


# ─────────────────────────────────────────────
#  Admin Panel — Manager management
# ─────────────────────────────────────────────

def admin_manager_list(request):
    """List all managers (superadmin only)."""
    if not _require_admin(request):
        return redirect("admin_login")

    managers = []
    try:
        r = requests.get(f"{MANAGER_SERVICE_URL}/managers/", timeout=5)
        if r.status_code == 200:
            managers = r.json()
    except Exception:
        messages.error(request, "Không thể tải danh sách quản lý.")

    ctx = _base_ctx(request)
    ctx["managers"] = managers
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_managers.html.j2", ctx)


@require_POST
def admin_add_manager(request):
    """Create a new manager."""
    if not _require_admin(request):
        return redirect("admin_login")

    payload = {
        "name": request.POST.get("name", "").strip(),
        "email": request.POST.get("email", "").strip(),
        "password": request.POST.get("password", ""),
        "is_superadmin": request.POST.get("is_superadmin", "false") == "true",
    }

    data, status_code, error = _safe_service_call(
        "post",
        f"{MANAGER_SERVICE_URL}/managers/",
        json=payload,
    )

    if status_code == 201:
        messages.success(request, f"Đã thêm quản lý '{payload['name']}'.")
    else:
        err_msg = "Không thể thêm quản lý."
        if data:
            err_msg = str(data)
        messages.error(request, err_msg)

    return redirect("admin_manager_list")


@require_POST
def admin_delete_manager(request, manager_id):
    """Delete a manager."""
    if not _require_admin(request):
        return redirect("admin_login")

    # Prevent deleting yourself
    if manager_id == request.session.get("admin_manager_id"):
        messages.error(request, "Bạn không thể xóa chính mình.")
        return redirect("admin_manager_list")

    data, status_code, error = _safe_service_call(
        "delete",
        f"{MANAGER_SERVICE_URL}/managers/{manager_id}/",
    )

    if status_code == 204:
        messages.success(request, "Đã xóa quản lý.")
    else:
        messages.error(request, "Không thể xóa quản lý.")

    return redirect("admin_manager_list")


# ─────────────────────────────────────────────
#  Admin Panel — Catalog management
# ─────────────────────────────────────────────

def admin_categories(request):
    """List and create categories."""
    if not _require_admin(request):
        return redirect("admin_login")

    categories = []
    try:
        r = requests.get(f"{CATALOG_SERVICE_URL}/categories/", timeout=5)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        messages.error(request, "Không thể tải danh mục.")

    ctx = _base_ctx(request)
    ctx["categories"] = categories
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_categories.html.j2", ctx)


@require_POST
def admin_add_category(request):
    """Create a new category."""
    if not _require_admin(request):
        return redirect("admin_login")

    payload = {
        "name": request.POST.get("name", "").strip(),
        "description": request.POST.get("description", "").strip(),
        "parent": request.POST.get("parent") or None,
    }

    data, status_code, error = _safe_service_call(
        "post",
        f"{CATALOG_SERVICE_URL}/categories/",
        json=payload,
    )

    if status_code == 201:
        messages.success(request, f"Đã thêm danh mục '{payload['name']}'.")
    else:
        err_msg = "Không thể thêm danh mục."
        if data:
            err_msg = str(data)
        messages.error(request, err_msg)

    return redirect("admin_categories")


def admin_catalog_book(request, book_id):
    """GET: show catalog form for a book. POST: create/update catalog entry."""
    if not _require_admin(request):
        return redirect("admin_login")

    # Fetch book info
    book = None
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        if r.status_code == 200:
            book = r.json()
    except Exception:
        pass

    if not book:
        messages.error(request, "Không tìm thấy sách.")
        return redirect("admin_books")

    # Fetch current catalog entry
    catalog = None
    try:
        r = requests.get(f"{CATALOG_SERVICE_URL}/catalog/books/{book_id}/", timeout=3)
        if r.status_code == 200:
            catalog = r.json()
    except Exception:
        pass

    # Fetch categories for dropdown
    categories = []
    try:
        r = requests.get(f"{CATALOG_SERVICE_URL}/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    if request.method == "POST":
        payload = {
            "book_id": book_id,
            "category": request.POST.get("category") or None,
            "description": request.POST.get("description", ""),
            "isbn": request.POST.get("isbn", ""),
            "cover_id": request.POST.get("cover_id", ""),
            "language": request.POST.get("language", "vi"),
            "publisher": request.POST.get("publisher", ""),
        }

        pages_raw = request.POST.get("pages", "")
        if pages_raw:
            try:
                payload["pages"] = int(pages_raw)
            except (ValueError, TypeError):
                pass

        published_at = request.POST.get("published_at", "")
        if published_at:
            payload["published_at"] = published_at

        if catalog:
            # Update
            data, status_code, error = _safe_service_call(
                "put",
                f"{CATALOG_SERVICE_URL}/catalog/books/{book_id}/",
                json=payload,
            )
        else:
            # Create
            data, status_code, error = _safe_service_call(
                "post",
                f"{CATALOG_SERVICE_URL}/catalog/books/",
                json=payload,
            )

        if status_code in (200, 201):
            messages.success(request, "Đã cập nhật thông tin catalog.")
            return redirect("admin_books")
        else:
            err_msg = "Không thể cập nhật catalog."
            if data:
                err_msg = str(data)
            messages.error(request, err_msg)

    ctx = _base_ctx(request)
    ctx["book"] = book
    ctx["catalog"] = catalog
    ctx["categories"] = categories
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_catalog_book.html.j2", ctx)


# ─────────────────────────────────────────────
#  Admin Panel — Shipment management
# ─────────────────────────────────────────────

@require_POST
def admin_update_shipment_status(request, shipment_id):
    """Update shipment status."""
    if not _require_admin(request):
        return redirect("admin_login")

    new_status = request.POST.get("status", "")
    location = request.POST.get("location", "")
    note = request.POST.get("note", "")

    data, status_code, error = _safe_service_call(
        "patch",
        f"{SHIP_SERVICE_URL}/shipments/{shipment_id}/status/",
        json={"status": new_status, "location": location, "note": note},
    )

    if status_code == 200:
        messages.success(request, f"Đã cập nhật trạng thái giao hàng thành '{new_status}'.")

        # Also update order status if relevant
        if data:
            order_id = data.get("order_id")
            if order_id and new_status == "delivered":
                _safe_service_call(
                    "patch",
                    f"{ORDER_SERVICE_URL}/orders/{order_id}/status/",
                    json={
                        "status": "delivered",
                        "changed_by": "system",
                        "note": "Auto-updated from shipment delivery",
                    },
                )
            elif order_id and new_status in ("in_transit", "picked_up"):
                _safe_service_call(
                    "patch",
                    f"{ORDER_SERVICE_URL}/orders/{order_id}/status/",
                    json={
                        "status": "shipping",
                        "changed_by": "system",
                        "note": f"Auto-updated from shipment status: {new_status}",
                    },
                )
    else:
        messages.error(request, "Không thể cập nhật trạng thái giao hàng.")

    # Redirect back to the order detail if we know the order_id
    order_id = request.POST.get("order_id")
    if order_id:
        return redirect("admin_order_detail", order_id=int(order_id))
    return redirect("admin_orders")


@require_POST
def admin_assign_shipper(request, shipment_id):
    """Assign a shipper (staff) to a shipment."""
    if not _require_admin(request):
        return redirect("admin_login")

    staff_id = request.POST.get("staff_id")
    if not staff_id:
        messages.error(request, "Vui lòng chọn nhân viên giao hàng.")
        return redirect("admin_orders")

    data, status_code, error = _safe_service_call(
        "patch",
        f"{SHIP_SERVICE_URL}/shipments/{shipment_id}/assign/",
        json={"staff_id": int(staff_id)},
    )

    if status_code == 200:
        messages.success(request, "Đã phân công nhân viên giao hàng.")
    else:
        messages.error(request, "Không thể phân công nhân viên.")

    order_id = request.POST.get("order_id")
    if order_id:
        return redirect("admin_order_detail", order_id=int(order_id))
    return redirect("admin_orders")


# ─────────────────────────────────────────────
#  Admin Panel — Payment management
# ─────────────────────────────────────────────

@require_POST
def admin_confirm_payment(request, payment_id):
    """Confirm a payment (COD)."""
    if not _require_admin(request):
        return redirect("admin_login")

    data, status_code, error = _safe_service_call(
        "post",
        f"{PAY_SERVICE_URL}/payments/{payment_id}/confirm/",
        json={"transaction_id": request.POST.get("transaction_id", "")},
    )

    if status_code == 200:
        messages.success(request, "Đã xác nhận thanh toán.")
    else:
        err_msg = "Không thể xác nhận thanh toán."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    order_id = request.POST.get("order_id")
    if order_id:
        return redirect("admin_order_detail", order_id=int(order_id))
    return redirect("admin_orders")


@require_POST
def admin_refund_payment(request, payment_id):
    """Request a refund for a payment."""
    if not _require_admin(request):
        return redirect("admin_login")

    amount = request.POST.get("amount", "")
    reason = request.POST.get("reason", "")

    payload = {"reason": reason}
    if amount:
        payload["amount"] = float(amount)

    data, status_code, error = _safe_service_call(
        "post",
        f"{PAY_SERVICE_URL}/payments/{payment_id}/refund/",
        json=payload,
    )

    if status_code == 201:
        messages.success(request, "Đã tạo yêu cầu hoàn tiền.")
    else:
        err_msg = "Không thể hoàn tiền."
        if data and "error" in data:
            err_msg = data["error"]
        messages.error(request, err_msg)

    order_id = request.POST.get("order_id")
    if order_id:
        return redirect("admin_order_detail", order_id=int(order_id))
    return redirect("admin_orders")


# ─────────────────────────────────────────────
#  Clothes pages (customer-facing)
# ─────────────────────────────────────────────

def clothing_list(request):
    """List all clothing items."""
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/", timeout=5)
        r.raise_for_status()
        clothes = r.json()
    except Exception:
        clothes = []

    categories = []
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["clothes"] = clothes
    ctx["clothes_json"] = json.dumps(clothes)
    ctx["categories"] = categories
    return render(request, "app/clothes.html.j2", ctx)


def clothing_detail(request, clothing_id):
    """Clothing item detail with size/color selection."""
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/", timeout=5)
        r.raise_for_status()
        clothing = r.json()
    except Exception:
        clothing = None

    if not clothing:
        messages.error(request, "Không tìm thấy sản phẩm.")
        return redirect("clothing_list")

    related_clothes = []
    category_slug = clothing.get("category_slug")
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/", timeout=4)
        if r.status_code == 200:
            all_clothes = r.json()
            if category_slug:
                same_category = [
                    item
                    for item in all_clothes
                    if item.get("category") == clothing.get("category")
                    and item.get("id") != clothing_id
                ]
                related_clothes = same_category[:4]
            else:
                related_clothes = [
                    item for item in all_clothes if item.get("id") != clothing_id
                ][:4]
    except Exception:
        related_clothes = []

    ctx = _base_ctx(request)
    ctx["clothing"] = clothing
    ctx["related_clothes"] = related_clothes
    return render(request, "app/clothing_detail.html.j2", ctx)


@require_POST
def add_clothing_to_cart(request, clothing_id):
    """Add clothing item with selected variant to cart."""
    if not _require_login(request):
        return redirect("clothing_list")

    customer_id = request.session["customer_id"]

    variant_id = request.POST.get("variant_id")
    quantity = request.POST.get("quantity", 1)

    if not variant_id:
        messages.error(request, "Vui lòng chọn kích thước và màu sắc.")
        return redirect("clothing_detail", clothing_id=clothing_id)

    try:
        quantity = max(1, int(quantity))
    except (ValueError, TypeError):
        quantity = 1

    try:
        r = requests.post(
            f"{CART_SERVICE_URL}/carts/items/",
            json={
                "customer_id": customer_id,
                "product_type": "clothing",
                "variant_id": int(variant_id),
                "quantity": quantity,
            },
            timeout=5,
        )
        if r.status_code in (200, 201):
            messages.success(request, "Đã thêm sản phẩm vào giỏ hàng!")
        else:
            messages.error(request, f"Không thể thêm vào giỏ hàng (lỗi {r.status_code}).")
    except Exception:
        messages.error(request, "Không thể kết nối tới dịch vụ giỏ hàng.")

    return redirect("clothing_detail", clothing_id=clothing_id)


@require_POST
def add_clothing_to_cart_ajax(request, clothing_id):
    """JSON endpoint for adding clothing to cart via AJAX."""
    if not _require_login(request):
        return JsonResponse({"ok": False, "error": "login_required"}, status=401)

    customer_id = request.session["customer_id"]

    variant_id = request.POST.get("variant_id")
    quantity = request.POST.get("quantity", 1)

    if not variant_id:
        return JsonResponse({"ok": False, "error": "variant_id is required"}, status=400)

    try:
        quantity = max(1, int(quantity))
    except (ValueError, TypeError):
        quantity = 1

    try:
        r = requests.post(
            f"{CART_SERVICE_URL}/carts/items/",
            json={
                "customer_id": customer_id,
                "product_type": "clothing",
                "variant_id": int(variant_id),
                "quantity": quantity,
            },
            timeout=5,
        )
        if r.status_code in (200, 201):
            cart_count = _cart_item_count(customer_id)
            return JsonResponse({"ok": True, "cart_count": cart_count})
        else:
            return JsonResponse(
                {"ok": False, "error": f"cart-service lỗi {r.status_code}"},
                status=502,
            )
    except Exception:
        return JsonResponse(
            {"ok": False, "error": "Không thể kết nối tới dịch vụ giỏ hàng."},
            status=503,
        )


# ─────────────────────────────────────────────
#  Admin Panel — Clothes management
# ─────────────────────────────────────────────

def admin_clothes(request):
    """List all clothing items (admin view)."""
    if not _require_admin(request):
        return redirect("admin_login")

    clothes = []
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/", timeout=5)
        if r.status_code == 200:
            clothes = r.json()
    except Exception as e:
        messages.error(request, f"Lỗi kết nối clothes-service: {e}")

    categories = []
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    ctx = _base_ctx(request)
    ctx["clothes"] = clothes
    ctx["categories"] = categories
    ctx["admin_name"] = request.session.get("admin_name", "Admin")
    return render(request, "app/admin_clothes.html.j2", ctx)


def admin_add_clothing(request):
    """GET: show add clothing form. POST: create clothing via clothes-service."""
    if not _require_admin(request):
        return redirect("admin_login")

    categories = []
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    errors = {}
    values = {}

    if request.method == "POST":
        name = request.POST.get("name", "").strip()
        price_raw = request.POST.get("price", "").strip()
        material = request.POST.get("material", "cotton")
        category = request.POST.get("category") or None
        description = request.POST.get("description", "").strip()
        image_url = request.POST.get("image_url", "").strip()
        search_name = request.POST.get("search_name", "").strip()

        values = {
            "name": name,
            "price": price_raw,
            "material": material,
            "category": category,
            "description": description,
            "image_url": image_url,
            "search_name": search_name,
        }

        if not name:
            errors["name"] = "Tên sản phẩm không được để trống."

        try:
            price = float(price_raw)
            if price <= 0:
                errors["price"] = "Giá phải lớn hơn 0."
        except (ValueError, TypeError):
            errors["price"] = "Giá phải là số hợp lệ."
            price = None

        if not errors:
            payload = {
                "name": name,
                "price": price,
                "material": material,
                "category": int(category) if category else None,
                "description": description,
                "image_url": image_url,
                "search_name": search_name,
            }
            try:
                r = requests.post(
                    f"{CLOTHES_SERVICE_URL}/clothes/",
                    json=payload,
                    timeout=5,
                )
                if r.status_code == 201:
                    clothing = r.json()
                    messages.success(request, f'Đã thêm sản phẩm "{name}" thành công.')
                    return redirect("admin_edit_clothing", clothing_id=clothing.get("id"))
                else:
                    errors["general"] = f"Lỗi từ clothes-service: {r.json()}"
            except Exception as e:
                errors["general"] = f"Lỗi kết nối: {e}"

    return render(request, "app/admin_clothing_form.html.j2", {
        "is_edit": False,
        "errors": errors,
        "values": values,
        "categories": categories,
        **_base_ctx(request),
    })


def admin_edit_clothing(request, clothing_id):
    """GET: show edit form. POST: update clothing."""
    if not _require_admin(request):
        return redirect("admin_login")

    clothing = None
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/", timeout=5)
        if r.status_code == 200:
            clothing = r.json()
        else:
            messages.error(request, "Không tìm thấy sản phẩm.")
            return redirect("admin_clothes")
    except Exception as e:
        messages.error(request, f"Lỗi kết nối: {e}")
        return redirect("admin_clothes")

    categories = []
    try:
        r = requests.get(f"{CLOTHES_SERVICE_URL}/clothes/categories/", timeout=3)
        if r.status_code == 200:
            categories = r.json()
    except Exception:
        pass

    errors = {}
    values = {}

    if request.method == "GET":
        values = {
            "name": clothing.get("name", ""),
            "price": str(clothing.get("price", "")),
            "material": clothing.get("material", "cotton"),
            "category": clothing.get("category"),
            "description": clothing.get("description", ""),
            "image_url": clothing.get("image_url", ""),
            "search_name": clothing.get("search_name", ""),
        }

    elif request.method == "POST":
        name = request.POST.get("name", "").strip()
        price_raw = request.POST.get("price", "").strip()
        material = request.POST.get("material", "cotton")
        category = request.POST.get("category") or None
        description = request.POST.get("description", "").strip()
        image_url = request.POST.get("image_url", "").strip()
        search_name = request.POST.get("search_name", "").strip()

        values = {
            "name": name,
            "price": price_raw,
            "material": material,
            "category": category,
            "description": description,
            "image_url": image_url,
            "search_name": search_name,
        }

        if not name:
            errors["name"] = "Tên sản phẩm không được để trống."

        try:
            price = float(price_raw)
            if price <= 0:
                errors["price"] = "Giá phải lớn hơn 0."
        except (ValueError, TypeError):
            errors["price"] = "Giá phải là số hợp lệ."
            price = None

        if not errors:
            payload = {
                "name": name,
                "price": price,
                "material": material,
                "category": int(category) if category else None,
                "description": description,
                "image_url": image_url,
                "search_name": search_name,
            }
            try:
                r = requests.put(
                    f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/",
                    json=payload,
                    timeout=5,
                )
                if r.status_code == 200:
                    messages.success(request, f'Đã cập nhật sản phẩm "{name}" thành công.')
                    return redirect("admin_clothes")
                else:
                    errors["general"] = f"Lỗi từ clothes-service: {r.json()}"
            except Exception as e:
                errors["general"] = f"Lỗi kết nối: {e}"

    return render(request, "app/admin_clothing_form.html.j2", {
        "is_edit": True,
        "clothing_id": clothing_id,
        "clothing": clothing,
        "errors": errors,
        "values": values,
        "categories": categories,
        **_base_ctx(request),
    })


@require_POST
def admin_delete_clothing(request, clothing_id):
    """POST only: delete clothing item."""
    if not _require_admin(request):
        return redirect("admin_login")

    try:
        r = requests.delete(
            f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/",
            timeout=5,
        )
        if r.status_code == 204:
            messages.success(request, "Đã xóa sản phẩm thành công.")
        else:
            messages.error(request, f"Không thể xóa sản phẩm (HTTP {r.status_code}).")
    except Exception as e:
        messages.error(request, f"Lỗi kết nối: {e}")

    return redirect("admin_clothes")


@require_POST
def admin_add_clothing_variant(request, clothing_id):
    """Add a variant (size/color/stock) to a clothing item."""
    if not _require_admin(request):
        return redirect("admin_login")

    size = request.POST.get("size", "").strip()
    color = request.POST.get("color", "").strip()
    stock_raw = request.POST.get("stock", "0").strip()
    sku = request.POST.get("sku", "").strip()

    if not size or not color:
        messages.error(request, "Vui lòng chọn kích thước và màu sắc.")
        return redirect("admin_edit_clothing", clothing_id=clothing_id)

    try:
        stock = max(0, int(stock_raw))
    except (ValueError, TypeError):
        stock = 0

    if not sku:
        sku = f"CL-{clothing_id}-{size}-{color}"

    data, status_code, error = _safe_service_call(
        "post",
        f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/variants/",
        json={
            "size": size,
            "color": color,
            "stock": stock,
            "sku": sku,
        },
    )

    if status_code == 201:
        messages.success(request, "Đã thêm biến thể sản phẩm.")
    else:
        err_msg = "Không thể thêm biến thể."
        if data:
            err_msg = str(data.get("error", data))
        messages.error(request, err_msg)

    return redirect("admin_edit_clothing", clothing_id=clothing_id)


@require_POST
def admin_delete_clothing_variant(request, clothing_id, variant_id):
    """Delete a clothing variant."""
    if not _require_admin(request):
        return redirect("admin_login")

    data, status_code, error = _safe_service_call(
        "delete",
        f"{CLOTHES_SERVICE_URL}/clothes/{clothing_id}/variants/{variant_id}/",
    )

    if status_code == 204:
        messages.success(request, "Đã xóa biến thể.")
    else:
        messages.error(request, "Không thể xóa biến thể.")

    return redirect("admin_edit_clothing", clothing_id=clothing_id)
