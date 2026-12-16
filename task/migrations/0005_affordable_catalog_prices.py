from decimal import Decimal

from django.db import migrations


PRICE_CHANGES = {
    'Everyday Linen Shirt': (Decimal('1499.00'), Decimal('999.00')),
    'Weekend Sneakers': (Decimal('2299.00'), Decimal('1499.00')),
    'Sculpted Gold Hoops': (Decimal('899.00'), Decimal('599.00')),
    'Daily Glow Serum': (Decimal('1199.00'), Decimal('799.00')),
    'Cloud Knit Throw': (Decimal('1799.00'), Decimal('1199.00')),
    'Studio Headphones': (Decimal('3499.00'), Decimal('2499.00')),
    'Ribbed Everyday Tote': (Decimal('1299.00'), Decimal('899.00')),
    'Soft Knit Cardigan': (Decimal('2099.00'), Decimal('1399.00')),
    'Ceramic Table Set': (Decimal('1599.00'), Decimal('999.00')),
    'Classic Leather Loafers': (Decimal('2799.00'), Decimal('1799.00')),
    'Velvet Matte Lip Color': (Decimal('749.00'), Decimal('499.00')),
    'Pocket Bluetooth Speaker': (Decimal('2499.00'), Decimal('1699.00')),
}


def lower_seeded_prices(apps, schema_editor):
    Product = apps.get_model('task', 'Product')
    for name, (old_price, new_price) in PRICE_CHANGES.items():
        Product.objects.filter(name=name, price=old_price).update(price=new_price)


def restore_seeded_prices(apps, schema_editor):
    Product = apps.get_model('task', 'Product')
    for name, (old_price, new_price) in PRICE_CHANGES.items():
        Product.objects.filter(name=name, price=new_price).update(price=old_price)


class Migration(migrations.Migration):
    dependencies = [
        ('task', '0004_address_customeraccount_order_orderitem_product_wishlistitem'),
    ]

    operations = [
        migrations.RunPython(lower_seeded_prices, restore_seeded_prices),
    ]
