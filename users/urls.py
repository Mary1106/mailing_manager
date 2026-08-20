from django.contrib.auth import views as auth_views
from django.urls import path
from .views import (RegisterView, ActivateUserView, HomeView, UserLoginView, UserLogoutView, UserPasswordResetView,
                    UserPasswordResetDoneView, UserPasswordResetConfirmView, UserPasswordResetCompleteView,
                    BanUserView, UserListView, UserUnbanView, UserProfileDetailView, UserProfileUpdateView)

app_name = 'users'

urlpatterns = [
    path('register/', RegisterView.as_view(), name='register'),
    path('login/', UserLoginView.as_view(), name='login'),
    path('activate/<str:uidb64>/<str:token>/', ActivateUserView.as_view(), name='activate'),
    path('', HomeView.as_view(), name='home'),
    path('logout/', UserLogoutView.as_view(), name='logout'),
    path('password-reset/', UserPasswordResetView.as_view(), name='password_reset'),
    path('password-reset/done/', UserPasswordResetDoneView.as_view(), name='password_reset_done'),
    path('password-reset/<uidb64>/<token>/', UserPasswordResetConfirmView.as_view(), name='password_reset_confirm'),
    path('password-reset/complete/', UserPasswordResetCompleteView.as_view(), name='password_reset_complete'),
    path('user/<int:pk>/ban/', BanUserView.as_view(), name='ban_user'),
    path('list/', UserListView.as_view(), name='user_list'),
    path('<int:pk>/unban/', UserUnbanView.as_view(), name='unban_user'),
    path('profile/<int:pk>/', UserProfileDetailView.as_view(), name='profile_detail'),
    path('profile/<int:pk>/edit/', UserProfileUpdateView.as_view(), name='profile_edit'),
    path('password-change/', auth_views.PasswordChangeView.as_view(template_name='users/password_change_form.html',
                                                                   success_url='/users/password-change/done/'),
         name='password_change'),
    path('password-change/done/',
         auth_views.PasswordChangeDoneView.as_view(template_name='users/password_change_done.html'),
         name='password_change_done'),
]
