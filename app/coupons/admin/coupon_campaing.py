from datetime import timedelta
from http import HTTPMethod
from typing import ClassVar

from django import forms
from django.contrib import admin, messages
from django.http import HttpRequest, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from unfold.decorators import action
from unfold.widgets import UnfoldAdminIntegerFieldWidget

from coupons.inlines import CouponCodeInline
from coupons.models import CouponCampaing, CouponCode, InternalCouponCampaing, MinuCouponCampaing, StripeCouponCampaing
from utils import generate_unique_friendly_coupon_code
from utils.admin import BaseChildPolymorphicAdmin, BaseParentPolymorphicAdmin, PartnerCodeFilterMixin


class GenerateCouponCodesForm(forms.Form):
    number = forms.IntegerField(
        min_value=1,
        max_value=1000,
        initial=10,
        label="Number of codes to generate",
        widget=UnfoldAdminIntegerFieldWidget(),
    )
    max_redemptions = forms.IntegerField(
        min_value=1, initial=1, label="Max redemptions per code", widget=UnfoldAdminIntegerFieldWidget()
    )


class CouponCampaingAdminMixin(PartnerCodeFilterMixin):
    inlines: ClassVar[list[type]] = [CouponCodeInline]
    actions_detail: ClassVar[list[str]] = ["generate_coupon_codes"]

    @action(description="Generate Coupon Codes", icon="confirmation_number", url_path="generate-codes")  # ty: ignore[call-non-callable]
    def generate_coupon_codes(self, request: HttpRequest, object_id: int) -> HttpResponse:
        campaing = get_object_or_404(CouponCampaing, pk=object_id)
        form = GenerateCouponCodesForm(request.POST or None)

        if request.method == HTTPMethod.POST and form.is_valid():
            n = form.cleaned_data["number"]
            max_redemptions = form.cleaned_data["max_redemptions"]
            start = timezone.now()
            end = start + timedelta(days=campaing.duration_in_days)

            created = 0
            for _ in range(n):
                code = generate_unique_friendly_coupon_code(lambda c: CouponCode.objects.filter(code=c).exists())
                CouponCode.objects.create(
                    code=code, campaing=campaing, start_date=start, expiration_date=end, max_redemptions=max_redemptions
                )
                created += 1

            messages.success(request, f"Generated {created} coupon {'code' if created == 1 else 'codes'}.")
            opts = campaing.__class__._meta

            return redirect(reverse(f"admin:{opts.app_label}_{opts.model_name}_change", args=[object_id]))

        return render(
            request,
            "admin/coupons/couponcampaing/generate_codes.html",
            {
                "form": form,
                "object": campaing,
                "title": f"Generate coupon codes for {campaing}",
                **self.admin_site.each_context(request),
            },
        )


class BaseCouponCampaingChildAdmin(CouponCampaingAdminMixin, BaseChildPolymorphicAdmin):
    base_model = CouponCampaing


@admin.register(CouponCampaing)
class CouponCampaingAdmin(CouponCampaingAdminMixin, BaseParentPolymorphicAdmin):
    base_model = CouponCampaing
    child_models = (InternalCouponCampaing, MinuCouponCampaing, StripeCouponCampaing)
    list_display = ("id", "name", "partner", "region", "duration_in_days", "kind")
    list_filter = ("partner__code", "region")
    search_fields = ("name", "region__code")


@admin.register(InternalCouponCampaing)
class InternalCouponCampaingAdmin(BaseCouponCampaingChildAdmin):
    base_model = InternalCouponCampaing


@admin.register(MinuCouponCampaing)
class MinuCouponCampaingAdmin(BaseCouponCampaingChildAdmin):
    base_model = MinuCouponCampaing


@admin.register(StripeCouponCampaing)
class StripeCouponCampaingAdmin(BaseCouponCampaingChildAdmin):
    base_model = StripeCouponCampaing
