"""config URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/3.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path

from task import views

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', views.home, name='home'),
    path('tasks/create/', views.create_task, name='task_create'),
    path('tasks/<int:task_id>/update/', views.update_task, name='task_update'),
    path('tasks/<int:task_id>/toggle/', views.toggle_task, name='task_toggle'),
    path('tasks/<int:task_id>/delete/', views.delete_task, name='task_delete'),
    path('cart/add/<int:product_id>/', views.add_to_cart, name='cart_add'),
    path('cart/update/', views.update_cart, name='cart_update'),
    path('wishlist/toggle/<int:product_id>/', views.toggle_wishlist, name='wishlist_toggle'),
    path('checkout/', views.checkout, name='checkout'),
    path('orders/<int:order_id>/<str:action>/', views.order_action, name='order_action'),
    path('account/save/', views.save_account, name='account_save'),
    path('account/address/add/', views.add_address, name='address_add'),
    path('account/remove/', views.remove_account, name='account_remove'),
]
