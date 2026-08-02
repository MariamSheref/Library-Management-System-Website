from .models import Book

def Categories(request):
    return {
        'categories': Book.CATEGORY_CHOICES
    }