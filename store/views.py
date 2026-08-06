from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages

from .models import Product, Cart, CartItem, Order, OrderItem


def store(request):
    products = Product.objects.filter(available=True)
    return render(request, "store/store.html", {"products": products})


@login_required
def cart(request):
    cart, created = Cart.objects.get_or_create(user=request.user)

    items = CartItem.objects.filter(cart=cart)

    total = sum(item.total_price for item in items)

    return render(request, "store/cart.html", {
        "cart": cart,
        "items": items,
        "total": total
    })


@login_required
def add_to_cart(request, product_id):

    product = get_object_or_404(Product, id=product_id)

    cart, created = Cart.objects.get_or_create(user=request.user)

    item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product
    )

    if not created:
        item.quantity += 1
        item.save()

    messages.success(request, "Product added successfully.")

    return redirect("store")


@login_required
def remove_from_cart(request, item_id):

    item = get_object_or_404(CartItem, id=item_id)

    item.delete()

    return redirect("cart")


@login_required
def checkout(request):

    cart = Cart.objects.get(user=request.user)

    items = CartItem.objects.filter(cart=cart)

    total = sum(item.total_price for item in items)

    order = Order.objects.create(
        user=request.user,
        total_price=total
    )

    for item in items:

        OrderItem.objects.create(
            order=order,
            product=item.product,
            quantity=item.quantity,
            price=item.product.price
        )

        item.product.stock -= item.quantity
        item.product.save()

    items.delete()

    return render(request, "store/success.html", {"order": order})