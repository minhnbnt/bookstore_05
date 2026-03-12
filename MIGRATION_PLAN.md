# BookNest — Kế hoạch mở rộng Microservices

> **Trạng thái hiện tại → Mục tiêu:** 3 services + 1 gateway → 11 services + 1 gateway  
> **Phương pháp:** Strangler Fig — từng bước tách ra, không rewrite toàn bộ cùng lúc  
> **Nguyên tắc:** Mỗi service sở hữu DB riêng, giao tiếp qua HTTP REST (sync) hoặc message queue (async, giai đoạn sau)

---

## 1. Bức tranh tổng thể

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Browser / Client                                │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │ HTTPS :443 (prod) / :8000 (dev)
┌──────────────────────────────▼──────────────────────────────────────────┐
│                          api-gateway                                     │
│          Django Templates + Session Auth + AJAX endpoints                │
│          Điều phối tất cả request, không chứa business logic             │
└───┬──────────┬──────────┬──────────┬──────────┬──────────┬──────────────┘
    │          │          │          │          │          │
    ▼          ▼          ▼          ▼          ▼          ▼
staff      manager    customer   catalog     book       cart
service    service    service    service    service    service
    │                                          │          │
    │                              ┌───────────┘          │
    │                              ▼                      ▼
    │                           order-service ←────── ship-service
    │                              │
    │                              ▼
    │                           pay-service
    │
    ▼
comment-rate-service
    │
    ▼
recommender-ai-service
```

---

## 2. Hiện trạng (Baseline)

| Service | Port | DB | Models hiện có | Endpoints |
|---------|------|----|----------------|-----------|
| **book-service** | 8001 | `book_service_db` | `Book(title, author, price, stock, search_name)` | GET/POST `/books/`, GET/PUT/PATCH/DELETE `/books/<pk>/` |
| **cart-service** | 8002 | `cart_service_db` | `Cart(customer_id)`, `CartItem(cart, book_id, quantity)` | CRUD `/carts/`, `/carts/items/` |
| **customer-service** | 8003 | `customer_service_db` | `Customer(name, email, password_hash)` | POST `/customers/`, POST `/customers/login/` |
| **api-gateway** | 8000 | `api_gateway_db` | _(không có model riêng)_ | Tất cả UI routes |

**Những gì đang được xử lý tạm trong api-gateway (cần tách ra):**
- Admin auth cứng code (`ADMIN_EMAIL`, `ADMIN_PASSWORD` hardcode trong `views.py`)
- Checkout logic (giảm stock, clear cart) — nên thuộc order-service
- Không có: order history, payment, shipping, rating, recommendation

---

## 3. Định nghĩa từng Service mới

### 3.1 `staff-service` _(mới hoàn toàn)_

**Trách nhiệm:** Quản lý tài khoản nhân viên (staff) — những người có quyền thao tác nội bộ (thêm sách, xem đơn hàng, xử lý vận chuyển). Khác với `manager` ở scope quyền.

**Database:** `staff_service_db`

**Models:**
```python
class Staff(models.Model):
    name         = CharField(max_length=255)
    email        = EmailField(unique=True)
    password_hash= CharField(max_length=255)
    role         = CharField(max_length=50)   # 'warehouse', 'support', 'shipper'
    is_active    = BooleanField(default=True)
    created_at   = DateTimeField(auto_now_add=True)

class StaffSession(models.Model):
    staff        = ForeignKey(Staff, on_delete=CASCADE)
    token        = CharField(max_length=255, unique=True)  # JWT hoặc random token
    expires_at   = DateTimeField()
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST | `/staff/` | Tạo tài khoản staff (chỉ manager gọi được) |
| GET | `/staff/` | Danh sách staff |
| GET | `/staff/<id>/` | Chi tiết staff |
| PUT | `/staff/<id>/` | Cập nhật thông tin |
| PATCH | `/staff/<id>/` | Kích hoạt/vô hiệu hoá |
| DELETE | `/staff/<id>/` | Xóa staff |
| POST | `/staff/login/` | Đăng nhập, trả về token |
| POST | `/staff/logout/` | Thu hồi token |
| GET | `/staff/verify/` | Xác minh token (api-gateway gọi) |

**Thay thế:** Admin hardcode trong `api-gateway/app/views.py` (`ADMIN_EMAIL`, `ADMIN_PASSWORD`)

---

### 3.2 `manager-service` _(mới hoàn toàn)_

**Trách nhiệm:** Quản lý tài khoản quản trị cấp cao. Có toàn quyền trên hệ thống: quản lý staff, xem báo cáo doanh thu, cấu hình hệ thống.

**Database:** `manager_service_db`

**Models:**
```python
class Manager(models.Model):
    name         = CharField(max_length=255)
    email        = EmailField(unique=True)
    password_hash= CharField(max_length=255)
    is_superadmin= BooleanField(default=False)
    created_at   = DateTimeField(auto_now_add=True)

class ManagerSession(models.Model):
    manager      = ForeignKey(Manager, on_delete=CASCADE)
    token        = CharField(max_length=255, unique=True)
    expires_at   = DateTimeField()
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST | `/managers/login/` | Đăng nhập |
| POST | `/managers/logout/` | Đăng xuất |
| GET | `/managers/verify/` | Xác minh token |
| GET | `/managers/` | Danh sách (superadmin only) |
| POST | `/managers/` | Tạo manager mới |
| PUT | `/managers/<id>/` | Cập nhật |
| DELETE | `/managers/<id>/` | Xóa |

**Thay thế:** `ADMIN_EMAIL/ADMIN_PASSWORD` hardcode + toàn bộ `admin_*` views trong api-gateway

**Quan hệ:** manager-service gọi staff-service để tạo/quản lý staff

---

### 3.3 `customer-service` _(mở rộng từ hiện tại)_

**Trách nhiệm:** Quản lý tài khoản khách hàng, profile, địa chỉ giao hàng.

**Database:** `customer_service_db` _(giữ nguyên, thêm bảng mới)_

**Models bổ sung:**
```python
# Giữ nguyên model Customer hiện tại, thêm:

class CustomerAddress(models.Model):
    customer     = ForeignKey(Customer, on_delete=CASCADE, related_name='addresses')
    label        = CharField(max_length=100)   # 'Nhà', 'Văn phòng'
    full_name    = CharField(max_length=255)
    phone        = CharField(max_length=20)
    street       = TextField()
    district     = CharField(max_length=100)
    city         = CharField(max_length=100)
    is_default   = BooleanField(default=False)

class CustomerToken(models.Model):
    customer     = ForeignKey(Customer, on_delete=CASCADE)
    token        = CharField(max_length=255, unique=True)
    expires_at   = DateTimeField()
```

**Endpoints bổ sung:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET | `/customers/<id>/` | Lấy profile |
| PUT | `/customers/<id>/` | Cập nhật profile |
| PATCH | `/customers/<id>/password/` | Đổi mật khẩu |
| POST | `/customers/verify/` | Xác minh token (api-gateway gọi) |
| GET | `/customers/<id>/addresses/` | Danh sách địa chỉ |
| POST | `/customers/<id>/addresses/` | Thêm địa chỉ |
| PUT | `/customers/<id>/addresses/<addr_id>/` | Sửa địa chỉ |
| DELETE | `/customers/<id>/addresses/<addr_id>/` | Xóa địa chỉ |
| PATCH | `/customers/<id>/addresses/<addr_id>/default/` | Đặt làm mặc định |

---

### 3.4 `catalog-service` _(mới hoàn toàn — tách từ book-service)_

**Trách nhiệm:** Quản lý danh mục, thể loại, tag sách. Không chứa thông tin kho hàng (stock). Tách khỏi book-service để catalog có thể thay đổi độc lập (thêm thể loại mới không ảnh hưởng kho).

**Database:** `catalog_service_db`

**Models:**
```python
class Category(models.Model):
    name         = CharField(max_length=100, unique=True)  # 'Văn học', 'Kỹ năng sống'
    slug         = SlugField(unique=True)
    description  = TextField(blank=True)
    parent       = ForeignKey('self', null=True, blank=True, on_delete=SET_NULL)
    # Hỗ trợ cây danh mục: Văn học > Văn học Việt Nam

class Tag(models.Model):
    name         = CharField(max_length=50, unique=True)
    slug         = SlugField(unique=True)

class BookCatalog(models.Model):
    book_id      = IntegerField(unique=True)  # FK logic → book-service
    category     = ForeignKey(Category, on_delete=SET_NULL, null=True)
    tags         = ManyToManyField(Tag, blank=True)
    cover_id     = CharField(max_length=50, blank=True)   # Open Library cover_i
    language     = CharField(max_length=10, default='vi')
    pages        = IntegerField(null=True, blank=True)
    publisher    = CharField(max_length=255, blank=True)
    published_at = DateField(null=True, blank=True)
    description  = TextField(blank=True)
    isbn         = CharField(max_length=20, blank=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET | `/categories/` | Danh sách thể loại |
| POST | `/categories/` | Tạo thể loại (staff/manager) |
| GET | `/categories/<slug>/books/` | Sách theo thể loại |
| GET | `/tags/` | Danh sách tag |
| GET | `/catalog/books/` | Tất cả catalog entries |
| GET | `/catalog/books/<book_id>/` | Catalog của 1 cuốn |
| POST | `/catalog/books/` | Tạo catalog entry |
| PUT | `/catalog/books/<book_id>/` | Cập nhật catalog |
| DELETE | `/catalog/books/<book_id>/` | Xóa catalog entry |

**Quan hệ:** api-gateway kết hợp data từ book-service (giá, stock) + catalog-service (thể loại, mô tả, cover) khi render trang chi tiết sách.

---

### 3.5 `book-service` _(thu hẹp scope)_

**Trách nhiệm:** Sau khi tách catalog ra, book-service chỉ còn quản lý **kho hàng** (inventory): giá, số lượng tồn kho, trạng thái bán.

**Database:** `book_service_db` _(giữ nguyên)_

**Model Book — giữ lại:**
```python
class Book(models.Model):
    title        = CharField(max_length=255)   # giữ lại để không cần join khi hiển thị nhanh
    author       = CharField(max_length=255)
    price        = DecimalField(max_digits=10, decimal_places=2)
    stock        = IntegerField(default=0)
    search_name  = CharField(max_length=255, blank=True, default='')
    is_available = BooleanField(default=True)  # Thêm: ẩn sách khỏi cửa hàng
    created_at   = DateTimeField(auto_now_add=True)
    updated_at   = DateTimeField(auto_now=True)

class StockLog(models.Model):                  # Thêm: lịch sử nhập/xuất kho
    book         = ForeignKey(Book, on_delete=CASCADE)
    delta        = IntegerField()              # +N nhập, -N xuất
    reason       = CharField(max_length=100)  # 'order', 'restock', 'adjustment'
    reference_id = IntegerField(null=True)    # order_id nếu reason='order'
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints bổ sung:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET | `/books/<pk>/stock/` | Lấy stock hiện tại |
| POST | `/books/<pk>/stock/restock/` | Nhập thêm hàng (staff) |
| GET | `/books/<pk>/stock/logs/` | Lịch sử xuất nhập kho |
| PATCH | `/books/<pk>/availability/` | Ẩn/hiện sách |

---

### 3.6 `cart-service` _(giữ nguyên, nhỏ thêm)_

**Trách nhiệm:** Quản lý giỏ hàng tạm thời. Không xử lý checkout — chỉ đọc/ghi cart items. Checkout thuộc order-service.

**Database:** `cart_service_db` _(giữ nguyên)_

**Thay đổi nhỏ:**
```python
class CartItem(models.Model):
    cart         = ForeignKey(Cart, on_delete=CASCADE)
    book_id      = IntegerField()
    quantity     = IntegerField()
    added_at     = DateTimeField(auto_now_add=True)   # Thêm: theo dõi thời gian
    unit_price   = DecimalField(max_digits=10, decimal_places=2, null=True)
    # Lưu giá tại thời điểm thêm vào giỏ (tránh giá thay đổi trong khi đang mua)
```

**Không thay đổi endpoints** — giữ nguyên toàn bộ.

---

### 3.7 `order-service` _(mới hoàn toàn — tách từ checkout hiện tại)_

**Trách nhiệm:** Quản lý vòng đời đơn hàng từ lúc đặt đến khi hoàn thành. Đây là service trung tâm điều phối sau khi checkout.

**Database:** `order_service_db`

**Models:**
```python
class Order(models.Model):
    STATUS = [
        ('pending',    'Chờ xác nhận'),
        ('confirmed',  'Đã xác nhận'),
        ('packing',    'Đang đóng gói'),
        ('shipping',   'Đang giao hàng'),
        ('delivered',  'Đã giao'),
        ('cancelled',  'Đã huỷ'),
        ('refunded',   'Đã hoàn tiền'),
    ]
    customer_id      = IntegerField()
    status           = CharField(max_length=20, choices=STATUS, default='pending')
    total_amount     = DecimalField(max_digits=12, decimal_places=2)
    shipping_address = JSONField()   # snapshot địa chỉ lúc đặt hàng
    note             = TextField(blank=True)
    created_at       = DateTimeField(auto_now_add=True)
    updated_at       = DateTimeField(auto_now=True)

class OrderItem(models.Model):
    order        = ForeignKey(Order, on_delete=CASCADE, related_name='items')
    book_id      = IntegerField()
    book_title   = CharField(max_length=255)    # snapshot tên sách
    book_author  = CharField(max_length=255)    # snapshot tác giả
    unit_price   = DecimalField(max_digits=10, decimal_places=2)  # snapshot giá
    quantity     = IntegerField()
    subtotal     = DecimalField(max_digits=12, decimal_places=2)

class OrderStatusLog(models.Model):
    order        = ForeignKey(Order, on_delete=CASCADE, related_name='logs')
    old_status   = CharField(max_length=20)
    new_status   = CharField(max_length=20)
    changed_by   = CharField(max_length=50)   # 'system', 'staff:<id>', 'customer'
    note         = TextField(blank=True)
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST | `/orders/` | Tạo đơn hàng từ giỏ hàng (checkout) |
| GET | `/orders/` | Danh sách tất cả đơn (staff/manager) |
| GET | `/orders/<id>/` | Chi tiết đơn hàng |
| GET | `/orders/customer/<customer_id>/` | Đơn hàng của 1 customer |
| PATCH | `/orders/<id>/status/` | Cập nhật trạng thái (staff) |
| POST | `/orders/<id>/cancel/` | Huỷ đơn (customer, nếu còn pending) |
| GET | `/orders/<id>/logs/` | Lịch sử thay đổi trạng thái |

**Khi tạo đơn hàng (`POST /orders/`):**
1. Nhận `customer_id`, `cart_items`, `shipping_address`
2. Snapshot thông tin sách từ book-service
3. Gọi book-service `PATCH reduce_stock` cho từng item
4. Gọi cart-service `DELETE /carts/<customer_id>/clear/`
5. Tạo `Order` + các `OrderItem`
6. Gọi pay-service để tạo payment request
7. Trả về `order_id`

---

### 3.8 `ship-service` _(mới hoàn toàn)_

**Trách nhiệm:** Quản lý thông tin vận chuyển, theo dõi trạng thái giao hàng, phân công shipper.

**Database:** `ship_service_db`

**Models:**
```python
class Shipment(models.Model):
    STATUS = [
        ('pending',    'Chờ lấy hàng'),
        ('picked_up',  'Đã lấy hàng'),
        ('in_transit', 'Đang vận chuyển'),
        ('delivered',  'Đã giao'),
        ('failed',     'Giao thất bại'),
        ('returned',   'Đã hoàn hàng'),
    ]
    order_id         = IntegerField(unique=True)   # FK logic → order-service
    staff_id         = IntegerField(null=True)     # FK logic → staff-service (shipper)
    status           = CharField(max_length=20, choices=STATUS, default='pending')
    tracking_code    = CharField(max_length=50, unique=True)
    estimated_date   = DateField(null=True)
    delivered_at     = DateTimeField(null=True)
    recipient_name   = CharField(max_length=255)
    recipient_phone  = CharField(max_length=20)
    address          = TextField()
    created_at       = DateTimeField(auto_now_add=True)
    updated_at       = DateTimeField(auto_now=True)

class ShipmentLog(models.Model):
    shipment     = ForeignKey(Shipment, on_delete=CASCADE)
    status       = CharField(max_length=20)
    location     = CharField(max_length=255, blank=True)
    note         = TextField(blank=True)
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST | `/shipments/` | Tạo shipment khi đơn confirmed |
| GET | `/shipments/<id>/` | Chi tiết shipment |
| GET | `/shipments/order/<order_id>/` | Shipment theo đơn hàng |
| PATCH | `/shipments/<id>/status/` | Cập nhật trạng thái (staff/shipper) |
| GET | `/shipments/<id>/track/` | Lịch sử tracking (public) |
| PATCH | `/shipments/<id>/assign/` | Phân công shipper |

---

### 3.9 `pay-service` _(mới hoàn toàn)_

**Trách nhiệm:** Quản lý thanh toán. Hiện tại giả lập (COD), về sau tích hợp payment gateway (VNPay, MoMo, Stripe).

**Database:** `pay_service_db`

**Models:**
```python
class Payment(models.Model):
    METHOD = [('cod', 'Tiền mặt'), ('bank', 'Chuyển khoản'), ('momo', 'MoMo'), ('vnpay', 'VNPay')]
    STATUS = [('pending', 'Chờ thanh toán'), ('paid', 'Đã thanh toán'),
              ('failed', 'Thất bại'), ('refunded', 'Đã hoàn tiền')]

    order_id     = IntegerField(unique=True)
    customer_id  = IntegerField()
    amount       = DecimalField(max_digits=12, decimal_places=2)
    method       = CharField(max_length=20, choices=METHOD, default='cod')
    status       = CharField(max_length=20, choices=STATUS, default='pending')
    transaction_id = CharField(max_length=255, blank=True)  # ID từ payment gateway
    paid_at      = DateTimeField(null=True)
    created_at   = DateTimeField(auto_now_add=True)
    updated_at   = DateTimeField(auto_now=True)

class Refund(models.Model):
    payment      = ForeignKey(Payment, on_delete=CASCADE)
    amount       = DecimalField(max_digits=12, decimal_places=2)
    reason       = TextField()
    status       = CharField(max_length=20, default='pending')
    created_at   = DateTimeField(auto_now_add=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| POST | `/payments/` | Tạo payment request |
| GET | `/payments/<id>/` | Chi tiết payment |
| GET | `/payments/order/<order_id>/` | Payment của đơn hàng |
| POST | `/payments/<id>/confirm/` | Xác nhận thanh toán (COD / staff) |
| POST | `/payments/<id>/refund/` | Yêu cầu hoàn tiền |
| POST | `/payments/webhook/` | Nhận callback từ payment gateway |

---

### 3.10 `comment-rate-service` _(mới hoàn toàn)_

**Trách nhiệm:** Quản lý đánh giá sao và bình luận của khách hàng về sách. Chỉ customer đã mua mới được đánh giá.

**Database:** `comment_rate_service_db`

**Models:**
```python
class Review(models.Model):
    book_id      = IntegerField()
    customer_id  = IntegerField()
    order_id     = IntegerField()       # FK logic — xác minh đã mua
    rating       = IntegerField()       # 1–5
    title        = CharField(max_length=200, blank=True)
    body         = TextField(blank=True)
    is_verified  = BooleanField(default=True)  # Đã mua = verified purchase
    is_visible   = BooleanField(default=True)  # Staff có thể ẩn
    helpful_count= IntegerField(default=0)
    created_at   = DateTimeField(auto_now_add=True)
    updated_at   = DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('book_id', 'customer_id', 'order_id')

class ReviewHelpful(models.Model):
    review       = ForeignKey(Review, on_delete=CASCADE)
    customer_id  = IntegerField()      # người bấm "hữu ích"

    class Meta:
        unique_together = ('review', 'customer_id')

class BookRatingSummary(models.Model):  # Denormalized cache
    book_id      = IntegerField(unique=True)
    avg_rating   = FloatField(default=0)
    total_reviews= IntegerField(default=0)
    rating_1     = IntegerField(default=0)
    rating_2     = IntegerField(default=0)
    rating_3     = IntegerField(default=0)
    rating_4     = IntegerField(default=0)
    rating_5     = IntegerField(default=0)
    updated_at   = DateTimeField(auto_now=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET | `/reviews/books/<book_id>/` | Danh sách review của sách |
| POST | `/reviews/` | Tạo review (customer đã mua) |
| GET | `/reviews/<id>/` | Chi tiết review |
| PUT | `/reviews/<id>/` | Sửa review (chính chủ) |
| DELETE | `/reviews/<id>/` | Xóa review (chính chủ hoặc staff) |
| PATCH | `/reviews/<id>/visibility/` | Ẩn/hiện (staff) |
| POST | `/reviews/<id>/helpful/` | Bấm hữu ích |
| GET | `/ratings/<book_id>/` | Tóm tắt rating (avg, phân bổ sao) |

---

### 3.11 `recommender-ai-service` _(mới hoàn toàn)_

**Trách nhiệm:** Gợi ý sách cá nhân hoá dựa trên lịch sử mua hàng, đánh giá, và hành vi duyệt web. Có thể dùng thuật toán đơn giản (collaborative filtering) hoặc tích hợp LLM về sau.

**Database:** `recommender_service_db`

**Models:**
```python
class UserBehavior(models.Model):
    EVENT_TYPES = [
        ('view', 'Xem sách'),
        ('add_cart', 'Thêm vào giỏ'),
        ('purchase', 'Mua'),
        ('rate', 'Đánh giá'),
    ]
    customer_id  = IntegerField()
    book_id      = IntegerField()
    event_type   = CharField(max_length=20, choices=EVENT_TYPES)
    value        = FloatField(default=1.0)  # rating value nếu event='rate'
    created_at   = DateTimeField(auto_now_add=True)

class RecommendationCache(models.Model):
    customer_id  = IntegerField(unique=True)
    book_ids     = JSONField()             # [id1, id2, ...] theo thứ tự ưu tiên
    algorithm    = CharField(max_length=50, default='collab_filter')
    computed_at  = DateTimeField(auto_now=True)

class SimilarBooks(models.Model):          # Item-based similarity
    book_id      = IntegerField(unique=True)
    similar_ids  = JSONField()             # [id1, id2, ...]
    computed_at  = DateTimeField(auto_now=True)
```

**Endpoints:**
| Method | URL | Mô tả |
|--------|-----|-------|
| GET | `/recommend/<customer_id>/` | Gợi ý cá nhân cho customer |
| GET | `/recommend/similar/<book_id>/` | Sách tương tự |
| GET | `/recommend/trending/` | Sách trending (không cần login) |
| POST | `/events/` | Ghi nhận hành vi (api-gateway gọi ngầm) |
| POST | `/recommend/recompute/<customer_id>/` | Tái tính gợi ý (trigger thủ công) |

**Giai đoạn 1 (đơn giản):**
- Trending = sách bán nhiều nhất trong 30 ngày (query từ order-service)
- Similar = cùng category (query từ catalog-service)
- Personal = sách trong cùng category với sách đã mua, chưa mua

**Giai đoạn 2:**
- Collaborative filtering (matrix factorization)
- Tích hợp OpenAI API để giải thích gợi ý bằng ngôn ngữ tự nhiên

---

### 3.12 `api-gateway` _(mở rộng)_

**Giữ nguyên:** Django Templates, Tailwind CDN, session auth cho customer.

**Thêm mới:**
- Route đến các service mới
- Token-based auth cho staff/manager (khác session-based cho customer)
- Trang lịch sử đơn hàng: `/orders/`
- Trang chi tiết đơn hàng: `/orders/<id>/`
- Trang tracking: `/orders/<id>/track/`
- Trang đánh giá sách: trong `/books/<id>/` (form + danh sách review)
- Section "Gợi ý cho bạn" trong trang chủ và trang sách
- Admin panel: mở rộng sang quản lý đơn hàng, staff

---

## 4. Sơ đồ giao tiếp giữa các Service

```
                     ┌─────────────────┐
                     │   api-gateway   │
                     └────────┬────────┘
          ┌──────────┬────────┼────────┬──────────┬──────────────┐
          ▼          ▼        ▼        ▼          ▼              ▼
      manager     staff   customer  catalog    book            cart
      service    service  service   service   service         service
          │          │        │        │          │              │
          │          └────────┼────────┼──────────┼──────────────┘
          │                   │        │          │
          │                   │    ┌───▼──────────▼──────────┐
          │                   │    │      order-service       │
          │                   │    │  (checkout coordinator)  │
          │                   │    └───┬──────────┬──────────┘
          │                   │        │          │
          │                   │        ▼          ▼
          │                   │    ship-service  pay-service
          │                   │
          │                   └──────────────────────────────────────┐
          │                                                          ▼
          │                                               comment-rate-service
          │                                                          │
          └──────────────────────────────────────────────────────────┤
                                                                     ▼
                                                         recommender-ai-service
```

**Luồng Checkout mới (thay thế checkout hiện tại):**
```
Browser POST /checkout/
  → api-gateway
    → order-service POST /orders/
      → book-service PATCH /books/<id>/ (reduce_stock × N items)
      → cart-service DELETE /carts/<id>/clear/
      → pay-service POST /payments/ (tạo payment)
      → ship-service POST /shipments/ (tạo shipment)
    ← order_id
  → redirect /orders/<order_id>/
```

---

## 5. Cơ sở dữ liệu

| Service | Database | Ghi chú |
|---------|----------|---------|
| manager-service | `manager_service_db` | Mới |
| staff-service | `staff_service_db` | Mới |
| customer-service | `customer_service_db` | Giữ + mở rộng |
| catalog-service | `catalog_service_db` | Mới |
| book-service | `book_service_db` | Giữ + thêm StockLog |
| cart-service | `cart_service_db` | Giữ + thêm trường |
| order-service | `order_service_db` | Mới |
| ship-service | `ship_service_db` | Mới |
| pay-service | `pay_service_db` | Mới |
| comment-rate-service | `comment_rate_service_db` | Mới |
| recommender-ai-service | `recommender_service_db` | Mới |
| api-gateway | `api_gateway_db` | Giữ nguyên |

**Cập nhật `01_create_databases.sql`:**
```sql
CREATE DATABASE manager_service_db;
CREATE DATABASE staff_service_db;
CREATE DATABASE customer_service_db;    -- đã có
CREATE DATABASE catalog_service_db;
CREATE DATABASE book_service_db;         -- đã có
CREATE DATABASE cart_service_db;         -- đã có
CREATE DATABASE order_service_db;
CREATE DATABASE ship_service_db;
CREATE DATABASE pay_service_db;
CREATE DATABASE comment_rate_service_db;
CREATE DATABASE recommender_service_db;
CREATE DATABASE api_gateway_db;          -- đã có
```

---

## 6. Ports

| Service | Port ngoài | Port trong container |
|---------|-----------|---------------------|
| api-gateway | 8000 | 8000 |
| book-service | 8001 | 8000 |
| cart-service | 8002 | 8000 |
| customer-service | 8003 | 8000 |
| catalog-service | 8004 | 8000 |
| order-service | 8005 | 8000 |
| pay-service | 8006 | 8000 |
| ship-service | 8007 | 8000 |
| staff-service | 8008 | 8000 |
| manager-service | 8009 | 8000 |
| comment-rate-service | 8010 | 8000 |
| recommender-ai-service | 8011 | 8000 |
| postgres | 5432 | 5432 |
| pgadmin | 8080 | 80 |

---

## 7. Lộ trình triển khai (Phased Rollout)

### Phase 0 — Chuẩn bị (1–2 ngày) ✅ HOÀN THÀNH
> Không thay đổi behavior, chỉ dọn dẹp nền tảng

- [x] Fix duplicate `put()`/`delete()` trong `book-service/app/views.py`
- [x] Xóa `ADMIN_EMAIL`/`ADMIN_PASSWORD` hardcode → chuyển sang manager-service auth
- [x] Thêm `is_available` field vào `Book` model
- [x] Thêm `added_at`, `unit_price` vào `CartItem`
- [x] Cập nhật `AGENT_CONTEXT.md` với port mapping mới
- [x] Cập nhật `01_create_databases.sql` với 8 database mới
- [x] Thêm `StockLog` model vào book-service
- [x] Thêm `created_at`, `updated_at` vào `Book` model
- [x] Thêm endpoints stock: `/books/<pk>/stock/`, `/books/<pk>/stock/restock/`, `/books/<pk>/stock/logs/`, `/books/<pk>/availability/`
- [x] Tạo migration `0003_book_availability_stocklog.py`
- [x] Tạo migration `0002_cartitem_added_at_unit_price.py` cho cart-service

### Phase 1 — Tách Identity (5–7 ngày) ✅ HOÀN THÀNH
> Ưu tiên: xây nền tảng auth trước

- [x] **manager-service**: models + login/verify endpoints
- [x] **staff-service**: models + CRUD + login/verify
- [x] **api-gateway**: thay `ADMIN_EMAIL` hardcode bằng call đến manager-service
- [x] Thêm `docker-compose` entries cho 2 service mới
- [x] Thêm admin panel routes dùng token từ manager-service
- [x] Seed data cho manager: `postgres/data/04_seed_manager.sql` (admin@booknest.vn / admin123)
- [x] Admin staff management: list, add, toggle active, delete
- [x] Admin manager management: list, add, delete (protect self-delete)

### Phase 2 — Tách Catalog (3–4 ngày) ✅ HOÀN THÀNH
> Mở rộng thông tin sách mà không ảnh hưởng kho

- [x] **catalog-service**: Category, Tag, BookCatalog models + CRUD
- [x] Migrate `search_name` và thêm `description`, `isbn`, `cover_id` vào BookCatalog
- [x] **api-gateway**: kết hợp book-service + catalog-service khi render book detail
- [x] **api-gateway**: enrich book list with catalog data (category_name, description)
- [x] Admin catalog management: admin_catalog_book, admin_categories, admin_add_category
- [ ] Cập nhật `books.html.j2`, `book_detail.html.j2` templates để hiển thị category/description (backend ready, templates pending)

### Phase 3 — Order & Pay (7–10 ngày) ✅ HOÀN THÀNH
> Core business logic — quan trọng nhất

- [x] **order-service**: Order, OrderItem, OrderStatusLog + full CRUD
- [x] **pay-service**: Payment (COD trước), Refund models + endpoints
- [x] **api-gateway**: thay `checkout` view bằng call đến order-service
- [x] Thêm routes: `/orders/`, `/orders/<id>/`, `/orders/<id>/cancel/`
- [x] Cập nhật `customer-service` thêm `CustomerAddress`, `CustomerToken`
- [x] Customer profile page: `/profile/`, update name, change password, manage addresses
- [x] Admin order management: list, detail, update status, auto-create shipment on confirm
- [x] Admin payment management: confirm payment (COD), request refund
- [ ] Template: trang lịch sử đơn hàng, chi tiết, checkout (backend ready, templates pending)

### Phase 4 — Shipping (3–5 ngày) ✅ HOÀN THÀNH

- [x] **ship-service**: Shipment, ShipmentLog + endpoints
- [x] **order-service**: khi status → `confirmed`, api-gateway auto-tạo shipment
- [x] **api-gateway**: route tracking `/orders/<id>/track/`
- [x] Admin: assign shipper, cập nhật trạng thái giao hàng
- [x] Auto-sync: shipment delivered → order delivered → payment confirmed (COD)
- [ ] Template: trang tracking (backend ready, template pending)

### Phase 5 — Comment & Rating (3–4 ngày) ✅ HOÀN THÀNH

- [x] **comment-rate-service**: Review, ReviewHelpful, BookRatingSummary + endpoints
- [x] **api-gateway**: submit review, toggle helpful vote
- [x] **api-gateway**: fetch reviews + rating summary in book_detail
- [x] Chỉ cho phép review nếu đã có order `delivered` chứa sách đó
- [ ] Rating stars component trong design system (backend ready, template pending)

### Phase 6 — Recommender AI (5–7 ngày) ✅ HOÀN THÀNH
> Giai đoạn cuối, phụ thuộc data từ các phase trước

- [x] **recommender-ai-service**: UserBehavior, RecommendationCache, SimilarBooks + endpoints
- [x] **api-gateway**: ghi nhận event `view` ngầm khi xem sách
- [x] **api-gateway**: ghi nhận event `add_cart` khi thêm vào giỏ
- [x] **api-gateway**: ghi nhận event `purchase` khi checkout thành công
- [x] **api-gateway**: ghi nhận event `rate` khi đánh giá sách
- [x] Home page: context `trending_books` + `personal_books` (backend ready)
- [x] Book detail: context `similar_books` (backend ready)
- [ ] Scheduled job (cron): recompute recommendations mỗi đêm (chưa cài)
- [ ] Templates: hiển thị sections gợi ý (backend ready, templates pending)

---

## 8. Quy tắc thiết kế thống nhất

### Cross-service references
```
# KHÔNG dùng:
class CartItem(models.Model):
    book = ForeignKey('book_service.Book')   # ❌ cross-DB FK

# DÙNG:
class CartItem(models.Model):
    book_id = IntegerField()                 # ✅ integer ID
```

### Snapshot pattern (quan trọng)
Khi tạo Order, luôn snapshot thông tin sách tại thời điểm đặt hàng:
```python
# ✅ Đúng — giá không đổi dù admin sửa giá sau
OrderItem.objects.create(
    book_id    = item['book_id'],
    book_title = book['title'],      # snapshot
    unit_price = book['price'],      # snapshot
    quantity   = item['quantity'],
)
```

### Error handling giữa services
```python
# Mọi call inter-service phải có timeout + fallback
try:
    r = requests.get(f"{SERVICE_URL}/...", timeout=5)
    r.raise_for_status()
    data = r.json()
except requests.Timeout:
    # fallback hoặc trả lỗi rõ ràng
except requests.ConnectionError:
    # service unavailable
except Exception:
    # generic fallback
```

### Auth token flow
```
Staff/Manager login:
  POST /staff/login/ → { token: "xxx", expires_at: "..." }
  
api-gateway giữ token trong session:
  session["staff_token"] = token
  
Mọi call đến protected endpoint:
  headers = { "X-Staff-Token": session["staff_token"] }
  
Service xác minh:
  GET /staff/verify/ với header trên → { valid: true, staff_id: 1, role: "warehouse" }
```

### Không dùng Django Admin của từng service
Tất cả quản trị đi qua api-gateway → admin panel UI → gọi service endpoints.

---

## 9. Những điều KHÔNG thay đổi

| Thành phần | Lý do giữ nguyên |
|-----------|------------------|
| PostgreSQL 1 server, nhiều DB | Đủ cho scale hiện tại, đơn giản hơn nhiều DB server |
| Podman Compose | Không cần Kubernetes ở giai đoạn này |
| Django + DRF cho mỗi service | Consistent tech stack, team quen |
| Tailwind CDN (không build) | Templates thay đổi nhiều, không cần build pipeline |
| Session-based auth cho customer | Đơn giản, hoạt động tốt |
| HTTP REST đồng bộ | Đủ cho quy mô hiện tại, dễ debug hơn message queue |

---

## 10. Cập nhật AGENT_CONTEXT.md sau mỗi Phase

Sau mỗi phase hoàn thành, cập nhật các mục sau trong `AGENT_CONTEXT.md`:
- Mục 1: Sơ đồ kiến trúc (thêm service mới)
- Mục 2: Cấu trúc thư mục
- Mục 3: Ports
- Mục 4: API của service mới
- Mục 6: Bảng dữ liệu (nếu thêm seed mới)
- Mục 7: Luồng nghiệp vụ (checkout, auth, v.v.)
- Mục 9: Bảng vấn đề đã biết

---

---

## 11. Tổng kết triển khai

### Đã hoàn thành (Backend — Models, Views, URLs, Serializers, Migrations, Docker Compose)
- ✅ Phase 0: Chuẩn bị cơ sở hạ tầng
- ✅ Phase 1: staff-service + manager-service + admin auth integration
- ✅ Phase 2: catalog-service + admin catalog management
- ✅ Phase 3: order-service + pay-service + customer extensions
- ✅ Phase 4: ship-service + auto-sync order/shipment/payment
- ✅ Phase 5: comment-rate-service + review/rating APIs
- ✅ Phase 6: recommender-ai-service + event tracking

### Còn lại (Frontend — Templates)
- ⬜ Cập nhật templates: orders.html.j2, order_detail.html.j2, order_track.html.j2
- ⬜ Cập nhật templates: profile.html.j2, checkout form với shipping address
- ⬜ Cập nhật templates: admin_orders.html.j2, admin_order_detail.html.j2
- ⬜ Cập nhật templates: admin_staff.html.j2, admin_managers.html.j2
- ⬜ Cập nhật templates: admin_categories.html.j2, admin_catalog_book.html.j2
- ⬜ Cập nhật book_detail.html.j2 với reviews, ratings, similar books
- ⬜ Cập nhật home.html.j2 với trending/personal recommendations
- ⬜ Rating stars component trong design system
- ⬜ Cron job cho recommender recompute

### Seed data cần chạy sau khi khởi động
```bash
# 1. Khởi động toàn bộ (migrate tự động)
podman-compose up -d

# 2. Seed sách (nếu chưa có)
podman exec -i bookstore_05-postgres-1 psql -U postgres -d book_service_db < postgres/data/02_seed_books.sql
podman exec -i bookstore_05-postgres-1 psql -U postgres -d book_service_db < postgres/data/03_update_search_names.sql

# 3. Seed manager account
podman exec -i bookstore_05-postgres-1 psql -U postgres -d manager_service_db < postgres/data/04_seed_manager.sql
```

---

*Tài liệu này là kế hoạch sống — cập nhật khi có quyết định thiết kế mới.*  
*Phiên bản: 2.0 | Cập nhật lần cuối: 2025 — Tất cả 6 phases backend đã triển khai*