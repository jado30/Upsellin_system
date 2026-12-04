from datetime import date
from recommendation.domain.models import Cluster, Prediction
from recommendation.utils.cluster_package import CLUSTER_PACKAGES
    
from datetime import date
from typing import Tuple
from recommendation.domain.models import SuggestedPackage, Prediction

def store_prediction(user, prediction_values=None, source_type=None):
    today = date.today()
    predicted_month = date(today.year, today.month, 1)

    try:
        if prediction_values:
            predicted_internet = prediction_values.get('predicted_data') or prediction_values.get('Total_Data_Used', 0)
            predicted_calls = prediction_values.get('predicted_calls') or prediction_values.get('Total_Minutes_Used', 0)
            predicted_sms = prediction_values.get('predicted_sms') or prediction_values.get('Total_SMS_Used', 0)
        else:
            # جلب بيانات العنقود
            cluster = Cluster.objects.get(user=user)
            pkg = CLUSTER_PACKAGES.get(cluster.cluster_id)
            if not pkg:
                print(f"No cluster package defined for cluster ID: {cluster.cluster_id}")
                return None
            predicted_internet = pkg["internet"]
            predicted_calls = pkg["calls"]
            predicted_sms = pkg["sms"]

        predicted_price = round(
            predicted_internet * 0.5 +
            predicted_calls * 0.2 +
            predicted_sms * 0.1,
            2
        )

        prediction_obj, created = Prediction.objects.update_or_create(
            user=user,
            predicted_month=predicted_month,
            source_type=source_type or 'VAR',
            defaults={
                "predicted_internet": predicted_internet,
                "predicted_calls": int(predicted_calls),
                "predicted_sms": float(predicted_sms),
                "predicted_price": predicted_price
            }
        )

        return prediction_obj

    except Cluster.DoesNotExist:
        print("Cluster not found for user")
        return None
    except Exception as e:
        print(f"Error storing Prediction: {e}")
        return None
    


def upsert_suggested_from_prediction(
    prediction: Prediction,
    final_date: date | None = None,
) -> Tuple[SuggestedPackage, bool]:
    """
    ينقل قيم Prediction إلى SuggestedPackage.
    - يستخدم (user, Final_date, source_type) كمفتاح فريد لتفادي التكرار.
    - يربط السجل بـ generated_from_prediction.
    - يعيد (السجل, هل-تم-إنشاؤه؟).
    """
    if final_date is None:
        # نخزنها على أول يوم من شهر التنبؤ لتطابق الدلالات الزمنية
        pm = prediction.predicted_month
        final_date = date(pm.year, pm.month, 1)

    internet = float(prediction.predicted_internet or 0)
    calls    = int(prediction.predicted_calls or 0)
    sms      = float(prediction.predicted_sms or 0)
    price    = float(prediction.predicted_price if prediction.predicted_price is not None
                     else internet * 0.5 + calls * 0.2 + sms * 0.1)

    sp, created = SuggestedPackage.objects.update_or_create(
        user=prediction.user,
        Final_date=final_date,
        source_type=prediction.source_type,
        defaults={
            "Final_internet": internet,
            "Final_calls": calls,
            "Final_sms": sms,
            "Final_price": round(price, 2),
            "generated_from_prediction": prediction,
        },
    )
    return sp, created
