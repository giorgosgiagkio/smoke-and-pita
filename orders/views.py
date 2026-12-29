
from django.shortcuts import render, redirect
from django.core.exceptions import ValidationError
from django.db.models import Count, Sum, Q

from rest_framework.generics import CreateAPIView
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.authentication import (
    SessionAuthentication,
    TokenAuthentication,
)

from .models import Order
from .serializers import OrderSerializer
from .services import create_order


# ===================================
# ORDER CREATE API
# ===================================

class OrderCreateAPIView(CreateAPIView):

    queryset = Order.objects.all()
    serializer_class = OrderSerializer
    permission_classes = [AllowAny]

    def perform_create(self, serializer):

        customer = (
            self.request.user
            if self.request.user.is_authenticated
            else None
        )

        serializer.save(customer=customer)


# ===================================
# ORDER STATISTICS API
# ===================================

class OrderStatsAPIView(APIView):

    authentication_classes = [
        SessionAuthentication,
        TokenAuthentication,
    ]

    permission_classes = [IsAdminUser]

    def get(self, request):

        stats = Order.objects.aggregate(

            total_orders=Count('id'),

            pending_orders=Count(
                'id',
                filter=Q(status='pending')
            ),

            confirmed_orders=Count(
                'id',
                filter=Q(status='confirmed')
            ),

            preparing_orders=Count(
                'id',
                filter=Q(status='preparing')
            ),

            ready_orders=Count(
                'id',
                filter=Q(status='ready')
            ),

            completed_orders=Count(
                'id',
                filter=Q(status='completed')
            ),

            cancelled_orders=Count(
                'id',
                filter=Q(status='cancelled')
            ),

            total_revenue=Sum(
                'total_price',
                filter=Q(status='completed')
            )
        )

        stats['total_revenue'] = (
            stats['total_revenue'] or 0
        )

        return Response(stats)


# ===================================
# WEBSITE CHECKOUT
# ===================================

def checkout(request):

    cart = request.session.get('cart', {})

    if not cart:
        return redirect('cart')

    if request.method == 'POST':

        # Customer information

        customer_name = request.POST.get(
            'customer_name', ''
        ).strip()

        customer_email = request.POST.get(
            'customer_email', ''
        ).strip()

        customer_phone = request.POST.get(
            'customer_phone', ''
        ).strip()

        customer_address = request.POST.get(
            'customer_address', ''
        ).strip()

        # Payment and delivery information

        payment_method = request.POST.get(
            'payment_method', 'cash'
        )

        delivery_time = request.POST.get(
            'delivery_time', 'asap'
        )

        # Registered or guest customer

        customer = (
            request.user
            if request.user.is_authenticated
            else None
        )

        # Convert session cart into service items

        items = [
            {
                'product_id': product_id,
                'quantity': quantity,
            }
            for product_id, quantity in cart.items()
        ]

        # Create order through Service Layer

        try:

            order = create_order(
                customer=customer,
                customer_name=customer_name,
                customer_email=customer_email,
                customer_phone=customer_phone,
                customer_address=customer_address,
                payment_method=payment_method,
                delivery_time=delivery_time,
                items=items
            )

        except ValidationError as error:

            return render(
                request,
                'checkout.html',
                {
                    'error': ' '.join(error.messages),
                    'form_data': request.POST,
                }
            )

        # Clear cart only after successful creation

        request.session['cart'] = {}

        return render(
            request,
            'order_success.html',
            {
                'order': order
            }
        )

    return render(request, 'checkout.html')
