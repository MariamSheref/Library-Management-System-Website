from decimal import Decimal

from django.db import models
from django.contrib.auth.models import User
from django.utils.text import slugify
import datetime


class Category(models.Model):
    """A book category/genre. Fully editable from the Django admin —
    staff can add, rename, or delete categories without touching code."""
    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=100, unique=True, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'Categories'

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Book(models.Model):
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    description = models.TextField()
    cover_image = models.ImageField(upload_to='book_covers/')
    category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name='books'
    )
    published_date = models.DateField()
    available_copies = models.PositiveIntegerField(default=1)
    borrow_price = models.DecimalField(
        max_digits=6, decimal_places=2, default=Decimal('5.00'),
        help_text="Flat borrowing fee charged for this book's 14-day loan period."
    )
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class BorrowRecord(models.Model):
    CASH = 'cash'
    VISA = 'visa'
    PAYPAL = 'paypal'
    PAYMENT_METHOD_CHOICES = [
        (CASH, 'Cash at the library'),
        (VISA, 'Visa / Card'),
        (PAYPAL, 'PayPal'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrow_records')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrow_records')
    borrow_date = models.DateField()
    return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
    price = models.DecimalField(max_digits=6, decimal_places=2, default=0)
    payment_method = models.CharField(max_length=10, choices=PAYMENT_METHOD_CHOICES, default=CASH)
    created_at = models.DateTimeField(auto_now_add=True)
    returned = models.BooleanField(default=False)
    active = models.BooleanField(default=True)

    @property
    def calculate_late_fines(self):
        """Calculates late Fines based on overdue days."""
        daily_fines_rate = 5

        if not self.actual_return_date:
            current_end_date = datetime.date.today()
        else:
            current_end_date = self.actual_return_date

        # Check if the book is overdue
        if current_end_date > self.return_date:
            overdue_days = (current_end_date - self.return_date).days
            return overdue_days * daily_fines_rate

        return 0

    def __str__(self):
        return f"{self.user.username} - {self.book.title}"


class Waitlist(models.Model):
    """Tracks users waiting for a fully-borrowed book to become available."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='waitlist_entries')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='waitlist_entries')
    created_at = models.DateTimeField(auto_now_add=True)
    notified = models.BooleanField(
        default=False,
        help_text="Set when a returned copy has been offered to this person."
    )

    class Meta:
        unique_together = ('user', 'book')
        ordering = ['created_at']

    def __str__(self):
        return f"{self.user.username} waiting for {self.book.title}"


class Subscription(models.Model):
    """A user's monthly subscription. While active, borrowing is included
    (no per-book fee). The very first month is billed at half price."""

    STANDARD = 'standard'
    PREMIUM = 'premium'
    PLAN_CHOICES = [
        (STANDARD, 'Standard'),
        (PREMIUM, 'Premium'),
    ]

    # Single source of truth for what each plan costs and includes.
    PLAN_PRICES = {
        STANDARD: Decimal('150.00'),
        PREMIUM: Decimal('250.00'),
    }
    PLAN_LIMITS = {
        STANDARD: 3,
        PREMIUM: 5,
    }

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='subscription')
    plan = models.CharField(
        max_length=20,
        choices=PLAN_CHOICES,
        default=STANDARD
    )

    monthly_limit = models.PositiveIntegerField(default=3)
    is_active = models.BooleanField(default=True)
    started_at = models.DateTimeField(auto_now_add=True)
    current_period_end = models.DateField()
    payment_method = models.CharField(max_length=10, choices=BorrowRecord.PAYMENT_METHOD_CHOICES, default=BorrowRecord.CASH)
    last_price_paid = models.DecimalField(max_digits=6, decimal_places=2, default=0)

    def save(self, *args, **kwargs):
        # Keep monthly_limit in sync with plan so it can never drift
        # (e.g. a premium subscription accidentally left at limit=3).
        self.monthly_limit = self.PLAN_LIMITS.get(self.plan, self.monthly_limit)
        super().save(*args, **kwargs)

    def is_currently_active(self):
        return self.is_active and self.current_period_end >= datetime.date.today()

    def __str__(self):
        return f"{self.user.username}'s subscription ({self.get_plan_display()})"