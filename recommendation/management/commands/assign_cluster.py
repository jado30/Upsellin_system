from django.core.management.base import BaseCommand
from datetime import date

from recommendation.domain.models import User, Prediction
from recommendation.presentation.views.Clustermodel_views import (
    classify_and_store_cluster,
    build_features_for_user,
)
from recommendation.utils.package_utils import upsert_suggested_from_prediction


class Command(BaseCommand):
    help = "Assign cluster, create prediction, and suggested package for all users"

    def handle(self, *args, **kwargs):
        users = User.objects.all()
        assigned = 0
        skipped = 0

        for user in users:
            df, input_data = build_features_for_user(user)
            if df is None:
                self.stdout.write(f"User {user.id} => Skipped (no usage data)")
                skipped += 1
                continue

            result = classify_and_store_cluster(user)
            if "cluster_id" not in result:
                self.stdout.write(f"User {user.id} => Skipped (cluster error)")
                skipped += 1
                continue

            cluster_id = result["cluster_id"]
            self.stdout.write(f"User {user.id} => Cluster {cluster_id}")

            today = date.today()
            predicted_month = date(today.year, today.month, 1)

            prediction_obj, _ = Prediction.objects.update_or_create(
                user=user,
                predicted_month=predicted_month,
                source_type="CLUSTER", 
                defaults={
                    "predicted_internet": float(input_data["Total_Data_Used"] or 0),
                    "predicted_calls": int(input_data["Total_Minutes_Used"] or 0),
                    "predicted_sms": float(input_data["Total_SMS_Used"] or 0),  
                    "predicted_price": round(
                        (input_data["Total_Data_Used"] or 0) * 0.5
                        + (input_data["Total_Minutes_Used"] or 0) * 0.2
                        + (input_data["Total_SMS_Used"] or 0) * 0.1,
                        2,
                    ),
                },
            )

            suggested_pkg, created = upsert_suggested_from_prediction(prediction_obj)

            assigned += 1
            self.stdout.write(
                f"User {user.id}: Prediction saved and SuggestedPackage {'created' if created else 'updated'}."
            )

        self.stdout.write(f"\nFinished. Assigned: {assigned}, Skipped: {skipped}")
