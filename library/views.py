from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Book, BorrowRecord
from .forms import BorrowForm


@login_required
def home(request):
<<<<<<< Updated upstream
    # ديناميكي: أي category تتضاف في CATEGORY_CHOICES بالـ model هتظهر هنا تلقائيًا
=======
>>>>>>> Stashed changes
    categories = []
    for value, label in Book.CATEGORY_CHOICES:
        categories.append({
            'slug': value,
            'label': label,
            'books': Book.objects.filter(category=value),
        })
<<<<<<< Updated upstream
    return render(request, 'home.html', {'categories': categories})
=======

    return render(request, 'home.html', {
        'categories': categories
    })
>>>>>>> Stashed changes


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    return render(request, 'book_detail.html', {'book': book})


@login_required
def borrow_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    if book.available_copies < 1:
        return redirect('book_detail', pk=book.pk)

    if request.method == 'POST':
        form = BorrowForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.user = request.user
            record.book = book
            record.save()

            book.available_copies -= 1
            book.save()

            return redirect('borrowed_books')
    else:
        form = BorrowForm()

    return render(request, 'borrow.html', {'form': form, 'book': book})


@login_required
def borrowed_books(request):
    today = timezone.now().date()
    records = request.user.borrow_records.all().order_by('-borrow_date')

    return render(request, 'borrowed_books.html', {
        'records': records,
        'total': records.count(),
        'active': records.filter(return_date__gte=today).count(),
        'overdue': records.filter(return_date__lt=today).count(),
        'today': today,
    })


@login_required
def profile(request):
    return render(request, 'profile.html')


def help_page(request):
    return render(request, 'help.html')