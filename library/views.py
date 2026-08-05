from datetime import timedelta
import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Book, BorrowRecord
from .forms import BorrowForm

@login_required
def home(request):
    categories = []
    for value, name in Book.CATEGORY_CHOICES:
        books = Book.objects.filter(category = value)[:4]
        categories.append({
            "name": name,
            "books" : books,
            "value": value
        })
    return render(request, 'home.html', {'mycategories': categories})


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    return render(request, 'book_detail.html', {'book': book})


@login_required
def borrow_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == "POST":
        if book.available_copies > 0:
            BorrowRecord.objects.create(
                user=request.user,
                book=book,
                borrow_date=timezone.now().date(),
                return_date=timezone.now().date() + timedelta(days=14)
            )
            book.available_copies -= 1
            book.save()
            return redirect("borrowed_books")
    return render(request, "book_detail.html", pk = pk)

@login_required
def borrowed_books(request):
    borrowed = BorrowRecord.objects.filter(user=request.user, active=True)
    count = BorrowRecord.objects.filter(user=request.user).count()
    active = BorrowRecord.objects.filter(user=request.user, returned = False, active=True).count()
    over_due = BorrowRecord.objects.filter(user=request.user, returned = False, return_date__lt = timezone.now().date(), active=True).count()
    today = timezone.now().date()
    return render(request, 'borrowed_books.html', {'borrow_records': borrowed, "total": count, 'active': active, "overdue": over_due,"today": today })


@login_required
def profile(request):
    return render(request, 'profile.html')


def help_page(request):
    return render(request, 'help.html')

def categories_books(request, categoryname, categoryvalue):
    books = Book.objects.filter(category=categoryvalue)
    return render(request, 'category_books.html', {'books': books, 'category': categoryname})

@login_required
def return_book(request, pk):
    record = get_object_or_404(
        BorrowRecord,
        pk=pk,
        user=request.user
    )
    book = record.book
    book.available_copies += 1
    book.returned = True
    record.active = False
    book.save()
    record.save()
    return redirect("borrowed_books")