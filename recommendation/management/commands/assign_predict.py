from django.core.management.base import BaseCommand
from datetime import date

from recommendation.domain.models import User, Prediction, UsageLog
from recommendation.utils.var_package import predict_user_usage_var
# استبدلنا الدالة القديمة:
# from recommendation.utils.package_utils import generate_suggested_package
from recommendation.utils.package_utils import upsert_suggested_from_prediction


class Command(BaseCommand):
    help = "Generate VAR-based predictions and suggested packages for users with more than 2 months usage"

    def handle(self, *args, **kwargs):
        users = User.objects.all()
        assigned = 0
        skipped = 0

        for user in users:
            unique_months = (
                UsageLog.objects
                .filter(user=user)
                .dates('month', 'month')
                .count()
            )

            if unique_months < 3:
                skipped += 1
                continue

            # توقع باستخدام VAR (يعيد predicted_data/calls/sms)
            prediction_values = predict_user_usage_var(user)
            if not prediction_values:
                skipped += 1
                continue

            today = date.today()
            predicted_month = date(today.year, today.month, 1)

            # حفظ/تحديث Prediction لهذا الشهر مع source_type=VAR
            prediction_obj, _ = Prediction.objects.update_or_create(
                user=user,
                predicted_month=predicted_month,
                source_type="VAR",
                defaults={
                    "predicted_internet": float(prediction_values["predicted_data"]),
                    "predicted_calls": int(prediction_values["predicted_calls"]),
                    "predicted_sms": float(prediction_values["predicted_sms"]),
                    "predicted_price": round(
                        prediction_values["predicted_data"] * 0.5
                        + prediction_values["predicted_calls"] * 0.2
                        + prediction_values["predicted_sms"] * 0.1,
                        2,
                    ),
                },
            )

            # نسخ Prediction إلى SuggestedPackage (upsert على user/Final_date/source_type)
            suggested_pkg, created = upsert_suggested_from_prediction(prediction_obj)

            print(
                f"User {user.id}: VAR prediction saved, SuggestedPackage "
                f"{'created' if created else 'updated'}."
            )
            assigned += 1

        print(f"\nFinished. Assigned: {assigned}, Skipped: {skipped}")
