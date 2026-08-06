from django.contrib import admin
from .models import Book, BorrowRecord, Category, Waitlist, Subscription


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug')
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)


@admin.register(Book)
class BookAdmin(admin.ModelAdmin):
    list_display = ('title', 'author', 'category', 'available_copies', 'borrow_price', 'published_date')
    list_editable = ('borrow_price',)
    list_filter = ('category',)
    search_fields = ('title', 'author')


@admin.register(BorrowRecord)
class BorrowRecordAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'borrow_date', 'return_date', 'actual_return_date', 'price', 'payment_method')
    list_filter = ('actual_return_date', 'payment_method')


@admin.register(Waitlist)
class WaitlistAdmin(admin.ModelAdmin):
    list_display = ('user', 'book', 'created_at')
    list_filter = ('book',)


@admin.register(Subscription)
class SubscriptionAdmin(admin.ModelAdmin):
    list_display = ('user', 'is_active', 'current_period_end', 'last_price_paid', 'payment_method')
    list_filter = ('is_active', 'payment_method')