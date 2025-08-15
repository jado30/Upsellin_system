def run_optimization(user, predictions):
    """
    تنفيذ خوارزمية التحسين متعدد الأهداف على قائمة من التنبؤات.
    - predictions: قائمة كائنات Prediction
    """
    if not predictions:
        return None

    # مثال بسيط للتجميع والاختيار (تقدر تستبدله بخوارزمية NSGA-II أو Weighted Sum)
    best_score = float("inf")
    best_pkg = None

    for pred in predictions:
        # مثال: الوزن على فرق البيانات + المكالمات + الرسائل + السعر
        score = (0.4 * abs(pred.predicted_internet - 8000) +
                 0.3 * abs(pred.predicted_calls - 300) +
                 0.2 * abs(pred.predicted_sms - 100) +
                 0.1 * abs(pred.predicted_price - 100))

        if score < best_score:
            best_score = score
            best_pkg = {
                "internet": pred.predicted_internet,
                "calls": pred.predicted_calls,
                "sms": pred.predicted_sms,
                "price": pred.predicted_price,
                "source_type": pred.source_type
            }

    return best_pkg
