from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0002_cartitem_added_at_unit_price"),
    ]

    operations = [
        migrations.AddField(
            model_name="cartitem",
            name="product_type",
            field=models.CharField(
                choices=[("book", "Sách"), ("clothing", "Quần Áo")],
                default="book",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="cartitem",
            name="variant_id",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="cartitem",
            name="book_id",
            field=models.IntegerField(blank=True, null=True),
        ),
    ]
