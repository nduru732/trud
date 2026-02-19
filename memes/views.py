from rest_framework import status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from .models import Meme
from .serializers import MemeSerializer, MemeCreateSerializer


@api_view(['GET'])
@permission_classes([AllowAny])
def get_memes(request):
    memes = Meme.objects.all()
    serializer = MemeSerializer(memes, many=True, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_meme(request):
    serializer = MemeCreateSerializer(data=request.data)
    if serializer.is_valid():
        meme = serializer.save(user=request.user)
        return Response(
            MemeSerializer(meme, context={'request': request}).data,
            status=status.HTTP_201_CREATED
        )
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['GET'])
@permission_classes([AllowAny])
def get_meme(request, pk):
    try:
        meme = Meme.objects.get(pk=pk)
    except Meme.DoesNotExist:
        return Response({'error': 'Meme not found'}, status=status.HTTP_404_NOT_FOUND)
    serializer = MemeSerializer(meme, context={'request': request})
    return Response(serializer.data)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def like_meme(request, pk):
    try:
        meme = Meme.objects.get(pk=pk)
    except Meme.DoesNotExist:
        return Response({'error': 'Meme not found'}, status=status.HTTP_404_NOT_FOUND)
    
    if request.user in meme.likes.all():
        meme.likes.remove(request.user)
        return Response({'liked': False, 'like_count': meme.like_count})
    else:
        meme.likes.add(request.user)
        return Response({'liked': True, 'like_count': meme.like_count})
