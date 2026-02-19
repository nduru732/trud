from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.auth import get_user_model
from django.db.models import Count, Q
from django.utils import timezone
from django.shortcuts import render
from datetime import timedelta
from houses.models import House, HouseDeleteRequest
from .models import SiteVisit, SearchQuery, SiteSettings, PropertyView, ContactActivity, SavedSearch, Activity
from users.serializers import UserSerializer, UserCreateSerializer
from houses.serializers import HouseSerializer, HouseDeleteRequestSerializer, HouseCreateSerializer

User = get_user_model()


def is_admin_pro(user):
    return user.is_authenticated and user.is_admin_pro


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_user_by_admin(request):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = UserCreateSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.save()
        # Admin can set verification status
        if request.data.get('is_verified'):
            user.is_verified = True
            user.save()
        return Response(UserSerializer(user).data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_all_users(request):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    users = User.objects.all()
    serializer = UserSerializer(users, many=True)
    return Response(serializer.data)


@api_view(['PUT'])
@permission_classes([IsAuthenticated])
def update_user_by_admin(request, pk):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        user = User.objects.get(pk=pk)
    except User.DoesNotExist:
        return Response({'error': 'User not found'}, status=status.HTTP_404_NOT_FOUND)
    
    # Admin can update verification status
    if 'is_verified' in request.data:
        user.is_verified = request.data['is_verified']
    if 'is_admin_pro' in request.data:
        user.is_admin_pro = request.data['is_admin_pro']
    
    serializer = UserSerializer(user, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(serializer.data)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_admin_houses(request):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    houses = House.objects.all()
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_house_by_admin(request):
    """Admin can create houses directly without approval requirement"""
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    serializer = HouseCreateSerializer(data=request.data)
    if serializer.is_valid():
        house = serializer.save(
            owner=request.user,
            is_approved=True  # Admin-created houses are auto-approved
        )
        return Response(
            HouseSerializer(house, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def approve_house(request, pk):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        house = House.objects.get(pk=pk)
    except House.DoesNotExist:
        return Response({'error': 'House not found'}, status=status.HTTP_404_NOT_FOUND)
    
    house.is_approved = True
    house.status = House.STATUS_ACTIVE
    house.rejection_reason = ''
    house.save()
    serializer = HouseSerializer(house, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def reject_house(request, pk):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    try:
        house = House.objects.get(pk=pk)
    except House.DoesNotExist:
        return Response({'error': 'House not found'}, status=status.HTTP_404_NOT_FOUND)
    reason = request.data.get('rejection_reason', '')
    house.status = House.STATUS_REJECTED
    house.rejection_reason = reason
    house.save()
    serializer = HouseSerializer(house, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_delete_requests(request):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    delete_requests = HouseDeleteRequest.objects.all()
    serializer = HouseDeleteRequestSerializer(delete_requests, many=True)
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def process_delete_request(request, pk):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    try:
        delete_request = HouseDeleteRequest.objects.get(pk=pk)
    except HouseDeleteRequest.DoesNotExist:
        return Response({'error': 'Delete request not found'}, status=status.HTTP_404_NOT_FOUND)
    
    action = request.data.get('action')  # 'approve' or 'reject'
    
    if action == 'approve':
        delete_request.status = 'approved'
        delete_request.processed_at = timezone.now()
        delete_request.processed_by = request.user
        delete_request.save()
        delete_request.house.delete()
        return Response({'message': 'House deleted successfully'})
    
    elif action == 'reject':
        delete_request.status = 'rejected'
        delete_request.processed_at = timezone.now()
        delete_request.processed_by = request.user
        delete_request.save()
        return Response({'message': 'Delete request rejected'})
    
    return Response({'error': 'Invalid action'}, status=status.HTTP_400_BAD_REQUEST)


# --- Activities API (recent views, liked, contact, feed) ---

@api_view(['GET'])
@permission_classes([IsAuthenticated])
def activities_list(request):
    """Combined recent activity feed (last 20): views and contact."""
    limit = min(int(request.GET.get('limit', 20)), 50)
    activities = []
    for v in PropertyView.objects.filter(user=request.user).select_related('house')[:limit]:
        activities.append({
            'type': 'view',
            'timestamp': v.timestamp.isoformat(),
            'house_id': v.house_id,
            'house_title': v.house.title,
        })
    for c in ContactActivity.objects.filter(user=request.user).select_related('house')[:limit]:
        activities.append({
            'type': 'contact',
            'timestamp': c.timestamp.isoformat(),
            'house_id': c.house_id,
            'house_title': c.house.title,
        })
    activities.sort(key=lambda x: x['timestamp'], reverse=True)
    return Response(activities[:limit])


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def recent_views_list(request):
    """Recently viewed properties (houses) for current user, most recent first."""
    limit = min(int(request.GET.get('limit', 20)), 50)
    views = PropertyView.objects.filter(user=request.user).order_by('-timestamp').values_list('house_id', flat=True)
    seen = set()
    house_ids = []
    for hid in views:
        if hid not in seen:
            seen.add(hid)
            house_ids.append(hid)
        if len(house_ids) >= limit:
            break
    houses = list(House.objects.filter(id__in=house_ids))
    order = {hid: i for i, hid in enumerate(house_ids)}
    houses.sort(key=lambda h: order.get(h.id, 999))
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def liked_list(request):
    """Liked/saved properties for current user."""
    houses = request.user.liked_houses.all()
    # Only show active/approved listings in liked list
    houses = houses.filter(
        Q(status=House.STATUS_ACTIVE) | Q(status=House.STATUS_APPROVED) | Q(is_approved=True)
    ).distinct()
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def activities_stats(request):
    """Activity statistics for dashboard."""
    views_count = PropertyView.objects.filter(user=request.user).count()
    liked_count = request.user.liked_houses.count()
    contact_count = ContactActivity.objects.filter(user=request.user).count()
    saved_searches_count = SavedSearch.objects.filter(user=request.user).count()
    return Response({
        'views_count': views_count,
        'liked_count': liked_count,
        'contact_count': contact_count,
        'saved_searches_count': saved_searches_count,
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_contact(request):
    """Log contact activity (user contacted agent about a listing)."""
    house_id = request.data.get('house_id')
    if not house_id:
        return Response({'error': 'house_id required'}, status=status.HTTP_400_BAD_REQUEST)
    try:
        house = House.objects.get(pk=house_id)
    except House.DoesNotExist:
        return Response({'error': 'House not found'}, status=status.HTTP_404_NOT_FOUND)
    ContactActivity.objects.get_or_create(user=request.user, house=house)
    return Response({'message': 'Contact logged'})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def track_activity(request):
    """Generic activity tracking endpoint."""
    activity_type = request.data.get('activity_type')
    target_id = request.data.get('target_id')
    target_type = request.data.get('target_type', 'listing')
    metadata = request.data.get('metadata', {})
    if not activity_type or target_id is None:
        return Response({'error': 'activity_type and target_id required'}, status=status.HTTP_400_BAD_REQUEST)
    # Validate activity_type against allowed choices
    valid_activity_types = [choice[0] for choice in Activity.ACTIVITY_TYPES]
    if activity_type not in valid_activity_types:
        return Response({'error': 'Invalid activity_type'}, status=status.HTTP_400_BAD_REQUEST)
    ip = request.META.get('REMOTE_ADDR')
    Activity.objects.create(
        user=request.user,
        activity_type=activity_type,
        target_id=int(target_id),
        target_type=target_type,
        metadata=metadata or {},
        ip_address=ip,
    )
    return Response({'message': 'Activity tracked'})


# --- Saved Searches API ---

@api_view(['GET', 'POST'])
@permission_classes([IsAuthenticated])
def saved_searches_list(request):
    if request.method == 'GET':
        searches = SavedSearch.objects.filter(user=request.user)
        data = [{
            'id': s.id,
            'name': s.name,
            'query': s.query,
            'location': s.location,
            'house_type': s.house_type,
            'listing_type': s.listing_type,
            'price_min': str(s.price_min) if s.price_min is not None else None,
            'price_max': str(s.price_max) if s.price_max is not None else None,
            'created_at': s.created_at.isoformat(),
        } for s in searches]
        return Response(data)
    # POST - create saved search
    name = request.data.get('name', '').strip()
    if not name:
        return Response({'error': 'name is required'}, status=status.HTTP_400_BAD_REQUEST)
    search = SavedSearch.objects.create(
        user=request.user,
        name=name,
        query=request.data.get('query', ''),
        location=request.data.get('location', ''),
        house_type=request.data.get('house_type', ''),
        listing_type=request.data.get('listing_type', ''),
        price_min=request.data.get('price_min'),
        price_max=request.data.get('price_max'),
    )
    return Response({
        'id': search.id,
        'name': search.name,
        'query': search.query,
        'location': search.location,
        'house_type': search.house_type,
        'listing_type': search.listing_type,
        'price_min': str(search.price_min) if search.price_min else None,
        'price_max': str(search.price_max) if search.price_max else None,
        'created_at': search.created_at.isoformat(),
    }, status=status.HTTP_201_CREATED)


@api_view(['DELETE'])
@permission_classes([IsAuthenticated])
def saved_search_delete(request, pk):
    try:
        search = SavedSearch.objects.get(pk=pk, user=request.user)
    except SavedSearch.DoesNotExist:
        return Response({'error': 'Not found'}, status=status.HTTP_404_NOT_FOUND)
    search.delete()
    return Response(status=status.HTTP_204_NO_CONTENT)


from django.db.models.functions import TruncDate, TruncWeek, TruncMonth, TruncHour, TruncDay, TruncYear
from django.db.models import DateTimeField
from django.db import connection
from django.utils.dateparse import parse_datetime

def get_date_range(period):
    """Get date range based on period"""
    now = timezone.now()
    
    period_map = {
        '1minute': timedelta(minutes=1),
        '10minutes': timedelta(minutes=10),
        '30minutes': timedelta(minutes=30),
        '1hour': timedelta(hours=1),
        '3hours': timedelta(hours=3),
        '6hours': timedelta(hours=6),
        '12hours': timedelta(hours=12),
        '1day': timedelta(days=1),
        '3days': timedelta(days=3),
        '1week': timedelta(weeks=1),
        '2weeks': timedelta(weeks=2),
        '1month': timedelta(days=30),
        '3months': timedelta(days=90),
        '4months': timedelta(days=120),
        '6months': timedelta(days=180),
        '1year': timedelta(days=365),
        '2years': timedelta(days=730),
        '3years': timedelta(days=1095),
        '5years': timedelta(days=1825),
    }
    
    if period == 'ytd':
        # Year to date - from January 1st of current year
        return now.replace(month=1, day=1, hour=0, minute=0, second=0, microsecond=0)
    elif period == 'all':
        # All time - return None to indicate no filter
        return None
    elif period in period_map:
        return now - period_map[period]
    else:
        # Default to 1 day
        return now - timedelta(days=1)

def get_trunc_func(period, field='created_at'):
    """Get the appropriate truncation function based on period"""
    # For very short periods (minutes), use hour truncation with filtering
    if period in ['1minute', '10minutes', '30minutes']:
        return TruncHour(field)  # Group by hour for minute-level views
    elif period in ['1hour', '3hours', '6hours', '12hours']:
        return TruncHour(field)
    elif period in ['1day', '3days']:
        return TruncDay(field)
    elif period in ['1week', '2weeks']:
        return TruncWeek(field)
    elif period in ['1month', '3months', '4months', '6months']:
        return TruncMonth(field)
    elif period in ['1year', '2years', '3years', '5years', 'ytd']:
        return TruncMonth(field)  # Use month for yearly views
    else:
        return TruncDate(field)

def get_time_key(period):
    """Get the key name for the time field based on period"""
    if period in ['1minute', '10minutes', '30minutes']:
        return 'hour'  # Use hour key since we're grouping by hour
    elif period in ['1hour', '3hours', '6hours', '12hours']:
        return 'hour'
    elif period in ['1day', '3days']:
        return 'day'
    elif period in ['1week', '2weeks']:
        return 'week'
    elif period in ['1month', '3months', '4months', '6months', '1year', '2years', '3years', '5years', 'ytd']:
        return 'month'
    else:
        return 'day'

# Analytics endpoints - accessible without authentication
@api_view(['GET'])
@permission_classes([AllowAny])
def signups_by_time(request):
    period = request.GET.get('period', '1day')
    date_from = get_date_range(period)
    trunc_func = get_trunc_func(period)
    time_key = get_time_key(period)
    
    queryset = User.objects.all()
    if date_from is not None:
        queryset = queryset.filter(created_at__gte=date_from)
    
    signups = queryset.annotate(
        time_period=trunc_func
    ).values('time_period').annotate(count=Count('id')).order_by('time_period')
    
    # Convert dates to strings for JSON
    result = []
    for s in signups:
        result.append({time_key: str(s['time_period']), 'count': s['count']})
    
    return Response(result)


# Analytics endpoints - accessible without authentication
@api_view(['GET'])
@permission_classes([AllowAny])
def visits_by_time(request):
    period = request.GET.get('period', '1day')
    date_from = get_date_range(period)
    
    # For visits, use timestamp field
    trunc_func = get_trunc_func(period, 'timestamp')
    time_key = get_time_key(period)
    
    queryset = SiteVisit.objects.all()
    if date_from is not None:
        queryset = queryset.filter(timestamp__gte=date_from)
    
    visits = queryset.annotate(
        time_period=trunc_func
    ).values('time_period').annotate(count=Count('id')).order_by('time_period')
    
    # Convert dates to strings for JSON
    result = []
    for v in visits:
        result.append({time_key: str(v['time_period']), 'count': v['count']})
    
    return Response(result)


@api_view(['GET'])
@permission_classes([AllowAny])
def houses_by_time(request):
    period = request.GET.get('period', '1day')
    date_from = get_date_range(period)
    trunc_func = get_trunc_func(period)
    time_key = get_time_key(period)
    
    queryset = House.objects.all()
    if date_from is not None:
        queryset = queryset.filter(created_at__gte=date_from)
    
    houses = queryset.annotate(
        time_period=trunc_func
    ).values('time_period').annotate(count=Count('id')).order_by('time_period')
    
    # Convert dates to strings for JSON
    result = []
    for h in houses:
        result.append({time_key: str(h['time_period']), 'count': h['count']})
    
    return Response(result)


@api_view(['GET'])
@permission_classes([AllowAny])
def most_liked_houses(request):
    limit = int(request.GET.get('limit', 10))
    houses = House.objects.annotate(
        like_count=Count('likes')
    ).order_by('-like_count')[:limit]
    
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def house_types_stats(request):
    types = House.objects.values('house_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    return Response(list(types))


@api_view(['GET'])
@permission_classes([AllowAny])
def locations_stats(request):
    locations = House.objects.values('location').annotate(
        count=Count('id')
    ).order_by('-count')[:20]
    
    return Response(list(locations))


@api_view(['GET'])
@permission_classes([AllowAny])
def most_searched_prices(request):
    limit = int(request.GET.get('limit', 20))
    
    # Get price ranges from searches
    searches = SearchQuery.objects.filter(
        Q(price_min__isnull=False) | Q(price_max__isnull=False)
    ).values('price_min', 'price_max').annotate(
        count=Count('id')
    ).order_by('-count')[:limit]
    
    return Response(list(searches))


@api_view(['GET'])
@permission_classes([AllowAny])
def available_houses_stats(request):
    available = House.objects.filter(is_available=True).count()
    unavailable = House.objects.filter(is_available=False).count()
    
    return Response({
        'available': available,
        'unavailable': unavailable,
        'total': available + unavailable
    })


@api_view(['GET', 'PUT'])
@permission_classes([IsAuthenticated])
def site_settings(request):
    if not is_admin_pro(request.user):
        return Response({'error': 'Admin access required'}, status=status.HTTP_403_FORBIDDEN)
    
    settings = SiteSettings.get_settings()
    
    if request.method == 'GET':
        return Response({
            'site_name': settings.site_name,
            'site_logo': settings.site_logo.url if settings.site_logo else None,
            'delete_account_days': settings.delete_account_days,
        })
    
    elif request.method == 'PUT':
        if 'site_name' in request.data:
            settings.site_name = request.data['site_name']
        if 'site_logo' in request.FILES:
            settings.site_logo = request.FILES['site_logo']
        if 'delete_account_days' in request.data:
            settings.delete_account_days = request.data['delete_account_days']
        
        settings.save()
        
        return Response({
            'site_name': settings.site_name,
            'site_logo': settings.site_logo.url if settings.site_logo else None,
            'delete_account_days': settings.delete_account_days,
        })


# Public analytics endpoints - returns basic stats without requiring admin
@api_view(['GET'])
@permission_classes([AllowAny])
def signups_analytics(request):
    """Legacy endpoint - returns signup stats"""
    period = request.GET.get('period', 'month')
    thirty_days_ago = timezone.now() - timedelta(days=30)
    total_signups = User.objects.count()
    recent_signups = User.objects.filter(created_at__gte=thirty_days_ago).count()
    
    return Response({
        'total': total_signups,
        'recent': recent_signups,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def visits_analytics(request):
    """Legacy endpoint - returns visit stats"""
    total_visits = SiteVisit.objects.count()
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_visits = SiteVisit.objects.filter(timestamp__gte=thirty_days_ago).count()
    
    return Response({
        'total': total_visits,
        'recent': recent_visits,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def houses_analytics(request):
    """Legacy endpoint - returns house stats"""
    total_houses = House.objects.count()
    thirty_days_ago = timezone.now() - timedelta(days=30)
    recent_houses = House.objects.filter(created_at__gte=thirty_days_ago).count()
    
    return Response({
        'total': total_houses,
        'recent': recent_houses,
    })


@api_view(['GET'])
@permission_classes([AllowAny])
def most_liked_analytics(request):
    """Legacy endpoint - returns most liked houses"""
    houses = House.objects.annotate(
        like_count=Count('likes')
    ).order_by('-like_count')[:10]
    
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def prices_analytics(request):
    """Legacy endpoint - returns most searched prices"""
    searches = SearchQuery.objects.filter(
        Q(price_min__isnull=False) | Q(price_max__isnull=False)
    ).values('price_min', 'price_max').annotate(
        count=Count('id')
    ).order_by('-count')[:20]
    
    return Response(list(searches))


@api_view(['GET'])
@permission_classes([AllowAny])
def types_analytics(request):
    """Legacy endpoint - returns house types stats"""
    types = House.objects.values('house_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    return Response(list(types))


@api_view(['GET'])
@permission_classes([AllowAny])
def admin_pro_accounts(request):
    """Legacy endpoint - returns admin pro accounts count"""
    count = User.objects.filter(is_admin_pro=True).count()
    return Response({'count': count})
