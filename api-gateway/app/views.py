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

    ctx = _base_ctx(request)
    ctx["books"] = books
    return render(request, "app/home.html.j2", ctx)


def book_list(request):
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/", timeout=5)
        r.raise_for_status()
        books = r.json()
    except Exception:
        books = []

    ctx = _base_ctx(request)
    ctx["books"] = books
    ctx["books_json"] = json.dumps(books)
    return render(request, "app/books.html.j2", ctx)


def book_detail(request, book_id):
    try:
        r = requests.get(f"{BOOK_SERVICE_URL}/books/{book_id}/", timeout=5)
        r.raise_for_status()
        book = r.json()
    except Exception:
        book = None

    ctx = _base_ctx(request)
    ctx["book"] = book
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
#  Auth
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
    except Exception as e:
        messages.error(request, "Không thể kết nối tới dịch vụ giỏ hàng. Vui lòng thử lại.")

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
            # Lấy cart_count mới để cập nhật badge chính xác
            cart_count = _cart_item_count(customer_id)
            return JsonResponse({"ok": True, "cart_count": cart_count})
        else:
            return JsonResponse(
                {"ok": False, "error": f"cart-service lỗi {r.status_code}"},
                status=502,
            )
    except Exception as e:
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

    # Enrich with book info for the confirmation page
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

    # Clear the cart after successful checkout
    try:
        requests.delete(
            f"{CART_SERVICE_URL}/carts/{customer_id}/clear/",
            timeout=5,
        )
    except Exception:
        pass  # Non-fatal — order info is already captured

    # Giảm stock từng cuốn sách theo số lượng đã mua
    for item in enriched:
        book_id  = item.get("book_id")
        quantity = item.get("quantity", 1)
        if not book_id or quantity <= 0:
            continue
        try:
            requests.patch(
                f"{BOOK_SERVICE_URL}/books/{book_id}/",
                json={"reduce_stock": quantity},
                timeout=5,
            )
        except Exception:
            pass  # Non-fatal — stock update failure không chặn checkout

    return render(request, "app/checkout_success.html.j2", {
        "items": enriched,
        "total": total,
        "customer_id": customer_id,
        "customer_name": customer_name,
        **_base_ctx(request),
    })


# ─────────────────────────────────────────────
#  Admin Panel
# ─────────────────────────────────────────────

ADMIN_EMAIL    = "admin@booknest.vn"
ADMIN_PASSWORD = "admin123"


def _require_admin(request):
    """Return True if admin session is active."""
    return bool(request.session.get("is_admin"))


def admin_login(request):
    """GET: show login form. POST: validate credentials."""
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
            if email == ADMIN_EMAIL and password == ADMIN_PASSWORD:
                request.session["is_admin"] = True
                return redirect("admin_books")
            else:
                errors["general"] = "Email hoặc mật khẩu không đúng."

    return render(request, "app/admin_login.html.j2", {
        "errors": errors,
        "values": values,
        **_base_ctx(request),
    })


def admin_logout(request):
    """Remove admin session and redirect to home."""
    request.session.pop("is_admin", None)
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

    return render(request, "app/admin_books.html.j2", {
        "books": books,
        "error": error,
        **_base_ctx(request),
    })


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