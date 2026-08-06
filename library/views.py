from decimal import Decimal

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.utils import timezone
from django.db.models import Q
from datetime import timedelta
from .models import Book, BorrowRecord, Category, Waitlist, Subscription

# Borrowing terms
BORROW_DURATION_DAYS = 14

# Subscription terms
# Subscription terms
SUBSCRIPTION_PERIOD_DAYS = 30
# (MONTHLY_SUBSCRIPTION_PRICE removed — pricing now lives on
# Subscription.PLAN_PRICES / PLAN_LIMITS, keyed by plan.)


@login_required
def subscribe(request):
    """Monthly subscription checkout. Two plans (standard/premium), each with
    its own price and monthly borrow limit. First month is half price for
    users who've never subscribed before; renewals/re-subscriptions are full
    price."""
    existing = Subscription.objects.filter(user=request.user).first()
    is_first_time = existing is None

    if existing and existing.is_currently_active():
        messages.info(request, f"You're already subscribed until {existing.current_period_end}.")
        return redirect('profile')

    plan = request.POST.get('plan') or request.GET.get('plan') or Subscription.STANDARD
    if plan not in Subscription.PLAN_PRICES:
        plan = Subscription.STANDARD

    full_price = Subscription.PLAN_PRICES[plan]
    monthly_limit = Subscription.PLAN_LIMITS[plan]
    price = full_price / 2 if is_first_time else full_price

    if request.method == "POST":
        errors = _validate_payment(request, price)

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            payment_method = request.POST.get('payment_method') or BorrowRecord.CASH
            period_end = timezone.now().date() + timedelta(days=SUBSCRIPTION_PERIOD_DAYS)

            Subscription.objects.update_or_create(
                user=request.user,
                defaults={
                    'plan': plan,
                    'is_active': True,
                    'current_period_end': period_end,
                    'payment_method': payment_method,
                    'last_price_paid': price,
                },
            )
            messages.success(
                request,
                f"Subscribed to the {dict(Subscription.PLAN_CHOICES)[plan]} plan! "
                f"Your membership is active until {period_end}."
            )
            return redirect('profile')

    # Precompute both plans so the template can show a Standard-vs-Premium
    # picker without recalculating pricing itself.
    plans = [
        {
            'key': key,
            'label': label,
            'full_price': Subscription.PLAN_PRICES[key],
            'price': Subscription.PLAN_PRICES[key] / 2 if is_first_time else Subscription.PLAN_PRICES[key],
            'monthly_limit': Subscription.PLAN_LIMITS[key],
        }
        for key, label in Subscription.PLAN_CHOICES
    ]

    return render(request, "subscribe.html", {
        "plan": plan,
        "price": price,
        "full_price": full_price,
        "monthly_limit": monthly_limit,
        "plans": plans,
        "is_first_time": is_first_time,
        "period_days": SUBSCRIPTION_PERIOD_DAYS,
        "payment_choices": BorrowRecord.PAYMENT_METHOD_CHOICES,
    })

def get_user_total_late_fines(user):
    active_borrows = BorrowRecord.objects.filter(user=user, actual_return_date__isnull=True)

    # Sum up the calculate_late_fines property for each active record
    total_fines = sum(record.calculate_late_fines for record in active_borrows)

    return total_fines


def get_active_subscription(user):
    """Returns the user's Subscription if it exists and hasn't expired, else None."""
    if not user.is_authenticated:
        return None
    subscription = Subscription.objects.filter(user=user).first()
    if subscription and subscription.is_currently_active():
        return subscription
    return None


def _validate_payment(request, price):
    """Shared payment validation for both borrowing and subscribing.
    Returns a list of error strings (empty means valid). Cash/PayPal need
    no card details; Visa does. Free ($0) transactions skip payment entirely."""
    if price <= 0:
        return []

    payment_method = request.POST.get('payment_method', '')
    errors = []

    if payment_method not in dict(BorrowRecord.PAYMENT_METHOD_CHOICES):
        errors.append("Please choose a payment method.")
        return errors

    if payment_method == BorrowRecord.VISA:
        card_number = request.POST.get('card_number', '').replace(' ', '')
        card_name = request.POST.get('card_name', '').strip()
        expiry = request.POST.get('expiry', '').strip()
        cvv = request.POST.get('cvv', '').strip()

        if len(card_number) < 12 or not card_number.isdigit():
            errors.append("Please enter a valid card number.")
        if not card_name:
            errors.append("Please enter the name on the card.")
        if not expiry:
            errors.append("Please enter the card's expiry date.")
        if len(cvv) < 3 or not cvv.isdigit():
            errors.append("Please enter a valid CVV.")

    return errors


def home(request):
    # Borrow-return reminders are only relevant to a logged-in user
    if request.user.is_authenticated:
        # Define a static session ID that clears automatically upon logout
        session_ID = "has_seen_borrow_reminders"

        # Check if the user has already seen notifications during this active session
        if not request.session.get(session_ID):
            today = timezone.now().date()
            reminder = today + timedelta(days=2)

            upcoming_returns = BorrowRecord.objects.filter(
                user=request.user,
                actual_return_date__isnull=True,
                return_date__lte=reminder  # Deadline is close or has passed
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

            # Mark the flag as True to prevent displaying messages on subsequent page refreshes
            request.session[session_ID] = True
            request.session.modified = True

    mycategories = Category.objects.prefetch_related('books').all()
    return render(request, 'home.html', {'mycategories': mycategories})


@login_required
def book_detail(request, pk):
    book = get_object_or_404(Book, pk=pk)

    is_already_with_user = BorrowRecord.objects.filter(
        user=request.user,
        book=book,
        actual_return_date__isnull=True
    ).exists()

    is_on_waitlist = Waitlist.objects.filter(user=request.user, book=book).exists()
    waitlist_count = book.waitlist_entries.count()

    is_first_ever_borrow = not BorrowRecord.objects.filter(user=request.user).exists()
    subscription = get_active_subscription(request.user)

    waitlist_entry = Waitlist.objects.filter(user=request.user, book=book).first()

    context = {
        'book': book,
        'is_already_with_user': is_already_with_user,
        'is_on_waitlist': is_on_waitlist,
        'is_notified': bool(waitlist_entry and waitlist_entry.notified),
        'waitlist_count': waitlist_count,
        'is_first_ever_borrow': is_first_ever_borrow,
        'has_subscription': subscription is not None,
    }
    return render(request, 'book_detail.html', context)


@login_required
def borrow_book(request, pk):
    """Professional borrowing page: shows dates + price, optional payment method
    (cash/visa/paypal), then creates the BorrowRecord. The very first book a user
    ever borrows is free, and an active subscription also waives the fee."""
    book = get_object_or_404(Book, pk=pk)

    already_borrowed = BorrowRecord.objects.filter(
        user=request.user,
        book=book,
        actual_return_date__isnull=True
    ).exists()

    if already_borrowed:
        messages.error(
            request,
            f"You cannot borrow '{book.title}' again because you currently have an active copy of it."
        )
        return redirect('borrowed_books')

    if book.available_copies <= 0:
        messages.error(
            request,
            f"'{book.title}' has no copies available right now. Join the waiting list instead."
        )
        return redirect('book_detail', pk=pk)

    user_fines = get_user_total_late_fines(request.user)
    if user_fines > 15:
        messages.error(
            request,
            f"Oops! It looks like you have some unpaid late fines (${user_fines}). To borrow more books, please return your overdue items."
        )
        return redirect('borrowed_books')

    is_first_ever_borrow = not BorrowRecord.objects.filter(user=request.user).exists()
    subscription = get_active_subscription(request.user)

    if is_first_ever_borrow:
        price = Decimal('0.00')
        free_reason = "Your first book is on us!"
    elif subscription:
        period_start = subscription.current_period_end - timedelta(days=SUBSCRIPTION_PERIOD_DAYS)
        borrows_this_period = BorrowRecord.objects.filter(
            user=request.user,
            borrow_date__gte=period_start,
            price=Decimal('0.00'),
        ).count()

        if borrows_this_period < subscription.monthly_limit:
            price = Decimal('0.00')
            free_reason = (
                f"Included in your subscription "
                f"({borrows_this_period + 1}/{subscription.monthly_limit} this month)."
            )
        else:
            price = book.borrow_price
            free_reason = (
                f"You've used all {subscription.monthly_limit} subscription borrows "
                f"this month, so this one is billed at the regular price."
            )
    else:
        price = book.borrow_price
        free_reason = None

    borrow_date = timezone.now().date()
    return_date = borrow_date + timedelta(days=BORROW_DURATION_DAYS)

    if request.method == "POST":
        errors = _validate_payment(request, price)

        # Re-check availability in case someone else borrowed the last copy
        # while this user was filling out the payment form.
        book.refresh_from_db()
        if book.available_copies <= 0:
            errors.append(f"Sorry, '{book.title}' just ran out of copies.")

        if errors:
            for error in errors:
                messages.error(request, error)
        else:
            payment_method = request.POST.get('payment_method') or BorrowRecord.CASH
            BorrowRecord.objects.create(
                user=request.user,
                book=book,
                borrow_date=borrow_date,
                return_date=return_date,
                price=price,
                payment_method=payment_method,
            )
            book.available_copies -= 1
            book.save()
            Waitlist.objects.filter(user=request.user, book=book).delete()
            messages.success(
                request,
                f"You've borrowed '{book.title}'! Please return it by {return_date}."
            )
            return redirect("borrowed_books")

    return render(request, "borrow.html", {
        "book": book,
        "borrow_date": borrow_date,
        "return_date": return_date,
        "price": price,
        "free_reason": free_reason,
        "duration_days": BORROW_DURATION_DAYS,
        "payment_choices": BorrowRecord.PAYMENT_METHOD_CHOICES,
    })

@login_required
def join_waitlist(request, pk):
    book = get_object_or_404(Book, pk=pk)

    if book.available_copies > 0:
        messages.info(request, f"'{book.title}' is available right now — you can borrow it directly.")
        return redirect('book_detail', pk=pk)

    _, created = Waitlist.objects.get_or_create(user=request.user, book=book)
    if created:
        messages.success(request, f"You've been added to the waiting list for '{book.title}'.")
    else:
        messages.info(request, f"You're already on the waiting list for '{book.title}'.")
    return redirect('book_detail', pk=pk)


@login_required
def leave_waitlist(request, pk):
    Waitlist.objects.filter(user=request.user, book_id=pk).delete()
    messages.info(request, "You've been removed from the waiting list.")
    return redirect('book_detail', pk=pk)


@login_required
def borrowed_books(request):
    borrowed = BorrowRecord.objects.filter(
        user=request.user,
        actual_return_date__isnull=True
    )
    today = timezone.now().date()

    total = BorrowRecord.objects.filter(user=request.user).count()
    active = borrowed.count()
    overdue = borrowed.filter(return_date__lt=today).count()

    return render(request, 'borrowed_books.html', {
        'borrow_records': borrowed,
        'total': total,
        'active': active,
        'overdue': overdue,
        'today': today,
    })


@login_required
def profile(request):
    from accounts.forms import ProfileEditForm

    if request.method == "POST":
        form = ProfileEditForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile was updated successfully!")
            return redirect('profile')
        else:
            messages.error(request, "Please fix the errors below.")
    else:
        form = ProfileEditForm(instance=request.user)

    user_records = BorrowRecord.objects.filter(user=request.user)
    today = timezone.now().date()
    subscription = get_active_subscription(request.user)

    context = {
        'form': form,
        'total': user_records.count(),
        'active': user_records.filter(actual_return_date__isnull=True).count(),
        'overdue': user_records.filter(actual_return_date__isnull=True, return_date__lt=today).count(),
        'total_fines': get_user_total_late_fines(request.user),
        'subscription': subscription,
    }
    return render(request, 'profile.html', context)


def help_page(request):
    return render(request, 'help.html')


def categories_books(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug)
    books = category.books.all()
    return render(request, 'category_books.html', {'books': books, 'category': category})


def search_books(request):
    query = request.GET.get('q', '').strip()
    books = Book.objects.select_related('category').all()

    if query:
        books = books.filter(Q(title__icontains=query) | Q(author__icontains=query))

    return render(request, 'search_results.html', {'books': books, 'query': query})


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