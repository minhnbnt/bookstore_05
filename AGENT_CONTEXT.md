# BookNest — Tài liệu dự án đầy đủ cho AI Agent

> **Mục đích:** Tài liệu này mô tả toàn bộ kiến trúc, cấu trúc file, luồng dữ liệu, và các quyết định thiết kế của dự án `bookstore_05` để model AI có thể tiếp tục phát triển mà không cần đọc lại từng file.

---

## 1. Tổng quan kiến trúc

BookNest là một ứng dụng bán sách theo kiến trúc **microservices**, chạy bằng **Podman Compose** (tương thích Docker Compose). Giao diện người dùng hoàn toàn server-side render bằng **Django Templates** với Tailwind CSS (browser CDN).

```
┌─────────────────────────────────────────────┐
│              Browser (người dùng)            │
└────────────────────┬────────────────────────┘
                     │ HTTP :8000
┌────────────────────▼────────────────────────┐
│             api-gateway (Django)             │
│   Templates + Session Auth + AJAX endpoints  │
└──────┬──────────────┬───────────────┬────────┘
       │ :8001        │ :8002         │ :8003
┌──────▼──────┐ ┌─────▼──────┐ ┌─────▼──────────┐
│ book-service│ │cart-service│ │customer-service │
│  (DRF API)  │ │ (DRF API)  │ │  (DRF API)      │
└──────┬──────┘ └─────┬──────┘ └─────┬──────────┘
       │              │              │
       └──────────────┴──────────────┘
                      │
         ┌────────────▼────────────┐
         │   PostgreSQL :5432      │
         │  (1 server, 4 databases)│
         └─────────────────────────┘
```

### Databases (PostgreSQL 18, user: `postgres`, password: `postgres`)
| Database           | Service dùng      |
|--------------------|-------------------|
| `book_service_db`  | book-service      |
| `cart_service_db`  | cart-service      |
| `customer_service_db` | customer-service |
| `api_gateway_db`   | api-gateway       |

---

## 2. Cấu trúc thư mục

```
bookstore_05/
├── docker-compose.yml          # Podman/Docker Compose chính
├── AGENT_CONTEXT.md            # File này
├── find_covers.py              # Script tìm cover_i từ Open Library (lần 1)
├── find_covers_retry.py        # Script retry với tên tiếng Anh (lần 2)
│
├── postgres/
│   ├── init/                   # Chạy 1 lần khi volume postgres-data còn trống
│   │   └── 01_create_databases.sql   # Tạo 4 database
│   └── data/                   # Chạy THỦ CÔNG sau khi Django migrate xong
│       ├── 02_seed_books.sql         # Seed 24 đầu sách (có search_name)
│       └── 03_update_search_names.sql # UPDATE search_name (dự phòng nếu cần)
│
├── book-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── book_service/settings.py
│   └── app/
│       ├── models.py           # Model: Book
│       ├── serializers.py      # BookSerializer (fields = "__all__")
│       ├── views.py            # BookListCreate, BookDetail
│       ├── urls.py             # "" → list/create, "<pk>/" → detail
│       └── migrations/
│           ├── 0001_initial.py
│           └── 0002_add_search_name.py
│
├── cart-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── cart_service/settings.py
│   └── app/
│       ├── models.py           # Models: Cart, CartItem
│       ├── serializers.py
│       ├── views.py            # CartCreate, AddCartItem, CartItemDetail,
│       │                       #   ViewCart, ClearCart
│       └── urls.py
│
├── customer-service/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── customer_service/settings.py
│   └── app/
│       ├── models.py           # Model: Customer
│       ├── serializers.py
│       ├── views.py            # CustomerListCreate, CustomerLogin
│       └── urls.py
│
└── api-gateway/
    ├── Dockerfile
    ├── requirements.txt
    ├── manage.py
    ├── api_gateway/
    │   ├── settings.py
    │   └── urls.py             # Tất cả URL của UI
    ├── app/
    │   └── views.py            # Tất cả view logic của gateway
    └── templates/app/
        ├── base.html.j2        # Layout chính + Navbar + Toast + Cover Fetcher
        ├── home.html.j2
        ├── books.html.j2       # Danh sách sách + filter + search
        ├── book_detail.html.j2
        ├── cart.html.j2
        ├── checkout_success.html.j2
        ├── login.html.j2
        └── register.html.j2
```

> **Lưu ý quan trọng:** Các Dockerfile đều dùng `COPY . .` — code được **bake vào image**. Không có bind mount. Khi sửa code trên host, phải **rebuild image** (`podman compose build --no-cache <service>`) hoặc **copy thủ công vào container** (`podman cp`) để có hiệu lực ngay mà không rebuild.

---

## 3. Khởi động & quản lý

### Lệnh thường dùng
```bash
# Khởi động toàn bộ
podman compose up -d

# Xem trạng thái
podman ps --format "{{.Names}} {{.Status}}"

# Xem log
podman logs bookstore_05-book-service-1

# Rebuild 1 service (sau khi sửa code)
podman compose build --no-cache book-service
podman compose up -d book-service

# Copy file vào container đang chạy (không cần rebuild)
podman cp <local_file> bookstore_05-<service>-1:<container_path>

# Chạy lệnh trong container
podman exec bookstore_05-book-service-1 python manage.py migrate

# Truy vấn DB trực tiếp
podman exec bookstore_05-postgres-1 psql -U postgres -d book_service_db -c "SELECT * FROM app_book;"
```

### Reset hoàn toàn (xóa data)
```bash
podman compose down
podman stop bookstore_05-postgres-1
podman rm -f <container_id_dùng_volume>
podman volume rm bookstore_05_postgres-data
podman compose build --no-cache   # rebuild tất cả image
podman compose up -d              # khởi động lại, init scripts sẽ chạy
```

> **Cơ chế init scripts:** PostgreSQL chỉ chạy các file trong `/docker-entrypoint-initdb.d/` (mount từ `./postgres/init/`) **một lần duy nhất** khi thư mục data còn trống. Sau đó dù restart container bao nhiêu lần cũng không chạy lại. Để chạy lại → xóa volume.
>
> **Tại sao seed không nằm trong `init/`?** Vì `initdb` chạy trước khi Django migrate — lúc đó bảng `app_book` chưa tồn tại nên INSERT sẽ lỗi. Vì vậy seed data được đặt trong `postgres/data/` và phải chạy thủ công **sau** khi tất cả service đã migrate xong.

### Seed data workflow (sau khi khởi động lần đầu hoặc reset)
```bash
# Bước 1: Khởi động toàn bộ (để các service tự migrate)
podman compose up -d

# Bước 2: Chờ tất cả service healthy, rồi chạy seed
podman cp postgres/data/02_seed_books.sql bookstore_05-postgres-1:/tmp/
podman exec bookstore_05-postgres-1 psql -U postgres -f /tmp/02_seed_books.sql

# (Tuỳ chọn) Nếu cần update search_name riêng
podman cp postgres/data/03_update_search_names.sql bookstore_05-postgres-1:/tmp/
podman exec bookstore_05-postgres-1 psql -U postgres -f /tmp/03_update_search_names.sql
```

### Migration workflow (thêm field mới)
1. Sửa `models.py` trên host
2. Copy vào container: `podman cp book-service/app/models.py bookstore_05-book-service-1:/app/app/models.py`
3. Tạo migration: `podman exec bookstore_05-book-service-1 python manage.py makemigrations app --name <tên>`
4. Chạy migration: `podman exec bookstore_05-book-service-1 python manage.py migrate`
5. Copy migration file ra host: `podman cp bookstore_05-book-service-1:/app/app/migrations/<file>.py book-service/app/migrations/`
6. Rebuild image để lần sau không mất: `podman compose build --no-cache book-service`

---

## 4. Các service và API

### 4.1 book-service (port 8001 nội bộ: 8000)

**Models:**
```python
class Book(models.Model):
    title       = CharField(max_length=255)
    author      = CharField(max_length=255)
    price       = DecimalField(max_digits=10, decimal_places=2)
    stock       = IntegerField()
    search_name = CharField(max_length=255, blank=True, default='')
    # search_name: tên tiếng Anh/ASCII để tìm bìa trên Open Library
    # Ví dụ: "The Alchemist Paulo Coelho", "1984 George Orwell"
```

**API Endpoints (prefix: `http://book-service:8000/books/`):**
| Method | URL        | Mô tả              |
|--------|------------|--------------------|
| GET    | `/books/`  | Lấy toàn bộ sách  |
| POST   | `/books/`  | Tạo sách mới       |
| GET    | `/books/<pk>/` | Lấy 1 sách     |

**Response mẫu:**
```json
{
  "id": 1,
  "title": "Mắt Biếc",
  "author": "Nguyễn Nhật Ánh",
  "price": "72000.00",
  "stock": 30,
  "search_name": "Mat Biec Nguyen Nhat Anh"
}
```

### 4.2 cart-service (port 8002 nội bộ: 8000)

**Models:**
```python
class Cart(models.Model):
    customer_id = IntegerField()  # FK logic (không FK thật) tới customer

class CartItem(models.Model):
    cart     = ForeignKey(Cart, on_delete=CASCADE)
    book_id  = IntegerField()     # FK logic tới book
    quantity = IntegerField()
```

**API Endpoints (prefix: `http://cart-service:8000/carts/`):**
| Method | URL                          | Mô tả                                          |
|--------|------------------------------|------------------------------------------------|
| POST   | `/carts/`                    | Get-or-create cart cho customer `{customer_id}` |
| GET    | `/carts/<customer_id>/`      | Xem giỏ hàng (trả về list CartItem)           |
| DELETE | `/carts/<customer_id>/clear/`| Xóa toàn bộ items (dùng sau checkout)         |
| POST   | `/carts/items/`              | Thêm sách vào giỏ (merge nếu đã có)           |
| PATCH  | `/carts/items/<item_id>/`    | Cập nhật số lượng (nếu qty<=0 thì xóa)        |
| DELETE | `/carts/items/<item_id>/`    | Xóa item                                       |

**Payload AddCartItem:**
```json
{ "customer_id": 1, "book_id": 5, "quantity": 1 }
```

**Hành vi đặc biệt:**
- `CartCreate` dùng `get_or_create` — không tạo duplicate cart
- `ViewCart` dùng `filter().first()` (không `get()`) để tránh `MultipleObjectsReturned`
- `ViewCart` tự heal: nếu có duplicate cart, merge items vào cart đầu tiên rồi xóa các cart thừa
- `AddCartItem` merge quantity nếu `book_id` đã có trong cart

### 4.3 customer-service (port 8003 nội bộ: 8000)

**Models:**
```python
class Customer(models.Model):
    name          = CharField(max_length=255)
    email         = EmailField(unique=True)
    password_hash = CharField(max_length=255, default='')
    # Dùng Django's make_password / check_password (PBKDF2)
```

**API Endpoints (prefix: `http://customer-service:8000/customers/`):**
| Method | URL                   | Mô tả                              |
|--------|-----------------------|------------------------------------|
| GET    | `/customers/`         | Lấy danh sách customers            |
| POST   | `/customers/`         | Đăng ký (tự tạo cart qua cart-service) |
| POST   | `/customers/login/`   | Đăng nhập, trả về `{id, name, email}` |

**Hành vi đăng ký:** Sau khi tạo Customer, tự động gọi `POST /carts/` để tạo cart cho customer mới.

### 4.4 api-gateway (port 8000, UI chính)

**URL patterns:**
| URL                                   | View                     | Mô tả                        |
|---------------------------------------|--------------------------|------------------------------|
| `/`                                   | `home`                   | Trang chủ                    |
| `/books/`                             | `book_list`              | Danh sách sách               |
| `/books/<id>/`                        | `book_detail`            | Chi tiết sách                |
| `/cart/<customer_id>/`                | `view_cart`              | Giỏ hàng                     |
| `/register/`                          | `register`               | Đăng ký                      |
| `/login/`                             | `login`                  | Đăng nhập                    |
| `/logout/`                            | `logout`                 | Đăng xuất                    |
| `/books/<id>/add-to-cart/`            | `add_to_cart`            | Thêm vào giỏ (redirect)      |
| `/books/<id>/add-to-cart/ajax/`       | `add_to_cart_ajax`       | Thêm vào giỏ (JSON/AJAX)     |
| `/cart/update/<item_id>/ajax/`        | `update_cart_item_ajax`  | Cập nhật qty (JSON/AJAX)     |
| `/cart/remove/<item_id>/ajax/`        | `remove_from_cart_ajax`  | Xóa item (JSON/AJAX)         |
| `/checkout/`                          | `checkout`               | Thanh toán (xóa cart)        |

**Session keys:**
- `customer_id` — ID của customer đang đăng nhập
- `customer_name` — Tên hiển thị

**Helper functions trong views.py:**
- `_current_customer(request)` → `(id, name)` hoặc `(None, None)`
- `_require_login(request)` → `bool`
- `_get_or_create_cart_id(customer_id)` → `cart.id` hoặc `None`
- `_cart_item_count(customer_id)` → `int` (tổng quantity)
- `_base_ctx(request)` → `dict` với `customer_id`, `customer_name`, `cart_count`

**Context truyền vào template:**
- Tất cả template đều nhận: `customer_id`, `customer_name`, `cart_count`
- `books.html.j2` thêm: `books` (list), `books_json` (JSON string cho JS)
- `cart.html.j2` thêm: `items` (enriched với `book` và `subtotal`), `total`

---

## 5. Frontend (Templates)

### Template engine
- **Jinja2-style** nhưng thực ra là **Django Template Language** (DTL) — file `.html.j2` là quy ước đặt tên, không phải Jinja2 thật
- Tất cả template extends `base.html.j2`
- Template loader: `django.template.loaders.filesystem.Loader` từ `templates/`

### Styling
- **Tailwind CSS** dùng browser CDN (`@tailwindcss/browser@4`) — không cần build step
- Custom CSS viết trong `<style type="text/tailwindcss">` — Tailwind browser build sẽ xử lý
- **Không có file CSS riêng** — toàn bộ style inline trong template

### Design system (định nghĩa trong `base.html.j2`)
| Class | Mô tả |
|-------|-------|
| `.glass` | Card kính mờ (backdrop-filter blur) dùng cho section |
| `.glass-card` | Card kính nhỏ hơn, có hover effect translateY |
| `.gradient-text` | Text gradient tím → hồng → cyan |
| `.btn-primary` | Button gradient tím-hồng |
| `.btn-cta` | Button gradient cyan |
| `.btn-ghost` | Button viền tím trong suốt |
| `.badge` | Base badge |
| `.badge-purple/pink/cyan/red/green` | Badge nền sáng (dùng trên nền trắng) |
| `.badge-solid-green/pink/red/purple/amber/slate` | Badge đặc (dùng đè lên ảnh) |
| `.mesh-bg` | Background gradient mesh tím-hồng |
| `.navbar` | Fixed navbar có glass effect |
| `.page-content` | `padding-top: 5.5rem` (bù cho fixed navbar) |

**Font:**
- Heading: `Roboto Slab` (serif, var `--font-heading`)
- Body: `Roboto` (sans-serif, var `--font-body`)

**Màu chủ đạo:**
- Primary: `#7C3AED` (tím)
- Secondary: `#EC4899` (hồng)
- CTA: `#06B6D4` (cyan)
- Text: `#1E1B4B` (tím đậm)
- Muted: `#6B7280` (xám)
- Background: `#FAF5FF` (tím rất nhạt)

### Toast system (global, trong `base.html.j2`)
```javascript
// Gọi từ bất kỳ trang nào
window.BookNest.showToast(title, body, type)
// type: 'success' | 'error' | 'info'  (default: 'success')
window.BookNest.hideToast()
```
- DOM element: `#bn-toast` (fixed, top-right)
- Django messages tự động pipe vào toast qua script đọc `#django-messages-data`
- Auto-hide sau 3800ms

### Cover Fetcher (client-side, trong `base.html.j2`)
Tự động chạy sau DOM ready, tìm tất cả `img[data-cover-title]` và resolve cover từ Open Library.

**Cách dùng trong template:**
```html
<img
  data-cover-title="{{ book.title }}"
  data-cover-author="{{ book.author }}"
  data-cover-search="{{ book.search_name }}"  {# ưu tiên khi có #}
  alt="Bìa sách {{ book.title }}"
  style="opacity: 0;"
/>
<div class="cover-fallback">...</div>  {# ẩn đi khi cover load xong #}
```

**Logic ưu tiên:**
1. Nếu có `data-cover-search` → dùng làm query `q=<search_name>` gọi Open Library Search API (bỏ qua transliterate)
2. Nếu không → transliterate `title` + `author` sang ASCII rồi dùng `title=` + `author=`

**Cache:** `sessionStorage` với prefix `bncover_v3:` (bump version khi thay đổi logic)

**API gọi:**
- Search: `https://openlibrary.org/search.json?q=...&limit=1&fields=cover_i,cover_edition_key,title`
- Cover: `https://covers.openlibrary.org/b/id/<cover_i>-L.jpg` hoặc `/b/olid/<olid>-L.jpg`

**Stagger:** 100ms/img để tránh rate-limit Open Library

---

## 6. Dữ liệu sách (24 đầu sách)

| ID | Tiêu đề | Tác giả | search_name (Open Library query) |
|----|---------|---------|----------------------------------|
| 1  | Mắt Biếc | Nguyễn Nhật Ánh | Mat Biec Nguyen Nhat Anh |
| 2  | Tôi Thấy Hoa Vàng Trên Cỏ Xanh | Nguyễn Nhật Ánh | The Yellow Flowers on the Green Grass Nguyen Nhat Anh |
| 3  | Cho Tôi Xin Một Vé Đi Tuổi Thơ | Nguyễn Nhật Ánh | A Ticket to Childhood Nguyen Nhat Anh |
| 4  | Số Đỏ | Vũ Trọng Phụng | Dumb Luck Vu Trong Phung |
| 5  | Chí Phèo | Nam Cao | Chi Pheo Nam Cao |
| 6  | Nhà Giả Kim | Paulo Coelho | The Alchemist Paulo Coelho |
| 7  | Hoàng Tử Bé | Antoine de Saint-Exupéry | The Little Prince Antoine de Saint-Exupery |
| 8  | Không Gia Đình | Hector Malot | Nobody's Boy Hector Malot |
| 9  | Cây Cam Ngọt Của Tôi | José Mauro de Vasconcelos | My Sweet Orange Tree Jose Mauro de Vasconcelos |
| 10 | Bố Già | Mario Puzo | The Godfather Mario Puzo |
| 11 | 1984 | George Orwell | 1984 George Orwell |
| 12 | The Great Gatsby | F. Scott Fitzgerald | The Great Gatsby F. Scott Fitzgerald |
| 13 | Harry Potter và Hòn Đá Phù Thủy | J.K. Rowling | Harry Potter and the Philosopher's Stone J.K. Rowling |
| 14 | Sherlock Holmes Toàn Tập | Arthur Conan Doyle | The Complete Sherlock Holmes Arthur Conan Doyle |
| 15 | Dune | Frank Herbert | Dune Frank Herbert |
| 16 | Đắc Nhân Tâm | Dale Carnegie | How to Win Friends and Influence People Dale Carnegie |
| 17 | Atomic Habits | James Clear | Atomic Habits James Clear |
| 18 | Tư Duy Nhanh Và Chậm | Daniel Kahneman | Thinking Fast and Slow Daniel Kahneman |
| 19 | Sapiens: Lược Sử Loài Người | Yuval Noah Harari | Sapiens A Brief History of Humankind Yuval Noah Harari |
| 20 | Đừng Bao Giờ Đi Ăn Một Mình | Keith Ferrazzi | Never Eat Alone Keith Ferrazzi |
| 21 | Clean Code | Robert C. Martin | Clean Code Robert C. Martin |
| 22 | The Pragmatic Programmer | Andrew Hunt | The Pragmatic Programmer Andrew Hunt |
| 23 | Design Patterns | Gang of Four | Design Patterns Elements of Reusable Object-Oriented Software Erich Gamma |
| 24 | The Art of War | Tôn Tử | The Art of War Sun Tzu |

---

## 7. Luồng nghiệp vụ chính

### Đăng ký
```
Browser → POST /register/ → api-gateway
  → POST http://customer-service/customers/ (tạo customer, hash password)
    → POST http://cart-service/carts/ (tạo cart cho customer mới)
  → session["customer_id"] = id, session["customer_name"] = name
  → redirect /
```

### Đăng nhập
```
Browser → POST /login/ → api-gateway
  → POST http://customer-service/customers/login/ (check password hash)
  → session["customer_id"] = id, session["customer_name"] = name
  → redirect next hoặc /
```

### Thêm vào giỏ (AJAX — books list)
```
Browser → POST /books/<id>/add-to-cart/ajax/ (fetch JSON)
  → api-gateway → POST http://cart-service/carts/items/
    { customer_id, book_id, quantity }
  → cart-service get_or_create cart, merge qty nếu book đã có
  → api-gateway gọi lại GET /carts/<id>/ để đếm cart_count
  → JSON { ok: true, cart_count: N }
  → JS cập nhật badge navbar, hiện toast
```

### Thêm vào giỏ (form redirect — book detail)
```
Browser → POST /books/<id>/add-to-cart/ → api-gateway
  → POST http://cart-service/carts/items/
  → messages.success(...)
  → redirect /books/<id>/
```

### Xem giỏ hàng
```
Browser → GET /cart/<customer_id>/ → api-gateway
  → GET http://cart-service/carts/<customer_id>/ (list CartItems)
  → Với mỗi item: GET http://book-service/books/<book_id>/ (lấy thông tin sách)
  → Render cart.html.j2 với enriched items + total
  → Cover ảnh bìa resolve client-side qua JS (không server-side)
```

### Checkout
```
Browser → POST /checkout/ → api-gateway
  → GET cart items + enrich với book info
  → DELETE http://cart-service/carts/<id>/clear/ (xóa toàn bộ items)
  → Render checkout_success.html.j2 (không redirect, hiện kết quả)
```

---

## 8. AJAX Cart API (JSON responses)

### `POST /books/<id>/add-to-cart/ajax/`
**Response thành công:**
```json
{ "ok": true, "cart_count": 3 }
```
**Response lỗi:**
```json
{ "ok": false, "error": "login_required" }   // 401
{ "ok": false, "error": "cart-service lỗi 502" }  // 502
```

### `POST /cart/update/<item_id>/ajax/`
**Body:** `quantity=<int>`
**Response:**
```json
{
  "ok": true,
  "deleted": false,
  "quantity": 2,
  "item_subtotal": 144000.0,
  "grand_total": 289000.0,
  "cart_count": 3
}
```

### `POST /cart/remove/<item_id>/ajax/`
**Response:**
```json
{
  "ok": true,
  "grand_total": 145000.0,
  "cart_count": 2,
  "items_left": 2
}
```

---

## 9. Các vấn đề đã biết & giải pháp

| Vấn đề | Nguyên nhân | Giải pháp đã áp dụng |
|--------|-------------|----------------------|
| `MultipleObjectsReturned` trong ViewCart | Có duplicate Cart cho cùng customer_id | Dùng `filter().first()` + healing loop |
| Cover không load (cache null cũ) | sessionStorage cache version cũ lưu `null` | Bump `CACHE_PREFIX` lên `bncover_v3:` |
| `img.onload` không fire khi ảnh cached | Browser không re-fire event nếu `src` đã cached | Gán `onload`/`onerror` trước `src`, check `img.complete` sau |
| Tiếng Việt không tìm được trên Open Library | Unicode không được nhận dạng | Thêm field `search_name` (tên ASCII/tiếng Anh) vào DB |
| Init scripts không chạy lại sau restart | Postgres chỉ chạy initdb khi volume trống | Phải xóa volume `bookstore_05_postgres-data` để reset |
| Seed lỗi "relation does not exist" | Seed chạy trước Django migrate | Seed nằm trong `postgres/data/`, chạy thủ công sau `podman compose up -d` |
| Code sửa trên host không có hiệu lực | Image được bake, không có bind mount | `podman cp` hoặc `podman compose build --no-cache` |

---

## 10. Stack & dependencies chính

| Thành phần | Phiên bản / Gói |
|-----------|-----------------|
| Python | 3.14-slim (Docker image) |
| Django (api-gateway) | 5.x |
| Django (các service) | 6.x |
| djangorestframework | latest trong requirements.txt |
| requests | dùng để gọi inter-service |
| psycopg2-binary | PostgreSQL adapter |
| Tailwind CSS | `@tailwindcss/browser@4` (CDN, không build) |
| transliteration | `2.6.1` (jsDelivr CDN) — chuyển Unicode → ASCII |
| PostgreSQL | 18-alpine |
| pgAdmin | 4 v9 (port 8080, email: minhnbnt@example.com, pass: 12345678) |

---

## 11. Thứ tự ưu tiên khi debug

1. **Container chạy không?** → `podman ps --format "{{.Names}} {{.Status}}"`
2. **Log service lỗi?** → `podman logs bookstore_05-<service>-1`
3. **DB có data không?** → `podman exec bookstore_05-postgres-1 psql -U postgres -d book_service_db -c "SELECT count(*) FROM app_book;"`
4. **Schema đúng không?** → `psql ... -c "\d app_book"`
5. **API trả về gì?** → `podman exec bookstore_05-api-gateway-1 python -c "import requests; print(requests.get('http://book-service:8000/books/').json()[:1])"`
6. **Cover không hiện?** → Mở DevTools → Network → xem request đến `openlibrary.org`; Console → xem log `[BookNest]`; Application → SessionStorage → kiểm tra cache `bncover_v3:*`
