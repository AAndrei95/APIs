from rest_framework.permissions import BasePermission, SAFE_METHODS

class IsManagerOrDeliveryCrew(BasePermission):
    '''
    Custom permimission class:
    - Admin (superuser) - full access
    - Manager group - full access
    - Delivery crew - read only
    - Customer - read only
    '''
    
    def has_permission(self, request, view):
        user = request.user
       
        if not user or not user.is_authenticated:
           return False
        
        if user.is_superuser:
           return True
       
        if user.groups.filter(name='Manager').exists():
           return True
       
        if user.groups.filter(name='Delivery crew').exists() or user.is_authenticated:
           return request.method in SAFE_METHODS

        return False
     
class IsManager(BasePermission):
    '''
    Custom permimission class:
    - Admin (superuser) - full access
    - Manager group - full access
    '''
    
    def has_permission(self, request, view):
      user = request.user
       
      return (
         user and user.is_authenticated and (
            user.is_superuser or user.groups.filter(name='Manager').exists()
            )
      )