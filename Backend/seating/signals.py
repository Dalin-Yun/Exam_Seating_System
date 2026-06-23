from django.db.models.signals import post_save
from django.dispatch import receiver
from django.contrib.auth.models import User
from .models import Profile


@receiver(post_save, sender=User)
def create_user_profile(sender, instance, created, **kwargs):
    """
    Whenever a new Django User is created (e.g. via portal_register),
    automatically give them a Profile with the default role of 'teacher'.

    A Super Admin can later upgrade this via Django admin, or via the
    'Manage Account' feature once it's built.
    """
    if created:
        Profile.objects.create(user=instance)
