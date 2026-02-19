from rest_framework import status, generics
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.authtoken.models import Token
from django.contrib.auth import authenticate, get_user_model
from django.utils import timezone
from django.db.models import Q
from .serializers import UserSerializer, UserCreateSerializer, LoginSerializer

User = get_user_model()


@api_view(['POST'])
@permission_classes([AllowAny])
def signup(request):
    # Handle FormData for image uploads
    data = request.data.copy()
    
    # Extract images from request
    images = request.FILES.getlist('images')
    if images and len(images) > 0:
        # Use first image as profile picture
        data['profile_picture'] = images[0]
    
    serializer = UserCreateSerializer(data=data)
    if serializer.is_valid():
        user = serializer.save()
        # New users are not verified by default - admin must verify
        user.is_verified = False
        user.is_landlord = False  # Remove landlord designation
        user.save()
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([AllowAny])
def login(request):
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = authenticate(
            email=serializer.validated_data['email'],
            password=serializer.validated_data['password']
        )
        if user:
            token, created = Token.objects.get_or_create(user=user)
            return Response({
                'token': token.key,
                'user': UserSerializer(user).data
            })
        return Response({'error': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout(request):
    request.user.auth_token.delete()
    return Response({'message': 'Logged out successfully'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_current_user(request):
    serializer = UserSerializer(request.user)
    return Response(serializer.data)


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def profile(request):
    if request.method == 'GET':
        serializer = UserSerializer(request.user)
        return Response(serializer.data)
    
    elif request.method == 'PUT':
        serializer = UserSerializer(request.user, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            return Response(serializer.data)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def profile_picture(request):
    """Upload or replace profile picture."""
    picture = request.FILES.get('profile_picture')
    if not picture:
        return Response({'error': 'profile_picture file is required'}, status=status.HTTP_400_BAD_REQUEST)
    # Optional: limit size and type
    if picture.size > 5 * 1024 * 1024:  # 5MB
        return Response({'error': 'File too large (max 5MB)'}, status=status.HTTP_400_BAD_REQUEST)
    request.user.profile_picture = picture
    request.user.save()
    return Response(UserSerializer(request.user).data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def request_delete_account(request):
    user = request.user
    user.delete_requested_at = timezone.now()
    user.save()
    return Response({
        'message': 'Account deletion requested',
        'delete_scheduled_date': user.delete_scheduled_date
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def cancel_delete_request(request):
    user = request.user
    user.delete_requested_at = None
    user.save()
    return Response({'message': 'Account deletion cancelled'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def search_user_by_phone(request):
    """
    Search for a user by phone number.
    """
    phone_number = request.data.get('phone_number')
    
    if not phone_number:
        return Response(
            {'error': 'Phone number is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    # Normalize the phone number (remove spaces, dashes, etc.)
    normalized_phone = phone_number.replace(' ', '').replace('-', '').replace('+', '')
    
    try:
        user = User.objects.get(phone_number=normalized_phone)
        serializer = UserSerializer(user)
        return Response(serializer.data)
    except User.DoesNotExist:
        return Response(
            {'error': 'User not found with this phone number'},
            status=status.HTTP_404_NOT_FOUND
        )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile_by_id(request, pk):
    """Fetch another user's public profile by ID."""
    try:
        other = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    serializer = UserSerializer(other)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def search_users(request):
    """
    Search for users by name, email, or phone number.
    If no query provided, returns all users (paginated).
    """
    query = request.GET.get('q', '').strip()
    
    # Exclude current user from all queries
    users = User.objects.exclude(id=request.user.id)
    
    # If query provided, filter by name, email, or phone_number
    if query and len(query) >= 2:
        # Check if query looks like an email (contains @)
        is_email_like = '@' in query
        
        if is_email_like:
            # For email-like queries, prioritize exact match (case-insensitive)
            # iexact is case-insensitive, so it will match regardless of case
            users = users.filter(
                Q(email__iexact=query) |
                Q(email__icontains=query) |
                Q(name__icontains=query) |
                Q(phone_number__icontains=query)
            )
        else:
            # For non-email queries, search in all fields
            users = users.filter(
                Q(name__icontains=query) |
                Q(email__icontains=query) |
                Q(phone_number__icontains=query)
            )
    
    # Order by most recent first
    users = users.order_by('-created_at')
    
    # Limit results to 50 for performance
    users = users[:50]
    
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def recent_user_searches_list(request):
    from .models import UserSearchQuery
    items = UserSearchQuery.objects.filter(user=request.user).values('id', 'query', 'created_at')[:20]
    return Response([{'id': x['id'], 'query': x['query'], 'created_at': x['created_at'].isoformat()} for x in items])


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def recent_user_searches_save(request):
    from .models import UserSearchQuery
    query = (request.data.get('query') or request.data.get('q') or '').strip()
    if not query:
        return Response({'error': 'query is required'}, status=status.HTTP_400_BAD_REQUEST)
    UserSearchQuery.objects.create(user=request.user, query=query)
    return Response({'message': 'Search saved'}, status=status.HTTP_201_CREATED)
