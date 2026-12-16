from decimal import Decimal

from django.contrib import messages
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Address, CustomerAccount, Order, OrderItem, Product, Task, WishlistItem


def home(request):
    _seed_products()
    products = Product.objects.filter(is_active=True)
    query = request.GET.get('q', '').strip()
    category = request.GET.get('category', '').strip()
    if query:
        products = products.filter(name__icontains=query) | products.filter(description__icontains=query)
    if category and category != 'All':
        products = products.filter(category=category)

    account = _current_account(request, create=False)
    wished_ids = set(account.wishlist_items.values_list('product_id', flat=True)) if account else set()
    cart = request.session.get('cart', {})
    cart_items = []
    raw_cart_lines = []
    for product_id, quantity in cart.items():
        try:
            product = Product.objects.get(pk=int(product_id), is_active=True)
            quantity = min(max(int(quantity), 1), product.stock)
        except (Product.DoesNotExist, TypeError, ValueError):
            continue
        raw_cart_lines.append((product, quantity))

    free_quantities = _free_quantity_by_product(raw_cart_lines)
    cart_subtotal = sum((product.price * quantity for product, quantity in raw_cart_lines), Decimal('0.00'))
    cart_discount = Decimal('0.00')
    cart_total = Decimal('0.00')
    for product, quantity in raw_cart_lines:
        free_quantity = free_quantities.get(product.id, 0)
        line_total = product.price * (quantity - free_quantity)
        cart_discount += product.price * free_quantity
        cart_total += line_total
        cart_items.append({
            'product': product,
            'quantity': quantity,
            'free_quantity': free_quantity,
            'original_total': product.price * quantity,
            'line_total': line_total,
        })

    product_cards = [{'product': product, 'wished': product.id in wished_ids} for product in products]
    return render(request, 'task/storefront.html', {
        'products': product_cards,
        'query': query,
        'selected_category': category or 'All',
        'categories': Product.CATEGORY_CHOICES,
        'account': account,
        'addresses': account.addresses.all() if account else [],
        'orders': account.orders.prefetch_related('items').all() if account else [],
        'wishlist': account.wishlist_items.select_related('product').all() if account else [],
        'cart_items': cart_items,
        'cart_count': sum(item['quantity'] for item in cart_items),
        'cart_subtotal': cart_subtotal,
        'cart_discount': cart_discount,
        'cart_total': cart_total,
    })


def _current_account(request, create=False):
    session_key = request.session.session_key
    if not session_key and create:
        request.session.create()
        session_key = request.session.session_key
    if not session_key:
        return None
    account = CustomerAccount.objects.filter(session_key=session_key).first()
    if account is None and create:
        account = CustomerAccount.objects.create(session_key=session_key)
    return account


def _free_quantity_by_product(lines):
    """Return the number of free units per product: cheapest unit per group of 3."""
    free_count = sum(quantity for _, quantity in lines) // 3
    free_quantities = {}
    for product, quantity in sorted(lines, key=lambda line: (line[0].price, line[0].id)):
        if not free_count:
            break
        free_quantity = min(quantity, free_count)
        free_quantities[product.id] = free_quantity
        free_count -= free_quantity
    return free_quantities


def _seed_products():
    demo_products = [
        ('Everyday Linen Shirt', 'Breathable linen blend with an easy, relaxed fit.', 'Clothing', '₹999', '👕', 'BESTSELLER', 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?auto=format&fit=crop&w=900&q=85'),
        ('Weekend Sneakers', 'Lightweight everyday sneakers made for all-day comfort.', 'Footwear', '₹1,499', '👟', 'NEW', 'https://images.unsplash.com/photo-1542291026-7eec264c27ff?auto=format&fit=crop&w=900&q=85'),
        ('Sculpted Gold Hoops', 'A polished, lightweight pair for your everyday edit.', 'Accessories', '₹599', '✨', 'TRENDING', 'https://images.unsplash.com/photo-1535632066927-ab7c9ab60908?auto=format&fit=crop&w=900&q=85'),
        ('Daily Glow Serum', 'A hydrating vitamin C serum for a fresh, dewy glow.', 'Beauty', '₹799', '🧴', 'TOP RATED', 'https://images.unsplash.com/photo-1608248543803-ba4f8c70ae0b?auto=format&fit=crop&w=900&q=85'),
        ('Cloud Knit Throw', 'Soft, textured cotton throw for slow Sunday mornings.', 'Home', '₹1,199', '🛋️', 'JUST IN', 'https://images.unsplash.com/photo-1600210492486-724fe5c67fb0?auto=format&fit=crop&w=900&q=85'),
        ('Studio Headphones', 'Immersive sound and a comfortable wireless fit.', 'Electronics', '₹2,499', '🎧', 'POPULAR', 'https://images.unsplash.com/photo-1505740420928-5e560c06d30e?auto=format&fit=crop&w=900&q=85'),
        ('Ribbed Everyday Tote', 'Roomy, durable carryall with a clean minimal shape.', 'Accessories', '₹899', '👜', '', 'https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=900&q=85'),
        ('Soft Knit Cardigan', 'A light layering piece in a warm neutral shade.', 'Clothing', '₹1,399', '🧶', 'SALE', 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?auto=format&fit=crop&w=900&q=85'),
        ('Ceramic Table Set', 'Hand-finished pieces to make everyday meals special.', 'Home', '₹999', '🍶', 'HANDMADE', 'https://images.unsplash.com/photo-1603199506016-b9a594b593c0?auto=format&fit=crop&w=900&q=85'),
        ('Classic Leather Loafers', 'A timeless wardrobe staple with a cushioned sole.', 'Footwear', '₹1,799', '👞', '', 'https://images.unsplash.com/photo-1531310197839-ccf54634509e?auto=format&fit=crop&w=900&q=85'),
        ('Velvet Matte Lip Color', 'Comfortable color with a soft, velvet-matte finish.', 'Beauty', '₹499', '💄', 'CUSTOMER FAVE', 'https://images.unsplash.com/photo-1586495777744-4413f21062fa?auto=format&fit=crop&w=900&q=85'),
        ('Pocket Bluetooth Speaker', 'A compact speaker with rich sound on the go.', 'Electronics', '₹1,699', '🔊', 'GIFT PICK', 'https://images.unsplash.com/photo-1608043152269-423dbba4e7e1?auto=format&fit=crop&w=900&q=85'),
        ('Sunday Cotton Tee', 'An easy, soft cotton tee you will reach for on repeat.', 'Clothing', '₹699', '👚', 'EASY ESSENTIAL', 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Denim', 'A relaxed straight-leg fit made for everyday plans.', 'Clothing', '₹1,299', '👖', 'WARDROBE FAVE', 'https://images.unsplash.com/photo-1542272604-787c3835535d?auto=format&fit=crop&w=900&q=85'),
        ('Canvas Day Sneakers', 'Light canvas sneakers for errands, walks and everything.', 'Footwear', '₹1,099', '👟', 'UNDER ₹1,200', 'https://images.unsplash.com/photo-1525966222134-fcfa99b8ae77?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Slides', 'Cushioned slip-on slides for easy days at home or out.', 'Footwear', '₹699', '🩴', '', 'https://images.unsplash.com/photo-1603487742131-4160ec999306?auto=format&fit=crop&w=900&q=85'),
        ('Beaded Colour Bracelet', 'A cheerful little accent, made to stack and mix.', 'Accessories', '₹399', '📿', 'SMALL JOY', 'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?auto=format&fit=crop&w=900&q=85'),
        ('Mini Crossbody Bag', 'A compact hands-free bag for your everyday essentials.', 'Accessories', '₹999', '👜', 'JUST RIGHT', 'https://images.unsplash.com/photo-1548036328-c9fa89d128fa?auto=format&fit=crop&w=900&q=85'),
        ('Dew Drop Face Moisturiser', 'A lightweight daily moisturiser for soft, happy skin.', 'Beauty', '₹599', '🧴', 'DAILY FAVOURITE', 'https://images.unsplash.com/photo-1556229010-6c3f2c9ca5f8?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Hand Cream Duo', 'Two pocket-sized creams for a little care on the go.', 'Beauty', '₹349', '🌸', 'GIFTABLE', 'https://images.unsplash.com/photo-1601049541289-9b1b7bbbfe19?auto=format&fit=crop&w=900&q=85'),
        ('Ribbed Ceramic Mug', 'A tactile stoneware mug for your favourite slow-morning drink.', 'Home', '₹449', '☕', 'HAND FINISHED', 'https://images.unsplash.com/photo-1514228742587-6b1558fcca3d?auto=format&fit=crop&w=900&q=85'),
        ('Soft Cotton Cushion Cover', 'A simple textured cover to refresh your favourite corner.', 'Home', '₹599', '🧸', '', 'https://images.unsplash.com/photo-1584100936595-c0654b55a2e2?auto=format&fit=crop&w=900&q=85'),
        ('Braided USB-C Cable', 'A durable fast-charge cable with a tangle-resistant braid.', 'Electronics', '₹399', '🔌', 'DAILY TECH', 'https://images.unsplash.com/photo-1612815154858-60aa4c59eaa6?auto=format&fit=crop&w=900&q=85'),
        ('Compact Wireless Mouse', 'A quiet, comfortable wireless mouse for work and study.', 'Electronics', '₹899', '🖱️', 'WORKDAY PICK', 'https://images.unsplash.com/photo-1527814050087-3793815479db?auto=format&fit=crop&w=900&q=85'),
        ('Floral Day Dress', 'A breezy floral dress with a flattering everyday fit.', 'Clothing', '₹1,299', '👗', 'GIRLS’ FAVOURITE', 'https://images.unsplash.com/photo-1496747611176-843222e1e57c?auto=format&fit=crop&w=900&q=85'),
        ('Pastel Co-ord Set', 'A comfy matching top and trouser set in a soft pastel shade.', 'Clothing', '₹1,499', '🩷', 'MATCHING SET', 'https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=900&q=85'),
        ('Puff Sleeve Blouse', 'A sweet puff-sleeve blouse that dresses up denim with ease.', 'Clothing', '₹899', '👚', 'NEW SEASON', 'https://images.unsplash.com/photo-1564257577-6a4f5b5c5b15?auto=format&fit=crop&w=900&q=85'),
        ('High-Rise Wide-Leg Jeans', 'Easy wide-leg denim with a comfortable high-rise waist.', 'Clothing', '₹1,399', '👖', 'EASY FIT', 'https://images.unsplash.com/photo-1541099649105-f69ad21f3246?auto=format&fit=crop&w=900&q=85'),
        ('Soft Lounge Pyjama Set', 'A breathable button-up set for cosy nights and slow mornings.', 'Clothing', '₹1,199', '🌙', 'NIGHT-IN PICK', 'https://images.unsplash.com/photo-1515886657613-9f3515b0c78f?auto=format&fit=crop&w=900&q=85'),
        ('Ruffle Hem Skirt', 'A lightweight swishy skirt that makes getting dressed fun.', 'Clothing', '₹899', '🌷', 'UNDER ₹1,000', 'https://images.unsplash.com/photo-1583496661160-fb5886a0aaaa?auto=format&fit=crop&w=900&q=85'),
        ('Cropped Denim Jacket', 'A go-with-everything cropped layer for breezy evenings.', 'Clothing', '₹1,599', '🧥', 'LAYER UP', 'https://images.unsplash.com/photo-1548624149-fbe2a9f434f9?auto=format&fit=crop&w=900&q=85'),
        ('Ribbed Knit Tank', 'A soft-stretch ribbed tank made for sunny-day layering.', 'Clothing', '₹549', '☀️', 'EVERYDAY BASIC', 'https://images.unsplash.com/photo-1551488831-00ddcb6c6bd3?auto=format&fit=crop&w=900&q=85'),
        ('Satin Feel Cami Top', 'A silky-feel camisole that layers beautifully or shines on its own.', 'Clothing', '₹699', '✨', 'NIGHT OUT', 'https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?auto=format&fit=crop&w=900&q=85'),
        ('Oversized Weekend Tee', 'A roomy, soft cotton tee for laid-back weekends and easy layering.', 'Clothing', '₹599', '👕', 'RELAXED FIT', 'https://images.unsplash.com/photo-1521572163474-6864f9cf17ab?auto=format&fit=crop&w=900&q=85'),
        ('Linen Blend Tunic Top', 'An airy tunic with an easy drape for warm, sunny days.', 'Clothing', '₹999', '🌿', 'BREEZY PICK', 'https://images.unsplash.com/photo-1564257577-6a4f5b5c5b15?auto=format&fit=crop&w=900&q=85'),
        ('Cropped Everyday Cardigan', 'A lightweight cropped layer with soft buttons and a cosy feel.', 'Clothing', '₹1,099', '🧶', 'EASY LAYER', 'https://images.unsplash.com/photo-1576566588028-4147f3842f27?auto=format&fit=crop&w=900&q=85'),
        ('Classic Button-Down Shirt', 'A versatile shirt that looks lovely tucked in or worn loose.', 'Clothing', '₹1,099', '🤍', 'WARDROBE STAPLE', 'https://images.unsplash.com/photo-1596755094514-f87e34085b2c?auto=format&fit=crop&w=900&q=85'),
        ('One-Shoulder Party Top', 'A fun one-shoulder shape for celebrations and evenings out.', 'Clothing', '₹899', '💃', 'PARTY READY', 'https://images.unsplash.com/photo-1539008835657-9e8e9680c956?auto=format&fit=crop&w=900&q=85'),
        ('Peplum Cotton Blouse', 'A sweet flared hem and soft cotton make this one an instant favourite.', 'Clothing', '₹849', '🌸', 'FLATTERING FIT', 'https://images.unsplash.com/photo-1496747611176-843222e1e57c?auto=format&fit=crop&w=900&q=85'),
        ('Cosy Graphic Sweatshirt', 'A relaxed fleece sweatshirt for cool mornings and coffee runs.', 'Clothing', '₹1,199', '☁️', 'COSY DAYS', 'https://images.unsplash.com/photo-1551488831-00ddcb6c6bd3?auto=format&fit=crop&w=900&q=85'),
        ('Striped Knit Polo Top', 'A soft fine-knit polo with cheerful stripes and a neat collar.', 'Clothing', '₹999', '🎨', 'NEW FAVOURITE', 'https://images.unsplash.com/photo-1483985988355-763728e1935b?auto=format&fit=crop&w=900&q=85'),
        ('Printed Wrap Blouse', 'A feminine wrap-front blouse with an easy adjustable fit.', 'Clothing', '₹949', '🌼', 'FEEL-GOOD PRINT', 'https://images.unsplash.com/photo-1509631179647-0177331693ae?auto=format&fit=crop&w=900&q=85'),
        ('Square-Neck Rib Top', 'A flattering square neckline meets comfortable, stretchy ribbed fabric.', 'Clothing', '₹649', '🩷', 'UNDER ₹700', 'https://images.unsplash.com/photo-1551163943-3f6a855d1153?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Cotton Saree', 'A soft, breathable cotton saree made for comfortable all-day wear.', 'Clothing', '₹1,099', '🌿', 'EVERYDAY COMFORT', 'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85'),
        ('Indigo Handblock Saree', 'An indigo-inspired block print for a timeless, easy-to-style look.', 'Clothing', '₹1,399', '💙', 'ARTISAN INSPIRED', 'https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85'),
        ('Banarasi-Inspired Festive Saree', 'A celebration-ready drape with a rich, traditional-inspired finish.', 'Clothing', '₹1,899', '✨', 'FESTIVE EDIT', 'https://images.unsplash.com/photo-1617627143750-d86bc21e42bb?auto=format&fit=crop&w=900&q=85'),
        ('Soft Chiffon Saree', 'A lightweight flowing drape for dinners, parties and special plans.', 'Clothing', '₹1,499', '🩷', 'LIGHT & LOVELY', 'https://images.unsplash.com/photo-1583391733956-6c78276477e3?auto=format&fit=crop&w=900&q=85'),
        ('Floral Georgette Saree', 'A graceful floral print on airy georgette for a fresh occasion look.', 'Clothing', '₹1,299', '🌸', 'FLORAL FAVOURITE', 'https://images.unsplash.com/photo-1496747611176-843222e1e57c?auto=format&fit=crop&w=900&q=85'),
        ('Linen Blend Saree', 'A breathable linen-blend saree with an understated, natural texture.', 'Clothing', '₹1,599', '🤍', 'EASY ELEGANCE', 'https://images.unsplash.com/photo-1583391733981-7c6f6b2e68e7?auto=format&fit=crop&w=900&q=85'),
        ('Festive Silk-Feel Saree', 'A smooth silk-feel finish for occasions that call for a little extra glow.', 'Clothing', '₹1,799', '🌟', 'OCCASION PICK', 'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85'),
        ('Striped Daily Wear Saree', 'A neat stripe pattern and an easy drape for workdays and weekends.', 'Clothing', '₹999', '🌼', 'UNDER ₹1,000', 'https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85'),
        ('Pastel Embroidered Saree', 'Soft pastel tones with delicate embroidery for intimate celebrations.', 'Clothing', '₹1,699', '🪷', 'SPECIAL MOMENTS', 'https://images.unsplash.com/photo-1617627143750-d86bc21e42bb?auto=format&fit=crop&w=900&q=85'),
        ('Classic Black Party Saree', 'A versatile black drape with a subtle shimmer for evening occasions.', 'Clothing', '₹1,499', '🖤', 'EVENING EDIT', 'https://images.unsplash.com/photo-1539008835657-9e8e9680c956?auto=format&fit=crop&w=900&q=85'),
        ('Sage Green Kurta Set', 'A breezy straight kurta with matching trousers for everyday comfort.', 'Clothing', '₹1,299', '🌿', 'EASY EVERYDAY', 'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85'),
        ('Printed Cotton Kurta Set', 'A cheerful all-over print in soft cotton with a matching bottom.', 'Clothing', '₹1,199', '🌼', 'COTTON COMFORT', 'https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85'),
        ('Festive Anarkali Set', 'A flowy Anarkali silhouette made for family celebrations and dinners.', 'Clothing', '₹1,899', '✨', 'FESTIVE FAVOURITE', 'https://images.unsplash.com/photo-1617627143750-d86bc21e42bb?auto=format&fit=crop&w=900&q=85'),
        ('Blush Pink Kurta Set', 'A soft blush kurta and coordinated pants for a polished day look.', 'Clothing', '₹1,399', '🩷', 'SOFT & LOVELY', 'https://images.unsplash.com/photo-1583391733956-6c78276477e3?auto=format&fit=crop&w=900&q=85'),
        ('Indigo Block Print Set', 'A classic indigo-inspired print with an easy, relaxed fit.', 'Clothing', '₹1,499', '💙', 'ARTISAN INSPIRED', 'https://images.unsplash.com/photo-1583391733981-7c6f6b2e68e7?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Straight Kurta Set', 'A versatile straight-cut kurta with matching bottoms for daily wear.', 'Clothing', '₹999', '🌸', 'UNDER ₹1,000', 'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85'),
        ('Mustard Floral Kurta Set', 'A sunny floral print that brings a little colour to your wardrobe.', 'Clothing', '₹1,249', '🌻', 'COLOUR POP', 'https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85'),
        ('Ivory Embroidered Set', 'Subtle embroidery and a graceful silhouette for special occasions.', 'Clothing', '₹1,799', '🤍', 'SPECIAL OCCASION', 'https://images.unsplash.com/photo-1617627143750-d86bc21e42bb?auto=format&fit=crop&w=900&q=85'),
        ('Teal A-Line Kurta Set', 'A flattering A-line cut with matching trousers in a rich teal shade.', 'Clothing', '₹1,399', '🦚', 'FLATTERING FIT', 'https://images.unsplash.com/photo-1583391733956-6c78276477e3?auto=format&fit=crop&w=900&q=85'),
        ('Peach Rayon Kurta Set', 'A lightweight rayon blend that feels soft from morning to evening.', 'Clothing', '₹1,099', '🍑', 'ALL-DAY COMFORT', 'https://images.unsplash.com/photo-1583391733981-7c6f6b2e68e7?auto=format&fit=crop&w=900&q=85'),
        ('Indigo Kurta & Palazzo Set', 'A relaxed kurta paired with easy palazzo pants for a breezy feel.', 'Clothing', '₹1,599', '🌙', 'RELAXED FIT', 'https://images.unsplash.com/photo-1610030469983-98e550d6193c?auto=format&fit=crop&w=900&q=85'),
        ('Lilac Kurta Set with Dupatta', 'A coordinated three-piece set in a gentle lilac shade.', 'Clothing', '₹1,699', '💜', '3-PIECE SET', 'https://images.unsplash.com/photo-1617627143750-d86bc21e42bb?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Striped Kurta Set', 'Fine stripes and a simple cut make this an easy weekday favourite.', 'Clothing', '₹1,149', '🪷', 'WEEKDAY PICK', 'https://images.unsplash.com/photo-1594633312681-425c7b97ccd1?auto=format&fit=crop&w=900&q=85'),
        ('Maroon Festive Kurta Set', 'A rich maroon set with delicate details for celebrations and gifting.', 'Clothing', '₹1,899', '❤️', 'CELEBRATION EDIT', 'https://images.unsplash.com/photo-1583391733956-6c78276477e3?auto=format&fit=crop&w=900&q=85'),
        ('Printed Wrap Top', 'A flattering wrap-front top with a cheerful print.', 'Clothing', '₹799', '🌼', 'JUST ADDED', 'https://images.unsplash.com/photo-1503342217505-b0a15ec3261c?auto=format&fit=crop&w=900&q=85'),
        ('Cotton Tiered Maxi Dress', 'A floaty cotton maxi dress for picnics, parties and everything between.', 'Clothing', '₹1,699', '🌺', 'FEEL-GOOD FIT', 'https://images.unsplash.com/photo-1539008835657-9e8e9680c956?auto=format&fit=crop&w=900&q=85'),
        ('Pearl Drop Earrings', 'Delicate pearl drops that add a little polish to any outfit.', 'Accessories', '₹499', '🤍', 'GIFT PICK', 'https://images.unsplash.com/photo-1635767798638-3665a7b98d77?auto=format&fit=crop&w=900&q=85'),
        ('Butterfly Hair Clip Set', 'A set of four colourful clips for easy, playful styling.', 'Accessories', '₹249', '🦋', 'SET OF 4', 'https://images.unsplash.com/photo-1523293182086-7651a899d37f?auto=format&fit=crop&w=900&q=85'),
        ('Pastel Scrunchie Trio', 'Three soft fabric scrunchies that are gentle on your hair.', 'Accessories', '₹199', '🎀', 'BEST VALUE', 'https://images.unsplash.com/photo-1601924994987-69e26d50dc26?auto=format&fit=crop&w=900&q=85'),
        ('Dainty Layered Necklace', 'A lightweight double-layer necklace for a subtle everyday shine.', 'Accessories', '₹599', '📿', 'LAYER IT', 'https://images.unsplash.com/photo-1599643478518-a784e5dc4c8f?auto=format&fit=crop&w=900&q=85'),
        ('Blush Mini Wallet', 'A compact zip wallet with room for cards, cash and little notes.', 'Accessories', '₹699', '👛', 'SMALL & MIGHTY', 'https://images.unsplash.com/photo-1627123424574-724758594e93?auto=format&fit=crop&w=900&q=85'),
        ('Everyday Cat-Eye Sunglasses', 'Lightweight cat-eye frames for sunny days and good moods.', 'Accessories', '₹799', '🕶️', 'SUNNY DAY', 'https://images.unsplash.com/photo-1511499767150-a48a237f0083?auto=format&fit=crop&w=900&q=85'),
        ('Printed Silk-Feel Scarf', 'A colourful soft-touch scarf to tie on, wrap up or style your bag.', 'Accessories', '₹449', '🧣', 'STYLE IT YOUR WAY', 'https://images.unsplash.com/photo-1601924994987-69e26d50dc26?auto=format&fit=crop&w=900&q=85'),
        ('Beaded Phone Charm', 'A playful beaded charm to make your everyday phone feel like yours.', 'Accessories', '₹299', '📱', 'LITTLE DETAIL', 'https://images.unsplash.com/photo-1611930022073-b7a4ba5fcccd?auto=format&fit=crop&w=900&q=85'),
        ('Soft Knotted Headband', 'A comfy padded headband for quick, cute hair days.', 'Accessories', '₹349', '🎀', 'EASY STYLE', 'https://images.unsplash.com/photo-1588850561407-ed78c282e89b?auto=format&fit=crop&w=900&q=85'),
        ('Colour Pop Hoop Set', 'Three pairs of lightweight hoops in fun, wearable colours.', 'Accessories', '₹399', '💖', 'SET OF 3', 'https://images.unsplash.com/photo-1617038220319-276d3cfab638?auto=format&fit=crop&w=900&q=85'),
        ('Canvas Weekend Tote', 'A roomy canvas tote for books, brunch and weekend adventures.', 'Accessories', '₹599', '🛍️', 'WEEKEND READY', 'https://images.unsplash.com/photo-1590874103328-eac38a683ce7?auto=format&fit=crop&w=900&q=85'),
        ('Daisy Charm Bracelet', 'A cheerful adjustable bracelet with tiny daisy details.', 'Accessories', '₹299', '🌼', 'SWEET DETAIL', 'https://images.unsplash.com/photo-1611591437281-460bfbe1220a?auto=format&fit=crop&w=900&q=85'),
    ]
    for name, description, category, price, emoji, badge, image_url in demo_products:
        Product.objects.get_or_create(
            name=name,
            defaults={
                'description': description,
                'category': category,
                'price': Decimal(price.replace('₹', '').replace(',', '')),
                'emoji': emoji,
                'badge': badge,
                'image_url': image_url,
            },
        )


@require_POST
def add_to_cart(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    cart = request.session.get('cart', {})
    key = str(product.id)
    cart[key] = min(int(cart.get(key, 0)) + 1, product.stock)
    request.session['cart'] = cart
    messages.success(request, f'{product.name} added to your bag.')
    return redirect(request.META.get('HTTP_REFERER', 'home'))


@require_POST
def update_cart(request):
    cart = request.session.get('cart', {})
    for key in list(cart):
        try:
            quantity = int(request.POST.get(f'quantity_{key}', cart[key]))
            product = Product.objects.get(pk=int(key), is_active=True)
        except (TypeError, ValueError, Product.DoesNotExist):
            cart.pop(key, None)
            continue
        if quantity <= 0:
            cart.pop(key, None)
        else:
            cart[key] = min(quantity, product.stock)
    request.session['cart'] = cart
    return redirect('home')


@require_POST
def toggle_wishlist(request, product_id):
    product = get_object_or_404(Product, pk=product_id, is_active=True)
    account = _current_account(request, create=True)
    item, created = WishlistItem.objects.get_or_create(account=account, product=product)
    if not created:
        item.delete()
    return redirect(request.META.get('HTTP_REFERER', 'home'))


@require_POST
def checkout(request):
    cart = request.session.get('cart', {})
    if not cart:
        messages.error(request, 'Your bag is empty. Add something lovely first.')
        return redirect('home')

    name = request.POST.get('full_name', '').strip()
    email = request.POST.get('email', '').strip()
    phone = request.POST.get('phone', '').strip()
    shipping_address = request.POST.get('shipping_address', '').strip()
    if not all((name, email, phone, shipping_address)):
        messages.error(request, 'Please complete all delivery details before placing your order.')
        return redirect('home')

    lines = []
    for product_id, raw_quantity in cart.items():
        try:
            product = Product.objects.get(pk=int(product_id), is_active=True)
            quantity = int(raw_quantity)
        except (TypeError, ValueError, Product.DoesNotExist):
            continue
        if quantity < 1 or quantity > product.stock:
            messages.error(request, f'Please check stock for {product.name} and update your bag.')
            return redirect('home')
        lines.append((product, quantity))
    if not lines:
        messages.error(request, 'Your bag no longer has available items.')
        return redirect('home')

    free_quantities = _free_quantity_by_product(lines)
    total = sum(
        (product.price * (quantity - free_quantities.get(product.id, 0)) for product, quantity in lines),
        Decimal('0.00'),
    )

    account = _current_account(request, create=True)
    with transaction.atomic():
        account.full_name, account.email, account.phone = name, email, phone
        account.save()
        order = Order.objects.create(account=account, total=total, shipping_name=name, shipping_email=email, shipping_phone=phone, shipping_address=shipping_address)
        for product, quantity in lines:
            OrderItem.objects.create(
                order=order,
                product=product,
                product_name=product.name,
                unit_price=product.price,
                quantity=quantity,
                free_quantity=free_quantities.get(product.id, 0),
            )
            product.stock -= quantity
            product.save(update_fields=['stock'])
    request.session['cart'] = {}
    messages.success(request, f'Order #{order.pk} placed successfully. Thank you for shopping with us!')
    return redirect('home')


@require_POST
def order_action(request, order_id, action):
    account = _current_account(request, create=False)
    if account is None:
        return redirect('home')
    order = get_object_or_404(Order, pk=order_id, account=account)
    if action == 'return':
        order.status = 'return_requested'
        order.save(update_fields=['status'])
        messages.success(request, f'Return requested for order #{order.pk}.')
    elif action == 'exchange':
        order.status = 'exchange_requested'
        order.save(update_fields=['status'])
        messages.success(request, f'Exchange requested for order #{order.pk}.')
    elif action == 'remove':
        order.delete()
        messages.success(request, 'Order removed from your order history.')
    return redirect('home')


@require_POST
def save_account(request):
    account = _current_account(request, create=True)
    account.full_name = request.POST.get('full_name', '').strip()[:120]
    account.email = request.POST.get('email', '').strip()
    account.phone = request.POST.get('phone', '').strip()[:20]
    account.save()
    messages.success(request, 'Your account details have been updated.')
    return redirect('home')


@require_POST
def add_address(request):
    account = _current_account(request, create=True)
    recipient = request.POST.get('recipient', '').strip()
    line = request.POST.get('line', '').strip()
    city = request.POST.get('city', '').strip()
    state = request.POST.get('state', '').strip()
    postal_code = request.POST.get('postal_code', '').strip()
    if all((recipient, line, city, state, postal_code)):
        Address.objects.create(account=account, label=request.POST.get('label', 'Home').strip()[:40] or 'Home', recipient=recipient, line=line, city=city, state=state, postal_code=postal_code)
        messages.success(request, 'Delivery address added.')
    else:
        messages.error(request, 'Please complete every address field.')
    return redirect('home')


@require_POST
def remove_account(request):
    account = _current_account(request, create=False)
    if account:
        account.delete()
    request.session.flush()
    messages.success(request, 'Your local demo account and its saved data have been removed.')
    return redirect('home')


def create_task(request):
    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        category = request.POST.get('category', 'Other')

        try:
            quantity = max(1, int(request.POST.get('quantity', 1)))
        except (TypeError, ValueError):
            quantity = 1

        if title:
            Task.objects.create(
                title=title,
                description=description,
                category=category,
                quantity=quantity,
            )

    return redirect('home')


def update_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        category = request.POST.get('category', task.category)

        try:
            quantity = max(1, int(request.POST.get('quantity', task.quantity)))
        except (TypeError, ValueError):
            quantity = task.quantity

        if title:
            task.title = title
            task.description = description
            task.category = category
            task.quantity = quantity
            task.save()

    return redirect('home')


def toggle_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == 'POST':
        task.completed = not task.completed
        task.save()

    return redirect('home')


def delete_task(request, task_id):
    task = get_object_or_404(Task, id=task_id)

    if request.method == 'POST':
        task.delete()

    return redirect('home')
