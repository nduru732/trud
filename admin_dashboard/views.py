from django.shortcuts import render, get_object_or_404
from django.contrib.admin.views.decorators import staff_member_required
from django.http import JsonResponse, HttpResponse
from django.utils import timezone
from django.db.models import Count, Q, Sum, Avg, Max, Min
from django.db.models.functions import TruncDate, TruncHour, TruncDay, TruncWeek, TruncMonth, TruncYear
from django.core.paginator import Paginator
from django.utils.dateparse import parse_datetime
from datetime import timedelta, datetime
import json
import csv

from users.models import User
from houses.models import House, HouseImage, HouseDeleteRequest
from analytics.models import Activity, SiteSettings, SiteVisit, PropertyView, ContactActivity, SearchQuery
from memes.models import Meme
from messaging.models import Message as InboxMessage
from .models import AuditLog, AdminNotification


@staff_member_required
def dashboard_home(request):
    """Main dashboard overview page"""
    from datetime import datetime
    import pytz
    
    timeframe = request.GET.get('timeframe', '1w')
    current_time = datetime.now(pytz.UTC)
    hour = current_time.hour
    
    if hour < 12:
        greeting = "morning"
    elif hour < 17:
        greeting = "afternoon"
    else:
        greeting = "evening"
    
    # Get pending counts for notifications
    pending_listings = House.objects.filter(status='pending').count()
    unread_notifications = AdminNotification.objects.filter(target_user=request.user, is_read=False).count()
    
    # Get key metrics
    total_users = User.objects.count()
    total_listings = House.objects.count()
    active_listings = House.objects.filter(status='active').count()
    total_memes = Meme.objects.count()
    
    # Get recent activities
    recent_activities = Activity.objects.order_by('-timestamp')[:10]
    
    context = {
        'user': request.user,
        'timeframe': timeframe,
        'timeframe_options': get_timeframe_options(),
        'greeting': greeting,
        'current_date': current_time.strftime('%B %d, %Y'),
        'pending_listings': pending_listings,
        'unread_notifications': unread_notifications,
        'total_users': total_users,
        'total_listings': total_listings,
        'active_listings': active_listings,
        'total_memes': total_memes,
        'recent_activities': recent_activities,
    }
    return render(request, 'admin_dashboard/home.html', context)


@staff_member_required
def get_dashboard_metrics(request):
    """API endpoint for dashboard metrics"""
    timeframe = request.GET.get('timeframe', '1w')
    
    start_date, end_date = parse_timeframe(timeframe)
    
    metrics = {
        'total_users': get_total_users(start_date, end_date),
        'active_listings': get_active_listings(start_date, end_date),
        'pending_approvals': get_pending_approvals(),
        'total_memes': get_total_memes(start_date, end_date),
        'user_growth': get_user_growth_data(start_date, end_date, timeframe),
        'listing_activity': get_listing_activity_data(start_date, end_date, timeframe),
        'engagement_over_time': get_engagement_data(start_date, end_date, timeframe),
    }
    
    return JsonResponse(metrics)


@staff_member_required
def users_management(request):
    """User management page"""
    timeframe = request.GET.get('timeframe', '1w')
    search_query = request.GET.get('search', '')
    account_type = request.GET.get('account_type', '')
    verification_status = request.GET.get('verification_status', '')
    
    users = User.objects.all()
    
    # Apply filters
    if search_query:
        users = users.filter(
            Q(email__icontains=search_query) |
            Q(name__icontains=search_query)
        )
    
    if account_type:
        users = users.filter(account_type=account_type)
    
    if verification_status == 'verified':
        users = users.filter(is_verified=True)
    elif verification_status == 'unverified':
        users = users.filter(is_verified=False)
    
    # Pagination
    paginator = Paginator(users.order_by('-created_at'), 25)
    page = request.GET.get('page', 1)
    users_page = paginator.get_page(page)
    
    # Statistics
    start_date, end_date = parse_timeframe(timeframe)
    total_users = User.objects.count()
    verified_users = User.objects.filter(is_verified=True).count()
    new_users = User.objects.filter(created_at__gte=start_date, created_at__lte=end_date).count()
    
    context = {
        'users': users_page,
        'timeframe': timeframe,
        'search_query': search_query,
        'account_type': account_type,
        'verification_status': verification_status,
        'total_users': total_users,
        'verified_users': verified_users,
        'new_users': new_users,
        'pending_verification': User.objects.filter(is_verified=False).count(),
    }
    return render(request, 'admin_dashboard/users.html', context)


@staff_member_required
def user_detail(request, user_id):
    """User detail page"""
    user = get_object_or_404(User, id=user_id)
    
    # Get user statistics
    user_listings = House.objects.filter(owner=user)
    user_activities = Activity.objects.filter(user=user).order_by('-timestamp')[:50]
    
    context = {
        'user': user,
        'listings': user_listings,
        'activities': user_activities,
        'listings_count': user_listings.count(),
        'active_listings': user_listings.filter(status='active').count(),
    }
    return render(request, 'admin_dashboard/user_detail.html', context)


@staff_member_required
def listings_management(request):
    """Listing management page"""
    timeframe = request.GET.get('timeframe', '1w')
    search_query = request.GET.get('search', '')
    status_filter = request.GET.get('status', '')
    listing_type_filter = request.GET.get('listing_type', '')
    owner_filter = request.GET.get('owner', '')
    
    listings = House.objects.all().select_related('owner').prefetch_related('images')
    
    # Apply filters
    if search_query:
        listings = listings.filter(
            Q(title__icontains=search_query) |
            Q(description__icontains=search_query)
        )
    
    if status_filter:
        listings = listings.filter(status=status_filter)
    
    if listing_type_filter:
        listings = listings.filter(listing_type=listing_type_filter)
    
    if owner_filter:
        listings = listings.filter(owner_id=owner_filter)
    
    # Pagination
    paginator = Paginator(listings.order_by('-created_at'), 25)
    page = request.GET.get('page', 1)
    listings_page = paginator.get_page(page)
    
    # Statistics
    start_date, end_date = parse_timeframe(timeframe)
    total_listings = House.objects.count()
    active_listings = House.objects.filter(status='active').count()
    pending_listings = House.objects.filter(status='pending').count()
    new_listings = House.objects.filter(created_at__gte=start_date, created_at__lte=end_date).count()
    
    context = {
        'listings': listings_page,
        'timeframe': timeframe,
        'search_query': search_query,
        'status_filter': status_filter,
        'listing_type_filter': listing_type_filter,
        'owner_filter': owner_filter,
        'total_listings': total_listings,
        'active_listings': active_listings,
        'pending_listings': pending_listings,
        'new_listings': new_listings,
    }
    return render(request, 'admin_dashboard/listings.html', context)


@staff_member_required
def listing_detail(request, listing_id):
    """Listing detail page"""
    listing = get_object_or_404(House, id=listing_id)
    
    # Get similar listings
    similar = House.objects.filter(
        house_type=listing.house_type,
        listing_type=listing.listing_type
    ).exclude(id=listing.id)[:4]
    
    context = {
        'listing': listing,
        'similar': similar,
    }
    return render(request, 'admin_dashboard/listing_detail.html', context)


@staff_member_required
def analytics_page(request):
    """Comprehensive analytics page"""
    timeframe = request.GET.get('timeframe', '1w')
    start_date, end_date = parse_timeframe(timeframe)
    
    # User analytics
    user_stats = {
        'total': User.objects.count(),
        'verified': User.objects.filter(is_verified=True).count(),
        'new': User.objects.filter(created_at__gte=start_date, created_at__lte=end_date).count(),
        'personal': User.objects.filter(account_type='personal').count(),
        'organisation': User.objects.filter(account_type='organisation').count(),
    }
    
    # Listing analytics
    listing_stats = {
        'total': House.objects.count(),
        'active': House.objects.filter(status='active').count(),
        'pending': House.objects.filter(status='pending').count(),
        'rent': House.objects.filter(listing_type='rent').count(),
        'sale': House.objects.filter(listing_type='sale').count(),
    }
    
    # Engagement analytics
    engagement_stats = {
        'total_views': Activity.objects.filter(activity_type='listing_view', timestamp__gte=start_date).count(),
        'total_likes': Activity.objects.filter(activity_type='listing_like', timestamp__gte=start_date).count(),
        'total_messages': Activity.objects.filter(activity_type='message_sent', timestamp__gte=start_date).count(),
    }
    
    context = {
        'timeframe': timeframe,
        'user_stats': user_stats,
        'listing_stats': listing_stats,
        'engagement_stats': engagement_stats,
    }
    return render(request, 'admin_dashboard/analytics.html', context)


@staff_member_required
def approval_queue(request):
    """Unified approval queue"""
    pending_listings = House.objects.filter(status='pending').order_by('created_at')
    
    context = {
        'pending_listings': pending_listings,
    }
    return render(request, 'admin_dashboard/approval_queue.html', context)


@staff_member_required
def approve_listing(request, listing_id):
    """Approve a listing"""
    listing = get_object_or_404(House, id=listing_id)
    listing.status = 'active'
    listing.save()
    
    # Log action
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='approve',
        target_type='House',
        target_id=listing.id,
        description=f'Approved listing: {listing.title}',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    
    return JsonResponse({'success': True, 'message': 'Listing approved successfully'})


@staff_member_required
def reject_listing(request, listing_id):
    """Reject a listing"""
    listing = get_object_or_404(House, id=listing_id)
    reason = request.POST.get('reason', 'No reason provided')
    
    listing.status = 'rejected'
    listing.rejection_reason = reason
    listing.save()
    
    # Log action
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='reject',
        target_type='House',
        target_id=listing.id,
        description=f'Rejected listing: {listing.title}. Reason: {reason}',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    
    return JsonResponse({'success': True, 'message': 'Listing rejected'})


@staff_member_required
def verify_user(request, user_id):
    """Verify a user"""
    user = get_object_or_404(User, id=user_id)
    user.is_verified = True
    user.save()
    
    # Log action
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='verify',
        target_type='User',
        target_id=user.id,
        description=f'Verified user: {user.email}',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    
    return JsonResponse({'success': True, 'message': 'User verified'})


@staff_member_required
def unverify_user(request, user_id):
    """Unverify a user"""
    user = get_object_or_404(User, id=user_id)
    user.is_verified = False
    user.save()
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='update',
        target_type='User',
        target_id=user.id,
        description=f'Unverified user: {user.email}',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    return JsonResponse({'success': True, 'message': 'User unverified'})


@staff_member_required
def bulk_action_users(request):
    """Bulk verify or unverify users"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    try:
        data = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        data = request.POST
    ids = data.get('ids', []) or request.POST.getlist('ids')
    action = data.get('action', request.POST.get('action', ''))
    if not ids or action not in ('verify', 'unverify'):
        return JsonResponse({'error': 'Invalid ids or action'}, status=400)
    users = User.objects.filter(id__in=ids)
    count = 0
    for user in users:
        if action == 'verify' and not user.is_verified:
            user.is_verified = True
            user.save()
            count += 1
        elif action == 'unverify' and user.is_verified:
            user.is_verified = False
            user.save()
            count += 1
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='verify' if action == 'verify' else 'update',
        target_type='User',
        target_id=0,
        description=f'Bulk {action}: {count} users',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    return JsonResponse({'success': True, 'count': count})


@staff_member_required
def bulk_action_listings(request):
    """Bulk approve or reject listings"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    try:
        data = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        data = request.POST
    ids = data.get('ids', []) or request.POST.getlist('ids')
    action = data.get('action', request.POST.get('action', ''))
    reason = data.get('reason', request.POST.get('reason', ''))
    if not ids or action not in ('approve', 'reject'):
        return JsonResponse({'error': 'Invalid ids or action'}, status=400)
    listings = House.objects.filter(id__in=ids)
    count = 0
    for listing in listings:
        if action == 'approve':
            listing.status = 'active'
            listing.rejection_reason = ''
            listing.save()
            count += 1
        elif action == 'reject':
            listing.status = 'rejected'
            listing.rejection_reason = reason or 'No reason provided'
            listing.save()
            count += 1
    AuditLog.objects.create(
        admin_user=request.user,
        action_type=action,
        target_type='House',
        target_id=0,
        description=f'Bulk {action}: {count} listings',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    return JsonResponse({'success': True, 'count': count})


@staff_member_required
def bulk_action_memes(request):
    """Bulk delete memes"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    try:
        data = json.loads(request.body) if request.body else {}
    except json.JSONDecodeError:
        data = request.POST
    ids = data.get('ids', []) or request.POST.getlist('ids')
    if not ids:
        return JsonResponse({'error': 'Invalid ids'}, status=400)
    count, _ = Meme.objects.filter(id__in=ids).delete()
    AuditLog.objects.create(
        admin_user=request.user,
        action_type='delete',
        target_type='Meme',
        target_id=0,
        description=f'Bulk delete: {count} memes',
        ip_address=get_client_ip(request),
        user_agent=request.META.get('HTTP_USER_AGENT', ''),
        status='success'
    )
    return JsonResponse({'success': True, 'count': count})


@staff_member_required
def audit_logs(request):
    """View audit logs"""
    logs = AuditLog.objects.all().select_related('admin_user').order_by('-timestamp')
    
    # Filters
    action_type = request.GET.get('action_type', '')
    admin_user = request.GET.get('admin_user', '')
    if action_type:
        logs = logs.filter(action_type=action_type)
    if admin_user:
        logs = logs.filter(admin_user_id=admin_user)
    
    # Pagination
    paginator = Paginator(logs, 50)
    page = request.GET.get('page', 1)
    logs_page = paginator.get_page(page)
    
    admin_users = User.objects.filter(admin_actions__isnull=False).distinct().order_by('email')
    try:
        admin_user_id = int(admin_user) if admin_user else None
    except (ValueError, TypeError):
        admin_user_id = None
    context = {
        'logs': logs_page,
        'action_type': action_type,
        'admin_user': admin_user,
        'admin_user_id': admin_user_id,
        'admin_users': admin_users,
    }
    return render(request, 'admin_dashboard/audit_logs.html', context)


@staff_member_required
def memes_management(request):
    """Manage all memes"""
    memes = Meme.objects.all().select_related('user').order_by('-created_at')
    
    # Filters
    search = request.GET.get('search', '')
    meme_type = request.GET.get('meme_type', '')
    status = request.GET.get('status', '')
    
    if search:
        memes = memes.filter(
            Q(title__icontains=search) |
            Q(content__icontains=search) |
            Q(user__email__icontains=search)
        )
    
    if meme_type:
        memes = memes.filter(meme_type=meme_type)
    
    # Pagination
    paginator = Paginator(memes, 25)
    page = request.GET.get('page', 1)
    memes_page = paginator.get_page(page)
    
    # Stats
    total_memes = Meme.objects.count()
    image_memes = Meme.objects.filter(meme_type='image').count()
    text_memes = Meme.objects.filter(meme_type='text').count()
    
    context = {
        'memes': memes_page,
        'search': search,
        'meme_type': meme_type,
        'total_memes': total_memes,
        'image_memes': image_memes,
        'text_memes': text_memes,
    }
    return render(request, 'admin_dashboard/memes.html', context)


@staff_member_required
def meme_detail(request, meme_id):
    """View individual meme details"""
    meme = get_object_or_404(Meme, id=meme_id)
    
    context = {
        'meme': meme,
    }
    return render(request, 'admin_dashboard/meme_detail.html', context)


@staff_member_required
def delete_meme(request, meme_id):
    """Delete a meme"""
    if request.method == 'POST':
        meme = get_object_or_404(Meme, id=meme_id)
        meme.delete()
        return JsonResponse({'success': True})
    return JsonResponse({'error': 'Invalid method'}, status=400)


@staff_member_required
def settings_page(request):
    """Platform settings page"""
    site_settings = SiteSettings.get_settings()
    
    if request.method == 'POST':
        site_settings.site_name = request.POST.get('site_name', site_settings.site_name)
        site_settings.phone_visibility_global = request.POST.get('phone_visibility_global', site_settings.phone_visibility_global)
        site_settings.delete_account_days = int(request.POST.get('delete_account_days', site_settings.delete_account_days))
        if 'site_logo' in request.FILES:
            site_settings.site_logo = request.FILES['site_logo']
        site_settings.save()
        return JsonResponse({'success': True})
    
    context = {
        'site_settings': site_settings,
    }
    return render(request, 'admin_dashboard/settings.html', context)


@staff_member_required
def export_csv(request, model_type):
    """Export list data as CSV"""
    model_type = model_type.lower()
    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="househunt-{model_type}-{timezone.now().strftime("%Y%m%d")}.csv"'
    writer = csv.writer(response)
    
    if model_type == 'users':
        writer.writerow(['ID', 'Name', 'Email', 'Account Type', 'Verified', 'Active', 'Created', 'Listings Count'])
        for u in User.objects.all().order_by('-created_at'):
            writer.writerow([u.id, u.name or '', u.email, u.account_type, u.is_verified, u.is_active, u.created_at.strftime('%Y-%m-%d'), u.houses.count()])
    elif model_type == 'listings':
        writer.writerow(['ID', 'Title', 'Owner', 'Price', 'Type', 'Status', 'Beds', 'Baths', 'Area', 'Location', 'Created'])
        for h in House.objects.select_related('owner').order_by('-created_at'):
            writer.writerow([h.id, h.title, h.owner.email if h.owner else '', h.price, h.listing_type, h.status, h.bedrooms, h.bathrooms, h.area or '', h.city or h.locality or '', h.created_at.strftime('%Y-%m-%d')])
    elif model_type == 'memes':
        writer.writerow(['ID', 'Title', 'Content', 'Type', 'User', 'Likes', 'Created'])
        for m in Meme.objects.select_related('user').order_by('-created_at'):
            writer.writerow([m.id, m.title or '', (m.content or '')[:200], m.meme_type, m.user.email if m.user else '', m.likes.count(), m.created_at.strftime('%Y-%m-%d')])
    elif model_type == 'audit':
        writer.writerow(['Timestamp', 'Admin', 'Action', 'Target', 'Description', 'IP', 'Status'])
        for log in AuditLog.objects.select_related('admin_user').order_by('-timestamp')[:5000]:
            writer.writerow([log.timestamp.strftime('%Y-%m-%d %H:%M'), log.admin_user.email if log.admin_user else '', log.action_type, f'{log.target_type}#{log.target_id}', log.description[:200], log.ip_address or '', log.status])
    else:
        return HttpResponse('Invalid export type', status=400)
    return response


@staff_member_required
def delete_requests_view(request):
    """Manage house delete requests"""
    requests_qs = HouseDeleteRequest.objects.select_related('house', 'requested_by', 'processed_by').order_by('-created_at')
    status_filter = request.GET.get('status', '')
    if status_filter:
        requests_qs = requests_qs.filter(status=status_filter)
    paginator = Paginator(requests_qs, 25)
    page = request.GET.get('page', 1)
    requests_page = paginator.get_page(page)
    context = {'delete_requests': requests_page, 'status_filter': status_filter}
    return render(request, 'admin_dashboard/delete_requests.html', context)


@staff_member_required
def process_delete_request(request, request_id):
    """Approve or reject a delete request"""
    if request.method != 'POST':
        return JsonResponse({'error': 'Method not allowed'}, status=405)
    dr = get_object_or_404(HouseDeleteRequest, id=request_id)
    action = request.POST.get('action', '').lower()
    if action == 'approve':
        house_id = dr.house_id
        dr.status = 'approved'
        dr.processed_at = timezone.now()
        dr.processed_by = request.user
        dr.save()
        AuditLog.objects.create(admin_user=request.user, action_type='delete', target_type='House', target_id=house_id, description=f'Approved delete request for house #{house_id}', ip_address=get_client_ip(request), user_agent=request.META.get('HTTP_USER_AGENT', ''), status='success')
        House.objects.filter(id=house_id).delete()
        return JsonResponse({'success': True, 'message': 'House deleted'})
    elif action == 'reject':
        dr.status = 'rejected'
        dr.processed_at = timezone.now()
        dr.processed_by = request.user
        dr.save()
        AuditLog.objects.create(admin_user=request.user, action_type='reject', target_type='HouseDeleteRequest', target_id=dr.id, description=f'Rejected delete request for house #{dr.house_id}', ip_address=get_client_ip(request), user_agent=request.META.get('HTTP_USER_AGENT', ''), status='success')
        return JsonResponse({'success': True, 'message': 'Request rejected'})
    return JsonResponse({'error': 'Invalid action'}, status=400)


@staff_member_required
def inbox_messages_view(request):
    """View inbox messages (messaging app)"""
    messages = InboxMessage.objects.select_related('sender', 'recipient').filter(parent_message__isnull=True).order_by('-timestamp')
    search = request.GET.get('search', '')
    if search:
        messages = messages.filter(Q(subject__icontains=search) | Q(body__icontains=search) | Q(sender__email__icontains=search) | Q(recipient__email__icontains=search))
    paginator = Paginator(messages, 25)
    page = request.GET.get('page', 1)
    messages_page = paginator.get_page(page)
    context = {'messages': messages_page, 'search': search}
    return render(request, 'admin_dashboard/inbox_messages.html', context)


@staff_member_required
def site_visits_view(request):
    """View site visits"""
    visits = SiteVisit.objects.select_related('user').order_by('-timestamp')
    path_filter = request.GET.get('path', '')
    if path_filter:
        visits = visits.filter(path__icontains=path_filter)
    paginator = Paginator(visits, 50)
    page = request.GET.get('page', 1)
    visits_page = paginator.get_page(page)
    context = {'visits': visits_page, 'path_filter': path_filter}
    return render(request, 'admin_dashboard/site_visits.html', context)


@staff_member_required
def search_queries_view(request):
    """View search queries"""
    queries = SearchQuery.objects.select_related('user').order_by('-timestamp')
    search = request.GET.get('search', '')
    if search:
        queries = queries.filter(Q(query__icontains=search) | Q(location__icontains=search))
    paginator = Paginator(queries, 50)
    page = request.GET.get('page', 1)
    queries_page = paginator.get_page(page)
    context = {'queries': queries_page, 'search': search}
    return render(request, 'admin_dashboard/search_queries.html', context)


def get_client_ip(request):
    """Get client IP address - returns None for invalid values"""
    x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if x_forwarded_for:
        ip = x_forwarded_for.split(',')[0].strip()
    else:
        ip = request.META.get('REMOTE_ADDR', '')
    if not ip or ip in ('unknown', 'localhost'):
        return None
    try:
        from ipaddress import ip_address
        ip_address(ip)
        return ip
    except ValueError:
        return None


def parse_timeframe(timeframe):
    """Parse timeframe string into start and end dates"""
    end_date = timezone.now()
    
    if timeframe.endswith('h'):
        hours = int(timeframe[:-1])
        start_date = end_date - timedelta(hours=hours)
    elif timeframe.endswith('d'):
        days = int(timeframe[:-1])
        start_date = end_date - timedelta(days=days)
    elif timeframe.endswith('w'):
        weeks = int(timeframe[:-1])
        start_date = end_date - timedelta(weeks=weeks)
    elif timeframe.endswith('m'):
        months = int(timeframe[:-1])
        start_date = end_date - timedelta(days=months * 30)
    elif timeframe.endswith('y'):
        years = int(timeframe[:-1])
        start_date = end_date - timedelta(days=years * 365)
    else:
        # Default to 7 days
        start_date = end_date - timedelta(days=7)
    
    return start_date, end_date


def get_timeframe_options():
    """Return all available timeframe options organized by group"""
    return {
        'hourly': [
            {'value': '1h', 'label': 'Last 1 Hour'},
            {'value': '2h', 'label': 'Last 2 Hours'},
            {'value': '3h', 'label': 'Last 3 Hours'},
            {'value': '6h', 'label': 'Last 6 Hours'},
            {'value': '12h', 'label': 'Last 12 Hours'},
        ],
        'daily': [
            {'value': '1d', 'label': 'Last 24 Hours'},
            {'value': '3d', 'label': 'Last 3 Days'},
            {'value': '4d', 'label': 'Last 4 Days'},
        ],
        'weekly': [
            {'value': '1w', 'label': 'Last Week'},
            {'value': '2w', 'label': 'Last 2 Weeks'},
            {'value': '3w', 'label': 'Last 3 Weeks'},
        ],
        'monthly': [
            {'value': '1m', 'label': 'Last Month'},
            {'value': '2m', 'label': 'Last 2 Months'},
            {'value': '3m', 'label': 'Last 3 Months'},
            {'value': '4m', 'label': 'Last 4 Months'},
            {'value': '6m', 'label': 'Last 6 Months'},
            {'value': '9m', 'label': 'Last 9 Months'},
        ],
        'yearly': [
            {'value': '1y', 'label': 'Last Year'},
            {'value': '2y', 'label': 'Last 2 Years'},
            {'value': '3y', 'label': 'Last 3 Years'},
            {'value': '4y', 'label': 'Last 4 Years'},
            {'value': '5y', 'label': 'Last 5 Years'},
        ],
    }


def get_total_users(start_date, end_date):
    """Get total users count"""
    total = User.objects.count()
    in_period = User.objects.filter(created_at__gte=start_date, created_at__lte=end_date).count()
    previous_start = start_date - (end_date - start_date)
    previous_period = User.objects.filter(
        created_at__gte=previous_start,
        created_at__lt=start_date
    ).count()
    
    change_percent = 0
    if previous_period > 0:
        change_percent = ((in_period - previous_period) / previous_period) * 100
    
    return {
        'total': total,
        'in_period': in_period,
        'change_percent': round(change_percent, 1),
    }


def get_active_listings(start_date, end_date):
    """Get active listings count"""
    active = House.objects.filter(status='active').count()
    created_in_period = House.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    ).count()
    
    rent_count = House.objects.filter(status='active', listing_type='rent').count()
    sale_count = House.objects.filter(status='active', listing_type='sale').count()
    
    return {
        'total': active,
        'created_in_period': created_in_period,
        'rent': rent_count,
        'sale': sale_count,
    }


def get_pending_approvals():
    """Get count of pending approvals"""
    pending_listings = House.objects.filter(status='pending').count()
    return {
        'listings': pending_listings,
        'total': pending_listings,
    }


def get_total_memes(start_date, end_date):
    """Get total memes count"""
    total = Meme.objects.count()
    in_period = Meme.objects.filter(created_at__gte=start_date, created_at__lte=end_date).count()
    return {
        'total': total,
        'in_period': in_period,
    }


def get_user_growth_data(start_date, end_date, timeframe):
    """Get user growth chart data"""
    # Determine appropriate truncation based on timeframe
    if timeframe.endswith('h'):
        trunc_func = TruncHour
    elif timeframe.endswith('d') and int(timeframe[:-1]) <= 7:
        trunc_func = TruncDay
    elif timeframe.endswith('w') or (timeframe.endswith('d') and int(timeframe[:-1]) > 7):
        trunc_func = TruncWeek
    elif timeframe.endswith('m'):
        trunc_func = TruncMonth
    else:
        trunc_func = TruncMonth
    
    users = User.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    ).annotate(
        period=trunc_func('created_at')
    ).values('period').annotate(
        count=Count('id')
    ).order_by('period')
    
    labels = []
    data = []
    
    for item in users:
        period = item['period']
        if isinstance(period, datetime):
            if trunc_func == TruncHour:
                labels.append(period.strftime('%Y-%m-%d %H:00'))
            elif trunc_func == TruncDay:
                labels.append(period.strftime('%Y-%m-%d'))
            elif trunc_func == TruncWeek:
                labels.append(period.strftime('%Y-%m-%d'))
            elif trunc_func == TruncMonth:
                labels.append(period.strftime('%Y-%m'))
        else:
            labels.append(str(period))
        data.append(item['count'])
    
    return {
        'labels': labels,
        'data': data,
    }


def get_listing_activity_data(start_date, end_date, timeframe):
    """Get listing activity chart data"""
    trunc_func = TruncDay if timeframe.endswith('d') else TruncMonth
    
    created = House.objects.filter(
        created_at__gte=start_date,
        created_at__lte=end_date
    ).annotate(
        period=trunc_func('created_at')
    ).values('period').annotate(
        count=Count('id')
    ).order_by('period')

    approved = House.objects.filter(
        status='active',
        created_at__gte=start_date,
        created_at__lte=end_date
    ).annotate(
        period=trunc_func('created_at')
    ).values('period').annotate(
        count=Count('id')
    ).order_by('period')
    
    labels = []
    created_data = []
    approved_data = []
    
    # Combine periods
    all_periods = set()
    created_dict = {item['period']: item['count'] for item in created}
    approved_dict = {item['period']: item['count'] for item in approved}
    all_periods.update(created_dict.keys())
    all_periods.update(approved_dict.keys())
    
    for period in sorted(all_periods):
        if isinstance(period, datetime):
            if trunc_func == TruncDay:
                labels.append(period.strftime('%Y-%m-%d'))
            else:
                labels.append(period.strftime('%Y-%m'))
        else:
            labels.append(str(period))
        created_data.append(created_dict.get(period, 0))
        approved_data.append(approved_dict.get(period, 0))
    
    return {
        'labels': labels,
        'created': created_data,
        'approved': approved_data,
    }


def get_engagement_data(start_date, end_date, timeframe):
    """Get engagement metrics over time"""
    trunc_func = TruncDay if timeframe.endswith('d') else TruncMonth
    
    activities = Activity.objects.filter(
        timestamp__gte=start_date,
        timestamp__lte=end_date
    ).annotate(
        period=trunc_func('timestamp')
    ).values('period', 'activity_type').annotate(
        count=Count('id')
    ).order_by('period')
    
    # Group by activity type
    views = []
    likes = []
    messages = []
    labels = []
    
    periods_data = {}
    for item in activities:
        period = item['period']
        if period not in periods_data:
            periods_data[period] = {}
        periods_data[period][item['activity_type']] = item['count']
    
    for period in sorted(periods_data.keys()):
        if isinstance(period, datetime):
            if trunc_func == TruncDay:
                labels.append(period.strftime('%Y-%m-%d'))
            else:
                labels.append(period.strftime('%Y-%m'))
        else:
            labels.append(str(period))
        
        period_data = periods_data[period]
        views.append(period_data.get('listing_view', 0))
        likes.append(period_data.get('listing_like', 0))
        messages.append(period_data.get('message_sent', 0))
    
    return {
        'labels': labels,
        'views': views,
        'likes': likes,
        'messages': messages,
    }


@staff_member_required
def export_dashboard_pdf(request):
    """Export dashboard as PDF"""
    try:
        from .pdf_export import generate_pdf_report
    except ImportError:
        return JsonResponse({'error': 'PDF generation requires reportlab. Install with: pip install reportlab'}, status=500)
    
    timeframe = request.GET.get('timeframe', '1w')
    
    # Get metrics data
    start_date, end_date = parse_timeframe(timeframe)
    metrics = {
        'total_users': get_total_users(start_date, end_date),
        'active_listings': get_active_listings(start_date, end_date),
        'pending_approvals': get_pending_approvals(),
        'total_memes': get_total_memes(start_date, end_date),
    }
    
    report_data = {
        'timeframe': timeframe,
        'metrics': metrics,
        'user_growth': get_user_growth_data(start_date, end_date, timeframe),
        'listing_activity': get_listing_activity_data(start_date, end_date, timeframe),
        'engagement': get_engagement_data(start_date, end_date, timeframe),
    }
    
    pdf_content = generate_pdf_report(report_data, f"Dashboard Report - {timeframe}")
    
    from django.http import HttpResponse
    from datetime import datetime
    response = HttpResponse(pdf_content, content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="dashboard_report_{timeframe}_{datetime.now().strftime("%Y%m%d")}.pdf"'
    return response
