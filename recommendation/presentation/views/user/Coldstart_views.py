import joblib
import pandas as pd
import os
from datetime import date
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated

from recommendation.domain.models import User, Cluster, Prediction
# كان مستوردين UsageLog, SuggestedPackage, TruncMonth بدون استخدام
# من الأفضل إزالة الاستيرادات غير المستخدمة

from recommendation.utils.package_utils import upsert_suggested_from_prediction
from recommendation.presentation.serializers.suggested_serializer import SuggestedPackageSerializer


def load_knn_model():
    model_path = os.path.join(settings.BASE_DIR, "recommendation", "models", "KNN_model.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"KNN model not found at {model_path}")
    return joblib.load(model_path)


class ColdStartClusterView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user = User.objects.get(auth_user=request.user)

            input_data = {
                "AGE": user.age,
                "GENDER": user.gender,
                "LOCATION": user.location,
                "LINE_TYPE": user.line_type
            }

            df = pd.DataFrame([input_data])
            model = load_knn_model()
            prediction = model.predict(df)
            cluster_id = int(prediction[0])

            Cluster.objects.update_or_create(user=user, defaults={"cluster_id": cluster_id})

            # تقديرات أولية لحالة الـ Cold Start
            estimated_internet = 5000
            estimated_calls = 200
            estimated_sms = 100
            estimated_price = round(estimated_internet * 0.5 + estimated_calls * 0.2 + estimated_sms * 0.1, 2)

            today = date.today()
            predicted_month = date(today.year, today.month, 1)

            # ✅ أضفنا predicted_sms، واخترنا source_type="CLUSTER" لأنه أقرب منطقياً
            prediction_obj, _ = Prediction.objects.update_or_create(
                user=user,
                predicted_month=predicted_month,
                source_type="CLUSTER",
                defaults={
                    "predicted_internet": estimated_internet,
                    "predicted_calls": estimated_calls,
                    "predicted_sms": estimated_sms,  # <-- كان ناقص
                    "predicted_price": estimated_price
                }
            )

            # ✅ انقل قيم Prediction مباشرة إلى SuggestedPackage (بدون إنشاء dict وسيط)
            suggested_pkg, created = upsert_suggested_from_prediction(prediction_obj)

            return Response({
                "cluster_id": cluster_id,
                "suggested_package": SuggestedPackageSerializer(suggested_pkg).data,
                "created": created  # مفيد لمعرفة إذا كان سجل جديد أو تحديث
            }, status=200)

        except Exception as e:
            return Response({"error": str(e)}, status=500)
