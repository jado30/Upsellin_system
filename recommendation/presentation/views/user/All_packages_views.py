import joblib
import pandas as pd
import os
from django.conf import settings
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.db.models import Avg

from recommendation.utils.var_package import predict_user_usage_var
from recommendation.utils.xgboost_package import predict_user_usage_xgb
from recommendation.domain.models import User, Cluster, UsageLog

# ✅ اسم الملف صحيح (prediction_serializer)
from recommendation.presentation.serializers.predication_serializer import PredictionSerializer

# ✅ نحفظ التنبؤ في Prediction
from recommendation.utils.package_utils import store_prediction
# ✅ نحول Prediction إلى SuggestedPackage فورًا
from recommendation.utils.package_utils import upsert_suggested_from_prediction

# (اختياري) إن كان لديك optimization جاهز
try:
    from recommendation.utils.optimization import run_optimization
except Exception:
    run_optimization = None


def load_xgb_model():
    model_path = os.path.join(settings.BASE_DIR, "recommendation", "models", "clf_xgb_model.pkl")
    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file not found at {model_path}")
    return joblib.load(model_path)


def build_features_for_user(user):
    usage_stats = (
        UsageLog.objects
        .filter(user=user)
        .aggregate(
            avg_data=Avg("internet_used"),
            avg_calls=Avg("call_used"),
            avg_sms=Avg("sms_used")
        )
    )

    if usage_stats["avg_data"] is None and usage_stats["avg_calls"] is None and usage_stats["avg_sms"] is None:
        return None, None

    input_data = {
        "Total_Data_Used": usage_stats["avg_data"] or 0,
        "Total_Minutes_Used": usage_stats["avg_calls"] or 0,
        "Total_SMS_Used": usage_stats["avg_sms"] or 0,
        "AGE": user.age,
        "GENDER": user.gender,
        "LOCATION": user.location,
        "LINE_TYPE": user.line_type
    }

    return pd.DataFrame([input_data]), input_data


def classify_and_store_cluster(user):
    df, _ = build_features_for_user(user)
    if df is None:
        return {"error": "Insufficient usage data"}

    model = load_xgb_model()
    prediction = model.predict(df)
    cluster_id = int(prediction[0])

    Cluster.objects.update_or_create(
        user=user,
        defaults={"cluster_id": cluster_id}
    )

    return {"cluster_id": cluster_id}


class ClusterPredictionView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            user = User.objects.get(auth_user=request.user)

            # 1) تصنيف المستخدم وتحديث Cluster
            cluster_result = classify_and_store_cluster(user)
            if "error" in cluster_result:
                return Response(cluster_result, status=400)
            cluster_id = cluster_result["cluster_id"]

            # 2) ميزات الإدخال (اختياري للعرض/التحقق)
            _, input_data = build_features_for_user(user)

            # 3) حفظ تنبؤ CLUSTER كـ Prediction
            cluster_prediction = store_prediction(user, prediction_values=None, source_type="CLUSTER")
            cluster_serialized = PredictionSerializer(cluster_prediction).data if cluster_prediction else None
            # تحويله فوراً إلى SuggestedPackage
            if cluster_prediction:
                upsert_suggested_from_prediction(cluster_prediction)

            # 4) حفظ تنبؤ VAR
            var_forecast = predict_user_usage_var(user)
            var_prediction = None
            var_serialized = None
            if var_forecast:
                var_prediction = store_prediction(user, prediction_values=var_forecast, source_type="VAR")
                var_serialized = PredictionSerializer(var_prediction).data if var_prediction else None
                upsert_suggested_from_prediction(var_prediction)

            # 5) حفظ تنبؤ XGBOOST
            xgb_forecast = predict_user_usage_xgb(user)
            xgb_prediction = None
            xgb_serialized = None
            if xgb_forecast:
                xgb_prediction = store_prediction(user, prediction_values=xgb_forecast, source_type="XGBOOST")
                xgb_serialized = PredictionSerializer(xgb_prediction).data if xgb_prediction else None
                upsert_suggested_from_prediction(xgb_prediction)

            # 6) (اختياري) تشغيل Optimization إن كان متوفرًا
            predictions = [p for p in [cluster_prediction, var_prediction, xgb_prediction] if p]
            optimized_package = run_optimization(user, predictions) if run_optimization and predictions else None

            return Response({
                "cluster_id": cluster_id,
                "input_features": input_data,
                "cluster_prediction": cluster_serialized,
                "var_forecast": var_forecast,
                "var_prediction": var_serialized,
                "xgb_forecast": xgb_forecast,
                "xgb_prediction": xgb_serialized,
                "optimized_package": optimized_package
            }, status=200)

        except User.DoesNotExist:
            return Response({"error": "User not found."}, status=404)
        except Exception as e:
            return Response({"error": str(e)}, status=500)
