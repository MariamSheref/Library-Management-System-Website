from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('borrow/<int:pk>/', views.borrow_book, name='borrow_book'),
    path('waitlist/join/<int:pk>/', views.join_waitlist, name='join_waitlist'),
    path('waitlist/leave/<int:pk>/', views.leave_waitlist, name='leave_waitlist'),
    path('subscribe/', views.subscribe, name='subscribe'),
    path('profile/', views.profile, name='profile'),
    path('borrowed/', views.borrowed_books, name='borrowed_books'),
    path('help/', views.help_page, name='help'),
    path('category/<slug:category_slug>/', views.categories_books, name='category_books'),
    path('return/<int:pk>/', views.return_book, name='return_book'),
    path('search/', views.search_books, name='search'),
]