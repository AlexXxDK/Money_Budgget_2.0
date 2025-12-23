from django.contrib.sitemaps import Sitemap
from .models import Expense

class ExpenseSitemap(Sitemap):
    changefreq = "weekly"
    priority = 0.9

    def items(self):
        return Expense.objects.all()

    def lastmod(self, obj):
        return obj.date

    def location(self, obj):
        return f'/expense/{obj.slug}/'