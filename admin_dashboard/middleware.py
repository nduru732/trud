import logging
from django.utils import timezone

logger = logging.getLogger(__name__)


class AuditLoggingMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # Log request details before processing
        timestamp = timezone.now()
        
        # Capture request info
        user = request.user if request.user.is_authenticated else None
        ip_address = self.get_client_ip(request)
        method = request.method
        path = request.path
        
        # Process the request
        response = self.get_response(request)
        
        # Log after processing (status code available)
        status_code = response.status_code
        
        # Log audit information
        if user:
            logger.info(
                f"AUDIT: User {user.username} | IP {ip_address} | {method} {path} | Status {status_code}"
            )
        else:
            logger.info(
                f"AUDIT: Anonymous | IP {ip_address} | {method} {path} | Status {status_code}"
            )
        
        return response

    def get_client_ip(self, request):
        x_forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
        if x_forwarded_for:
            ip = x_forwarded_for.split(',')[0]
        else:
            ip = request.META.get('REMOTE_ADDR')
        return ip
