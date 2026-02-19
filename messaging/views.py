from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages as django_messages
from django.http import HttpResponseForbidden, JsonResponse
from django.views.decorators.http import require_GET, require_POST
from .models import Message
from .forms import MessageForm


@login_required(login_url='/admin/login/')
def inbox(request):
    """Display all messages received by the current user."""
    message_list = (
        Message.objects.filter(recipient=request.user, deleted_by_recipient=False)
        .select_related('sender')
        .order_by('-timestamp')
    )
    unread_count = _inbox_unread_count(request.user)
    context = {
        'message_list': message_list,
        'unread_count': unread_count,
    }
    return render(request, 'messaging/inbox.html', context)


def _inbox_unread_count(user):
    return Message.objects.filter(recipient=user, read=False, deleted_by_recipient=False).count()


@login_required(login_url='/admin/login/')
def sent(request):
    """Display all messages sent by the current user."""
    message_list = (
        Message.objects.filter(sender=request.user, deleted_by_sender=False)
        .select_related('recipient')
        .order_by('-timestamp')
    )
    context = {'message_list': message_list, 'unread_count': _inbox_unread_count(request.user)}
    return render(request, 'messaging/sent.html', context)


@login_required(login_url='/admin/login/')
def compose(request, reply_to_id=None):
    """Compose a new message or reply to an existing one."""
    initial = {}
    if reply_to_id:
        parent = get_object_or_404(Message, pk=reply_to_id)
        # Ensure user is recipient or sender
        if parent.recipient != request.user and parent.sender != request.user:
            return HttpResponseForbidden("You cannot reply to this message.")
        other = parent.sender if parent.recipient == request.user else parent.recipient
        initial['recipient'] = other
        subject = parent.subject
        if not subject.startswith('Re:'):
            subject = f"Re: {subject}"
        initial['subject'] = subject
        initial['body'] = ""

    if request.method == 'POST':
        form = MessageForm(request.POST, sender=request.user)
        if form.is_valid():
            msg = form.save(commit=False)
            msg.sender = request.user
            if reply_to_id:
                msg.parent_message_id = reply_to_id
            msg.save()
            django_messages.success(request, 'Message sent successfully.')
            return redirect('messaging:inbox')
    else:
        form = MessageForm(initial=initial, sender=request.user)

    context = {'form': form, 'reply_to_id': reply_to_id, 'unread_count': _inbox_unread_count(request.user)}
    return render(request, 'messaging/compose.html', context)


@login_required(login_url='/admin/login/')
def message_detail(request, message_id):
    """Show full message and mark as read. Only recipient or sender can view."""
    msg = get_object_or_404(Message, pk=message_id)
    if msg.recipient != request.user and msg.sender != request.user:
        return HttpResponseForbidden("You do not have permission to view this message.")

    # Mark as read when viewed by recipient
    if msg.recipient == request.user and not msg.read:
        msg.read = True
        msg.save(update_fields=['read'])

    # Get thread (replies) if any
    thread = list(Message.objects.filter(parent_message=msg).select_related('sender', 'recipient').order_by('timestamp'))

    context = {
        'message': msg,
        'thread': thread,
        'is_recipient': msg.recipient == request.user,
        'unread_count': _inbox_unread_count(request.user),
    }
    return render(request, 'messaging/message_detail.html', context)


@login_required(login_url='/admin/login/')
@require_POST
def message_delete(request, message_id):
    """Soft-delete: mark as deleted for current user (sender or recipient)."""
    msg = get_object_or_404(Message, pk=message_id)
    if msg.sender != request.user and msg.recipient != request.user:
        return HttpResponseForbidden("You cannot delete this message.")

    if msg.sender == request.user:
        msg.deleted_by_sender = True
    if msg.recipient == request.user:
        msg.deleted_by_recipient = True
    msg.save(update_fields=['deleted_by_sender', 'deleted_by_recipient'])
    django_messages.success(request, 'Message deleted.')
    # Redirect to inbox if user was recipient, else sent
    if msg.recipient == request.user:
        return redirect('messaging:inbox')
    return redirect('messaging:sent')


@login_required(login_url='/admin/login/')
@require_GET
def unread_count_ajax(request):
    """Optional: AJAX endpoint for unread message count."""
    count = Message.objects.filter(recipient=request.user, read=False, deleted_by_recipient=False).count()
    return JsonResponse({'unread_count': count})
