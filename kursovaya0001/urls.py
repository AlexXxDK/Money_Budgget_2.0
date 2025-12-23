from django.contrib import admin
from django.urls import path, include
from django.contrib.sitemaps.views import sitemap
from django.views.generic import TemplateView

from expenses.sitemaps import ExpenseSitemap  # NEW
from django.conf import settings

sitemaps = {'expenses': ExpenseSitemap()}

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('expenses.urls')),  # Подключение маршрутов приложения expenses
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='sitemap'),  # NEW
    path('robots.txt', TemplateView.as_view(template_name='robots.txt', content_type='text/plain')),
    path('__debug__/', include('debug_toolbar.urls')),
]

# if settings.DEBUG:
#     import debug_toolbar
#     urlpatterns = [path('__debug__/', include(debug_toolbar.urls))] + urlpatterns