from django.contrib import admin
from .models import Review, Post

# Register your models here.

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    list_display = ('email', 'rating', 'date')
    list_filter = ('rating',)
    search_fields = ('email', 'comment')


admin.site.register(Post)
