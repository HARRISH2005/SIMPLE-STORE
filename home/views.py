from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.contrib import messages
from django.db.models import Q
from .models import Product, Category, Cart, CartItem

# Create your views here.
def home(request):
    search_query = request.GET.get('search', '')
    
    if search_query:
        # Filter products based on search query
        featured_products = Product.objects.filter(
            Q(name__icontains=search_query) | 
            Q(description__icontains=search_query) |
            Q(category__name__icontains=search_query)
        )[:6]
    else:
        featured_products = Product.objects.filter(featured=True)[:6]
    
    categories = Category.objects.all()[:4]
    
    # Get cart count for display
    cart_count = 0
    if request.user.is_authenticated:
        try:
            cart = Cart.objects.get(user=request.user)
            cart_count = cart.get_total_items()
        except Cart.DoesNotExist:
            cart_count = 0
    else:
        # For anonymous users, use session
        if not request.session.session_key:
            request.session.create()
        try:
            cart = Cart.objects.get(session_key=request.session.session_key)
            cart_count = cart.get_total_items()
        except Cart.DoesNotExist:
            cart_count = 0
    
    context = {
        'featured_products': featured_products,
        'categories': categories,
        'search_query': search_query,
        'cart_count': cart_count,
    }
    return render(request, 'home.html', context)

def add_to_cart(request, product_id):
    product = get_object_or_404(Product, id=product_id)
    
    # Get or create cart
    if request.user.is_authenticated:
        cart, created = Cart.objects.get_or_create(user=request.user)
    else:
        if not request.session.session_key:
            request.session.create()
        cart, created = Cart.objects.get_or_create(session_key=request.session.session_key)
    
    # Get or create cart item
    cart_item, created = CartItem.objects.get_or_create(
        cart=cart,
        product=product,
        defaults={'quantity': 1}
    )
    
    if not created:
        cart_item.quantity += 1
        cart_item.save()
    
    messages.success(request, f'{product.name} added to cart!')
    return redirect('home')