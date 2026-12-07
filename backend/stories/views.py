import ipaddress
import logging

from django.conf import settings as django_settings
from django.db.models import Prefetch
from django.utils import timezone
from rest_framework import mixins, status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.decorators import action
from rest_framework.generics import get_object_or_404
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAdminUser
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import (
    Highlight,
    Profile,
    Story,
    StoryInsightsOption,
    StoryInteractiveElement,
    StoryView,
)
from .serializers import (
    HighlightSerializer,
    ProfileSerializer,
    StoryInsightsSerializer,
    StorySerializer,
)
from .utils import process_video_with_thumbnail

logger = logging.getLogger(__name__)

VIEWER_NAME_MAX_LENGTH = StoryView._meta.get_field('viewer_name').max_length


def _parse_int(value):
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def get_active_profile(request):
    """Return the profile stored in the session, or the first profile."""
    profile_id = _parse_int(request.session.get('active_profile_id'))
    if profile_id is not None:
        profile = Profile.objects.filter(id=profile_id).first()
        if profile:
            return profile
    return Profile.objects.first()


class StoryInsightsOptionListView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        options = StoryInsightsOption.objects.values(
            'id', 'name', 'key', 'percent_of_views', 'order', 'enabled'
        )
        return Response({'options': list(options)})


class ProfileViewSet(viewsets.ReadOnlyModelViewSet):
    """Read-only profile endpoints plus active-profile selection."""
    permission_classes = [AllowAny]
    serializer_class = ProfileSerializer

    def get_queryset(self):
        return Profile.objects.prefetch_related('highlights')

    @action(detail=False, methods=['get'])
    def profile(self, request):
        profile = self.get_queryset().first()
        serializer = self.get_serializer(profile)
        return Response({'profile': serializer.data})

    @action(detail=False, methods=['get'])
    def highlights(self, request):
        """Return all highlights for the active profile."""
        profile = get_active_profile(request)
        queryset = (
            Highlight.objects.filter(profile=profile) if profile else Highlight.objects.none()
        )
        serializer = HighlightSerializer(queryset, many=True, context={'request': request})
        return Response({'highlights': serializer.data})

    @action(detail=False, methods=['get'])
    def list_profiles(self, request):
        """Get all profiles (for multi-page support)."""
        serializer = self.get_serializer(self.get_queryset(), many=True)
        return Response({'profiles': serializer.data})

    @action(detail=False, methods=['post'], parser_classes=[JSONParser, FormParser])
    def set_active(self, request):
        """Set active profile in session."""
        profile_id = _parse_int(request.data.get('profile_id'))
        profile = Profile.objects.filter(id=profile_id).first() if profile_id is not None else None
        if not profile:
            return Response({'error': 'Profile not found'}, status=status.HTTP_404_NOT_FOUND)
        request.session['active_profile_id'] = str(profile.id)
        return Response({'status': 'active profile set', 'profile_id': profile.id})

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get active profile from session."""
        profile = get_active_profile(request)
        if profile:
            profile = self.get_queryset().get(pk=profile.pk)
        serializer = self.get_serializer(profile)
        return Response(serializer.data)


class StoryViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    viewsets.GenericViewSet,
):
    """
    Public, read-mostly story API.

    Stories are managed from the Django admin. Update and delete are not
    exposed, and creating a story over the API requires a logged-in staff
    session (plus CSRF token).
    """
    serializer_class = StorySerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    throttle_scope = 'story_events'

    def initialize_request(self, request, *args, **kwargs):
        request = super().initialize_request(request, *args, **kwargs)
        # Only story creation needs to know who the user is. Keeping session
        # auth off elsewhere means public POSTs (view/interaction) don't need
        # a CSRF token, as before.
        if self.action == 'create':
            request.authenticators = (SessionAuthentication(),)
        return request

    def get_permissions(self):
        if self.action == 'create':
            return [IsAdminUser()]
        return [AllowAny()]

    def get_throttles(self):
        if self.action in ('view', 'interaction'):
            return [ScopedRateThrottle()]
        return []

    def get_queryset(self):
        active_elements = (
            StoryInteractiveElement.objects.filter(is_active=True)
            .select_related('mention_target', 'link_target')
            .order_by('order', 'created_at')
        )
        return (
            Story.objects.select_related('profile')
            .prefetch_related(
                Prefetch(
                    'interactive_elements',
                    queryset=active_elements,
                    to_attr='active_interactive_elements',
                )
            )
            .order_by('-created_at')
        )

    def _stories_for_active_profile(self, request):
        queryset = self.get_queryset()
        profile = get_active_profile(request)
        if profile is not None:
            queryset = queryset.filter(profile=profile)
        return queryset

    def list(self, request, *args, **kwargs):
        """List non-expired stories of the active profile."""
        queryset = self._stories_for_active_profile(request).filter(
            expires_at__gt=timezone.now()
        )
        serializer = self.get_serializer(queryset, many=True)
        return Response({'stories': serializer.data})

    @action(detail=False, methods=['get'])
    def archive(self, request):
        """All stories (including expired) of the active profile, oldest first."""
        queryset = self._stories_for_active_profile(request).order_by('created_at')
        serializer = self.get_serializer(queryset, many=True)
        return Response({'stories': serializer.data})

    def create(self, request, *args, **kwargs):
        """Create a new video story for the active profile."""
        profile = get_active_profile(request)
        if not profile:
            profile = Profile.objects.create(username='owner', display_name='Page Owner')

        media_file = request.FILES.get('media')
        if not media_file:
            return Response({'error': 'Media file is required'}, status=status.HTTP_400_BAD_REQUEST)

        if not (media_file.content_type or '').startswith('video/'):
            return Response(
                {'error': 'Only video stories are supported'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            processed_media, thumbnail = process_video_with_thumbnail(media_file)
        except Exception:
            logger.exception('Story media processing failed')
            return Response(
                {'error': 'Media processing failed'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        story = Story(profile=profile, media_type='video')
        story.media.save(processed_media.name, processed_media, save=False)
        if thumbnail:
            story.thumbnail.save(thumbnail.name, thumbnail, save=False)
        story.save()

        serializer = self.get_serializer(story)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['post'], url_path='interaction')
    def interaction(self, request, pk=None):
        """Track story interactive element tap/click."""
        story = self.get_object()
        element_id = _parse_int(request.data.get('element_id'))

        element = None
        if element_id is not None:
            element = StoryInteractiveElement.objects.filter(
                id=element_id, story=story, is_active=True
            ).first()

        if not element:
            return Response(
                {'error': 'Interactive element not found.'},
                status=status.HTTP_404_NOT_FOUND,
            )

        if element.element_type == StoryInteractiveElement.TYPE_LINK:
            Story.objects.filter(pk=story.pk).update(link_clicks=True)
        else:
            Story.objects.filter(pk=story.pk).update(sticker_taps=True)

        return Response({
            'status': 'interaction registered',
            'elementType': element.element_type,
        })

    @action(detail=True, methods=['post'])
    def view(self, request, pk=None):
        """Register a story view."""
        story = get_object_or_404(Story.objects.only('pk'), pk=pk)
        viewer_name = str(request.data.get('viewer_name') or '').strip()
        StoryView.objects.create(
            story=story,
            viewer_name=viewer_name[:VIEWER_NAME_MAX_LENGTH] or 'anonymous',
            viewer_ip=self._get_client_ip(request),
        )
        return Response({'status': 'view registered'}, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=['get'])
    def insights(self, request, pk=None):
        """Get story insights (only if story belongs to the active profile)."""
        story = self.get_object()
        profile_id = request.session.get('active_profile_id')
        if profile_id and str(story.profile_id) != str(profile_id):
            return Response(
                {'error': 'Access denied: story does not belong to active profile.'},
                status=status.HTTP_403_FORBIDDEN,
            )
        serializer = StoryInsightsSerializer(story, context={'request': request})
        return Response(serializer.data)

    @staticmethod
    def _get_client_ip(request):
        """Best-effort client IP; returns None for anything that isn't a valid IP."""
        forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR', '')
        candidate = forwarded_for.split(',')[0].strip() or request.META.get('REMOTE_ADDR', '')
        try:
            return str(ipaddress.ip_address(candidate))
        except ValueError:
            return None


class SettingsAPIView(APIView):
    """API view for settings."""
    permission_classes = [AllowAny]

    def get(self, request):
        return Response({
            'settings': {
                'storyInsightsVisible': True,
                'storyExpirationDuration': getattr(django_settings, 'STORY_EXPIRATION_HOURS', 24),
                'compressionLevel': 'medium',
            }
        })

    def put(self, request):
        # Settings are not persisted server-side; echo back what was sent.
        return Response({'settings': request.data.get('settings', request.data)})
