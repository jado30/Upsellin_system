from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils.timezone import now

from recommendation.domain.models import User, SuggestedPackage, FeedbackLog
from recommendation.presentation.serializers.suggested_serializer import SuggestedPackageSerializer


class SuggestedPackagesListView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            profile = User.objects.get(auth_user=request.user)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)

        offers = []
        for src in ["VAR", "CLUSTER", "XGBOOST"]:
            pkg = (
                SuggestedPackage.objects
                .filter(user=profile, source_type=src)
                .order_by('-Final_date', '-id')
                .first()
            )
            if not pkg:
                continue

            # آخر قرار للمستخدم على هذه الباقة (اختياري)
            last_decision = (
                FeedbackLog.objects
                .filter(user=profile, suggested_package=pkg)
                .order_by('-feedback_date', '-id')
                .first()
            )
            decision = None if not last_decision else ("accepted" if last_decision.accepted else "rejected")

            offers.append({
                "id": pkg.id,
                "source_type": src,
                "final_internet": pkg.Final_internet,
                "final_calls": pkg.Final_calls,
                "final_sms": pkg.Final_sms,
                "final_price": pkg.Final_price,
                "final_date": pkg.Final_date,
                "decision": decision,
                "can_accept": decision != "accepted",
                "can_reject": decision != "rejected",
            })

        return Response({"offers": offers}, status=200)


class AcceptPackageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, package_id):
        from django.db import transaction
        from recommendation.domain.models import ActivatedPackage

        try:
            user = User.objects.get(auth_user=request.user)
            pkg = SuggestedPackage.objects.get(id=package_id, user=user)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)
        except SuggestedPackage.DoesNotExist:
            return Response({"error": "Package not found"}, status=404)

        # منع تكرار القبول
        if FeedbackLog.objects.filter(user=user, suggested_package=pkg, accepted=True).exists():
            return Response({"message": "Already accepted"}, status=200)

        today = now().date()

        # التأكد من عدم تفعيل باقة مسبقاً هذا الشهر
        if ActivatedPackage.objects.filter(
            user=user,
            activation_date__year=today.year,
            activation_date__month=today.month
        ).exists():
            return Response({"error": "You already activated a package this month."}, status=400)

        with transaction.atomic():
            FeedbackLog.objects.create(
                user=user,
                suggested_package=pkg,
                actual_usage_internet=0.0,
                actual_usage_calls=0,
                actual_usage_sms=0,
                feedback_date=today,
                prediction=pkg.generated_from_prediction,
                accepted=True
            )

            ActivatedPackage.objects.create(
                user=user,
                suggested_package=pkg,
                package_name=f"Accepted {pkg.source_type} plan",
                internet_limit=pkg.Final_internet,
                call_limit=pkg.Final_calls,
                sms_limit=pkg.Final_sms,
                price=pkg.Final_price,
                source='SUGGESTED',
                activation_date=today
            )

        return Response({"message": "Package accepted and activated"}, status=201)


class RejectPackageView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, package_id):
        try:
            user = User.objects.get(auth_user=request.user)
            pkg = SuggestedPackage.objects.get(id=package_id, user=user)
        except User.DoesNotExist:
            return Response({"error": "User not found"}, status=404)
        except SuggestedPackage.DoesNotExist:
            return Response({"error": "Package not found"}, status=404)

        # منع تكرار الرفض
        if FeedbackLog.objects.filter(user=user, suggested_package=pkg, accepted=False).exists():
            return Response({"message": "Already rejected"}, status=200)

        FeedbackLog.objects.create(
            user=user,
            suggested_package=pkg,
            actual_usage_internet=0.0,
            actual_usage_calls=0,
            actual_usage_sms=0,
            feedback_date=now().date(),
            prediction=pkg.generated_from_prediction,
            accepted=False
        )
        return Response({"message": "Package rejected"}, status=201)
