from django.urls import path
from recommendation.presentation.views.user.auth_views import RegisterView, LoginView
from recommendation.presentation.views.user.profile_view import UserProfileView, UpdateProfileView
from recommendation.presentation.views.admin.stats_views import HomeDashboardView
from recommendation.presentation.views.admin.admin_auth import AdminRegisterView,AdminLoginView
# from recommendation.presentation.views.Cluster_admin import (
#     # ClusterPackageListCreateView,
#     # ClusterPackageDetailView,
# )

# from recommendation.presentation.views.Clustermodel_views import PredictUserUsageView
from recommendation.presentation.views.admin.usage_views import (
    ActivePackageView, AddUsageLogView, ActivatedPackagesView,
    UsageLogListView, UsagePercentageView, MonthlyUsageStatsView
)
from django.urls import path
from recommendation.presentation.views.user.Suggested_packages import (
    AcceptPackageView, RejectPackageView
)
from recommendation.presentation.views.admin.admin_user_profile import UserDashboardView

from recommendation.presentation.views.user.Suggested_packages import SuggestedPackagesListView

from recommendation.presentation.views.user.All_packages_views import ClusterPredictionView
from recommendation.presentation.views.user.Coldstart_views import ColdStartClusterView

# from recommendation.domain import PredictionsAccuracyLog
# from recommendation.presentation.views.report_view import AIPerformanceReportView
from recommendation.presentation.views.admin.User_profile import (UserDetailView,UserUsageDetailsView,UserPredictionVsActualView)
from recommendation.presentation.views.admin.User_profile import UserCurrentMonthSummaryView

from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
)
from recommendation.presentation.views.admin.Alluser_views import (
    UserListView,
    UserDistributionByAgeRange,
    UserDistributionByLocation
)
from recommendation.presentation.views.admin.User_profile import (
    UserDetailView,
    UserUsageDetailsView,
    UserPredictionVsActualView,
    UserCurrentMonthSummaryView
)
from recommendation.presentation.views.user.custom_package_views import (
    CustomPackageListCreateView,
    CustomPackageDetailView,
    ActivateCustomPackageView)
from recommendation.presentation.views.admin.Cluster_admin import (
    ClusterPackageListView,
    ClusterPackageCreateView,
    ClusterPackageRetrieveUpdateDeleteView,
)

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', LoginView.as_view(), name='login'),
    path('profile/', UserProfileView.as_view(), name='get_user_profile'),
    path('profile/update', UpdateProfileView.as_view(), name='update_user_profile'),
    path('package/active/', ActivePackageView.as_view(), name='active_package'),
    path('usage/add/', AddUsageLogView.as_view(), name='add_usage_log'),
    path('package/activated/', ActivatedPackagesView.as_view(), name='get_activated_packages'),
    path('usage/', UsageLogListView.as_view(), name='get_usage_logs'),
    path('usage/percentage/', UsagePercentageView.as_view(), name='usage_percentage'),
    path('usage/monthly/', MonthlyUsageStatsView.as_view(), name='monthly_usage'),
    # path('report/ai/', AIPerformanceReportView.as_view(), name='ai_report'),
    path('token/', TokenObtainPairView.as_view(), name='token_obtain_pair'),
    path('token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('dashboard/home/', HomeDashboardView.as_view(),name="dashboard_home"),
    path('users/list/', UserListView.as_view(), name="user_list"),
    path('users/distribution/age-range/', UserDistributionByAgeRange.as_view(), name="user_distribution_age"),
    path('users/distribution/location/', UserDistributionByLocation.as_view(), name="user_distribution_location"),
    path('users/<int:user_id>/profile/', UserDetailView.as_view(), name="user_profile"),
    path('users/<int:user_id>/usage-details/', UserUsageDetailsView.as_view(), name="user_usage_details"),
    path('users/<int:user_id>/prediction-vs-actual/', UserPredictionVsActualView.as_view(), name="user_prediction_vs_actual"),
    path("admin/register/", AdminRegisterView.as_view()),
    path("admin/login/", AdminLoginView.as_view()),
    # path("predict/me/", PredictUserUsageView.as_view()),
    path("predict_cluster/", ClusterPredictionView.as_view(), name="predict_cluster"),
    path("coldstart_cluster/", ColdStartClusterView.as_view(), name="coldstart_cluster"),
    path('suggested-packages/', SuggestedPackagesListView.as_view(), name='suggested-packages'),
    path('package/<int:package_id>/accept/', AcceptPackageView.as_view(), name='accept-offer'),
    path('package/<int:package_id>/reject/', RejectPackageView.as_view(), name='reject-offer'),
    ## Manual package 
    path('custom-packages/', CustomPackageListCreateView.as_view(), name='custom-package-list-create'),
    path('custom-packages/<int:pk>/', CustomPackageDetailView.as_view(), name='custom-package-detail'),
    path('custom-packages/<int:pk>/activate/', ActivateCustomPackageView.as_view(), name='custom-package-activate'),


    ## cluster package for admin 
    ## Dashboard 
    # path('clusters/packages/', ClusterPackageListCreateView.as_view(), name='cluster-package-list-create'),
    # path('clusters/<int:cluster_id>/packages/<int:pk>/', ClusterPackageDetailView.as_view(), name='cluster-package-detail'),
    # path('users/<int:user_id>/current-month-summary/', UserCurrentMonthSummaryView.as_view(), name="user_current_month_summary"),
    path('users/<int:user_id>/', UserDashboardView.as_view(), name='user-dashboard'),
    path('clusters/packages/', ClusterPackageListView.as_view(), name='cluster-packages-list'),
    path('clusters/<int:cluster_id>/package/', ClusterPackageCreateView.as_view(), name='cluster-package-create'),
    path('clusters/<int:cluster_id>/package/detail/', ClusterPackageRetrieveUpdateDeleteView.as_view(),name='cluster-package-rud'),
    


]
