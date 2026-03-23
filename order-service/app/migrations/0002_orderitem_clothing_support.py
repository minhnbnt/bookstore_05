import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("app", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="orderitem",
            name="product_type",
            field=models.CharField(
                choices=[("book", "Sách"), ("clothing", "Quần Áo")],
                default="book",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="variant_id",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="clothing_name",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="clothing_size",
            field=models.CharField(blank=True, max_length=10),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="clothing_color",
            field=models.CharField(blank=True, max_length=20),
        ),
        migrations.AddField(
            model_name="orderitem",
            name="clothing_material",
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.AlterField(
            model_name="orderitem",
            name="book_id",
            field=models.IntegerField(blank=True, null=True),
        ),
        migrations.AlterField(
            model_name="orderitem",
            name="book_title",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AlterField(
            model_name="orderitem",
            name="book_author",
            field=models.CharField(blank=True, max_length=255),
        ),
    ]
