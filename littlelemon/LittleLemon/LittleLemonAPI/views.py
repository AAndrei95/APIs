from django.shortcuts import render, get_object_or_404
from django.contrib.auth.models import User, Group
from django_filters.rest_framework import DjangoFilterBackend 
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.filters import SearchFilter, OrderingFilter
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated
from rest_framework import generics
from .permissions import IsManagerOrDeliveryCrew, IsManager
from .models import MenuItem, Cart, OrderItem, Order, Category
from .serializers import MenuItemSerializer, UserSerializer, CartItemSerializer, OrderSerializer, ReadOnlyOrderSerializer, CategorySerializer


# Menu items views
class MenuItemsView(generics.ListCreateAPIView):
    permission_classes = [IsManagerOrDeliveryCrew]
    serializer_class = MenuItemSerializer
    filter_backends = [DjangoFilterBackend, SearchFilter, OrderingFilter]
    filterset_fields = ['category']
    ordering_fields = ['price','category']
    search_fields = ['category__title']
      
    def get_queryset(self):
        queryset = MenuItem.objects.all()
        return queryset
        
    def perform_create(self, serializer):
        return super().perform_create(serializer)        
  
    
class SingleItemView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsManagerOrDeliveryCrew]
    serializer_class = MenuItemSerializer
      
    def get_object(self):
        pk = self.kwargs.get('pk')
        item = get_object_or_404(MenuItem, pk=pk)
        return item
    

class CategoryView(generics.ListCreateAPIView):
    permission_classes = [IsManagerOrDeliveryCrew]
    serializer_class = CategorySerializer
    
    def get_queryset(self):
        queryset = Category.objects.all()
        return queryset
    
    def perform_create(self, serializer):
        return super().perform_create(serializer) 
     
                
# User group manipulation views
class ManagerViewGroup(generics.ListCreateAPIView):
    permission_classes = [IsManager]
    serializer_class = UserSerializer
    
    def get_queryset(self): 
        queryset = User.objects.all()
        group_name = Group.objects.get(name='Manager')
        if group_name:
            queryset = queryset.filter(groups__name=group_name)
        return queryset
    
    def perform_create(self, serializer):
        user = serializer.save()
        group, _ = Group.objects.get_or_create(name='Manager')
        user.groups.add(group)


class ManagerView(generics.RetrieveAPIView):
    permission_classes = [IsManager]
    serializer_class = UserSerializer
    
    def get_queryset(self):
        return User.objects.filter(groups__name='Manager')
    
    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        managers_group = Group.objects.get(name='Manager')
        if managers_group in user.groups.all():
            user.groups.remove(managers_group)
            return Response({'detail': 'The user has been removed from the Manager group.'}, status.HTTP_204_NO_CONTENT)


class DeliveryCrewGroup(generics.ListCreateAPIView):
    permission_classes = [IsManager]
    serializer_class = UserSerializer
    
    def get_queryset(self): 
        queryset = User.objects.all()
        group_name = Group.objects.get(name='Delivery crew')
        if group_name:
            queryset = queryset.filter(groups__name=group_name)
        return queryset
    
    def perform_create(self, serializer):
        user = serializer.save()
        group, _ = Group.objects.get_or_create(name='Delivery crew')
        user.groups.add(group)

        
class DeliveryCrew(generics.RetrieveAPIView):
    permission_classes = [IsManager]
    serializer_class = UserSerializer
    
    def get_queryset(self):
        return User.objects.filter(groups__name='Delivery crew')
    
    def delete(self, request, pk):
        user = get_object_or_404(User, pk=pk)
        delivery_group = Group.objects.get(name='Delivery crew')
        if delivery_group in user.groups.all():
            user.groups.remove(delivery_group)
            return Response({'detail': 'The user has been removed from the Delivey crew group.'}, status.HTTP_204_NO_CONTENT)


# Cart manipulation views
class CartItems(generics.ListCreateAPIView, generics.DestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = CartItemSerializer
    filter_backends = [DjangoFilterBackend]
    filterset_fields = ["menuitem__category"]
    
    def get_queryset(self):
        return Cart.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    def delete(self, request, *args, **kwargs):
        Cart.objects.all().delete()
        return Response({'detail': 'All the items in your cart have been succesfully removed.'}, status.HTTP_204_NO_CONTENT)


# Order manipulation views    
class AllOrdersItems(generics.GenericAPIView):
    serializer_class = ReadOnlyOrderSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.groups.filter(name='Manager').exists():
            return Order.objects.all().order_by('-date')
        elif user.groups.filter(name='Delivery crew').exists():
            return Order.objects.filter(delivery_crew__gt=0)
        return Order.objects.filter(user=self.request.user).order_by('-date') 

    # GET /api/orders/ - return all orders for user
    def get(self, request, *args, **kwargs):
        queryset = self.get_queryset()
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)

    # POST /api/orders/ - create an order from cart
    def post(self, request, *args, **kwargs):
        user = request.user
        cart_items = Cart.objects.filter(user=user)
        items = OrderItem.objects.filter(order_id=user)

        if not cart_items.exists():
            return Response({"detail": "Cart is empty"}, status=status.HTTP_400_BAD_REQUEST)

        total = sum(item.menuitem.price * item.quantity for item in cart_items)

        # Create Order
        order = Order.objects.create(
            user=user,
            total=total,
            status=False,  # pending
            date=timezone.now().date()
        )

        # Create OrderItems
        order_items = []
        for item in cart_items:
            order_items.append(
                OrderItem(
                    order=user,
                    menuitem=item.menuitem,
                    quantity=item.quantity,
                    unit_price=item.menuitem.price,
                    price=item.menuitem.price * item.quantity
                )
            )
        OrderItem.objects.bulk_create(order_items)

        # Clear cart
        cart_items.delete()
        items.delete()

        serializer = self.get_serializer(order)
        return Response(serializer.data, status=status.HTTP_201_CREATED)


class SingleOrderItems(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrderSerializer
    
    def get_object(self):
        user = self.request.user
        pk = self.kwargs.get('pk')
        order = get_object_or_404(Order, pk=pk)
        if user.is_superuser or user.groups.filter(name='Manager').exists():
            return order
         
        if order.delivery_crew != None and user.groups.filter(name='Delivery crew').exists():
            if order.delivery_crew.username == user.username :
                return order
            else:
                raise PermissionDenied('You do not have permission to view this order.')
            
        if order.user.username != user:
            raise PermissionDenied('You do not have permission to view this order.')
    
    def get_serializer(self, *args, **kwargs):
        serializer = super().get_serializer(*args, **kwargs)
        
        if self.request.user.groups.filter(name='Delivery crew').exists():
            serializer.fields['delivery_crew'].read_only = True
            serializer.fields['status'].read_only = False
        
        elif self.request.user.groups.filter(name='').exists():
            serializer.fields['delivery_crew', 'status'].read_only = True
        return serializer
            
    def delete(self, request, *args, **kwargs):
        user = self.request.user
        pk = self.kwargs.get('pk')
        order = get_object_or_404(Order,pk=pk)
        if user.is_superuser or user.groups.filter(name='Manager').exists():
            order.delete()
            return Response({'detail': 'The order has been removed succesfully!'}, status.HTTP_204_NO_CONTENT)
        
        else:
            return Response({'detail': 'You are not allowed to delete the order!'}, status.HTTP_403_FORBIDDEN)
        
    def put(self, request, *args, **kwargs):
        user = self.request.user
        pk = self.kwargs.get('pk')
        order = get_object_or_404(Order,pk=pk)
        serializer = OrderSerializer(order, data=request.data, context=request)
        if user.is_superuser or user.groups.filter(name='Manager').exists():
            serializer.fields['delivery_crew', 'status'].read_only = False
            if serializer.is_valid(raise_exception=True):
                serializer.save()
                return Response(serializer.data, status.HTTP_200_OK)
            
        elif user.groups.filter(name='Delivery crew').exists():
            serializer.fields['delivery_crew'].read_only = True
            serializer.fields['status'].read_only = False
            if serializer.is_valid(raise_exception=True):
                serializer.save()
                return Response(serializer.data, status.HTTP_200_OK)
            
        else:
            return Response({'detail': 'You are not allowed to modify this order!'}, status.HTTP_401_UNAUTHORIZED)