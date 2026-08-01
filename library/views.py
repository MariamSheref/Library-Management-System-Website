from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from .models import Book, BorrowRecord
from .forms import BorrowForm


@login_required
def home(request):
    personal_dev_books = Book.objects.filter(category='personal_development')
    novels = Book.objects.filter(category='novels')
    return render(request, 'home.html', {
        'personal_dev_books': personal_dev_books,
        'novels': novels,
    })


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)
    return render(request, 'book_detail.html', {'book': book})


@login_required
def borrow_book(request, pk):
    book = get_object_or_404(Book, pk=pk)
    if request.method == 'POST':
        form = BorrowForm(request.POST)
        if form.is_valid():
            record = form.save(commit=False)
            record.user = request.user
            record.book = book
            record.save()
            return redirect('borrowed_books')
    else:
        form = BorrowForm()
    return render(request, 'borrow.html', {'form': form, 'book': book})


@login_required
def borrowed_books(request):
    records = request.user.borrow_records.all().order_by('-borrow_date')
    return render(request, 'borrowed_books.html', {'records': records})


@login_required
def profile(request):
    return render(request, 'profile.html')


def help_page(request):
    return render(request, 'help.html')