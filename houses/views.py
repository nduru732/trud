from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.shortcuts import get_object_or_404
from django.contrib.auth import get_user_model
from django.db.models import Q, Count
from .models import House, HouseDeleteRequest, Message
from .serializers import (HouseSerializer, HouseCreateSerializer, 
                         HouseDeleteRequestSerializer, MessageSerializer, MessageCreateSerializer)
from analytics.models import SearchQuery

User = get_user_model()


@api_view(['GET'])
@permission_classes([AllowAny])
def list_houses(request):
    # Show listings that are active or approved (backward compat)
    houses = House.objects.filter(
        Q(status=House.STATUS_ACTIVE) | Q(status=House.STATUS_APPROVED) | Q(is_approved=True)
    ).distinct()
    
    # Filters
    owner_id = request.GET.get('owner_id')
    house_type = request.GET.get('house_type')
    location = request.GET.get('location')
    price_min = request.GET.get('price_min')
    price_max = request.GET.get('price_max')
    is_available = request.GET.get('is_available')
    
    if owner_id:
        try:
            houses = houses.filter(owner_id=int(owner_id))
        except ValueError:
            pass
    if house_type:
        houses = houses.filter(house_type=house_type)
    if location:
        houses = houses.filter(location__icontains=location)
    if price_min:
        houses = houses.filter(price__gte=price_min)
    if price_max:
        houses = houses.filter(price__lte=price_max)
    if is_available is not None:
        houses = houses.filter(is_available=is_available == 'true')
    
    # Track search
    if request.user.is_authenticated and (price_min or price_max or location or house_type):
        SearchQuery.objects.create(
            user=request.user,
            query=request.GET.get('q', ''),
            price_min=price_min,
            price_max=price_max,
            location=location or '',
            house_type=house_type or ''
        )
    
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_house(request, pk):
    house = get_object_or_404(House, pk=pk)
    if request.user.is_authenticated:
        from analytics.models import PropertyView
        PropertyView.objects.create(user=request.user, house=house)
    serializer = HouseSerializer(house, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_house(request):
    # Allow verified users to create houses, require admin approval if not verified
    if not request.user.is_verified:
        return Response(
            {'error': 'Only verified users can list houses. Please wait for admin verification.'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Handle FormData - extract images separately
    # Cannot use .copy() on QueryDict with files, so manually extract data
    data = {}
    for key in request.data:
        if key != 'images':  # Skip images, handle separately
            data[key] = request.data[key]
    images = request.FILES.getlist('images')
    
    # Ensure location field is set (use locality if location not provided)
    if 'location' not in data or not data.get('location'):
        if 'locality' in data and data.get('locality'):
            data['location'] = data['locality']
        else:
            return Response(
                {'error': 'Location is required. Please provide a location or locality.'},
                status=status.HTTP_400_BAD_REQUEST
            )
    
    # Ensure locality is set
    if 'locality' not in data or not data.get('locality'):
        if 'location' in data and data.get('location'):
            data['locality'] = data['location']
    
    serializer = HouseCreateSerializer(data=data)
    if serializer.is_valid():
        # New listings go to pending; admin approves to make active
        house = serializer.save(
            owner=request.user,
            is_approved=False,
            status=House.STATUS_PENDING,
        )
        
        # Auto-match contact user by phone number with priority logic
        if data.get('landlord_phone'):
            phone = data.get('landlord_phone').strip()
            # Normalize phone (remove spaces, dashes, etc.)
            normalized_phone = ''.join(filter(str.isdigit, phone))
            try:
                from users.models import User
                from django.db.models import Q
                # Try to find users with matching phone number
                users_with_phones = User.objects.filter(phone_number__isnull=False).exclude(phone_number='')
                matches = []
                for user in users_with_phones:
                    user_phone_normalized = ''.join(filter(str.isdigit, user.phone_number))
                    # Match exact or last 9 digits (common for mobile numbers)
                    if (user_phone_normalized == normalized_phone or 
                        user_phone_normalized.endswith(normalized_phone[-9:]) or 
                        normalized_phone.endswith(user_phone_normalized[-9:])):
                        matches.append(user)
                
                if matches:
                    # Priority: verified > organisation > most recent
                    # Sort: verified first, then organisation, then by updated_at
                    matches.sort(
                        key=lambda u: (
                            not u.is_verified,  # Verified first (False < True)
                            u.account_type != User.ACCOUNT_TYPE_ORGANISATION,  # Organisation first
                            -(u.updated_at.timestamp() if u.updated_at else 0)  # Most recent first
                        )
                    )
                    house.matched_contact_user = matches[0]
                    house.save(update_fields=['matched_contact_user'])
            except Exception as e:
                # Silently fail if matching fails - not critical
                pass
        
        if images:
            for idx, image in enumerate(images):
                from .models import HouseImage
                HouseImage.objects.create(house=house, image=image, order=idx)
        response_data = HouseSerializer(house, context={'request': request}).data
        response_data['requires_approval'] = True
        response_data['status'] = house.status
        return Response(response_data, status=status.HTTP_201_CREATED)
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def my_houses(request):
    houses = House.objects.filter(owner=request.user).annotate(
        views_count_value=Count('views'),
        inquiries_count_value=Count('contact_activities'),
    )
    serializer = HouseSerializer(houses, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['PUT', 'PATCH'])
@permission_classes([IsAuthenticated])
def update_house(request, pk):
    house = get_object_or_404(House, pk=pk)
    
    # Allow verified users to update houses they own
    if house.owner != request.user:
        return Response(
            {'error': 'You can only update houses you own'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    if not request.user.is_verified:
        return Response(
            {'error': 'Only verified users can update houses'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    serializer = HouseCreateSerializer(house, data=request.data, partial=True)
    if serializer.is_valid():
        serializer.save()
        return Response(
            HouseSerializer(house, context={'request': request}).data
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def like_house(request, pk):
    house = get_object_or_404(House, pk=pk)
    
    if request.user in house.likes.all():
        house.likes.remove(request.user)
        liked = False
    else:
        house.likes.add(request.user)
        liked = True
    
    return Response({
        'liked': liked,
        'likes_count': house.likes_count
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def request_delete_house(request, pk):
    house = get_object_or_404(House, pk=pk)
    
    # Check if user is owner or admin
    if house.owner != request.user and not request.user.is_admin_pro:
        return Response(
            {'error': 'You do not have permission to delete this house'},
            status=status.HTTP_403_FORBIDDEN
        )
    
    # Check if there's already a pending request
    existing_request = HouseDeleteRequest.objects.filter(
        house=house,
        status='pending'
    ).first()
    
    if existing_request:
        return Response(
            {'error': 'A delete request is already pending for this house'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    delete_request = HouseDeleteRequest.objects.create(
        house=house,
        requested_by=request.user,
        reason=request.data.get('reason', '')
    )
    
    serializer = HouseDeleteRequestSerializer(delete_request)
    return Response(serializer.data, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def send_message(request):
    serializer = MessageCreateSerializer(data=request.data)
    if serializer.is_valid():
        house = None
        recipient = None
        
        # If house_id is provided, always search for account by phone number stored in database
        if 'house_id' in serializer.validated_data and serializer.validated_data['house_id']:
            house = get_object_or_404(House, pk=serializer.validated_data['house_id'])
            
            # Always try to find recipient by phone number from house (stored in database)
            # Even if phone number is not displayed on frontend
            if house.landlord_phone:
                phone_number = house.landlord_phone.strip()
                
                # Try multiple normalization strategies to find the user
                search_patterns = [
                    phone_number,  # Original format
                    phone_number.replace(' ', '').replace('-', '').replace('+', ''),  # Remove all separators
                    phone_number.replace(' ', ''),  # Remove spaces only
                    phone_number.replace('-', ''),  # Remove dashes only
                    phone_number.replace('+', ''),  # Remove plus only
                ]
                
                # Also try with country code variations for Kenyan numbers
                if phone_number.startswith('0'):
                    # Convert 0XXXXXXXXX to +254XXXXXXXXX
                    search_patterns.append('+254' + phone_number[1:])
                    search_patterns.append('254' + phone_number[1:])
                elif phone_number.startswith('254'):
                    # Convert 254XXXXXXXXX to 0XXXXXXXXX
                    search_patterns.append('0' + phone_number[3:])
                    search_patterns.append('+254' + phone_number[3:])
                elif phone_number.startswith('+254'):
                    # Convert +254XXXXXXXXX to 0XXXXXXXXX and 254XXXXXXXXX
                    search_patterns.append('0' + phone_number[4:])
                    search_patterns.append('254' + phone_number[4:])
                
                # Remove duplicates while preserving order
                seen = set()
                unique_patterns = []
                for pattern in search_patterns:
                    if pattern and pattern not in seen:
                        seen.add(pattern)
                        unique_patterns.append(pattern)
                
                # Try each pattern to find the user
                recipient = None
                for pattern in unique_patterns:
                    try:
                        recipient = User.objects.get(phone_number=pattern)
                        break  # Found user, stop searching
                    except User.DoesNotExist:
                        continue
                    except User.MultipleObjectsReturned:
                        # If multiple users found, take the first one
                        recipient = User.objects.filter(phone_number=pattern).first()
                        break
                
                # If no user found with phone number, fall back to house owner
                if not recipient:
                    recipient = house.owner
            else:
                # If no landlord phone in database, use house owner
                recipient = house.owner
        elif 'phone_number' in serializer.validated_data:
            # Search by phone number directly
            phone_number = serializer.validated_data['phone_number'].strip()
            
            # Try multiple normalization strategies
            search_patterns = [
                phone_number,
                phone_number.replace(' ', '').replace('-', '').replace('+', ''),
                phone_number.replace(' ', ''),
                phone_number.replace('-', ''),
                phone_number.replace('+', ''),
            ]
            
            # Try Kenyan number variations
            if phone_number.startswith('0'):
                search_patterns.append('+254' + phone_number[1:])
                search_patterns.append('254' + phone_number[1:])
            elif phone_number.startswith('254'):
                search_patterns.append('0' + phone_number[3:])
                search_patterns.append('+254' + phone_number[3:])
            elif phone_number.startswith('+254'):
                search_patterns.append('0' + phone_number[4:])
                search_patterns.append('254' + phone_number[4:])
            
            # Remove duplicates
            seen = set()
            unique_patterns = []
            for pattern in search_patterns:
                if pattern and pattern not in seen:
                    seen.add(pattern)
                    unique_patterns.append(pattern)
            
            # Try each pattern
            recipient = None
            for pattern in unique_patterns:
                try:
                    recipient = User.objects.get(phone_number=pattern)
                    break
                except User.DoesNotExist:
                    continue
                except User.MultipleObjectsReturned:
                    recipient = User.objects.filter(phone_number=pattern).first()
                    break
            
            if not recipient:
                return Response(
                    {'error': 'No user found with this phone number. Please ask them to sign up.'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            # If no house_id or phone_number, use recipient_id
            if 'recipient_id' not in serializer.validated_data:
                return Response(
                    {'error': 'Either house_id, phone_number, or recipient_id is required'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            recipient = get_object_or_404(User, pk=serializer.validated_data['recipient_id'])
        
        message = Message.objects.create(
            sender=request.user,
            recipient=recipient,
            house=house,
            content=serializer.validated_data['content']
        )
        
        return Response(
            MessageSerializer(message).data,
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def get_messages(request):
    sent = Message.objects.filter(sender=request.user)
    received = Message.objects.filter(recipient=request.user)
    with_user_id = request.GET.get('with_user')
    if with_user_id:
        try:
            other_id = int(with_user_id)
            sent = sent.filter(recipient_id=other_id)
            received = received.filter(sender_id=other_id)
        except ValueError:
            pass
    messages = (sent | received).distinct().order_by('created_at')
    serializer = MessageSerializer(messages, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def list_conversations(request):
    """List conversations: other user + last message + unread count."""
    from users.serializers import UserSerializer
    sent = Message.objects.filter(sender=request.user).values_list('recipient_id', flat=True)
    received = Message.objects.filter(recipient=request.user).values_list('sender_id', flat=True)
    other_ids = list(set(sent) | set(received))
    conversations = []
    for other_id in other_ids:
        other = User.objects.filter(id=other_id).first()
        if not other:
            continue
        last_msg = Message.objects.filter(
            Q(sender=request.user, recipient=other) | Q(sender=other, recipient=request.user)
        ).order_by('-created_at').first()
        unread = Message.objects.filter(sender=other, recipient=request.user, is_read=False).count()
        conversations.append({
            'other_user': UserSerializer(other).data,
            'last_message': {
                'id': last_msg.id,
                'content': last_msg.content,
                'is_read': last_msg.is_read,
                'created_at': last_msg.created_at.isoformat(),
                'sender_id': last_msg.sender_id,
            } if last_msg else None,
            'unread_count': unread,
        })
    conversations.sort(key=lambda c: (c['last_message'] or {}).get('created_at') or '', reverse=True)
    return Response(conversations)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def messages_unread_count(request):
    count = Message.objects.filter(recipient=request.user, is_read=False).count()
    return Response({'unread_count': count})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def mark_messages_read(request):
    """Mark messages as read for a conversation with a specific user"""
    recipient_id = request.data.get('recipient_id')
    
    if not recipient_id:
        return Response(
            {'error': 'recipient_id is required'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        recipient = User.objects.get(id=recipient_id)
    except User.DoesNotExist:
        return Response(
            {'error': 'Recipient not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    
    # Mark all unread messages from this recipient to current user as read
    updated_count = Message.objects.filter(
        sender=recipient,
        recipient=request.user,
        is_read=False
    ).update(is_read=True)
    
    return Response({
        'success': True,
        'updated_count': updated_count
    })
