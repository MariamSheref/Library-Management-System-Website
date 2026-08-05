from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('book/<int:pk>/', views.book_detail, name='book_detail'),
    path('borrow/<int:pk>/', views.borrow_book, name='borrow_book'),
    path('profile/', views.profile, name='profile'),
    path('borrowed/', views.borrowed_books, name='borrowed_books'),
    path('help/', views.help_page, name='help'),
    path('category/<str:categoryname>/<str:categoryvalue>/', views.categories_books, name='category_books'),
    path("return/<int:pk>/",views.return_book,name="return_book")
]