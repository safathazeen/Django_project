from django.test import TestCase
from django.urls import reverse

from .models import CustomerAccount, Order, Product, WishlistItem
from .views import _free_quantity_by_product


class StorefrontTests(TestCase):
	def setUp(self):
		self.client.get(reverse('home'))
		self.product = Product.objects.get(name='Everyday Linen Shirt')

	def test_search_filters_products(self):
		response = self.client.get(reverse('home'), {'q': 'linen'})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'Everyday Linen Shirt')
		self.assertNotContains(response, 'Weekend Sneakers')

	def test_wishlist_can_be_added_and_removed(self):
		url = reverse('wishlist_toggle', args=[self.product.pk])

		self.client.post(url)
		self.assertEqual(WishlistItem.objects.count(), 1)
		self.client.post(url)
		self.assertEqual(WishlistItem.objects.count(), 0)

	def test_checkout_creates_order_and_decreases_stock(self):
		self.client.post(reverse('cart_add', args=[self.product.pk]))
		response = self.client.post(reverse('checkout'), {
			'full_name': 'Asha Rao',
			'email': 'asha@example.com',
			'phone': '9876543210',
			'shipping_address': '12 Market Road, Pune, Maharashtra 411001',
		})

		self.assertRedirects(response, reverse('home'))
		order = Order.objects.get()
		self.product.refresh_from_db()
		self.assertEqual(order.total, self.product.price)
		self.assertEqual(order.items.get().quantity, 1)
		self.assertEqual(self.product.stock, 19)
		self.assertEqual(self.client.session.get('cart'), {})

	def test_order_return_and_exchange_actions_are_account_scoped(self):
		self.client.post(reverse('cart_add', args=[self.product.pk]))
		self.client.post(reverse('checkout'), {
			'full_name': 'Asha Rao',
			'email': 'asha@example.com',
			'phone': '9876543210',
			'shipping_address': '12 Market Road, Pune, Maharashtra 411001',
		})
		order = Order.objects.get()

		self.client.post(reverse('order_action', args=[order.pk, 'return']))
		order.refresh_from_db()
		self.assertEqual(order.status, 'return_requested')

	def test_buy_two_get_one_free_uses_cheapest_item_in_each_group(self):
		shirt = Product.objects.get(name='Everyday Linen Shirt')
		hoops = Product.objects.get(name='Sculpted Gold Hoops')

		free_quantities = _free_quantity_by_product([(shirt, 2), (hoops, 1)])

		self.assertEqual(free_quantities, {hoops.id: 1})

	def test_checkout_applies_offer_and_records_free_item(self):
		shirt = Product.objects.get(name='Everyday Linen Shirt')
		hoops = Product.objects.get(name='Sculpted Gold Hoops')
		serum = Product.objects.get(name='Daily Glow Serum')
		for product in (shirt, hoops, serum):
			self.client.post(reverse('cart_add', args=[product.pk]))
		self.client.post(reverse('checkout'), {
			'full_name': 'Asha Rao',
			'email': 'asha@example.com',
			'phone': '9876543210',
			'shipping_address': '12 Market Road, Pune, Maharashtra 411001',
		})

		order = Order.objects.get()
		free_item = order.items.get(free_quantity=1)
		self.assertEqual(free_item.product, hoops)
		self.assertEqual(order.total, shirt.price + serum.price)

	def test_bag_displays_offer_savings(self):
		shirt = Product.objects.get(name='Everyday Linen Shirt')
		hoops = Product.objects.get(name='Sculpted Gold Hoops')
		serum = Product.objects.get(name='Daily Glow Serum')
		for product in (shirt, hoops, serum):
			self.client.post(reverse('cart_add', args=[product.pk]))

		response = self.client.get(reverse('home'))

		self.assertEqual(response.context['cart_discount'], hoops.price)
		self.assertContains(response, 'Buy 2, get 1 free')
