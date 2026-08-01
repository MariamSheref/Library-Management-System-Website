from .models import Book


def library_context(request):
    if request.user.is_authenticated:
        categories = [{'slug': value, 'label': label} for value, label in Book.CATEGORY_CHOICES]
        badge_count = request.user.borrow_records.count()
    else:
        categories = []
        badge_count = 0

    return {
        'nav_categories': categories,
        'badge_count': badge_count,
    }