import re
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages 
from django.utils import timezone
from datetime import timedelta
from .models import Book, BorrowRecord
from .forms import BorrowForm

def get_user_total_late_fines(user):
    active_borrows = BorrowRecord.objects.filter(user=user, actual_return_date__isnull=True)

    # Sum up the calculate_late_fines property for each active record
    total_fines = sum(record.calculate_late_fines for record in active_borrows)

    return total_fines

@login_required
def home(request):
    # Define a static session ID that clears automatically upon logout
    session_ID = "has_seen_borrow_reminders"

    # 2. Check if the user has already seen notifications during this active session
    if not request.session.get(session_ID):
        today = timezone.now().date()
        reminder = today + timedelta(days=2)
        
        upcoming_returns = BorrowRecord.objects.filter(
            user=request.user,
            actual_return_date__isnull=True,  
            return_date__lte = reminder  # Deadline is close or has passed
        )
        
        for record in upcoming_returns:
            days_left = (record.return_date - today).days
            
            if days_left < 0:
                messages.error(
                    request, 
                    f"🚨 Overdue Alert! The book '{record.book.title}' was due on {record.return_date}. Please return it immediately to avoid extra late fines!"
                )
            elif days_left == 0:
                messages.warning(
                    request, 
                    f"⏰ Due Today: The book '{record.book.title}' is due TODAY. Please ensure it is returned to the library on time."
                )
            else:
                messages.warning(
                    request, 
                    f"📅 Friendly Reminder: You have {days_left} day(s) left to return '{record.book.title}' (Due on {record.return_date})."
                )
        
        #Mark the flag as True to prevent display messages on subsequent page refreshes
        request.session[session_ID] = True
        
        request.session.modified = True
    
    return render(request, 'home.html')


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)

    is_already_with_user = BorrowRecord.objects.filter(
        user=request.user,
        book=book,
        actual_return_date__isnull=True 
    ).exists()

    context ={
        'book': book ,
        'is_already_with_user':is_already_with_user,
    }
    return render(request, 'book_detail.html', context)


@login_required
def borrow_book(request, pk):
    book = get_object_or_404(Book, pk=pk)

    already_borrowed = BorrowRecord.objects.filter(
        user=request.user,
        book=book,
        actual_return_date__isnull=True 
    ).exists() 
    
    if already_borrowed:
        messages.error(
            request, 
            f"You cannot borrow '{book.title}' again because you currently have an active copy of it. "
        )
        return redirect('borrowed_books')

    user_fines = get_user_total_late_fines(request.user)
    if user_fines > 15 :
        messages.error(
            request, 
            f"Oops! It looks like you have some unpaid late fines (${user_fines}). To borrow more books, please return your overdue items ."
        )
        return redirect('borrowed_books')
    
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
            messages.success(request, f"Successfully borrowed {book.title}!")
        return redirect("borrowed_books")
    return render(request, "borrow_book.html", {"book": book})

@login_required
def borrowed_books(request):
    borrowed = BorrowRecord.objects.filter(
        user=request.user,
        actual_return_date__isnull=True
    )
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
    # check to avoid duplicating
    if not record.actual_return_date:
        book = record.book
        book.available_copies += 1
        book.save()
        messages.success(request, f"Successfully returned {book.title}!")
        # save actual_return_date
        record.actual_return_date = timezone.now().date()
        record.save()
    
    return redirect("borrowed_books")
