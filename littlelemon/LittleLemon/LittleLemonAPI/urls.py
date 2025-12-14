from django.urls import path
from . import views

urlpatterns = [
    path("menu-items", views.MenuItemsView.as_view()),
    path('menu-items/<int:pk>', views.SingleItemView.as_view()),
    path('categories', views.CategoryView.as_view()),
    path('groups/manager/users', views.ManagerViewGroup.as_view()),
    path('groups/manager/users/<int:pk>', views.ManagerView.as_view()),
    path('groups/delivery-crew/users', views.DeliveryCrewGroup.as_view()),
    path('groups/delivery-crew/users/<int:pk>', views.DeliveryCrew.as_view()),
    path('cart/menu-items', views.CartItems.as_view()),
    path('orders', views.AllOrdersItems.as_view()),
    path('orders/<int:pk>', views.SingleOrderItems.as_view()),
]