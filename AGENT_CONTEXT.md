# BookNest — Tài liệu dự án đầy đủ cho AI Agent

> **Mục đích:** Tài liệu này mô tả toàn bộ kiến trúc, cấu trúc file, luồng dữ liệu, và các quyết định thiết kế của dự án `bookstore_05` để model AI có thể tiếp tục phát triển mà không cần đọc lại từng file.

---

## 1. Tổng quan kiến trúc

BookNest là một ứng dụng bán sách và quần áo theo kiến trúc **microservices** (13 services), chạy bằng **Podman Compose** (tương thích Docker Compose). Giao diện người dùng hoàn toàn server-side render bằng **Django Templates** với Tailwind CSS (browser CDN).

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Browser / Client                                │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │ HTTP :8000
┌──────────────────────────────▼──────────────────────────────────────────┐
│                          api-gateway                                     │
│          Django Templates + Session Auth + AJAX endpoints                │
│          Điều phối tất cả request, không chứa business logic             │
└───┬──────────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
    │          │          │          │          │          │
    ▼          ▼          ▼          ▼          ▼          ▼
staff      manager    customer   catalog     book       cart
service    service    service    service    service    service
:8008      :8009      :8003      :8004      :8001      :8002
    │                                          │          │
    │                              ┌───────────┘          │
    │                              ▼                      ▼
    │                        order-service ←────── ship-service
    │                           :8005                :8007
    │                              │
    │                              ▼
    │                         pay-service
    │                           :8006
    ▼
comment-rate-service (:8010)
    │
    ▼
recommender-ai-service (:8011)

clothes-service (:8012)

     ┌───────────────────────────────────────┐
     │        PostgreSQL :5432                │
     │   (1 server, 13 databases)            │
     └───────────────────────────────────────┘
```

### Databases (PostgreSQL 18, user: `postgres`, password: `postgres`)

| Database                  | Service dùng            |
|---------------------------|-------------------------|
| `book_service_db`         | book-service            |
| `cart_service_db`         | cart-service            |
| `customer_service_db`     | customer-service        |
| `api_gateway_db`          | api-gateway             |
| `catalog_service_db`      | catalog-service         |
| `order_service_db`        | order-service           |
| `pay_service_db`          | pay-service             |
| `ship_service_db`         | ship-service            |
| `staff_service_db`        | staff-service           |
| `manager_service_db`      | manager-service         |
| `comment_rate_service_db` | comment-rate-service    |
| `recommender_service_db`  | recommender-ai-service  |
| `clothes_service_db`     | clothes-service        |

---

## 2. Cấu trúc thư mục

```
bookstore_05/
├── compose.yml                  # 13 services + postgres + pgadmin
├── MIGRATION_PLAN.md            # Kế hoạch mở rộng microservices
├── AGENT_CONTEXT.md             # Tài liệu này
├── .gitignore
│
├── api-gateway/                 # UI chính — Django Templates (Jinja2)
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── manage.py
│   ├── api_gateway/             # Django project config
│   │   ├── settings.py
│   │   ├── urls.py              # Tất cả routes cho UI + admin panel
│   │   ├── wsgi.py
│   │   └── asgi.py
│   ├── app/
│   │   └── views.py             # Toàn bộ view functions, gọi HTTP đến services
│   └── templates/app/           # Jinja2 templates (.html.j2)
│       ├── base.html.j2
│       ├── home.html.j2
│       ├── books.html.j2
│       ├── book_detail.html.j2
│       ├── cart.html.j2
│       ├── login.html.j2
│       ├── register.html.j2
│       ├── checkout_success.html.j2
│       ├── orders.html.j2
│       ├── order_detail.html.j2
│       ├── order_track.html.j2
│       ├── profile.html.j2
│       ├── admin_login.html.j2
│       ├── admin_books.html.j2
│       ├── admin_book_form.html.j2
│       ├── admin_orders.html.j2
│       ├── admin_order_detail.html.j2
│       ├── admin_staff.html.j2
│       ├── admin_managers.html.j2
│       ├── admin_categories.html.j2
│       └── admin_catalog_book.html.j2
│
├── book-service/                # Quản lý kho hàng (inventory)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── book_service/settings.py
│   └── app/
│       ├── models.py            # Book, StockLog
│       ├── serializers.py       # BookSerializer, StockLogSerializer
│       ├── views.py             # CRUD + stock endpoints
│       ├── urls.py
│       └── migrations/          # 0001, 0002 (search_name), 0003 (is_available, StockLog)
│
├── cart-service/                # Giỏ hàng tạm thời
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── cart_service/settings.py
│   └── app/
│       ├── models.py            # Cart, CartItem (+ added_at, unit_price)
│       ├── views.py             # CartCreate, AddCartItem, ViewCart, ClearCart...
│       ├── urls.py
│       └── migrations/          # 0001, 0002 (added_at, unit_price)
│
├── customer-service/            # Tài khoản khách hàng + địa chỉ
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── customer_service/settings.py
│   └── app/
│       ├── models.py            # Customer, CustomerAddress, CustomerToken
│       ├── views.py             # CRUD + addresses + login/verify
│       ├── urls.py
│       └── migrations/          # 0001, 0002, 0003 (CustomerAddress, CustomerToken)
│
├── catalog-service/             # Danh mục, thể loại, metadata sách
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── catalog_service/settings.py
│   └── app/
│       ├── models.py            # Category, Tag, BookCatalog
│       ├── views.py             # CRUD categories/tags/catalog
│       ├── urls.py              # catalog/books/ routes
│       ├── category_urls.py     # categories/ routes
│       ├── tag_urls.py          # tags/ routes
│       └── migrations/
│
├── order-service/               # Vòng đời đơn hàng (checkout → delivery)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── order_service/settings.py
│   └── app/
│       ├── models.py            # Order, OrderItem, OrderStatusLog
│       ├── views.py             # Checkout + CRUD + status updates
│       ├── urls.py
│       └── migrations/
│
├── pay-service/                 # Thanh toán (COD / gateway)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── pay_service/settings.py
│   └── app/
│       ├── models.py            # Payment, Refund
│       ├── views.py             # CRUD + confirm + refund + webhook
│       ├── urls.py
│       └── migrations/
│
├── ship-service/                # Vận chuyển & tracking
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── ship_service/settings.py
│   └── app/
│       ├── models.py            # Shipment, ShipmentLog
│       ├── views.py             # CRUD + status + tracking + assign
│       ├── urls.py
│       └── migrations/
│
├── staff-service/               # Tài khoản nhân viên (auth + CRUD)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── staff_service/settings.py
│   └── app/
│       ├── models.py            # Staff, StaffSession
│       ├── views.py             # CRUD + login/logout/verify
│       ├── urls.py
│       └── migrations/
│
├── manager-service/             # Tài khoản quản lý (auth + CRUD)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── manager_service/settings.py
│   └── app/
│       ├── models.py            # Manager, ManagerSession
│       ├── views.py             # CRUD + login/logout/verify
│       ├── urls.py
│       └── migrations/
│
├── comment-rate-service/        # Đánh giá & bình luận
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── comment_rate_service/settings.py
│   └── app/
│       ├── models.py            # Review, ReviewHelpful, BookRatingSummary
│       ├── views.py             # CRUD reviews + helpful + rating
│       ├── review_urls.py       # /reviews/ routes
│       ├── rating_urls.py       # /ratings/ routes
│       └── migrations/
│
├── recommender-ai-service/      # Gợi ý sách (simple collaborative filtering)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── recommender_service/settings.py
│   └── app/
│       ├── models.py            # UserBehavior, RecommendationCache, SimilarBooks
│       ├── views.py             # Recommendations + trending + events
│       ├── recommend_urls.py    # /recommend/ routes
│       ├── event_urls.py        # /events/ routes
│       └── migrations/
│
├── clothes-service/             # Quản lý quần áo (size, color, stock)
│   ├── Dockerfile / requirements.txt / manage.py
│   ├── clothes_service/settings.py
│   └── app/
│       ├── models.py            # ClothingCategory, ClothingItem, ClothingVariant, StockLog
│       ├── serializers.py       # Full serializers
│       ├── views.py             # CRUD + stock management
│       ├── urls.py
│       └── migrations/
│
├── postgres/
│   ├── init/
│   │   └── 01_create_databases.sql    # CREATE DATABASE × 12
│   └── data/
│       ├── 02_seed_books.sql          # 24 đầu sách
│       ├── 03_update_search_names.sql # search_name cho cover fetcher
│       └── 04_seed_manager.sql        # Manager admin@booknest.vn / admin123
│
└── design-system/               # Tài liệu thiết kế UI
```

---

## 3. Khởi động & quản lý

### Lệnh thường dùng

```bash
# Khởi động tất cả services
podman compose up -d --build

# Xem logs
podman compose logs -f api-gateway
podman compose logs -f order-service pay-service ship-service

# Restart 1 service
podman compose restart api-gateway

# Xem trạng thái
podman compose ps

# Kiểm tra file compose hợp lệ
podman compose -f compose.yml config --quiet
```

### Reset hoàn toàn (xóa data)

```bash
podman compose down
podman volume rm bookstore_05_postgres-data
podman compose up -d --build
```

### Seed data workflow (sau khi khởi động lần đầu hoặc reset)

```bash
# Đợi services migrate xong (khoảng 15-30s)

# Seed sách
podman exec -i bookstore_05-postgres-1 \
  psql -U postgres -d book_service_db < postgres/data/02_seed_books.sql

# Cập nhật search_name
podman exec -i bookstore_05-postgres-1 \
  psql -U postgres -d book_service_db < postgres/data/03_update_search_names.sql

# Seed manager admin account
podman exec -i bookstore_05-postgres-1 \
  psql -U postgres -d manager_service_db < postgres/data/04_seed_manager.sql
```

### Migration workflow (thêm field mới)

```bash
# Ví dụ: book-service thêm field
podman exec bookstore_05-book-service-1 python manage.py makemigrations
podman exec bookstore_05-book-service-1 python manage.py migrate
```

---

## 4. Ports

| Service                  | Port ngoài | Port container | Docker hostname         |
|--------------------------|-----------|----------------|-------------------------|
| api-gateway              | 8000      | 8000           | `api-gateway`           |
| book-service             | 8001      | 8000           | `book-service`          |
| cart-service             | 8002      | 8000           | `cart-service`          |
| customer-service         | 8003      | 8000           | `customer-service`      |
| catalog-service          | 8004      | 8000           | `catalog-service`       |
| order-service            | 8005      | 8000           | `order-service`         |
| pay-service              | 8006      | 8000           | `pay-service`           |
| ship-service             | 8007      | 8000           | `ship-service`          |
| staff-service            | 8008      | 8000           | `staff-service`         |
| manager-service          | 8009      | 8000           | `manager-service`       |
| comment-rate-service     | 8010      | 8000           | `comment-rate-service`  |
| recommender-ai-service   | 8011      | 8000           | `recommender-ai-service`|
| clothes-service           | 8012      | 8000           | `clothes-service`        |
| PostgreSQL               | 5432      | 5432           | `postgres`              |
| pgAdmin                  | 8080      | 80             | `pgadmin4`              |

---

## 5. Các service và API

### 5.1 book-service (port 8001)

**Trách nhiệm:** Quản lý kho hàng (inventory): sách, giá, stock, trạng thái bán.

**Models:**
```python
class Book(models.Model):
    title        = CharField(max_length=255)
    author       = CharField(max_length=255)
    price        = DecimalField(max_digits=10, decimal_places=2)
    stock        = IntegerField()
    search_name  = CharField(max_length=255, blank=True, default='')
    is_available = BooleanField(default=True)
    created_at   = DateTimeField(auto_now_add=True)
    updated_at   = DateTimeField(auto_now=True)

class StockLog(models.Model):
    book         = ForeignKey(Book, on_delete=CASCADE, related_name='stock_logs')
    delta        = IntegerField()           # +N restock, -N order
    reason       = CharField(max_length=100) # 'order', 'restock', 'adjustment'
    reference_id = IntegerField(null=True)   # order_id if reason='order'
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/books/` | Danh sách tất cả sách |
| POST   | `/books/` | Thêm sách mới |
| GET    | `/books/<pk>/` | Chi tiết sách |
| PUT    | `/books/<pk>/` | Cập nhật toàn bộ |
| PATCH  | `/books/<pk>/` | `reduce_stock` hoặc set `stock` |
| DELETE | `/books/<pk>/` | Xóa sách |
| GET    | `/books/<pk>/stock/` | Lấy stock hiện tại |
| POST   | `/books/<pk>/stock/restock/` | Nhập thêm hàng |
| GET    | `/books/<pk>/stock/logs/` | Lịch sử xuất nhập kho |
| PATCH  | `/books/<pk>/availability/` | Ẩn/hiện sách |

**Dữ liệu sách (24 đầu sách — xem `postgres/data/02_seed_books.sql`):**
| ID | Tiêu đề | Tác giả | Giá | Stock |
|----|---------|---------|-----|-------|
| 1 | Mắt Biếc | Nguyễn Nhật Ánh | 72000 | 30 |
| 2 | Tôi Thấy Hoa Vàng Trên Cỏ Xanh | Nguyễn Nhật Ánh | 78000 | 35 |
| 3 | Cho Tôi Xin Một Vé Đi Tuổi Thơ | Nguyễn Nhật Ánh | 68000 | 20 |
| 4 | Số Đỏ | Vũ Trọng Phụng | 55000 | 14 |
| 5 | Chí Phèo | Nam Cao | 48000 | 18 |
| 6 | Nhà Giả Kim | Paulo Coelho | 89000 | 25 |
| 7 | Hoàng Tử Bé | Antoine de Saint-Exupéry | 55000 | 42 |
| 8 | Không Gia Đình | Hector Malot | 65000 | 22 |
| 9 | Cây Cam Ngọt Của Tôi | José Mauro de Vasconcelos | 82000 | 28 |
| 10 | Bố Già | Mario Puzo | 145000 | 11 |
| 11 | 1984 | George Orwell | 95000 | 7 |
| 12 | The Great Gatsby | F. Scott Fitzgerald | 85000 | 6 |
| 13 | Harry Potter và Hòn Đá Phù Thủy | J.K. Rowling | 139000 | 50 |
| 14 | Sherlock Holmes Toàn Tập | Arthur Conan Doyle | 199000 | 9 |
| 15 | Dune | Frank Herbert | 135000 | 18 |
| 16 | Đắc Nhân Tâm | Dale Carnegie | 75000 | 3 |
| 17 | Atomic Habits | James Clear | 110000 | 0 ❌ |
| 18 | Tư Duy Nhanh Và Chậm | Daniel Kahneman | 120000 | 12 |
| 19 | Sapiens: Lược Sử Loài Người | Yuval Noah Harari | 150000 | 8 |
| 20 | Đừng Bao Giờ Đi Ăn Một Mình | Keith Ferrazzi | 98000 | 16 |
| 21 | Clean Code | Robert C. Martin | 185000 | 2 |
| 22 | The Pragmatic Programmer | Andrew Hunt | 200000 | 5 |
| 23 | Design Patterns | Gang of Four | 250000 | 4 |
| 24 | The Art of War | Tôn Tử | 45000 | 60 |

> **Lưu ý:** Sách #17 (Atomic Habits) có `stock=0, is_available=FALSE` — dùng để test trạng thái hết hàng.

---

### 5.2 cart-service (port 8002)

**Trách nhiệm:** Quản lý giỏ hàng tạm thời. Không xử lý checkout.

**Models:**
```python
class Cart(models.Model):
    customer_id = IntegerField()

class CartItem(models.Model):
    cart       = ForeignKey(Cart, on_delete=CASCADE)
    book_id    = IntegerField()
    quantity   = IntegerField()
    added_at   = DateTimeField(auto_now_add=True)
    unit_price = DecimalField(max_digits=10, decimal_places=2, null=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST   | `/carts/` | Tạo/lấy cart (get_or_create) |
| POST   | `/carts/items/` | Thêm item (merge quantity nếu đã có) |
| PATCH  | `/carts/items/<item_id>/` | Cập nhật quantity |
| DELETE | `/carts/items/<item_id>/` | Xóa item |
| GET    | `/carts/<customer_id>/` | Lấy items trong cart |
| DELETE | `/carts/<customer_id>/clear/` | Xóa toàn bộ cart |

---

### 5.3 customer-service (port 8003)

**Trách nhiệm:** Tài khoản khách hàng, profile, địa chỉ giao hàng, token xác thực.

**Models:**
```python
class Customer(models.Model):
    name          = CharField(max_length=255)
    email         = EmailField(unique=True)
    password_hash = CharField(max_length=255)

class CustomerAddress(models.Model):
    customer   = ForeignKey(Customer, on_delete=CASCADE, related_name='addresses')
    label      = CharField(max_length=100)
    full_name  = CharField(max_length=255)
    phone      = CharField(max_length=20)
    street     = TextField()
    district   = CharField(max_length=100)
    city       = CharField(max_length=100)
    is_default = BooleanField(default=False)

class CustomerToken(models.Model):
    customer   = ForeignKey(Customer, on_delete=CASCADE, related_name='tokens')
    token      = CharField(max_length=255, unique=True)
    expires_at = DateTimeField()
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST   | `/customers/` | Đăng ký |
| POST   | `/customers/login/` | Đăng nhập |
| POST   | `/customers/verify/` | Xác minh token |
| GET    | `/customers/<id>/` | Lấy profile |
| PUT    | `/customers/<id>/` | Cập nhật profile |
| PATCH  | `/customers/<id>/password/` | Đổi mật khẩu |
| GET    | `/customers/<id>/addresses/` | Danh sách địa chỉ |
| POST   | `/customers/<id>/addresses/` | Thêm địa chỉ |
| PUT    | `/customers/<id>/addresses/<addr_id>/` | Sửa địa chỉ |
| DELETE | `/customers/<id>/addresses/<addr_id>/` | Xóa địa chỉ |
| PATCH  | `/customers/<id>/addresses/<addr_id>/default/` | Đặt mặc định |

---

### 5.4 catalog-service (port 8004)

**Trách nhiệm:** Quản lý danh mục, thể loại, tag, metadata sách (description, ISBN, cover_id, publisher). Tách khỏi book-service.

**Models:**
```python
class Category(models.Model):
    name        = CharField(max_length=100, unique=True)
    slug        = SlugField(unique=True)
    description = TextField(blank=True)
    parent      = ForeignKey('self', null=True, blank=True, on_delete=SET_NULL)

class Tag(models.Model):
    name = CharField(max_length=50, unique=True)
    slug = SlugField(unique=True)

class BookCatalog(models.Model):
    book_id      = IntegerField(unique=True)
    category     = ForeignKey(Category, on_delete=SET_NULL, null=True)
    tags         = ManyToManyField(Tag, blank=True)
    cover_id     = CharField(max_length=50, blank=True)
    language     = CharField(max_length=10, default='vi')
    pages        = IntegerField(null=True)
    publisher    = CharField(max_length=255, blank=True)
    published_at = DateField(null=True)
    description  = TextField(blank=True)
    isbn         = CharField(max_length=20, blank=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/categories/` | Danh sách thể loại |
| POST   | `/categories/` | Tạo thể loại |
| GET    | `/categories/<slug>/books/` | Sách theo thể loại |
| GET    | `/tags/` | Danh sách tag |
| GET    | `/catalog/books/` | Tất cả catalog entries |
| GET    | `/catalog/books/<book_id>/` | Catalog 1 cuốn |
| POST   | `/catalog/books/` | Tạo catalog entry |
| PUT    | `/catalog/books/<book_id>/` | Cập nhật catalog |
| DELETE | `/catalog/books/<book_id>/` | Xóa catalog entry |

---

### 5.5 order-service (port 8005)

**Trách nhiệm:** Vòng đời đơn hàng từ checkout đến delivery. Điều phối giảm stock + xóa cart + tạo payment.

**Models:**
```python
class Order(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Chờ xác nhận'), ('confirmed', 'Đã xác nhận'),
        ('packing', 'Đang đóng gói'), ('shipping', 'Đang giao hàng'),
        ('delivered', 'Đã giao'), ('cancelled', 'Đã huỷ'),
        ('refunded', 'Đã hoàn tiền'),
    ]
    customer_id      = IntegerField()
    status           = CharField(max_length=20, default='pending')
    total_amount     = DecimalField(max_digits=12, decimal_places=2)
    shipping_address = JSONField(default=dict)
    note             = TextField(blank=True)
    created_at       = DateTimeField(auto_now_add=True)
    updated_at       = DateTimeField(auto_now=True)

class OrderItem(models.Model):
    order       = ForeignKey(Order, on_delete=CASCADE, related_name='items')
    book_id     = IntegerField()
    book_title  = CharField(max_length=255)    # snapshot
    book_author = CharField(max_length=255)    # snapshot
    unit_price  = DecimalField(max_digits=10, decimal_places=2)
    quantity    = IntegerField()
    subtotal    = DecimalField(max_digits=12, decimal_places=2)

class OrderStatusLog(models.Model):
    order      = ForeignKey(Order, on_delete=CASCADE, related_name='logs')
    old_status = CharField(max_length=20)
    new_status = CharField(max_length=20)
    changed_by = CharField(max_length=50)    # 'system', 'staff:<id>', 'customer'
    note       = TextField(blank=True)
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST   | `/orders/` | Tạo đơn hàng (checkout) |
| GET    | `/orders/` | Danh sách tất cả đơn (admin) |
| GET    | `/orders/<id>/` | Chi tiết đơn |
| GET    | `/orders/customer/<customer_id>/` | Đơn hàng của customer |
| PATCH  | `/orders/<id>/status/` | Cập nhật trạng thái |
| POST   | `/orders/<id>/cancel/` | Huỷ đơn (chỉ pending) |
| GET    | `/orders/<id>/logs/` | Lịch sử thay đổi status |

**Checkout flow (POST /orders/):**
1. Nhận `customer_id`, `items[]`, `shipping_address`, `note`
2. Snapshot thông tin sách từ book-service
3. `PATCH /books/<id>/ {reduce_stock}` cho từng item
4. `DELETE /carts/<customer_id>/clear/`
5. `POST /payments/` tạo payment (cod mặc định)
6. Trả về order data

---

### 5.6 pay-service (port 8006)

**Trách nhiệm:** Quản lý thanh toán. COD mặc định, mở rộng cho VNPay/MoMo sau.

**Models:**
```python
class Payment(models.Model):
    METHOD_CHOICES = [('cod', 'Tiền mặt'), ('bank', 'Chuyển khoản'),
                      ('momo', 'MoMo'), ('vnpay', 'VNPay')]
    STATUS_CHOICES = [('pending', 'Chờ'), ('paid', 'Đã TT'),
                      ('failed', 'Thất bại'), ('refunded', 'Đã hoàn')]

    order_id       = IntegerField(unique=True)
    customer_id    = IntegerField()
    amount         = DecimalField(max_digits=12, decimal_places=2)
    method         = CharField(max_length=20, default='cod')
    status         = CharField(max_length=20, default='pending')
    transaction_id = CharField(max_length=255, blank=True)
    paid_at        = DateTimeField(null=True)
    created_at     = DateTimeField(auto_now_add=True)
    updated_at     = DateTimeField(auto_now=True)

class Refund(models.Model):
    payment    = ForeignKey(Payment, on_delete=CASCADE, related_name='refunds')
    amount     = DecimalField(max_digits=12, decimal_places=2)
    reason     = TextField()
    status     = CharField(max_length=20, default='pending')
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/payments/` | Danh sách payments |
| POST   | `/payments/` | Tạo payment |
| GET    | `/payments/<id>/` | Chi tiết |
| GET    | `/payments/order/<order_id>/` | Payment theo đơn |
| POST   | `/payments/<id>/confirm/` | Xác nhận thanh toán |
| POST   | `/payments/<id>/refund/` | Yêu cầu hoàn tiền |
| POST   | `/payments/webhook/` | Payment gateway callback |

---

### 5.7 ship-service (port 8007)

**Trách nhiệm:** Quản lý vận chuyển, tracking, phân công shipper.

**Models:**
```python
class Shipment(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Chờ lấy hàng'), ('picked_up', 'Đã lấy hàng'),
        ('in_transit', 'Đang vận chuyển'), ('delivered', 'Đã giao'),
        ('failed', 'Giao thất bại'), ('returned', 'Đã hoàn hàng'),
    ]
    order_id        = IntegerField(unique=True)
    staff_id        = IntegerField(null=True)       # shipper
    status          = CharField(max_length=20, default='pending')
    tracking_code   = CharField(max_length=50, unique=True)  # auto: BN-XXXX
    estimated_date  = DateField(null=True)
    delivered_at    = DateTimeField(null=True)
    recipient_name  = CharField(max_length=255)
    recipient_phone = CharField(max_length=20)
    address         = TextField()
    created_at      = DateTimeField(auto_now_add=True)
    updated_at      = DateTimeField(auto_now=True)

class ShipmentLog(models.Model):
    shipment   = ForeignKey(Shipment, on_delete=CASCADE, related_name='logs')
    status     = CharField(max_length=20)
    location   = CharField(max_length=255, blank=True)
    note       = TextField(blank=True)
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST   | `/shipments/` | Tạo shipment |
| GET    | `/shipments/<id>/` | Chi tiết |
| GET    | `/shipments/order/<order_id>/` | Shipment theo đơn |
| PATCH  | `/shipments/<id>/status/` | Cập nhật status |
| GET    | `/shipments/<id>/track/` | Tracking logs (public) |
| PATCH  | `/shipments/<id>/assign/` | Phân công shipper |

---

### 5.8 staff-service (port 8008)

**Trách nhiệm:** Quản lý tài khoản nhân viên. Token-based auth.

**Models:**
```python
class Staff(models.Model):
    ROLE_CHOICES = [('warehouse', 'Kho hàng'), ('support', 'Hỗ trợ'), ('shipper', 'Giao hàng')]
    name          = CharField(max_length=255)
    email         = EmailField(unique=True)
    password_hash = CharField(max_length=255)       # SHA-256
    role          = CharField(max_length=50, default='support')
    is_active     = BooleanField(default=True)
    created_at    = DateTimeField(auto_now_add=True)

class StaffSession(models.Model):
    staff      = ForeignKey(Staff, on_delete=CASCADE, related_name='sessions')
    token      = CharField(max_length=255, unique=True)
    expires_at = DateTimeField()
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/staff/` | Danh sách staff |
| POST   | `/staff/` | Tạo staff |
| GET    | `/staff/<id>/` | Chi tiết |
| PUT    | `/staff/<id>/` | Cập nhật |
| PATCH  | `/staff/<id>/` | Toggle is_active |
| DELETE | `/staff/<id>/` | Xóa |
| POST   | `/staff/login/` | Đăng nhập → token |
| POST   | `/staff/logout/` | Thu hồi token (Header: `X-Staff-Token`) |
| GET    | `/staff/verify/` | Xác minh token (Header: `X-Staff-Token`) |

---

### 5.9 manager-service (port 8009)

**Trách nhiệm:** Quản lý tài khoản quản trị cấp cao. Thay thế admin hardcode cũ.

**Models:**
```python
class Manager(models.Model):
    name          = CharField(max_length=255)
    email         = EmailField(unique=True)
    password_hash = CharField(max_length=255)       # SHA-256
    is_superadmin = BooleanField(default=False)
    created_at    = DateTimeField(auto_now_add=True)

class ManagerSession(models.Model):
    manager    = ForeignKey(Manager, on_delete=CASCADE, related_name='sessions')
    token      = CharField(max_length=255, unique=True)
    expires_at = DateTimeField()
    created_at = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/managers/` | Danh sách managers |
| POST   | `/managers/` | Tạo manager |
| GET    | `/managers/<id>/` | Chi tiết |
| PUT    | `/managers/<id>/` | Cập nhật |
| DELETE | `/managers/<id>/` | Xóa |
| POST   | `/managers/login/` | Đăng nhập → token |
| POST   | `/managers/logout/` | Thu hồi token (Header: `X-Manager-Token`) |
| GET    | `/managers/verify/` | Xác minh token (Header: `X-Manager-Token`) |

**Admin credentials (seed):** `admin@booknest.vn` / `admin123`

---

### 5.10 comment-rate-service (port 8010)

**Trách nhiệm:** Đánh giá sao + bình luận. Chỉ customer đã mua mới được đánh giá.

**Models:**
```python
class Review(models.Model):
    book_id       = IntegerField()
    customer_id   = IntegerField()
    order_id      = IntegerField()
    rating        = IntegerField()    # 1–5
    title         = CharField(max_length=200, blank=True)
    body          = TextField(blank=True)
    is_verified   = BooleanField(default=True)
    is_visible    = BooleanField(default=True)
    helpful_count = IntegerField(default=0)
    class Meta:
        unique_together = ('book_id', 'customer_id', 'order_id')

class ReviewHelpful(models.Model):
    review      = ForeignKey(Review, on_delete=CASCADE)
    customer_id = IntegerField()
    class Meta:
        unique_together = ('review', 'customer_id')

class BookRatingSummary(models.Model):
    book_id       = IntegerField(unique=True)
    avg_rating    = FloatField(default=0)
    total_reviews = IntegerField(default=0)
    rating_1..5   = IntegerField(default=0)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/reviews/books/<book_id>/` | Reviews của sách |
| POST   | `/reviews/` | Tạo review |
| GET    | `/reviews/<id>/` | Chi tiết |
| PUT    | `/reviews/<id>/` | Sửa (chính chủ) |
| DELETE | `/reviews/<id>/` | Xóa |
| PATCH  | `/reviews/<id>/visibility/` | Ẩn/hiện (staff) |
| POST   | `/reviews/<id>/helpful/` | Toggle hữu ích |
| GET    | `/ratings/<book_id>/` | Rating summary |

---

### 5.11 recommender-ai-service (port 8011)

**Trách nhiệm:** Gợi ý sách cá nhân hoá. Simple collaborative filtering.

**Models:**
```python
class UserBehavior(models.Model):
    EVENT_TYPES = [('view', 'Xem'), ('add_cart', 'Giỏ'), ('purchase', 'Mua'), ('rate', 'Rate')]
    customer_id = IntegerField()
    book_id     = IntegerField()
    event_type  = CharField(max_length=20)
    value       = FloatField(default=1.0)
    created_at  = DateTimeField(auto_now_add=True)

class RecommendationCache(models.Model):
    customer_id = IntegerField(unique=True)
    book_ids    = JSONField()
    algorithm   = CharField(max_length=50, default='simple_collab')
    computed_at = DateTimeField(auto_now=True)

class SimilarBooks(models.Model):
    book_id     = IntegerField(unique=True)
    similar_ids = JSONField()
    computed_at = DateTimeField(auto_now=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/recommend/<customer_id>/` | Gợi ý cá nhân |
| GET    | `/recommend/similar/<book_id>/` | Sách tương tự |
| GET    | `/recommend/trending/` | Trending (30 ngày) |
| POST   | `/recommend/recompute/<customer_id>/` | Tái tính gợi ý |
| POST   | `/events/` | Ghi nhận behavior event |

---

### 5.12 clothes-service (port 8012)

**Trách nhiệm:** Quản lý sản phẩm quần áo với các biến thể (size, color, stock).

**Models:**
```python
class ClothingCategory(models.Model):
    name        = CharField(max_length=100, unique=True)
    slug        = SlugField(unique=True)
    description = TextField(blank=True)
    parent      = ForeignKey('self', null=True, blank=True, on_delete=SET_NULL)

class ClothingItem(models.Model):
    name         = CharField(max_length=255)
    category    = ForeignKey(ClothingCategory, on_delete=SET_NULL, null=True)
    price       = DecimalField(max_digits=10, decimal_places=2)
    material    = CharField(max_length=50)  # cotton, polyester, denim...
    description = TextField(blank=True)
    image_url   = URLField(max_length=500, blank=True)
    search_name = CharField(max_length=255, blank=True)
    is_available = BooleanField(default=True)

class ClothingVariant(models.Model):
    clothing_item = ForeignKey(ClothingItem, on_delete=CASCADE)
    size         = CharField(max_length=10)  # S, M, L, XL...
    color        = CharField(max_length=20)  # black, white, red...
    stock        = IntegerField(default=0)
    sku          = CharField(max_length=50, unique=True)
    is_active    = BooleanField(default=True)
    # unique_together: (clothing_item, size, color)

class StockLog(models.Model):
    variant       = ForeignKey(ClothingVariant, on_delete=CASCADE)
    delta         = IntegerField()  # +N restock, -N order
    reason        = CharField(max_length=50)  # order, restock, adjustment, return, damage
    reference_id = IntegerField(null=True)
    note          = TextField(blank=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET    | `/clothes/` | Danh sách sản phẩm |
| POST   | `/clothes/` | Tạo sản phẩm mới |
| GET    | `/clothes/<id>/` | Chi tiết sản phẩm (kèm variants) |
| PUT    | `/clothes/<id>/` | Cập nhật sản phẩm |
| DELETE | `/clothes/<id>/` | Xóa sản phẩm |
| PATCH  | `/clothes/<id>/availability/` | Toggle trạng thái |
| GET/POST | `/clothes/<id>/variants/` | Quản lý variants |
| GET/PUT/DELETE | `/clothes/<id>/variants/<vid>/` | Chi tiết variant |
| GET    | `/clothes/variants/<vid>/` | Get variant by ID |
| PATCH  | `/clothes/<id>/variants/<vid>/stock/reduce/` | Giảm stock |
| POST   | `/clothes/<id>/variants/<vid>/stock/restock/` | Nhập hàng |
| GET    | `/clothes/<id>/variants/<vid>/stock/logs/` | Lịch sử kho |
| GET/POST | `/clothes/categories/` | Danh mục quần áo |

**Cart/Order Integration:**
- `CartItem` trong cart-service đã mở rộng với `product_type` ('book' hoặc 'clothing')
- Khi `product_type='clothing'`, dùng `variant_id` thay vì `book_id`
- Checkout tự động giảm stock của cả book và clothing variant

---

### 5.13 api-gateway (port 8000)

**Trách nhiệm:** UI chính. Django Templates + Session auth. Không chứa business logic — chỉ điều phối HTTP calls.

**Service URL constants (trong views.py):**
```python
BOOK_SERVICE_URL       = "http://book-service:8000"
CART_SERVICE_URL       = "http://cart-service:8000"
CUSTOMER_SERVICE_URL   = "http://customer-service:8000"
CATALOG_SERVICE_URL    = "http://catalog-service:8000"
ORDER_SERVICE_URL      = "http://order-service:8000"
PAY_SERVICE_URL        = "http://pay-service:8000"
SHIP_SERVICE_URL       = "http://ship-service:8000"
STAFF_SERVICE_URL      = "http://staff-service:8000"
MANAGER_SERVICE_URL    = "http://manager-service:8000"
COMMENT_RATE_SERVICE_URL = "http://comment-rate-service:8000"
RECOMMENDER_SERVICE_URL  = "http://recommender-ai-service:8000"
CLOTHES_SERVICE_URL     = "http://clothes-service:8000"
```

**Key routes:**

| URL | View | Mô tả |
|-----|------|-------|
| `/` | `home` | Trang chủ + trending + personal recs |
| `/books/` | `book_list` | Danh sách sách + categories |
| `/books/<id>/` | `book_detail` | Chi tiết + reviews + similar books |
| `/cart/<id>/` | `view_cart` | Giỏ hàng |
| `/checkout/` | `checkout` | → `POST order-service/orders/` |
| `/orders/` | `order_list` | Lịch sử đơn hàng |
| `/orders/<id>/` | `order_detail` | Chi tiết đơn + payment + shipment |
| `/orders/<id>/track/` | `order_track` | Tracking shipment |
| `/orders/<id>/cancel/` | `order_cancel` | Huỷ đơn pending |
| `/profile/` | `customer_profile` | Profile + addresses |
| `/books/<id>/review/` | `submit_review` | Đánh giá sách |
| `/register/` | `register` | Đăng ký |
| `/login/` | `login` | Đăng nhập |
| `/logout/` | `logout` | Đăng xuất |
| `/admin-panel/login/` | `admin_login` | Admin login (manager-service) |
| `/admin-panel/books/` | `admin_books` | Quản lý sách |
| `/admin-panel/orders/` | `admin_orders` | Quản lý đơn hàng |
| `/admin-panel/staff/` | `admin_staff_list` | Quản lý nhân viên |
| `/admin-panel/managers/` | `admin_manager_list` | Quản lý quản trị viên |
| `/admin-panel/categories/` | `admin_categories` | Quản lý danh mục |
| `/clothes/` | `clothing_list` | Danh sách quần áo |
| `/clothes/<id>/` | `clothing_detail` | Chi tiết quần áo |
| `/admin-panel/clothes/` | `admin_clothes` | Quản lý quần áo |
| `/admin-panel/clothes/add/` | `admin_add_clothing` | Thêm quần áo |
| `/admin-panel/clothes/<id>/edit/` | `admin_edit_clothing` | Sửa quần áo |

---

## 6. Frontend (Templates)

### Template engine
- **Jinja2** via Django's `django.template.backends.django.DjangoTemplates`
- Files: `templates/app/*.html.j2`
- Variable: `{{ variable }}`, block: `{% block content %}{% endblock %}`

### Styling
- **Tailwind CSS** via browser CDN (no build pipeline)
- `<script src="https://cdn.tailwindcss.com"></script>` in `base.html.j2`

### Design system (trong `base.html.j2`)
- **Colors:** Indigo primary, emerald success, red danger
- **Navbar:** Logo + Books + Cart badge + Profile + Admin (nếu is_admin)
- **Toast system:** `window.BookNest.showToast(title, body, type)`

### Cover Fetcher (client-side, trong `base.html.j2`)
```javascript
// Sử dụng Open Library Search API
// 1. Ưu tiên data-cover-search (search_name)
// 2. Fallback: transliterate(title + author) → search Open Library
// 3. Cache in sessionStorage (prefix 'olcv2_')
// 4. Detect placeholder images (tiny bytes / 1×1)
```

---

## 7. Luồng nghiệp vụ chính

### Đăng ký
```
Browser POST /register/
  → api-gateway → customer-service POST /customers/
  → customer-service → cart-service POST /carts/ (tạo cart)
  ← session: customer_id, customer_name
  → redirect home
```

### Đăng nhập
```
Browser POST /login/
  → api-gateway → customer-service POST /customers/login/
  ← session: customer_id, customer_name
  → redirect home
```

### Checkout (NEW — qua order-service)
```
Browser POST /checkout/
  → api-gateway
    → cart-service GET /carts/<id>/ (lấy items)
    → order-service POST /orders/ {customer_id, items, shipping_address}
      → book-service PATCH /books/<id>/ (reduce_stock × N)
      → cart-service DELETE /carts/<id>/clear/
      → pay-service POST /payments/ (tạo payment COD)
    ← order_id
    → recommender POST /events/ (purchase × N)
  → redirect /orders/<order_id>/
```

### Admin Login (NEW — qua manager-service)
```
Browser POST /admin-panel/login/
  → api-gateway → manager-service POST /managers/login/ {email, password}
  ← token → session: admin_token, is_admin, admin_name
  → redirect /admin-panel/books/
```

### Admin Verify (mỗi request admin)
```
api-gateway → manager-service GET /managers/verify/ (Header: X-Manager-Token)
  ← { valid: true, manager_id, name, is_superadmin }
```

### Order Status Flow (Admin)
```
Admin PATCH order status "confirmed"
  → api-gateway
    → order-service PATCH /orders/<id>/status/ {status: "confirmed"}
    → ship-service POST /shipments/ (tạo shipment)

Admin PATCH shipment status "delivered"
  → api-gateway
    → ship-service PATCH /shipments/<id>/status/ {status: "delivered"}
    → order-service PATCH /orders/<id>/status/ {status: "delivered"}  (auto)
    → pay-service POST /payments/<id>/confirm/ (auto COD confirm)
```

---

## 8. AJAX Cart API (JSON responses)

### `POST /books/<id>/add-to-cart/ajax/`
```json
// Success:
{ "ok": true, "cart_count": 5 }
// Error:
{ "ok": false, "error": "cart-service lỗi 502" }
// Login required:
{ "ok": false, "error": "login_required" }
```

### `POST /cart/update/<item_id>/ajax/`
```json
{
  "ok": true,
  "deleted": false,
  "quantity": 3,
  "item_subtotal": 135000.0,
  "grand_total": 280000.0,
  "cart_count": 5
}
```

### `POST /cart/remove/<item_id>/ajax/`
```json
{
  "ok": true,
  "grand_total": 145000.0,
  "cart_count": 2,
  "items_left": 2
}
```

---

## 9. Auth Token Flow

### Customer auth
- **Session-based** (Django sessions trong api-gateway)
- `request.session["customer_id"]`, `request.session["customer_name"]`

### Manager/Staff auth
- **Token-based** via custom session tokens
- Login → service trả `token` + `expires_at`
- api-gateway lưu token trong Django session
- Mỗi request verify token qua `GET /managers/verify/` hoặc `/staff/verify/`
- Header: `X-Manager-Token` hoặc `X-Staff-Token`

---

## 10. Cross-service Design Rules

### Không dùng cross-DB ForeignKey
```python
# ❌ WRONG
class CartItem(models.Model):
    book = ForeignKey('book_service.Book')

# ✅ RIGHT
class CartItem(models.Model):
    book_id = IntegerField()    # integer ID reference
```

### Snapshot pattern (orders)
Khi tạo Order, snapshot thông tin sách tại thời điểm mua. Giá thay đổi sau không ảnh hưởng đơn cũ.

### Error handling giữa services
```python
# Mọi inter-service call có timeout + fallback
try:
    r = requests.get(f"{SERVICE_URL}/...", timeout=5)
    r.raise_for_status()
except requests.Timeout:
    ...  # fallback
except requests.ConnectionError:
    ...  # service unavailable
```

Hoặc dùng helper `_safe_service_call(method, url, **kwargs)` trong api-gateway.

---

## 11. Stack & Dependencies

| Component | Version |
|-----------|---------|
| Python | 3.14-slim (Docker) |
| Django | 6.0.3 |
| Django REST Framework | 3.16.1 |
| requests | 2.32.5 |
| psycopg | 3.3.3 (binary) |
| PostgreSQL | 18-alpine |
| Container runtime | Podman (or Docker) |
| Tailwind CSS | CDN (latest) |
| pgAdmin | 9 |

### Compose healthcheck
- `postgres` dùng: `pg_isready -U postgres`
- 13 Django services dùng healthcheck HTTP nội bộ qua `requests`:
  - `python -c "import requests; requests.get('http://127.0.0.1:8000/admin/login/', timeout=2).raise_for_status()"`
- `depends_on` giữa các service chính đã chuyển sang `condition: service_healthy` để giảm race condition lúc startup

### Dockerfile
- Tất cả service Dockerfile đã bỏ bước cài `curl`
- Lý do: healthcheck không còn phụ thuộc `curl`, dùng `requests` có sẵn trong dependencies của dự án

Tất cả backend services dùng chung `requirements.txt`:
```
Django==6.0.3
djangorestframework==3.16.1
requests==2.32.5
psycopg[binary]==3.3.3
```

---

## 12. Các vấn đề đã biết & giải pháp

| # | Vấn đề | Giải pháp | Trạng thái |
|---|--------|-----------|------------|
| 1 | Stale sessionStorage cache cho book covers | Đổi prefix cache key thành `olcv2_` | ✅ Done |
| 2 | `img.onload` assigned sau `src` → miss cached | Assign handlers trước, check `img.complete` | ✅ Done |
| 3 | Vietnamese titles → Open Library search fail | Transliteration JS lib + `search_name` field | ✅ Done |
| 4 | Postgres init scripts chạy trước migrate | Seed SQL trong `postgres/data/`, run thủ công | ✅ Done |
| 5 | Duplicate `put()`/`delete()` in BookDetail | Removed duplicates | ✅ Done |
| 6 | Admin hardcoded `ADMIN_EMAIL`/`ADMIN_PASSWORD` | Replaced with manager-service auth | ✅ Done |
| 7 | Checkout logic trong api-gateway | Moved to order-service | ✅ Done |
| 8 | Templates chưa tạo cho new features | Cần tạo: orders, profile, admin orders/staff/managers/catalog | ⏳ Pending |
| 9 | CI báo migration drift ở recommender-ai-service (auto rename index) | Pin explicit index names trong model để khớp migration hiện có | ✅ Done |
| 10 | CI báo migration drift ở clothes-service (`StockLog.delta`) | Đồng bộ `help_text` giữa model và migration | ✅ Done |

---

## 13. Thứ tự ưu tiên khi debug

1. `podman compose logs -f <service>` — xem lỗi migration hoặc startup
2. Kiểm tra DB đã tạo: `podman exec ... psql -U postgres -l`
3. Kiểm tra endpoint trực tiếp: `python -c "import requests; print(requests.get('http://localhost:8001/books/', timeout=5).status_code)"`
4. Kiểm tra inter-service call: logs trong api-gateway
5. Kiểm tra session: Django admin hoặc print `request.session.items()`

---

## 14. Pending Templates (cần tạo)

Các template sau được tham chiếu trong `views.py` nhưng chưa tồn tại:

| Template | Route | Mô tả |
|----------|-------|-------|
| `orders.html.j2` | `/orders/` | Lịch sử đơn hàng customer |
| `order_detail.html.j2` | `/orders/<id>/` | Chi tiết đơn + payment + shipment |
| `order_track.html.j2` | `/orders/<id>/track/` | Tracking shipment |
| `profile.html.j2` | `/profile/` | Profile + addresses |
| `admin_orders.html.j2` | `/admin-panel/orders/` | Admin: danh sách đơn hàng |
| `admin_order_detail.html.j2` | `/admin-panel/orders/<id>/` | Admin: chi tiết đơn |
| `admin_staff.html.j2` | `/admin-panel/staff/` | Admin: quản lý nhân viên |
| `admin_managers.html.j2` | `/admin-panel/managers/` | Admin: quản lý quản trị viên |
| `admin_categories.html.j2` | `/admin-panel/categories/` | Admin: quản lý danh mục |
| `admin_catalog_book.html.j2` | `/admin-panel/books/<id>/catalog/` | Admin: catalog metadata sách |

Các template cũ vẫn hoạt động: `home.html.j2`, `books.html.j2`, `book_detail.html.j2`, `cart.html.j2`, `login.html.j2`, `register.html.j2`, `checkout_success.html.j2`, `admin_login.html.j2`, `admin_books.html.j2`, `admin_book_form.html.j2`.

Các template clothes mới đã tạo: `clothes.html.j2`, `clothing_detail.html.j2`, `admin_clothes.html.j2`, `admin_clothing_form.html.j2`.

---

*Tài liệu này được cập nhật tự động sau mỗi thay đổi lớn.*
*Phiên bản: 2.2 | Cập nhật: CI + healthcheck + migration consistency fixes*
