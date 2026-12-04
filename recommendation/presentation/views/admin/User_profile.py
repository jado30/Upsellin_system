from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from recommendation.domain.models import User, UsageLog,UsageLog,Prediction,ActivatedPackage,SuggestedPackage
from recommendation.presentation.serializers.profile_serializers import UserProfileSerializer
from django.db.models import Sum
from django.shortcuts import get_object_or_404
from rest_framework.permissions import IsAdminUser
from recommendation.presentation.serializers.suggested_serializer import SuggestedPackageSerializer
from recommendation.presentation.serializers.usage_serializers import ActivatedPackageSerializer
from recommendation.domain.models import (
    User,
    SuggestedPackage,
    FeedbackLog,
    ActivatedPackage,
    UsageLog
)
from datetime import date
from calendar import monthrange


class UserDetailView(APIView):
    
    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)
        profile_data = UserProfileSerializer(user).data

        usage_logs = (
            UsageLog.objects
            .filter(user=user)
            .order_by('month')
            .values('month')
            .annotate(
                total_internet=Sum('internet_used'),
                total_calls=Sum('call_used'),
                total_sms=Sum('sms_used')
            )
        )

        profile_data["monthly_usage"] = list(usage_logs)

        return Response(profile_data, status=status.HTTP_200_OK)
    
    
class UserUsageDetailsView(APIView):
    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)

        usage_logs = (
            UsageLog.objects
            .filter(user=user)
            .order_by('-month')
            .values(
                'month',
                'internet_used',
                'call_used',
                'sms_used',
                'usage_type',
                'package__package_name'
            )
        )

        return Response(list(usage_logs), status=status.HTTP_200_OK)
    
def month_key(date_obj):
    return (date_obj.year, date_obj.month)

class UserPredictionVsActualView(APIView):
    permission_classes = [IsAdminUser]
    def get(self, request, user_id):
        user = get_object_or_404(User, id=user_id)

        suggested_packages = SuggestedPackage.objects.filter(user=user)
        suggested_map = {
            month_key(pkg.Final_date): pkg for pkg in suggested_packages
        }

        activated_packages = ActivatedPackage.objects.filter(user=user)
        activated_map = {
            month_key(pkg.activation_date): pkg for pkg in activated_packages
        }

        usage_logs = UsageLog.objects.filter(user=user).order_by('month')

        result = []

        for usage in usage_logs:
            key = month_key(usage.month)
            suggested = suggested_map.get(key)
            activated = activated_map.get(key)

            result.append({
                "month": usage.month,

                "actual_internet": usage.internet_used,
                "actual_calls": usage.call_used,
                "actual_sms": usage.sms_used,

                "suggested_package": {
                    "internet": suggested.Final_internet,
                    "calls": suggested.Final_calls,
                    "sms": suggested.Final_sms,
                    "price": suggested.Final_price,
                } if suggested else None,

                # "diff_internet": usage.internet_used - suggested.Final_internet if suggested else None,
                # "diff_calls": usage.call_used - suggested.Final_calls if suggested else None,
                # "diff_sms": usage.sms_used - suggested.Final_sms if suggested else None,
                "diff_internet": suggested.Final_internet - usage.internet_used if suggested else None,
                "diff_calls":  suggested.Final_calls - usage.call_used if suggested else None,
                "diff_sms": suggested.Final_sms - usage.sms_used if suggested else None,

                "activated": bool(activated),
                "activation_date": activated.activation_date if activated else None,
                "package_name": activated.package_name if activated else None,
            })

        return Response(result, status=status.HTTP_200_OK)
    
    from datetime import date
from calendar import monthrange
from django.shortcuts import get_object_or_404
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAdminUser
from recommendation.domain.models import (
    User,
    SuggestedPackage,
    FeedbackLog,
    ActivatedPackage,
    UsageLog
)
from recommendation.presentation.serializers.suggested_serializer import SuggestedPackageSerializer
from recommendation.presentation.serializers.usage_serializers import ActivatedPackageSerializer


class UserCurrentMonthSummaryView(APIView):
    """
    إرجاع ملخص شهري لكل مستخدم للأدمن:
    - الباقات المقترحة (واحدة فريدة لكل شهر)
    - الباقة المقبولة (إن وجدت)
    - الباقة المفعلة (إن وجدت)
    - إجمالي الاستهلاك الشهري
    - نسبة الاستهلاك مقابل الباقة المفعلة
    - الفرق بين الاستهلاك الفعلي والباقة المفعلة
    - عدد الباقات المقترحة الفريدة للشهر
    """
    permission_classes = [IsAdminUser]

    def get(self, request, user_id):
        try:
            user = get_object_or_404(User, pk=user_id)

            # كل الأشهر التي بها استهلاك أو باقات مقترحة
            usage_months = UsageLog.objects.filter(user=user).dates('month', 'month')
            suggested_months = SuggestedPackage.objects.filter(user=user).dates('Final_date', 'month')
            all_months = sorted(set(list(usage_months) + list(suggested_months)))

            result = []

            for month_start in all_months:
                year, month = month_start.year, month_start.month
                month_start_date = date(year, month, 1)
                month_end_date = date(year, month, monthrange(year, month)[1])

                # الباقات المقترحة للشهر
                suggested_packages = SuggestedPackage.objects.filter(
                    user=user,
                    Final_date__gte=month_start_date,
                    Final_date__lte=month_end_date
                ).order_by('-Final_date')  # الأحدث أولاً

                suggested_serialized = SuggestedPackageSerializer(suggested_packages, many=True).data

                # الاحتفاظ بالباقات الفريدة فقط (حسب القيم والتاريخ والمصدر)
                unique_suggestions = []
                seen = set()
                for pkg in suggested_serialized:
                    key = (
                        pkg["Final_internet"],
                        pkg["Final_calls"],
                        pkg["Final_sms"],
                        pkg["Final_price"],
                        pkg["source_type"]
                    )
                    if key not in seen:
                        seen.add(key)
                        unique_suggestions.append(pkg)

                # إذا أردنا اقتراحًا واحدًا فقط للشهر → أخذ أحدث فريد
                latest_suggestion = unique_suggestions[0] if unique_suggestions else None

                # الباقة المقبولة
                accepted_feedback = FeedbackLog.objects.filter(
                    user=user,
                    feedback_date__gte=month_start_date,
                    feedback_date__lte=month_end_date,
                    accepted=True
                ).select_related("suggested_package").first()
                accepted_package = SuggestedPackageSerializer(
                    accepted_feedback.suggested_package
                ).data if accepted_feedback else None

                # الباقة المفعلة
                active_package = ActivatedPackage.objects.filter(
                    user=user,
                    activation_date__gte=month_start_date,
                    activation_date__lte=month_end_date
                ).order_by('-activation_date').first()
                active_package_serialized = ActivatedPackageSerializer(active_package).data if active_package else None

                # إجمالي الاستهلاك الشهري
                usage_logs = UsageLog.objects.filter(
                    user=user,
                    month__gte=month_start_date,
                    month__lte=month_end_date
                )
                total_usage = {
                    "internet_used": sum(log.internet_used for log in usage_logs),
                    "call_used": sum(log.call_used for log in usage_logs),
                    "sms_used": sum(log.sms_used for log in usage_logs),
                }

                # حساب نسبة الاستهلاك مقابل الباقة المفعلة
                usage_percentage = None
                usage_difference = None
                if active_package:
                    usage_percentage = {
                        "internet_percent": round(
                            (total_usage["internet_used"] / active_package.internet_limit * 100)
                            if active_package.internet_limit > 0 else 0, 2
                        ),
                        "calls_percent": round(
                            (total_usage["call_used"] / active_package.call_limit * 100)
                            if active_package.call_limit > 0 else 0, 2
                        ),
                        "sms_percent": round(
                            (total_usage["sms_used"] / active_package.sms_limit * 100)
                            if active_package.sms_limit > 0 else 0, 2
                        ),
                    }
                    usage_difference = {
                        "internet_diff": total_usage["internet_used"] - active_package.internet_limit,
                        "calls_diff": total_usage["call_used"] - active_package.call_limit,
                        "sms_diff": total_usage["sms_used"] - active_package.sms_limit,
                    }

                result.append({
                    "month": month_start.strftime("%Y-%m"),
                    "suggested_package": latest_suggestion,  # اقتراح واحد فقط للشهر
                    "accepted_package": accepted_package,
                    "active_package": active_package_serialized,
                    "total_usage": total_usage,
                    "usage_percentage": usage_percentage,
                    "usage_difference": usage_difference,
                    "unique_suggestions_count": len(unique_suggestions)
                })

            return Response(result, status=status.HTTP_200_OK)

        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
