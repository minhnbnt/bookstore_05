from django.db import models


class ClothingCategory(models.Model):
    CATEGORY_CHOICES = [
        ("tshirt", "Áo Thun"),
        ("shirt", "Áo Sơ Mi"),
        ("pants", "Quần Dài"),
        ("shorts", "Quần Short"),
        ("dress", "Váy"),
        ("skirt", "Chân Váy"),
        ("jacket", "Áo Khoác"),
        ("hoodie", "Áo Hoodie"),
        ("shoes", "Giày"),
        ("accessory", "Phụ Kiện"),
    ]

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        "self",
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="children",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = "Clothing Categories"

    def __str__(self):
        return self.name


class ClothingItem(models.Model):
    SIZE_CHOICES = [
        ("XS", "XS"),
        ("S", "S"),
        ("M", "M"),
        ("L", "L"),
        ("XL", "XL"),
        ("XXL", "XXL"),
        ("EU38", "EU38"),
        ("EU39", "EU39"),
        ("EU40", "EU40"),
        ("EU41", "EU41"),
        ("EU42", "EU42"),
        ("EU43", "EU43"),
        ("EU44", "EU44"),
    ]

    COLOR_CHOICES = [
        ("black", "Đen"),
        ("white", "Trắng"),
        ("red", "Đỏ"),
        ("blue", "Xanh Dương"),
        ("green", "Xanh Lá"),
        ("yellow", "Vàng"),
        ("orange", "Cam"),
        ("purple", "Tím"),
        ("pink", "Hồng"),
        ("brown", "Nâu"),
        ("gray", "Xám"),
        ("navy", "Navy"),
        ("beige", "Be"),
        ("multicolor", "Nhiều Màu"),
    ]

    MATERIAL_CHOICES = [
        ("cotton", "Cotton"),
        ("polyester", "Polyester"),
        ("denim", "Denim"),
        ("silk", "Lụa"),
        ("wool", "Len"),
        ("linen", "Vải Lanh"),
        ("leather", "Da"),
        ("nylon", "Nylon"),
        ("spandex", "Spandex"),
        ("blend", "Vải Pha"),
    ]

    name = models.CharField(max_length=255)
    category = models.ForeignKey(
        ClothingCategory,
        on_delete=models.SET_NULL,
        null=True,
        related_name="items",
    )
    price = models.DecimalField(max_digits=10, decimal_places=2)
    material = models.CharField(
        max_length=50,
        choices=MATERIAL_CHOICES,
        default="cotton",
    )
    description = models.TextField(blank=True)
    image_url = models.URLField(max_length=500, blank=True)
    search_name = models.CharField(
        max_length=255,
        blank=True,
        default="",
        help_text="Tên tìm kiếm dùng cho việc lấy ảnh sản phẩm",
    )
    is_available = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    @property
    def total_stock(self):
        return sum(v.stock for v in self.variants.all())


class ClothingVariant(models.Model):
    clothing_item = models.ForeignKey(
        ClothingItem,
        on_delete=models.CASCADE,
        related_name="variants",
    )
    size = models.CharField(max_length=10, choices=ClothingItem.SIZE_CHOICES)
    color = models.CharField(max_length=20, choices=ClothingItem.COLOR_CHOICES)
    stock = models.IntegerField(default=0)
    sku = models.CharField(max_length=50, unique=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("clothing_item", "size", "color")

    def __str__(self):
        return f"{self.clothing_item.name} - {self.size}/{self.get_color_display()}"


class StockLog(models.Model):
    REASON_CHOICES = [
        ("order", "Đơn Hàng"),
        ("restock", "Nhập Hàng"),
        ("adjustment", "Điều Chỉnh"),
        ("return", "Trả Hàng"),
        ("damage", "Hư Hỏng"),
    ]

    variant = models.ForeignKey(
        ClothingVariant,
        on_delete=models.CASCADE,
        related_name="stock_logs",
    )
    delta = models.IntegerField(help_text="+N for restock, -N for orders")
    reason = models.CharField(max_length=50, choices=REASON_CHOICES)
    reference_id = models.IntegerField(null=True, blank=True)
    note = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"StockLog(variant={self.variant_id}, delta={self.delta}, reason={self.reason})"
