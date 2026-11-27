from django.contrib import admin

from .models import Event, TicketType


class TicketTypeInline(admin.TabularInline):
    model = TicketType
    extra = 0


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    list_display = ["title", "organization", "city", "starts_at", "status"]
    list_filter = ["status", "city"]
    search_fields = ["title"]
    list_select_related = ["organization"]
    autocomplete_fields = ["organization"]
    readonly_fields = ["public_id", "created_at", "updated_at"]
    inlines = [TicketTypeInline]
