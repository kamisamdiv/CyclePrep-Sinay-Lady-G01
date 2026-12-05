"""URL configuration for the CyclePrep project."""
from django.conf import settings
from django.contrib import admin
from django.urls import include, path, re_path
from django.views.static import serve

urlpatterns = [
    path('admin/', admin.site.urls),
    path('cycles/', include('cycles.urls')),
    path('', include('accounts.urls')),
]

# Serve uploaded files (profile photos). Django's static() helper only works
# with DEBUG=True, so the serve view is added directly to keep photos visible
# on the deployed site. Note: free hosting disks reset on every redeploy.
urlpatterns += [
    re_path(r'^media/(?P<path>.*)$', serve, {'document_root': settings.MEDIA_ROOT}),
]
