from django.db import models
from django.contrib.auth.models import User
import datetime

class Book(models.Model):
    CATEGORY_CHOICES = [
        ('novels', 'Novels'),
        ('personal_development', 'Personal Development'),
        ('programming', 'Programming'),
    ]
    title = models.CharField(max_length=200)
    author = models.CharField(max_length=150)
    description = models.TextField()
    cover_image = models.ImageField(upload_to='book_covers/')
    category = models.CharField(max_length=30, choices=CATEGORY_CHOICES)
    published_date = models.DateField()
    available_copies = models.PositiveIntegerField(default=1)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class BorrowRecord(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='borrow_records')
    book = models.ForeignKey(Book, on_delete=models.CASCADE, related_name='borrow_records')
    borrow_date = models.DateField()
    return_date = models.DateField()
    actual_return_date = models.DateField(null=True, blank=True)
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