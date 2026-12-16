from django.contrib import admin
from .models import Address, CustomerAccount, Order, OrderItem, Product, Task, WishlistItem

admin.site.register(Task)
admin.site.register(Product)
admin.site.register(CustomerAccount)
admin.site.register(Address)
admin.site.register(WishlistItem)
admin.site.register(Order)
admin.site.register(OrderItem)