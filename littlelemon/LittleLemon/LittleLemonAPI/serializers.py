from django.contrib.auth.models import User
from rest_framework import serializers
from .models import MenuItem, Cart, OrderItem, Order, Category

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = '__all__'

class MenuItemSerializer(serializers.ModelSerializer):
    cat_name = serializers.CharField(source='category.title', read_only=True)
    class Meta:
        model = MenuItem
        fields = ['id', 'title', 'price', 'featured', 'category', 'cat_name']


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'username','first_name', 'last_name', 'email', 'password', 'is_staff']
        extra_kwargs = {
            'password': {'write_only': True}
        } 
        
    def create(self, validated_data):
        return User.objects.create_user(**validated_data)
  
    
class CartItemSerializer(serializers.ModelSerializer):
    price = serializers.SerializerMethodField(method_name='get_price')
    unit_price = serializers.DecimalField(
        source='menuitem.price',
        max_digits=6,
        decimal_places=2,
        read_only=True
    )
    title = serializers.CharField(source='menuitem.title', read_only=True)
    user_id = serializers.IntegerField(source='user.id', read_only=True)
    category = serializers.CharField(source='menuitem.category.title', read_only=True)
    class Meta:
        model = Cart
        fields = ['id','user_id', 'category', 'menuitem', 'title','unit_price', 'quantity', 'price']
    
    def get_price(self, obj:Cart):
        return obj.menuitem.price * obj.quantity
    
    def create(self, validated_data):
        menuitem = validated_data['menuitem']
        cart_item = Cart.objects.filter(menuitem=menuitem).first()
        if cart_item:
            cart_item.quantity, cart_item.price = validated_data.get('quantity', cart_item.quantity), validated_data.get('price', cart_item.unit_price * cart_item.quantity)
            cart_item.save()
            return cart_item

        return super().create(validated_data)
        
    
class OrderItemSerializer(serializers.ModelSerializer):
    menuitem_name = serializers.CharField(source='menuitem.name', read_only=True)
    category = serializers.CharField(source='menuitem.category.title', read_only=True)
    class Meta:
        model = OrderItem
        fields = ['id', 'menuitem', 'menuitem_name', 'category', 'quantity', 'unit_price', 'price']
        read_only_fields = ['unit_price', 'price','id', 'menuitem', 'menuitem_name', 'category', 'quantity',]
        

class OrderSerializer(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, read_only=True)
    delivery_crew = serializers.SlugRelatedField(slug_field='username', queryset=User.objects.filter(groups=2))
    class Meta:
        model = Order
        fields = ["id", "user", "delivery_crew", "status", "total", "date", "order_items"]
        read_only_fields = ["user", "total", "date", "order_items",]
        
class ReadOnlyOrderSerializer(serializers.ModelSerializer):
    order_items = OrderItemSerializer(many=True, read_only=True)
    delivery_crew = serializers.SlugRelatedField(slug_field='username', read_only=True)
    class Meta:
        model = Order
        fields = ["id", "user", "delivery_crew", "status", "total", "date", "order_items"]
        read_only_fields = ["user", "total", "date", "order_items",'delivery_crew', 'status']
        
    
    
    
        
        