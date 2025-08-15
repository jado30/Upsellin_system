from datetime import date
from django.db.models import Sum, Case, When, F, FloatField, IntegerField, Q
from django.db.models.functions import TruncMonth
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAdminUser

from recommendation.domain.models import (
    User, Cluster, UsageLog, SuggestedPackage, ActivatedPackage, FeedbackLog
)
from recommendation.presentation.serializers.profile_serializers import UserProfileSerializer
from recommendation.presentation.serializers.suggested_serializer import SuggestedPackageSerializer
from recommendation.presentation.serializers.usage_serializers import ActivatedPackageSerializer


class UserDashboardView(APIView):
   
    permission_classes = [IsAdminUser]  

    def get(self, request, user_id):
        # ---------- الأساسيات ----------
        try:
            user = User.objects.select_related('auth_user').get(pk=user_id)
        except User.DoesNotExist:
            return Response({"error": "User not found."}, status=404)

        profile = UserProfileSerializer(user).data

        # Cluster
        cluster_obj = Cluster.objects.filter(user=user).order_by('-id').first()
        cluster_id = cluster_obj.cluster_id if cluster_obj else None

        # ---------- تجميع الاستخدام الشهري ----------
        monthly = (
            UsageLog.objects
            .filter(user=user)
            .annotate(month_group=TruncMonth('month'))
            .values('month_group')
            .annotate(
                flat_internet=Sum(Case(When(usage_type='FLAT', then=F('internet_used')), output_field=FloatField())),
                flat_calls=Sum(Case(When(usage_type='FLAT', then=F('call_used')), output_field=IntegerField())),
                flat_sms=Sum(Case(When(usage_type='FLAT', then=F('sms_used')), output_field=IntegerField())),

                pkg_internet=Sum(Case(When(usage_type='PACKAGE', then=F('internet_used')), output_field=FloatField())),
                pkg_calls=Sum(Case(When(usage_type='PACKAGE', then=F('call_used')), output_field=IntegerField())),
                pkg_sms=Sum(Case(When(usage_type='PACKAGE', then=F('sms_used')), output_field=IntegerField())),
            )
            .order_by('month_group')
        )

        monthly_usage = []
        for row in monthly:
            mi = row['month_group'].strftime("%Y-%m")
            flat_i = row['flat_internet'] or 0
            flat_c = row['flat_calls'] or 0
            flat_s = row['flat_sms'] or 0
            pkg_i = row['pkg_internet'] or 0
            pkg_c = row['pkg_calls'] or 0
            pkg_s = row['pkg_sms'] or 0
            monthly_usage.append({
                "month": mi,
                "flat": {"internet": flat_i, "calls": flat_c, "sms": flat_s},
                "package": {"internet": pkg_i, "calls": pkg_c, "sms": pkg_s},
                "total": {"internet": flat_i + pkg_i, "calls": flat_c + pkg_c, "sms": flat_s + pkg_s},
            })

        # ---------- الإجمالي منذ التسجيل ----------
        agg = (
            UsageLog.objects
            .filter(user=user)
            .aggregate(
                flat_i=Sum(Case(When(usage_type='FLAT', then=F('internet_used')), output_field=FloatField())),
                flat_c=Sum(Case(When(usage_type='FLAT', then=F('call_used')), output_field=IntegerField())),
                flat_s=Sum(Case(When(usage_type='FLAT', then=F('sms_used')), output_field=IntegerField())),
                pkg_i=Sum(Case(When(usage_type='PACKAGE', then=F('internet_used')), output_field=FloatField())),
                pkg_c=Sum(Case(When(usage_type='PACKAGE', then=F('call_used')), output_field=IntegerField())),
                pkg_s=Sum(Case(When(usage_type='PACKAGE', then=F('sms_used')), output_field=IntegerField())),
            )
        )
        lifetime = {
            "flat": {
                "internet": float(agg['flat_i'] or 0), "calls": int(agg['flat_c'] or 0), "sms": int(agg['flat_s'] or 0)
            },
            "package": {
                "internet": float(agg['pkg_i'] or 0), "calls": int(agg['pkg_c'] or 0), "sms": int(agg['pkg_s'] or 0)
            },
            "total": {
                "internet": float((agg['flat_i'] or 0) + (agg['pkg_i'] or 0)),
                "calls": int((agg['flat_c'] or 0) + (agg['pkg_c'] or 0)),
                "sms": int((agg['flat_s'] or 0) + (agg['pkg_s'] or 0)),
            }
        }

        # ---------- الباقات المقترحة ----------
        suggested_qs = SuggestedPackage.objects.filter(user=user).order_by('-Final_date', '-id')
        suggested_count = suggested_qs.count()
        latest_suggested = SuggestedPackageSerializer(suggested_qs[:3], many=True).data  # آخر 3 كعينة

        # ---------- الباقات المفعّلة ----------
        activated_qs = ActivatedPackage.objects.filter(user=user).order_by('-activation_date', '-id')
        activated_count = activated_qs.count()
        latest_activated = ActivatedPackageSerializer(activated_qs.first()).data if activated_qs.exists() else None

        # ---------- حالة الشهر الحالي ----------
        today = date.today()
        active_this_month = activated_qs.filter(activation_year=today.year, activation_month=today.month).first()
        current_month_usage = {
            "internet": 0.0, "calls": 0, "sms": 0,
            "percent_vs_active": None,
            "difference_vs_active": None
        }
        if active_this_month:
            # أجمالي استخدام الشهر الحالي من الـ usage logs المرتبطة بهذه الباقة
            usage_sum = (
                UsageLog.objects
                .filter(user=user, package=active_this_month,
                        month__year=today.year, month__month=today.month)
                .aggregate(
                    i=Sum('internet_used'), c=Sum('call_used'), s=Sum('sms_used')
                )
            )
            ui = float(usage_sum['i'] or 0)
            uc = int(usage_sum['c'] or 0)
            us = int(usage_sum['s'] or 0)
            current_month_usage["internet"] = ui
            current_month_usage["calls"] = uc
            current_month_usage["sms"] = us
            # النسب والفروقات
            def pct(u, lim): return round((u / lim * 100), 2) if lim and lim > 0 else 0.0
            current_month_usage["percent_vs_active"] = {
                "internet": pct(ui, active_this_month.internet_limit),
                "calls": pct(uc, active_this_month.call_limit),
                "sms": pct(us, active_this_month.sms_limit),
            }
            current_month_usage["difference_vs_active"] = {
                "internet": ui - active_this_month.internet_limit,
                "calls": uc - active_this_month.call_limit,
                "sms": us - active_this_month.sms_limit,
            }

        # ---------- إحصاءات قرارات القبول/الرفض ----------
        accepted_cnt = FeedbackLog.objects.filter(user=user, accepted=True).count()
        rejected_cnt = FeedbackLog.objects.filter(user=user, accepted=False).count()
        acceptance_rate = round((accepted_cnt / suggested_count * 100), 2) if suggested_count else 0.0
        last_decision = FeedbackLog.objects.filter(user=user).order_by('-feedback_date', '-id').first()
        last_decision_str = None
        if last_decision is not None:
            last_decision_str = "accepted" if last_decision.accepted else "rejected"

        return Response({
            "profile": profile,
            "cluster": {"cluster_id": cluster_id},
            "usage": {
                "monthly": monthly_usage,
                "lifetime": lifetime
            },
            "suggested": {
                "count": suggested_count,
                "latest": latest_suggested
            },
            "activated": {
                "count": activated_count,
                "latest": latest_activated,
                "active_this_month": bool(active_this_month)
            },
            "current_month": current_month_usage,
            "feedback_stats": {
                "accepted_count": accepted_cnt,
                "rejected_count": rejected_cnt,
                "acceptance_rate_pct": acceptance_rate,
                "last_decision": last_decision_str
            }
        }, status=200)
