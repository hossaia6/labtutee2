"""
WSGI config for labtutee project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.1/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'labtutee.settings')

os.environ['PYTHONANYWHERE']      = '1'
os.environ['EMAIL_HOST_USER']     = 'labtutee.dcu@gmail.com'
os.environ['EMAIL_HOST_PASSWORD'] = 'dmbc yhoj gycl towf'

application = get_wsgi_application()
