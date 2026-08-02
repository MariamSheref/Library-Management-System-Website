from datetime import timedelta
import re

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.utils import timezone
from .models import Book, BorrowRecord
from .forms import BorrowForm

@login_required
def home(request):
    return render(request, 'home.html')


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
    return render(request, "borrow_book.html", {"book": book})

@login_required
def borrowed_books(request):
    borrowed = BorrowRecord.objects.filter(user=request.user)
    return render(request, 'borrowed_books.html', {'borrow_records': borrowed})


@login_required
def profile(request):
    return render(request, 'profile.html')


def help_page(request):
    return render(request, 'help.html')

def categories_books(request, category):
    books = Book.objects.filter(category=category)
    return render(request, 'category_books.html', {'books': books, 'category': category})

@login_required
def return_book(request, pk):
    record = get_object_or_404(
        BorrowRecord,
        pk=pk,
        user=request.user
    )
    book = record.book
    book.available_copies += 1
    book.save()
    record.delete()
    return redirect("borrowed_books")