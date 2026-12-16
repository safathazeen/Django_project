from django.db import models

class Task(models.Model):
    CATEGORY_CHOICES = [
        ('Fruits & Vegetables', 'Fruits & Vegetables'),
        ('Dairy & Eggs', 'Dairy & Eggs'),
        ('Bakery', 'Bakery'),
        ('Pantry', 'Pantry'),
        ('Frozen', 'Frozen'),
        ('Household', 'Household'),
        ('Other', 'Other'),
    ]

    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=50, choices=CATEGORY_CHOICES, default='Other')
    quantity = models.PositiveIntegerField(default=1)
    completed = models.BooleanField(default=False)

    def __str__(self):
        return self.title


class Product(models.Model):
    CATEGORY_CHOICES = [
        ('Clothing', 'Clothing'),
        ('Footwear', 'Footwear'),
        ('Accessories', 'Accessories'),
        ('Beauty', 'Beauty'),
        ('Home', 'Home & Living'),
        ('Electronics', 'Electronics'),
    ]

    name = models.CharField(max_length=160)
    description = models.TextField(blank=True)
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    image_url = models.URLField(blank=True)
    emoji = models.CharField(max_length=8, default='✨')
    badge = models.CharField(max_length=30, blank=True)
    stock = models.PositiveIntegerField(default=20)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ('id',)

    def __str__(self):
        return self.name


class CustomerAccount(models.Model):
    session_key = models.CharField(max_length=40, unique=True)
    full_name = models.CharField(max_length=120, blank=True)
    email = models.EmailField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.full_name or self.email or 'Storefront guest'


class Address(models.Model):
    account = models.ForeignKey(CustomerAccount, on_delete=models.CASCADE, related_name='addresses')
    label = models.CharField(max_length=40, default='Home')
    recipient = models.CharField(max_length=120)
    line = models.TextField()
    city = models.CharField(max_length=80)
    state = models.CharField(max_length=80)
    postal_code = models.CharField(max_length=12)
    is_default = models.BooleanField(default=False)

    def __str__(self):
        return f'{self.label} — {self.city}'


class WishlistItem(models.Model):
    account = models.ForeignKey(CustomerAccount, on_delete=models.CASCADE, related_name='wishlist_items')
    product = models.ForeignKey(Product, on_delete=models.CASCADE, related_name='wishlisted_by')
    added_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('account', 'product')


class Order(models.Model):
    STATUS_CHOICES = [
        ('placed', 'Placed'),
        ('return_requested', 'Return requested'),
        ('exchange_requested', 'Exchange requested'),
    ]

    account = models.ForeignKey(CustomerAccount, on_delete=models.CASCADE, related_name='orders')
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='placed')
    total = models.DecimalField(max_digits=10, decimal_places=2)
    shipping_name = models.CharField(max_length=120)
    shipping_email = models.EmailField()
    shipping_phone = models.CharField(max_length=20)
    shipping_address = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return f'Order #{self.pk}'


class OrderItem(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='items')
    product = models.ForeignKey(Product, on_delete=models.SET_NULL, null=True, blank=True)
    product_name = models.CharField(max_length=160)
    unit_price = models.DecimalField(max_digits=10, decimal_places=2)
    quantity = models.PositiveIntegerField()
    free_quantity = models.PositiveIntegerField(default=0)

    @property
    def line_total(self):
        return self.unit_price * (self.quantity - self.free_quantity)


