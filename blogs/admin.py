from django.contrib import admin

from .models import BlogPost


admin.site.site_header = "Project3 Blog Administration"
admin.site.site_title = "Project3 Admin"
admin.site.index_title = "Blog management"


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "date_added")
    list_filter = ("owner", "date_added")
    search_fields = ("title", "text", "owner__username")
    ordering = ("-date_added", "-pk")
    list_select_related = ("owner",)
    readonly_fields = ("date_added",)
    list_per_page = 20
