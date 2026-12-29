from django.shortcuts import render
from .models import Product
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from rest_framework import generics
from .models import Product
from .serializers import ProductSerializer
from rest_framework.generics import RetrieveAPIView,CreateAPIView,UpdateAPIView,DestroyAPIView
from django.db import models
from django.db import transaction
from orders.models import Order, OrderItem

def home(request):
    offers = Product.objects.filter(
        is_on_offer=True,
        available=True,
        offer_price__isnull=False,
        offer_price__gt=0
    ).filter(offer_price__lt=models.F('price'))

    return render(request, 'home.html', {
        'offers': offers
    })

def menu(request):
    products = Product.objects.filter(available=True)

    return render(request, 'menu.html', {'products':products} )

def product_detail(request,id):
    product = Product.objects.get(id=id)

    return render(request,'product_detail.html',{'product':product})

def add_to_cart(request, id):

    if request.method != 'POST':
        return JsonResponse(
            {'success': False, 'message': 'Invalid request'},
            status=405
        )

    product = get_object_or_404(Product, id=id)

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        quantity = 1

    if quantity < 1:
        quantity = 1

    cart = request.session.get('cart', {})

    product_id = str(product.id)

    if product_id in cart:
        cart[product_id] += quantity
    else:
        cart[product_id] = quantity

    request.session['cart'] = cart

    return JsonResponse({
        'success': True,
        'message': 'Product added to cart!',
        'cart_count': sum(cart.values())
    })

def cart(request):
    cart_items = request.session.get('cart', {})
    products = Product.objects.filter(id__in=cart_items.keys())

    items = []
    total = 0

    for product in products:
        quantity = cart_items[str(product.id)]
        if product.is_on_offer and product.offer_price and product.offer_price < product.price:
            unit_price = product.offer_price
        else:
            unit_price = product.price

        subtotal = unit_price * quantity
        total += subtotal

        items.append({
            'product': product,
            'quantity': quantity,
            'subtotal': subtotal,
            'unit_price': unit_price,
        })

    return render(request, 'cart.html', {
        'items': items,
        'total': total
    })

def update_cart(request, id):
    if request.method != 'POST':
        return redirect('cart')

    cart = request.session.get('cart', {})
    product_id = str(id)

    if product_id not in cart:
        return redirect('cart')

    try:
        quantity = int(request.POST.get('quantity', 1))
    except (ValueError, TypeError):
        return redirect('cart')

    if quantity < 1:
        return redirect('cart')

    cart[product_id] = quantity
    request.session['cart'] = cart

    return redirect('cart')


def remove_from_cart(request,id):
    if request.method != 'POST':
        return redirect('cart')

    cart = request.session.get('cart',{})
    product_id=str(id)

    if product_id in cart:
        del cart[product_id]

    request.session['cart'] = cart
    return redirect('cart')

def checkout(request):
    if request.method == 'POST':
        cart = request.session.get('cart', {})

        if not cart:
            return redirect('cart')

        customer_name = request.POST.get('customer_name', '').strip()
        customer_phone = request.POST.get('customer_phone', '').strip()
        customer_address = request.POST.get('customer_address', '').strip()

        delivery_time = request.POST.get('delivery_time', 'asap')
        payment_method = request.POST.get('payment_method', 'cash')

        if not customer_name or not customer_phone or not customer_address:
            return render(request, 'checkout.html', {
                'error': 'Please complete all fields.'
            })

        products = Product.objects.filter(id__in=cart.keys())
        products_by_id = {str(p.id): p for p in products}

        order_items = []
        total = 0

        for product_id, raw_quantity in cart.items():
            product = products_by_id.get(str(product_id))

            if not product or not product.available:
                return render(request, 'checkout.html', {
                    'error': 'One or more products are unavailable.'
                })

            try:
                quantity = int(raw_quantity)
            except (ValueError, TypeError):
                return redirect('cart')

            if quantity < 1:
                return redirect('cart')

            if (
                product.is_on_offer
                and product.offer_price
                and product.offer_price < product.price
            ):
                unit_price = product.offer_price
            else:
                unit_price = product.price

            order_items.append((product, quantity, unit_price))
            total += unit_price * quantity

        with transaction.atomic():
            order = Order.objects.create(
                customer=request.user if request.user.is_authenticated else None,
                customer_name=customer_name,
                customer_phone=customer_phone,
                customer_address=customer_address,
                delivery_time=delivery_time,
                payment_method=payment_method,
                total_price=total
            )

            for product, quantity, unit_price in order_items:
                OrderItem.objects.create(
                    order=order,
                    product=product,
                    quantity=quantity,
                    unit_price=unit_price
                )

        request.session['cart'] = {}

        return render(request, 'order_success.html', {
            'order': order
        })

    return render(request, 'checkout.html')

class ProductListAPIView(generics.ListAPIView):

    serializer_class = ProductSerializer

    def get_queryset(self):
        return Product.objects.filter(available=True)
class ProductDetailAPIView(RetrieveAPIView):

    queryset = Product.objects.all()
    serializer_class = ProductSerializer
class ProductCreateAPIView(CreateAPIView):

    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class ProductUpdateAPIView(UpdateAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer

class ProductDeleteAPIView(DestroyAPIView):
    queryset = Product.objects.all()
    serializer_class = ProductSerializer