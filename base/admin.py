# Copyright: (c) 2020-2026, Rafał Safin <rafal.safin@rafsaf.pl>
# GNU Affero General Public License v3.0+ (see LICENSE or https://www.gnu.org/licenses/agpl-3.0.txt)

from typing import Any

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.contrib.auth.models import User
from django.db.models.query import QuerySet
from django.http import HttpRequest

# Register your models here.
from django.urls import reverse
from django.utils.html import format_html
from django_ses.models import BlacklistedEmail
from two_factor.admin import AdminSiteOTPRequired

from base.models.world import World

from . import models

admin.site.__class__ = AdminSiteOTPRequired
admin.site.unregister(User)


admin.site.register(models.PeriodModel)
admin.site.register(models.Server)
admin.site.register(models.Message)
admin.site.register(models.PDFPaymentSummary)


@admin.register(BlacklistedEmail)
class AdminBlacklistedEmail(admin.ModelAdmin):
    list_display = ["email", "reason"]
    search_fields = ["email"]


@admin.register(models.StripePrice)
class AdminStripePriceModel(admin.ModelAdmin):
    list_display = [
        "amount",
        "currency",
        "active",
        "price_id",
    ]


@admin.register(models.StripeProduct)
class AdminStripeProductModel(admin.ModelAdmin):
    list_display = [
        "name",
        "months",
        "active",
        "product_id",
    ]


@admin.register(models.Result)
class AdminResult(admin.ModelAdmin):
    readonly_fields = ["outline"]


@admin.register(models.Payment)
class AdminPaymentModel(admin.ModelAdmin):
    list_display = [
        "user",
        "status",
        "from_stripe",
        "amount",
        "payment_date",
        "new_date",
    ]
    search_fields = ["user__username"]


@admin.register(models.Profile)
class AdminProfileModel(admin.ModelAdmin):
    list_display = ["user", "server", "validity_date"]
    search_fields = ["user__username"]


@admin.register(User)
class AdminUser(UserAdmin):
    list_display = [
        "username",
        "email",
        "custom_profile",
        "profile_language",
        "profile_server",
        "profile_validity_date",
        "is_active",
        "is_staff",
        "date_joined",
        "last_login",
        "profile_deleted_at",
        "profile_inactivity_warning_sent_at",
    ]
    list_filter = [*UserAdmin.list_filter, "profile__language"]
    list_select_related = ["profile"]
    ordering = ["-date_joined"]

    @admin.display(description="Profile")
    def custom_profile(self, obj):
        link = reverse("admin:base_profile_change", args=[obj.profile.pk])
        return format_html('<a href="{}">{}</a>', link, obj.profile.pk)

    @admin.display(description="Language", ordering="profile__language")
    def profile_language(self, obj):
        return obj.profile.language

    @admin.display(description="Server", ordering="profile__server")
    def profile_server(self, obj):
        return obj.profile.server_id

    @admin.display(description="Premium until", ordering="profile__validity_date")
    def profile_validity_date(self, obj):
        return obj.profile.validity_date

    @admin.display(description="Deleted at", ordering="profile__deleted_at")
    def profile_deleted_at(self, obj):
        return obj.profile.deleted_at

    @admin.display(
        description="Inactivity warning",
        ordering="profile__inactivity_warning_sent_at",
    )
    def profile_inactivity_warning_sent_at(self, obj):
        return obj.profile.inactivity_warning_sent_at


@admin.register(models.OutlineOverview)
class AdminOutlineOverview(admin.ModelAdmin):
    list_display = [
        "pk",
        "outline",
    ]
    search_fields = ["outline__owner__username", "outline__name"]
    readonly_fields = ["outline", "targets_json", "weights_json"]


@admin.register(models.WeightMaximum)
class AdminWeightMaximumModel(admin.ModelAdmin):
    list_display = [
        "start",
        "outline",
        "player",
        "off_max",
        "off_left",
        "nobleman_max",
        "nobleman_left",
        "catapult_max",
        "catapult_left",
    ]
    search_fields = ["start", "outline__name"]
    readonly_fields = ["outline"]


@admin.register(models.WeightModel)
class AdminWeightModel(admin.ModelAdmin):
    list_display = ["target", "start", "player", "state", "off"]
    search_fields = ["start"]
    readonly_fields = ["target", "state"]


@admin.register(models.Stats)
class AdminStatsModel(admin.ModelAdmin):
    list_display = [
        "owner_name",
        "outline_pk",
        "created",
        "world",
        "premium_user",
        "overview_visited",
    ]
    search_fields = ["owner_name", "world", "outline_pk"]
    readonly_fields = ["outline"]


@admin.register(models.TargetVertex)
class AdminTargetVertex(admin.ModelAdmin):
    list_display = [
        "outline",
        "target",
        "player",
        "outline_time",
        "exact_off",
        "exact_noble",
    ]
    search_fields = ["target"]
    readonly_fields = ["outline", "outline_time"]


@admin.register(models.OutlineTime)
class AdminOutlineTime(admin.ModelAdmin):
    list_display = [
        "outline",
        "pk",
    ]
    readonly_fields = ["outline"]


@admin.register(models.Overview)
class AdminOverview(admin.ModelAdmin):
    list_display = [
        "outline",
        "player",
        "created",
    ]
    search_fields = ["player", "outline__ally_tribe_tag", "outline__name"]
    readonly_fields = ["outline_overview", "outline"]


@admin.register(models.World)
class AdminWorld(admin.ModelAdmin):
    list_display = [
        "server",
        "postfix",
        "full_game_name",
        "connection_errors",
        "speed_world",
        "speed_units",
        "paladin",
        "archer",
        "militia",
        "max_noble_distance",
    ]
    search_fields = ["postfix", "server__dns", "full_game_name"]
    list_editable = [
        "connection_errors",
        "speed_world",
        "speed_units",
        "paladin",
        "archer",
        "militia",
    ]

    def get_deleted_objects(
        self, objs: QuerySet[World], request: HttpRequest
    ) -> tuple[list[Any], dict[Any, Any], set[Any], list[Any]]:
        worlds_list = [world.human(prefix=True) for world in objs]
        model_count = {
            models.World._meta.verbose_name_plural: f"{len(objs)} ({', '.join(worlds_list)})",
            models.VillageModel._meta.verbose_name_plural: models.VillageModel.objects.filter(
                world__in=objs
            ).count(),
            models.Player._meta.verbose_name_plural: models.Player.objects.filter(
                world__in=objs
            ).count(),
            models.Tribe._meta.verbose_name_plural: models.Tribe.objects.filter(
                world__in=objs
            ).count(),
            models.Outline._meta.verbose_name_plural: models.Outline.objects.filter(
                world__in=objs
            ).count(),
            models.OutlineOverview._meta.verbose_name_plural: models.OutlineOverview.objects.filter(
                outline__world__in=objs
            ).count(),
            models.Overview._meta.verbose_name_plural: models.Overview.objects.filter(
                outline_overview__outline__world__in=objs
            ).count(),
            models.WeightMaximum._meta.verbose_name_plural: models.WeightMaximum.objects.filter(
                outline__world__in=objs
            ).count(),
            models.WeightModel._meta.verbose_name_plural: models.WeightModel.objects.filter(
                state__outline__world__in=objs
            ).count(),
            models.TargetVertex._meta.verbose_name_plural: models.TargetVertex.objects.filter(
                outline__world__in=objs
            ).count(),
            models.OutlineTime._meta.verbose_name_plural: models.OutlineTime.objects.filter(
                outline__world__in=objs
            ).count(),
            models.Result._meta.verbose_name_plural: models.Result.objects.filter(
                outline__world__in=objs
            ).count(),
        }
        return (
            [],
            model_count,
            set(),
            [],
        )


@admin.register(models.VillageModel)
class AdminVillage(admin.ModelAdmin):
    list_display = [
        "village_id",
        "coord",
        "world",
        "player",
    ]
    search_fields = ["coord", "world__postfix", "village_id"]
    readonly_fields = ["player", "world"]


@admin.register(models.Tribe)
class AdminTribe(admin.ModelAdmin):
    list_display = [
        "tribe_id",
        "tag",
        "world",
    ]
    search_fields = ["tag", "world__postfix"]
    readonly_fields = ["world"]


@admin.register(models.Player)
class AdminPlayer(admin.ModelAdmin):
    list_display = [
        "player_id",
        "name",
        "world",
        "tribe",
        "created_at",
        "updated_at",
    ]
    search_fields = ["name", "world__postfix"]
    readonly_fields = ["world", "tribe"]


@admin.register(models.Outline)
class AdminNewOutline(admin.ModelAdmin):
    list_display = [
        "name",
        "custom_owner",
        "created",
        "custom_world_link",
        "custom_worldserver_link",
        "ally_tribe_tag",
        "enemy_tribe_tag",
    ]
    list_display_links = ["name"]
    list_select_related = ["owner", "world", "world__server"]
    search_fields = ["owner__username", "world__postfix"]

    def custom_owner(self, obj):
        link = reverse("admin:auth_user_change", args=[obj.owner.pk])
        return format_html(
            '<a href="{}">{}</a>',
            link,
            obj.owner.username,
        )

    custom_owner.short_description = "Owner"

    def custom_world_link(self, obj):
        link = reverse("admin:base_world_change", args=[obj.world.pk])
        return format_html(
            '<a href="{}">{}</a>',
            link,
            obj.world.human(prefix=True),
        )

    custom_world_link.short_description = "World"

    def custom_worldserver_link(self, obj):
        link = reverse("admin:base_server_change", args=[obj.world.server.pk])
        return format_html(
            '<a href="{}">{}</a>',
            link,
            obj.world.server.dns,
        )

    custom_worldserver_link.short_description = "Server"
