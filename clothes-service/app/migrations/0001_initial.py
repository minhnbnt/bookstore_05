import django.core.validators
from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="ClothingCategory",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=100, unique=True)),
                ("slug", models.SlugField(unique=True)),
                ("description", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "parent",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="children",
                        to="app.clothingcategory",
                    ),
                ),
            ],
            options={"verbose_name_plural": "Clothing Categories",},
        ),
        migrations.CreateModel(
            name="ClothingItem",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("name", models.CharField(max_length=255)),
                (
                    "price",
                    models.DecimalField(decimal_places=2, max_digits=10),
                ),
                (
                    "material",
                    models.CharField(
                        choices=[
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
                        ],
                        default="cotton",
                        max_length=50,
                    ),
                ),
                ("description", models.TextField(blank=True)),
                ("image_url", models.URLField(blank=True, max_length=500)),
                (
                    "search_name",
                    models.CharField(
                        blank=True,
                        default="",
                        help_text="Tên tìm kiếm dùng cho việc lấy ảnh sản phẩm",
                        max_length=255,
                    ),
                ),
                ("is_available", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "category",
                    models.ForeignKey(
                        null=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="items",
                        to="app.clothingcategory",
                    ),
                ),
            ],
        ),
        migrations.CreateModel(
            name="ClothingVariant",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "size",
                    models.CharField(
                        choices=[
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
                        ],
                        max_length=10,
                    ),
                ),
                (
                    "color",
                    models.CharField(
                        choices=[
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
                        ],
                        max_length=20,
                    ),
                ),
                ("stock", models.IntegerField(default=0)),
                ("sku", models.CharField(max_length=50, unique=True)),
                ("is_active", models.BooleanField(default=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "clothing_item",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="variants",
                        to="app.clothingitem",
                    ),
                ),
            ],
            options={"unique_together": {("clothing_item", "size", "color")},},
        ),
        migrations.CreateModel(
            name="StockLog",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "delta",
                    models.IntegerField(
                        help_text="+N for restock, -N for orders"
                    ),
                ),
                (
                    "reason",
                    models.CharField(
                        choices=[
                            ("order", "Đơn Hàng"),
                            ("restock", "Nhập Hàng"),
                            ("adjustment", "Điều Chỉnh"),
                            ("return", "Trả Hàng"),
                            ("damage", "Hư Hỏng"),
                        ],
                        max_length=50,
                    ),
                ),
                ("reference_id", models.IntegerField(blank=True, null=True)),
                ("note", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                (
                    "variant",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="stock_logs",
                        to="app.clothingvariant",
                    ),
                ),
            ],
        ),
    ]
