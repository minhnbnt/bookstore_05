from django.db import models
from django.utils.text import slugify


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    parent = models.ForeignKey(
        'self', null=True, blank=True, on_delete=models.SET_NULL,
        related_name='children'
    )

    class Meta:
        verbose_name_plural = 'categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Tag(models.Model):
    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(unique=True)

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class BookCatalog(models.Model):
    book_id = models.IntegerField(unique=True)  # FK logic to book-service
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    tags = models.ManyToManyField(Tag, blank=True)
    cover_id = models.CharField(max_length=50, blank=True)  # Open Library cover_i
    language = models.CharField(max_length=10, default='vi')
    pages = models.IntegerField(null=True, blank=True)
    publisher = models.CharField(max_length=255, blank=True)
    published_at = models.DateField(null=True, blank=True)
    description = models.TextField(blank=True)
    isbn = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return f"BookCatalog(book_id={self.book_id})"